import unittest
from discover_discogs import listing,credits
class DiscogsTests(unittest.TestCase):
    def test_master(self):
        r=listing('1',{'releases':[{'type':'master','id':2,'main_release':3,'title':'X','role':'Main'}]},'2026-12-17')[0]
        self.assertEqual((r['master_id'],r['release_id']),('2','3'))
    def test_track(self):
        r=credits('3',{'id':3,'tracklist':[{'position':'A1','extraartists':[{'id':4,'name':'Y','role':'Violin'}]}]},'2026-12-17')[0]
        self.assertEqual((r['artist_id'],r['tracks']),('4','A1'))
