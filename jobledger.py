"""jobledger.py — 収集道具共通の実行記録と逐次書き出し。

レビュー (PR #6, 2026-12-17) の P1 への対応:
- 提案を最後にまとめて書くと、中断で結果を失う。
- 再開は「候補がある」だけを完了扱いにせず、0件・部分取得・
  エラーを区別する。

ledger.csv は追記専用の実行記録:
  tool, subject_kind, subject_id, source, query, outcome, detail, at
  outcome は candidates / none / partial / error / stopped。
  再開で「完了」扱いになるのは candidates と none だけ:
  partial は残りを取り直す対象（重複は安定キーで弾く）。
proposals はジョブごとに即座に追記し、安定キーで重複を弾く。
"""

import csv
import hashlib
from pathlib import Path

LEDGER_FIELDS = ['tool', 'subject_kind', 'subject_id', 'source',
                 'query', 'outcome', 'detail', 'at']
DONE_OUTCOMES = ('candidates', 'none')


def proposal_id(source, subject_id, external_id):
    raw = f'{source}|{subject_id}|{external_id}'
    return 'p-' + hashlib.sha256(raw.encode()).hexdigest()[:16]


def append_rows(path, fields, rows, key_of):
    """Append rows to a CSV, skipping keys already present.
    Returns how many rows were actually written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    exists = path.exists()
    if exists:
        with path.open(encoding='utf8', newline='') as stream:
            for r in csv.DictReader(stream):
                seen.add(key_of(r))
    written = 0
    with path.open('a', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        if not exists:
            writer.writeheader()
        for row in rows:
            key = key_of(row)
            if key in seen:
                continue
            seen.add(key)
            writer.writerow(row)
            written += 1
    return written


class Ledger:
    def __init__(self, path):
        self.path = Path(path)

    def record(self, tool, subject_kind, subject_id, source, query,
               outcome, detail, at):
        append_rows(self.path, LEDGER_FIELDS, [dict(
            tool=tool, subject_kind=subject_kind, subject_id=subject_id,
            source=source, query=query, outcome=outcome, detail=detail,
            at=at)], key_of=lambda r: (r['tool'], r['subject_kind'],
                                       r['subject_id'], r['source'],
                                       r['query'], r['outcome'],
                                       r['at']))

    def done(self, tool, source=None):
        """(subject_kind, subject_id) pairs with a finished outcome."""
        if not self.path.exists():
            return set()
        out = set()
        with self.path.open(encoding='utf8', newline='') as stream:
            for r in csv.DictReader(stream):
                if r['tool'] != tool:
                    continue
                if source is not None and r['source'] != source:
                    continue
                if r['outcome'] in DONE_OUTCOMES:
                    out.add((r['subject_kind'], r['subject_id']))
        return out
