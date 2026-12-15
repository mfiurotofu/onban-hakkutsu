"""Search Internet Archive metadata. Output is an unreviewed local queue."""
import argparse
import csv
import hashlib
import html
import json
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.ia-cache'


def norm(s):
    return ' '.join(unicodedata.normalize('NFKC', s).casefold().split())


def names():
    with (ROOT / 'data/candidates.csv').open(encoding='utf8') as f:
        return sorted({norm(r['artist_candidate']) for r in csv.DictReader(f)} - {''})


def query(terms, field):
    phrases = ' OR '.join('"' + t.replace('\\', ' ').replace('"', ' ') + '"' for t in terms)
    scope = 'creator:(' + phrases + ')' if field == 'creator' else '(' + phrases + ')'
    return scope + ' AND mediatype:(audio OR texts OR movies OR etree)'


def fetch(q):
    params = dict(q=q, rows=100, output='json', sort=['identifier asc'])
    params['fl[]'] = ['identifier', 'title', 'creator', 'mediatype', 'description']
    url = 'https://archive.org/advancedsearch.php?' + urlencode(params, doseq=True)
    file = CACHE / (hashlib.sha256(url.encode()).hexdigest() + '.json')
    if file.exists():
        return json.loads(file.read_text(encoding='utf8'))
    for attempt in range(3):
        try:
            with urlopen(url, timeout=35) as r:
                result = json.load(r)['response']
            if not isinstance(result['docs'], list) or 'numFound' not in result:
                raise ValueError('Malformed response')
            file.write_text(json.dumps(result, ensure_ascii=False), encoding='utf8')
            return result
        except (OSError, ValueError, KeyError) as exc:
            if attempt == 2 or (isinstance(exc, HTTPError) and exc.code in (400,403,404)):
                return {'error': str(exc)}
            time.sleep(5 * (attempt + 1))


def parts(value):
    return value if isinstance(value, list) else [value or '']


def matches(doc, terms, field):
    creators = [norm(str(v)) for v in parts(doc.get('creator'))]
    title = norm(str(doc.get('title', '')))
    desc = norm(html.unescape(re.sub('<[^>]*>', ' ', str(doc.get('description', '')))))
    for t in terms:
        if norm(t) in creators:
            yield t, 'creator'
        elif field != 'creator':
            for key, text in [('title', title), ('description', desc)]:
                if norm(t) in text:
                    yield t, key
                    break


def run(job):
    terms, field = job
    result = fetch(query(terms, field))
    items = []
    for doc in result.get('docs', []):
        for term, key in matches(doc, terms, field):
            items.append((term, key, doc['identifier'], doc.get('title', ''), doc.get('mediatype', '')))
    state = result.get('error') or ('truncated' if result['numFound'] > len(result['docs']) else 'ok')
    return (state, result.get('numFound', ''), json.dumps(terms, ensure_ascii=False)), items


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('terms', nargs='*', help='Search a single name or list of aliases')
    p.add_argument('--catalog', action='store_true', help='Batch search original candidate credits')
    args = p.parse_args()
    if not args.catalog and not args.terms:
        p.error('Specify a name or --catalog')
    CACHE.mkdir(exist_ok=True)
    terms = names() if args.catalog else args.terms
    field = 'creator' if args.catalog else 'all'
    jobs = [(terms[i:i+18], field) for i in range(0,len(terms),18)]
    prefix = 'catalog' if args.catalog else 'lookup'
    with ThreadPoolExecutor(4) as pool, (CACHE / (prefix+'.csv')).open('w', encoding='utf8', newline='') as out, (CACHE / (prefix+'-log.csv')).open('w', encoding='utf8', newline='') as log:
        writer, audit = csv.writer(out), csv.writer(log)
        writer.writerow(['term','field','identifier','title','mediatype'])
        audit.writerow(['status','available','terms'])
        for status, hits in pool.map(run, jobs):
            audit.writerow(status)
            writer.writerows(hits)
            print(status[:2], len(hits), flush=True)

if __name__ == '__main__':
    main()
