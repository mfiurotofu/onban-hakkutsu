"""Check catalog keys and search titles, channels and tentative credits."""
import csv
import re
import sys
import unicodedata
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

def fold(value):
    return ''.join(unicodedata.normalize('NFKC', value).casefold().split())


def table(name):
    with (Path(__file__).parent / 'data' / (name + '.csv')).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def index():
    videos, titles, candidates = map(load, ('videos', 'titles', 'candidates'))
    if not videos or not videos.keys() == titles.keys() == candidates.keys():
        raise ValueError('Inconsistent video IDs')
    for key, row in load('expansion').items():
        if key in videos:
            raise ValueError('Duplicate ID: ' + key)
        titles[key] = videos[key] = row
        candidates[key] = {'section': row['section']}
    archive = {}
    for row in table('archive'):
        key = row['identifier']
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', key) or key in archive:
            raise ValueError('Invalid or duplicate archive ID: ' + key)
        if row['url'] != 'https://archive.org/details/' + key:
            raise ValueError('Mismatched URL: ' + key)
        if row['youtube_id'] and row['youtube_id'] not in videos:
            raise ValueError('Unknown YouTube ID: ' + key)
        archive[key] = row
    return videos, titles, candidates, archive


def find(terms, source='all', relation=None):
    videos, titles, candidates, archive = index()
    groups = [[fold(x) for x in [a['name'], *a['aliases'].split('|')]] for a in table('aliases')]

    def hit(fields):
        text = ' '.join(map(fold, fields))
        return all(any(word in text for word in next((g for g in groups if term in g), [term]))
                   for term in map(fold, terms))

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
    p.add_argument('--source', choices=['all', 'ia', 'youtube'], default='all')
    p.add_argument('--relation', help='Internet Archive の関係区分で絞り込み')
    p.add_argument('terms', nargs='*')
    args = p.parse_args()
    if args.source == 'youtube' and args.relation:
        p.error('--relation is only available for Internet Archive')
    if not args.terms and not args.relation and args.source == 'all':
        videos, _, _, archive = index()
        print(len(videos), 'YouTube IDs OK,', len(archive), 'Internet Archive IDs OK')
    else:
        for result in find(args.terms, args.source, args.relation):
            print(*result, sep='\t')
