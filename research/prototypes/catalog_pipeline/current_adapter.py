"""Read-only adapter for the pinned v1 canonical tables, with private row audit."""
import argparse, csv, hashlib, json, re
from collections import Counter, defaultdict
from pathlib import Path
from pipeline import Catalog, Search, canonical, digest, require, validate, uid, paths, atomic_write

HEADERS = {
    "entities":"entity_id,entity_type,display_name,status,discogs_id,mbid,wikidata_id",
    "names":"entity_id,name_text,name_kind,script,source_url",
    "entity_links":"subject_id,predicate,object_id,detail,valid_from,valid_to,source_url,source_detail",
    "places":"place_id,display_name,place_kind,precision,lat,lon,parent_place_id,geonames_id,wikidata_id",
    "entity_places":"entity_id,place_id,place_relation,period_label,valid_from,valid_to,source_url,confidence,note",
    "work_places":"work_id,place_id,place_relation,period_label,source_url,note",
    "releases":"release_id,release_group_id,release_group_mbid,label,catalog_no,release_country,release_date,source_url,note",
    "documents":"entity_id,kind,title,credit,edition,url",
    "reading":"entity_id,category,title,url",
    "tracks":"track_id,title,artist_id,status",
    "concerts":"concert_id,artist_id,date,title,venue,status,source_url,note",
    "concert_tracks":"concert_id,track_id,position,source_url,note",
    "concert_references":"artist_id,title,url,note",
}
PROVIDER="onban-v1"

def prepare(root, commit, previous=None):
    require(re.fullmatch(r"[0-9a-f]{40}",commit) is not None,"pin full commit SHA")
    root=Path(root); tables={}; audit={"commit":commit,"tables":{},"rows":[]}
    rec=[]; edges=[]; index={}; names=defaultdict(list)
    base=f"https://github.com/mfiurotofu/onban-hakkutsu/blob/{commit}/data/v1/"
    for table,header in HEADERS.items():
        path=root/(table+".csv")
        raw=path.read_bytes()
        with path.open(encoding="utf-8-sig",newline="") as f:
            rd=csv.DictReader(f)
            require(rd.fieldnames==header.split(","),f"schema drift: {table}")
            rows=[]
            for n,row in enumerate(rd,1):
                require(None not in row and None not in row.values(),f"malformed {table}")
                entry={"table":table,"record_number":n,"raw":row,"sha256":digest(row),"outputs":[]}
                rows.append(entry); audit["rows"].append(entry)
        tables[table]=rows
        audit["tables"][table]={"rows":len(rows),"file_sha256":hashlib.sha256(raw).hexdigest()}
    def evidence(e):
        return dict(source=base+e["table"]+".csv", locator=f"CSV data record {e['record_number']} (not physical line)", display=False,export=False)
    def record(e,kind,id,name,aliases=None,keys=None):
        key=[kind,id]; r=dict(id=id,type=kind,name=name,aliases=aliases or [],keys=keys or {},**evidence(e))
        rec.append(r); e["outputs"].append({"record":key}); return key
    def link(e,a,b,p):
        # Content-based ID; occurrence suffix keeps identical source rows distinct.
        key=f"{e['table']}:{digest([e['raw'],a,b,p])}"
        count=counts[key]; counts[key]+=1
        id=f"{key}:{count}"
        edges.append(dict(id=id,predicate=p,**{"from":a,"to":b},**evidence(e)))
        e["outputs"].append({"edge":id})
    counts=Counter()
    def add(e,kind,id,name,aliases=None,keys=None):
        key=(e["table"],id); require(key not in index,f"duplicate source ID {key}")
        index[key]=record(e,kind,id,name,aliases,keys); return index[key]
    def get(table,id):
        require((table,id) in index,f"dangling FK {table}:{id}")
        return index[table,id]
    for e in tables["names"]: names[e["raw"]["entity_id"]].append(e)
    for e in tables["entities"]:
        r=e["raw"]; id=r["entity_id"]; kind=r["entity_type"]
        require(kind in {"person","group","work","track","other"},"unknown entity type")
        # Do not treat external IDs as validated authority matches.
        a=add(e,kind,id,r["display_name"],list(dict.fromkeys(x["raw"]["name_text"] for x in names[id] if x["raw"]["name_text"]!=r["display_name"])))
        for x in names[id]: x["outputs"].append({"alias_for":a})
    require(all(x["outputs"] for x in tables["names"]),"orphan names")
    for e in tables["places"]:
        r=e["raw"]; add(e,"place",r["place_id"],r["display_name"])
    for e in tables["tracks"]:
        r=e["raw"]; a=add(e,"track",r["track_id"],r["title"]); link(e,a,get("entities",r["artist_id"]),"track_artist")
    for e in tables["releases"]:
        r=e["raw"]; work=get("entities",r["release_group_id"])
        # No release title column: explicit placeholder from stable ID, not inferred title.
        a=add(e,"release",r["release_id"],f"版 {r['release_id']}"); link(e,a,work,"release_of")
    for e in tables["concerts"]:
        r=e["raw"]; a=add(e,"event",r["concert_id"],r["title"]); link(e,a,get("entities",r["artist_id"]),"reported_artist")
    for e in tables["entity_links"]:
        r=e["raw"]; link(e,get("entities",r["subject_id"]),get("entities",r["object_id"]),r["predicate"])
    for e in tables["places"]:
        r=e["raw"]
        if r["parent_place_id"]: link(e,get("places",r["place_id"]),get("places",r["parent_place_id"]),"parent_place")
    for t,k in [("entity_places","entity_id"),("work_places","work_id")]:
        for e in tables[t]:
            r=e["raw"]; link(e,get("entities",r[k]),get("places",r["place_id"]),r["place_relation"])
    for e in tables["concert_tracks"]:
        r=e["raw"]; link(e,get("concerts",r["concert_id"]),get("tracks",r["track_id"]),"reported_track")
    for t,k,p in [("documents","entity_id","document_reference"),("reading","entity_id","reading_reference"),("concert_references","artist_id","concert_reference")]:
        for e in tables[t]:
            r=e["raw"]; baseid=f"{t}:{digest(r)}"; n=counts[baseid]; counts[baseid]+=1
            a=record(e,"document",f"{baseid}:{n}",r["title"]); link(e,a,get("entities",r[k]),p)
    require(all(e["outputs"] for e in audit["rows"]),"unmapped row")
    batch=dict(provider=PROVIDER,version=commit,previous=previous,records=rec,edges=edges)
    validate(batch)
    return batch,audit

def trial(root,commit):
    batch,audit=prepare(root,commit)
    c=Catalog(":memory:")
    try:
        assert c.ingest(batch)=="applied" and c.ingest(batch)=="unchanged"
        assert not c.projection("display")["records"] and not c.projection("export")["records"]
        s=Search(c.records())
        try:
            queries=["P-MODEL","篠田昌已","Masami Shinoda","メトロファルス","After Dinner"]
            hits={q:s.find(q) for q in queries}
            assert all(hits.values()), "expected search missing"
            assert all(hits[q]==s.find(q,engine="linear") for q in queries)
            return {"tables":{k:v["rows"] for k,v in audit["tables"].items()},
                    "rows":len(audit["rows"]),"records":len(c.records()),"edges":len(c.edges()),
                    "types":dict(Counter(r["type"] for r in c.records())),
                    "predicates":dict(Counter(e["predicate"] for e in c.edges())),
                    "search_hits":{q:len(x) for q,x in hits.items()},
                    "graph_paths":len(paths(c.edges(),hits["P-MODEL"][0]["uid"])["paths"]),
                    "display":0,"export":0},audit
        finally: s.close()
    finally: c.close()

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("csv_directory"); p.add_argument("commit"); p.add_argument("--audit",type=Path)
    a=p.parse_args(); report,audit=trial(a.csv_directory,a.commit)
    if a.audit: atomic_write(a.audit,canonical(audit))
    print(json.dumps(report,ensure_ascii=False,indent=2))
