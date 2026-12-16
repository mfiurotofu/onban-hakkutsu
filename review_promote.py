"""Preview accepted identity decisions against the current catalogue. No writes to data/v1."""
import argparse
import csv
import difflib
import io
import json
import re
from collections import defaultdict
from pathlib import Path
from review import ROOT, load_proposals

FIELDS = {'discogs': ('discogs_id', r'[1-9]\d*'),
          'musicbrainz': ('mbid', r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'),
          'wikidata': ('wikidata_id', r'Q[1-9]\d*')}

def plan(root, exported):
    if exported.get('version') != 1 or not isinstance(exported.get('decisions'), dict) or not isinstance(exported.get('records'), list):
        raise ValueError('Unsupported review export')
    current = {x['id']: x for x in load_proposals(root)['items']}
    snapshots = {x['id']: x for x in exported['records']}
    path = root / 'data/v1/entities.csv'
    with path.open(encoding='utf8', newline='') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        headers = reader.fieldnames
    by_id = {r['entity_id']: r for r in rows}
    if len(by_id) != len(rows):
        raise ValueError('Duplicate entity IDs')
    pending, blocked, unchanged = [], [], []
    proposals = defaultdict(list)
    def block(pid, why):
        blocked.append({'id': pid, 'reason': why})
    for pid, decision in exported['decisions'].items():
        if not isinstance(decision, dict) or decision.get('state') != 'accepted':
            continue
        note = decision.get('note')
        if not isinstance(note, str) or not note.strip():
            block(pid, '確認根拠を審査メモに記載してください')
            continue
        item, old = current.get(pid), snapshots.get(pid)
        if not item or not old or any(item[k] != old.get(k) for k in ('kind','file','fields')):
            block(pid, '候補が変更・消失したため再審査')
            continue
        f = item['fields']
        source = f.get('source')
        if item['kind'] != '外部照合' or f.get('subject_kind') != 'entity' or source not in FIELDS:
            block(pid, 'この種類は手動反映が必要')
            continue
        entity = by_id.get(f.get('subject_id'))
        value = f.get('external_id','')
        field, pattern = FIELDS[source]
        if not entity or entity['entity_type'] not in ('person','group') or entity.get('status') != 'confirmed' or not re.fullmatch(pattern, value):
            block(pid, '確認済み人物・楽団の適切な形式のIDのみ対応')
            continue
        if not f.get('source_record_url','').startswith(('https://','http://')):
            block(pid, '出典URLなし')
            continue
        proposals[(entity['entity_id'],field)].append((pid,value,note))
    duplicate_targets = defaultdict(set)
    for (entity_id,field), candidates in proposals.items():
        for _,value,_ in candidates:
            duplicate_targets[(field,value)].add(entity_id)
    for (entity_id,field), candidates in sorted(proposals.items()):
        entity = by_id[entity_id]
        values = {v for _,v,_ in candidates}
        for pid,value,note in candidates:
            if len(values) != 1 or len(duplicate_targets[(field,value)]) != 1:
                block(pid, '採用候補同士でIDが競合')
            elif any(r['entity_id'] != entity_id and r[field] == value for r in rows):
                block(pid, '別の名義が同じ外部IDを使用')
            elif entity[field] == value:
                unchanged.append(pid)
            elif entity[field]:
                block(pid, '既存IDを上書きしない')
            else:
                pending.append({'id':pid,'entity_id':entity_id,'field':field,'value':value,'note':note})
                entity[field] = value
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=headers, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return {'changes':pending,'blocked':blocked,'unchanged':unchanged}, output.getvalue()

def preview(root, exported, output):
    report, staged = plan(root, exported)
    original = (root / 'data/v1/entities.csv').read_text(encoding='utf8')
    output.mkdir(parents=True, exist_ok=True)
    (output / 'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    diff = ''.join(difflib.unified_diff(original.splitlines(True),staged.splitlines(True),fromfile='a/data/v1/entities.csv',tofile='b/data/v1/entities.csv')) if report['changes'] else ''
    (output / 'entities.patch').write_text(diff,encoding='utf8')
    return report

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('decisions',type=Path)
    args = parser.parse_args()
    report = preview(ROOT,json.loads(args.decisions.read_text(encoding='utf8')),ROOT/'.review-cache'/'promotion')
    print('差分候補:',len(report['changes']),'保留:',len(report['blocked']),'既存:',len(report['unchanged']))
    print('.review-cache/promotion/report.json / entities.patch（正本は未変更）')
