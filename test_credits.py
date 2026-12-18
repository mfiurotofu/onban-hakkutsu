from unittest import TestCase
from credits import credit, candidate_index
from private_checks import legacy_fixture

class CreditTests(TestCase):
    def test_order(self):
        self.assertEqual(credit('ams86','[BMS] Title / Artist [BOF]'),'Artist')
        self.assertEqual(credit('yaoiboi92','[1993] Artist – Title'),'Artist')
        self.assertIsNone(credit('Other','V/A - Songs'))
        self.assertIsNone(credit('Irama Nusantara','Show - Artist'))

    def test_separation(self):
        rows=[(str(i),channel,'','Alex - Song') for i,channel in enumerate('AAB')]
        self.assertEqual(candidate_index(rows,{'1'}),[['Alex','A',['0']],['Alex','B',['2']]])

    def test_coverage(self):
        d=legacy_fixture()
        registered={r['video_id'] for r in d['video_ids']}
        candidates=[k for _,_,ids in d['credits'] for k in ids]
        self.assertEqual(len(candidates),len(set(candidates)))
        self.assertTrue(set(candidates).isdisjoint(registered))
        self.assertTrue(set(candidates)<={r[0] for r in d['rows']})
