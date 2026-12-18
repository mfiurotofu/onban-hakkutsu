import ast
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from audit_inputs import ROOT, snapshot
from build import build, catalog
from export_catalog import export
from features import pages, write_pages
import publication
from temporary_data import GRANTS, Grant, Session


class BoundaryTests(unittest.TestCase):
    def test_closed_entrypoints(self):
        scripts = """web_collect sync ia_collect ia_expand discover_channels discover_discogs
            link_audit inspect_url ext_match place_refs match_artists verify_links
            reconcile_identities reconcile_works enrich_relations discover_album_sources
            collect_credits match_discogs_works listen_links""".split()
        with tempfile.TemporaryDirectory() as tmp:
            for script in scripts:
                with self.subTest(script=script):
                    run = subprocess.run([sys.executable, ROOT/(script+'.py'),'--apply'],
                                         cwd=tmp, capture_output=True, text=True, timeout=10)
                    self.assertNotEqual(run.returncode,0)
                    self.assertIn('外部収集は停止中',run.stderr)
            self.assertFalse(list(Path(tmp).iterdir()))
        import ext_match
        with self.assertRaises(PermissionError):
            ext_match.Fetcher()

    def test_no_network_clients_or_legacy_updates(self):
        for p in ROOT.glob('*.py'):
            if p.name.startswith('test_'):
                continue
            for n in ast.walk(ast.parse(p.read_text())):
                if isinstance(n, ast.Call):
                    self.assertNotIn(ast.unparse(n.func).split('.')[-1],
                                     ('urlopen','build_opener','urlretrieve','create_connection'),p.name)
        allowed = json.loads((ROOT/'research/legacy-digests.json').read_text())
        for name, digest in snapshot().items():
            self.assertEqual(allowed.get(name),digest,name)
        files = list((ROOT/'.github/workflows').glob('*.y*ml'))
        self.assertEqual([p.name for p in files], ['catalog-check.yml'])
        self.assertNotRegex(files[0].read_text(),r'upload-artifact|actions/cache|git push|schedule:')

    def test_clean_room(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('build.py','features.py','publication.py','export_catalog.py',
                         'template.html','archive.css','data/publication.json'):
                (root/name).parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT/name,root/name)
            for p in ROOT.glob('*.js'):
                shutil.copyfile(p,root/p.name)
            for layer in ('permanent','references'):
                shutil.copytree(ROOT/'data'/layer,root/'data'/layer)
            cmd = """import sys
def guard(event,args):
    if event.startswith('socket.'): raise RuntimeError('network forbidden')
sys.addaudithook(guard)
from build import build
from export_catalog import export
from pathlib import Path
build('index.html')
export(Path('catalogue.json'))
"""
            subprocess.run([sys.executable,'-S','-c',cmd],cwd=root,env={},check=True)
            self.assertEqual(json.loads((root/'catalogue.json').read_text())['catalogue'],
                             {k:v for k,v in catalog(bulk=True).items() if k!='land'})
            self.assertIn('編集書誌',(root/'index.html').read_text())

    def test_notice_scope(self):
        data = catalog()
        show, = data['notices']
        self.assertEqual(show['status'], 'announced')
        self.assertEqual(len(show['slots']), 6)
        self.assertEqual([s['name_as_listed'] for s in show['slots'] if not s['identified']],
                         ['Peaceful Collapse', 'Korruption'])
        self.assertEqual(data['provenance'][show['evidence']]['license'], 'CC BY 4.0')
        self.assertNotIn('KS001188', json.dumps(catalog(bulk=True)))
        self.assertNotIn('KS001188', json.dumps(data['concerts']))
        original = publication.load
        policy = original('publication.json')
        for token in ['KD003124', 'KS001188', 'KS001188/korruption']:
            policy['withdrawn'] = [token]
            with patch('publication.load', side_effect=lambda n: policy if n=='publication.json' else original(n)):
                self.assertNotIn('Korruption', json.dumps(catalog()))

    def test_provenance(self):
        for bulk in (True,False):
            d=catalog(bulk=bulk)
            for k in ('rows','metrics','discogs_catalog','discogs_credits','credits','artwork','work_matches'):
                self.assertFalse(d[k])
            for k in ('documents','entity_links','entity_places','work_places','web_items'):
                for row in d[k]:
                    evidence = d['provenance'][row['evidence']]
                    if row.get('source')=='YouTube':
                        self.assertEqual(evidence['source'].split('&')[0].split('=')[-1],row['url'].split('/')[-1])
                    else:
                        self.assertEqual(evidence['source'],row.get('source_url',row.get('url')))
                    self.assertTrue(evidence['license'] and evidence['attribution'])
                    self.assertTrue(not bulk or evidence['bulk'])
            self.assertTrue(all(d['provenance'][p['place_id']]['license'] for p in d['places']))
        self.assertEqual(catalog(bulk=True)['features'],{})

    def test_rebuild_after_withdrawal(self):
        original = publication.load
        policy = original('publication.json')
        notes = original('permanent/notes.json')
        links = original('references/links.json')
        notes['jara']['title']='UNREVIEWED_SENTINEL'
        notes['addition']={'title':'NEW_SENTINEL'}
        policy['withdrawn']=['compostela','record-day-fjsp511']
        policy['decisions']['millennium']['expires']='2000-01-01'
        policy['decisions']['yokogawa']['state']='pending'
        policy['decisions']['suzuki']['terms']='unknown'
        def load(name):
            if name=='publication.json': return policy
            if name=='permanent/notes.json': return notes
            return original(name)
        with patch('publication.load',side_effect=load), tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            build(folder/'app.html')
            export(folder/'bulk.json')
            write_pages(pages(),folder/'static')
            self.assertFalse(list((folder/'static').iterdir()))
            for file in [folder/'app.html',folder/'bulk.json']:
                text=file.read_text()
                for token in ['UNREVIEWED_SENTINEL','NEW_SENTINEL','FJSP511','ent-0135',
                              links['compostela'],links['jara'],links['millennium'],links['yokogawa']]:
                    self.assertNotIn(token,text)
                self.assertIn('我方他方',text)

    def test_temporary_session(self):
        cache=Session()
        now=datetime.now(timezone.utc)
        end=now+timedelta(seconds=30)
        with self.assertRaises(PermissionError):
            cache.update('unverified','x','private',now,end)
        with patch.dict(GRANTS,{'test':Grant('test','fixture',True,True,60)}):
            with self.assertRaises(ValueError):
                cache.update('test','x','private',now,end+timedelta(minutes=5))
            cache.update('test','x','TEMP_SENTINEL',now,end)
            self.assertNotIn('TEMP_SENTINEL',json.dumps(catalog()))
            cache.update('test','x','updated',now,end)
            self.assertEqual(cache.read('test','x'),'updated')
            with patch('temporary_data.datetime') as clock:
                clock.now.return_value=end
                self.assertIsNone(cache.read('test','x'))
            cache.update('test','y','private',now,end)
            cache.revoke('test')
            self.assertIsNone(cache.read('test','y'))

    def test_independent_purposes_and_eligibility(self):
        policy=publication.load('publication.json')
        value={'paper':'test'}
        policy['decisions']['example']=dict(terms='index',state='approved',
                                          sha256=publication.fingerprint(value))
        terms=policy['terms']['index']
        terms.update(display=True,bulk=False)
        self.assertTrue(publication.permit(policy,'example',value))
        self.assertIsNone(publication.permit(policy,'example',value,True))
        terms.update(display=False,bulk=True)
        self.assertIsNone(publication.permit(policy,'example',value))
        self.assertTrue(publication.permit(policy,'example',value,True))
        terms.update(display=True)
        for field,invalid in [('permanent',False),('link',False),('eligibility','unknown'),
                              ('license',''),('terms_version',''),('acquisition','api')]:
            with patch.dict(terms,{field:invalid}):
                self.assertIsNone(publication.permit(policy,'example',value))

    def test_core_columns_and_withdrawn_sources(self):
        load=publication.load
        records=load('permanent/records.json')
        refs=load('references/records.json')
        policy=load('publication.json')
        mb=next(k for k in records if k.startswith('mb:'))
        records[mb]['fields'].update(tags='SUPPLEMENTARY',rating='SCORE',cover='IMAGE')
        policy['decisions'][mb]['sha256']=publication.fingerprint([records[mb],refs[mb]])
        policy['withdrawn']=['gig-pm-19791124','agp141','trk-0001','ent-0002']
        def changed(name):
            return {'publication.json':policy,'permanent/records.json':records}.get(name) or load(name)
        with patch('publication.load',side_effect=changed):
            for bulk in (True,False):
                d=catalog(bulk=bulk)
                self.assertEqual(d['provenance'][mb]['license_url'],
                                 'https://creativecommons.org/publicdomain/zero/1.0/')
                raw=json.dumps(d)
                for forbidden in ('SUPPLEMENTARY','SCORE','IMAGE','agp141','gig-pm-19791124',
                                  'DTC2Y0FCDko','trk-0001','ent-0002'):
                    self.assertNotIn(forbidden,raw)

    def test_portable_bundle(self):
        from publish import bundle
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/'site'
            bundle(dest)
            with self.assertRaises(FileExistsError):
                bundle(dest)
            self.assertEqual({p.name for p in dest.iterdir()},{'catalogue.json','index.html','pages'})
            display=(dest/'index.html').read_text()
            bulk=(dest/'catalogue.json').read_text()
            for token in ['youtu.be/U5s40-A6gxQ','gig-pm-19791124','archive.org/details/agp141']:
                self.assertIn(token,display)
                self.assertNotIn(token,bulk)
            self.assertNotIn('ytmusicapi',display)
            self.assertNotIn('<iframe',display)
