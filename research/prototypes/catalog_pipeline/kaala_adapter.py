"""Local-only Kaala-shaped adapter experiment; actual column mapping not yet verified.
Requires an explicit mapping file; never downloads, and never marks rows public.
"""
from pipeline import csv_rows, require

def prepare(directory, mapping, version, previous=None):
    directory=__import__("pathlib").Path(directory)
    require(set(mapping)=={"bands","venues","shows","lineups"},"mapping must list four resources")
    records=[]; edges=[]
    expected={"bands":{"id","name","source","locator"},"venues":{"id","name","source","locator"},
              "shows":{"id","name","venue","source","locator"},"lineups":{"id","show","band","source","locator"}}
    def read(table):
        m=mapping[table]
        require(set(m)==expected[table],"mapping keys differ")
        require(all(isinstance(v,str) and v for v in m.values()),"invalid column mapping")
        for row in csv_rows(directory/f"{table}.csv"):
            require(set(m.values())<=set(row),"unknown CSV columns")
            yield {k:row[v] for k,v in m.items()}
    def record(t,r):
        records.append({"id":r["id"],"type":t,"name":r["name"],"aliases":[],"keys":{},
                        "source":r["source"],"locator":r["locator"],"display":False,"export":False})
    def edge(r,id,a,b,predicate):
        edges.append({"id":id,"from":a,"to":b,"predicate":predicate,"source":r["source"],"locator":r["locator"],"display":False,"export":False})
    for r in read("bands"): record("performer",r)
    for r in read("venues"): record("venue",r)
    for r in read("shows"):
        record("event",r)
        if r["venue"]: edge(r,"venue:"+r["id"],["event",r["id"]],["venue",r["venue"]],"announced_at")
    for r in read("lineups"):
        # Unresolved printed names are not guessed or joined; this adapter fails closed.
        require(r["band"],"unresolved lineup: map to a provisional typed record in a future adapter")
        edge(r,"lineup:"+r["id"],["event",r["show"]],["performer",r["band"]],"announced_performer")
    return {"provider":"kaala-preview","version":version,"previous":previous,"records":records,"edges":edges}
