"""Stream a MusicBrainz artist JSON dump. Name equality never asserts identity."""
import sys, json, unicodedata, re, csv
from collections import defaultdict
from build import catalog

def key(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())

def compare(data,stream,output):
    queries={}
    index=defaultdict(set)
    def add(k,names,channel,video):
        queries[k]=(names[0],channel,video)
        for name in names:
            if key(name):
                index[key(name)].add(k)
    for e in data['entities']:
        if e['entity_type'] in ('person','group'):
            add(e['entity_id'],e['labels'],'','')
    for name,ch,ids in data['credits']:
        names=[name]
        match=re.fullmatch(r'(.+?)\s*[（(\[]([^()（）\[\]]+)[）)\]]',name)
        if match:
            names.extend(match.groups())
        add('video:'+ids[0],names,ch,ids[0])
    seen=defaultdict(dict)
    total=0
    for line in stream:
        artist=json.loads(line)
        total+=1
        labels=[artist['name'],artist.get('sort-name')]+[a.get('name') for a in artist.get('aliases') or []]
        for label in filter(None,labels):
            for ref in index.get(key(label),()):
                urls=[r['url']['resource'] for r in artist.get('relations',[]) if r.get('url') and r.get('type')=='discogs']
                seen[ref].setdefault(artist['id'],[label,artist['name'],artist.get('disambiguation',''),
                    'https://musicbrainz.org/artist/'+artist['id'],' '.join(urls)])
    if not total:
        raise ValueError('Empty artist dump')
    writer=csv.writer(output)
    writer.writerow(['ref','query','channel','sample_video','count','matched_label','artist','disambiguation','musicbrainz','discogs'])
    for ref,q in queries.items():
        hits=seen[ref]
        for row in list(hits.values()) or [['']*5]:
            writer.writerow([ref,*q,len(hits),*row])
    print(dict(artists=total,queries=len(queries),unique=sum(len(x)==1 for x in seen.values()),
               multiple=sum(len(x)>1 for x in seen.values()),none=sum(not x for x in seen.values())))

if __name__=='__main__':
    with open('matches.csv','w',encoding='utf-8-sig',newline='') as f:
        compare(catalog(),sys.stdin.buffer,f)
