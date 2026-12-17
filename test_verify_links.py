import unittest
from verify_links import verified_rows, classify, merge
class VerifyLinkTests(unittest.TestCase):
    def test_identity_crosscheck(self):
        e={'entity_id':'a','mbid':'id','status':'provisional','discogs_id':'123'}
        def rel(url):return {'target-type':'url','url':{'resource':url}}
        spotify='https://open.spotify.com/artist/2CoZQhgQjymHwIIkogCx9r'
        d={'id':'id','relations':[rel(spotify)]}
        self.assertEqual(verified_rows(e,d,'2026-12-17'),[])
        d['relations'].append(rel('https://www.discogs.com/artist/123-Band'))
        result=verified_rows(e,d,'2026-12-17')
        self.assertTrue(any(r['service']=='Spotify' and r['kind']=='direct' for r in result))
        self.assertEqual(merge(result,result),result)
    def test_classification(self):
        self.assertIsNone(classify('https://open.spotify.com/search/Band'))
        self.assertIsNone(classify('https://open.spotify.com.evil.test/artist/2CoZQhgQjymHwIIkogCx9r'))
        self.assertEqual(classify('https://en.wikipedia.org/wiki/P-Model'),('Wikipedia','database'))

    def test_wikidata_crosscheck_and_conflict(self):
        e={'entity_id':'a','mbid':'id','status':'provisional','wikidata_id':'Q123','discogs_id':'123','entity_type':'group'}
        def rel(url):return {'target-type':'url','url':{'resource':url}}
        d={'id':'id','type':'Group','relations':[rel('https://www.wikidata.org/wiki/Q123'),rel('https://en.wikipedia.org/wiki/Band')]}
        self.assertTrue(any(r['service']=='Wikipedia' for r in verified_rows(e,d,'2026-12-17')))
        d['relations'].append(rel('https://www.discogs.com/artist/999'))
        self.assertEqual(verified_rows(e,d,'2026-12-17'),[])
