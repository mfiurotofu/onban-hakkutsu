import json
import tempfile
import unittest
from pathlib import Path

from features import pages, write_pages


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.item = dict(id='r', title='架空盤', label='架空社', number='TEST-1',
                         feature=dict(id='f', title='特集', text='二組を辿る', edited='2026-01-01'),
                         sources=[dict(id='d', provider='資料室', title='表示限定資料', url='https://example.org/d',
                                       checked='2026-01-01', location='名義欄', access='公開',
                                       use='display', artists={'a':'名義甲','b':'名義乙'})])

    def test_round_trip(self):
        book = pages([self.item])
        def links(key):
            return [target for group in book[key]['links'].values() for target in group]
        self.assertIn('document:d', links('edition:r'))
        self.assertIn('edition:r', links('document:d'))
        for key in ['credit:a','credit:b']:
            self.assertIn(key, links('edition:r'))
            self.assertEqual(links(key), ['edition:r'])
        with tempfile.TemporaryDirectory() as tmp:
            write_pages(book, Path(tmp))
            for key in book:
                html = (Path(tmp)/(key.replace(':','-')+'.html')).read_text()
                for target in links(key):
                    self.assertIn('href="'+target.replace(':','-')+'.html"', html)
                self.assertNotIn('<script', html)

    def test_permissions(self):
        source = self.item['sources'][0]
        self.item['sources'] += [
            dict(source,id='public',use='bulk',title='配布可',artists={'b':'名義乙'}),
            dict(source,id='old',title='期限切れ',expires='2000-01-01'),
            dict(source,id='hidden',title='非公開',use='private')]
        for bulk in (False,True):
            data = json.dumps(pages([self.item],bulk),ensure_ascii=False)
            self.assertIn('配布可', data)
            self.assertNotIn('期限切れ', data)
            self.assertNotIn('非公開', data)
            self.assertEqual('名義甲' in data, not bulk)
            self.assertEqual('表示限定資料' in data, not bulk)
        source['use']='withdrawn'
        self.assertNotIn('credit:a', pages([self.item]))
        self.item['sources'][1]['use']='withdrawn'
        self.assertEqual(pages([self.item]), {})

    def test_outputs(self):
        from unittest.mock import patch
        from build import build
        from export_catalog import export

        source = self.item['sources'][0]
        self.item['sources'] += [
            dict(source, id='bulk', title='BULK_MARK', use='bulk', artists={'a':'名義甲'}),
            dict(source, id='old', title='EXPIRED_MARK', expires='2001-02-03'),
            dict(source, id='hidden', title='PRIVATE_MARK', use='private')]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            html, data = folder/'app.html', folder/'catalogue.json'
            with patch('build.pages', side_effect=lambda bulk: pages([self.item], bulk)):
                build(html)
                export(data)
            write_pages(pages([self.item]), folder/'static')
            site = ''.join(p.read_text() for p in (folder/'static').glob('*.html'))
            for output in [html.read_text(), site, data.read_text()]:
                self.assertIn('BULK_MARK', output)
                self.assertNotIn('EXPIRED_MARK', output)
                self.assertNotIn('PRIVATE_MARK', output)
            self.assertIn('表示限定資料', site)
            self.assertIn('表示限定資料', html.read_text())
            self.assertNotIn('表示限定資料', data.read_text())
            self.assertNotIn('名義乙', data.read_text())

    def test_invalid_ids(self):
        for slug in ('../unsafe', '', 'r.html'):
            with self.assertRaises(ValueError):
                pages([dict(self.item,id=slug)])
        with self.assertRaises(ValueError):
            pages([self.item, self.item])
