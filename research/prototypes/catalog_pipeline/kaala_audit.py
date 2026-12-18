"""Read-only CSV/header/key audit of the official ZIP (no extraction or network)."""
import argparse, csv, hashlib, io, json, zipfile
from pathlib import Path, PurePosixPath
from pipeline import require

OFFICIAL_MD5="e4691b4ca0de9ac01f156e59477c2e52"
EXPECTED={"bands":3151,"band_names":3248,"band_relations":0,"band_external_ids":2982,
          "venues":464,"shows":1617,"lineups":8126,"series":278,"show_prices":1939,
          "genres":119,"genre_tags":177,"places":208,"sources":3535,"statements":67840,
          "matches":2674,"id_changes":5,"corrections":9,
          "band_genres":4358,"venue_categories":1480,"venue_names":715,"venue_addresses":443}

def fields(value):
    return [value] if isinstance(value,str) else value

def audit(path,expected_md5=OFFICIAL_MD5,expected_counts=EXPECTED):
    path=Path(path)
    h=hashlib.md5(usedforsecurity=False)
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    require(h.hexdigest()==expected_md5,"ZIP checksum differs from pinned release")
    with zipfile.ZipFile(path) as z:
        members=z.namelist()
        require(len(members)==len(set(members)),"duplicate ZIP paths")
        manifest=[n for n in members if PurePosixPath(n).name=="datapackage.json"]
        require(len(manifest)==1,"exactly one datapackage required")
        root=PurePosixPath(manifest[0]).parent
        package=json.loads(z.read(manifest[0])); rows={}; specs={}; report={}
        for res in package["resources"]:
            if res.get("format","csv")!="csv" or not isinstance(res.get("path"),str) or not res["path"].endswith(".csv"):
                continue
            p=PurePosixPath(res["path"])
            require(not p.is_absolute() and ".." not in p.parts,"unsafe resource path")
            name=res["name"]; require(name not in rows,"duplicate resource name")
            schema=res["schema"]; columns=[x["name"] for x in schema["fields"]]
            require(len(columns)==len(set(columns)),"duplicate schema columns")
            with z.open(str(root/p)) as stream, io.TextIOWrapper(stream,encoding="utf-8-sig",newline="") as f:
                reader=csv.DictReader(f)
                require(reader.fieldnames==columns,f"header differs: {name}")
                items=list(reader)
                require(all(None not in r and None not in r.values() for r in items),f"malformed CSV: {name}")
            rows[name]=items; specs[name]=schema
            key=fields(schema.get("primaryKey",[]))
            blank_keys=0; duplicate_keys=0; disallowed_blank_keys=0
            if key:
                tuples=[tuple(r[k] for k in key) for r in items]
                blank_keys=sum(not all(x) for x in tuples)
                duplicate_keys=len(tuples)-len(set(tuples))
                # SPECIFICATION 6.5 explicitly permits blank genre_id for non-genre tags.
                allowed_blank={"genre_id"} if name=="band_genres" else set()
                disallowed_blank_keys=sum(any(not v and k not in allowed_blank for k,v in zip(key,t)) for t in tuples)
            stem=p.stem
            if stem in expected_counts: require(len(items)==expected_counts[stem],f"pinned count differs: {stem}")
            report[name]={"file":str(p),"rows":len(items),"fields":schema["fields"],"primary_key":key,"blank_keys":blank_keys,"duplicate_keys":duplicate_keys,"disallowed_blank_keys":disallowed_blank_keys,"foreign_keys":[]}
        require(set(expected_counts)<={PurePosixPath(r["file"]).stem for r in report.values()},"expected resources missing")
        for name,schema in specs.items():
            for fk in schema.get("foreignKeys",[]):
                local=fields(fk["fields"]); ref=fk["reference"]; target=ref.get("resource") or name; remote=fields(ref["fields"])
                require(target in rows and len(local)==len(remote),"unknown or malformed FK")
                require(set(local)<={f["name"] for f in specs[name]["fields"]} and set(remote)<={f["name"] for f in specs[target]["fields"]},"unknown FK fields")
                allowed={tuple(r[k] for k in remote) for r in rows[target]}
                vals=[tuple(r[k] for k in local) for r in rows[name]]
                # Do not guess partial composite keys; flag separately.
                blank=sum(not any(v) for v in vals); partial=sum(any(v) and not all(v) for v in vals)
                missing=sum(all(v) and v not in allowed for v in vals)
                report[name]["foreign_keys"].append({"fields":local,"target":target,"target_fields":remote,"blank":blank,"partial":partial,"missing":missing})
        return {"md5":h.hexdigest(),"resources":report,
                "pk_issues":sum(r["duplicate_keys"]+r["disallowed_blank_keys"] for r in report.values()),
                "fk_issues":sum(f["partial"]+f["missing"] for r in report.values() for f in r["foreign_keys"]),
                "scope":"CSV headers, row counts, raw string primary/foreign keys only; not semantic evidence or all Frictionless constraints"}
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("zip"); a=p.parse_args()
    report=audit(a.zip); print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(bool(report["fk_issues"] or report["pk_issues"]))
