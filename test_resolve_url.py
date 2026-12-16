import unittest

import resolve_url as ru


class ParseTests(unittest.TestCase):
    def test_youtube_forms(self):
        u = 'https://www.youtube.com/watch?v=eEOJDNogaGE&t=3s'
        self.assertEqual(ru.parse_url(u), ('youtube', 'eEOJDNogaGE'))
        self.assertEqual(ru.parse_url('https://youtu.be/eEOJDNogaGE'),
                         ('youtube', 'eEOJDNogaGE'))
        self.assertEqual(
            ru.parse_url('https://www.youtube.com/shorts/eEOJDNogaGE'),
            ('youtube', 'eEOJDNogaGE'))
        self.assertEqual(ru.parse_url('eEOJDNogaGE'),
                         ('youtube', 'eEOJDNogaGE'))
        self.assertEqual(
            ru.parse_url('メモ https://youtu.be/eEOJDNogaGE です'),
            ('youtube', 'eEOJDNogaGE'))

    def test_other_services(self):
        self.assertEqual(
            ru.parse_url('https://analogafrica.bandcamp.com/album/aaa-1'),
            ('bandcamp', 'https://analogafrica.bandcamp.com/album/aaa-1'))
        self.assertEqual(
            ru.parse_url('https://soundcloud.com/habibifunk/track-x?si=1'),
            ('soundcloud', 'https://soundcloud.com/habibifunk/track-x'))
        self.assertEqual(
            ru.parse_url('https://www.discogs.com/artist/12345-X'),
            ('discogs', ('artist', '12345')))
        self.assertEqual(
            ru.parse_url('https://musicbrainz.org/artist/'
                         'b96d4cb4-873c-4853-a2e0-d4a3ba5af147'),
            ('musicbrainz', ('artist',
             'b96d4cb4-873c-4853-a2e0-d4a3ba5af147')))
        self.assertEqual(
            ru.parse_url('https://www.wikidata.org/wiki/Q125133'),
            ('wikidata', 'Q125133'))
        self.assertEqual(
            ru.parse_url('https://archive.org/details/04-fiesta'),
            ('archive', '04-fiesta'))

    def test_non_links(self):
        self.assertIsNone(ru.parse_url('篠田昌已'))
        self.assertIsNone(ru.parse_url('https://example.com/x'))


class ResolveTests(unittest.TestCase):
    def test_youtube_resolves(self):
        rows = list(ru.resolve('https://youtu.be/eEOJDNogaGE'))
        self.assertTrue(rows and 'Kunimoto' in rows[0][1])

    def test_discogs_resolves(self):
        from registry import read
        e = next(x for x in read('entities') if x['discogs_id'])
        rows = list(ru.resolve(
            'https://www.discogs.com/artist/' + e['discogs_id']))
        self.assertTrue(rows and rows[0][3] == e['display_name'])

    def test_unknown_youtube_id_is_empty(self):
        self.assertEqual(list(ru.resolve('https://youtu.be/ZZZZZZZZZZZ')), [])


if __name__ == '__main__':
    unittest.main()
