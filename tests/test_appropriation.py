import copy, json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import appropriation as A


class Appropriation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(A.OUT.read_text())

    def test_reconciles(self):
        problems, rep = A.check(self.doc, quiet=True)
        self.assertEqual(problems, [])
        self.assertEqual(rep['grants'], 55)

    def test_grand_total_as_printed(self):   # book page (xvi): grand total revenue grant 36,86,10,41,64 thousand
        self.assertAlmostEqual(self.doc['totals']['Grand Total']['grantAmt']['revenue'], 368610.4164, places=4)

    def test_tamper_spent_is_caught(self):
        d = copy.deepcopy(self.doc)
        d['grants'][41]['lines']['voted']['spent']['capital'] += 1
        self.assertTrue(A.check(d, quiet=True)[0])

    def test_tamper_missing_grant_is_caught(self):
        d = copy.deepcopy(self.doc)
        del d['grants'][10]
        self.assertTrue(A.check(d, quiet=True)[0])

    def test_cag_lists_read(self):
        st = self.doc['stated']
        self.assertEqual(len(st['persistentSaving']['grants']), 27)
        self.assertEqual(len(st['surrenderAboveSaving']['grants']), 16)

    def test_spending_without_authority_matches_printed_totals(self):
        w = self.doc['stated']['withoutAuthority']
        self.assertEqual(w['printedTotal'], {'unauthorised': 7.91, 'newService': 19.52})

    def test_debt_names_clean(self):
        self.assertEqual([a['name'] for a in self.doc['appropriations']], ['Debt charges (interest)', 'Public debt repayment'])

    def test_unspent_never_called_a_finding(self):
        b = A.block(self.doc)
        self.assertIn('not a finding', b['meaning'])


if __name__ == '__main__':
    unittest.main()
