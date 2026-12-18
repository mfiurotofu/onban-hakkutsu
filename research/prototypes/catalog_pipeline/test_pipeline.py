import copy, csv, json, tempfile, unittest
from pathlib import Path
from pipeline import *
from kaala_adapter import prepare

def record(i,t,name,aliases=None,keys=None,display=True,export=True):
    return dict(id=i,type=t,name=name,aliases=aliases or [],keys=keys or {},
                source="synthetic://fixture",locator="row "+i,display=display,export=export)
def edge(i,a,b,p,display=True,export=True):
    return {"id":i,"from":a,"to":b,"predicate":p,"source":"synthetic://fixture","locator":i,"display":display,"export":export}
def fixture():
    return {"provider":"a","version":"1","previous":None,
        "records":[record("g","group","架空音楽",["架空"],{"authority":"0001"}),
            record("v","venue","仙台架空会場"),record("e","event","架空公演"),
            record("d","document","架空資料",display=True,export=False),
            record("x","person","非公開資料",display=False,export=False)],
        "edges":[edge("1",["event","e"],["venue","v"],"announced_at"),
                 edge("2",["event","e"],["group","g"],"announced_performer"),
                 edge("3",["document","d"],["group","g"],"mentions",export=False),
                 edge("4",["document","d"],["person","x"],"mentions",export=False)]}
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.c=Catalog(self.root/"db.sqlite"); self.batch=fixture(); self.c.ingest(self.batch)
    def tearDown(self): self.c.close(); self.tmp.cleanup()
    def test_idempotent_and_conflicting_version(self):
        self.assertEqual(self.c.ingest(self.batch),"unchanged")
        b=copy.deepcopy(self.batch); b["records"][0]["name"]="changed"
        with self.assertRaises(ValueError): self.c.ingest(b)
    def test_invalid_type_fk_and_rights(self):
        for edit in ("type","fk","rights","dupe"):
            b=copy.deepcopy(self.batch); b["version"]="2"; b["previous"]="1"
            if edit=="type": b["edges"][0]["from"]=["group","g"]
            if edit=="fk": b["edges"][0]["to"]=["venue","missing"]
            if edit=="rights": b["records"][0]["display"]="false"
            if edit=="dupe": b["records"].append(b["records"][0])
            with self.subTest(edit=edit),self.assertRaises(ValueError): self.c.ingest(b)
    def test_parent_and_rollback(self):
        b=copy.deepcopy(self.batch); b["version"]="2"; b["previous"]="bad"
        with self.assertRaises(ValueError): self.c.ingest(b)
        b["previous"]="1"; b["records"][0]["name"]="新版"
        with self.assertRaises(RuntimeError): self.c.ingest(b,fail=True)
        self.assertEqual(self.c.records()[0]["version"],"1")
        self.assertEqual(self.c.ingest(b),"applied")
        self.assertTrue(all(r["version"]=="2" for r in self.c.records()))
    def test_candidates_and_review(self):
        b={"provider":"b","version":"1","previous":None,
           "records":[record("1","group","架空音楽",keys={"authority":"0001"}),record("2","person","架空音楽")],"edges":[]}
        self.c.ingest(b); cs=self.c.candidates(); self.assertEqual(len(cs),1); c=cs[0]
        self.assertEqual(c["rules"],["authority","name"])
        self.c.review(c,"accept","fixture checked"); self.assertEqual(len(self.c.accepted()),1)
        self.assertEqual(len(self.c.records()),7) # never merge ids
        self.c.review(c,"withdraw","correction"); self.assertEqual(self.c.accepted(),[])
        b["version"]="2"; b["previous"]="1"; b["records"][0]["aliases"]=["新表記"]; self.c.ingest(b)
        with self.assertRaises(ValueError): self.c.review(c,"accept","stale")
    def test_search_equivalence_short_unicode_and_catalog(self):
        s=Search(self.c.projection("display")["records"])
        for q in ["仙台","架空","架空音楽","０００１","0001","非公開","nohit",'"']:
            with self.subTest(q=q): self.assertEqual(s.find(q),s.find(q,engine="linear"))
        self.assertTrue(s.find("仙台")); self.assertEqual(s.find("０００１")[0]["reason"],"exact")
        self.assertEqual(s.find("非公開"),[]); self.assertEqual(s.find("架空",kind="person"),[])
        s.close()
    def test_projections_graph_and_paths(self):
        d=self.c.projection("display"); x=self.c.projection("export")
        self.assertEqual((len(d["records"]),len(x["records"])),(4,3))
        self.assertEqual((len(d["edges"]),len(x["edges"])),(3,2))
        start=uid("a","group","g"); p=paths(d["edges"],start)
        self.assertTrue(any(len(x)==2 for x in p["paths"]))
        self.assertTrue(any(x[0]["direction"]=="reverse" for x in p["paths"]))
        self.assertTrue(paths(d["edges"],start,budget=1)["truncated"])
        self.assertTrue(all(len({start,*[s["target"] for s in x]})==len(x)+1 for x in p["paths"]))
    def test_publish_rollback_hash_and_withdrawal(self):
        p=self.root/"out"; old=publish(self.c,p); self.assertEqual(load_json(p/"current.json")["snapshot"],old)
        self.assertEqual(publish(self.c,p),old); verify_snapshot(p/old)
        b=copy.deepcopy(self.batch); b["version"]="2"; b["previous"]="1"; b["records"][0]["display"]=False; b["records"][0]["export"]=False
        self.c.ingest(b)
        with self.assertRaises(RuntimeError): publish(self.c,p,fail=True)
        self.assertEqual(load_json(p/"current.json")["snapshot"],old)
        new=publish(self.c,p); self.assertNotEqual(old,new)
        d=load_json(p/new/"display.json"); self.assertNotIn(uid("a","group","g"),{x["uid"] for x in d["records"]})
        self.assertTrue(all(uid("a","group","g") not in [e["from"],e["to"]] for e in d["edges"]))
        (p/new/"display.json").write_text("tampering")
        with self.assertRaises(ValueError): verify_snapshot(p/new)
    def test_kaala_contract_preview(self):
        mapping={"bands":{"id":"id","name":"name","source":"source","locator":"locator"},
                 "venues":{"id":"id","name":"name","source":"source","locator":"locator"},
                 "shows":{"id":"id","name":"name","venue":"venue","source":"source","locator":"locator"},
                 "lineups":{"id":"id","show":"show","band":"band","source":"source","locator":"locator"}}
        rows={"bands":[["KBtest","架空演者","fixture","row1"]],"venues":[["KVtest","架空会場","fixture","row2"]],
              "shows":[["KStest","架空公演","KVtest","fixture","row3"]],"lineups":[["L1","KStest","KBtest","fixture","row4"]]}
        for name,m in mapping.items():
            with (self.root/(name+".csv")).open("w",encoding="utf-8",newline="") as f:
                w=csv.writer(f); w.writerow(m.values()); w.writerows(rows[name])
        batch=prepare(self.root,mapping,"fixture-1")
        self.assertEqual(len(batch["records"]),3); self.assertEqual(len(batch["edges"]),2)
        self.c.ingest(batch); self.assertEqual(len(self.c.projection("display")["records"]),4)
        self.assertEqual(batch["edges"][1]["predicate"],"announced_performer")
if __name__=="__main__": unittest.main()
