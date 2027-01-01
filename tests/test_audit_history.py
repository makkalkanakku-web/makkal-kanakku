"""Earlier audit reports: figures must reconcile, and the page must never compare across a change of counting rule."""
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
import audit_followup as F  # noqa: E402
import audit_history as H  # noqa: E402

GOOD = json.loads(H.OUT.read_text())


class Data(unittest.TestCase):
    def test_reconciles(self):
        self.assertEqual(H.check(GOOD, quiet=True)[0], [])

    def test_tampering_is_caught(self):
        for change in (lambda d: d['years']['2020-21']['advances']['rows'][-1].update(n=2067),
                       lambda d: d['years']['2021-22']['losses']['rows'][0].update(amount=1.0),
                       lambda d: d['years']['2023-24']['projects']['ages'].pop(),
                       lambda d: d['years']['2019-20']['bodies'].update(said=185),
                       lambda d: d['years']['2022-23']['utilisation']['rows'].pop(0),
                       lambda d: d['years']['2020-21']['pac'].update(discussed=18),
                       lambda d: d['restated'][0].update(before=[988, 425.51])):
            d = copy.deepcopy(GOOD)
            change(d)
            self.assertTrue(H.check(d, quiet=True)[0])

    def test_latest_point_is_the_gated_one(self):
        now, L = json.loads(F.OUT.read_text()), H.block()['lists']
        for k in ('advances', 'losses', 'utilisation'):
            self.assertEqual((L[k]['points'][-1]['n'], L[k]['points'][-1]['amount']), (now[k]['rows'][-1]['n'], now[k]['rows'][-1]['amount']))

    def test_gaps_stay_empty(self):
        L = H.block()['lists']
        self.assertEqual([p['fy'] for p in L['arrears']['points'] if p.get('missing')], ['2021-22', '2022-23', '2023-24'])
        self.assertEqual([p['fy'] for p in L['projects']['points'] if p.get('missing')], ['2019-20', '2020-21', '2021-22'])
        for l in L.values():
            for p in l['points']:
                self.assertFalse(p.get('missing') and ('n' in p or 'amount' in p))

    def test_only_advances_run_through_all_six(self):
        L = H.block()['lists']
        self.assertEqual([k for k in L if L[k]['points'][-1]['run'] == 0], ['advances'])
        for l in L.values():
            for b in l['breaks']:
                self.assertTrue(b['why'] and all(s['text'] and s['page'] and s['source'] for s in b['said']))

    def test_typed_number_in_a_reason_matches_its_table(self):
        self.assertIn(f"{GOOD['years']['2023-24']['bodies']['rows'][3]['n']} bodies a year earlier", GOOD['breaks']['bodies'][0]['why'])


@unittest.skipUnless(shutil.which('node') and (ROOT / 'dist' / 'index.html').is_file(), 'needs node and a built dist/index.html')
class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(['node', str(ROOT / 'scripts' / 'prerender.cjs')], input='["moneymap/followup","decide"]', capture_output=True, text=True, cwd=ROOT, check=True)
        cls.p = {k: v['html'] for k, v in json.loads(r.stdout).items()}

    def test_every_change_of_rule_is_drawn(self):
        cards = re.findall(r'<section class="hist">(.*?)</section>', self.p['moneymap/followup'], re.S)
        B = H.block()
        self.assertEqual(len(cards), 7)
        for k, c in zip(B['order'], cards):
            self.assertEqual(c.count('class="hcut"'), len(B['lists'][k]['breaks']), k)
            self.assertEqual(c.count('class="hrow"'), 6, k)
            self.assertEqual(c.count('No comparable table found'), sum(bool(p.get('missing')) for p in B['lists'][k]['points']), k)
            comparable = [p for p in B['lists'][k]['points'] if not p.get('missing') and k != 'pac' and sum(q['run'] == p['run'] and not q.get('missing') for q in B['lists'][k]['points']) > 1]
            self.assertEqual(c.count('<b style="width:'), len(comparable), k)
            for word in ('improved', 'worse', '↑', '↓'):
                self.assertNotIn(word, c)

    def test_decision_screen_shows_history_only_where_comparable(self):
        past = [html.unescape(re.sub('<[^>]+>', '', x)) for x in re.findall(r'<p class="past">(.*?)</p>', self.p['decide'], re.S)]
        self.assertEqual(len(past), 7)
        self.assertEqual(sum('Earlier year-ends' in x for x in past), 2)
        self.assertEqual(sum('No trend shown' in x for x in past), 5)
        self.assertIn('2024: 383 bills', ' '.join(past))  # the count rose to 505 while the money fell: both must show
        self.assertNotIn('242', self.p['decide'])  # 273 less 31 is not a figure the auditor prints
        self.assertNotRegex(self.p['decide'], r'\b(732|16,156|58,110)[^<]*(?:rose|fell|grew)')


if __name__ == '__main__':
    unittest.main()
