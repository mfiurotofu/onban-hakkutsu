"""Collect explicit release credits and structured official discographies."""
import collection_policy
import argparse, os, re, json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from html.parser import HTMLParser
from ext_match import Fetcher, RateStopped
from reconcile_identities import read, write
from registry import registry
ROOT=Path(__file__).resolve().parent
FIELDS='entity_id source source_url release_title credited_name role external_id checked_at'.split()
def discogs_release(url):
    u=urlsplit(url)
    m=re.fullmatch(r'/release/(\d+)(?:-[^/]+)?/?',u.path)
    return m.group(1) if u.scheme=='https' and u.netloc in ('www.discogs.com','discogs.com') and m else ''
def discogs_rows(entity,rid,doc,day):
    if str(doc.get('id'))!=rid:raise ValueError('release ID mismatch')
    out=[]
    for a in doc.get('extraartists',[]):
        if a.get('name') and a.get('role'):
            out.append(dict(zip(FIELDS,[entity,'Discogs','https://www.discogs.com/release/'+rid,doc.get('title',''),a['name'],a['role']+(' ('+a['tracks']+')' if a.get('tracks') else ''),str(a.get('id') or ''),day])))
    return out
class Structured(HTMLParser):
    def __init__(self):
        super().__init__();self.active=False;self.buf=[];self.docs=[]
    def handle_starttag(self,tag,attrs):
        if tag=='script' and dict(attrs).get('type')=='application/ld+json':self.active=True;self.buf=[]
    def handle_data(self,data):
        if self.active:self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=='script' and self.active:
            self.active=False
            try:self.docs.append(json.loads(''.join(self.buf)))
            except ValueError:pass
def objects(x):
    if isinstance(x,dict):
        yield x
        for v in x.values():yield from objects(v)
    elif isinstance(x,list):
        for v in x:yield from objects(v)
def official_rows(entity,url,html,names,day):
    from reconcile_works import normalized
    parser=Structured();parser.feed(html);out=[]
    for obj in objects(parser.docs):
        typ=obj.get('@type',[])
        if 'MusicAlbum' not in ([typ] if isinstance(typ,str) else typ):continue
        a=obj.get('byArtist',{})
        if not isinstance(a,dict) or normalized(a.get('name')) not in {normalized(n) for n in names}:continue
        title=obj.get('name')
        if not isinstance(title,str) or not title:continue
        out.append(dict(zip(FIELDS,[entity,'Official',url,title,a['name'],'byArtist','',day])))
        for role in ('producer','composer','contributor','lyricist'):
            people=obj.get(role,[])
            for person in people if isinstance(people,list) else [people]:
                if isinstance(person,dict) and isinstance(person.get('name'),str):
                    out.append(dict(zip(FIELDS,[entity,'Official',url,title,person['name'],role,'',day])))
    return out
@collection_policy.paused
def main():
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');p.add_argument('--limit',type=int,default=4);args=p.parse_args()
    base=ROOT/'data/v1';path=base/'source_credits.csv';old=read(path)
    catalog=registry()
    ids={e['entity_id']:e for e in catalog['entities']}
    statepath=ROOT/'data/credit_state.json';state=json.loads(statepath.read_text()) if statepath.exists() else {}
    day=date.today().isoformat();f=Fetcher(cache_dir=ROOT/'.ext-cache'/'credits'/day)
    jobs=[];report=[];new=[]
    for r in read(base/'external_links.csv'):
        if r['kind']!='direct' or not r['checked_at']:continue
        rid=discogs_release(r['url'])
        if rid and ids.get(r['entity_id'],{}).get('entity_type')=='work' and os.environ.get('DISCOGS_TOKEN'):jobs.append((r,rid))
        elif r['service'] in ('公式','Haco公式','日本コロムビア') and urlsplit(r['url']).netloc in ('www.hacohaco.net','www.sonymusic.co.jp','columbia.jp','metrofarce.jimdofree.com','toyromusic.com') and ids.get(r['entity_id'],{}).get('entity_type') in ('person','group'):jobs.append((r,''))
    for r,rid in sorted(jobs,key=lambda j:(state.get(j[0]['url'],''),j[0]['url']))[:max(0,min(args.limit,8))]:
        try:
            if rid:rows=discogs_rows(r['entity_id'],rid,f.fetch('discogs','https://api.discogs.com/releases/'+rid,{'Authorization':'Discogs token='+os.environ['DISCOGS_TOKEN']}),day)
            else:rows=official_rows(r['entity_id'],r['url'],f.fetch_text('official',r['url']),ids[r['entity_id']]['labels'],day)
            if not rid:
                from official_evidence import explicit_fields
                html=f.fetch_text('official',r['url'])
                for link in catalog['entity_links']:
                    if link['subject_id']!=r['entity_id'] or link['predicate']!='has_work':continue
                    w=ids[link['object_id']]
                    if w['status']!='confirmed':continue
                    for role,value in explicit_fields(html,w['display_name']):
                        rows.append(dict(zip(FIELDS,[w['entity_id'],'Official',r['url'],w['display_name'],value,role,'',day])))
            new.extend(rows);state[r['url']]=day;report.append({'url':r['url'],'rows':len(rows),'status':'collected' if rows else 'no_structured_credits'})
        except (RateStopped,OSError,ValueError,TypeError,KeyError) as exc:report.append({'url':r['url'],'status':'unavailable','error':str(exc)[:150]})
    merged={tuple(r[k] for k in FIELDS[:-1]):r for r in old}
    for r in new:merged.setdefault(tuple(r[k] for k in FIELDS[:-1]),r)
    result={'new':len(merged)-len(old),'discogs_token_present':bool(os.environ.get('DISCOGS_TOKEN')),'results':report}
    (ROOT/'reports').mkdir(exist_ok=True);(ROOT/'reports/credits.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
    if args.apply:
        if len(merged)!=len(old):write(path,list(merged.values()),FIELDS)
        statepath.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
