"""Debt, guarantees and reserve funds read from the CAG Finance Accounts, Volume I. Runs on committed JSON; no PDFs needed."""
import copy, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import liabilities as lb
import money_map


class Reader(unittest.TestCase):
    def test_cells_and_amounts(self):
        self.assertEqual(lb.num('61,239.13*'), 61239.13)
        self.assertEqual(lb.num('48,258.23 %'), 48258.23)
        self.assertEqual(lb.num('18,29,42.19'), 182942.19)   # the 2017-18 book groups digits differently
        self.assertEqual(lb.num('..'), 0.0)
        self.assertEqual(lb.num(',,'), 0.0)
        cs = lb.cells('Total B. Other Liabilities   68,731.02#   1,27,844.56   1,20,878.06   75,697.51   + 6,966.50   10.95')
        self.assertEqual([lb.num(c) for c in cs if lb.CELL.match(c)][:4], [68731.02, 127844.56, 120878.06, 75697.51])

    def test_guarantee_row_is_read_in_column_order(self):
        page = '9. STATEMENT OF GUARANTEE GIVEN BY THE GOVERNMENT\n SECTOR WISE GUARANTEE\n  Total:   72,057.40   1,22,269.90   78,642.07   12,133.06   55,901.04   12,133.06   1,45,010.94   776.33   720.58\n'
        g = lb.statement9([page])
        self.assertEqual((g['opening'], g['additions'], g['deletions'], g['closing']), (122269.90, 78642.07, 55901.04, 145010.94))

    def test_a_page_printed_twice_is_read_once(self):
        self.assertEqual(lb.flat('contributed 903.93 crore.\ncontributed 903.93 crore.\nnext line'), 'contributed 903.93 crore. next line')


class Reconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(lb.OUT.read_text())

    def test_everything_balances(self):
        problems, rep = lb.check(self.doc, quiet=True)
        self.assertEqual(problems, [])
        self.assertEqual(rep['rowsChecked'], len(self.doc['books']) * len(lb.ROWS))
        self.assertTrue(all(x['key'] == 'guarantees' for x in rep['crossBook']))
        self.assertTrue(rep['againstStatements'] and all(x['ok'] for x in rep['againstStatements']))

    def test_restated_opening_balance_is_reported_not_hidden(self):
        _, rep = lb.check(self.doc, quiet=True)
        self.assertEqual(rep['bookPairsCompared'], 5)
        self.assertEqual({x['key'] for x in rep['crossBook']}, {'guarantees'})   # debt agrees in every pair; guarantee restatements are reported
        self.assertEqual([(x['fy'], x['key']) for x in rep['openingRestated']], [('2024-25', 'centralLoans')])
        self.assertGreaterEqual(rep['statement1Checked'], 7)

    def test_statement_1_and_statement_6_must_agree_on_the_closing_balance(self):
        doc = copy.deepcopy(self.doc)
        doc['books'][-1]['financialPosition']['internalDebt']['cur'] += 5
        self.assertTrue(any('Statement 1 prints' in p for p in lb.check(doc, quiet=True)[0]))

    def test_a_changed_balance_is_caught(self):
        doc = copy.deepcopy(self.doc)
        doc['books'][-1]['liabilities']['publicDebt']['closing'] += 1
        self.assertTrue(lb.check(doc, quiet=True)[0])

    def test_a_changed_stated_figure_is_caught(self):
        doc = copy.deepcopy(self.doc)
        doc['books'][-1]['stated']['interestPaid']['cur'] += 1
        self.assertTrue(any('Interest paid' in p for p in lb.check(doc, quiet=True)[0]))

    def test_sources_are_cag_addresses_with_hashes(self):
        for b in self.doc['books']:
            self.assertTrue(b['url'].startswith('https://cag.gov.in/uploads/state_accounts_report/'))
            self.assertNotIn('FA_', b['url'])   # the real file name on cag.gov.in, not the local copy's name
            self.assertRegex(b['sha256'], r'^[0-9a-f]{64}$')


class Position(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = money_map.compile_budget()
        cls.p = cls.b['position']
        cls.doc = json.loads(lb.OUT.read_text())

    def test_missing_year_ends_stay_empty(self):
        self.assertEqual(self.p['missingDates'], [])
        for s in self.p['series']:
            for d in self.p['missingDates']:
                self.assertNotIn(d, s['values'])

    def test_every_value_is_a_printed_balance(self):
        printed = set()
        for b in self.doc['books']:
            for r in list(b['liabilities'].values()) + [b['guarantees']]:
                printed |= {r['opening'], r['closing']}
        for s in self.p['series']:
            for d, v in s['values'].items():
                self.assertIn(v, printed)
                self.assertIn(self.p['books'][s['cite'][d][0]], self.b['sources'])

    def test_own_book_wins_over_the_next_books_opening_balance(self):
        s = next(x for x in self.p['series'] if x['key'] == 'publicDebt')
        self.assertEqual(s['basis']['2025-03-31'], 'closing balance')
        self.assertEqual(s['basis']['2024-03-31'], 'opening balance printed in the next book')
        self.assertEqual(s['values']['2023-03-31'], next(b for b in self.doc['books'] if b['fy'] == '2022-23')['liabilities']['publicDebt']['closing'])

    def test_guarantee_restatements_show_both_figures(self):
        g = next(x for x in self.p['series'] if x['key'] == 'guarantees')
        self.assertEqual(g['values']['2019-03-31'], 43661.08)
        self.assertEqual(g['nextBookOpening']['2019-03-31']['value'], 44163.39)

    def test_31_march_2024_shows_both_printed_figures(self):
        s = next(x for x in self.p['series'] if x['key'] == 'publicDebt')
        self.assertEqual(s['values']['2024-03-31'], 693026.0)
        self.assertEqual(s['asPrintedAtYearEnd']['2024-03-31']['value'], 703925.57)
        r = next(x for x in self.p['restated'] if x['date'] == '2024-03-31')
        self.assertEqual(r['difference'], round(703925.57 - 693026.0, 2))
        self.assertIn('Two figures are printed for 31 March 2024', self.p['notes'][1])

    def test_debt_other_liabilities_and_guarantees_are_never_added_together(self):
        L = self.p['latest']
        forbidden = round(L['total']['closing'] + L['guarantees']['closing'], 2)
        self.assertNotIn(f'{forbidden:,.2f}', json.dumps(self.p))
        self.assertNotIn(str(forbidden), json.dumps(self.p))

    def test_no_rule_is_tested_without_a_source_and_no_traffic_lights(self):
        text = json.dumps(self.p).lower()
        for word in ('"red"', '"amber"', '"green"', 'breach', 'violat', 'bankrupt', 'insolv', 'no money', 'cannot cope', 'unfunded.'):
            self.assertNotIn(word, text)
        rules = {r['rule']: r for r in self.p['rules']}
        self.assertEqual(rules['Fiscal deficit and debt limits']['status'], 'See the fiscal rules page')   # tested by the CAG in the SFAR, not by this site
        self.assertNotIn('per cent of gsdp', rules['Fiscal deficit and debt limits']['result'].lower())
        self.assertIn('within the limits prescribed', rules['Guarantee ceiling']['result'])
        for r in self.p['rules']:
            self.assertIsInstance(r['page'], int)

    def test_nil_disaster_fund_balance_carries_its_explanation(self):
        row = self.p['cushions']['rows'][0]
        self.assertEqual((row['paidIn'], row['paidOut'], row['closing']), (1260.0, 1260.0, 0.0))
        self.assertIn('does not say that relief went unfunded', self.p['cushions']['note'])
        self.assertNotIn('total', [k.lower() for k in self.p['cushions']])   # the pots are not added up

    def test_ratio_is_arithmetic_on_two_cited_figures(self):
        for r in self.p['debtAgainstRevenue']['rows']:
            self.assertEqual(r['times'], round(r['publicDebt'] / r['revenueReceipts'], 2))
        self.assertIn('not printed by the CAG', self.p['debtAgainstRevenue']['basis'])


if __name__ == '__main__':
    unittest.main()
