import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import budget_books as BB  # noqa: E402
import money_map as MM  # noqa: E402

D = ROOT / 'data' / 'budget' / '2025-26'
load = lambda n: json.loads((D / n).read_text())
ACCUSING = re.compile(r'fraud|corrupt|scam|misappropriat|suspicious|loot|stolen|embezzl|illegal', re.I)


class Units(unittest.TestCase):
    def test_thousands_use_indian_grouping(self):
        self.assertAlmostEqual(BB.thousands('13,982,28,50'), 13982.285)
        self.assertEqual(BB.thousands('...'), 0)

    def test_lakhs(self):
        self.assertAlmostEqual(BB.lakhs('8106.37'), 81.0637)
        self.assertEqual(BB.lakhs('...'), 0)


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.r, self.d = load('receipts.json')['heads'], load('demands.json')['demands']
        self.t, self.b = load('totals.json')['totals'], load('borrowing.json')['lines']

    def test_loaded_books_add_up_to_printed_totals(self):
        bad, notes = BB.reconcile(self.r, self.d, self.t, borrowing=self.b)
        self.assertEqual(bad, [])
        self.assertEqual(len(notes), 3)

    def test_a_changed_receipt_is_caught(self):
        r = copy.deepcopy(self.r)
        r[0]['be_2025_26'] += 5
        self.assertTrue(BB.reconcile(r, self.d, self.t, borrowing=self.b)[0])

    def test_a_changed_demand_head_is_caught(self):
        d = copy.deepcopy(self.d)
        d[3]['heads'][0]['re_2024_25'] += 5
        self.assertTrue(BB.reconcile(self.r, d, self.t, borrowing=self.b)[0])

    def test_every_line_has_a_page_and_every_source_a_hash(self):
        for h in self.r:
            self.assertGreater(h['page'], 0)
        for d in self.d:
            self.assertGreater(d['page'], 0)
            for h in d['heads']:
                self.assertGreater(h['page'], 0)
                self.assertTrue(h['name'])
        for s in load('sources.json'):
            self.assertRegex(s['sha256'], r'^[0-9a-f]{64}$')
            self.assertTrue(s['url'].startswith('https://'))

    def test_other_expenditure_never_exceeds_the_demand(self):
        for d in self.d:
            for c in BB.COLS:
                self.assertLessEqual(d.get('other800', {}).get(c, 0), d['gross'][c] + 0.01, d['name'])


class MoneyMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = MM.compile_budget()

    def test_three_coverage_measures_are_kept_apart(self):
        c = self.b['coverage']
        self.assertEqual([a['pct'] for a in c['accounting']], [100.0, 100.0, 100.0])
        self.assertTrue(all(a['denominator'] for a in c['accounting']))
        self.assertTrue(0 < c['purpose']['pct'] < 100)
        self.assertAlmostEqual(c['purpose']['named'] + c['purpose']['other'], c['purpose']['denominator'], places=1)
        self.assertTrue(all(x['pct'] == 0 for x in c['finalUse']))
        self.assertNotIn('overall', c)

    def test_receipt_groups_add_up(self):
        t = self.b['totals']
        for g in ('stateTaxes', 'unionTaxes', 'nonTax', 'grants'):
            got = sum(h['be_2025_26'] for h in self.b['receipts'] if h['groupId'] == g)
            # Head 0045 mixes a Rs 0.09 crore state levy with the Union share, so head-level groups are within Rs 0.1 crore.
            self.assertAlmostEqual(got, t[g]['be_2025_26'], delta=0.1, msg=g)

    def test_channel_file_holds_no_typed_amounts(self):
        raw = json.loads((ROOT / 'data' / 'coverage' / 'channels.json').read_text())
        for c in raw['channels']:
            self.assertNotIn('amount', c)
            self.assertIn(c['status'], raw['statuses'])
            self.assertIn(c['perimeter'], raw['perimeters'])
            if c['status'] != 'loaded':
                self.assertTrue(c.get('next'), c['id'])

    def test_amounts_appear_only_on_loaded_or_partly_loaded_channels(self):
        for c in self.b['map']['channels']:
            if 'amount' in c:
                self.assertIn(c['status'], ('loaded', 'partly'), c['id'])
            if c['perimeter'] != 'state-accounts':
                self.assertNotIn('amount', c, c['id'])

    def test_checks_are_typed_cited_and_never_accusing(self):
        self.assertTrue(self.b['checks'])
        for f in self.b['checks']:
            self.assertIn(f['flagType'], ('ledger-check', 'statistical-outlier'))
            self.assertEqual(f['auditStatus'], 'not an audit finding')
            self.assertTrue(f['threshold'] and f['disclaimer'] and f['ruleVersion'])
            self.assertGreater(f['page'], 0)
            self.assertIn(f['source'], self.b['sources'])
            self.assertIsNone(ACCUSING.search(f['observedFact']), f['observedFact'])
            self.assertNotIn('%)', f['observedFact'].split('(')[-1] if '4204' in f['observedFact'] else '')

    def test_check_arithmetic_matches_the_cited_numbers(self):
        f = next(x for x in self.b['checks'] if x['rule'] == 'estimate-missed-then-raised' and x['subject']['code'] == '0853')
        n = f['numbers']
        self.assertLess(n['re_2024_25'], 0.9 * n['be_2024_25'])
        self.assertGreaterEqual(n['be_2025_26'], n['be_2024_25'])

    def test_no_forecast_is_published(self):
        self.assertFalse(any('forecast' in k.lower() for k in self.b))


if __name__ == '__main__':
    unittest.main()
