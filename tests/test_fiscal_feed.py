import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from fiscal_feed import discover

class DiscoveryTest(unittest.TestCase):
    def test_newest_mki_and_untrusted_link(self):
        html = '''<a href="https://d1jmc0u14z2tmp.cloudfront.net/uploads/ae_state_accounts/MKI-SEP-2026-06afd8d7a805fc2-00528181.pdf">Monthly Key Indicator</a>
        <a href="/ae/tamil-nadu/en/state-accounts-report?defuat_account_report_type=360">Monthly Key Indicators</a>'''
        result = discover(html)
        self.assertEqual((result['year'], result['month']), (2026, 'September'))
        self.assertIn('MKI-SEP-2026', result['url'])
    def test_rejects_untrusted_host(self):
        with self.assertRaises(ValueError):
            discover('<a href="https://evil.example/MKI-OCT-2026.pdf">Monthly Key Indicator</a>')
    def test_no_match(self):
        with self.assertRaises(ValueError): discover('<p>Nothing available</p>')
