"""Stable identities and validated references for the offline catalogue."""
import csv
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'data' / 'v1'


def read(name):
    with (ROOT / (name + '.csv')).open(encoding='utf8', newline='') as stream:
        return list(csv.DictReader(stream))


def fold(s):
    s = unicodedata.normalize('NFKC', s).lower()
    return re.sub(r'[\s・‐‑–—-]+', '', ''.join(
        unicodedata.normalize('NFD', c)[0] if 'LATIN' in unicodedata.name(c, '') else c
        for c in s))


def pattern(term):
    token=fold(term)
    if re.fullmatch('[a-z]+',token):
        return r'(?<![a-z])'+re.escape(token)+r'(?![a-z])'
    return re.escape(token)


def matches(text, term):
    return bool(re.search(pattern(term), ' '.join(map(fold,text.split()))+' '+fold(text)))


def unique(rows, key):
    items = {r[key]: r for r in rows}
    if len(items) != len(rows) or '' in items:
        raise ValueError(key)
    return items


def registry():
    d = {k: read(k) for k in ('names','entities','entity_links','reading','albums','documents',
         'observations','entity_places','work_places','places','releases','archive_ids','video_ids')}
    entities = unique(d['entities'], 'entity_id')
    places = unique(d['places'], 'place_id')
    for rows in d.values():
        for row in rows:
            for key, value in row.items():
                if key in ('entity_id','subject_id','object_id','work_id','release_group_id') and value not in entities:
                    raise ValueError((key, value))
                if key in ('place_id','parent_place_id') and value and value not in places:
                    raise ValueError(value)
    for p in places.values():
        if bool(p['lat']) != bool(p['lon']) or (p['lat'] and
                (abs(float(p['lat'])) > 90 or abs(float(p['lon'])) > 180)):
            raise ValueError(p)
    for e in entities.values():
        e['labels'] = list(dict.fromkeys([e['display_name']] + [
            n['name_text'] for n in d['names'] if n['entity_id'] == e['entity_id']]))
    return d


def resolve(d, term):
    return [e['entity_id'] for e in d['entities'] if any(fold(term)==fold(n) for n in e['labels'])]
