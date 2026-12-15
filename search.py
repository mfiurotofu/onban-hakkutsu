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

if __name__ == '__main__':
    videos, titles, candidates = map(load, ('videos', 'titles', 'candidates'))
    if not videos or not videos.keys() == titles.keys() == candidates.keys():
        raise ValueError('Inconsistent video IDs')
    for key, row in load('expansion').items():
        if key in videos:
            raise ValueError('Duplicate ID: ' + key)
        titles[key] = videos[key] = row
        candidates[key] = {'section': row['section']}
    print(len(videos), 'IDs OK')
    terms = list(map(fold, sys.argv[1:]))
    if terms:
        for key, video in videos.items():
            title = titles[key]['original_title']
            content = fold(' '.join([title, video['channel'], *candidates[key].values()]))
            if all(term in content for term in terms):
                print(video['channel'], title, 'https://youtu.be/' + key, sep='\t')
