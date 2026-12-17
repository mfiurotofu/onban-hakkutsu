"""Extract explicitly labelled credit fields in HTML, scoped to known work headings."""
import re
from html.parser import HTMLParser
from reconcile_works import normalized
ROLES={'producer','produced by','composer','composed by','lyrics','lyrics by','arranged by','arranger','recorded by','engineer','vocals','guitar','bass','drums','keyboards','作詞','作曲','編曲','録音','演奏','プロデュース','参加ミュージシャン'}
class Blocks(HTMLParser):
    def __init__(self):
        super().__init__();self.blocks=[];self.buf=[];self.skip=0
    def flush(self):
        s=' '.join(''.join(self.buf).split());self.buf=[]
        if s:self.blocks.append(s)
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.skip+=1
        if tag in ('p','br','div','li','tr','td','th','dt','dd','h1','h2','h3','h4','h5','h6'):self.flush()
    def handle_endtag(self,tag):
        if tag in ('script','style'):self.skip=max(0,self.skip-1)
        if tag in ('p','div','li','tr','td','th','dt','dd','h1','h2','h3','h4','h5','h6'):self.flush()
    def handle_data(self,data):
        if not self.skip:self.buf.append(data)
def explicit_fields(html,title):
    p=Blocks();p.feed(html);p.flush()
    # Only a uniquely identified title block; stop at first unrelated block.
    hits=[i for i,b in enumerate(p.blocks) if normalized(b)==normalized(title)]
    if len(hits)!=1:return []
    out=[];i=hits[0]+1
    while i<len(p.blocks) and i<hits[0]+30:
        b=p.blocks[i];parts=re.split(r'[:：]',b,maxsplit=1)
        role=normalized(parts[0])
        if role not in ROLES:break
        if len(parts)==2:value=parts[1].strip()
        else:
            i+=1
            if i>=len(p.blocks):break
            value=p.blocks[i]
        if not value or len(value)>200 or normalized(value) in ROLES:break
        out.append((parts[0],value));i+=1
    return out
