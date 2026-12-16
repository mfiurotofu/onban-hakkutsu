"""Collect Bandcamp / SoundCloud pages into an unreviewed queue.

The catalogue's ingestion targets were YouTube channels and the
Internet Archive. This adds the two web sources the project lead
chose, in the same shape as ia_collect.py: sources are listed in
data/web_sources.csv (source,name,url,section), fetched pages are
cached under .web-cache/, and results land in
.web-cache/queue.csv with status=unreviewed. Nothing here writes
the main tables; a human curates the queue.

Bandcamp: an artist/label page enumerates its /album/ and /track/
links; each release page carries JSON-LD / TralbumData with the
track list, durations and release date. The release URL is also
the buy page, which the site's outbound links reuse.

SoundCloud: a profile page's hydration JSON identifies the user.
Track listing needs an api-v2 client_id: the tool tries the page's
own public assets in memory, then the SOUNDCLOUD_CLIENT_ID
environment variable, and otherwise registers the profile only and
says so in the log. No credential is stored.
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlencode

from ext_match import Fetcher, RateStopped

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.web-cache'
FIELDS = ['source', 'page_name', 'item_type', 'title', 'track_title',
          'duration_seconds', 'published', 'url', 'status']


def bandcamp_releases(html_text, base_url):
    links = sorted(set(re.findall(
        r'href="((?:https?://[^"]+)?/(?:album|track)/[^"]+)"', html_text)))
    return [urljoin(base_url, link) for link in links]


def bandcamp_release(html_text, url):
    """Parse one release page into queue rows (album + its tracks)."""
    album, artist, published, tracks = '', '', '', []
    for block in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>',
            html_text, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get('@type') == 'MusicAlbum':
            album = data.get('name', '')
            artist = (data.get('byArtist') or {}).get('name', '')
            published = data.get('datePublished', '')
            for t in (data.get('track') or {}).get('itemListElement', []):
                item = t.get('item') or {}
                tracks.append((item.get('name', ''), ''))
    if not tracks:
        m = re.search(r'data-tralbum="([^"]+)"', html_text)
        if m:
            import html as html_mod
            try:
                data = json.loads(html_mod.unescape(m.group(1)))
            except ValueError:
                data = {}
            album = album or (data.get('current') or {}).get('title', '')
            artist = artist or data.get('artist', '')
            for t in data.get('trackinfo', []):
                dur = t.get('duration')
                tracks.append((t.get('title', ''),
                               str(int(dur)) if dur else ''))
    return album, artist, published, tracks


def soundcloud_user(html_text):
    m = re.search(r'window\.__sc_hydration = (\[.*?\]);\s*</script>',
                  html_text, re.S)
    if not m:
        return None
    for item in json.loads(m.group(1)):
        if item.get('hydratable') == 'user':
            return item.get('data') or {}
    return None


def soundcloud_client_id(fetcher, page_html):
    if os.environ.get('SOUNDCLOUD_CLIENT_ID'):
        return os.environ['SOUNDCLOUD_CLIENT_ID']
    patterns = [r'client_id["\']?\s*[:=]\s*["\']([A-Za-z0-9_-]{20,})["\']',
                r'"client_id":"([A-Za-z0-9_-]{20,})"']
    for src in re.findall(r'src="(https://[^"]+\.js)"', page_html):
        try:
            js = fetcher.fetch_text('soundcloud', src)
        except Exception:
            continue
        for pattern in patterns:
            m = re.search(pattern, js)
            if m:
                return m.group(1)
    return None


def collect(source_row, fetcher, limit):
    source, name = source_row['source'], source_row['name']
    url = source_row['url']
    rows, notes = [], []
    if source == 'bandcamp':
        page = fetcher.fetch_text(source, url)
        releases = bandcamp_releases(page, url)
        notes.append(f'releases: {len(releases)}')
        for release_url in releases[:limit] if limit else releases:
            html_text = fetcher.fetch_text(source, release_url)
            album, artist, published, tracks = bandcamp_release(
                html_text, release_url)
            if not tracks:
                rows.append(dict(source=source, page_name=name,
                                 item_type='release', title=album or url,
                                 track_title='', duration_seconds='',
                                 published=published, url=release_url,
                                 status='unreviewed'))
            for title, dur in tracks:
                rows.append(dict(source=source, page_name=name,
                                 item_type='track',
                                 title=album, track_title=title,
                                 duration_seconds=dur,
                                 published=published, url=release_url,
                                 status='unreviewed'))
    elif source == 'soundcloud':
        page = fetcher.fetch_text(source, url)
        user = soundcloud_user(page)
        if not user:
            return [], ['profile: hydration not found']
        notes.append(f"user: {user.get('username', '')} "
                     f"(tracks: {user.get('track_count', '?')})")
        cid = soundcloud_client_id(fetcher, page)
        if not cid:
            notes.append('tracks: client_id が無いため未取得'
                         '（プロフィールのみ登録）')
            return [], notes
        api = ('https://api-v2.soundcloud.com/users/'
               f"{user['id']}/tracks?" + urlencode(
                   {'client_id': cid, 'limit': 200}))
        tracks = []
        for _ in range(10):  # api-v2 may answer an empty first page
            if 'client_id=' not in api:
                api += ('&' if '?' in api else '?') + 'client_id=' + cid
            try:
                data = fetcher.fetch(source, api)
            except Exception as exc:
                if tracks:
                    notes.append(f'tracks: 途中まで取得（{exc}）')
                    break
                raise
            tracks += data.get('collection', [])
            api = data.get('next_href')
            if not api:
                break
        for t in tracks:
            rows.append(dict(
                source=source, page_name=name, item_type='track',
                title=t.get('title', ''), track_title=t.get('title', ''),
                duration_seconds=str(int(t.get('duration', 0) / 1000)),
                published=(t.get('created_at') or '')[:10],
                url=t.get('permalink_url', ''), status='unreviewed'))
    return rows, notes


def main(argv=None, fetcher=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='all')
    parser.add_argument('--limit', type=int, default=0,
                        help='max releases per Bandcamp page (0 = all)')
    args = parser.parse_args(argv)
    with (ROOT / 'data' / 'web_sources.csv').open(
            encoding='utf8', newline='') as stream:
        sources = list(csv.DictReader(stream))
    if args.source != 'all':
        sources = [s for s in sources if s['source'] == args.source]
    fetcher = fetcher or Fetcher(cache_dir=CACHE)
    out_rows = []
    for row in sources:
        try:
            rows, notes = collect(row, fetcher, args.limit)
        except RateStopped as exc:
            rows, notes = [], [f'停止: {exc}']
        except Exception as exc:
            rows, notes = [], [f'error: {exc}']
        print(f"{row['source']} {row['name']}: {len(rows)}件 "
              + '; '.join(notes))
        out_rows += rows
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / 'queue.csv'
    exists = out.exists()
    with out.open('a', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerows(out_rows)
    print(f'queue: {len(out_rows)}件 → {out}（全て unreviewed）')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
