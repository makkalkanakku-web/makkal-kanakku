"""Audited Finance Accounts: the reader, the reconciliations and the history block. Runs on committed JSON; no PDFs needed."""
import copy, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import finance_accounts as fa
import accounts_history
import money_map


def shifted(text):
    return bytes(ord(c) - 29 for c in text)


class Reader(unittest.TestCase):
    def test_amounts(self):
        self.assertEqual(fa.val('12,34,567.89'), 1234567.89)
        self.assertEqual(fa.val('(-)8.15'), -8.15)
        self.assertEqual(fa.val('- 8.15'), -8.15)
        self.assertEqual(fa.val('..'), 0.0)
        self.assertEqual(fa.val(',,'), 0.0)
        self.assertEqual(fa.val('2,85.73.69'), 28573.69)   # the 2017-18 book's stray full stop

    def test_shifted_text_is_decoded(self):
        raw = shifted('Total : 0005') + b'      ' + shifted('15,33,092.00') + b'   ' + shifted('13,98,228.50')
        self.assertTrue(fa.is_shifted(raw))
        self.assertEqual(fa.unshift(raw, True).decode(), 'Total : 0005      15,33,092.00   13,98,228.50')

    def test_readable_text_is_left_alone(self):
        raw = b'Total : 0029   Land Revenue      1,77,98.54   1,52,30.26   (+)25,68.28'
        self.assertFalse(fa.is_shifted(raw))
        self.assertEqual(fa.unshift(raw, False), raw)

    def test_whole_row_is_read_by_position(self):
        got = fa.pick([['6,380.86', '2.37', '6,459.15', '6,615.84', '(-)2.37']], [], 5, 2, 3)
        self.assertEqual(got[:2], (6459.15, 6615.84))

    def test_clipped_row_is_recovered_only_when_the_change_column_singles_out_one_pair(self):
        rows = [['37,01,077.99', '6,87,348.72', '39,52,991.65', '3,55,24,', '(+)6.81']]
        c, p, flags = fa.pick(rows, [], 6, 3, 0)
        self.assertEqual((c, p), (3952991.65, 3701077.99))
        self.assertIn('recovered-from-change-column', flags)
        self.assertIsNone(fa.pick([['1.00', '2.00', '(+)55.00']], [], 6, 3, 0))

    def test_change_column_accepts_percent_or_rupee_difference(self):
        self.assertTrue(fa.change_ok(17798.54, 15230.26, 2568.28))
        self.assertTrue(fa.change_ok(1533092.00, 1398228.50, 9.65))
        self.assertFalse(fa.change_ok(1533092.00, 1398228.50, 19.65))


class Reconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(fa.OUT.read_text())

    def test_every_printed_total_matches(self):
        problems, rep = fa.check(self.doc, quiet=True)
        self.assertEqual(problems, [])
        self.assertEqual(len(rep['grandTotals']), len(self.doc['books']) * 3 * 2)
        self.assertTrue(all(g['ok'] for g in rep['grandTotals']))
        self.assertEqual(rep['unreadable'], [])

    def test_books_agree_with_each_other(self):
        _, rep = fa.check(self.doc, quiet=True)
        self.assertEqual(rep['crossBook'], [])

    def test_2023_24_receipts_equal_the_budget_book(self):
        _, rep = fa.check(self.doc, quiet=True)
        self.assertEqual(rep['budgetBook']['receipts2023_24']['different'], [])
        self.assertGreaterEqual(rep['budgetBook']['receipts2023_24']['headsCompared'], 67)

    def test_a_changed_figure_is_caught(self):
        doc = copy.deepcopy(self.doc)
        doc['books'][-1]['receipts']['heads']['0006']['cur'] += 1
        problems, _ = fa.check(doc, quiet=True)
        self.assertTrue(any('receipts' in p for p in problems))

    def test_a_restated_figure_is_reported(self):
        doc = copy.deepcopy(self.doc)
        doc['books'][-2]['revenueExpenditure']['heads']['2202']['prev'] += 5
        _, rep = fa.check(doc, quiet=True)
        self.assertTrue(any(d['code'] == '2202' for d in rep['crossBook']))

    def test_sources_carry_url_and_hash(self):
        for b in self.doc['books']:
            self.assertTrue(b['url'].startswith('https://cag.gov.in/'))
            self.assertRegex(b['sha256'], r'^[0-9a-f]{64}$')


class History(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = money_map.compile_budget()
        cls.h = cls.b['history']

    def test_years_are_contiguous_and_nothing_is_filled_in(self):
        ys = self.h['years']
        self.assertEqual(ys, [f'{y}-{str(y + 1)[2:]}' for y in range(int(ys[0][:4]), int(ys[0][:4]) + len(ys))])
        doc = json.loads(fa.OUT.read_text())
        raw = {(b['fy'], k, c, col) for b in doc['books'] for k in fa.STATEMENTS for c, h in b[k]['heads'].items() for col in ('cur', 'prev') if col in h}
        books = {b['source']: b for b in doc['books']}
        for key, heads in self.h['heads'].items():
            for head in heads:
                for fy, v in head['values'].items():
                    book = books[self.h['books'][head['cite'][fy][0]]]
                    col = 'cur' if book['fy'] == fy else 'prev'
                    self.assertIn((book['fy'], key, head['code'], col), raw)
                    self.assertEqual(book[key]['heads'][head['code']][col], v)   # exactly the figure read, never a derived one

    def test_2023_24_is_read_from_the_next_book(self):
        t = self.h['totals'][0]
        self.assertEqual(self.h['books'][t['cite']['2023-24'][0]], 'cag-tn-finance-accounts-2024-25')

    def test_totals_are_the_printed_ones(self):
        doc = json.loads(fa.OUT.read_text())
        last = doc['books'][-1]
        for t in self.h['totals']:
            self.assertEqual(t['values'][last['fy']], last[t['key']]['printedTotal']['cur'])

    def test_estimate_gaps_are_arithmetic_on_cited_figures(self):
        for r in self.h['estimates2024_25']['totals'] + self.h['estimates2024_25']['receipts']:
            if r['be']:
                self.assertAlmostEqual(r['actualVsBudgetPct'], round(100 * (r['actual'] - r['be']) / abs(r['be']), 1))

    def test_no_head_is_dropped_from_the_estimate_comparison(self):
        e = self.h['estimates2024_25']
        rows = sum(r['actual'] for r in e['receipts']) + sum(u.get('actual', 0) for u in e['unmatched'] if u['statement'] == 'receipts')
        self.assertAlmostEqual(rows, e['totals'][0]['actual'], delta=0.05)   # every audited rupee of revenue is in a row or listed as unmatched
        for u in e['unmatched']:
            self.assertLess(abs(u.get('actual', 0)) + abs(u.get('be', 0)) + abs(u.get('re', 0)), 5, u)   # a large one-sided head needs a mapping first

    def test_a_head_the_cag_split_is_compared_like_for_like(self):
        e = self.h['estimates2024_25']
        mining = next(r for r in e['receipts'] if r['code'] == '0853')
        self.assertEqual(set(mining['actualParts']), {'0853', '0803'})
        self.assertAlmostEqual(mining['actual'], sum(mining['actualParts'].values()), places=4)
        self.assertIn('0803', mining['note'])
        for c in self.b['checks']:
            if c['subject'].get('code') == '0853' and c['rule'].startswith(('estimate-far', 'estimate-above')):
                self.assertIn('0803', c['observedFact'])

    def test_cag_footnotes_travel_with_the_check(self):
        c = next(c for c in self.b['checks'] if c['rule'] == 'estimate-far-from-actual' and c['subject']['code'] == '0049')
        self.assertIn('CAG footnote', c['observedFact'])

    def test_no_projection_is_published(self):
        self.assertFalse(self.h['backtest']['projectionPublished'])
        ys = set(self.h['years'])
        def walk(o, path=''):
            if isinstance(o, dict):
                for k, v in o.items():
                    self.assertNotIn('forecast', k.lower(), path)
                    self.assertNotIn('projected', k.lower(), path)
                    walk(v, path + '/' + k)
            elif isinstance(o, list):
                for v in o:
                    walk(v, path)
        walk(self.h)
        for t in self.h['totals']:
            self.assertTrue(set(t['values']) <= ys)
        for t in self.h['backtest']['totals']:
            self.assertTrue({r['fy'] for r in t['tests']} <= ys)   # every tested year has an audited actual

    def test_backtest_uses_only_earlier_years(self):
        t = self.h['totals'][0]['values']
        ys = sorted(t)
        first = self.h['backtest']['totals'][0]['tests'][0]
        self.assertEqual(first['fy'], ys[accounts_history.MIN_TRAIN])
        naive = t[ys[accounts_history.MIN_TRAIN - 1]]
        self.assertAlmostEqual(first['errorPct']['same-as-last-year'], round(100 * (naive - first['actual']) / first['actual'], 1))

    def test_audited_checks_are_typed_cited_and_do_not_accuse(self):
        aud = [c for c in self.b['checks'] if c['rule'].startswith('estimate-far') or c['rule'].startswith('estimate-above')]
        self.assertTrue(aud)
        for c in aud:
            self.assertEqual(c['flagType'], 'ledger-check')
            self.assertEqual(c['auditStatus'], 'not an audit finding')
            self.assertIn(c['source'], self.b['sources'])
            self.assertTrue(c['source'].startswith('cag-tn-finance-accounts'))
            self.assertIsInstance(c['page'], int)
            self.assertIn('not a finding', c['disclaimer'])
            for word in ('fraud', 'corrupt', 'scam', 'misuse', 'wrongdoing', 'mistake', 'failed'):
                self.assertNotIn(word, c['observedFact'].lower())


if __name__ == '__main__':
    unittest.main()
