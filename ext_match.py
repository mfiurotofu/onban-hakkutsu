"""External reconciliation proposals for the catalogue (Discogs / MusicBrainz / Wikidata).

Design rules (see EXT-MATCH.md):
- This tool only *proposes* matches. It never writes data/v1/ tables.
  Proposals land in .ext-cache/proposals.csv with status=unreviewed;
  a human reviews them and applies accepted IDs by hand.
- Every HTTP response is cached on disk under .ext-cache/<source>/,
  so re-running a job costs zero requests.
- Each source has a minimum request interval and a run stops touching
  a source for the rest of the run after a 429/503 (no hammering).
- --resume skips (source, subject) pairs already present in proposals.csv.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from registry import fold, read

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.ext-cache'
USER_AGENT = 'OnbanHakkutsu/0.1 (https://github.com/mfiurotofu/onban-hakkutsu)'

# Minimum seconds between live requests per source. MusicBrainz asks for
# at most 1 request/second; Discogs allows 60/minute with a token.
MIN_INTERVAL = {'musicbrainz': 1.05, 'wikidata': 0.6, 'discogs': 1.05}

PROPOSAL_FIELDS = ['subject_kind', 'subject_id', 'display_name', 'source',
                   'external_id', 'candidate_name', 'score', 'evidence',
                   'url', 'status', 'fetched_at']


class RateStopped(Exception):
    """A source answered 429/503; stop using it for the rest of the run."""


class Fetcher:
    """Throttled, cached JSON fetcher. `opener` is injectable for tests."""

    def __init__(self, cache_dir=CACHE, opener=None, sleep=time.sleep,
                 now=time.monotonic):
        self.cache_dir = Path(cache_dir)
        self.opener = opener or self._open
        self.sleep = sleep
        self.now = now
        self.last = {}
        self.stopped = set()
        self.live_requests = 0

    @staticmethod
    def _open(request):
        with urlopen(request, timeout=35) as response:
            return response.status, dict(response.headers), response.read()

    def fetch(self, source, url, headers=None):
        if source in self.stopped:
            raise RateStopped(source)
        path = self.cache_dir / source / (
            hashlib.sha256(url.encode()).hexdigest() + '.json')
        if path.exists():
            return json.loads(path.read_text(encoding='utf8'))
        wait = MIN_INTERVAL.get(source, 1.0) - (
            self.now() - self.last.get(source, -1e9))
        if wait > 0:
            self.sleep(wait)
        request = Request(url, headers={'User-Agent': USER_AGENT,
                                        **(headers or {})})
        try:
            status, resp_headers, body = self.opener(request)
        except HTTPError as exc:
            status, resp_headers, body = exc.code, dict(exc.headers or {}), b''
            if status not in (429, 503):
                raise
        except URLError as exc:
            raise RateStopped(f'{source}: {exc.reason}') from exc
        self.last[source] = self.now()
        self.live_requests += 1
        if status in (429, 503):
            self.stopped.add(source)
            raise RateStopped(
                f'{source}: HTTP {status}'
                f" (Retry-After: {resp_headers.get('Retry-After', 'n/a')})")
        if status != 200:
            raise RateStopped(f'{source}: HTTP {status}')
        result = json.loads(body.decode('utf8'))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False),
                        encoding='utf8')
        return result


def search_name(entity, names):
    """Best query string for external search: prefer a Latin-script name."""
    variants = search_names(entity, names)
    return variants[0] if variants else entity['display_name']


def search_names(entity, names):
    """All query variants in order: Latin names first, then the rest.

    One spelling is not enough: MusicBrainz indexes 篠田昌已 under a
    different form than 'Masami Shinoda', which returns zero artists.
    Jobs try variants in order until one yields a candidate.
    """
    own = [n for n in names if n['entity_id'] == entity['entity_id']]
    ordered = []
    for script in ('latn', 'ja'):
        for kind in ('transliteration', 'primary', 'alternate', 'alias'):
            for row in own:
                if (row['name_kind'] == kind and row['script'] == script
                        and row['name_text'] not in ordered):
                    ordered.append(row['name_text'])
    for row in own:
        if row['name_text'] not in ordered:
            ordered.append(row['name_text'])
    if entity['display_name'] not in ordered:
        ordered.insert(0, entity['display_name'])
    return ordered


def score(query, candidate_name, type_ok):
    """Name/type score in 0..100. Exact folded match dominates."""
    q, c = fold(query), fold(candidate_name)
    if not q or not c:
        return 0
    base = 90 if q == c else 55 if (q in c or c in q) else 0
    return min(100, base + (10 if base and type_ok else 0))


def plan(entities, names, places, sources, discogs_token=False,
         album_entity_ids=()):
    """Build the job list: only subjects missing the relevant external ID."""
    jobs = []
    for e in entities:
        q = tuple(search_names(e, names))
        if e['entity_type'] in ('person', 'group'):
            if 'musicbrainz' in sources and not e['mbid']:
                jobs.append(('entity', e['entity_id'], e['display_name'],
                             'musicbrainz', q, 'artist'))
            if 'wikidata' in sources and not e['wikidata_id']:
                jobs.append(('entity', e['entity_id'], e['display_name'],
                             'wikidata', q, ''))
            if 'discogs' in sources and not e['discogs_id']:
                if discogs_token:
                    jobs.append(('entity', e['entity_id'],
                                 e['display_name'], 'discogs', q, 'artist'))
        elif e['entity_type'] == 'work':
            if ('musicbrainz' in sources
                    and e['entity_id'] not in album_entity_ids):
                jobs.append(('entity', e['entity_id'], e['display_name'],
                             'musicbrainz', q, 'release-group'))
    for p in places:
        if 'wikidata' in sources and not p['wikidata_id']:
            jobs.append(('place', p['place_id'], p['display_name'],
                         'wikidata', p['display_name'], ''))
    return jobs


def run_job(fetcher, job):
    kind, subject_id, display, source, query, subtype = job
    queries = query if isinstance(query, tuple) else (query,)
    if source == 'musicbrainz':
        field = 'releasegroup' if subtype == 'release-group' else subtype
        key = 'release-groups' if subtype == 'release-group' else 'artists'
        rows = []
        for q in queries:
            url = ('https://musicbrainz.org/ws/2/' + subtype + '/?'
                   + urlencode({'query': f'{field}:"{q}"',
                                'fmt': 'json', 'limit': 5}))
            data = fetcher.fetch(source, url)
            rows = _musicbrainz_rows(kind, subject_id, display, subtype,
                                     q, data.get(key, []))
            if rows:
                break
        return rows
    if source == 'wikidata':
        rows = []
        for q in queries:
            url = 'https://www.wikidata.org/w/api.php?' + urlencode(
                {'action': 'wbsearchentities', 'search': q,
                 'language': 'en', 'format': 'json', 'limit': 5})
            data = fetcher.fetch(source, url)
            rows = _wikidata_rows(kind, subject_id, display, q,
                                  data.get('search', []))
            if rows:
                break
        return rows
    query = queries[0]
    if source == 'discogs':
        token = os.environ.get('DISCOGS_TOKEN', '')
        url = 'https://api.discogs.com/database/search?' + urlencode(
            {'q': query, 'type': 'artist', 'per_page': 5})
        data = fetcher.fetch(source, url, headers={
            'Authorization': f'Discogs token={token}'})
        rows = []
        for item in data.get('results', []):
            s = score(query, item.get('title', ''), True)
            if s < 50:
                continue
            rows.append(dict(
                subject_kind=kind, subject_id=subject_id,
                display_name=display, source=source,
                external_id=str(item['id']),
                candidate_name=item.get('title', ''), score=s,
                evidence=item.get('type', ''),
                url='https://www.discogs.com/artist/' + str(item['id']),
                status='unreviewed', fetched_at=''))
        return rows
    return []


def _musicbrainz_rows(kind, subject_id, display, subtype, query, items):
    rows = []
    for item in items:
        type_ok = (item.get('type') in ('Person', 'Group', None)
                   if subtype == 'artist' else True)
        s = score(query, item.get('name', ''), type_ok)
        if s < 50:
            continue
        rows.append(dict(
            subject_kind=kind, subject_id=subject_id,
            display_name=display, source='musicbrainz',
            external_id=item['id'], candidate_name=item.get('name', ''),
            score=s,
            evidence='; '.join(x for x in [
                item.get('type') or '', item.get('country') or '',
                item.get('disambiguation') or ''] if x),
            url=f"https://musicbrainz.org/{subtype}/{item['id']}",
            status='unreviewed', fetched_at=''))
    return rows


def _wikidata_rows(kind, subject_id, display, query, items):
    rows = []
    for item in items:
        s = score(query, item.get('label', ''), True)
        if s < 50:
            continue
        rows.append(dict(
            subject_kind=kind, subject_id=subject_id,
            display_name=display, source='wikidata',
            external_id=item['id'], candidate_name=item.get('label', ''),
            score=s, evidence=item.get('description', ''),
            url=item.get('concepturi', ''),
            status='unreviewed', fetched_at=''))
    return rows


def done_keys(path):
    if not path.exists():
        return set()
    with path.open(encoding='utf8', newline='') as stream:
        return {(r['source'], r['subject_id'])
                for r in csv.DictReader(stream)}


def main(argv=None, fetcher=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='all',
                        choices=['all', 'musicbrainz', 'wikidata', 'discogs'])
    parser.add_argument('--limit', type=int, default=0,
                        help='max jobs to attempt (0 = all)')
    parser.add_argument('--dry-run', action='store_true',
                        help='print the plan and time estimate only')
    parser.add_argument('--resume', action='store_true',
                        help='skip subjects already in proposals.csv')
    args = parser.parse_args(argv)

    sources = ({'musicbrainz', 'wikidata', 'discogs'}
               if args.source == 'all' else {args.source})
    token = bool(os.environ.get('DISCOGS_TOKEN'))
    if 'discogs' in sources and not token:
        print('discogs: DISCOGS_TOKEN が無いため検索ジョブを組みません'
              '（検索APIは認証必須）', file=sys.stderr)
        sources.discard('discogs')
    jobs = plan(read('entities'), read('names'), read('places'),
                sources, discogs_token=token,
                album_entity_ids={r['entity_id'] for r in read('albums')})
    out = CACHE / 'proposals.csv'
    if args.resume:
        done = done_keys(out)
        jobs = [j for j in jobs if (j[3], j[1]) not in done]
    estimate = sum(MIN_INTERVAL[j[3]] for j in jobs)
    print(f'jobs: {len(jobs)}（最速でも約{estimate / 60:.1f}分。'
          f'キャッシュ済みは通信しません）')
    if args.dry_run:
        for job in jobs[:20]:
            print(' ', job)
        if len(jobs) > 20:
            print(f'  …ほか{len(jobs) - 20}件')
        return 0
    if args.limit:
        jobs = jobs[:args.limit]
    fetcher = fetcher or Fetcher()
    stamp = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    rows, failures = [], []
    for job in jobs:
        try:
            for row in run_job(fetcher, job):
                row['fetched_at'] = stamp
                rows.append(row)
        except RateStopped as exc:
            failures.append(str(exc))
            print(f'停止: {exc}（このソースは今回ここまで）',
                  file=sys.stderr)
        except Exception as exc:  # keep the queue going on a single bad job
            failures.append(f'{job[3]} {job[1]}: {exc}')
    CACHE.mkdir(parents=True, exist_ok=True)
    exists = out.exists()
    with out.open('a', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=PROPOSAL_FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerows(rows)
    print(f'proposals: {len(rows)}件 → {out}（全て unreviewed）')
    print(f'live requests: {fetcher.live_requests}')
    if failures:
        print('failures/stops:', *failures, sep='\n  ', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
