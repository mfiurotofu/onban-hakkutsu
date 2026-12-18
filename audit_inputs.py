"""Inventory metadata only. Does not open archives, caches, or historical blobs."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def legacy_files():
    for folder in ('data', 'examples'):
        for p in sorted((ROOT/folder).rglob('*')):
            name = p.relative_to(ROOT).as_posix()
            if p.is_file() and not name.startswith(('data/permanent/', 'data/references/')) and name != 'data/publication.json':
                yield name, p


def snapshot():
    return {name:hashlib.sha256(p.read_bytes()).hexdigest() for name,p in legacy_files()}


def inventory():
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(('path','rows_or_keys','first_commit','last_commit','commits','date_columns','fields'))
    for name,p in legacy_files():
        if p.suffix == '.csv':
            with p.open(encoding='utf-8-sig', newline='') as f:
                reader = csv.reader(f)
                fields = next(reader, [])
                count = sum(1 for row in reader)
        elif p.suffix == '.json':
            obj = json.loads(p.read_text())
            count = len(obj)
            fields = sorted(k for k in obj if k.isidentifier() and k.isascii() and len(k)<32) if isinstance(obj,dict) else []
            if len(fields)>20:
                fields = ['(keyed state)']
        else:
            fields, count = [], '-'
        history = git('log','--format=%h','HEAD','--',name).splitlines()
        dates = [k for k in fields if k.endswith(('_at','_date')) or k in ('checked','published','date')]
        writer.writerow((name,count,history[-1] if history else '-',history[0] if history else '-',
                         len(history),','.join(dates),','.join(fields)))


if __name__ == '__main__':
    inventory()
