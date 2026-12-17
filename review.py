"""Build a private, offline proposal review desk. Never modifies data/v1."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = {
    '外部照合': ('.ext-cache/proposals.csv', ('source','subject_kind','subject_id','external_id')),
    '地理': ('.place-cache/proposals.csv', ('entity_id','wikidata_id','relation','place_qid')),
    '音源': ('.web-cache/queue.csv', ('source','release_id','track_id','track_position','url','track_title')),
    '外部リンク': ('.web-cache/outlinks.csv', ('entity_id','service','kind','url')),
    '関連名義候補': ('.ext-cache/relation_proposals.csv', ('subject_id','kind','target_id','detail')),
    'URL調査': ('.research-cache/url_proposals.csv', ('input_url','candidate_kind','candidate_id')),
    '映像分類': ('.filter-cache/classification.csv', ('video_id',)),
}

def stable_id(kind, row, fields):
    identity = [kind, row.get('proposal_id') or [row.get(k,'') for k in fields]]
    return hashlib.sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest()[:24]

def load_proposals(root=ROOT):
    items = {}
    missing = []
    for kind, (relative, fields) in SOURCES.items():
        path = root / relative
        if not path.is_file():
            missing.append(relative)
            continue
        with path.open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                if None in row or any(v is None for v in row.values()):
                    raise ValueError(f'Malformed CSV: {relative}')
                key = stable_id(kind, row, fields)
                items[key] = dict(id=key, kind=kind, file=relative, fields=row)
    return dict(items=list(items.values()), missing=missing)

def build(root=ROOT, output=None):
    output = output or root / '.review-cache' / 'index.html'
    data = json.dumps(load_proposals(root), ensure_ascii=False).replace('<', r'\u003c')
    template = (ROOT / 'review_template.html').read_text(encoding='utf8')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace('/*PROPOSALS*/', data), encoding='utf8')
    return output

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    print(build(output=args.output))
