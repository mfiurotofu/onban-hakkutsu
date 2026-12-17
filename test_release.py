import json
import tempfile
from pathlib import Path
from unittest import TestCase
from registry import registry, resolve
from search import find
from sync import scan, apply, youtube, channels, archive, live_archive


class MapTests(TestCase):
    def setUp(self):
        self.d=registry()

    def test_t1_rename(self):
        x=self.d['entities'][0]
        x['display_name']='別名'
        self.assertEqual(resolve(self.d,'篠田昌已'),['ent-0001'])
        for k,field in [('reading','entity_id'),('entity_links','subject_id'),('archive_ids','entity_id')]:
            self.assertTrue(any(r[field]==x['entity_id'] for r in self.d[k]))

    def test_t2_collision(self):
        self.assertEqual(resolve(self.d,'Compostela'),['ent-0002','ent-0003'])
        self.assertEqual([x['entity_type'] for x in self.d['entities'][1:3]],['group','work'])
        self.assertEqual(len(list(find(['Compostela']))),2)

    def test_t3_t4_t8(self):
        for label,key in [('篠田昌巳',1),('Masami Shinoda',1),('Victor Jara',5),('Cassiber',4),('カシーバー',4)]:
            self.assertEqual(resolve(self.d,label),[f'ent-{key:04d}'])
        self.assertTrue(list(find(['Victor','Jara'],'entity')))

    def test_t5_t6_t7(self):
        a=self.d['entity_places'][0]
        self.assertEqual((a['period_label'],a['valid_from'],a['valid_to']),('1966','',''))
        p={x['place_id']:x for x in self.d['places']}
        self.assertFalse(p[a['place_id']]['lat'] or p[a['place_id']]['lon'])
        w=self.d['work_places'][0]
        self.assertEqual(w['period_label'],'1971年初頭')
        self.assertEqual(p[w['place_id']]['precision'],'venue')
        self.assertEqual(self.d['releases'][0]['release_country'],'')


class ScanTests(TestCase):
    def test_feed(self):
        cid=channels()[0][0]
        for x in [cid,cid[2:]]:
            xml=f'<feed><channelId>{x}</channelId><entry><videoId>12345678901</videoId><title>A</title><published>2026</published></entry></feed>'
            rows,state=youtube(cid,fetch=lambda _:xml)
            self.assertEqual(rows[0][0],'12345678901')
            self.assertEqual(state,'feed-window')

    def test_page_and_archive_limits(self):
        calls=[]
        def page(url):
            calls.append(url)
            return json.dumps(dict(items=[],nextPageToken='more'))
        self.assertEqual(youtube('UCxx','test',page,pages=2)[1],'truncated')
        self.assertIn('pageToken=more',calls[1])
        self.assertEqual(archive(['Fela'],lambda u:'{"response":{"docs":[],"numFound":2}}')[1],'truncated')

    def test_live_archive_metadata(self):
        from urllib.parse import urlsplit, parse_qs
        def fetch(url):
            self.assertIn('mediatype:etree',parse_qs(urlsplit(url).query)['q'][0])
            return json.dumps({'response':{'numFound':2,'docs':[{'identifier':'a','creator':'Fela','mediatype':'etree'},{'identifier':'b','creator':'Not Fela','mediatype':'etree'}]}})
        docs,state=live_archive(['Fela'],fetch)
        self.assertEqual([x['identifier'] for x in docs],['a'])
        self.assertEqual(state,'complete')

    def test_partial_failure_and_replay(self):
        def fetch(cid):
            if cid=='bad':
                raise OSError()
            return [('12345678901','新曲','2026'),('00000000000','既存','2026')],'feed-window'
        rows,log=scan([('bad','A','a'),('ok','B','b')],{'00000000000'},fetch)
        self.assertEqual(len(rows),1)
        self.assertTrue(log[0][1].startswith('error'))
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'updates.csv'
            path.write_text('video_id,channel,section,original_title,published\n00000000000,A,a,注記,2025\n')
            apply(rows,path)
            before=path.read_bytes()
            apply(rows,path)
            self.assertEqual(before,path.read_bytes())
            self.assertIn('注記',path.read_text())
