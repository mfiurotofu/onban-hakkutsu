import tempfile
import unittest
from pathlib import Path
from review import load_proposals
from review_promote import plan, preview

class PromotionTests(unittest.TestCase):
    def fixture(self, root):
        path = root/'data/v1/entities.csv'
        path.parent.mkdir(parents=True)
        path.write_text('entity_id,entity_type,display_name,status,discogs_id,mbid,wikidata_id\nA,person,A,confirmed,,,\nB,person,B,confirmed,55,,\n',encoding='utf8')
        cache = root/'.ext-cache/proposals.csv'
        cache.parent.mkdir()
        cache.write_text('source,subject_kind,subject_id,external_id,source_record_url\nwikidata,entity,A,Q1,https://www.wikidata.org/wiki/Q1\nwikidata,entity,A,Q2,https://www.wikidata.org/wiki/Q2\ndiscogs,entity,A,55,https://www.discogs.com/artist/55\n',encoding='utf8')
        items = load_proposals(root)['items']
        return path, items
    def export(self, items):
        return {'version':1,'records':items,'decisions':{x['id']:{'state':'accepted','note':'Checked source'} for x in items}}
    def test_preview_does_not_write(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path,items=self.fixture(root);before=path.read_bytes()
            r=preview(root,self.export(items[:1]),root/'.review-cache/promotion')
            self.assertEqual(len(r['changes']),1)
            self.assertIn('Q1',(root/'.review-cache/promotion/entities.patch').read_text())
            self.assertEqual(path.read_bytes(),before)
    def test_conflicting_candidates(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,items=self.fixture(root)
            r,_=plan(root,self.export(items))
            self.assertFalse(r['changes'])
            self.assertEqual(len(r['blocked']),3)
    def test_stale_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,items=self.fixture(root)
            items[0]['fields']['source_record_url']='https://example.org'
            r,_=plan(root,self.export(items[:1]))
            self.assertFalse(r['changes'])
            self.assertEqual(len(r['blocked']),1)
