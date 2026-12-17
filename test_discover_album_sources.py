import unittest
from discover_album_sources import candidates, source_row, profile
class SourceDiscoveryTests(unittest.TestCase):
    def test_profile_scope(self):
        url='https://band.bandcamp.com/'
        html='<a href="/album/abc">A</a><a href="https://other.bandcamp.com/album/def">B</a><a href="/track/xyz">C</a>'
        self.assertTrue(profile(url))
        self.assertEqual(candidates(html,url),['https://band.bandcamp.com/album/abc'])
    def test_credit_match(self):
        e={'entity_id':'e','labels':['Band']}
        url='https://band.bandcamp.com/album/a'
        self.assertIsNone(source_row(url,e,('A','Other','',[{}]),'2026-12-17'))
        self.assertEqual(source_row(url,e,('A','Band','',[{}]),'2026-12-17')['entity_id'],'e')
