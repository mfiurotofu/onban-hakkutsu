"""Resolve explicit external URL relationships of already identified MusicBrainz artists."""
import collection_policy
import argparse
import csv
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from registry import registry
from ext_match import Fetcher, RateStopped
from reconcile_identities import identifiers, url_evidence, external_id

ROOT=Path(__file__).resolve().parent
FIELDS=['entity_id','service','purpose','kind','url','checked_at','note']
UUID=re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')
def classify(url):
    try:
        u=urlsplit(url)
        if u.scheme not in ('http','https') or u.username or u.password or u.port:return None
    except ValueError:return None
    h=(u.hostname or '').removeprefix('www.')
    p=u.path
    if h=='open.spotify.com' and re.fullmatch(r'/artist/[A-Za-z0-9]{22}/?',p):return 'Spotify','listen'
    if h=='music.apple.com' and re.fullmatch(r'/[a-z]{2}/artist/(?:[^/]+/)?\d+/?',p):return 'Apple Music','listen'
    if h.endswith('.wikipedia.org') and re.fullmatch(r'/wiki/[^/]+',p) and u.hostname not in ('www.wikipedia.org',):return 'Wikipedia','database'
    if h=='last.fm' and p.startswith('/music/') and len(p.rstrip('/').split('/'))==3:return 'Last.fm','database'
    if h=='rateyourmusic.com' and re.fullmatch(r'/artist/[^/]+/?',p):return 'RYM','search'
    if h=='discogs.com' and re.match(r'^/artist/\d+(?:-|/|$)',p):return 'Discogs','database'
    if h=='wikidata.org' and re.fullmatch(r'/wiki/Q\d+',p):return 'Wikidata','database'
    if h=='bandcamp.com' or h.endswith('.bandcamp.com'):
        if h!='bandcamp.com' and p in ('','/','/music'):return 'Bandcamp','buy'
    if h=='soundcloud.com' and re.fullmatch(r'/[^/]+/?',p):return 'SoundCloud','listen'
    return None

def verified_rows(entity,doc,day):
    mbid=entity['mbid']
    if doc.get('id')!=mbid:raise ValueError('Artist ID mismatch')
    links=[r.get('url',{}).get('resource','') for r in doc.get('relations',[]) if r.get('target-type')=='url' and not r.get('ended')]
    own, observed = identifiers(entity), url_evidence(doc)
    expected = {'person':'Person','group':'Group'}.get(entity.get('entity_type'))
    if expected and doc.get('type') and doc['type'] != expected:
        return []
    if any(a==b and x!=y for a,x in own for b,y in observed):
        return []
    if entity['status']!='confirmed' and not own & observed:
        return []
    source='https://musicbrainz.org/artist/'+mbid+'/relationships'
    out=[]
    for url in links:
        result=classify(url)
        if not result:continue
        service,purpose=result
        ident=external_id(url)
        if ident and entity.get(ident[0]) and entity[ident[0]]!=ident[1]:continue
        out.append(dict(zip(FIELDS,[entity['entity_id'],service,purpose,'direct',url,day,'MusicBrainz URL関係: '+source+'（配信地域・接続状態は別途確認）'])))
    return out

def merge(old,new):
    rows={(r['entity_id'],r['url']):r for r in old}
    for r in new:rows.setdefault((r['entity_id'],r['url']),r)
    return list(rows.values())

@collection_policy.paused
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--limit',type=int,default=12)
    args=parser.parse_args()
    entities=[e for e in registry()['entities'] if e['entity_type'] in ('person','group') and UUID.fullmatch(e.get('mbid',''))]
    path=ROOT/'data/v1/external_links.csv'
    with path.open(encoding='utf8',newline='') as f:old=list(csv.DictReader(f))
    # Least recently attempted first; unsuccessful identity checks do not block other artists.
    state_path=ROOT/'data/link_verify_state.json'
    state=json.loads(state_path.read_text()) if state_path.exists() else {}
    day=date.today().isoformat()
    fetcher=Fetcher(cache_dir=ROOT/'.ext-cache'/'url-relations'/date.today().strftime('%G-%V'))
    new=[];report=[]
    for e in sorted(entities,key=lambda x:(state.get(x['entity_id'],''),x['entity_id']))[:max(0,min(args.limit,24))]:
        try:
            doc=fetcher.fetch('musicbrainz','https://musicbrainz.org/ws/2/artist/'+e['mbid']+'?'+urlencode({'inc':'url-rels','fmt':'json'}))
            rows=verified_rows(e,doc,day);new.extend(rows)
            state[e['entity_id']]=datetime.now(timezone.utc).isoformat()
            report.append({'entity_id':e['entity_id'],'links':len(rows)})
        except (RateStopped,OSError,ValueError,KeyError,TypeError) as exc:
            state[e['entity_id']]=datetime.now(timezone.utc).isoformat()
            report.append({'entity_id':e['entity_id'],'status':'partial','error':str(exc)[:200]})
            break
    merged=merge(old,new)
    result={'new_links':len(merged)-len(old),'report':report}
    reports=ROOT/'reports';reports.mkdir(exist_ok=True)
    (reports/'link-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
    if args.apply and report:
        if merged!=old:
            temp=path.with_suffix('.tmp')
            with temp.open('w',encoding='utf8',newline='') as f:
                w=csv.DictWriter(f,FIELDS,lineterminator='\n');w.writeheader();w.writerows(merged)
            temp.replace(path)
        temp=state_path.with_suffix('.tmp')
        temp.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        temp.replace(state_path)
    # Remote failure is partial; local validation and write failures still fail the job.
if __name__=='__main__':main()
