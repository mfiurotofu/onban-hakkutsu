import unittest

import web_collect as wc
import listen_links as ll

BC_PAGE = '<a href="/album/aaa">x</a><a href="/track/bbb">y</a>'
BC_ALBUM = ('<script type="application/ld+json">'
            '{"@type":"MusicAlbum","name":"Alb",'
            ' "byArtist":{"name":"Art"},"datePublished":"1971",'
            ' "track":{"itemListElement":['
            '{"item":{"name":"T1"}},{"item":{"name":"T2"}}]}}'
            '</script>')
SC_PAGE = ('<script>window.__sc_hydration = '
           '[{"hydratable":"user","data":{"id":7,'
           '"username":"habibi","track_count":3}}];</script>')


class WebCollectTests(unittest.TestCase):
    def test_bandcamp_releases(self):
        links = wc.bandcamp_releases(BC_PAGE, 'https://x.bandcamp.com')
        self.assertEqual(links, ['https://x.bandcamp.com/album/aaa',
                                 'https://x.bandcamp.com/track/bbb'])

    def test_bandcamp_release_parse(self):
        album, artist, pub, tracks = wc.bandcamp_release(BC_ALBUM, 'u')
        self.assertEqual((album, artist, pub), ('Alb', 'Art', '1971'))
        self.assertEqual([t['title'] for t in tracks], ['T1', 'T2'])
        self.assertEqual([t['position'] for t in tracks], [1, 2])

    def test_soundcloud_user(self):
        user = wc.soundcloud_user(SC_PAGE)
        self.assertEqual(user['username'], 'habibi')


class ListenLinksTests(unittest.TestCase):
    def test_links_for(self):
        e = {'entity_id': 'e1', 'display_name': 'Cassiber',
             'discogs_id': '123', 'mbid': ''}
        rows = ll.links_for(e, {})
        kinds = {(r['service'], r['kind']) for r in rows}
        self.assertIn(('discogs', 'direct'), kinds)
        self.assertIn(('bandcamp', 'search'), kinds)
        self.assertIn(('spotify', 'search'), kinds)
        rows = ll.links_for(e, {'Cassiber': 'https://c.bandcamp.com'})
        self.assertIn(('bandcamp', 'buy'),
                      {(r['service'], r['kind']) for r in rows})

    def test_open_first_ordering(self):
        e = {'entity_id': 'e1', 'display_name': 'Cassiber',
             'discogs_id': '123', 'mbid': 'abc'}
        rows = ll.links_for(e, {})
        services = [r['service'] for r in rows]
        self.assertEqual(services[0], 'bandcamp')
        self.assertLess(services.index('internetarchive'),
                        services.index('spotify'))
        self.assertLess(services.index('soundcloud'),
                        services.index('applemusic'))
        self.assertEqual(rows[0]['access'], 'open')
        spotify = next(r for r in rows if r['service'] == 'spotify')
        self.assertEqual(spotify['access'], 'subscription')

    def test_librefm_before_lastfm(self):
        e = {'entity_id': 'e1', 'display_name': 'Cassiber',
             'discogs_id': '', 'mbid': ''}
        rows = ll.links_for(e, {})
        services = [r['service'] for r in rows]
        self.assertLess(services.index('librefm'),
                        services.index('lastfm'))
        self.assertLess(services.index('librefm'),
                        services.index('spotify'))
        libre = next(r for r in rows if r['service'] == 'librefm')
        self.assertEqual(libre['access'], 'open')
        self.assertEqual(libre['url'], 'https://libre.fm/music/Cassiber')

    def test_tiers(self):
        e = {'entity_id': 'e1', 'display_name': 'Cassiber',
             'discogs_id': '123', 'mbid': ''}
        rows = ll.links_for(e, {})
        primary = [r['service'] for r in rows if r['tier'] == 'primary']
        self.assertEqual(len(primary), 3)
        self.assertIn('bandcamp', primary)
        self.assertIn('internetarchive', primary)
        self.assertIn('discogs', primary)
        spotify = next(r for r in rows if r['service'] == 'spotify')
        self.assertEqual(spotify['tier'], 'more')


if __name__ == '__main__':
    unittest.main()
