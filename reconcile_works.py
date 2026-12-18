"""Compare a registered Bandcamp album with MusicBrainz release metadata.
Only work identity is inferred; the matching track list does not identify a pressing.
"""
import collection_policy
import argparse
import csv
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.error import HTTPError
from ext_match import Fetcher, RateStopped
from registry import registry
from reconcile_identities import read, write
from verify_links import FIELDS as LINK_FIELDS, merge as merge_links
from web_collect import bandcamp_release

ROOT=Path(__file__).resolve().parent
UUID=re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')
FIELDS='work_id artist_id release_group_mbid witness_release_mbid source_url source_title source_artist track_count checked_at'.split()
CREDIT_FIELDS='work_id release_mbid artist_mbid credited_name role source_url checked_at'.split()

def normalized(text):
    # Preserve script and punctuation; do not erase distinguishing words.
    return ' '.join(unicodedata.normalize('NFKC',str(text or '')).casefold().split())

def bandcamp_album(url):
    try:
        u=urlsplit(url)
        return u.scheme=='https' and not u.username and not u.password and not u.port and not u.query and not u.fragment and bool(re.fullmatch(r'[a-z0-9-]+\.bandcamp\.com',u.hostname or '')) and bool(re.fullmatch(r'/album/[^/]+/?',u.path))
    except ValueError:return False

def single_credit(doc):
    credits=doc.get('artist-credit') or []
    if len(credits)!=1:return None
    c=credits[0]
    artist=c.get('artist') or {}
    if not UUID.fullmatch(artist.get('id','')):return None
    return artist['id'],{normalized(c.get('name')),normalized(artist.get('name'))}-{''}

def matches_credit(doc,aliases,mbid=''):
    credit=single_credit(doc)
    return bool(credit and credit[1]&aliases and (not mbid or credit[0]==mbid))

def ordered_tracks(doc):
    result=[]
    media=doc.get('media') or []
    for medium in media:
        tracks=medium.get('tracks') or []
        if not tracks or medium.get('track-count')!=len(tracks):return []
        result.extend(normalized(t.get('title') or (t.get('recording') or {}).get('title')) for t in tracks)
    return result if all(result) else []

def choose(groups, releases, title, artist_names, tracks, mbid=''):
    if len(tracks)<3 or len(set(tracks))<3 or not all(tracks):return None,'insufficient_track_evidence'
    matches={}
    for group in groups:
        gid=group.get('id','')
        if not UUID.fullmatch(gid) or normalized(group.get('title'))!=normalized(title) or not matches_credit(group,artist_names,mbid):continue
        for rel in releases.get(gid,[]):
            rid=rel.get('id','')
            if not UUID.fullmatch(rid) or (rel.get('release-group') or {}).get('id')!=gid:continue
            if not matches_credit(rel,artist_names,single_credit(group)[0]):continue
            if ordered_tracks(rel)==tracks:
                matches.setdefault(gid,[]).append(rel)
    if len(matches)>1:return None,'multiple_matching_groups'
    if not matches:return None,'no_track_match'
    gid, rows=next(iter(matches.items()))
    return (gid,sorted(rows,key=lambda r:r['id'])[0]),'tracklist_match'

def work_links(work,group,release,day):
    # Accept explicit album URLs only, not artist pages, search URLs or individual songs.
    rows=[]
    for obj,kind in [(group,'release-group'),(release,'release')]:
        for rel in obj.get('relations',[]):
            if rel.get('target-type')!='url' or rel.get('ended'):continue
            url=(rel.get('url') or {}).get('resource','')
            try:
                u=urlsplit(url)
                if u.scheme!='https' or u.username or u.password or u.port:continue
            except ValueError:continue
            host=(u.hostname or '').removeprefix('www.')
            path=u.path.rstrip('/')
            service=purpose=''
            if host=='open.spotify.com' and re.fullmatch(r'/album/[A-Za-z0-9]{22}',path):service,purpose='Spotify','listen'
            elif host=='music.apple.com' and re.fullmatch(r'/[a-z]{2}/album/(?:[^/]+/)?\d+',path) and not u.query:service,purpose='Apple Music','listen'
            elif bandcamp_album(url):service,purpose='Bandcamp','buy'
            elif host=='discogs.com' and re.fullmatch(r'/(?:release|master)/\d+(?:-[^/]+)?',path):service,purpose='Discogs','database'
            elif host.endswith('.wikipedia.org') and re.fullmatch(r'/wiki/[^/]+',path):service,purpose='Wikipedia','database'
            if not service:continue
            source='https://musicbrainz.org/'+kind+'/'+obj['id']+'/relationships'
            rows.append(dict(zip(LINK_FIELDS,[work,service,purpose,'direct',url,day,'MusicBrainz明示URL関係: '+source+'（版・配信地域はリンク先を参照）'])))
    return rows

def work_credits(work,release,day):
    """Release-level artist relationship, not a claim about every edition or track."""
    rows=[]
    for rel in release.get('relations',[]):
        a=rel.get('artist') or {}
        if rel.get('target-type')!='artist' or not UUID.fullmatch(a.get('id','')) or not a.get('name') or not rel.get('type'):continue
        role=' / '.join([rel['type'],*(rel.get('attributes') or [])])
        rows.append(dict(zip(CREDIT_FIELDS,[work,release['id'],a['id'],a['name'],role,'https://musicbrainz.org/release/'+release['id']+'/relationships',day])))
    return rows

def quote(s):
    return '"'+s.replace('\\',' ').replace('"',' ')+'"'

def inspect(item,work,artist,aliases,fetch,fetch_page):
    url=item['url']
    title,name,_,raw=bandcamp_release(fetch_page(url),url)
    names={normalized(x) for x in aliases if x}
    if normalized(title)!=normalized(work['display_name']) or normalized(name) not in names:
        return None,'source_title_or_artist_mismatch'
    tracks=[normalized(t.get('title')) for t in raw]
    if len(tracks)<3 or len(set(tracks))<3 or not all(tracks):return None,'insufficient_track_evidence'
    # A finite, fully checked search window; truncation must not produce false uniqueness.
    q='releasegroup:'+quote(title)+' AND artist:'+quote(name)
    found=fetch('release-group',{'query':q,'limit':25})
    groups=found.get('release-groups',[])
    if int(found.get('count',len(groups)))>len(groups):return None,'search_truncated'
    candidates=[g for g in groups if normalized(g.get('title'))==normalized(title) and matches_credit(g,names,artist.get('mbid','')) and UUID.fullmatch(g.get('id',''))]
    if len(candidates)>5:return None,'too_many_groups'
    releases={}
    for g in candidates:
        gid=g['id']
        result=fetch('release',{'release-group':gid,'inc':'artist-credits','limit':12})
        listing=result.get('releases',[])
        if int(result.get('release-count',len(listing)))>len(listing):return None,'release_list_truncated'
        releases[gid]=[]
        for r in listing:
            rid=r.get('id','')
            if not UUID.fullmatch(rid):continue
            doc=fetch('release/'+rid,{'inc':'recordings+artist-credits+release-groups+artist-rels+url-rels'})
            if doc.get('id')!=rid:raise ValueError('Release ID mismatch')
            releases[gid].append(doc)
    match,status=choose(candidates,releases,title,names,tracks,artist.get('mbid',''))
    if not match:return None,status
    gid,release=match
    group=fetch('release-group/'+gid,{'inc':'artist-credits+url-rels'})
    if group.get('id')!=gid or not matches_credit(group,names,single_credit(release)[0]):raise ValueError('Release group changed')
    return (group,release,title,name,len(tracks)),status

def merge_rows(old,new,fields):
    out={tuple(r[k] for k in fields):r for r in old}
    for r in new:out.setdefault(tuple(r[k] for k in fields),r)
    return list(out.values())

@collection_policy.paused
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--apply',action='store_true');p.add_argument('--limit',type=int,default=2)
    args=p.parse_args()
    d=registry();base=ROOT/'data/v1'
    ids={e['entity_id']:e for e in d['entities']}
    matches=read(base/'work_matches.csv')
    credits=read(base/'work_release_credits.csv')
    links=read(base/'external_links.csv')
    # Both curated work sources and discovered, explicitly credited artist sources.
    web_rows=read(base/'web_items.csv')
    entity_rows=read(base/'entities.csv')
    relation_rows=read(base/'entity_links.csv')
    entity_fields=list(entity_rows[0])
    relation_fields=list(relation_rows[0])
    web_fields=list(web_rows[0]) if web_rows else 'item_id source entity_id title artist release_title url checked_at note'.split()
    jobs=[]
    for item in web_rows:
        entity=ids.get(item['entity_id'],{})
        if item['source']!='Bandcamp' or not bandcamp_album(item['url']):continue
        if entity.get('entity_type')=='work' and entity.get('status')=='confirmed':
            artists={r['subject_id'] for r in d['entity_links'] if r['predicate']=='has_work' and r['object_id']==item['entity_id'] and ids.get(r['subject_id'],{}).get('entity_type') in ('person','group')}
            if len(artists)==1:jobs.append((item,entity,ids[next(iter(artists))]))
        elif entity.get('entity_type') in ('person','group') and normalized(item['artist']) in {normalized(n) for n in entity['labels']}:
            # An artist profile may supply many albums. Reuse an existing work only if it
            # already has an explicit artist link and a unique matching title.
            owned={r['object_id'] for r in relation_rows if r['predicate']=='has_work' and r['subject_id']==entity['entity_id']}
            same=[ids[w] for w in owned if ids.get(w,{}).get('entity_type')=='work' and normalized(ids[w]['display_name'])==normalized(item['release_title'])]
            if len(same)>1 or (same and same[0]['status']!='confirmed'):continue
            work=same[0] if same else {'entity_id':'','display_name':item['release_title'],'entity_type':'work'}
            jobs.append((item,work,entity))
    state_path=ROOT/'data/work_reconcile_state.json'
    state=json.loads(state_path.read_text()) if state_path.exists() else {}
    now=datetime.now(timezone.utc).isoformat();day=now[:10]
    f=Fetcher(cache_dir=ROOT/'.ext-cache'/'work-evidence'/day)
    def fetch(endpoint,params):
        return f.fetch('musicbrainz','https://musicbrainz.org/ws/2/'+endpoint+'?'+urlencode(dict(params,fmt='json')))
    def page(url):
        return f.fetch_text('bandcamp',url)
    new_matches=[];new_links=[];new_credits=[];report=[];new_entities=False;changed_web=False
    for item,work,artist in sorted(jobs,key=lambda j:(state.get(j[0]['url'],''),j[0]['url']))[:max(0,min(args.limit,3))]:
        try:
            result,status=inspect(item,work,artist,artist['labels'],fetch,page)
            if result:
                group,release,title,name,count=result
                gid=group['id'];wid=work['entity_id'] or 'work-mb-'+gid
                previous={r['release_group_mbid'] for r in matches+new_matches if r['work_id']==wid}|{r['release_group_mbid'] for r in d['releases'] if r['release_group_id']==wid and r['release_group_mbid']}
                owners={r['work_id'] for r in matches+new_matches if r['release_group_mbid']==gid}|{r['release_group_id'] for r in d['releases'] if r['release_group_mbid']==gid}
                if (previous and previous!={gid}) or owners-{wid} or (not work['entity_id'] and wid in ids):
                    status='existing_work_conflict'
                else:
                    if not work['entity_id']:
                        row={k:'' for k in entity_fields}
                        row.update(entity_id=wid,entity_type='work',display_name=title,status='confirmed')
                        entity_rows.append(row);ids[wid]=row;new_entities=True
                        edge={k:'' for k in relation_fields}
                        edge.update(subject_id=artist['entity_id'],predicate='has_work',object_id=wid,detail='アルバム',source_url=item['url'],source_detail='Bandcamp明示名義・全曲順とMusicBrainz版を照合')
                        relation_rows.append(edge)
                    if item['entity_id']!=wid:
                        item['entity_id']=wid;changed_web=True
                    new_matches.append(dict(zip(FIELDS,[wid,artist['entity_id'],gid,release['id'],item['url'],title,name,str(count),day])))
                    new_links.extend(work_links(wid,group,release,day))
                    new_credits.extend(work_credits(wid,release,day))
            state[item['url']]=now
            report.append({'work_id':work['entity_id'],'source':item['url'],'status':status})
        except (RateStopped,OSError,ValueError,KeyError,TypeError) as exc:
            report.append({'work_id':work['entity_id'],'source':item['url'],'status':'source_unavailable','error':str(exc)[:200]})
            break
    result={'jobs':len(jobs),'matched':sum(r['status']=='tracklist_match' for r in report),'new_links':len(new_links),'new_credits':len(new_credits),'results':report}
    reports=ROOT/'reports';reports.mkdir(exist_ok=True)
    (reports/'work-reconciliation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
    if args.apply and any(r['status']!='source_unavailable' for r in report):
        if new_entities:
            write(base/'entities.csv',entity_rows,entity_fields)
            write(base/'entity_links.csv',relation_rows,relation_fields)
        if changed_web:write(base/'web_items.csv',web_rows,web_fields)
        for path,old,new,fields,key in [(base/'work_matches.csv',matches,new_matches,FIELDS,FIELDS[:-1]),(base/'work_release_credits.csv',credits,new_credits,CREDIT_FIELDS,CREDIT_FIELDS[:-1])]:
            combined=merge_rows(old,new,key)
            if combined!=old:write(path,combined,fields)
        combined=merge_links(links,new_links)
        if combined!=links:write(base/'external_links.csv',combined,LINK_FIELDS)
        temp=state_path.with_suffix('.tmp');temp.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf8');temp.replace(state_path)
    # A failed source is a reported retry, never a negative identity decision.
if __name__=='__main__':main()
