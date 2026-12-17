import unittest
from reconcile_works import choose, normalized, bandcamp_album, work_links, work_credits
A='11111111-1111-1111-1111-111111111111'
G='22222222-2222-2222-2222-222222222222'
R='33333333-3333-3333-3333-333333333333'
B='44444444-4444-4444-4444-444444444444'
def artist(id=A):
    return [{'name':'Band','artist':{'id':id,'name':'Band'}}]
def group(id=G):
    return {'id':id,'title':'Album','artist-credit':artist()}
def release(group_id=G,names=('First','Second','Third')):
    return {'id':R,'release-group':{'id':group_id},'artist-credit':artist(),'media':[{'track-count':len(names),'tracks':[{'title':n} for n in names]}]}
class WorkTests(unittest.TestCase):
    def test_match(self):
        result,status=choose([group()],{G:[release()]},'Album',{'band'},['first','second','third'])
        self.assertEqual(status,'tracklist_match')
        self.assertEqual(result[0],G)
    def test_name_only_and_conflict(self):
        for tracks in [['first','second'],['first','third','second']]:
            self.assertIsNone(choose([group()],{G:[release()]},'Album',{'band'},tracks)[0])
        self.assertIsNone(choose([group()],{G:[release()]},'Album',{'band'},['first','second','third'],B)[0])
        self.assertEqual(choose([group(),group(B)],{G:[release()],B:[release(B)]},'Album',{'band'},['first','second','third'])[1],'multiple_matching_groups')
    def test_album_url_and_credits(self):
        self.assertTrue(bandcamp_album('https://band.bandcamp.com/album/a'))
        self.assertFalse(bandcamp_album('https://band.bandcamp.com.evil.test/album/a'))
        r=release()
        r['relations']=[{'target-type':'url','url':{'resource':'https://open.spotify.com/album/2CoZQhgQjymHwIIkogCx9r'}},{'target-type':'url','url':{'resource':'https://open.spotify.com/artist/2CoZQhgQjymHwIIkogCx9r'}},{'target-type':'artist','artist':{'id':B,'name':'Player'},'type':'instrument','attributes':['guitar']}]
        self.assertEqual([x['service'] for x in work_links('w',group(),r,'2026-12-17')],['Spotify'])
        self.assertEqual(work_credits('w',r,'2026-12-17')[0]['role'],'instrument / guitar')
