import unittest
from enrich_relations import release_rows, relation_rows, name_rows, run, merge
A='11111111-1111-1111-1111-111111111111'
B='22222222-2222-2222-2222-222222222222'
G='33333333-3333-3333-3333-333333333333'
DAY='2026-12-17'
class EnrichmentTests(unittest.TestCase):
    def document(self):
        return {'release-group-count':101,'release-groups':[{'id':G,'title':'Album','primary-type':'Album','artist-credit':[{'artist':{'id':A,'name':'A'}},{'artist':{'id':B,'name':'B'}}]}]}
    def test_explicit_credit(self):
        rows=release_rows('a',A,self.document(),DAY)
        self.assertEqual([r['kind'] for r in rows],['release_group','co_credit'])
        self.assertEqual(release_rows('a',B.replace('2','4'),self.document(),DAY),[])
        self.assertEqual(len(merge(rows,rows)),2)
    def test_paging_and_failure(self):
        rows,state,report=run([('a','releases',A)],{},lambda e,p:self.document(),DAY,1)
        self.assertEqual(state['offsets']['a:releases'],100)
        def fail(e,p):raise OSError('offline')
        new,state,report=run([('a','releases',A)],state,fail,DAY,1)
        self.assertEqual(state['offsets']['a:releases'],100)
        self.assertFalse(new)
    def test_name_is_only_candidate(self):
        rows=name_rows('video:abcdefghijk','Band',{'artists':[{'id':A,'name':'Band'},{'id':B,'name':'Other'}]},DAY)
        self.assertEqual([x['kind'] for x in rows],['identity_candidate'])
    def test_relations(self):
        rows=relation_rows('a',A,{'id':A,'relations':[{'target-type':'artist','type':'member of band','direction':'forward','artist':{'id':B,'name':'Band'}}]},DAY)
        self.assertEqual(rows[0]['kind'],'artist_relation')
        self.assertEqual(rows[0]['target_id'],B)
