import unittest
from ia_expand import normalize, add_rows, fetch_page, next_page, artist_query

class IAExpandTests(unittest.TestCase):
    def item(self):
        return {'identifier':'sample.1','title':'Example','creator':['Artist A','Artist B'],
                'mediatype':'audio','collection':['netlabels','label','fav-person'],
                'date':'2000','subject':['experimental'],'licenseurl':'https://creativecommons.org/licenses/by/4.0/'}
    def test_normalize(self):
        r=normalize(self.item(),'netlabels','2026-12-17')
        self.assertEqual(r['collections'],'netlabels|label')
        self.assertEqual(r['subjects'],'Artist A|Artist B')
        self.assertEqual(r['relation'],'公開メタデータ・未精査')
        self.assertEqual(r['url'],'https://archive.org/details/sample.1')
        self.assertTrue(r['license_url'])
    def test_reject_and_deduplicate(self):
        item=self.item()
        self.assertIsNone(normalize(dict(item,identifier='../x'),'netlabels','2026-12-17'))
        self.assertIsNone(normalize(dict(item,collection=['opensource_audio']),'netlabels','2026-12-17'))
        self.assertIsNone(normalize(item,'live','2026-12-17'))
        known=set()
        self.assertEqual(len(add_rows([item,item],'netlabels','2026-12-17',known)),1)
        self.assertFalse(add_rows([item],'netlabels','2026-12-17',known))
    def test_page(self):
        self.assertEqual(next_page(1,101),2)
        self.assertEqual(next_page(2,101),1)
        docs,total=fetch_page('collection:netlabels',2,fetch=lambda url:{
            'responseHeader':{'status':0},'response':{'docs':[self.item()],'numFound':200}})
        self.assertEqual(total,200)
        self.assertEqual(len(docs),1)
        self.assertIn('creator:("Artist A")',artist_query(['Artist A']))
