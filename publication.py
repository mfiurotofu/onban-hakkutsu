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
    if key in policy['withdrawn'] or rule.get('original_id') in policy['withdrawn'] or rule.get('state') != 'approved':
        return None
    terms = policy['terms'].get(rule.get('terms'))
    required = ('license','method','attribution','basis','checked','provider',
                'terms_version','renewal','deletion','unverified')
    if not terms or not all(terms.get(k) for k in required):
        return None
    if terms.get('eligibility') != 'local' or terms.get('acquisition') != 'existing':
        return None
    if terms.get('permanent') is not True or terms.get('link') is not True:
        return None
    if not bulk and terms.get('display') is not True:
        return None
    if bulk and terms.get('bulk') is not True:
        return None
    # Finite permissions cannot be enforced after a portable file is copied.
    if rule.get('expires') or terms.get('expires') or rule.get('sha256') != fingerprint(value):
        return None
    if date.fromisoformat(terms['checked']) > date.today():
        return None
    fields = ('provider','license','license_url','attribution','method','basis','checked',
              'acquired_at','terms_version','eligibility','acquisition','permanent','link',
              'display','bulk','embed','renewal','deletion','unverified')
    return dict({k:terms.get(k) for k in fields}, original_id=rule.get('original_id',key),
                origin=rule.get('origin','編集台帳'))


def approved_features(bulk):
    policy = load('publication.json')
    items = load('permanent/features.json')
    refs = load('references/links.json')
    approved = []
    for item in items:
        sources = [dict(s, url=refs.get(s['id'])) for s in item['sources']]
        value = dict(item, sources=sources)
        if any(s['id'] in policy['withdrawn'] or s['url'] in policy['withdrawn'] or not s['url'] for s in sources):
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
        if not terms or not url or url in policy['withdrawn'] or urlsplit(url).scheme != 'https':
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
            url=url, note=note['kind'], subjects=ids, evidence=key, guide=note.get('guide', '')))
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
    # A notice is not a performance. Never promote a printed name to an artist ID.
    data['notices'] = []
    for key, show in load('permanent/notices.json').items():
        url = links.get(key)
        terms = permit(policy, key, [show, url], bulk)
        if not terms or policy['decisions'][key]['terms'] != 'kaala':
            continue
        if not url or not terms['license_url'] or show['status'] != 'announced':
            continue
        ids = {url, show['source_id'], show['show_id']}
        ids.update(show['show_id'] + '/' + slot['slot_id'] for slot in show['slots'])
        if ids.intersection(policy['withdrawn']):
            continue
        data['provenance'][key] = dict(terms, source=url)
        data['notices'].append(dict(show, evidence=key))
    add_records(data, entities, policy, bulk)
    data['entities'] = list(entities.values())
    if not bulk:
        land = (DATA/'permanent/land.b64').read_text().strip()
        terms = permit(policy, 'land', land)
        if terms:
            data['land'] = land
            data['provenance']['land'] = dict(terms, source='SCHEMA.md')
    return data


# Only these fields survive each acquisition route. A newly added column,
# even in a signed-off record, cannot silently become part of an export.
FIELDS = {
    'entity_links': ('mb-core', 'subject_id predicate object_id'),
    'albums': ('mb-core', 'entity_id title release_group'),
    'ia': ('ia-index', 'identifier title relation'),
    'releases': ('edition', 'release_id release_group_id label release_date'),
    'concerts': ('concert', 'concert_id artist_id date title venue status'),
    'concert_tracks': ('concert', 'concert_id track_id position track'),
    'concert_sources': ('yt-reference', 'concert_id track_id kind status'),
    'track_sources': ('yt-reference', 'track_id start_seconds position kind track medium'),
}


def add_records(data, entities, policy, bulk):
    links = load('references/records.json')
    records = load('permanent/records.json')
    withdrawn = set(policy['withdrawn'])
    tracks, concerts, segments = {}, set(), set()
    # Load parents first regardless of the order in the input file.
    for key, record in sorted(records.items(), key=lambda pair: {'concerts':0, 'concert_sources':2}.get(pair[1].get('kind'),1)):
        ref = links.get(key)
        terms = permit(policy, key, [record, ref], bulk)
        if not terms or not ref or record['kind'] not in FIELDS:
            continue
        kind = record['kind']
        route, allowed = FIELDS[kind]
        if policy['decisions'][key]['terms'] != route:
            continue
        source = ref['source']
        if any(urlsplit(url).scheme != 'https' for url in ref.values()):
            continue
        fields = {k:record['fields'][k] for k in allowed.split()}
        ids = list(record['subjects'])
        if withdrawn.intersection(ids + list(ref.values()) + list(
                fields.get(k,'') for k in ('identifier','release_group','track_id','concert_id'))):
            continue
        if kind in ('concert_tracks','concert_sources') and fields['concert_id'] not in concerts:
            continue
        if kind == 'concert_sources' and fields['track_id'] and fields['track_id'] not in tracks:
            continue
        for i, (typ, name, status) in record['subjects'].items():
            entity = dict(entity_id=i, entity_type=typ, display_name=name, status=status, labels=[name])
            existing = entities.setdefault(i,entity)
            if existing['display_name'] != name or existing['entity_type'] != typ:
                raise ValueError('Inconsistent subject')
        data['provenance'][key] = dict(terms, source=source)
        fields['evidence'] = key
        if kind == 'entity_links':
            if fields['predicate'] != 'member_of' or not {fields['subject_id'],fields['object_id']} <= set(ids):
                raise ValueError('Inconsistent membership')
            fields.update(detail='所属歴。時期・共演は未確認',source_url=source,
                          valid_from='',valid_to='',source_detail='MusicBrainz / CC0')
        elif kind == 'ia':
            fields.update(url=source, subjects='|'.join(entities[i]['display_name'] for i in ids),
                          note='手動書誌。資料の公開範囲は提供元で確認',youtube_id='')
            data['archive_ids'].extend(dict(identifier=fields['identifier'],entity_id=i,evidence=key) for i in ids)
        elif kind == 'concert_sources':
            fields.update(url=ref['target'], evidence_url=source, note='記事中の YouTube リンク。録音・完全性は未確認')
        elif kind != 'albums':
            fields['source_url'] = source
        if kind == 'concerts':
            concerts.add(fields['concert_id'])
        if 'track' in fields:
            track = fields.pop('track')
            t = {k:track[k] for k in ('track_id','title','artist_id','status')}
            if t['track_id'] != fields['track_id'] or t['artist_id'] not in ids:
                raise ValueError('Inconsistent track')
            stored = tracks.setdefault(t['track_id'], dict(t, evidence=[]))
            if any(stored[k] != v for k,v in t.items()):
                raise ValueError('Conflicting track')
            stored['evidence'].append(key)
        if kind == 'track_sources':
            url = ref['target']
            medium = fields.pop('medium')
            fields.update(record_url=url, note=medium+' · 編集部の曲順対照')
            if url not in segments:
                segments.add(url)
                data['web_items'].append(dict(item_id=key, source='YouTube', title='メトロファルス · '+medium,
                    url=url, note='曲順対照', subjects=ids, evidence=key))
        data[kind].append(fields)
    data['tracks'] = list(tracks.values())
