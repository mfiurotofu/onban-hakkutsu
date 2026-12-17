"""Compile the offline app. All external links stay inert until clicked."""
from pathlib import Path
import json
import sys
from urllib.parse import urlsplit
from datetime import date
from registry import registry, ROOT, unique
from search import index, table, sources
from credits import candidate_index
from features import pages


def catalog(*, bulk=False):
    videos, titles, _, archive = index()
    d = registry()
    ids = {x['entity_id']: x for x in d['entities']}
    d['identity_evidence'] = table('v1/identity_evidence') if (ROOT/'identity_evidence.csv').exists() else []
    evidence_keys = set()
    for row in d['identity_evidence']:
        entity = ids.get(row['entity_id'])
        field = row['identifier_type']
        key = (row['entity_id'],row['mbid'],field,row['identifier'])
        if key in evidence_keys or not entity or field not in ('discogs_id','wikidata_id') or not row['identifier'] or entity.get(field)!=row['identifier'] or entity.get('mbid')!=row['mbid'] or row['source_url']!='https://musicbrainz.org/artist/'+row['mbid']+'/relationships':
            raise ValueError(('identity evidence',row))
        evidence_keys.add(key)
        date.fromisoformat(row['checked_at'])
    for name in ('external_links','link_pages'):
        path = ROOT / (name + '.csv')
        d[name] = table('v1/' + name) if path.exists() else []
        for row in d[name]:
            u = urlsplit(row['url'])
            if row['entity_id'] not in ids or u.scheme not in ('http','https') or not u.hostname or u.username or u.password:
                raise ValueError((name, row))
            date.fromisoformat(row['checked_at'])
            if name == 'link_pages':
                if ids[row['entity_id']]['entity_type'] not in ('work','track') or row['mode'] not in ('supplement','replace'):
                    raise ValueError((name, row))
            elif row['purpose'] not in ('buy','listen','database','search') or row['kind'] not in ('direct','search'):
                raise ValueError((name, row))
    unique(d['link_pages'], 'entity_id')
    d['web_items'] = table('v1/web_items') if (ROOT / 'web_items.csv').exists() else []
    unique(d['web_items'], 'item_id')
    unique(d['web_items'], 'url')
    for row in d['web_items']:
        u = urlsplit(row['url'])
        host = u.hostname or ''
        valid_host = (row['source'] == 'Bandcamp' and host.endswith('.bandcamp.com')) or (row['source'] == 'SoundCloud' and host in ('soundcloud.com','www.soundcloud.com'))
        if not valid_host or u.scheme != 'https' or u.username or u.password or u.query or u.fragment or not row['title'] or (row['entity_id'] and row['entity_id'] not in ids):
            raise ValueError(('web_items', row))
        date.fromisoformat(row['checked_at'])
    d['link_checks'] = table('v1/link_checks') if (ROOT/'link_checks.csv').exists() else []
    unique(d['link_checks'],'url')
    for link in d['link_checks']:
        u=urlsplit(link['url'])
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or link['state'] not in ('ok','missing','restricted','redirect','unknown'):
            raise ValueError(('link observation',link))
        date.fromisoformat(link['checked_at'])
    d['artwork'] = table('v1/artwork') if (ROOT / 'artwork.csv').exists() else []
    for art in d['artwork']:
        if not art['record_key'].startswith(('work:','mb:','source:')):
            raise ValueError(('artwork key',art))
        for key in ('image_url','source_url'):
            u=urlsplit(art[key])
            if u.scheme != 'https' or not u.hostname or u.username or u.password:
                raise ValueError(('artwork URL',art))
        date.fromisoformat(art['checked_at'])
    unique(d['releases'],'release_id')
    d['release_sources'] = table('v1/release_sources') if (ROOT/'release_sources.csv').exists() else []
    release_ids = {r['release_id'] for r in d['releases']}
    release_pairs = set()
    for r in d['release_sources']:
        pair = (r['release_id'],r['record_url'])
        if r['release_id'] not in release_ids or pair in release_pairs:
            raise ValueError(('release source',r))
        release_pairs.add(pair)
        for field in ('record_url','source_url'):
            u = urlsplit(r[field])
            if u.scheme != 'https' or not u.hostname or u.username or u.password:
                raise ValueError(('release source URL',r))
    d['tracks'] = table('v1/tracks') if (ROOT/'tracks.csv').exists() else []
    d['track_sources'] = table('v1/track_sources') if (ROOT/'track_sources.csv').exists() else []
    tracks = unique(d['tracks'], 'track_id')
    for t in tracks.values():
        if not t['title'].strip() or t['artist_id'] not in ids or ids[t['artist_id']]['entity_type'] not in ('person','group') or t['status'] not in ('confirmed','provisional'):
            raise ValueError(('track',t))
    seen = set()
    for row in d['track_sources']:
        key = (row['track_id'],row['record_url'],row['start_seconds'])
        if key in seen or row['track_id'] not in tracks or row['kind'] not in ('segment','album_track','standalone','live','broadcast','alternate','cover'):
            raise ValueError(('track source',row))
        seen.add(key)
        for field in ('record_url','source_url'):
            u = urlsplit(row[field])
            if u.scheme != 'https' or not u.hostname or u.username or u.password:
                raise ValueError(('track URL',row))
        if (row['start_seconds'] and not row['start_seconds'].isdigit()) or (row['kind']=='segment' and not row['start_seconds']) or (row['position'] and (not row['position'].isdigit() or int(row['position'])<1)):
            raise ValueError(('track position',row))
    for name in ('concerts','concert_tracks','concert_sources','concert_references'):
        d[name]=table('v1/'+name) if (ROOT/(name+'.csv')).exists() else []
    concerts=unique(d['concerts'],'concert_id')
    for gig in concerts.values():
        date.fromisoformat(gig['date'])
        if gig['artist_id'] not in ids or ids[gig['artist_id']]['entity_type'] not in ('person','group') or gig['status'] not in ('reported','confirmed') or not gig['title']:
            raise ValueError(('concert',gig))
    for name in ('concert_tracks','concert_sources'):
        for row in d[name]:
            if row['concert_id'] not in concerts or (row['track_id'] and row['track_id'] not in tracks):
                raise ValueError((name,row))
            if row['track_id'] and tracks[row['track_id']]['artist_id'] != concerts[row['concert_id']]['artist_id']:
                raise ValueError(('concert artist mismatch',row))
            if name=='concert_tracks' and (not row['track_id'] or (row['position'] and (not row['position'].isdigit() or int(row['position'])<1))):
                raise ValueError(('concert track',row))
            if name=='concert_sources' and (row['kind'] not in ('full','single','excerpt','broadcast') or row['status'] not in ('candidate','confirmed') or (row['kind']=='single' and not row['track_id'])):
                raise ValueError(('concert source',row))
    for row in d['concert_references']:
        if row['artist_id'] not in ids:
            raise ValueError(('concert reference',row))
    for name in ('concerts','concert_tracks','concert_sources','concert_references'):
        for row in d[name]:
            for field in ('url','source_url','evidence_url'):
                if field not in row: continue
                u=urlsplit(row[field])
                if u.scheme!='https' or not u.hostname or u.username or u.password:
                    raise ValueError(('concert URL',row))
    d['mb_graph'] = table('v1/mb_graph') if (ROOT/'mb_graph.csv').exists() else []
    from enrich_relations import valid_id, key
    graph_keys = set()
    album_keys = {(r['entity_id'],r['release_group']) for r in d['albums']}
    for r in d['mb_graph']:
        k = key(r)
        subject = r['subject_id']
        if k in graph_keys or not valid_id(r['target_id']) or not r['title'] or r['kind'] not in ('release_group','artist_relation','co_credit','identity_candidate'):
            raise ValueError(('MB graph',r))
        if subject not in ids and not (subject.startswith('video:') and subject[6:] in videos and r['kind']=='identity_candidate') and not (subject.startswith('mbartist:') and valid_id(subject[9:]) and r['kind']!='identity_candidate'):
            raise ValueError(('MB graph subject',r))
        u=urlsplit(r['source_url'])
        if u.scheme!='https' or u.hostname!='musicbrainz.org' or u.username or u.password:
            raise ValueError(('MB graph source',r))
        date.fromisoformat(r['checked_at'])
        graph_keys.add(k)
        if r['kind']=='release_group' and subject in ids and (subject,r['target_id']) not in album_keys:
            d['albums'].append(dict(entity_id=subject,title=r['title'],release_group=r['target_id']))
            album_keys.add((subject,r['target_id']))
    d['work_matches'] = table('v1/work_matches') if (ROOT/'work_matches.csv').exists() else []
    d['work_release_credits'] = table('v1/work_release_credits') if (ROOT/'work_release_credits.csv').exists() else []
    from reconcile_works import bandcamp_album
    work_groups = {}
    group_owners = {}
    witness = set()
    web_work = {(r['entity_id'],r['url']) for r in d['web_items']}
    for r in d['releases']:
        if r['release_group_mbid']:
            group_owners.setdefault(r['release_group_mbid'],set()).add(r['release_group_id'])
            work_groups.setdefault(r['release_group_id'],set()).add(r['release_group_mbid'])
    for r in d['work_matches']:
        wid,gid,rid,aid=r['work_id'],r['release_group_mbid'],r['witness_release_mbid'],r['artist_id']
        if ids.get(wid,{}).get('entity_type')!='work' or ids.get(wid,{}).get('status')!='confirmed' or ids.get(aid,{}).get('entity_type') not in ('person','group') or not valid_id(gid) or not valid_id(rid) or not bandcamp_album(r['source_url']) or (wid,r['source_url']) not in web_work or not r['track_count'].isdigit() or int(r['track_count'])<3 or not r['source_title'] or not r['source_artist']:
            raise ValueError(('work match',r))
        if group_owners.get(gid,set())-{wid} or work_groups.get(wid,set())-{gid}:
            raise ValueError(('work match conflict',r))
        group_owners.setdefault(gid,set()).add(wid)
        work_groups.setdefault(wid,set()).add(gid)
        witness.add((wid,rid))
        date.fromisoformat(r['checked_at'])
        if (aid,gid) not in album_keys:
            d['albums'].append(dict(entity_id=aid,title=ids[wid]['display_name'],release_group=gid))
            album_keys.add((aid,gid))
    for r in d['work_release_credits']:
        if (r['work_id'],r['release_mbid']) not in witness or not valid_id(r['artist_mbid']) or not r['credited_name'] or not r['role'] or r['source_url']!='https://musicbrainz.org/release/'+r['release_mbid']+'/relationships':
            raise ValueError(('work credit',r))
        date.fromisoformat(r['checked_at'])
    d['discogs_work_matches'] = table('v1/discogs_work_matches')
    for r in d['discogs_work_matches']:
        if ids.get(r['work_id'],{}).get('entity_type')!='work' or not r['release_id'].isdigit() or not r['track_count'].isdigit() or int(r['track_count'])<3:
            raise ValueError(('Discogs work match',r))
    d['discogs_catalog'] = table('v1/discogs_catalog')
    d['discogs_credits'] = table('v1/discogs_credits')
    for r in d['discogs_catalog']+d['discogs_credits']:
        if not r['artist_id'].isdigit() or not r['release_id'].isdigit():
            raise ValueError(('Discogs ID',r))
        date.fromisoformat(r['checked_at'])
    d['source_credits'] = table('v1/source_credits')
    for r in d['source_credits']:
        if r['entity_id'] not in ids or r['source'] not in ('Discogs','Official') or not r['credited_name'] or not r['role'] or urlsplit(r['source_url']).scheme!='https':
            raise ValueError(('source credit',r))
        date.fromisoformat(r['checked_at'])
    d['channels'] = list(sources().values())
    d['discovered_sources'] = table('discovered_sources') if (ROOT.parent/'discovered_sources.csv').exists() else []
    rows = [[k,v['channel'],v['section'],titles[k]['original_title']]
            for k,v in videos.items()]
    refs = {r['投稿'].split('v=')[-1]:[r['参考資料'],list(r.values())[-1]] for r in table('references')}
    if not refs.keys() <= videos.keys():
        raise ValueError('Unknown reference')
    for name, key, ids in [('video_ids','video_id',videos),('archive_ids','identifier',archive)]:
        if any(x[key] not in ids for x in d[name]):
            raise ValueError(name)
    d['credits'] = candidate_index(rows, {x['video_id'] for x in d['video_ids']})
    metrics = {}
    for path in sorted(ROOT.glob('views-*.csv')):
        for key,row in unique(table('v1/'+path.stem),'video_id').items():
            if key not in videos or not row['views'].isdigit():
                raise ValueError(key)
            metrics[key] = [int(row['views']),path.stem[6:]]
    return dict(**d,features=pages(bulk=bulk),rows=rows,refs=refs,ia=list(archive.values()),metrics=metrics,
                land=(ROOT/'land.b64').read_text().strip())


def build(output):
    html=Path(__file__).with_name('template.html').read_text(encoding='utf8')
    html=html.replace('/*ARCHIVE_STYLE*/',Path(__file__).with_name('archive.css').read_text(encoding='utf8'))
    html=html.replace('/*OUTBOUND_MODULE*/',Path(__file__).with_name('outbound.js').read_text(encoding='utf8'))
    html=html.replace('/*EXPLORATION_MODULE*/',Path(__file__).with_name('exploration.js').read_text(encoding='utf8'))
    html=html.replace('/*ARCHIVE_MODULE*/',Path(__file__).with_name('archive.js').read_text(encoding='utf8'))
    html=html.replace('/*CONCERT_MODULE*/',Path(__file__).with_name('concert.js').read_text(encoding='utf8'))
    html=html.replace('/*TRACK_MODULE*/',Path(__file__).with_name('track.js').read_text(encoding='utf8'))
    html=html.replace('/*RESEARCH_MODULE*/',Path(__file__).with_name('research.js').read_text(encoding='utf8'))
    html=html.replace('/*RECORD_MODULE*/',Path(__file__).with_name('record.js').read_text(encoding='utf8'))
    data=json.dumps(catalog(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    Path(output).write_text(html.replace('/*DATA*/',data),encoding='utf8')


if __name__=='__main__':
    build(sys.argv[1] if len(sys.argv)>1 else 'index.html')
