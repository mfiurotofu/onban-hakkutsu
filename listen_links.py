"""Outbound listen / buy links for catalogue entities.

For each person/group entity this emits candidate links to places
where the work can be heard on subscription services or bought:

- direct  built from a confirmed external ID already in the
          catalogue (Discogs artist page, MusicBrainz artist page)
- buy     Bandcamp: the artist page when web_collect has gathered
          one, otherwise a Bandcamp search URL
- search  name-based search URLs for Spotify / YouTube /
          SoundCloud / Apple Music, generatable for everyone

Output is .web-cache/outlinks.csv with status=unreviewed, like the
other tools: the site build should only render links a human has
let through, because a name search can land on a namesake.

Ordering policy (project lead, 2026-12-17): open sites first —
Bandcamp and the Internet Archive before the subscription
services — while still listing the closed services, because
readers' needs differ. Each row carries `priority` (lower first)
and `access` (open / free / subscription) so the site can sort
and label without re-deciding the policy.
"""
import collection_policy
import csv
import sys
from pathlib import Path
from urllib.parse import quote_plus, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry import read

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '.web-cache' / 'outlinks.csv'
FIELDS = ['entity_id', 'display_name', 'service', 'kind', 'purpose',
          'url', 'priority', 'access', 'tier', 'status']

# Purpose is its own axis (review P2): what the link is FOR, apart
# from how it is reached (kind: direct/search/buy) and what it
# costs (access: open/free/subscription). The site groups by this:
# database (Discogs / MusicBrainz / IA / Last.fm / Libre.fm),
# buy (Bandcamp), listen (streaming searches).
PURPOSE = {'bandcamp': 'buy', 'internetarchive': 'database',
           'soundcloud': 'listen', 'youtube': 'listen',
           'discogs': 'database', 'musicbrainz': 'database',
           'librefm': 'database', 'deezer': 'listen',
           'spotify': 'listen', 'applemusic': 'listen',
           'lastfm': 'database'}

# service -> (priority, access). Open first, closed services kept.
SERVICE_ORDER = {'bandcamp': (1, 'open'),
                 'internetarchive': (2, 'open'),
                 'soundcloud': (3, 'free'),
                 'youtube': (4, 'free'),
                 'discogs': (5, 'open'),
                 'musicbrainz': (6, 'open'),
                 'librefm': (7, 'open'),
                 'deezer': (8, 'subscription'),
                 'spotify': (9, 'subscription'),
                 'applemusic': (10, 'subscription'),
                 'lastfm': (11, 'free')}


def links_for(entity, bandcamp_pages):
    name = entity['display_name']
    q = quote_plus(name)
    rows = []

    def add(service, kind, url):
        priority, access = SERVICE_ORDER[service]
        rows.append(dict(entity_id=entity['entity_id'],
                         display_name=name, service=service,
                         kind=kind, purpose=PURPOSE[service],
                         url=url, priority=priority,
                         access=access, status='unreviewed'))

    page = bandcamp_pages.get(entity['entity_id']) or \
        bandcamp_pages.get(name)
    if page:
        add('bandcamp', 'buy', page)
    else:
        add('bandcamp', 'search', f'https://bandcamp.com/search?q={q}')
    add('internetarchive', 'search',
        'https://archive.org/search?' + urlencode({'query': name}))
    add('soundcloud', 'search', f'https://soundcloud.com/search?q={q}')
    add('youtube', 'search',
        f'https://www.youtube.com/results?search_query={q}')
    if entity['discogs_id']:
        add('discogs', 'direct',
            f"https://www.discogs.com/artist/{entity['discogs_id']}")
    if entity['mbid']:
        add('musicbrainz', 'direct',
            f"https://musicbrainz.org/artist/{entity['mbid']}")
    add('librefm', 'search', f'https://libre.fm/music/{q}')
    add('deezer', 'search', f'https://www.deezer.com/search/{q}')
    add('spotify', 'search', f'https://open.spotify.com/search/{q}')
    add('applemusic', 'search',
        f'https://music.apple.com/jp/search?term={q}')
    add('lastfm', 'search', f'https://www.last.fm/music/{q}')
    rows = sorted(rows, key=lambda r: r['priority'])
    # Display tiers, so the page is not a wall of links: Bandcamp
    # and Internet Archive are always primary; the third primary
    # slot goes to a direct ID link when one exists, else to the
    # next service by priority. Everything else sits behind one
    # "more ways to listen" tap — convenience loses nothing,
    # Spotify stays one tap away, just not on the front row.
    direct = next((r for r in rows if r['kind'] == 'direct'), None)
    primary_ids = {id(rows[0]), id(rows[1])}
    primary_ids.add(id(direct) if direct else id(rows[2]))
    for row in rows:
        row['tier'] = 'primary' if id(row) in primary_ids else 'more'
    return rows


def bandcamp_pages():
    """entity display names -> Bandcamp page URL, from web sources
    and the collected queue (both are project-curated lists)."""
    pages = {}
    path = ROOT / 'data' / 'web_sources.csv'
    if path.exists():
        with path.open(encoding='utf8', newline='') as stream:
            for row in csv.DictReader(stream):
                if row['source'] == 'bandcamp':
                    pages[row['name']] = row['url']
    return pages


@collection_policy.paused
def main():
    pages = bandcamp_pages()
    rows = []
    for entity in read('entities'):
        if entity['entity_type'] in ('person', 'group'):
            rows += links_for(entity, pages)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    direct = sum(1 for r in rows if r['kind'] == 'direct')
    buy = sum(1 for r in rows if r['kind'] == 'buy')
    print(f'outlinks: {len(rows)}件 (direct {direct}, buy {buy}, '
          f'ほか検索リンク) → {OUT}（全て unreviewed）')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
