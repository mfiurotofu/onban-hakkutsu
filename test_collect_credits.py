import unittest
from collect_credits import discogs_release,discogs_rows,official_rows
class CreditTests(unittest.TestCase):
    def test_discogs(self):
        self.assertEqual(discogs_release('https://www.discogs.com/release/123-Test'),'123')
        self.assertFalse(discogs_release('https://www.discogs.com/master/123'))
        self.assertEqual(discogs_rows('w','123',{'id':123,'title':'A','extraartists':[{'id':5,'name':'B','role':'Guitar','tracks':'A1'}]},'2026-12-17')[0]['role'],'Guitar (A1)')
    def test_official(self):
        html='<script type="application/ld+json">{"@type":"MusicAlbum","name":"A","byArtist":{"name":"B"},"producer":{"name":"C"}}</script>'
        self.assertEqual(len(official_rows('e','https://example.org',html,['B'],'2026-12-17')),2)
        self.assertEqual(official_rows('e','https://example.org',html,['D'],'2026-12-17'),[])
