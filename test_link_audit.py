import unittest
from link_audit import state, allowed
class LinkAuditTests(unittest.TestCase):
    def test_http_observations(self):
        self.assertEqual(state(404),'missing')
        self.assertEqual(state(429),'restricted')
        self.assertEqual(state(302),'redirect')
        self.assertEqual(state(405),'unknown')
    def test_allowlist(self):
        self.assertTrue(allowed('https://archive.org/details/a'))
        self.assertFalse(allowed('https://archive.org.evil.example/a'))
        self.assertFalse(allowed('https://archive.org@127.0.0.1/a'))
