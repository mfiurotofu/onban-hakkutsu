"""Resolve missing artist MBIDs through existing independent identifiers, not name scores."""
import collection_policy
import argparse
import csv
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.error import HTTPError
from ext_match import Fetcher, RateStopped, search_names
from registry import registry, fold

ROOT = Path(__file__).resolve().parent
UUID = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')
FIELDS = ['entity_id','mbid','identifier_type','identifier','source_url','checked_at']
def external_id(url):
    try:
        u = urlsplit(url)
        if u.scheme not in ('https','http') or u.username or u.password or u.port:
            return None
        host = (u.hostname or '').removeprefix('www.')
        if host == 'discogs.com':
            m = re.fullmatch(r'/artist/(\d+)(?:-[^/]+)?/?', u.path)
            if m: return ('discogs_id', m.group(1))
        if host == 'wikidata.org':
            m = re.fullmatch(r'/wiki/(Q[1-9]\d*)/?', u.path)
            if m: return ('wikidata_id', m.group(1))
    except ValueError:
        pass
    return None

def identifiers(entity):
    return {(field, entity[field]) for field in ('discogs_id','wikidata_id') if entity.get(field)}

def url_evidence(doc):
    return {x for rel in doc.get('relations', [])
            if rel.get('target-type') == 'url' and not rel.get('ended')
            for x in [external_id((rel.get('url') or {}).get('resource',''))] if x}

def judge(entity, docs, claimed):
    """Return exactly one cross-identified candidate; contradictory IDs veto adoption."""
    own = identifiers(entity)
    expected_type = {'person':'Person','group':'Group'}.get(entity.get('entity_type'))
    matches = {}
    conflicts = []
    for doc in docs:
        mbid = doc.get('id','')
        if not UUID.fullmatch(mbid): continue
        ids = url_evidence(doc)
        common = own & ids
        if not common: continue
        if (expected_type and doc.get('type') and doc['type'] != expected_type) or any(
                a == b and x != y for a,x in own for b,y in ids):
            conflicts.append(mbid)
            continue
        if claimed.get(mbid) not in (None, entity['entity_id']):
            conflicts.append(mbid)
            continue
        matches[mbid] = common
    if conflicts: return None, 'conflicting_identifier'
    if len(matches) > 1: return None, 'multiple_cross_identified'
    if not matches: return None, 'no_cross_identifier'
    mbid, common = next(iter(matches.items()))
    return (mbid, sorted(common)), 'cross_identifier'

def candidate_ids(entity, data, graph, fetch):
    # Reuse previously discovered candidates. Search aliases only to find candidates.
    ids = {r['target_id'] for r in graph if r['subject_id']==entity['entity_id']
           and r['kind']=='identity_candidate' and UUID.fullmatch(r['target_id'])}
    # MusicBrainz URL lookup can resolve an identifier without relying on spelling.
    resources=[]
    if entity.get('discogs_id'):
        resources.append('https://www.discogs.com/artist/'+entity['discogs_id'])
    if entity.get('wikidata_id'):
        resources.append('https://www.wikidata.org/wiki/'+entity['wikidata_id'])
    # Multiple resources return a url-list, and absent resources are skipped.
    if resources:
        try:
            d=fetch('url', [('resource',u) for u in resources]+[('inc','artist-rels')])
            for item in d.get('url-list',[d]):
                if external_id(item.get('resource','')) not in identifiers(entity):continue
                for rel in item.get('relations',[]):
                    a=(rel.get('artist') or {}).get('id','')
                    if rel.get('target-type')=='artist' and not rel.get('ended') and UUID.fullmatch(a):ids.add(a)
        except HTTPError as exc:
            if exc.code!=404:raise
    if not ids:
        for name in search_names(entity,data['names'])[:2]:
            q='artist:"'+name.replace('\\',' ').replace('"',' ')+'"'
            d=fetch('artist',{'query':q,'limit':10})
            for a in d.get('artists',[]):
                names=[a.get('name',''),a.get('sort-name','')]+[x.get('name','') for x in a.get('aliases',[])]
                if UUID.fullmatch(a.get('id','')) and any(fold(x)==fold(name) for x in names if x):
                    ids.add(a['id'])
            if ids:break
    return sorted(ids)

def read(path):
    if not path.exists():return []
    with path.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def write(path,rows,fields):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    tmp.replace(path)
@collection_policy.paused
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--apply',action='store_true')
    p.add_argument('--limit',type=int,default=3)
    args=p.parse_args()
    d=registry()
    path=ROOT/'data/v1/entities.csv'
    entities=read(path)
    graph=read(ROOT/'data/v1/mb_graph.csv')
    evidence_path=ROOT/'data/v1/identity_evidence.csv'
    evidence=read(evidence_path)
    state_path=ROOT/'data/identity_reconcile_state.json'
    state=json.loads(state_path.read_text()) if state_path.exists() else {}
    claimed={}
    for e in entities:
        if not e['mbid']:continue
        claimed[e['mbid']]=e['entity_id'] if e['mbid'] not in claimed else 'duplicate-local-mbid'
    duplicates=Counter(x for e in entities for x in identifiers(e))
    pending=[e for e in entities if e['entity_type'] in ('person','group')
             and not e['mbid'] and identifiers(e)]
    # New contributors enter the same evidence pipeline without guessing person/group.
    known_discogs={e['discogs_id'] for e in entities if e['discogs_id']}
    known_ids={e['entity_id'] for e in entities}
    discovered={}
    for c in read(ROOT/'data/v1/discogs_credits.csv'):
        aid=c['artist_id']
        if aid.isdigit() and aid not in known_discogs and c['name'].strip():
            discovered.setdefault(aid,set()).add(c['name'].strip())
    fresh=[]
    for aid,names in sorted(discovered.items()):
        ident='ent-discogs-'+aid
        if ident in known_ids or len(names)!=1:continue
        fresh.append(dict(entity_id=ident,entity_type='',display_name=next(iter(names)),
                          status='provisional',discogs_id=aid,mbid='',wikidata_id=''))
    # Reserve part of each run for newly discovered credits, so the existing queue
    # cannot indefinitely postpone their identification.
    budget=max(0,min(args.limit,6))
    old=sorted(pending,key=lambda x:(state.get(x['entity_id'],''),x['entity_id']))
    new=sorted(fresh,key=lambda x:(state.get(x['entity_id'],''),x['entity_id']))
    jobs=old[:max(0,budget-1)]+new[:1] if new and budget else old[:budget]
    if len(jobs)<budget:jobs+=(old[max(0,budget-1):] if new else [])[:budget-len(jobs)]
    report=[]
    now=datetime.now(timezone.utc).isoformat()
    f=Fetcher(cache_dir=ROOT/'.ext-cache'/'identity'/now[:10])
    def fetch(endpoint,params):
        pairs=list(params.items()) if isinstance(params,dict) else params
        return f.fetch('musicbrainz','https://musicbrainz.org/ws/2/'+endpoint+'?'+urlencode(pairs+[('fmt','json')]))
    for e in jobs:
        ident=e['entity_id']
        try:
            if any(duplicates[x]>1 for x in identifiers(e)):
                status='duplicate_local_identifier'
            else:
                ids=candidate_ids(e,d,graph,fetch)
                if len(ids)>6:status='too_many_candidates'
                else:
                    docs=[fetch('artist/'+m,{'inc':'url-rels'}) for m in ids]
                    if any(doc.get('id')!=m for m,doc in zip(ids,docs)):raise ValueError('Artist ID mismatch')
                    match,status=judge(e,docs,claimed)
                    if match and not e['entity_type']:
                        doc=next(x for x in docs if x['id']==match[0])
                        kind={'Person':'person','Group':'group'}.get(doc.get('type'))
                        if not kind:match=None;status='unknown_artist_type'
                        else:e['entity_type']=kind
                    if match:
                        mbid,common=match
                        if ident not in known_ids:
                            e['status']='confirmed'
                            entities.append(e)
                            known_ids.add(ident)
                        e['mbid']=mbid
                        claimed[mbid]=ident
                        for field,value in common:
                            evidence.append(dict(zip(FIELDS,[ident,mbid,field,value,
                                'https://musicbrainz.org/artist/'+mbid+'/relationships',now[:10]])))
            state[ident]=now
            report.append({'entity_id':ident,'status':status})
        except (RateStopped,OSError,ValueError,KeyError,TypeError) as exc:
            report.append({'entity_id':ident,'status':'source_unavailable','error':str(exc)[:200]})
            state[ident]=now
            break
    result={'pending_before':len(pending),'adopted':sum(r['status']=='cross_identifier' for r in report),'results':report}
    reports=ROOT/'reports';reports.mkdir(exist_ok=True)
    (reports/'identity-reconciliation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
    if args.apply and report:
        if result['adopted']:
            write(path,entities,list(entities[0]))
            write(evidence_path,evidence,FIELDS)
        tmp=state_path.with_suffix('.tmp')
        tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
        tmp.replace(state_path)

if __name__=='__main__':main()
