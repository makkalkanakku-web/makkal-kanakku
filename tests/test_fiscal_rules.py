import copy, json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import fiscal_rules as F


class FiscalRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(F.OUT.read_text())

    def test_reconciles(self):
        problems, rep = F.check(self.doc, quiet=True)
        self.assertEqual(problems, [])
        self.assertEqual(len(rep['accountsYears']), 9)

    def test_values_as_printed(self):   # SFAR 2024-25 Table 1.31, PDF page 67
        t = self.doc['table131']
        self.assertEqual(t['fiscalDeficitPct']['2024-25'], 3.25)
        self.assertEqual(t['liabilitiesPct']['2024-25'], 27.38)
        self.assertEqual(t['revenueDeficit']['2024-25'], 45840)
        self.assertEqual(self.doc['gsdp']['values']['2024-25'], 3118590)

    def test_tamper_ratio_caught(self):
        d = copy.deepcopy(self.doc)
        d['table131']['fiscalDeficitPct']['2018-19'] = 2.5
        self.assertTrue(F.check(d, quiet=True)[0])

    def test_tamper_revenue_deficit_caught_by_accounts(self):
        d = copy.deepcopy(self.doc)
        d['table131']['revenueDeficit']['2020-21'] += 50
        self.assertTrue(F.check(d, quiet=True)[0])

    def test_comparison_is_the_cags(self):
        b = F.block(self.doc)
        self.assertIn('CAG', b['meaning'])
        self.assertEqual(sum(r['aboveFdCeiling'] for r in b['rows']), 7)   # 2016-17 and 2019-20 to 2024-25
        self.assertEqual([r['fy'] for r in b['rows'] if not r['withinDebtTarget']], ['2020-21', '2021-22'])   # 28.67 v 25.20; 28.77 v 28.70


if __name__ == '__main__':
    unittest.main()
