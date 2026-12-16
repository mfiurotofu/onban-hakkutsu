#!/usr/bin/env python3
"""place_refs.py — 地図の中身を、Wikipedia / Wikidata の構造化データから増やす道具。

方針（主宰者の判断、2026-12-17）:
- 題名から地名を拾うより、参照できる外部資料（Wikipedia / Wikidata）を引く。
- Wikidata は Wikipedia の裏側の構造化データ。名義の項目から
  出生地 (P19)、結成地 (P740)、居住地 (P551) を読み、場所の項目からは
  座標 (P625) がそのまま取れる。
- 出力はすべて未レビューの候補（.place-cache/proposals.csv）。
  本体データには一切書かない。人間が通した分だけ地図に載る。

使い方:
  python3 place_refs.py             # data/v1 の person/group を全件
  python3 place_refs.py --limit 5   # 先頭だけ
  python3 place_refs.py --dry-run   # 件数の見積もりだけ
  python3 place_refs.py --resume    # 候補済みの名義を飛ばす

通信の作法は ext_match.py と同じ: ディスクキャッシュ、間隔、
403/429/503 ではその回は止める（リトライしない）。
"""

import argparse
import csv
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE_DIR = ROOT / ".place-cache"
CACHE_FILE = CACHE_DIR / "responses.json"
PROPOSALS = CACHE_DIR / "proposals.csv"
UA = {"User-Agent": "onban-hakkutsu-place-refs/0.1 (personal research)"}
INTERVAL = 0.6

RELATIONS = {
    "P19": "born",
    "P740": "formed",
    "P551": "residence",
}

FIELDS = ["proposal_id", "entity_id", "entity_name", "wikidata_id",
          "qid_basis", "relation", "place_qid", "place_name", "lat",
          "lon", "precision_guess", "source_url", "review_state",
          "review_note", "retrieved_at"]


def load_cache():
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf8"))
    return {}


def save_cache(cache):
    CACHE_DIR.mkdir(exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf8")


class Fetcher:
    def __init__(self, cache):
        self.cache = cache
        self.last = 0.0
        self.stopped = False

    def get_json(self, url):
        key = hashlib.sha256(url.encode()).hexdigest()
        if key in self.cache:
            return self.cache[key]
        if self.stopped:
            return None
        wait = INTERVAL - (time.time() - self.last)
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf8"))
        except urllib.error.HTTPError as e:
            self.last = time.time()
            if e.code in (403, 429, 503):
                print(f"  ! HTTP {e.code} — この回はここで止めます", file=sys.stderr)
                self.stopped = True
                return None
            return None
        except Exception as e:
            self.last = time.time()
            print(f"  ! {type(e).__name__}: {e}", file=sys.stderr)
            return None
        self.last = time.time()
        self.cache[key] = data
        save_cache(self.cache)
        return data


def wb_search(fetcher, name):
    q = urllib.parse.urlencode({
        "action": "wbsearchentities", "search": name, "language": "en",
        "format": "json", "limit": 1})
    data = fetcher.get_json(f"https://www.wikidata.org/w/api.php?{q}")
    hits = (data or {}).get("search") or []
    return hits[0]["id"] if hits else ""


def wb_entities(fetcher, qids):
    if not qids:
        return {}
    q = urllib.parse.urlencode({
        "action": "wbgetentities", "ids": "|".join(qids),
        "props": "claims|labels", "languages": "en|ja", "format": "json"})
    data = fetcher.get_json(f"https://www.wikidata.org/w/api.php?{q}")
    return (data or {}).get("entities") or {}


def label_of(entity):
    labels = entity.get("labels") or {}
    for lang in ("ja", "en"):
        if lang in labels:
            return labels[lang]["value"]
    return ""


def claim_qids(entity, prop):
    out = []
    for claim in (entity.get("claims") or {}).get(prop, []):
        try:
            out.append(claim["mainsnak"]["datavalue"]["value"]["id"])
        except (KeyError, TypeError):
            pass
    return out


def claim_coord(entity):
    for claim in (entity.get("claims") or {}).get("P625", []):
        try:
            v = claim["mainsnak"]["datavalue"]["value"]
            return str(v["latitude"]), str(v["longitude"])
        except (KeyError, TypeError):
            pass
    return "", ""


def precision_guess(place_entity, place_name):
    """座標の粒度の粗い推測。国の項目なら country、それ以外は
    unknown（レビュー側が決める。city と決め打ちしない）。"""
    for claim in (place_entity.get("claims") or {}).get("P31", []):
        try:
            qid = claim["mainsnak"]["datavalue"]["value"]["id"]
        except (KeyError, TypeError):
            continue
        if qid in ("Q6256", "Q3624078", "Q3024240"):  # country 系
            return "country"
    return "unknown"


def proposals_for(fetcher, entity_id, name, known_qid=""):
    qid = known_qid or wb_search(fetcher, name)
    if not qid:
        return []
    ents = wb_entities(fetcher, [qid])
    ent = ents.get(qid)
    if not ent:
        return []
    pairs = []
    for prop, relation in RELATIONS.items():
        for pq in claim_qids(ent, prop):
            pairs.append((relation, pq))
    if not pairs:
        return []
    places = wb_entities(fetcher, sorted({pq for _, pq in pairs}))
    from jobledger import proposal_id
    rows = []
    for relation, pq in pairs:
        pe = places.get(pq)
        if not pe:
            continue
        lat, lon = claim_coord(pe)
        rows.append({
            "proposal_id": proposal_id("wikidata-place", entity_id,
                                       f"{relation}:{pq}"),
            "entity_id": entity_id, "entity_name": name,
            "wikidata_id": qid,
            "qid_basis": "confirmed" if known_qid else "search",
            "relation": relation, "place_qid": pq,
            "place_name": label_of(pe), "lat": lat, "lon": lon,
            "precision_guess": precision_guess(pe, label_of(pe)),
            "source_url": f"https://www.wikidata.org/wiki/{qid}",
            "review_state": "unreviewed", "review_note": "",
            "retrieved_at": "",
        })
    return rows


def read_entities():
    path = ROOT / "data" / "v1" / "entities.csv"
    with open(path, encoding="utf8") as f:
        return [r for r in csv.DictReader(f)
                if r["entity_type"] in ("person", "group")]


def already_proposed():
    if not PROPOSALS.exists():
        return set()
    with open(PROPOSALS, encoding="utf8") as f:
        return {r["entity_id"] for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    entities = read_entities()
    if args.limit:
        entities = entities[:args.limit]
    print(f"対象: {len(entities)} 件")
    if args.dry_run:
        print("dry-run: 通信しません")
        return

    import time as _time
    from jobledger import Ledger, append_rows
    CACHE_DIR.mkdir(exist_ok=True)
    ledger = Ledger(CACHE_DIR / "ledger.csv")
    if args.resume:
        done = ledger.done("place_refs", "wikidata")
        entities = [e for e in entities
                    if ("entity", e["entity_id"]) not in done]
        print(f"再開: 残り {len(entities)} 件")
    fetcher = Fetcher(load_cache())
    total = 0
    for e in entities:
        stamp = _time.strftime("%Y-%m-%dT%H:%M:%S%z")
        rows = proposals_for(fetcher, e["entity_id"], e["display_name"],
                             e.get("wikidata_id", ""))
        for r in rows:
            r["retrieved_at"] = stamp
        total += append_rows(
            PROPOSALS, FIELDS, rows,
            key_of=lambda r: (r["entity_id"], r["relation"],
                              r["place_qid"]))
        ledger.record("place_refs", "entity", e["entity_id"], "wikidata",
                      e["display_name"],
                      "candidates" if rows else "none",
                      f"{len(rows)} rows", stamp)
        if rows:
            print(f"  {e['display_name']}: {len(rows)} 件")
        if fetcher.stopped:
            ledger.record("place_refs", "entity", e["entity_id"],
                          "wikidata", e["display_name"], "stopped",
                          "rate stopped", stamp)
            break
    print(f"候補 {total} 件 追記 → {PROPOSALS}")


if __name__ == "__main__":
    main()
