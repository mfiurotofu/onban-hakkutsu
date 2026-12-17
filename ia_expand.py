"""Expand the public IA metadata catalogue, not audio files or confirmed identities."""
import argparse
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
FIELDS = 'identifier title mediatype relation subjects note youtube_id url collections recorded_date venue license_url topics discovered_at discovery_scope'.split()
REMOTE_FIELDS = 'identifier title creator collection mediatype date licenseurl subject venue'.split()
IDENT = re.compile(r'[A-Za-z0-9_.-]+')
SCOPES = {
    'netlabels': 'collection:netlabels AND mediatype:audio',
    'experimental': 'collection:netlabels AND mediatype:audio AND (subject:experimental OR subject:improvisation OR subject:noise)',
    'live': 'collection:etree AND mediatype:etree',
    'live-experimental': 'collection:etree AND mediatype:etree AND (subject:jazz OR subject:experimental OR subject:improvisation)',
}
PAGE_SIZE = 100

def clean(value, max_length=500):
    return ' '.join(value.split())[:max_length] if isinstance(value,str) else ''

def values(value):
    return [clean(x) for x in (value if isinstance(value,list) else [value]) if clean(x)]

def read_csv(path):
    with path.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))

def request(url):
    req=Request(url,headers={'User-Agent':'OnbanHakkutsu/1.0 (public metadata index; github.com/mfiurotofu/onban-hakkutsu)'})
    with urlopen(req,timeout=45) as response:
        data=response.read(8000001)
    if len(data)>8000000:
        raise ValueError('Oversized IA response')
    return json.loads(data)

def fetch_page(query,page=1,limit=PAGE_SIZE,recent=False,fetch=request):
    params={'q':query,'fl[]':REMOTE_FIELDS,'rows':limit,'page':page,'output':'json',
            'sort[]':['addeddate desc','identifier asc'] if recent else ['identifier asc']}
    result=fetch('https://archive.org/advancedsearch.php?'+urlencode(params,doseq=True))
    if result.get('responseHeader',{}).get('status')!=0:
        raise ValueError('IA search failed')
    resp=result['response']
    if not isinstance(resp['docs'],list) or not isinstance(resp['numFound'],int):
        raise ValueError('Invalid IA response')
    return resp['docs'],resp['numFound']

def normalize(doc,scope,day):
    ident=doc.get('identifier','')
    title=clean(doc.get('title'))
    medium=doc.get('mediatype')
    if not isinstance(ident,str) or not IDENT.fullmatch(ident) or not title or medium not in ('audio','etree'):
        return None
    collections=[x for x in values(doc.get('collection')) if IDENT.fullmatch(x) and not x.startswith('fav-')]
    required='netlabels' if medium=='audio' else 'etree'
    if required not in collections:
        return None
    if scope in SCOPES and (scope.startswith('live') != (medium=='etree')):
        return None
    license_url=next((x for x in values(doc.get('licenseurl')) if re.match(r'https?://(?:www\.)?creativecommons\.org/',x)), '')
    return dict(zip(FIELDS,[ident,title,medium,'公開メタデータ・未精査','|'.join(values(doc.get('creator'))),
        'IA登録情報。作品・版・権利の同定は未確認。','','https://archive.org/details/'+ident,
        '|'.join(dict.fromkeys(collections)),clean(doc.get('date'),100),' / '.join(values(doc.get('venue'))),
        license_url,' | '.join(values(doc.get('subject')))[:1000],day,scope]))

def add_rows(docs,scope,day,known):
    out=[]
    for doc in docs:
        row=normalize(doc,scope,day)
        if row and row['identifier'] not in known:
            known.add(row['identifier'])
            out.append(row)
    return out

def artist_query(names):
    phrases=['"'+x.replace('\\',' ').replace('"',' ')+'"' for x in names if clean(x)]
    return '(collection:netlabels OR collection:etree) AND mediatype:(audio OR etree) AND creator:('+' OR '.join(phrases)+')'

def next_page(page,count,limit=PAGE_SIZE):
    # Advance even when all results were already indexed. Periodic re-scan
    # covers changes in the remote index; no claim of exhaustive enumeration.
    return 1 if page*limit>=count or page>=1000 else page+1

def scan(root,now,fetch=request):
    imported=root/'data/archive_imports.csv'
    state_path=root/'data/ia_scan_state.json'
    old=read_csv(imported)
    known={r['identifier'] for r in read_csv(root/'data/archive.csv')+old}
    state=json.loads(state_path.read_text(encoding='utf8')) if state_path.exists() else {}
    pages=state.setdefault('pages',{})
    scope=list(SCOPES)[now.hour%len(SCOPES)]
    day=now.date().isoformat()
    added,report=[],[]
    page=max(1,int(pages.get(scope,2)))
    for mode,num,limit in [('backfill',page,PAGE_SIZE),('recent',1,30)]:
        try:
            docs,count=fetch_page(SCOPES[scope],num,limit,mode=='recent',fetch)
            rows=add_rows(docs,scope,day,known)
            added.extend(rows)
            if mode=='backfill':
                pages[scope]=next_page(num,count,limit)
            report.append({'scope':scope,'mode':mode,'page':num,'found':count,'received':len(docs),'added':len(rows)})
        except (OSError,ValueError,KeyError,TypeError) as exc:
            report.append({'scope':scope,'mode':mode,'page':num,'error':type(exc).__name__})
    # Rotate confirmed person/group aliases in a separate, focused query.
    entities={r['entity_id'] for r in read_csv(root/'data/v1/entities.csv') if r['status']=='confirmed' and r['entity_type'] in ('person','group')}
    names=list(dict.fromkeys(r['name_text'] for r in read_csv(root/'data/v1/names.csv') if r['entity_id'] in entities and clean(r['name_text'])))
    if names:
        offset=int(state.get('artist_offset',0))%len(names)
        batch=(names+names)[offset:offset+min(12,len(names))]
        try:
            docs,count=fetch_page(artist_query(batch),1,50,True,fetch)
            rows=add_rows(docs,'registered-artist',day,known)
            added.extend(rows)
            state['artist_offset']=(offset+len(batch))%len(names)
            report.append({'scope':'registered-artist','names':batch,'found':count,'received':len(docs),'added':len(rows)})
        except (OSError,ValueError,KeyError,TypeError) as exc:
            report.append({'scope':'registered-artist','error':type(exc).__name__})
    return old,added,state,report

def write_csv(path,rows):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,FIELDS,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    old,added,state,report=scan(ROOT,datetime.now(timezone.utc))
    output=ROOT/'reports'
    output.mkdir(exist_ok=True)
    (output/'ia-expansion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('IA metadata:',len(old),'existing +',len(added),'new')
    if args.apply and any('error' not in row for row in report):
        if added:
            write_csv(ROOT/'data/archive_imports.csv',old+added)
        state_path=ROOT/'data/ia_scan_state.json'
        tmp=state_path.with_suffix('.tmp')
        tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
        tmp.replace(state_path)
    if all('error' in row for row in report):
        raise SystemExit('All IA requests failed')

if __name__=='__main__':
    main()
