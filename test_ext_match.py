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
        self.assertEqual(rows[0]['status'], 'unreviewed')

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
