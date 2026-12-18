"""Offline parsing of existing fixtures only. No client discovery or downloads."""
import html
import json
import re
from urllib.parse import urljoin
import collection_policy

def bandcamp_releases(html_text, base_url):
    links = sorted(set(re.findall(
        r'href="((?:https?://[^"]+)?/(?:album|track)/[^"]+)"', html_text)))
    return [urljoin(base_url, link) for link in links]


def bandcamp_release(html_text, url):
    """Parse one release page into queue rows (album + its tracks)."""
    album, artist, published, tracks = '', '', '', []
    for block in re.findall(
            r'<script\b[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
            html_text, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get('@type') == 'MusicAlbum':
            album = data.get('name', '')
            artist = (data.get('byArtist') or {}).get('name', '')
            published = data.get('datePublished', '')
            for pos, t in enumerate(
                    (data.get('track') or {}).get('itemListElement', []),
                    start=1):
                item = t.get('item') or {}
                tracks.append(dict(
                    title=item.get('name', ''), duration='',
                    track_id=str(item.get('@id', '') or ''),
                    position=pos,
                    track_url=item.get('@id', '') or ''))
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
            for pos, t in enumerate(data.get('trackinfo', []), start=1):
                dur = t.get('duration')
                link = t.get('title_link') or ''
                tracks.append(dict(
                    title=t.get('title', ''),
                    duration=str(int(dur)) if dur else '',
                    track_id=str(t.get('track_id') or t.get('id') or ''),
                    position=pos,
                    track_url=urljoin(url, link) if link else ''))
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


collect = collection_policy.deny

if __name__ == '__main__':
    raise SystemExit(collection_policy.NOTICE)
