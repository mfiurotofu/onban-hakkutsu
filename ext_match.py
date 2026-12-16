"""External reconciliation proposals for the catalogue.

Sources: MusicBrainz, Wikidata, Discogs*, Deezer, iTunes, VIAF,
Open Library, NDL Search, Spotify*, Last.fm* for entities, and
Wikidata, Nominatim, GeoNames* for places (* = credential-gated:
the jobs are only planned when the environment variable exists).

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
import base64
import csv
import hashlib
import json
import os
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from registry import fold, read

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.ext-cache'
USER_AGENT = 'OnbanHakkutsu/0.1 (https://github.com/mfiurotofu/onban-hakkutsu)'

# Minimum seconds between live requests per source, from each
# service's published etiquette (MusicBrainz 1/s, iTunes ~20/min,
# Nominatim 1/s, Open Library 1/s with an identifying UA, ...).
MIN_INTERVAL = {'musicbrainz': 1.05, 'wikidata': 0.6, 'discogs': 1.05,
                'deezer': 0.5, 'itunes': 3.0, 'viaf': 0.6,
                'openlibrary': 1.05, 'ndl': 1.05, 'nominatim': 1.05,
                'geonames': 1.05, 'spotify': 0.5, 'lastfm': 0.6}

ENTITY_SOURCES = ('musicbrainz', 'wikidata', 'discogs', 'deezer',
                  'itunes', 'viaf', 'openlibrary', 'ndl', 'spotify',
                  'lastfm')
PLACE_SOURCES = ('wikidata', 'nominatim', 'geonames')

# Sources that cannot be used without a credential in the environment.
REQUIRES_ENV = {'discogs': ('DISCOGS_TOKEN',),
                'spotify': ('SPOTIFY_CLIENT_ID', 'SPOTIFY_CLIENT_SECRET'),
                'lastfm': ('LASTFM_API_KEY',),
                'geonames': ('GEONAMES_USERNAME',)}

PROPOSAL_FIELDS = ['proposal_id', 'subject_kind', 'subject_id',
                   'display_name', 'source', 'external_id', 'id_kind',
                   'candidate_name', 'query_used', 'score',
                   'match_features', 'source_record_url',
                   'review_state', 'review_note', 'retrieved_at']

ID_KINDS = {'musicbrainz': 'musicbrainz-id', 'wikidata': 'wikidata-qid',
            'discogs': 'discogs-artist-id', 'deezer': 'deezer-artist-id',
            'itunes': 'apple-artist-id', 'viaf': 'viaf-person-id',
            'openlibrary': 'openlibrary-author-id',
            'ndl': 'ndl-bibliographic-record',
            'spotify': 'spotify-artist-id', 'lastfm': 'lastfm-page',
            'nominatim': 'osm-object', 'geonames': 'geonames-id'}


class RateStopped(Exception):
    """A source answered 429/503; stop using it for the rest of the run."""


class Fetcher:
    """Throttled, cached fetcher. `opener` is injectable for tests."""

    def __init__(self, cache_dir=CACHE, opener=None, sleep=time.sleep,
                 now=time.monotonic):
        self.cache_dir = Path(cache_dir)
        self.opener = opener or self._open
        self.sleep = sleep
        self.now = now
        self.last = {}
        self.stopped = set()
        self.live_requests = 0
        self.spotify_token = None

    @staticmethod
    def _open(request):
        with urlopen(request, timeout=35) as response:
            return response.status, dict(response.headers), response.read()

    def _request(self, source, url, headers=None, data=None):
        if source in self.stopped:
            raise RateStopped(source)
        wait = MIN_INTERVAL.get(source, 1.0) - (
            self.now() - self.last.get(source, -1e9))
        if wait > 0:
            self.sleep(wait)
        request = Request(url, data=data,
                          headers={'User-Agent': USER_AGENT,
                                   **(headers or {})})
        try:
            status, resp_headers, body = self.opener(request)
        except HTTPError as exc:
            status, resp_headers, body = exc.code, dict(exc.headers or {}), b''
            if status in (403, 429, 503):
                pass  # handled below as a source stop, not a retry
            else:
                raise
        except URLError as exc:
            raise RateStopped(f'{source}: {exc.reason}') from exc
        self.last[source] = self.now()
        self.live_requests += 1
        if status in (403, 429, 503):
            self.stopped.add(source)
            raise RateStopped(
                f'{source}: HTTP {status}'
                f" (Retry-After: {resp_headers.get('Retry-After', 'n/a')})")
        if status != 200:
            raise RateStopped(f'{source}: HTTP {status}')
        return body

    def fetch(self, source, url, headers=None):
        path = self.cache_dir / source / (
            hashlib.sha256(url.encode()).hexdigest() + '.json')
        if path.exists():
            return json.loads(path.read_text(encoding='utf8'))
        if source in self.stopped:
            raise RateStopped(source)
        body = self._request(source, url, headers)
        result = json.loads(body.decode('utf8'))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False),
                        encoding='utf8')
        return result

    def fetch_text(self, source, url, headers=None):
        path = self.cache_dir / source / (
            hashlib.sha256(url.encode()).hexdigest() + '.txt')
        if path.exists():
            return path.read_text(encoding='utf8')
        if source in self.stopped:
            raise RateStopped(source)
        body = self._request(source, url, headers)
        text = body.decode('utf8')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf8')
        return text


def search_name(entity, names):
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


def score(query, candidate_name, type_ok=True):
    """Name/type heuristic in 0..100. Exact folded match dominates.

    This is a sorting hint for review, NOT an identity probability:
    a score of 100 means the names match exactly, nothing more.
    """
    q, c = fold(query), fold(candidate_name)
    if not q or not c:
        return 0
    base = 90 if q == c else 55 if (q in c or c in q) else 0
    return min(100, base + (10 if base and type_ok else 0))


def available(source):
    return all(os.environ.get(k) for k in REQUIRES_ENV.get(source, ()))


def plan(entities, names, places, sources, album_entity_ids=()):
    """Build the job list: only subjects missing the relevant ID."""
    jobs = []
    for e in entities:
        q = tuple(search_names(e, names))
        if e['entity_type'] in ('person', 'group'):
            for source in ENTITY_SOURCES:
                if source not in sources:
                    continue
                if source == 'musicbrainz' and e['mbid']:
                    continue
                if source == 'wikidata' and e['wikidata_id']:
                    continue
                if source == 'discogs' and e['discogs_id']:
                    continue
                jobs.append(('entity', e['entity_id'], e['display_name'],
                             source, q, 'artist'))
        elif e['entity_type'] == 'work':
            if ('musicbrainz' in sources
                    and e['entity_id'] not in album_entity_ids):
                jobs.append(('entity', e['entity_id'], e['display_name'],
                             'musicbrainz', q, 'release-group'))
    for p in places:
        for source in PLACE_SOURCES:
            if source not in sources:
                continue
            if source == 'wikidata' and p['wikidata_id']:
                continue
            if source == 'geonames' and p['geonames_id']:
                continue
            if source == 'nominatim' and p['lat'] and p['lon']:
                continue
            jobs.append(('place', p['place_id'], p['display_name'],
                         source, (p['display_name'],), ''))
    return jobs


def _row(kind, subject_id, display, source, external_id, name, s,
         evidence, url, query='', note=''):
    from jobledger import proposal_id
    return dict(proposal_id=proposal_id(source, subject_id, external_id),
                subject_kind=kind, subject_id=subject_id,
                display_name=display, source=source,
                external_id=external_id,
                id_kind=ID_KINDS.get(source, source),
                candidate_name=name, query_used=query, score=s,
                match_features=evidence, source_record_url=url,
                review_state='unreviewed', review_note=note,
                retrieved_at='')


PLACEY = ('city', 'town', 'village', 'municipality', 'commune',
          'prefecture', '市', '町', '村', '県', '都市')
WORKY = ('album', 'song', 'film', 'novel', 'アルバム', '楽曲', '映画')


def _simple(kind, subject_id, display, source, query, items, id_of,
            name_of, url_of, evidence_of):
    rows = []
    for item in items:
        s = score(query, name_of(item))
        if s < 50:
            continue
        note = ''
        if source == 'wikidata' and kind == 'entity':
            desc = (evidence_of(item) or '').casefold()
            if any(w in desc for w in PLACEY + WORKY):
                # A place or a work wearing a person's name is not a
                # person candidate; keep it visible but marked.
                s = min(s, 50)
                note = 'type-mismatch? description suggests place/work'
        rows.append(_row(kind, subject_id, display, source, id_of(item),
                         name_of(item), s, evidence_of(item),
                         url_of(item), query=query, note=note))
    return rows


def fetch_rows(fetcher, job, q):
    """One query against one source; returns proposal rows (maybe [])."""
    kind, subject_id, display, source, _queries, subtype = job
    if source == 'musicbrainz':
        field = 'releasegroup' if subtype == 'release-group' else subtype
        key = 'release-groups' if subtype == 'release-group' else 'artists'
        url = ('https://musicbrainz.org/ws/2/' + subtype + '/?'
               + urlencode({'query': f'{field}:"{q}"',
                            'fmt': 'json', 'limit': 5}))
        data = fetcher.fetch(source, url)
        rows = []
        for item in data.get(key, []):
            cand_name = item.get('title') or item.get('name', '')
            type_ok = (item.get('type') in ('Person', 'Group')
                       if subtype == 'artist' else True)
            s = score(q, cand_name, type_ok)
            if s < 50:
                continue
            rows.append(_row(
                kind, subject_id, display, source, item['id'],
                cand_name, s,
                '; '.join(x for x in [item.get('type') or '',
                                      item.get('country') or '',
                                      item.get('disambiguation') or '']
                          if x),
                f"https://musicbrainz.org/{subtype}/{item['id']}",
                query=q))
        return rows
    if source == 'wikidata':
        url = 'https://www.wikidata.org/w/api.php?' + urlencode(
            {'action': 'wbsearchentities', 'search': q,
             'language': 'en', 'format': 'json', 'limit': 5})
        data = fetcher.fetch(source, url)
        return _simple(kind, subject_id, display, source, q,
                       data.get('search', []),
                       lambda i: i['id'], lambda i: i.get('label', ''),
                       lambda i: i.get('concepturi', ''),
                       lambda i: i.get('description', ''))
    if source == 'discogs':
        url = 'https://api.discogs.com/database/search?' + urlencode(
            {'q': q, 'type': 'artist', 'per_page': 5})
        data = fetcher.fetch(source, url, headers={
            'Authorization': f"Discogs token={os.environ['DISCOGS_TOKEN']}"})
        return _simple(kind, subject_id, display, source, q,
                       data.get('results', []),
                       lambda i: str(i['id']),
                       lambda i: i.get('title', ''),
                       lambda i: 'https://www.discogs.com/artist/'
                                 + str(i['id']),
                       lambda i: i.get('type', ''))
    if source == 'deezer':
        url = 'https://api.deezer.com/search/artist?' + urlencode(
            {'q': q, 'limit': 5})
        data = fetcher.fetch(source, url)
        return _simple(kind, subject_id, display, source, q,
                       data.get('data', []),
                       lambda i: str(i['id']), lambda i: i.get('name', ''),
                       lambda i: i.get('link', ''),
                       lambda i: f"fans: {i.get('nb_fan', '')}")
    if source == 'itunes':
        url = 'https://itunes.apple.com/search?' + urlencode(
            {'term': q, 'entity': 'musicArtist', 'limit': 5})
        data = fetcher.fetch(source, url)
        return _simple(kind, subject_id, display, source, q,
                       data.get('results', []),
                       lambda i: str(i['artistId']),
                       lambda i: i.get('artistName', ''),
                       lambda i: i.get('artistLinkUrl', ''),
                       lambda i: i.get('primaryGenreName', ''))
    if source == 'viaf':
        url = 'https://viaf.org/viaf/AutoSuggest?' + urlencode(
            {'query': q})
        data = fetcher.fetch(source, url)
        return _simple(kind, subject_id, display, source, q,
                       data.get('result') or [],
                       lambda i: i['viafid'], lambda i: i.get('term', ''),
                       lambda i: 'https://viaf.org/viaf/' + i['viafid'],
                       lambda i: i.get('nametype', ''))
    if source == 'openlibrary':
        url = 'https://openlibrary.org/search/authors.json?' + urlencode(
            {'q': q, 'limit': 5})
        data = fetcher.fetch(source, url)
        return _simple(kind, subject_id, display, source, q,
                       data.get('docs', []),
                       lambda i: i['key'].split('/')[-1],
                       lambda i: i.get('name', ''),
                       lambda i: 'https://openlibrary.org/authors/'
                                 + i['key'].split('/')[-1],
                       lambda i: '; '.join(x for x in [
                           i.get('birth_date') or '',
                           i.get('top_work') or ''] if x))
    if source == 'ndl':
        url = 'https://ndlsearch.ndl.go.jp/api/opensearch?' + urlencode(
            {'creator': q, 'cnt': 5})
        text = fetcher.fetch_text(source, url)
        items = []
        for item in ET.fromstring(text).iter('item'):
            title = item.findtext('title') or ''
            link = item.findtext('link') or ''
            author = item.findtext(
                '{http://purl.org/dc/elements/1.1/}creator') or ''
            items.append({'title': title, 'link': link,
                          'author': author})
        rows = []
        for item in items:
            s = score(q, item['author'] or item['title'])
            if s < 50:
                continue
            rows.append(_row(kind, subject_id, display, source,
                             item['link'].rstrip('/').split('/')[-1],
                             item['author'] or item['title'], s,
                             item['title'], item['link'], query=q,
                             note='NDL bibliographic record id — '
                                  'not a person authority id'))
        return rows
    if source == 'spotify':
        if not fetcher.spotify_token:
            cred = base64.b64encode(
                (os.environ['SPOTIFY_CLIENT_ID'] + ':'
                 + os.environ['SPOTIFY_CLIENT_SECRET']).encode()).decode()
            body = fetcher._request(
                'spotify', 'https://accounts.spotify.com/api/token',
                headers={'Authorization': f'Basic {cred}',
                         'Content-Type': 'application/x-www-form-urlencoded'},
                data=b'grant_type=client_credentials')
            fetcher.spotify_token = json.loads(
                body.decode('utf8'))['access_token']
        url = 'https://api.spotify.com/v1/search?' + urlencode(
            {'q': q, 'type': 'artist', 'limit': 5})
        data = fetcher.fetch(source, url, headers={
            'Authorization': f'Bearer {fetcher.spotify_token}'})
        return _simple(kind, subject_id, display, source, q,
                       data.get('artists', {}).get('items', []),
                       lambda i: i['id'], lambda i: i.get('name', ''),
                       lambda i: i.get('external_urls', {}).get(
                           'spotify', ''),
                       lambda i: '; '.join(i.get('genres', [])))
    if source == 'lastfm':
        url = 'https://ws.audioscrobbler.com/2.0/?' + urlencode(
            {'method': 'artist.search', 'artist': q,
             'api_key': os.environ['LASTFM_API_KEY'],
             'format': 'json', 'limit': 5})
        data = fetcher.fetch(source, url)
        items = (data.get('results', {}).get('artistmatches', {})
                 .get('artist', []))
        rows = _simple(kind, subject_id, display, source, q, items,
                       lambda i: i.get('mbid') or i.get('url', ''),
                       lambda i: i.get('name', ''),
                       lambda i: i.get('url', ''),
                       lambda i: 'mbid: ' + i.get('mbid', '')
                       if i.get('mbid') else '')
        return rows
    if source == 'nominatim':
        url = 'https://nominatim.openstreetmap.org/search?' + urlencode(
            {'q': q, 'format': 'jsonv2', 'limit': 5})
        data = fetcher.fetch(source, url)
        rows = []
        for item in data:
            head = item.get('display_name', '').split(',')[0]
            s = score(q, head)
            if s < 50:
                continue
            rows.append(_row(
                kind, subject_id, display, source,
                f"{item.get('osm_type', '')}/{item.get('osm_id', '')}",
                item.get('display_name', ''), s,
                f"lat {item.get('lat', '')}, lon {item.get('lon', '')}; "
                f"{item.get('class', '')}/{item.get('type', '')}",
                'https://www.openstreetmap.org/'
                f"{item.get('osm_type', '')}/{item.get('osm_id', '')}",
                query=q))
        return rows
    if source == 'geonames':
        url = 'https://secure.geonames.org/searchJSON?' + urlencode(
            {'q': q, 'maxRows': 5,
             'username': os.environ['GEONAMES_USERNAME']})
        data = fetcher.fetch(source, url)
        return _simple(kind, subject_id, display, source, q,
                       data.get('geonames', []),
                       lambda i: str(i['geonameId']),
                       lambda i: i.get('name', ''),
                       lambda i: 'https://www.geonames.org/'
                                 + str(i['geonameId']),
                       lambda i: '; '.join(x for x in [
                           i.get('countryName') or '',
                           i.get('fclName') or '',
                           f"lat {i.get('lat', '')}, lng {i.get('lng', '')}"
                           ] if x))
    return []


def run_job(fetcher, job):
    """Try every name variant and merge the candidates.

    Stopping at the first variant that yields anything (the old
    behaviour) drops candidates only other spellings find. Rows are
    deduped by external_id, keeping the best score and the query
    that produced it.
    """
    queries = job[4] if isinstance(job[4], tuple) else (job[4],)
    best = {}
    for q in queries:
        for row in fetch_rows(fetcher, job, q):
            key = row['external_id']
            if key not in best or row['score'] > best[key]['score']:
                best[key] = row
    return sorted(best.values(), key=lambda r: -r['score'])


def done_keys(path):
    """Legacy proposals-presence check (kept for compatibility)."""
    if not path.exists():
        return set()
    with path.open(encoding='utf8', newline='') as stream:
        return {(r['source'], r['subject_id'])
                for r in csv.DictReader(stream)}


def main(argv=None, fetcher=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='all',
                        help='all, or one of: ' + ', '.join(
                            ENTITY_SOURCES + ('nominatim', 'geonames')))
    parser.add_argument('--limit', type=int, default=0,
                        help='max jobs to attempt (0 = all)')
    parser.add_argument('--dry-run', action='store_true',
                        help='print the plan and time estimate only')
    parser.add_argument('--resume', action='store_true',
                        help='skip subjects already in proposals.csv')
    args = parser.parse_args(argv)

    all_sources = set(ENTITY_SOURCES) | set(PLACE_SOURCES)
    sources = all_sources if args.source == 'all' else {args.source}
    for source in sorted(sources):
        if source in REQUIRES_ENV and not available(source):
            print(f'{source}: 環境変数 '
                  f"{'/'.join(REQUIRES_ENV[source])} が無いため外します",
                  file=sys.stderr)
            sources.discard(source)
    jobs = plan(read('entities'), read('names'), read('places'),
                sources,
                album_entity_ids={r['entity_id'] for r in read('albums')})
    out = CACHE / 'proposals.csv'
    from jobledger import Ledger, append_rows
    ledger = Ledger(CACHE / 'ledger.csv')
    if args.resume:
        # Resume from the job ledger: a subject is done only when a
        # job finished (candidates / none / partial). Having rows in
        # proposals.csv alone does not prove the job completed.
        done = set()
        for source in sources:
            done |= {(source, sid) for (_k, sid)
                     in ledger.done('ext_match', source)}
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
    CACHE.mkdir(parents=True, exist_ok=True)
    total, failures = 0, []
    for job in jobs:
        kind, subject_id, _display, source = job[0], job[1], job[2], job[3]
        queries = job[4] if isinstance(job[4], tuple) else (job[4],)
        stamp = time.strftime('%Y-%m-%dT%H:%M:%S%z')
        try:
            rows = run_job(fetcher, job)
            for row in rows:
                row['retrieved_at'] = stamp
            # Persist each job's rows immediately: an interruption
            # loses at most the job in flight, never the whole run.
            total += append_rows(
                out, PROPOSAL_FIELDS, rows,
                key_of=lambda r: (r['source'], r['subject_id'],
                                  r['external_id']))
            ledger.record('ext_match', kind, subject_id, source,
                          '|'.join(queries),
                          'candidates' if rows else 'none',
                          f'{len(rows)} rows', stamp)
        except RateStopped as exc:
            failures.append(str(exc))
            ledger.record('ext_match', kind, subject_id, source,
                          '|'.join(queries), 'stopped', str(exc), stamp)
            print(f'停止: {exc}（このソースは今回ここまで）',
                  file=sys.stderr)
        except Exception as exc:  # keep the queue going on a single bad job
            failures.append(f'{source} {subject_id}: {exc}')
            ledger.record('ext_match', kind, subject_id, source,
                          '|'.join(queries), 'error', str(exc), stamp)
    print(f'proposals: {total}件 追記 → {out}（全て unreviewed）')
    print(f'live requests: {fetcher.live_requests}')
    if failures:
        print('failures/stops:', *failures, sep='\n  ', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
