"""Discover albums from already reconciled Bandcamp artist profiles.
Register the source itself, not an inferred MusicBrainz identity.
"""
import collection_policy
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from ext_match import Fetcher, RateStopped
from registry import registry
from reconcile_identities import read, write
from reconcile_works import bandcamp_album, normalized
from web_collect import bandcamp_releases, bandcamp_release

ROOT=Path(__file__).resolve().parent
FIELDS='item_id source entity_id title artist release_title url checked_at note'.split()
def profile(url):
    try:
        u=urlsplit(url)
        return u.scheme=='https' and not u.username and not u.password and not u.port and not u.query and not u.fragment and bool(re.fullmatch(r'[a-z0-9-]+\.bandcamp\.com',u.hostname or '')) and u.path in ('','/','/music')
    except ValueError:return False

def candidates(html,url):
    host=urlsplit(url).hostname
    return sorted({x.rstrip('/') for x in bandcamp_releases(html,url) if bandcamp_album(x) and urlsplit(x).hostname==host})

def source_row(url,entity,metadata,day):
    title,artist,_,tracks=metadata
    if not title or normalized(artist) not in {normalized(n) for n in entity['labels'] if n} or not tracks:return None
    return dict(zip(FIELDS,['bc-'+hashlib.sha256(url.encode()).hexdigest()[:24],'Bandcamp',entity['entity_id'],title,artist,title,url,day,'登録済みBandcamp名義ページから発見。原資料の名義・題名を照合。作品グループ・版の照合は別工程。']))

@collection_policy.paused
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--apply',action='store_true');p.add_argument('--limit',type=int,default=4)
    args=p.parse_args();d=registry();base=ROOT/'data/v1'
    ids={e['entity_id']:e for e in d['entities']}
    path=base/'web_items.csv';rows=read(path)
    known={x['url'].rstrip('/') for x in rows}
    links=read(base/'external_links.csv')
    jobs=[x for x in links if x['service']=='Bandcamp' and x['kind']=='direct' and x['checked_at'] and profile(x['url']) and ids.get(x['entity_id'],{}).get('entity_type') in ('person','group')]
    state_path=ROOT/'data/album_discovery_state.json'
    state=json.loads(state_path.read_text()) if state_path.exists() else {}
    now=datetime.now(timezone.utc).isoformat();day=now[:10]
    f=Fetcher(cache_dir=ROOT/'.ext-cache'/'bandcamp-discovery'/day)
    reports=[];added=[];remaining=max(0,min(args.limit,8))
    for link in sorted(jobs,key=lambda x:(state.get('profile:'+x['url'],''),x['url']))[:2]:
        if not remaining:break
        url=link['url'];entity=ids[link['entity_id']]
        try:
            urls=candidates(f.fetch_text('bandcamp',url.rstrip('/')+'/music' if urlsplit(url).path in ('','/') else url),url)
            todo=sorted((x for x in urls if x not in known),key=lambda x:(state.get(x,''),x))
            for album in todo[:remaining]:
                remaining-=1
                row=source_row(album,entity,bandcamp_release(f.fetch_text('bandcamp',album),album),day)
                state[album]=now
                if row:
                    added.append(row);known.add(album)
                reports.append({'url':album,'status':'source_registered' if row else 'artist_or_metadata_mismatch'})
            state['profile:'+url]=now
        except (RateStopped,OSError,ValueError,KeyError,TypeError) as exc:
            reports.append({'url':url,'status':'source_unavailable','error':str(exc)[:200]})
            break
    result={'profiles':len(jobs),'new_sources':len(added),'results':reports}
    report=ROOT/'reports';report.mkdir(exist_ok=True)
    (report/'album-discovery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
    if args.apply:
        if added:write(path,rows+added,FIELDS)
        if reports:
            temp=state_path.with_suffix('.tmp');temp.write_text(json.dumps(state,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8');temp.replace(state_path)
if __name__=='__main__':main()
