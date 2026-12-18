"""Bounded traversal of Discogs IDs; retain source-scoped evidence, never merge by title."""
import collection_policy
import os,json,argparse
from pathlib import Path
from datetime import datetime,timezone
from registry import registry
from reconcile_identities import read,write
from ext_match import Fetcher,RateStopped
ROOT=Path(__file__).resolve().parent
FIELDS='artist_id release_id master_id title role year checked_at'.split()
CREDITS='release_id artist_id name role tracks checked_at'.split()
TRACKS='release_id position title checked_at'.split()
def track_rows(rid,doc,day):
    return [dict(zip(TRACKS,[rid,t['position'],t['title'],day])) for t in doc.get('tracklist',[]) if t.get('position') and t.get('title') and t.get('type_','track')=='track']
def numeric(x):
    return str(x or '') if str(x or '').isdigit() and int(x)>0 else ''
def listing(a,doc,day):
    rows=[]
    for r in doc.get('releases',[]):
        rid=numeric(r.get('main_release') if r.get('type')=='master' else r.get('id') if r.get('type')=='release' else '')
        mid=numeric(r.get('id') if r.get('type')=='master' else r.get('master_id'))
        if rid and r.get('title'):
            rows.append(dict(zip(FIELDS,[a,rid,mid,r['title'],r.get('role',''),str(r.get('year') or ''),day])))
    return rows
def credits(rid,doc,day):
    if numeric(doc.get('id'))!=rid:raise ValueError('release ID mismatch')
    rows=[]
    def add(people,position='',default=''):
        for a in people:
            aid=numeric(a.get('id'));role=a.get('role') or default
            if aid and a.get('name') and role:
                rows.append(dict(zip(CREDITS,[rid,aid,a['name'],role,a.get('tracks') or position,day])))
    add(doc.get('artists',[]),default='Main artist')
    add(doc.get('extraartists',[]))
    for t in doc.get('tracklist',[]):
        add(t.get('extraartists',[]),t.get('position',''))
        add(t.get('artists',[]),t.get('position',''),'Track artist')
    return rows
def merge(old,new,fields):
    out={tuple(r[k] for k in fields):r for r in old}
    for r in new:out[tuple(r[k] for k in fields)]=r
    return list(out.values())
@collection_policy.paused
def main():
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');args=p.parse_args()
    token=os.environ.get('DISCOGS_TOKEN')
    if not token:print('Discogs token not configured');return
    base=ROOT/'data/v1';lp=base/'discogs_catalog.csv';cp=base/'discogs_credits.csv';sp=ROOT/'data/discogs_state.json'
    tp=base/'discogs_tracks.csv';ot=read(tp);nt=[]
    old=read(lp);oc=read(cp);state=json.loads(sp.read_text()) if sp.exists() else {}
    now=datetime.now(timezone.utc).isoformat();day=now[:10]
    f=Fetcher(cache_dir=ROOT/'.ext-cache'/'discogs-catalog'/day)
    def fetch(path):return f.fetch('discogs','https://api.discogs.com/'+path,{'Authorization':'Discogs token='+token})
    seeds={numeric(e['discogs_id']) for e in registry()['entities'] if e['entity_type'] in ('person','group')}-{''}
    related={r['artist_id'] for r in oc}-seeds
    report=[];new=[];nc=[]
    for pool,limit in [(seeds,3),(related,1)]:
        for aid in sorted(pool,key=lambda a:(state.get('artist:'+a,{}).get('at',''),a))[:limit]:
            key='artist:'+aid;page=state.get(key,{}).get('page',1)
            try:
                doc=fetch('artists/'+aid+'/releases?per_page=50&page='+str(page)+'&sort=year&sort_order=asc')
                rows=listing(aid,doc,day);new.extend(rows)
                pages=int(doc.get('pagination',{}).get('pages',1))
                state[key]={'at':now,'page':page+1 if page<pages else 1}
                report.append({'artist':aid,'page':page,'rows':len(rows)})
            except (RateStopped,OSError,ValueError,TypeError,KeyError) as exc:
                state[key]={'at':now,'page':page};report.append({'artist':aid,'error':str(exc)[:150]});break
    catalog=merge(old,new,FIELDS[:-1])
    releases={r['release_id'] for r in catalog}
    for rid in sorted(releases,key=lambda r:(state.get('release:'+r,''),int(r)))[:8]:
        try:
            doc=fetch('releases/'+rid);rows=credits(rid,doc,day);nc.extend(rows);nt.extend(track_rows(rid,doc,day))
            state['release:'+rid]=now;report.append({'release':rid,'credits':len(rows)})
        except (RateStopped,OSError,ValueError,TypeError,KeyError) as exc:
            state['release:'+rid]=now;report.append({'release':rid,'error':str(exc)[:150]});break
    cr=merge(oc,nc,CREDITS[:-1])
    result={'catalog':len(catalog),'credits':len(cr),'results':report}
    (ROOT/'reports').mkdir(exist_ok=True);(ROOT/'reports/discogs-catalog.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8');print(json.dumps(result,ensure_ascii=False))
    if args.apply:
        write(lp,catalog,FIELDS);write(cp,cr,CREDITS);write(tp,merge(ot,nt,TRACKS[:-1]),TRACKS);sp.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
