import unittest
from inspect_url import metadata, investigate
class InspectTests(unittest.TestCase):
    def test_youtube_uploader_not_artist(self):
        m=metadata('https://youtu.be/abcdefghijk',lambda url:{'title':'Song','author_name':'Uploader'})
        self.assertEqual(m['artist'],'')
        self.assertEqual(m['uploader'],'Uploader')
    def test_ia_candidate(self):
        m=metadata('https://archive.org/details/example',lambda url:{'metadata':{'title':'Album','creator':'Band'}})
        rows=investigate(m,{'entities':[{'entity_id':'a','entity_type':'group','labels':['Band'],'display_name':'Band'}]},lambda url:{'release-groups':[]})
        self.assertEqual(rows[0]['candidate_id'],'a')
        self.assertEqual(rows[0]['status'],'unreviewed')
    def test_invalid(self):
        with self.assertRaises(ValueError): metadata('https://example.com/x')
