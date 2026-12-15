import unittest
from ia_collect import matches, query
from search import find, index


class CatalogTests(unittest.TestCase):
    def test_ids(self):
        videos, _, _, archive = index()
        self.assertGreaterEqual(len(videos), 13071)
        self.assertIn('agp141', archive)

    def test_aliases(self):
        results = list(find(['篠田昌已'], 'ia'))
        self.assertTrue(results)
        for alias in ['篠田昌巳', 'Masami Shinoda']:
            self.assertEqual(results, list(find([alias], 'ia')))

    def test_roles(self):
        self.assertTrue(list(find(['伊藤ヨタロウ'], relation='謝辞')))
        self.assertFalse(list(find(['きどりっこ'], relation='演奏記載')))

    def test_archive_link(self):
        self.assertTrue(any(r[-1].endswith('RB7QKuAleyw') for r in find(['東京チンドン'], 'ia')))

    def test_catalog_lookup(self):
        self.assertTrue(list(find(['Brasil To Beirut'], 'youtube')))
        self.assertTrue(list(find(['メトロファルス','GAIA'], 'youtube')))

    def test_field_check(self):
        doc = {'creator':['Not Cassiber'], 'description':'<b>Cassiber</b>'}
        self.assertFalse(list(matches(doc, ['Cassiber'], 'creator')))
        self.assertEqual(list(matches(doc, ['Cassiber'], 'all')), [('Cassiber','description')])
        self.assertIn('creator:(', query(['Cassiber'], 'creator'))
