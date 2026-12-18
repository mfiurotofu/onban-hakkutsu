"""The public compiler has no legacy registry, network or expiring-cache input."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(__file__).resolve().parent / 'data'


def load(name):
    return json.loads((DATA/name).read_text(encoding='utf8'))


def fingerprint(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode()).hexdigest()


def permit(policy, key, value, bulk=False):
    rule = policy['decisions'].get(key, {})
    if key in policy['withdrawn'] or rule.get('state') != 'approved':
        return None
    terms = policy['terms'].get(rule.get('terms'))
    if not terms or not all(terms.get(k) for k in ('license','method','attribution','basis','checked')):
        return None
    if terms.get('permanent') is not True or terms.get('display') is not True:
        return None
    if bulk and terms.get('bulk') is not True:
        return None
    # Finite permissions cannot be enforced after a portable file is copied.
    if rule.get('expires') or terms.get('expires') or rule.get('sha256') != fingerprint(value):
        return None
    if date.fromisoformat(terms['checked']) > date.today():
        return None
    return {k:terms[k] for k in ('license','attribution','method','basis','checked','bulk')}


def approved_features(bulk):
    policy = load('publication.json')
    items = load('permanent/features.json')
    refs = load('references/links.json')
    approved = []
    for item in items:
        sources = [dict(s, url=refs.get(s['id'])) for s in item['sources']]
        value = dict(item, sources=sources)
        if any(s['id'] in policy['withdrawn'] or not s['url'] for s in sources):
            continue
        terms = permit(policy, 'feature:'+item['id'], value, bulk)
        if terms:
            approved.append(dict(value, rights=terms))
    return approved


def catalogue(bulk=False):
    policy = load('publication.json')
    links = load('references/links.json')
    places = load('permanent/places.json')
    keys = """names entities entity_links reading albums documents observations
        entity_places work_places places releases archive_ids video_ids identity_evidence
        external_links link_pages web_items link_checks artwork release_sources tracks
        track_sources concerts concert_tracks concert_sources concert_references mb_graph
        work_matches work_release_credits discogs_work_matches discogs_catalog discogs_credits
        source_credits channels discovered_sources credits rows ia""".split()
    data = dict({k: [] for k in keys}, refs={}, metrics={}, provenance={}, land='')
    entities = {}
    for key, note in load('permanent/notes.json').items():
        url = links.get(key)
        terms = permit(policy, key, [note, url], bulk)
        if not terms or not url or urlsplit(url).scheme != 'https':
            continue
        ids = list(note['subjects'])
        if any(i in policy['withdrawn'] for i in ids):
            continue
        data['provenance'][key] = dict(terms, source=url)
        for entity_id, (kind, name, status, *aliases) in note['subjects'].items():
            entity = dict(entity_id=entity_id, entity_type=kind, display_name=name,
                          status=status, labels=[name, *aliases])
            if entities.setdefault(entity_id, entity) != entity:
                raise ValueError('Conflicting editorial identity')
            data['documents'].append(dict(entity_id=entity_id, kind=note['kind'],
                title=note['title'], credit=note.get('roles',{}).get(entity_id,'関連資料'),
                edition=terms['attribution'], url=url, evidence=key))
        data['web_items'].append(dict(item_id=key, source='編集書誌', title=note['title'],
            url=url, note=note['kind'], subjects=ids, evidence=key))
        for a, predicate, b, detail in note.get('relations', []):
            if a not in ids or b not in ids:
                raise ValueError('Missing relation endpoint')
            data['entity_links'].append(dict(subject_id=a, predicate=predicate, object_id=b,
                detail=detail, valid_from='', valid_to='', source_url=url,
                source_detail=note['title'], evidence=key))
        if 'place' in note:
            place_id, relation, period = note['place']
            place = places.get(place_id)
            geo = permit(policy, place_id, place, bulk)
            if not geo or not place:
                continue
            data['provenance'][place_id] = dict(geo, source=place.get('source') or url)
            data['places'].append(place)
            work = relation == 'recorded_at'
            data['work_places' if work else 'entity_places'].append({
                'work_id' if work else 'entity_id':ids[0], 'place_id':place_id,
                'place_relation':relation,'period_label':period,'source_url':url,'evidence':key})
    data['entities'] = list(entities.values())
    if not bulk:
        land = (DATA/'permanent/land.b64').read_text().strip()
        terms = permit(policy, 'land', land)
        if terms:
            data['land'] = land
            data['provenance']['land'] = dict(terms, source='SCHEMA.md')
    return data
