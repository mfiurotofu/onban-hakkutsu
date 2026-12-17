"""Compare Discogs track sequences to already evidenced Bandcamp works.
A match identifies a work, never a pressing. Keep the two source URLs.
"""
import collection_policy
import json
from pathlib import Path
from collections import defaultdict
from registry import registry
from reconcile_identities import read,write
from reconcile_works import normalized
from web_collect import bandcamp_release
from ext_match import Fetcher,RateStopped
from datetime import date
ROOT=Path(__file__).resolve().parent
FIELDS='work_id release_id source_url track_count checked_at'.split()
def match_tracks(a,b):
    a=[normalized(x) for x in a];b=[normalized(x) for x in b]
    return len(a)>=3 and len(set(a))>=3 and all(a) and a==b
@collection_policy.paused
def main():
    base=ROOT/'data/v1';d=registry();ids={e['entity_id']:e for e in d['entities']}
    owners=defaultdict(set)
    for r in d['entity_links']:
        if r['predicate']=='has_work':owners[r['object_id']].add(r['subject_id'])
    credits=defaultdict(set)
    for r in read(base/'discogs_credits.csv'):
        if r['role']=='Main artist':credits[r['release_id']].add(r['artist_id'])
    tracks=defaultdict(list)
    for r in read(base/'discogs_tracks.csv'):tracks[r['release_id']].append(r['title'])
    cat=read(base/'discogs_catalog.csv');path=base/'discogs_work_matches.csv';old=read(path)
    from reconcile_works import bandcamp_album
    day=date.today().isoformat();fetch=Fetcher(cache_dir=ROOT/'.ext-cache'/'discogs-match'/day)
    report=[];new=[]
    for w in read(base/'web_items.csv'):
        wid=w['entity_id']
        if ids.get(wid,{}).get('status')!='confirmed' or ids[wid]['entity_type']!='work' or not bandcamp_album(w['url']) or len(owners[wid])!=1:continue
        artist=ids[next(iter(owners[wid]))];aid=artist['discogs_id']
        candidates={r['release_id'] for r in cat if aid and credits[r['release_id']]=={aid} and normalized(r['title'])==normalized(w['title']) and tracks[r['release_id']]}
        if not candidates:continue
        try:
            title,name,_,raw=bandcamp_release(fetch.fetch_text('bandcamp',w['url']),w['url'])
            if normalized(title)!=normalized(w['title']) or normalized(name) not in {normalized(n) for n in artist['labels']}:continue
            for rid in sorted(candidates):
                if match_tracks(tracks[rid],[t['title'] for t in raw]):
                    new.append(dict(zip(FIELDS,[wid,rid,w['url'],str(len(raw)),day])))
        except (RateStopped,OSError,ValueError,KeyError,TypeError) as exc:report.append(str(exc)[:150]);break
    combined={(r['work_id'],r['release_id'],r['source_url']):r for r in old+new}
    byrelease=defaultdict(set)
    for r in combined.values():byrelease[r['release_id']].add(r['work_id'])
    rows=[r for r in combined.values() if len(byrelease[r['release_id']])==1]
    write(path,rows,FIELDS);print(json.dumps({'matches':len(rows),'errors':report},ensure_ascii=False))
if __name__=='__main__':main()
