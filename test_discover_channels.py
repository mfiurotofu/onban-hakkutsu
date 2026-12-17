import unittest
from discover_channels import discover, examine, enroll, SECTION, hourly_queries
from datetime import datetime, timezone
from urllib.parse import urlsplit, parse_qs
import json

CID='UC'+'A'*22
OTHER='UC'+'B'*22
IDS=['%011d'%i for i in range(1,11)]

class DiscoveryTests(unittest.TestCase):
    def test_hourly_query_budget_and_coverage(self):
        queries=[str(i) for i in range(24)]
        batches=[hourly_queries(queries,datetime(2026,12,17,h,tzinfo=timezone.utc)) for h in range(24)]
        self.assertEqual(sum(map(len,batches)),72)
        self.assertEqual(set().union(*map(set,batches)),set(queries))
        self.assertNotEqual(batches[0],batches[1])
        self.assertEqual(hourly_queries(['a','a',''],datetime(2026,12,17,tzinfo=timezone.utc)),['a'])
        self.assertEqual(hourly_queries([],datetime(2026,12,17,tzinfo=timezone.utc)),[])
    def test_multiple_queries(self):
        def fetch(url):
            q=parse_qs(urlsplit(url).query)['q'][0]
            ids=IDS[:2] if q=='a' else IDS[2:4]
            return json.dumps({'items':[{'id':{'videoId':v},'snippet':{'channelId':CID}} for v in ids]})
        self.assertIn(CID,discover('secret',['a','b'],set(),fetch))
        self.assertFalse(discover('secret',['a'],set(),fetch))
        self.assertFalse(discover('secret',['a','b'],{CID},fetch))
    def examine_fixture(self, music_count):
        def fetch(url):
            endpoint=urlsplit(url).path.split('/')[-1]
            if endpoint=='channels':
                items=[{'id':CID,'snippet':{'title':'Archive'},'contentDetails':{'relatedPlaylists':{'uploads':'UU'+CID[2:]}}}]
            elif endpoint=='playlistItems':
                items=[{'contentDetails':{'videoId':v}} for v in IDS]
            else:
                items=[{'id':v,'snippet':{'channelId':CID,'categoryId':'10' if i<music_count else '20','title':'Title','publishedAt':'2026-01-01T00:00:00Z'},'status':{'privacyStatus':'public'}} for i,v in enumerate(IDS)]
            return json.dumps({'items':items})
        return examine('secret',CID,{'queries':['a','b']},fetch)
    def test_music_sample_gate(self):
        self.assertIsNone(self.examine_fixture(7))
        row=self.examine_fixture(8)
        self.assertEqual(len(row['posts']),8)
        self.assertEqual(row['section'],SECTION)
    def test_enroll_no_duplicate_or_empty(self):
        row=self.examine_fixture(8)
        selected,posts=enroll([row,row],{},set())
        self.assertEqual(len(selected),1)
        self.assertEqual(len(posts),8)
        self.assertEqual(enroll([row],{},set(IDS)),([],[]))
        self.assertEqual(enroll([row],{'Archive':{'channel_id':OTHER}},set()),([],[]))
