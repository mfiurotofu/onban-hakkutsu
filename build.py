"""Build a portable offline index from the tracked CSVs."""
from search import load, table
from pathlib import Path
import json, sys, re

def catalog():
    titles = load('titles')
    videos = load('videos')
    more = load('expansion')
    assert titles.keys()==videos.keys() and not set(videos).intersection(more)
    rows = [[k,v['channel'],'初回8組',titles[k]['original_title']] for k,v in videos.items()]
    rows += [[k,v['channel'],v['section'],v['original_title']] for k,v in more.items()]
    profiles = table('profiles')
    links = table('links')
    assert len({x['name'] for x in profiles})==len(profiles)
    for x in profiles:
        assert x['discogs'].isdigit() or x['mbid']
        assert not x['mbid'] or re.fullmatch('[a-f0-9-]{36}',x['mbid'])
    refs = {r['投稿'].split('v=')[-1]:[r['参考資料'],list(r.values())[-1]] for r in table('references')}
    assert refs.keys() <= videos.keys()
    reading=table('reading')
    names={x['name'] for x in profiles}|{x[k] for x in links for k in ('a','b')}
    for r in reading:
        if r['name'] not in names or not re.match(r'https?://[^/]+/',r['url']):
            raise ValueError(r)
    return dict(reading=reading,rows=rows,profiles=profiles,links=links,refs=refs,ia=table('archive'),aliases=table('aliases'),albums=table('albums'))

if __name__=='__main__':
    html=Path(__file__).with_name('template.html').read_text(encoding='utf8')
    data=json.dumps(catalog(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    Path(sys.argv[1] if len(sys.argv)>1 else 'index.html').write_text(html.replace('/*DATA*/',data),encoding='utf8')
