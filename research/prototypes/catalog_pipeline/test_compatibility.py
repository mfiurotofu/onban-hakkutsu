import csv, hashlib, json, tempfile, unittest, zipfile
from pathlib import Path
from current_adapter import HEADERS, prepare
from pipeline import Catalog, validate
from kaala_audit import audit

class Compatibility(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.data={
            "entities":[["ent-1","person","A","provisional","","",""],["ent-2","group","A","confirmed","","",""],
                        ["ent-3","work","W","confirmed","","",""]],
            "names":[["ent-1","別名","alias","ja",""]],
            "entity_links":[["ent-1","member_of","ent-2","","","","source",""]],
            "places":[["p1","Town","city","city","","","","",""]],
            "releases":[["r1","ent-3","","","","","","",""]],
            "tracks":[["t1","Song","ent-2","provisional"]],
            "concerts":[["c1","ent-2","","Show","Town","reported","",""]],
            "concert_tracks":[["c1","t1","","",""]],
        }
        self.write()
    def write(self):
        for t,header in HEADERS.items():
            with (self.root/(t+".csv")).open("w",encoding="utf-8",newline="") as f:
                wr=csv.writer(f);wr.writerow(header.split(","));wr.writerows(self.data.get(t,[]))
    def test_semantics(self):
        b,a=prepare(self.root,"a"*40); validate(b)
        self.assertEqual(len(a["rows"]),sum(map(len,self.data.values())))
        self.assertTrue(all(r["outputs"] for r in a["rows"]))
        self.assertEqual(sum(r["name"]=="A" for r in b["records"]),2)
        self.assertFalse(any(e["predicate"]=="announced_at" for e in b["edges"]))
        self.assertFalse(any(e["display"] or e["export"] for e in b["edges"]))
        self.assertEqual(next(r["raw"]["status"] for r in a["rows"] if r["table"]=="concerts"),"reported")
        c=Catalog(":memory:");self.addCleanup(c.close)
        self.assertEqual(c.ingest(b),"applied");self.assertEqual(c.ingest(b),"unchanged")
        self.assertEqual(c.projection("export")["records"],[])
    def test_dangling(self):
        self.data["concert_tracks"][0][1]="missing";self.write()
        with self.assertRaisesRegex(ValueError,"dangling"):prepare(self.root,"a"*40)
    def test_schema_drift(self):
        (self.root/"names.csv").write_text("wrong\n",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"schema drift"):prepare(self.root,"a"*40)
    def test_kaala_zip_schema_audit(self):
        p=self.root/"fixture.zip"
        def res(name,cols,key,fks=None):
            return {"name":name,"path":f"data/{name}.csv","format":"csv","schema":{"fields":[{"name":c,"type":"string"} for c in cols],"primaryKey":key,"foreignKeys":fks or []}}
        package={"resources":[res("bands",["id"],"id"),res("lineups",["id","band"],"id",[{"fields":"band","reference":{"resource":"bands","fields":"id"}}])]}
        with zipfile.ZipFile(p,"w") as z:
            z.writestr("root/datapackage.json",json.dumps(package));z.writestr("root/data/bands.csv","id\n001\n");z.writestr("root/data/lineups.csv","id,band\na,001\nb,\nc,009\n")
        r=audit(p,hashlib.md5(p.read_bytes()).hexdigest(),{"bands":1,"lineups":3})
        self.assertEqual(r["fk_issues"],1);self.assertEqual(r["resources"]["lineups"]["foreign_keys"][0]["blank"],1)
        with self.assertRaisesRegex(ValueError,"checksum"):audit(p)

    def test_kaala_documented_blank_genre_key(self):
        p=self.root/"genres.zip"
        cols=["band_id","tag_as_listed","genre_id","source_id"]
        package={"resources":[{"name":"band_genres","path":"data/band_genres.csv","format":"csv",
                    "schema":{"fields":[{"name":c,"type":"string"} for c in cols],"primaryKey":cols}}]}
        with zipfile.ZipFile(p,"w") as z:
            z.writestr("root/datapackage.json",json.dumps(package))
            z.writestr("root/data/band_genres.csv","band_id,tag_as_listed,genre_id,source_id\nKB1,descriptor,,KD1\nKB2,descriptor,,\n")
        r=audit(p,hashlib.md5(p.read_bytes()).hexdigest(),{"band_genres":2})
        self.assertEqual(r["resources"]["band_genres"]["blank_keys"],2)
        self.assertEqual(r["pk_issues"],1)
