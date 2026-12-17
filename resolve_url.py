"""Resolve a pasted link to a catalogue entry.

The project lead wants to paste a URL into the search box and land
on the item: a YouTube watch link, a Bandcamp release, a SoundCloud
track, a Discogs / MusicBrainz / Wikidata page, an archive.org
item. parse_url() recognises the service and extracts its key;
resolve() looks the key up in the local tables (and in the
web_collect queue for Bandcamp / SoundCloud).

search.py uses this first when its query parses as a link, so the
CLI already behaves like the wanted search box. The same table of
patterns is what the site's search box needs in JavaScript.
"""
import csv
import re
import sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
UUID = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
URL_RE = re.compile(r'https?://[^\s<>"\']+')
BARE_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')


def parse_url(text):
    """Return (service, key) or None. key shape depends on service:
    youtube -> video_id; bandcamp/soundcloud -> normalised URL;
    discogs -> ('artist'|'release'|'master', digits);
    musicbrainz -> ('artist'|'release-group', uuid);
    wikidata -> 'Q…'; archive -> identifier; spotify -> artist id."""
    text = text.strip()
    if BARE_ID.fullmatch(text):
        return ('youtube', text)
    m = URL_RE.search(text)
    if not m:
        return None
    url = m.group(0).rstrip('.,)')
    parts = urlparse(url)
    host = parts.netloc.lower().removeprefix('www.').removeprefix('m.')
    path = parts.path.rstrip('/')
    if host == 'youtu.be':
        vid = path.lstrip('/').split('/')[0]
        return ('youtube', vid) if BARE_ID.fullmatch(vid) else None
    if host in ('youtube.com', 'music.youtube.com'):
        qs = parse_qs(parts.query)
        if 'v' in qs and BARE_ID.fullmatch(qs['v'][0]):
            return ('youtube', qs['v'][0])
        m2 = re.match(r'^/(shorts|live|embed)/([A-Za-z0-9_-]{11})', path)
        if m2:
            return ('youtube', m2.group(2))
        return None
    if host == 'bandcamp.com' or host.endswith('.bandcamp.com'):
        if re.match(r'^/(album|track)/[\w-]+$', path):
            return ('bandcamp', f'https://{host}{path}')
        return None
    if host == 'soundcloud.com':
        segs = [s for s in path.split('/') if s]
        if len(segs) >= 2:
            return ('soundcloud', f'https://soundcloud.com{path}')
        return None
    if host == 'discogs.com' or host.endswith('.discogs.com'):
        m2 = re.match(r'^/(artist|release|master)/(\d+)', path)
        return ('discogs', (m2.group(1), m2.group(2))) if m2 else None
    if host == 'musicbrainz.org':
        m2 = re.match(rf'^/(artist|release-group)/({UUID})', path)
        return ('musicbrainz', (m2.group(1), m2.group(2))) if m2 else None
    if host == 'wikidata.org':
        m2 = re.match(r'^/wiki/(Q\d+)$', path)
        return ('wikidata', m2.group(1)) if m2 else None
    if host == 'archive.org':
        m2 = re.match(r'^/details/([\w.-]+)', path)
        return ('archive', m2.group(1)) if m2 else None
    if host == 'open.spotify.com':
        m2 = re.match(r'^/artist/([A-Za-z0-9]+)', path)
        return ('spotify', m2.group(1)) if m2 else None
    return None


def _queue_rows():
    path = ROOT / '.web-cache' / 'queue.csv'
    if not path.exists():
        return []
    with path.open(encoding='utf8', newline='') as stream:
        return list(csv.DictReader(stream))


def resolve(text):
    """Yield result tuples in the shapes search.find() yields."""
    parsed = parse_url(text)
    if not parsed:
        return
    service, key = parsed
    if service == 'youtube':
        from search import index
        videos, titles, _c, _a = index()
        if key in videos:
            yield (videos[key]['channel'], titles[key]['original_title'],
                   'https://youtu.be/' + key)
        return
    if service in ('bandcamp', 'soundcloud'):
        from search import table
        for row in table('v1/web_items'):
            if row['url'].rstrip('/') == key:
                yield (service, row['artist'], row['title'], '', row['url'])
        for row in _queue_rows():
            if row['url'].rstrip('/') == key:
                yield (service, row['page_name'], row['title'],
                       row['track_title'], row['url'])
        return
    if service == 'archive':
        from search import index
        for row in index()[3].values():
            if row['identifier'] == key:
                link = ('https://youtu.be/' + row['youtube_id']
                        if row['youtube_id'] else '')
                yield ('IA', row['relation'], row['title'],
                       row['subjects'], row['note'], row['url'], link)
        return
    from registry import read
    if service == 'discogs' and key[0] == 'artist':
        for e in read('entities'):
            if e['discogs_id'] == key[1]:
                yield ('名義', e['entity_id'], e['entity_type'],
                       e['display_name'])
    elif service == 'musicbrainz' and key[0] == 'artist':
        for e in read('entities'):
            if e['mbid'] == key[1]:
                yield ('名義', e['entity_id'], e['entity_type'],
                       e['display_name'])
    elif service == 'musicbrainz' and key[0] == 'release-group':
        from search import table
        for row in table('v1/albums'):
            if row['release_group'] == key[1]:
                yield ('作品', row['entity_id'], row['title'])
    elif service == 'wikidata':
        for e in read('entities'):
            if e['wikidata_id'] == key:
                yield ('名義', e['entity_id'], e['entity_type'],
                       e['display_name'])
        for p in read('places'):
            if p['wikidata_id'] == key:
                yield ('場所', p['place_id'], p['display_name'])


def classify(text):
    """'unsupported' / 'parsed_only' / 'resolved' for a pasted link.

    Parsing a URL only proves its shape is recognised; it does not
    prove the item is in the data. The public site resolves from
    confirmed data only — a parsed_only link belongs to the review
    queue, not to a public answer (review P2).
    """
    if not parse_url(text):
        return 'unsupported'
    return 'resolved' if any(True for _ in resolve(text)) \
        else 'parsed_only'


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print('usage: resolve_url.py <pasted link or video id>')
        return 2
    results = list(resolve(' '.join(argv)))
    for row in results:
        print(*row, sep='\t')
    if not results:
        state = classify(' '.join(argv))
        if state == 'unsupported':
            print('対応していないリンクです')
        else:
            print('リンクの形は分かりましたが、未収録でした'
                  '（確認済みデータに無いため、公開側では解決しません）')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
