import unittest
from reconcile_identities import judge, external_id, candidate_ids
A='11111111-1111-1111-1111-111111111111'
B='22222222-2222-2222-2222-222222222222'
E={'entity_id':'local','entity_type':'group','discogs_id':'123','wikidata_id':'Q123','display_name':'Band'}
def doc(id,*urls,typ='Group'):
    return {'id':id,'type':typ,'relations':[{'target-type':'url','url':{'resource':u}} for u in urls]}
D='https://www.discogs.com/artist/123-Band'
W='https://www.wikidata.org/wiki/Q123'
class ReconcileTests(unittest.TestCase):
    def test_cross_identifier(self):
        match,status=judge(E,[doc(A,D)],{})
        self.assertEqual(match,(A,[('discogs_id','123')]))
    def test_name_only_never_adopted(self):
        self.assertEqual(judge(E,[doc(A)],{})[1],'no_cross_identifier')
    def test_conflicts(self):
        self.assertEqual(judge(E,[doc(A,D,'https://www.wikidata.org/wiki/Q456')],{})[1],'conflicting_identifier')
        self.assertEqual(judge(E,[doc(A,D),doc(B,W)],{})[1],'multiple_cross_identified')
        self.assertEqual(judge(E,[doc(A,D)],{A:'other'})[1],'conflicting_identifier')
        self.assertEqual(judge(E,[doc(A,D,typ='Person')],{})[1],'conflicting_identifier')
    def test_url_validation(self):
        self.assertIsNone(external_id('https://discogs.com.evil.test/artist/123'))
        self.assertEqual(external_id(D),('discogs_id','123'))
    def test_url_lookup(self):
        def fetch(endpoint,params):
            self.assertEqual(endpoint,'url')
            return {'url-list':[{'resource':'https://www.discogs.com/artist/123','relations':[{'target-type':'artist','artist':{'id':A}}]}]}
        self.assertEqual(candidate_ids(E,{'names':[]},[],fetch),[A])
