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
from search import sources, index, table
from registry import registry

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

def archive_queries(data, catalog, candidates, credits=(), official=(), graph=(), release_credits=()):
    artists={e['entity_id']:e for e in data['entities'] if e['entity_type'] in ('person','group')}
    discogs={e['discogs_id']:e for e in artists.values() if e.get('discogs_id')}
    names=[e['display_name'] for e in artists.values()]
    names.extend(n for e in artists.values() for n in e.get('labels',[]))
    names.extend(c.get('artist_candidate','') for c in candidates.values())
    works=[e['display_name']+' '+r['title'] for r in catalog
           if r['role']=='Main' and (e:=discogs.get(r['artist_id'])) and r['title']]
    works.extend(artists[r['entity_id']]['display_name']+' '+r['title']
                 for r in data['albums'] if r['entity_id'] in artists and r['title'])
    titles={r['release_id']:r['title'] for r in catalog if r['title']}
    for c in credits:
        name=c.get('name','').strip()
        if name:
            names.append(name)
            if titles.get(c['release_id']):works.append(name+' '+titles[c['release_id']])
    for c in [*official,*release_credits]:
        name=c.get('credited_name','').strip()
        if name:
            names.append(name)
            title=c.get('release_title','')
            if not title:
                work=next((e for e in data['entities'] if e['entity_id']==c.get('work_id')),None)
                title=work['display_name'] if work else ''
            if title:works.append(name+' '+title)
    for r in graph:
        if r['kind'] in ('co_credit','artist_relation','identity_candidate'):
            names.append(r['title'])
    return list(dict.fromkeys(n.strip() for n in names if n.strip())), list(dict.fromkeys(w.strip() for w in works if w.strip()))

def rotating_query(values, now):
    if not values:return []
    # Stable ordering, independent of popularity and user history.
    values=sorted(set(values))
    return [values[(now.date().toordinal()*24+now.hour)%len(values)]]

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
            for cid,v in evidence.items() if len(v['videos'])>=2}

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
    if len(ids)<3:
        return None
    videos=api(key,'videos',fetch,part='snippet,status',id=','.join(ids))['items']
    valid=[x for x in videos if x['id'] in ids and x['snippet'].get('channelId')==cid and x['status'].get('privacyStatus')=='public']
    music=[x for x in valid if x['snippet'].get('categoryId')=='10']
    # Treat missing metadata as unknown. Require two music posts and half the sample.
    if len(music)<2 or len(music)*2 < len(ids):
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
    known=sources();videos,_,credits,_=index()
    with SEEDS.open(encoding='utf8',newline='') as f:
        queries=[r['query'] for r in csv.DictReader(f)]
    now=datetime.now(timezone.utc)
    names,works=archive_queries(registry(),table('v1/discogs_catalog'),credits,
                               table('v1/discogs_credits'),table('v1/source_credits'),
                               table('v1/mb_graph'),table('v1/work_release_credits'))
    queries=list(dict.fromkeys(rotating_query(names,now)+rotating_query(works,now)+hourly_queries(queries,now)[:1]))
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
