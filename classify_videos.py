"""Classify catalogue videos: music vs non-music candidates.

The catalogue ingests whole upload playlists, so live-stream
archives, talk videos and other non-music uploads ride along.
This tool *proposes* a verdict per video from the title and the
duration only (both already in the local tables; no API calls):

- keep              music, or nothing suspicious found
- document          reference material, not a digging target:
                    trailers of works, and music premiered or
                    presented through a stream (kept in the index
                    as 文献， excluded from Dig)
- review            weak signals only (very long/short, talk words
                    that also occur in music programmes, ...)
- exclude_candidate strong non-music signals (stream archives,
                    game commentary, interviews, lectures, ...)

DJ content is explicitly wanted: any DJ marker (DJ / D.J. /
ディージェー / DJ set / DJ mix) forces keep before any other rule,
even for streamed DJ sets.

Proposals land in .filter-cache/classification.csv with
status=unreviewed. Nothing is removed from the catalogue by this
tool; a human reviews the candidates and only then maintains an
exclusion list.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '.filter-cache' / 'classification.csv'
FIELDS = ['video_id', 'channel', 'section', 'title',
          'duration_seconds', 'verdict', 'reasons', 'status']

# Streamed / broadcast-delivery wording. Plain ライブ/LIVE is a
# concert word in this catalogue and must NOT match on its own.
STREAM_WORDS = ['ライブ配信', '生配信', '生放送', '配信アーカイブ',
                '雑談配信', '作業配信', 'ゲーム配信', '同時視聴',
                'live stream', 'livestream', 'live streaming',
                'streaming live', '24/7 stream', 'on air stream']
# Strong non-music wording.
NONMUSIC_WORDS = ['ゲーム実況', '実況プレイ', '記者会見', '講演会',
                  'シンポジウム', 'ニュース速報', 'news report']
# Reference material: about a work, or a work delivered through a
# stream. Interviews and documentaries are documents too — they may
# be about music, and as unreviewed candidates the safe side is to
# keep them as reference material, never digging targets.
DOCUMENT_WORDS = ['trailer', '予告編', 'インタビュー', 'interview',
                  'documentary', 'ドキュメンタリー']
# Words that occur in non-music uploads but also in music
# programmes; alone they only earn a review.
REVIEW_WORDS = ['雑談', 'トーク', 'talk show', 'ポッドキャスト',
                'podcast', 'ラジオドラマ', '朗読', '落語', 'asmr',
                '講座', 'lecture', 'メイキング', '裏側', 'vlog']
DJ_WORDS = ['ディージェー', 'ｄｊ']
MUSIC_WORDS = ['full album', 'full ep', 'full lp', 'album', 'ep]',
               'single]', '7inch', '12inch', 'vinyl', 'cassette',
               'mixtape', 'mix tape', 'compilation']


def has(text, words):
    return [w for w in words if w in text]


import re
DJ_RE = re.compile(r'(?<![a-z])d\.?j\.?(?![a-z])')


def is_dj(text):
    return bool(DJ_RE.search(text)) or bool(has(text, DJ_WORDS))


def classify(title, duration):
    """Return (verdict, reasons). duration may be '' or seconds."""
    text = ' ' + title.casefold() + ' '
    reasons = []
    if is_dj(text):
        return 'keep', ['dj']
    document = has(text, DOCUMENT_WORDS)
    if document:
        return 'document', ['document:' + w for w in document]
    stream = has(text, STREAM_WORDS)
    if stream:
        music = has(text, MUSIC_WORDS)
        if music or 'feat.' in text:
            return 'document', (['stream:' + w for w in stream]
                                + ['streamed-music'])
        reasons += ['stream:' + w for w in stream]
    nonmusic = has(text, NONMUSIC_WORDS)
    if nonmusic:
        reasons += ['nonmusic:' + w for w in nonmusic]
    if reasons:
        return 'exclude_candidate', reasons
    review = has(text, REVIEW_WORDS)
    if review:
        reasons += ['review:' + w for w in review]
    try:
        seconds = int(duration)
    except (TypeError, ValueError):
        seconds = 0
    music = has(text, MUSIC_WORDS)
    if seconds >= 4 * 3600 and not music:
        reasons.append('long>=4h')
    if 0 < seconds <= 20:
        reasons.append('short<=20s')
    if reasons:
        return 'review', reasons
    return 'keep', ['music'] if music else []


def load_videos(root=ROOT):
    videos = {}

    def add(video_id, channel, section, title, duration):
        if video_id and video_id not in videos:
            videos[video_id] = dict(
                video_id=video_id, channel=channel, section=section,
                title=title, duration_seconds=duration)

    def rows(name):
        path = root / 'data' / name
        if path.exists():
            with path.open(encoding='utf8', newline='') as stream:
                yield from csv.DictReader(stream)

    for row in rows('expansion.csv'):
        add(row['video_id'], row['channel'], row.get('section', ''),
            row['original_title'], row.get('duration_seconds', ''))
    titles = {r['video_id']: r for r in rows('titles.csv')}
    for row in rows('videos.csv'):
        title = titles.get(row['video_id'], {})
        add(row['video_id'], row['channel'], '',
            title.get('original_title', ''), row.get('duration_seconds', ''))
    return list(videos.values())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--summary', action='store_true',
                        help='print counts only, write nothing')
    args = parser.parse_args(argv)
    videos = load_videos()
    counts, by_channel = {}, {}
    out_rows = []
    for video in videos:
        verdict, reasons = classify(video['title'],
                                    video['duration_seconds'])
        counts[verdict] = counts.get(verdict, 0) + 1
        if verdict != 'keep':
            by_channel.setdefault(video['channel'], {})
            by_channel[video['channel']][verdict] = (
                by_channel[video['channel']].get(verdict, 0) + 1)
            out_rows.append({**video, 'verdict': verdict,
                             'reasons': ';'.join(reasons),
                             'status': 'unreviewed'})
    print(f"videos: {len(videos)}  " + '  '.join(
        f'{k}: {v}' for k, v in sorted(counts.items())))
    for channel, c in sorted(by_channel.items(),
                             key=lambda kv: -sum(kv[1].values()))[:10]:
        print(f'  {channel}: ' + ', '.join(
            f'{k} {v}' for k, v in sorted(c.items())))
    if not args.summary:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with OUT.open('w', encoding='utf8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(out_rows)
        print(f'書いた分: {len(out_rows)}件 → {OUT}（全て unreviewed）')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
