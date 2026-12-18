"""Isolated, offline research prototype. No external requests or production writes."""
from __future__ import annotations
import csv, hashlib, json, os, re, sqlite3, tempfile, unicodedata
from collections import defaultdict, deque
from pathlib import Path
from contextlib import closing

TYPES = {"person","group","performer","venue","event","release","recording","document","work","track","other","place"}
RELATIONS = {"announced_at":("event","venue"),"announced_performer":("event",None),
             "recorded_on":("recording","release"),"mentions":("document",None)}
ARTISTS = {"person","group"}
RELATIONS.update({
    "member_of":("person","group"), "performed_on":(ARTISTS,{"work","track"}),
    "original_work_for":(ARTISTS,"work"), "participated_in":(ARTISTS,"group"),
    "founded":(ARTISTS,"group"), "has_work":(ARTISTS,"work"),
    "composed":(ARTISTS,"work"), "wrote":(ARTISTS,"work"), "produced":(ARTISTS,"work"),
    "born":(ARTISTS,"place"), "active":(ARTISTS,"place"), "recorded_at":("work","place"),
    "parent_place":("place","place"), "release_of":("release","work"),
    "track_artist":("track",ARTISTS), "reported_artist":("event",ARTISTS),
    "reported_track":("event","track"), "document_reference":("document",TYPES),
    "reading_reference":("document",TYPES), "concert_reference":("document",ARTISTS),
})
def type_allowed(actual, expected):
    return expected is None or actual == expected or (isinstance(expected,set) and actual in expected)
FIELDS = {"id","type","name","aliases","keys","source","locator","display","export"}
def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()
def norm(s):
    return unicodedata.normalize("NFKC",str(s)).casefold().strip()
def uid(provider,kind,local_id):
    return "p-"+digest([provider,kind,local_id])[:24]
def require(cond,msg):
    if not cond: raise ValueError(msg)
def atomic_write(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def csv_rows(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        require(reader.fieldnames and len(reader.fieldnames)==len(set(reader.fieldnames)),"duplicate/empty CSV headers")
        for row in reader:
            require(None not in row and None not in row.values(),"malformed CSV row")
            yield row

def validate(batch):
    require(set(batch)=={"provider","version","previous","records","edges"},"unsupported batch fields")
    require(all(isinstance(batch[k],str) and batch[k] for k in ("provider","version")),"provider/version required")
    require(batch["previous"] is None or isinstance(batch["previous"],str),"invalid parent")
    provider=batch["provider"]; records={}; edges=set()
    require(isinstance(batch["records"],list) and isinstance(batch["edges"],list),"lists required")
    for r in batch["records"]:
        require(set(r)==FIELDS,"record fields differ")
        require(all(isinstance(r[k],str) and r[k].strip() for k in ("id","name","source","locator")),"record evidence/name required")
        require(r["type"] in TYPES,"invalid type")
        require(isinstance(r["aliases"],list) and all(isinstance(v,str) for v in r["aliases"]),"invalid aliases")
        require(isinstance(r["keys"],dict) and all(isinstance(k,str) and isinstance(v,str) for k,v in r["keys"].items()),"keys must be strings")
        require(type(r["display"]) is bool and type(r["export"]) is bool,"explicit rights required")
        key=(r["type"],r["id"]); require(key not in records,"duplicate record")
        records[key]=r
    for e in batch["edges"]:
        require(set(e)=={"id","from","to","predicate","source","locator","display","export"},"edge fields differ")
        require(all(isinstance(e[k],str) and e[k].strip() for k in ("id","source","locator")),"edge evidence required")
        require(type(e["display"]) is bool and type(e["export"]) is bool,"edge rights required")
        require(isinstance(e["from"],list) and isinstance(e["to"],list) and len(e["from"])==len(e["to"])==2,"typed endpoints required")
        a,b=tuple(e["from"]),tuple(e["to"]); require(a in records and b in records,"dangling edge")
        require(e["predicate"] in RELATIONS,"unknown predicate")
        src,dst=RELATIONS[e["predicate"]]; require(type_allowed(a[0],src) and type_allowed(b[0],dst),"edge type mismatch")
        if e["predicate"]=="announced_performer": require(b[0] in {"person","group","performer"},"performer type mismatch")
        require(e["id"] not in edges,"duplicate edge")
        edges.add(e["id"])
    return provider

class Catalog:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS versions(provider TEXT,version TEXT,hash TEXT NOT NULL,previous TEXT, PRIMARY KEY(provider,version));
        CREATE TABLE IF NOT EXISTS active(provider TEXT PRIMARY KEY, version TEXT NOT NULL,
          FOREIGN KEY(provider,version) REFERENCES versions(provider,version));
        CREATE TABLE IF NOT EXISTS records(provider TEXT,version TEXT,type TEXT,local_id TEXT,uid TEXT NOT NULL,body TEXT NOT NULL,
          PRIMARY KEY(provider,version,type,local_id),FOREIGN KEY(provider,version) REFERENCES versions(provider,version));
        CREATE TABLE IF NOT EXISTS edges(provider TEXT,version TEXT,edge_id TEXT,body TEXT NOT NULL,
          PRIMARY KEY(provider,version,edge_id),FOREIGN KEY(provider,version) REFERENCES versions(provider,version));
        CREATE TABLE IF NOT EXISTS reviews(seq INTEGER PRIMARY KEY, candidate TEXT NOT NULL, a TEXT NOT NULL,b TEXT NOT NULL,
          fingerprint TEXT NOT NULL,decision TEXT CHECK(decision IN ('accept','reject','hold','withdraw')), rationale TEXT NOT NULL);
        """)
    def close(self): self.db.close()
    def ingest(self,batch,fail=False):
        provider=validate(batch); version=batch["version"]; h=digest(batch)
        # One transaction: active pointer moves only after all rows have been staged.
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old=self.db.execute("SELECT hash FROM versions WHERE provider=? AND version=?",(provider,version)).fetchone()
            if old:
                require(old[0]==h,"version collision")
                self.db.rollback(); return "unchanged"
            active=self.db.execute("SELECT version FROM active WHERE provider=?",(provider,)).fetchone()
            require((active[0] if active else None)==batch["previous"],"parent version mismatch")
            self.db.execute("INSERT INTO versions VALUES(?,?,?,?)",(provider,version,h,batch["previous"]))
            for r in batch["records"]:
                self.db.execute("INSERT INTO records VALUES(?,?,?,?,?,?)",(provider,version,r["type"],r["id"],uid(provider,r["type"],r["id"]),canonical(r).decode()))
            for e in batch["edges"]:
                self.db.execute("INSERT INTO edges VALUES(?,?,?,?)",(provider,version,e["id"],canonical(e).decode()))
            if fail: raise RuntimeError("injected failure")
            require(not self.db.execute("PRAGMA foreign_key_check").fetchall(),"FK errors")
            self.db.execute("INSERT INTO active VALUES(?,?) ON CONFLICT(provider) DO UPDATE SET version=excluded.version",(provider,version))
            self.db.commit(); return "applied"
        except BaseException:
            self.db.rollback(); raise
    def records(self):
        return [{"uid":x["uid"],"provider":x["provider"],"version":x["version"],**json.loads(x["body"])}
                for x in self.db.execute("SELECT r.* FROM records r JOIN active a USING(provider,version) ORDER BY uid")]
    def edges(self):
        out=[]
        for x in self.db.execute("SELECT e.* FROM edges e JOIN active a USING(provider,version) ORDER BY provider,edge_id"):
            e=json.loads(x["body"]); p=x["provider"]
            out.append({**e,"id":uid(p,"edge",e["id"]),"from":uid(p,*e["from"]),"to":uid(p,*e["to"])})
        return out
    def candidates(self):
        blocks=defaultdict(list); rows={r["uid"]:r for r in self.records()}
        for r in rows.values():
            for name in {r["name"],*r["aliases"]}:
                if norm(name): blocks[(r["type"],"name",norm(name))].append(r["uid"])
            for key,val in r["keys"].items():
                if val: blocks[(r["type"],key,norm(val))].append(r["uid"])
        pairs=defaultdict(set)
        for (_,rule,_), ids in blocks.items():
            ids=sorted(set(ids))
            # Explicitly report oversize blocks instead of silently treating them as no candidates.
            require(len(ids)<=500,"oversized candidate block")
            for i,a in enumerate(ids):
                for b in ids[i+1:]:
                    if rows[a]["provider"]!=rows[b]["provider"]: pairs[a,b].add(rule)
        return [{"id":"c-"+digest([a,b])[:24],"a":a,"b":b,"rules":sorted(rules),
                 "fingerprint":digest([rows[a],rows[b],sorted(rules)])}
                for (a,b),rules in sorted(pairs.items())]
    def review(self,candidate,decision,rationale):
        require(decision in {"accept","reject","hold","withdraw"} and isinstance(rationale,str) and rationale.strip(),"review rationale required")
        current={x["id"]:x for x in self.candidates()}.get(candidate["id"])
        require(current==candidate,"stale candidate")
        with self.db: self.db.execute("INSERT INTO reviews(candidate,a,b,fingerprint,decision,rationale) VALUES(?,?,?,?,?,?)",
                                     (candidate["id"],candidate["a"],candidate["b"],candidate["fingerprint"],decision,rationale))
    def accepted(self):
        current={x["id"]:x for x in self.candidates()}
        out=[]
        for r in self.db.execute("SELECT r.* FROM reviews r JOIN (SELECT candidate,max(seq) AS seq FROM reviews GROUP BY candidate) m USING(candidate,seq)"):
            x=current.get(r["candidate"])
            if x and x["fingerprint"]==r["fingerprint"] and r["decision"]=="accept": out.append(x)
        return out # review links only; never destructive merge or transitive union
    def projection(self,mode):
        require(mode in {"display","export"},"unknown projection")
        rows=[r for r in self.records() if r[mode]]; ids={r["uid"] for r in rows}
        edges=[e for e in self.edges() if e[mode] and e["from"] in ids and e["to"] in ids]
        return {"records":rows,"edges":edges,
                "identity_links":[x for x in self.accepted() if x["a"] in ids and x["b"] in ids]}

class Search:
    def __init__(self,rows):
        self.rows={r["uid"]:r for r in rows}; self.exact=defaultdict(set)
        self.text={}; self.terms={}
        self.db=sqlite3.connect(":memory:")
        self.db.execute("CREATE VIRTUAL TABLE fts USING fts5(uid UNINDEXED,text,tokenize='trigram')")
        for id,r in self.rows.items():
            terms=[norm(x) for x in [r["name"],*r["aliases"],*r["keys"].values()] if norm(x)]
            self.terms[id]=terms
            for s in terms: self.exact[s].add(id)
            self.text[id]="\n".join(terms)
        self.db.executemany("INSERT INTO fts VALUES(?,?)",self.text.items())
    def close(self): self.db.close()
    def find(self,q,kind=None,engine="hybrid"):
        q=norm(q)
        if not q: return []
        exact=self.exact[q]
        if engine=="linear" or len(q)<3:
            hits={id for id,t in self.text.items() if q in t}
        elif engine=="hybrid":
            # Quoted phrase; literal query, never arbitrary MATCH syntax.
            raw='"'+q.replace('"','""')+'"'
            hits={r[0] for r in self.db.execute("SELECT uid FROM fts WHERE fts MATCH ?",(raw,))}
            hits={id for id in hits if q in self.text[id]}
        else: raise ValueError("unknown engine")
        hits |= exact
        return [{"uid":i,"reason":"exact" if i in exact else "substring"} for i in sorted(hits,key=lambda i:(i not in exact,i))
                if kind is None or self.rows[i]["type"]==kind]

def adjacency(edges):
    out=defaultdict(list)
    for e in edges:
        out[e["from"]].append((e["to"],e,"forward"))
        out[e["to"]].append((e["from"],e,"reverse"))
    return out
def paths(edges,start,depth=2,budget=200,predicate=None):
    require(1<=depth<=3 and budget>0,"invalid limits")
    adj=adjacency(edges); q=deque([(start,[],{start})]); found=[]; examined=0
    while q:
        node,path,seen=q.popleft()
        if len(path)>=depth: continue
        for target,edge,direction in adj.get(node,[]):
            examined+=1
            if examined>budget: return {"paths":found,"truncated":True,"examined":budget}
            if target in seen or (predicate and edge["predicate"]!=predicate): continue
            new=path+[{"target":target,"edge_id":edge["id"],"direction":direction,"predicate":edge["predicate"],"source":edge["source"],"locator":edge["locator"]}]
            found.append(new); q.append((target,new,seen|{target}))
    return {"paths":found,"truncated":False,"examined":examined}
def publish(catalog,root,fail=False):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    display=catalog.projection("display"); export=catalog.projection("export")
    snapshot=digest([display,export])[:24]
    directory=root/snapshot; directory.mkdir(exist_ok=True)
    payloads={"display.json":canonical(display),"export.json":canonical(export)}
    ad=adjacency(display["edges"])
    for r in display["records"]:
        key=r["uid"]; payloads[f"graph/{key}.json"]=canonical([{"target":t,"edge":e,"direction":d} for t,e,d in ad.get(key,[])])
    entries={}
    for name,data in sorted(payloads.items()):
        atomic_write(directory/name,data); entries[name]={"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)}
    manifest={"snapshot":snapshot,"files":entries}
    atomic_write(directory/"manifest.json",canonical(manifest))
    verify_snapshot(directory)
    if fail: raise RuntimeError("injected publication failure")
    atomic_write(root/"current.json",canonical({"snapshot":snapshot,"manifest_sha256":hashlib.sha256(canonical(manifest)).hexdigest()}))
    return snapshot
def verify_snapshot(directory):
    directory=Path(directory); manifest=load_json(directory/"manifest.json")
    require(manifest["snapshot"]==directory.name,"manifest version mismatch")
    for name,meta in manifest["files"].items():
        p=directory/name; require(p.resolve().is_relative_to(directory.resolve()),"unsafe path")
        data=p.read_bytes()
        require(len(data)==meta["bytes"] and hashlib.sha256(data).hexdigest()==meta["sha256"],"manifest hash mismatch")
    return manifest
