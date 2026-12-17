"""Weekly public metadata scan. Preview by default; never remove a catalogue row."""
import csv
import json
import os
import re
import time
import argparse
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from search import table, index, sources as channel_registry
from ia_collect import query, matches

HERE = Path(__file__).resolve().parent
FIELDS = 'video_id channel section original_title published'.split()


def channels():
    return [(r['channel_id'],r['channel'],r['section'])
            for r in channel_registry().values()]


def request(url):
    for attempt in range(3):
        try:
            with urlopen(url,timeout=12) as response:
                body=response.read(4000001)
            if len(body)>4000000 or b'<!DOCTYPE' in body.upper():
                raise ValueError('Unexpected response')
            return body
        except OSError:
            if attempt==2:
                raise
            time.sleep(2**attempt)


def youtube(cid,key='',fetch=request,pages=3):
    if not key:
        root=ET.fromstring(fetch('https://www.youtube.com/feeds/videos.xml?channel_id='+cid))
        if root.findtext('{*}channelId') not in (cid,cid[2:]):
            raise ValueError('Wrong feed')
        return [(e.findtext('{*}videoId'),e.findtext('{*}title'),e.findtext('{*}published'))
                for e in root.findall('{*}entry')], 'feed-window'
    rows=[]
    token=''
    for _ in range(pages):
        params=dict(part='snippet',playlistId='UU'+cid[2:],key=key,maxResults=50)
        if token:
            params['pageToken']=token
        obj=json.loads(fetch('https://www.googleapis.com/youtube/v3/playlistItems?'+urlencode(params)))
        for item in obj['items']:
            s=item['snippet']
            if s['channelId']!=cid:
                raise ValueError('Wrong channel')
            rows.append((s['resourceId']['videoId'],s['title'],s['publishedAt']))
        token=obj.get('nextPageToken')
        if not token:
            return rows,'complete'
    return rows,'truncated'


def archive(terms,fetch=request):
    params={'q':query(terms,'creator'),'rows':100,'output':'json',
            'sort[]':'addeddate desc','fl[]':['identifier','creator','title','addeddate']}
    resp=json.loads(fetch('https://archive.org/advancedsearch.php?'+urlencode(params,doseq=True)))['response']
    docs=resp['docs']
    return [d for d in docs if list(matches(d,terms,'creator'))], ('truncated' if resp['numFound']>len(docs) else 'complete')


def live_archive(terms, fetch=request):
    phrases = ' OR '.join('"' + t.replace('"',' ').replace('\\',' ') + '"' for t in terms)
    q = 'mediatype:etree AND creator:(' + phrases + ')'
    params = {'q':q,'rows':100,'output':'json','sort[]':'addeddate desc',
              'fl[]':['identifier','creator','title','date','collection','mediatype','addeddate']}
    resp = json.loads(fetch('https://archive.org/advancedsearch.php?'+urlencode(params,doseq=True)))['response']
    docs = resp['docs']
    return [d for d in docs if d.get('mediatype')=='etree' and list(matches(d,terms,'creator'))], ('truncated' if resp['numFound']>len(docs) else 'complete')


def scan(sources,known,get):
    new={}
    status=[]
    for cid,name,section in sources:
        try:
            rows,state=get(cid)
            batch={}
            for vid,title,date in rows:
                if not re.fullmatch(r'[a-zA-Z0-9_-]{11}',vid or '') or not title or not date:
                    raise ValueError('Incomplete item')
                if vid not in known and vid not in new and title not in ('Private video','Deleted video'):
                    batch[vid]=dict(zip(FIELDS,[vid,name,section,title,date]))
            new.update(batch)
            status.append([name,state,len(batch)])
        except (OSError,ValueError,KeyError,TypeError,ET.ParseError) as exc:
            # Never include the request URL; API requests can contain a private key.
            status.append([name,'error-'+type(exc).__name__,0])
    return list(new.values()),status


def apply(rows,path=HERE/'data/updates.csv'):
    with path.open(encoding='utf8',newline='') as f:
        existing=list(csv.DictReader(f))
    by_id={row['video_id']:row for row in existing}
    for row in rows:
        by_id.setdefault(row['video_id'],row)
    if len(by_id)==len(existing):
        return
    temp=path.with_suffix('.tmp')
    with temp.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,FIELDS,lineterminator='\n')
        writer.writeheader()
        writer.writerows(by_id.values())
    temp.replace(path)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--apply',action='store_true',help='append new YouTube IDs locally')
    p.add_argument('--state',action='store_true',help='retain previously seen IDs in .weekly')
    args=p.parse_args()
    state_dir=HERE/'.weekly'
    saved=state_dir/'updates.csv'
    seen=state_dir/'archive.json'
    previous=set()
    if args.state and args.apply:
        state_dir.mkdir(exist_ok=True)
        if saved.exists():
            old=index()[0]
            with saved.open(encoding='utf8',newline='') as f:
                apply([r for r in csv.DictReader(f) if r['video_id'] not in old])
        if seen.exists():
            previous.update(json.loads(seen.read_text()))
    known,_,_,ia=index()
    rows,status=scan(channels(),known,lambda cid:youtube(cid,os.getenv('YOUTUBE_API_KEY')))
    candidates={}
    terms=list(dict.fromkeys(x['name_text'] for x in table('v1/names')))
    for i in range(0,len(terms),15):
        try:
            docs,state=archive(terms[i:i+15])
            for d in docs:
                ident=d['identifier']
                if ident not in ia and ident not in previous and re.fullmatch('[a-zA-Z0-9._-]+',ident):
                    candidates[ident]=d
            status.append(['IA '+str(i//15+1),state,len(docs)])
            live,state=live_archive(terms[i:i+15])
            for d in live:
                ident=d['identifier']
                if ident not in ia and ident not in previous and re.fullmatch('[a-zA-Z0-9._-]+',ident):
                    candidates[ident]=dict(d, candidate_kind='live_archive')
            status.append(['IA live '+str(i//15+1),state,len(live)])
        except (OSError,ValueError,KeyError,TypeError) as exc:
            status.append(['IA '+str(i//15+1),'error-'+type(exc).__name__,0])
    out=HERE/'reports'
    out.mkdir(exist_ok=True)
    now=datetime.now(timezone.utc).isoformat()
    (out/'scan.json').write_text(json.dumps(dict(utc=now,youtube=rows,archive=candidates,
        status=status),ensure_ascii=False,indent=2),encoding='utf8')
    lines=['# 音盤発掘室 週報',now,'',f'未収録の投稿 {len(rows)} 件 / IA 未照合候補 {len(candidates)} 件',
           '初回は既存の未収録分を含みます。feed-window は直近分のみ、truncated は取得上限。失敗時は差分不明。','']
    lines.extend(f'- {name} · {state} · {count} 件' for name,state,count in status)
    lines.extend('- https://youtu.be/'+row['video_id'] for row in rows)
    lines.extend('- https://archive.org/details/'+key for key in candidates)
    (out/'weekly.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(lines[3])
    if args.apply:
        apply(rows)
        if args.state:
            saved.write_bytes((HERE/'data/updates.csv').read_bytes())
            seen.write_text(json.dumps(sorted(previous.union(candidates))))
    if any(state.startswith('error') for _,state,_ in status):
        raise SystemExit('Some sources failed. See reports/weekly.md')


if __name__=='__main__':
    main()
