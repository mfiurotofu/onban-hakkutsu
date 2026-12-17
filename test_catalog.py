import unittest
from ia_collect import matches, query
from search import find, index


class CatalogTests(unittest.TestCase):
    def test_ids(self):
        videos, _, _, archive = index()
        self.assertGreaterEqual(len(videos), 13071)
        self.assertIn('agp141', archive)

    def test_ia_imports(self):
        _,_,_,archive=index()
        self.assertGreaterEqual(len(archive),385)
        imported=[r for r in archive.values() if r.get('discovery_scope')]
        self.assertTrue(any(r['mediatype']=='etree' for r in imported))
        self.assertTrue(any('netlabels' in r['collections'].split('|') for r in imported))
        self.assertTrue(all(r['relation']=='公開メタデータ・未精査' for r in imported))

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

    def test_uniform_import(self):
        from sync import channels
        from credits import credit
        videos,titles,credits,_=index()
        sections={name:s for _,name,s in channels()}
        self.assertEqual(set(sections),{r['channel'] for r in videos.values()})
        self.assertEqual(len({tuple(sorted(r)) for r in videos.values()}),1)
        for key,row in videos.items():
            self.assertEqual(row['section'],sections[row['channel']])
            self.assertNotIn('初回',row['section'])
            self.assertEqual(credits[key]['artist_candidate'],
                             credit(row['channel'],titles[key]['original_title']) or '')
