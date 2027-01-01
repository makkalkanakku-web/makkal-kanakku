import copy, json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import audit_followup as A


class AuditFollowup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(A.OUT.read_text())

    def broken(self, change):
        d = copy.deepcopy(self.doc)
        change(d)
        return A.check(d, quiet=True)[0]

    def test_reconciles(self):
        self.assertEqual(A.check(self.doc, quiet=True)[0], [])

    def test_months_equal_appropriation_accounts(self):
        self.assertAlmostEqual(sum(self.doc['timing']['months'].values()), 437489.16, places=2)
        self.assertTrue(self.broken(lambda d: d['timing']['months'].update(Jul=27398.04)))

    def test_changed_or_missing_rows_are_caught(self):
        self.assertTrue(self.broken(lambda d: d['utilisation']['rows'].pop(3)))
        self.assertTrue(self.broken(lambda d: d['arrears']['rows'][3].update(amount=24398.10)))
        self.assertTrue(self.broken(lambda d: d['projects']['byDepartment'][0].update(n=30)))
        self.assertTrue(self.broken(lambda d: d['offBudget']['rows'][2].update(repaid=0)))
        self.assertTrue(self.broken(lambda d: d['guarantees']['yearEnd'].update({'2018-19': 43161.0})))

    def test_excluded_loans_explain_every_liability_gap(self):
        self.assertTrue(self.broken(lambda d: d['backToBack']['values'].update({'2021-22': 8095})))

    def test_misprint_in_the_older_edition_is_kept_and_named(self):
        self.assertEqual(self.doc['previousEdition']['fiscalDeficitPct']['2022-23'], 3.46)
        self.assertEqual(self.doc['previousEdition']['misprint']['chart'], 3.42)

    def test_all_three_statements_on_the_deficit_are_carried(self):
        s = self.doc['targetSaid']
        self.assertIn('exceeded the three per cent', s['above']['text'])
        self.assertIn('within the targets fixed', s['within']['text'])
        self.assertIn('unable to contain', s['estimates']['text'])

    def test_restated_guarantee_openings_have_reasons(self):
        g = self.doc['guarantees']
        self.assertEqual(sorted(g['why']), ['2017-18', '2019-20', '2020-21', '2021-22'])
        self.assertIn('394.71', g['why']['2017-18'])
        self.assertTrue(self.broken(lambda d: d['guarantees']['yearStart'].update({'2021-22': 65659.0})))

    def test_scheme_names_come_from_the_page(self):
        self.assertEqual([r['scheme'] for r in self.doc['announced']], ['Kalaignarin Kanavu Illam', 'Chief Minister Thayumanavar Scheme'])
        self.assertNotIn('27,922', json.dumps(self.doc['announced']))

    def test_fairness_notes_present(self):
        b = A.block(self.doc)
        self.assertIn('not findings of wrongdoing', b['meaning'])
        self.assertIn('October 2025', b['utilisation']['later']['text'])
        self.assertIn('collectable arrears', b['arrears']['reply']['text'])


if __name__ == '__main__':
    unittest.main()
