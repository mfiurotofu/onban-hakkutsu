import unittest
from official_evidence import explicit_fields
from match_discogs_works import match_tracks
class EvidenceTests(unittest.TestCase):
    def test_table(self):
        self.assertEqual(explicit_fields('<h2>Album</h2><table><tr><th>作曲</th><td>A</td></tr></table><h2>Other</h2><p>作詞:B</p>','Album'),[('作曲','A')])
    def test_tracks(self):
        self.assertTrue(match_tracks(['A','B','C'],['a','b','c']))
        self.assertFalse(match_tracks(['A','B','C'],['a','c','b']))
