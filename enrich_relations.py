"""Bounded MusicBrainz catalogue expansion. Never identify artists by name alone."""
import collection_policy
import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from ext_match import Fetcher, RateStopped
from registry import registry, fold
from search import index
from credits import candidate_index

ROOT=Path(__file__).resolve().parent
UUID=re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')
FIELDS='subject_id kind target_id title detail date_from date_to source_url checked_at'.split()
PAGE=100

def valid_id(value):
    return isinstance(value,str) and bool(UUID.fullmatch(value))

def clean(value):
    return ' '.join(value.split()) if isinstance(value,str) else ''

def read(path):
    if not path.exists(): return []
    with path.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))

def write(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,FIELDS,lineterminator='\n');w.writeheader();w.writerows(rows)
    tmp.replace(path)

def evidence(subject,kind,target,title,detail='',start='',end='',day=''):
    if not valid_id(target) or not clean(title):return None
    typ='release-group' if kind=='release_group' else 'artist'
    return dict(zip(FIELDS,[subject,kind,target,clean(title),clean(detail),clean(start),clean(end),
                            'https://musicbrainz.org/'+typ+'/'+target,day]))

def release_rows(subject,mbid,doc,day):
    out=[]
    for g in doc['release-groups']:
        credits=g.get('artist-credit') or []
        if not any(c.get('artist',{}).get('id')==mbid for c in credits):continue
        detail=' / '.join(filter(None,[g.get('primary-type') or '',*(g.get('secondary-types') or [])]))
        row=evidence(subject,'release_group',g.get('id'),g.get('title'),detail,g.get('first-release-date') or '',day=day)
        if row:out.append(row)
        if not row:continue
        for c in credits:
            a=c.get('artist',{})
            if a.get('id')==mbid:continue
            row=evidence(subject,'co_credit',a.get('id'),a.get('name'),g['title']+' · https://musicbrainz.org/release-group/'+g['id'],day=day)
            if row:
                row['source_url']='https://musicbrainz.org/release-group/'+g['id']
                out.append(row)
    return out

def relation_rows(subject,mbid,doc,day):
    if doc.get('id')!=mbid:raise ValueError('Artist ID mismatch')
    out=[]
    for rel in doc.get('relations',[]):
        a=rel.get('artist') or {}
        if rel.get('target-type')!='artist' or a.get('id')==mbid:continue
        detail=' / '.join(filter(None,[rel.get('type'),rel.get('direction'),*(rel.get('attributes') or [])]))
        row=evidence(subject,'artist_relation',a.get('id'),a.get('name'),detail,rel.get('begin') or '',rel.get('end') or '',day)
        if row:
            row['source_url']='https://musicbrainz.org/artist/'+mbid+'/relationships'
            out.append(row)
    return out

def name_rows(subject,name,doc,day):
    out=[]
    for a in doc.get('artists',[]):
        labels=[a.get('name',''),a.get('sort-name','')]+[x.get('name','') for x in a.get('aliases',[])]
        if not any(fold(clean(n))==fold(name) for n in labels if n):continue
        row=evidence(subject,'identity_candidate',a.get('id'),a.get('name'),a.get('disambiguation') or a.get('type') or '',day=day)
        if row:out.append(row)
    return out

def key(row):
    return tuple(row[k] for k in ('subject_id','kind','target_id','detail','date_from','date_to','source_url'))

def merge(old,new):
    # Preserve editorial work and earlier evidence. Repeated identical observations do not churn dates.
    out={key(r):r for r in old}
    for r in new:out.setdefault(key(r),r)
    return list(out.values())

def plan(data,raw,observed=()):
    jobs=[]
    for e in data['entities']:
        if e['entity_type'] not in ('person','group'):continue
        ident=e['entity_id'];mb=e.get('mbid','')
        if valid_id(mb):jobs.extend([(ident,'releases',mb),(ident,'relations',mb)])
        else:jobs.append((ident,'name',e['display_name']))
    # Source-derived names remain separate from real identities. A stable sample video ID is the subject.
    for name,ch,ids in raw:
        if ids:jobs.append(('video:'+ids[0],'name',name))
    # Expand only one hop from registered subjects, not arbitrary name matches.
    known={e.get('mbid') for e in data['entities'] if valid_id(e.get('mbid'))}
    local={e['entity_id'] for e in data['entities']}
    neighbors=sorted({r['target_id'] for r in observed if r['subject_id'] in local and
                      r['kind'] in ('artist_relation','co_credit') and valid_id(r['target_id'])}-known)
    for mb in neighbors:
        jobs.extend([('mbartist:'+mb,'releases',mb),('mbartist:'+mb,'relations',mb)])
    return jobs

def run(jobs,state,fetch,day,budget=12):
    if not jobs:return [],state,[]
    # Prioritize the registered artist graph, reserving a portion for unregistered source credits.
    pools=[[j for j in jobs if not j[0].startswith(('video:','mbartist:'))],
           [j for j in jobs if j[0].startswith('video:')],
           [j for j in jobs if j[0].startswith('mbartist:')]]
    rows=[];report=[]
    for i in range(budget):
        preferred=1 if i%6==3 else 2 if i%6==5 else 0
        pool_id=preferred if pools[preferred] else next((j for j,p in enumerate(pools) if p),0)
        pool=pools[pool_id]
        if not pool:break
        cursor='cursor_'+str(pool_id)
        pos=int(state.get(cursor,0))%len(pool)
        subject,kind,value=pool[pos]
        job_key=subject+':'+kind
        try:
            if kind=='releases':
                offsets=state.setdefault('offsets',{})
                offset=int(offsets.get(job_key,0))
                doc=fetch('release-group',{'artist':value,'inc':'artist-credits','limit':PAGE,'offset':offset})
                new=release_rows(subject,value,doc,day)
                total=int(doc['release-group-count'])
                offsets[job_key]=offset+PAGE if offset+PAGE<total else 0
            elif kind=='relations':
                doc=fetch('artist/'+value,{'inc':'artist-rels'})
                new=relation_rows(subject,value,doc,day)
            else:
                query='artist:"'+value.replace('\\',' ').replace('"',' ')+'"'
                doc=fetch('artist',{'query':query,'limit':10})
                new=name_rows(subject,value,doc,day)
            rows.extend(new)
            state[cursor]=(pos+1)%len(pool)
            report.append({'subject':subject,'job':kind,'rows':len(new)})
        except (RateStopped,OSError,ValueError,KeyError,TypeError) as exc:
            report.append({'subject':subject,'job':kind,'error':str(exc)[:200]})
            # Stop rather than hammer the service. Failed cursor and offset remain unchanged.
            break
    return rows,state,report

@collection_policy.paused
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--apply',action='store_true')
    p.add_argument('--budget',type=int,default=12)
    args=p.parse_args()
    d=registry();videos,titles,_,_=index()
    raw=candidate_index([[k,v['channel'],v['section'],titles[k]['original_title']] for k,v in videos.items()],
                        {x['video_id'] for x in d['video_ids']})
    today=date.today();day=today.isoformat()
    state_path=ROOT/'data/mb_enrichment_state.json'
    state=json.loads(state_path.read_text()) if state_path.exists() else {}
    # Reuse the existing throttled fetcher; cache per week rather than permanently.
    f=Fetcher(cache_dir=ROOT/'.ext-cache'/'relations'/today.strftime('%G-%V'))
    def fetch(endpoint,params):
        return f.fetch('musicbrainz','https://musicbrainz.org/ws/2/'+endpoint+'?'+urlencode(dict(params,fmt='json')))
    target=ROOT/'data/v1/mb_graph.csv'
    old=read(target)
    rows,state,report=run(plan(d,raw,old),state,fetch,day,max(1,min(args.budget,24)))
    combined=merge(old,rows)
    reports=ROOT/'reports';reports.mkdir(exist_ok=True)
    (reports/'mb-enrichment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    # Identity search candidates can also be reviewed using the existing desk.
    write(ROOT/'.ext-cache'/'relation_proposals.csv',[r for r in combined if r['kind']=='identity_candidate'])
    if args.apply and any('error' not in x for x in report):
        if combined!=old:write(target,combined)
        tmp=state_path.with_suffix('.tmp');tmp.write_text(json.dumps(state,indent=2,sort_keys=True)+'\n');tmp.replace(state_path)
    print(len(combined)-len(old),'new evidence rows;',len(report),'jobs')
    # Remote failure is partial; keep the failed cursor for the next run.

if __name__=='__main__':main()
