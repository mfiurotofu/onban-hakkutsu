"""Discover new public YouTube music sources from explicit editorial queries.
Preview by default. Automatic sources are marked unreviewed; no user profiles,
subscriber counts, view counts, or recommendations are used.
"""
import argparse
import csv
import hashlib
import json
import os
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from sync import apply, FIELDS
from search import sources, index

ROOT = Path(__file__).resolve().parent
SEEDS = ROOT/'data/channel_queries.csv'
PROVENANCE = ROOT/'data/discovered_sources.csv'
SOURCE_FIELDS = ['channel_id','channel','section']
PROVENANCE_FIELDS = ['channel_id','channel','discovered_at','queries','sample_count','music_count','status']
CID = re.compile(r'UC[A-Za-z0-9_-]{22}')
VID = re.compile(r'[A-Za-z0-9_-]{11}')
SECTION = '自動発見・未精査'
SEARCHES_PER_RUN = 3
CANDIDATES_PER_RUN = 12

def request(url):
    # No automatic retries: each search request consumes daily quota,
    # including invalid requests. Never retry quota errors blindly.
    with urlopen(url, timeout=20) as response:
        data = response.read(4000001)
    if len(data)>4000000:
        raise ValueError('Unexpected response size')
    return data

def hourly_queries(queries, now):
    queries = list(dict.fromkeys(q.strip() for q in queries if q.strip()))
    if not queries:
        return []
    # Rotate across the entire editorial list; advance one position daily
    # so that the same query does not always share the same neighbours.
    n = len(queries)
    offset = (now.hour * SEARCHES_PER_RUN + now.date().toordinal()) % n
    return (queries + queries)[offset:offset+min(SEARCHES_PER_RUN,n)]

def api(key, endpoint, fetch=request, **params):
    return json.loads(fetch('https://www.googleapis.com/youtube/v3/'+endpoint+'?'+urlencode(dict(params,key=key))))

def discover(key, queries, known, fetch=request):
    evidence = defaultdict(lambda: {'queries':set(),'videos':set()})
    for query in queries:
        result = api(key,'search',fetch,part='snippet',type='video',videoCategoryId='10',q=query,maxResults=50)
        for item in result['items']:
            s = item['snippet']
            cid,vid = s.get('channelId',''),item.get('id',{}).get('videoId','')
            if CID.fullmatch(cid) and VID.fullmatch(vid) and cid not in known:
                evidence[cid]['queries'].add(query)
                evidence[cid]['videos'].add(vid)
    return {cid:{'queries':sorted(v['queries']),'videos':sorted(v['videos'])}
            for cid,v in evidence.items() if len(v['queries'])>=2 and len(v['videos'])>=3}

def examine(key,cid,evidence,fetch=request):
    data=api(key,'channels',fetch,part='snippet,contentDetails',id=cid)['items']
    if len(data)!=1 or data[0]['id']!=cid:
        return None
    name=data[0]['snippet'].get('title','').strip()
    if not name or name.endswith(' - Topic'):
        return None
    uploads=data[0]['contentDetails']['relatedPlaylists']['uploads']
    recent=api(key,'playlistItems',fetch,part='contentDetails',playlistId=uploads,maxResults=20)['items']
    ids=list(dict.fromkeys(x['contentDetails']['videoId'] for x in recent if VID.fullmatch(x['contentDetails']['videoId'])))
    if len(ids)<8:
        return None
    videos=api(key,'videos',fetch,part='snippet,status',id=','.join(ids))['items']
    valid=[x for x in videos if x['id'] in ids and x['snippet'].get('channelId')==cid and x['status'].get('privacyStatus')=='public']
    music=[x for x in valid if x['snippet'].get('categoryId')=='10']
    # Treat missing metadata as unknown, not music. At least 80% music in sample.
    if len(music)*5 < len(ids)*4:
        return None
    return {'channel_id':cid,'channel':name,'section':SECTION,'queries':evidence['queries'],
            'sample_count':len(ids),'music_count':len(music),'posts':[
              dict(zip(FIELDS,[x['id'],name,SECTION,x['snippet']['title'],x['snippet']['publishedAt']]))
              for x in music if x['snippet'].get('title') and x['snippet'].get('publishedAt')]}

def append_csv(path, fields, rows):
    with path.open(encoding='utf8',newline='') as f:
        old=list(csv.DictReader(f))
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fields,lineterminator='\n',extrasaction='ignore')
        writer.writeheader()
        writer.writerows(old+rows)
    tmp.replace(path)

def enroll(candidates, known, known_videos, limit=3):
    known_names=set(known)
    known_ids={r['channel_id'] for r in known.values()}
    seen=set(known_videos)
    enrolled,posts=[],[]
    for row in candidates:
        if len(enrolled)>=limit:
            break
        if row['channel_id'] in known_ids or row['channel'] in known_names:
            continue
        new=[x for x in row['posts'] if x['video_id'] not in seen]
        if not new:
            continue
        enrolled.append(row)
        posts.extend(new)
        seen.update(x['video_id'] for x in new)
        known_names.add(row['channel']);known_ids.add(row['channel_id'])
    return enrolled,posts

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true',help='append qualified sources and their sampled music posts')
    args=parser.parse_args()
    key=os.getenv('YOUTUBE_API_KEY')
    if not key:
        print('YOUTUBE_API_KEY not configured; discovery skipped (no change).')
        return
    known=sources();videos=index()[0]
    with SEEDS.open(encoding='utf8',newline='') as f:
        queries=[r['query'] for r in csv.DictReader(f)]
    now=datetime.now(timezone.utc)
    queries=hourly_queries(queries,now)
    if not queries:
        print('No discovery queries configured.')
        return
    slot=now.strftime('%Y-%m-%dT%H')
    try:
        evidence=discover(key,queries,{r['channel_id'] for r in known.values()})
        ordered=sorted(evidence,key=lambda cid:hashlib.sha256((slot+cid).encode()).hexdigest())
        candidates=[]
        for cid in ordered[:CANDIDATES_PER_RUN]:
            result=examine(key,cid,evidence[cid])
            if result:
                candidates.append(result)
        enrolled,posts=enroll(candidates,known,videos)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        # Request URLs may contain credentials. Do not log exception details.
        raise SystemExit('Discovery failed: '+type(exc).__name__) from None
    out=ROOT/'reports';out.mkdir(exist_ok=True)
    (out/'channel-discovery.json').write_text(json.dumps({'queries':queries,'qualified':candidates,'selected':[x['channel_id'] for x in enrolled]},ensure_ascii=False,indent=2),encoding='utf8')
    if args.apply and enrolled:
        append_csv(ROOT/'data/sources.csv',SOURCE_FIELDS,enrolled)
        append_csv(PROVENANCE,PROVENANCE_FIELDS,[dict(x,discovered_at=now.date().isoformat(),queries=json.dumps(x['queries'],ensure_ascii=False),status='unreviewed') for x in enrolled])
        apply(posts)
    print('Qualified:',len(candidates),'Selected:',len(enrolled),'New sample posts:',len(posts))

if __name__=='__main__':
    main()
