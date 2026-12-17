"""Bounded HTTP status observations for curated public links; never deletes a source."""
import argparse
import csv
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from search import table

ROOT=Path(__file__).resolve().parent
FIELDS=['url','state','http_status','checked_at']
ALLOWED={'archive.org','musicbrainz.org','www.discogs.com','discogs.com','pitchfork.com','www.hacohaco.net','hacohaco.net','trouserpress.com','www.albumoftheyear.org','tobirarecords.com','note.com','www.livefans.jp','moderoom.fascination.co.jp'}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl): return None

def allowed(url):
    try:
        u=urlsplit(url)
        return u.scheme=='https' and not u.username and not u.password and not u.port and (u.hostname in ALLOWED or (u.hostname or '').endswith('.bandcamp.com'))
    except ValueError:
        return False

def state(code):
    if 200<=code<300:return 'ok'
    if code in (404,410):return 'missing'
    if code in (401,403,429):return 'restricted'
    if 300<=code<400:return 'redirect'
    return 'unknown'

def probe(url):
    if not allowed(url):raise ValueError('Host not supported')
    try:
        with build_opener(NoRedirect()).open(Request(url,method='HEAD',headers={'User-Agent':'OnbanHakkutsu/1.0 (link metadata audit)'}),timeout=12) as r: code=r.status
    except HTTPError as e:code=e.code
    except (URLError,OSError):code=0
    return {'url':url,'state':state(code),'http_status':str(code) if code else '', 'checked_at':date.today().isoformat()}

def targets():
    urls=set()
    for name in ('external_links','documents','reading','releases','concert_references','concerts','concert_sources','web_items'):
        for row in table('v1/'+name):
            if row.get('kind')=='search':continue
            for field in ('url','source_url','evidence_url'):
                u=row.get(field,'')
                if allowed(u):urls.add(u)
    return sorted(urls)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--limit',type=int,default=24)
    p.add_argument('--apply',action='store_true')
    args=p.parse_args()
    path=ROOT/'data/v1/link_checks.csv'
    with path.open(encoding='utf8',newline='') as f:old={r['url']:r for r in csv.DictReader(f)}
    urls=sorted(targets(),key=lambda u:(old.get(u,{}).get('checked_at',''),u))
    stopped=set()
    count=0
    for u in urls:
        if count>=max(0,min(args.limit,60)):break
        host=urlsplit(u).hostname
        if host in stopped:continue
        row=probe(u);count+=1
        print(row['state'],u)
        old[u]=row
        if row['http_status'] in ('403','429','503'):stopped.add(host)
        time.sleep(1.2)
    if args.apply:
        tmp=path.with_suffix('.tmp')
        with tmp.open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,FIELDS,lineterminator='\n');w.writeheader();w.writerows(old[u] for u in sorted(old))
        tmp.replace(path)

if __name__=='__main__':main()
