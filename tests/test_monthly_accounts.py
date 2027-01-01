import copy, html, json, re, shutil, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import monthly_accounts as ma



class MonthlyData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(ma.OUT.read_text())

    def bad(self, change):
        d = copy.deepcopy(self.d)
        change(d)
        return ma.check(d, quiet=True)[0]

    def test_clean(self):
        self.assertEqual(ma.check(self.d, quiet=True)[0], [])

    def test_changed_figure_is_caught(self):
        for key in ('tax', 'nonTax', 'grants', 'revenueSpending', 'capitalSpending', 'loansGiven', 'borrowings', 'totalReceipts'):
            def f(d, key=key):
                d['series'][key]['2019']['v'][7] += 1
            self.assertTrue(self.bad(f), key)

    def test_missing_month_is_caught(self):
        def f(d):
            d['series']['interest']['2013']['v'][4] = None
        self.assertTrue(self.bad(f))

    def test_figure_without_page_is_caught(self):
        def f(d):
            d['series']['interest']['2013']['cite'][4] = None
        self.assertTrue(self.bad(f))

    def test_lost_revision_is_caught(self):
        self.assertTrue(self.d['revisions'])
        self.assertTrue(self.bad(lambda d: d['revisions'].clear()))

    def test_excuse_covers_only_its_own_gap(self):
        def f(d):
            d['series']['totalReceipts']['2024']['v'][9] += 5
        self.assertTrue(self.bad(f))

    def test_agrees_with_the_state_accounts_dataset(self):
        f = json.loads((ROOT / 'dist' / 'data' / 'finance.json').read_text())
        m = {x['id']: x for x in f['metrics']}
        for mid, key in (('revenueReceipts', 'revenueReceipts'), ('revenueExpenditure', 'revenueSpending'), ('capitalExpenditure', 'capitalSpending'), ('interest', 'interest'), ('revenueBalance', 'revenueBalance')):
            self.assertAlmostEqual(m[mid]['prior'], ma.line(self.d, key, 2025)[7], delta=.05, msg=mid)
            self.assertAlmostEqual(m[mid]['actual'], ma.line(self.d, key, 2026)[7], delta=.05, msg=mid)

    def test_backtest_sees_only_what_was_known(self):
        """Changing later months of the test year must change the answer it is marked against, never the guess."""
        def guess(d):
            r = next(x for x in ma.backtest(d, 'revenueReceipts', 7) if x['fy'] == 2022)
            return round((1 + r['M'] / 100) * r['end'], 0)
        d = copy.deepcopy(self.d)
        for i in range(8, 13):
            d['series']['tax']['2022']['v'][i] *= 1.0005
        for y in ('2023', '2024', '2025'):
            d['series']['tax'][y]['v'] = [v and v * 2 for v in d['series']['tax'][y]['v']]
        self.assertAlmostEqual(guess(self.d), guess(d), delta=30)

    def test_total_not_on_the_printed_summary_is_caught(self):
        def f(d):
            d['summary']['revenueBalance'][-1] = None
        self.assertTrue(self.bad(f))

    def test_newest_headline_is_printed_in_the_report(self):
        self.assertEqual(ma.block(self.d)['latest']['pages'], {k: v[-1] for k, v in self.d['summary'].items()})
        self.assertTrue(all(ma.block(self.d)['latest']['pages'].values()))

    def test_backtest_undoes_later_corrections(self):
        r = next(r for r in self.d['revisions'] if r['steps'][0][1] != r['steps'][-1][1])
        n, v, _ = r['steps'][0]
        rep = self.d['reports'][n]
        self.assertEqual(ma.as_known(self.d, (rep['fy'], rep['at']))['series'][r['key']][str(r['fy'])]['v'][r['at']], v)
        self.assertNotEqual(self.d['series'][r['key']][str(r['fy'])]['v'][r['at']], v)

    def test_no_method_passes_and_none_is_projected(self):
        rows, passes = ma.tests(self.d)
        self.assertEqual(passes, [])
        self.assertTrue(all(r['all']['years'] >= 10 and r['without2020']['years'] >= 10 for r in rows))
        b = ma.block(self.d)
        self.assertFalse(b['projectionPublished'])
        last = b['latest']
        for l in b['lines']:
            self.assertTrue(all(v is None for v in l['values'][str(last['fy'])][last['at'] + 1:]), l['key'])

    def test_audited_figures_are_kept_apart(self):
        a = ma.audited(self.d)
        self.assertTrue(any(abs(r['monthly'] - r['audited']) > 1 for r in a))
        self.assertTrue(all(abs(r['monthly'] / r['audited'] - 1) < .03 for r in a))


@unittest.skipUnless(shutil.which('node') and (ROOT / 'dist' / 'index.html').is_file(), 'needs node and a built dist/index.html')
class MonthlyPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(['node', str(ROOT / 'scripts' / 'prerender.cjs')], input='["moneymap/monthly", "finances", "decide"]', capture_output=True, text=True, cwd=ROOT, check=True)
        cls.pages = {k: v['html'] for k, v in json.loads(r.stdout).items()}
        cls.html = cls.pages['moneymap/monthly']
        cls.d = json.loads(ma.OUT.read_text())
        cls.b = ma.block(cls.d)

    def rows(self, heading):
        part = self.html.split(heading, 1)[1].split('</table>', 1)[0]
        plain = lambda c: html.unescape(re.sub(r'<[^>]+>', '', c)).strip()
        return [[plain(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)] for r in re.findall(r'<tr>(.*?)</tr>', part, re.S)[1:]]

    def test_every_year_is_shown_as_it_is_held(self):
        num = lambda t: float(t.replace(',', '').replace('\u2212', '-'))
        rows, at = self.rows('Every year at the same point'), self.b['latest']['at']
        self.assertEqual(len(rows), len(self.b['years']))
        for r in rows:
            fy = int(r[0][:4])
            for cell, key in zip(r[1:4], ('revenueReceipts', 'revenueSpending', 'revenueBalance')):
                self.assertAlmostEqual(num(cell), ma.line(self.d, key, fy)[at], delta=.51)
            if fy == self.b['latest']['fy']:
                self.assertEqual(r[4], 'Not over')
            else:
                self.assertAlmostEqual(num(r[4]), ma.line(self.d, 'revenueBalance', fy)[12], delta=.51)

    def test_this_year_stops_at_the_last_report(self):
        for svg in re.findall(r'<svg.*?</svg>', self.html, re.S):
            now = re.search(r'class="s1"[^>]* d="([^"]+)"', svg)[1]
            self.assertEqual(now.count('M') + now.count('L'), self.b['latest']['at'] + 1)

    def test_says_there_is_no_forecast(self):
        self.assertIn('no forecast is shown', self.html)
        self.assertIn('provisional', self.html)
        self.assertNotIn('href="#test', self.html)  # the router would turn it into a page that does not exist

    def test_older_pages_point_to_the_newer_accounts(self):
        for p in ('finances', 'decide'):
            self.assertIn('moneymap/monthly', self.pages[p])


if __name__ == '__main__':
    unittest.main()
