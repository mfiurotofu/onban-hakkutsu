"""Check catalog keys and search titles, channels and tentative credits."""
import csv
import re
import sys
from credits import credit
from registry import fold, registry, resolve, matches, pattern
from pathlib import Path

def load(name):
    records = {}
    with (Path(__file__).parent / 'data' / (name + '.csv')).open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream):
            key = row['video_id']
            if not re.fullmatch(r'[\w-]{11}', key, re.ASCII) or key in records:
                raise ValueError((name, key))
            records[key] = row
    return records

def table(name):
    with (Path(__file__).parent / 'data' / (name + '.csv')).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def sources():
    by_name = {}
    ids = set()
    for row in table('sources'):
        name, cid = row['channel'], row['channel_id']
        if not re.fullmatch(r'UC[0-9a-zA-Z_-]{22}', cid) or cid in ids:
            raise ValueError('Invalid or duplicate channel ID: ' + cid)
        if not name or name in by_name or not row['section'].strip():
            raise ValueError('Invalid or duplicate channel: ' + name)
        by_name[name] = row
        ids.add(cid)
    return by_name


def raw_posts():
    # Preserve the historical exports. Only their file layouts differ.
    first, titles = load('videos'), load('titles')
    if not first or first.keys() != titles.keys():
        raise ValueError('Inconsistent video IDs')
    for key, row in first.items():
        yield {**row, 'original_title': titles[key]['original_title']}
    for filename in ('expansion', 'updates'):
        yield from load(filename).values()


def index():
    channels = sources()
    videos, titles, candidates = {}, {}, {}
    for row in raw_posts():
        key, name, title = row['video_id'], row['channel'], row['original_title']
        if key in videos:
            raise ValueError('Duplicate ID: ' + key)
        if name not in channels or not title.strip():
            raise ValueError('Unknown channel or missing title: ' + key)
        videos[key] = dict(channels[name], video_id=key, original_title=title,
                           position=row.get('position',''), published=row.get('published',''),
                           duration_seconds=row.get('duration_seconds',''))
        titles[key] = dict(video_id=key, original_title=title)
        candidates[key] = dict(section=channels[name]['section'],
                               artist_candidate=credit(name,title) or '')
    archive = {}
    imported_path = Path(__file__).parent / 'data' / 'archive_imports.csv'
    imported = table('archive_imports') if imported_path.exists() else []
    for row in table('archive') + imported:
        key = row['identifier']
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', key) or key in archive:
            raise ValueError('Invalid or duplicate archive ID: ' + key)
        if row['url'] != 'https://archive.org/details/' + key:
            raise ValueError('Mismatched URL: ' + key)
        if row['youtube_id'] and row['youtube_id'] not in videos:
            raise ValueError('Unknown YouTube ID: ' + key)
        if not row['title'].strip():
            raise ValueError('Missing archive title: ' + key)
        archive[key] = row
    return videos, titles, candidates, archive


def find(terms, source='all', relation=None):
    videos, titles, candidates, archive = index()
    d = registry()
    query = ' '.join(terms)
    exact = resolve(d, query)
    if source in ('all','entity') and not relation:
        for e in d['entities']:
            if e['entity_id'] in exact or (not exact and all(
                    any(matches(n,t) for n in e['labels']) for t in terms)):
                yield ('名義',e['entity_id'],e['entity_type'],e['display_name'])
    if source=='entity' or len(exact)>1:
        return
    groups = [[fold(x) for x in e['labels']] for e in d['entities']]
    keys = [next((g for g in groups if fold(t) in g),[fold(t)]) for t in
            ([query] if exact else query.split())]
    checks=[re.compile('|'.join(map(pattern,g))) for g in keys]
    def hit(fields):
        text = ' '.join(fold(x) for f in fields for x in f.split()) + ' ' + ' '.join(map(fold,fields))
        return all(check.search(text) for check in checks)

    if source != 'youtube':
        for item in archive.values():
            if relation and item['relation'] != relation:
                continue
            if hit(item.values()):
                link = 'https://youtu.be/' + item['youtube_id'] if item['youtube_id'] else ''
                yield ('IA', item['relation'], item['title'], item['subjects'], item['note'], item['url'], link)
    if source != 'ia' and not relation:
        for key, video in videos.items():
            title = titles[key]['original_title']
            if hit([title, video['channel'], *candidates[key].values()]):
                yield (video['channel'], title, 'https://youtu.be/' + key)


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', choices=['all', 'ia', 'youtube','entity'], default='all')
    p.add_argument('--relation', help='Internet Archive の関係区分で絞り込み')
    p.add_argument('terms', nargs='*')
    args = p.parse_args()
    if args.source == 'youtube' and args.relation:
        p.error('--relation is only available for Internet Archive')
    if not args.terms and not args.relation and args.source == 'all':
        videos, _, _, archive = index()
        print(len(videos), 'YouTube IDs OK,', len(archive), 'Internet Archive IDs OK')
    else:
        from resolve_url import parse_url, resolve
        if args.terms and parse_url(' '.join(args.terms)):
            for result in resolve(' '.join(args.terms)):
                print(*result, sep='\t')
        else:
            for result in find(args.terms, args.source, args.relation):
                print(*result, sep='\t')
