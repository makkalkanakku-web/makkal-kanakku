"""The decision screen repeats figures that are gated elsewhere. These tests fail if it shows anything else."""
import copy
import html
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import audit_followup as A  # noqa: E402


def inr(v, d=0):
    """Indian digit grouping, as the page prints it."""
    whole, _, frac = f'{abs(v):.{d}f}'.partition('.')
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r'(?<=\d)(?=(\d\d)+$)', ',', head)
    return (head + ',' if head else '') + tail + ('.' + frac if frac else '')


@unittest.skipUnless(shutil.which('node') and (ROOT / 'dist' / 'index.html').is_file(), 'needs node and a built dist/index.html')
class DecisionScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(['node', str(ROOT / 'scripts' / 'prerender.cjs')], input='["decide"]', capture_output=True, text=True, cwd=ROOT, check=True)
        cls.html = json.loads(r.stdout)['decide']['html']
        cls.text = cls.plain(cls.html)
        cls.db = json.loads((ROOT / 'dist' / 'data' / 'release.json').read_text())
        cls.f = json.loads((ROOT / 'dist' / 'data' / 'finance.json').read_text())
        cls.b = json.loads((ROOT / 'dist' / 'data' / 'budget.json').read_text())
        cls.m = {x['id']: x for x in cls.f['metrics']}
        cls.a = cls.b['followup']

    @staticmethod
    def plain(h):
        return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h)))

    def part(self, cls):
        return [self.plain(x) for x in re.findall(rf'<li class="{cls}">(.*?)</li>', self.html, re.S)]

    def test_signals_carry_the_gated_figures(self):
        s = self.part('signal')
        self.assertEqual(len(s), 5)
        L = self.b['position']['latest']
        mon = json.loads((ROOT / 'dist' / 'data' / 'release.json').read_text())['monthly']
        line = {x['key']: x['values'] for x in mon['lines']}
        fy, at = mon['latest']['fy'], mon['latest']['at']
        for key, i in (('revenueBalance', 0), ('revenueReceipts', 0), ('interest', 1)):
            for y in (fy, fy - 1):
                self.assertIn('₹' + inr(line[key][str(y)][at]), s[i])
        self.assertIn('₹' + inr(L['publicDebt']['closing']), s[1])
        self.assertIn('₹' + inr(self.a['offBudget']['rows'][-1]['closing']), s[1])
        self.assertIn('₹' + inr(self.b['position']['cushions']['rows'][0]['paidIn']), s[2])
        self.assertIn(f'{self.a["projects"]["byYear"][-1]["n"]} projects', s[3])

    def test_complaints_show_no_numbers(self):
        self.assertIsNone(re.search(r'\d', self.part('signal')[4]))
        block = re.search(r'id="complaints">(.*?)</section>', self.html, re.S).group(1)
        self.assertIsNone(re.search(r'\d', self.plain(block)))
        self.assertNotIn('class="dots"', block)

    def test_slow_lines_follow_the_stated_rule(self):
        ids = ['ownTax', 'nonTax', 'unionTaxes', 'grants', 'revenueExpenditure', 'capitalExpenditure', 'loansDisbursed']
        now = self.db['monthly']['latest']
        rows = [{**self.m[i], **now['lines'][i]} for i in ids]
        want = sorted((m for m in rows if abs(m['actual'] / m['budget']) < (now['at'] + 1) / 24), key=lambda m: -m['budget'])
        got = self.part('ask')
        self.assertEqual(len(got), len(want))
        for g, m in zip(got, want):
            self.assertIn(m['label'], g)
            self.assertIn('₹' + inr(m['actual']), g)
            self.assertIn(f'{100 * m["actual"] / m["budget"]:.1f}%', g)

    def test_every_line_that_could_be_listed_has_its_text(self):
        src = (ROOT / 'src' / 'decide.js').read_text()
        ids = re.findall(r"'(\w+)'", re.search(r'SLOW_FROM=\[(.*?)\]', src).group(1))
        ask = re.search(r'lineAsk=\{(.*?)\};', src, re.S).group(1)
        for i in ids:
            self.assertRegex(ask, rf'\b{i}:\[')
            self.assertTrue(re.search(rf'\b{i}:`', src) or f'before.{i}=' in src, i)
        self.assertEqual(self.db['monthly']['latest']['at'], 7)  # the page says a third and two-thirds of the year in words

    def test_short_lines_do_not_say_more_than_the_source(self):
        self.assertIn('Ask Finance Department for the split by department', self.part('ask')[0])
        self.assertIn('Total liabilities, as the auditor counts them', self.text)
        self.assertIn('water supply and sanitation and Roads and bridges', self.text)
        self.assertIn('within a target of 3.26%', self.text)

    def test_old_files_are_ordered_and_drawn_dot_for_dot(self):
        rows = self.part('file')
        a = self.a
        want = sorted([a['arrears']['rows'][-1]['amount'], a['projects']['byYear'][-1]['spent'], a['utilisation']['rows'][-1]['amount'],
                       a['advances']['rows'][-1]['amount'], a['losses']['rows'][-1]['amount']], reverse=True)
        for r, v in zip(rows, want):
            self.assertIn('₹' + inr(v), r)
        self.assertEqual(len(rows), 7)
        for label, body in re.findall(r'class="dots" role="img" aria-label="(\d+) items[^>]*>(.*?)</div>', self.html, re.S):
            full = re.search(r'height:(\d+)px"></i>', body.split('width')[0])
            rest = re.search(r'width:(\d+)px', body)
            drawn = (int(full.group(1)) // 8 * 30 if full else 0) + (int(rest.group(1)) // 8 if rest else 0)
            self.assertEqual(drawn, int(label))

    def test_settled_items_are_said_beside_the_count(self):
        self.assertRegex(self.text, r'certificate for ₹800\scr of that came in October 2025')
        self.assertRegex(self.text, r'₹600\scr and ₹244\scr can be collected now')
        self.assertIn('three different statements', self.text)
        self.assertIn('before the present government took office', self.text)
        self.assertIn('No forecast is shown', self.text)

    def test_departments_match_their_grants(self):
        table = re.search(r'Before you meet a department.*?<tbody>(.*?)</tbody>', self.html, re.S).group(1)
        rows = {c[0]: c[1:] for c in ([self.plain(x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)] for r in re.findall(r'<tr>(.*?)</tr>', table, re.S))}
        grants = self.b['grants']['grants']
        top5 = sorted(grants, key=lambda g: -g['capital']['unspent'])[:5]
        for g in top5:
            self.assertIn(re.sub(r' Department$', '', g['name']), rows)
        self.assertEqual(rows['Highways and Minor Ports'][2], '31')
        self.assertEqual(rows['Higher Education'][4], '22')
        names = {int(g['no']): re.sub(r' Department$', '', g['name']) for g in grants}
        for h in self.a['utilisation']['holders']['rows']:
            self.assertEqual(rows[names[h['grant']]][3], inr(h['amount'], 2))

    def test_no_verdicts_or_names(self):
        for bad in ('Risk signal', 'undefined', 'NaN', 'Vijay', 'rule_not_kept_as_read', '3.32'):
            self.assertNotIn(bad, self.text)

    def test_every_row_has_a_source(self):
        for cls in ('signal', 'ask', 'file'):
            for li in re.findall(rf'<li class="{cls}">(.*?)</li>', self.html, re.S)[:4 if cls == 'signal' else None]:
                self.assertRegex(li, r'href="https://[^"]+#page=\d+"')


class NewLists(unittest.TestCase):
    def test_tampering_is_caught(self):
        good = json.loads(A.OUT.read_text())
        self.assertEqual(A.check(good, quiet=True)[0], [])
        for change in (lambda d: d['losses']['byDepartment']['rows'][3].update(n=9),
                       lambda d: d['losses']['byDepartment']['rows'][3].update(lakh=1.0),
                       lambda d: d['bodies']['byKind']['rows'].pop(),
                       lambda d: d['utilisation']['holders']['rows'].pop(),
                       lambda d: d['advances']['holders']['rows'][0].update(amount=500)):
            d = copy.deepcopy(good)
            change(d)
            self.assertTrue(A.check(d, quiet=True)[0])


if __name__ == '__main__':
    unittest.main()
