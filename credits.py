"""Title credits only. Never infer a person ID from a string match."""
import re
import unicodedata
from collections import defaultdict

SKIP = ('Buzarovski Archive','Irama Nusantara','アダチ宣伝社','演劇実験室◎万有引力',
        'Unearthed African Recordings','Acervo Digital Memória Fonográfica de MS',
        'Iranian Music Archive','ANGURA:')
GENERIC = re.compile(r'v[. /-]*a\.?|various(?: artists?)?|unknown(?: artist)?|anonymous|link|p\d+|compilation|不明|オムニバス',re.I)

def credit(channel,title):
    if channel.startswith(SKIP):
        return
    title=unicodedata.normalize('NFC',title).strip()
    if channel=='ams86':
        match=re.match(r'^\[BMS\].+? / (.+?)\s*\[[^]]+\]$', title)
        if not match:
            return
        name=match[1]
    else:
        if channel=='Habibi Funk':
            title=re.sub(r'^Habibi Funk\s*//[^:]+:\s*','',title,flags=re.I)
        if channel in ('R Tape Archive','yaoiboi92'):
            title=re.sub(r'^\[[^]]+\]\s*','',title)
        parts=re.split(r'\s+[-–—✹|]\s+',title,maxsplit=1)
        if len(parts)!=2 or not parts[1].strip():
            return
        name=parts[0]
    name=' '.join(name.strip(' \u200e\u200f').split())
    if (2<=len(name)<=95 and any(c.isalpha() for c in name)
            and not GENERIC.fullmatch(name)
            and not re.search(r'^(?:\[|#|https?:|Habibi Funk //)|full album|\b(?:teaser|trailer|podcast)\b',name,re.I)):
        return name

def candidate_index(rows,linked):
    # Keep channel and exact spelling. Multiple recordings are not identity evidence.
    grouped=defaultdict(list)
    for video,channel,_,title in rows:
        if video not in linked:
            name=credit(channel,title)
            if name:
                grouped[channel,name].append(video)
    return [[name,channel,ids] for (channel,name),ids in sorted(grouped.items())]
