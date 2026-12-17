"""Investigate an unregistered public music URL; generate candidates, not confirmed data."""
import argparse
import csv
import json
import os
import re
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, urlsplit, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from resolve_url import parse_url
from registry import registry, fold
from web_collect import bandcamp_release

ROOT=Path(__file__).resolve().parent
FIELDS=['input_url','service','title','artist','candidate_kind','candidate_id','candidate_title','candidate_artist','evidence_url','retrieved_at','status']
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch(url, as_json=True, token=None):
    # The caller constructs API endpoints or a validated Bandcamp release URL.
    u=urlsplit(url)
    h=u.hostname or ''
    if u.scheme!='https' or u.username or u.password or u.port or not (h in ('archive.org','www.youtube.com','musicbrainz.org','api.discogs.com','soundcloud.com') or re.fullmatch(r'[a-z0-9-]+\.bandcamp\.com',h)):
        raise ValueError('Unsupported host')
    headers={'User-Agent':'OnbanHakkutsu/1.0 (https://github.com/mfiurotofu/onban-hakkutsu)'}
    if token and h=='api.discogs.com':
        headers['Authorization']='Discogs token='+token
    with build_opener(NoRedirect()).open(Request(url,headers=headers),timeout=25) as response:
        body=response.read(4000001)
    if len(body)>4000000:
        raise ValueError('Oversized response')
    return json.loads(body) if as_json else body.decode('utf8','replace')

def text(value):
    if isinstance(value,list): return ' / '.join(str(x) for x in value if isinstance(x,str))
    return value if isinstance(value,str) else ''

def metadata(raw,read=fetch):
    parsed=parse_url(raw)
    if not parsed: raise ValueError('Unsupported URL')
    service,key=parsed
    if service=='youtube':
        url='https://www.youtube.com/watch?v='+key
        d=read('https://www.youtube.com/oembed?'+urlencode({'url':url,'format':'json'}))
        # uploader is not performer
        return dict(service=service,url=url,title=text(d.get('title')),artist='',uploader=text(d.get('author_name')))
    if service=='archive':
        if not re.fullmatch(r'[A-Za-z0-9_.-]+',key): raise ValueError('Invalid identifier')
        d=read('https://archive.org/metadata/'+quote(key,safe='')).get('metadata',{})
        return dict(service=service,url='https://archive.org/details/'+key,title=text(d.get('title')),artist=text(d.get('creator')),date=text(d.get('date')))
    if service=='bandcamp':
        u=urlsplit(key)
        if not re.fullmatch(r'[a-z0-9-]+\.bandcamp\.com',u.hostname or '') or not re.fullmatch(r'/(album|track)/[a-zA-Z0-9_-]+',u.path): raise ValueError('Invalid release URL')
        title,artist,published,tracks=bandcamp_release(read(key,False),key)
        return dict(service=service,url=key,title=title,artist=artist,date=published,tracks=tracks)
    if service=='discogs' and key[0] in ('release','master'):
        token=os.environ.get('DISCOGS_TOKEN')
        if not token: raise ValueError('DISCOGS_TOKEN required')
        typ,ident=key
        d=read('https://api.discogs.com/'+typ+'s/'+ident,token=token)
        return dict(service=service,url='https://www.discogs.com/'+typ+'/'+ident,title=text(d.get('title')),artist=' / '.join(x.get('name','') for x in d.get('artists',[])),date=str(d.get('year','')),tracks=[{'title':t.get('title',''),'position':t.get('position','')} for t in d.get('tracklist',[])])
    if service=='musicbrainz' and key[0]=='release-group':
        d=read('https://musicbrainz.org/ws/2/release-group/'+key[1]+'?inc=artist-credits&fmt=json')
        return dict(service=service,url='https://musicbrainz.org/release-group/'+key[1],title=text(d.get('title')),artist=''.join(x.get('name','')+x.get('joinphrase','') for x in d.get('artist-credit',[])),date=text(d.get('first-release-date')))
    raise ValueError('Metadata lookup not implemented for this URL type')

def investigate(meta,data,read=fetch):
    title,artist=meta.get('title',''),meta.get('artist','')
    if not title: raise ValueError('No title returned')
    result=[]
    def add(kind,ident,t,a,url):
        result.append(dict(zip(FIELDS,[meta['url'],meta['service'],title,artist,kind,ident,t,a,url,date.today().isoformat(),'unreviewed'])))
    if artist:
        for e in data['entities']:
            if e['entity_type'] in ('person','group') and any(fold(artist)==fold(n) for n in e['labels']):
                add('local-artist',e['entity_id'],e['display_name'],artist,meta['url'])
    # Search MB using title and performer when available. No automatic approval.
    def literal(v): return '"'+v.replace('\\',' ').replace('"',' ')+'"'
    q='releasegroup:'+literal(title)
    if artist: q+=' AND artist:'+literal(artist)
    d=read('https://musicbrainz.org/ws/2/release-group?'+urlencode({'query':q,'fmt':'json','limit':10}))
    for r in d.get('release-groups',[]):
        ident=r.get('id','')
        if re.fullmatch(r'[0-9a-f-]{36}',ident):
            add('musicbrainz-release-group',ident,r.get('title',''),''.join(x.get('name','')+x.get('joinphrase','') for x in r.get('artist-credit',[])),'https://musicbrainz.org/release-group/'+ident)
    if not result: add('metadata-only','',title,artist,meta['url'])
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    args=parser.parse_args()
    meta=metadata(args.url)
    time.sleep(1.1)
    try: rows=investigate(meta,registry())
    except (OSError,ValueError,KeyError):
        # Preserve source metadata even if candidate search fails.
        rows=[dict(zip(FIELDS,[meta['url'],meta['service'],meta['title'],meta.get('artist',''),'metadata-only','',meta['title'],meta.get('artist',''),meta['url'],date.today().isoformat(),'unreviewed']))]
    out=ROOT/'.research-cache'
    out.mkdir(exist_ok=True)
    path=out/'url_proposals.csv'
    existing=[]
    if path.exists():
        with path.open(encoding='utf8',newline='') as f: existing=list(csv.DictReader(f))
    by_key={(r['input_url'],r['candidate_kind'],r['candidate_id']):r for r in existing+rows}
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,FIELDS);w.writeheader();w.writerows(by_key.values())
    print(json.dumps({'metadata':meta,'candidates':rows},ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
