import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

import ext_match


class FakeOpener:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status = status
        self.calls = 0

    def __call__(self, request):
        self.calls += 1
        if isinstance(self.payload, bytes):
            return self.status, {}, self.payload
        return self.status, {}, json.dumps(self.payload).encode()


class ExtMatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = Path(self.tmp.name)

    def fetcher(self, payload, status=200):
        opener = FakeOpener(payload, status)
        return ext_match.Fetcher(cache_dir=self.cache, opener=opener,
                                 sleep=lambda s: None, now=lambda: 0.0), opener

    def test_score_exact_beats_partial(self):
        self.assertEqual(ext_match.score('Masami Shinoda',
                                         'Masami Shinoda', True), 100)
        self.assertGreater(ext_match.score('Shinoda', 'Masami Shinoda',
                                           False), 0)
        self.assertEqual(ext_match.score('Nobody', 'Masami Shinoda',
                                         True), 0)

    def test_search_name_prefers_latin_transliteration(self):
        entity = {'entity_id': 'e1', 'display_name': '篠田昌已'}
        names = [
            {'entity_id': 'e1', 'name_text': '篠田昌已',
             'name_kind': 'primary', 'script': 'ja'},
            {'entity_id': 'e1', 'name_text': 'Masami Shinoda',
             'name_kind': 'transliteration', 'script': 'latn'},
        ]
        self.assertEqual(ext_match.search_name(entity, names),
                         'Masami Shinoda')

    def test_plan_only_missing_ids(self):
        entities = [
            {'entity_id': 'e1', 'entity_type': 'person',
             'display_name': 'A', 'mbid': '', 'wikidata_id': '',
             'discogs_id': '1'},
            {'entity_id': 'e2', 'entity_type': 'person',
             'display_name': 'B', 'mbid': 'x', 'wikidata_id': 'Q1',
             'discogs_id': ''},
            {'entity_id': 'e3', 'entity_type': 'track',
             'display_name': 'C', 'mbid': '', 'wikidata_id': '',
             'discogs_id': ''},
        ]
        names = [{'entity_id': e['entity_id'], 'name_text': e['display_name'],
                  'name_kind': 'primary', 'script': 'latn'}
                 for e in entities]
        jobs = ext_match.plan(entities, names, [],
                              {'musicbrainz', 'wikidata'})
        self.assertEqual({(j[3], j[1]) for j in jobs},
                         {('musicbrainz', 'e1'), ('wikidata', 'e1')})

    def test_cache_hit_costs_no_request(self):
        fetcher, opener = self.fetcher({'artists': []})
        url = 'https://musicbrainz.org/ws/2/artist/?query=x'
        fetcher.fetch('musicbrainz', url)
        fetcher.fetch('musicbrainz', url)
        self.assertEqual(opener.calls, 1)

    def test_429_stops_source_without_retry(self):
        fetcher, opener = self.fetcher({}, status=429)
        with self.assertRaises(ext_match.RateStopped):
            fetcher.fetch('musicbrainz', 'https://example.invalid/1')
        with self.assertRaises(ext_match.RateStopped):
            fetcher.fetch('musicbrainz', 'https://example.invalid/2')
        self.assertEqual(opener.calls, 1)

    def test_musicbrainz_job_rows(self):
        payload = {'artists': [
            {'id': 'mb-1', 'name': 'Masami Shinoda', 'type': 'Person',
             'country': 'JP', 'disambiguation': ''},
            {'id': 'mb-2', 'name': 'Someone Else', 'type': 'Person',
             'country': '', 'disambiguation': ''}]}
        fetcher, _ = self.fetcher(payload)
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0001', '篠田昌已', 'musicbrainz',
            'Masami Shinoda', 'artist'))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['external_id'], 'mb-1')
        self.assertEqual(rows[0]['review_state'], 'unreviewed')

    def test_search_names_orders_variants(self):
        entity = {'entity_id': 'e1', 'display_name': '篠田昌已'}
        names = [
            {'entity_id': 'e1', 'name_text': '篠田昌已',
             'name_kind': 'primary', 'script': 'ja'},
            {'entity_id': 'e1', 'name_text': '篠田昌巳',
             'name_kind': 'alias', 'script': 'ja'},
            {'entity_id': 'e1', 'name_text': 'Masami Shinoda',
             'name_kind': 'transliteration', 'script': 'latn'},
        ]
        variants = ext_match.search_names(entity, names)
        self.assertEqual(variants[0], 'Masami Shinoda')
        self.assertIn('篠田昌已', variants)
        self.assertEqual(len(variants), len(set(variants)))

    def test_variant_fallback_finds_second_spelling(self):
        payloads = [
            {'artists': []},
            {'artists': [{'id': 'mb-9', 'name': '篠田昌已',
                          'type': 'Person', 'country': 'JP',
                          'disambiguation': ''}]},
        ]

        class SeqOpener:
            def __init__(self):
                self.calls = 0

            def __call__(self, request):
                payload = payloads[min(self.calls, len(payloads) - 1)]
                self.calls += 1
                return 200, {}, json.dumps(payload).encode()

        fetcher = ext_match.Fetcher(cache_dir=self.cache, opener=SeqOpener(),
                                    sleep=lambda s: None, now=lambda: 0.0)
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0001', '篠田昌已', 'musicbrainz',
            ('Masami Shinoda', '篠田昌已'), 'artist'))
        self.assertEqual([r['external_id'] for r in rows], ['mb-9'])

    def test_deezer_and_itunes_rows(self):
        fetcher, _ = self.fetcher({'data': [
            {'id': 123, 'name': 'Cassiber', 'nb_fan': 42,
             'link': 'https://www.deezer.com/artist/123'}]})
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0004', 'カシーバー', 'deezer',
            ('Cassiber',), 'artist'))
        self.assertEqual(rows[0]['external_id'], '123')
        fetcher, _ = self.fetcher({'results': [
            {'artistId': 99, 'artistName': 'Cassiber',
             'primaryGenreName': 'Rock', 'artistLinkUrl': 'https://x'}]})
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0004', 'カシーバー', 'itunes',
            ('Cassiber',), 'artist'))
        self.assertEqual(rows[0]['external_id'], '99')

    def test_viaf_and_openlibrary_rows(self):
        fetcher, _ = self.fetcher({'result': [
            {'term': 'Shinoda, Masami', 'viafid': '12345',
             'nametype': 'personal'}]})
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0001', '篠田昌已', 'viaf',
            ('Shinoda, Masami',), 'artist'))
        self.assertEqual(rows[0]['external_id'], '12345')
        fetcher, _ = self.fetcher({'docs': [
            {'key': '/authors/OL1A', 'name': 'Masami Shinoda',
             'birth_date': '1958', 'top_work': 'X'}]})
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0001', '篠田昌已', 'openlibrary',
            ('Masami Shinoda',), 'artist'))
        self.assertEqual(rows[0]['external_id'], 'OL1A')

    def test_ndl_xml_rows(self):
        xml = ('<rss xmlns:dc="http://purl.org/dc/elements/1.1/">'
               '<channel><item><title>或る演奏会</title>'
               '<link>https://ndlsearch.ndl.go.jp/books/R1</link>'
               '<dc:creator>篠田昌已</dc:creator></item></channel></rss>'
               ).encode()
        fetcher, _ = self.fetcher(xml)
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0001', '篠田昌已', 'ndl',
            ('篠田昌已',), 'artist'))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['candidate_name'], '篠田昌已')

    def test_nominatim_place_rows(self):
        fetcher, _ = self.fetcher([
            {'osm_type': 'city', 'osm_id': 42,
             'display_name': 'Lagos, Nigeria', 'lat': '6.5',
             'lon': '3.3', 'class': 'place', 'type': 'city'}])
        rows = ext_match.run_job(fetcher, (
            'place', 'plc-0001', 'Lagos', 'nominatim',
            ('Lagos',), ''))
        self.assertEqual(rows[0]['external_id'], 'city/42')
        self.assertIn('6.5', rows[0]['match_features'])

    def test_musicbrainz_work_uses_title(self):
        payload = {'release-groups': [
            {'id': 'rg-1', 'title': 'London Scene',
             'primary-type': 'Album', 'disambiguation': ''}]}
        fetcher, _ = self.fetcher(payload)
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0008', 'Fela\'s London Scene', 'musicbrainz',
            ('London Scene',), 'release-group'))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['candidate_name'], 'London Scene')

    def test_wikidata_place_description_marked(self):
        payload = {'search': [
            {'id': 'Q9', 'label': 'Shinoda', 'description': 'city in Japan',
             'concepturi': 'https://www.wikidata.org/wiki/Q9'}]}
        fetcher, _ = self.fetcher(payload)
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0001', '篠田', 'wikidata',
            ('Shinoda',), 'artist'))
        self.assertEqual(len(rows), 1)
        self.assertIn('type-mismatch', rows[0]['review_note'])

    def test_run_job_merges_variants(self):
        payload = {'artists': [
            {'id': 'mb-1', 'name': 'Masami Shinoda', 'type': 'Person',
             'country': 'JP', 'disambiguation': ''}]}
        fetcher, _ = self.fetcher(payload)
        rows = ext_match.run_job(fetcher, (
            'entity', 'ent-0001', '篠田昌已', 'musicbrainz',
            ('Masami Shinoda', 'Shinoda Masami'), 'artist'))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['query_used'], 'Masami Shinoda')

    def test_plan_places_and_gating(self):
        places = [{'place_id': 'p1', 'display_name': 'Lagos',
                   'wikidata_id': '', 'geonames_id': '',
                   'lat': '', 'lon': ''}]
        jobs = ext_match.plan([], [], places,
                              {'wikidata', 'nominatim', 'geonames'})
        self.assertEqual({j[3] for j in jobs},
                         {'wikidata', 'nominatim', 'geonames'})
        self.assertFalse(ext_match.available('discogs'))

    def test_done_keys_reads_proposals(self):
        path = self.cache / 'proposals.csv'
        with path.open('w', encoding='utf8', newline='') as stream:
            writer = csv.DictWriter(stream,
                                    fieldnames=ext_match.PROPOSAL_FIELDS)
            writer.writeheader()
            row = {k: '' for k in ext_match.PROPOSAL_FIELDS}
            row.update(source='wikidata', subject_id='ent-0001')
            writer.writerow(row)
        self.assertEqual(ext_match.done_keys(path),
                         {('wikidata', 'ent-0001')})


if __name__ == '__main__':
    unittest.main()
