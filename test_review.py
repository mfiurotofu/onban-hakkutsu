import csv
import tempfile
import unittest
from pathlib import Path
from review import load_proposals, build

class ReviewTests(unittest.TestCase):
    def test_missing_and_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / '.ext-cache/proposals.csv'
            path.parent.mkdir()
            path.write_text('source,subject_kind,subject_id,external_id,display_name\nwikidata,entity,a,Q1,one\nwikidata,entity,a,Q1,two\n', encoding='utf8')
            result = load_proposals(root)
            self.assertEqual(len(result['items']), 1)
            self.assertEqual(len(result['missing']), 6)
            self.assertEqual(result['items'][0]['fields']['display_name'], 'two')
    def test_script_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / '.filter-cache/classification.csv'
            path.parent.mkdir()
            path.write_text('video_id,title\nx,</script><script>alert(1)</script>\n', encoding='utf8')
            output = build(root)
            self.assertIn(r'\u003c/script>', output.read_text(encoding='utf8'))
            self.assertFalse((root / 'data/v1').exists())
