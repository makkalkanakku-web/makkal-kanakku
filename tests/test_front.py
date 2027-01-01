"""The front page, the named works, the question box and the period page."""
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
import periods  # noqa: E402
import this_government as T  # noqa: E402
import unspent_works as W  # noqa: E402


def plain(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h)))


class Works(unittest.TestCase):
    def test_tampering_is_caught(self):
        good = W.load()
        self.assertEqual(W.check(good, quiet=True)[0], [])
        for change in (lambda d: d['works'][0]['lines'][0].__setitem__(3, 500), lambda d: d['works'][0].update(reasonKind='less-needed'),
                       lambda d: d['works'][3]['lines'][0].__setitem__(1, 900000)):
            d = copy.deepcopy(good)
            change(d)
            self.assertTrue(W.check(d, quiet=True)[0])


class Promises(unittest.TestCase):
    def test_tampering_is_caught(self):
        good = T.load()
        self.assertEqual(T.check(good, quiet=True)[0], [])
        for change in (lambda d: d['promises'][0].update(crore=301), lambda d: d['promises'][0]['counts'].update(schools=3735), lambda d: d['promises'][1]['report'].update(date='2026-08-01'),
                       lambda d: d['promises'][1]['report'].update(url=''), lambda d: d['speech'].update(publisher='Government of Tamil Nadu'), lambda d: d['schoolBook']['villageSchools'][0].update(thousand=100)):
            d = copy.deepcopy(good)
            change(d)
            self.assertTrue(T.check(d, quiet=True)[0])


class Terms(unittest.TestCase):
    def test_tampering_is_caught(self):
        good = periods.load()
        self.assertEqual(periods.check(good, quiet=True)[0], [])
        for change in (lambda c: c['terms'][1].update(start=2017), lambda c: c['terms'][1]['holders'].pop(1), lambda c: c['terms'][-1]['holders'][0].update(to='2026-12')):
            c = copy.deepcopy(good)
            change(c)
            self.assertTrue(periods.check(c, quiet=True)[0])

    def test_every_photo_needs_a_licence(self):
        c = periods.load()
        c['photos']['x'] = {'file': 'none.webp', 'sha256': '', 'license': 'unknown', 'page': 'https://example.org', 'author': ''}
        self.assertEqual(len(periods.check(c, quiet=True)[0]), 2)


@unittest.skipUnless(shutil.which('node') and (ROOT / 'dist' / 'index.html').is_file(), 'needs node and a built dist/index.html')
class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(['node', str(ROOT / 'scripts' / 'prerender.cjs')], input='["overview","earlier","periods","decide"]', capture_output=True, text=True, cwd=ROOT, check=True)
        cls.h = {k: v['html'] for k, v in json.loads(r.stdout).items()}
        cls.db = json.loads((ROOT / 'dist' / 'data' / 'release.json').read_text())

    def test_every_work_shows_its_sum_reason_and_page(self):
        lead, *rest = self.db['unspentWorks']['works']
        for page, works in (('overview', [lead]), ('earlier', rest)):
            for w in works:
                self.assertIn('₹' + (f"{w['back']:.2f}" if w['back'] < 100 else f"{w['back']:,.0f}"), plain(self.h[page]))
                self.assertIn(f"#page={w['page']}\"", self.h[page])
        t = plain(self.h['overview'] + self.h['earlier'])
        self.assertEqual(t.count('specific reasons were not given'), sum(w['reasonKind'] == 'none' for w in self.db['unspentWorks']['works']))
        self.assertNotIn('do not say why', t)

    def test_a_few_budget_lines_never_stand_for_a_whole_subject(self):
        t = plain(self.h['overview'] + self.h['earlier'])
        for s in ('Two village road schemes', 'PMGSY-III and NABARD road works only', 'was given ₹300 crore more', '₹840 crore was spent on school buildings and other facilities under three other heads', 'first section only'):
            self.assertIn(s, t)
        self.assertNotIn('Village roads: most', t)

    def test_the_gap_is_not_called_borrowing_and_no_one_stands_out(self):
        t = plain(self.h['periods'])
        self.assertIn('Spending that income did not cover', t)
        self.assertNotIn('New borrowing', t)
        self.assertNotIn('<img class="face', self.h['periods'])

    def test_the_front_page_accuses_no_one(self):
        self.assertIn('That was in 2024–25, under the previous government', plain(self.h['overview']))
        self.assertIn('not proof that the work stopped', plain(self.h['overview']))
        t = plain(self.h['overview'] + self.h['earlier'])
        for bad in ('Vijay', 'Stalin', 'scam', 'stolen', 'corrupt', 'NaN', 'undefined', 'Illustration'):
            self.assertNotIn(bad, t)

    def test_period_shares_come_from_the_year_sums(self):
        Y = self.db['periods']['years']
        s = lambda k, a, b: sum(Y[str(y)]['full'][k] for y in range(a, b))
        t = plain(self.h['periods'])
        for a, b in ((2016, 2021), (2021, 2026)):
            i, r, c, n, w = (s(k, a, b) for k in ('income', 'running', 'assets', 'interest', 'borrowed'))
            for v in (n / i, r / i, c / (r + c), w / (r + c)):
                self.assertIn(f'₹{v * 100:.1f}', t)

    def test_period_page_gives_no_mark_and_names_every_holder(self):
        t = plain(self.h['periods'])
        self.assertIn('This page gives no mark', t)
        for term in self.db['periods']['terms'][1:3]:
            for h in term['holders']:
                self.assertIn(h['name'], t)
        for bad in ('NaN', 'undefined', 'winner', 'failed'):
            self.assertNotIn(bad, t)

    def test_the_lead_opens_with_the_sum_and_the_question(self):
        lead = re.search(r'<article class="leadstory".*?</article>', self.h['overview'], re.S).group(0)
        w = self.db['unspentWorks']['works'][0]
        self.assertRegex(plain(re.search(r'<h2 class="leadh">.*?</h2>', lead, re.S).group(0)), rf"^ ?₹{w['given']:,.0f} crore .*Why\?")
        self.assertLess(lead.index('data-ask='), lead.index('<dl>'))
        self.assertIn('School Education', plain(lead))
        self.assertIn('₹840 crore was spent on other school buildings', plain(lead[:lead.index('data-ask=')]))
        self.assertIn('₹840 crore was spent on school buildings and other facilities under three other heads', plain(lead))

    def test_this_government_comes_first_and_older_years_sit_behind_a_link(self):
        h, t = self.h['overview'], plain(self.h['overview'])
        self.assertLess(h.index('id="lead"'), h.index('id="y-capitalExpenditure"'))
        self.assertLess(h.index('id="y-capitalExpenditure"'), h.index('id="p-buses"'))
        self.assertLess(h.index('id="p-buses"'), h.index('id="askcm"'))
        for w in self.db['unspentWorks']['works'][1:]:
            self.assertNotIn(f'id="s-{w["id"]}"', h)
        self.assertIn('#earlier', h)
        d = self.h['decide']
        self.assertLess(d.index('Before the year ends on'), d.index('Village schools: one decision'))
        self.assertLess(d.index('promises to check'), d.index('Still open from 2024–25'))
        first = re.search(r'<select id="cmTopic">.*?</optgroup>', h, re.S).group(0)
        self.assertIn('label="This year"', first)
        self.assertIn('Village schools', first)
        self.assertIn('no work was done', t)

    def test_every_promise_is_labelled_as_the_newspaper_copy_and_dated(self):
        g = self.db['thisGovernment']
        self.assertEqual(self.h['decide'].count('<li class="ask promise">'), len(g['promises']))
        for page in ('overview', 'decide'):
            t = plain(self.h[page])
            self.assertIn('copy published by the newspaper DT Next', t)
            self.assertNotRegex(t, r'Budget speech, p\.')
            for p in g['promises']:
                self.assertIn(f"₹{p['crore']:,}" if page == 'overview' else f"{p['crore']:,}", t)
                for n in p['pages']:
                    self.assertIn(f"{g['speech']['url']}#page={n}\"", self.h[page])
                if p['report']:
                    self.assertIn(p['report']['url'], self.h[page])

    def test_the_road_story_says_who_is_building_it(self):
        self.assertIn('As reported in September 2025, the Union government’s highways authority is building this road', plain(self.h['earlier']))
        self.assertIn('As reported in September 2025, the Union government’s highways authority is building this road', plain(self.h['decide']))

    def test_a_reason_given_for_many_works_is_not_pinned_on_one(self):
        t = plain(self.h['earlier'])
        self.assertIn('one main reason for a group of road works together', t)
        self.assertNotIn('work and land are late', t)

    def test_the_decision_comes_first_and_the_period_page_asks_for_no_winner(self):
        d = self.h['decide']
        self.assertLess(d.index('What we suggest asking'), d.index('id="print"'))
        self.assertNotIn('<p class="lead">', d[:d.index('What we suggest asking')])
        p = plain(self.h['periods'])
        self.assertNotIn('Which term was better', p)
        self.assertLess(p.index('took office in May'), p.index('Out of every'))

    def test_briefs_name_a_department_and_what_closes_them(self):
        b = re.findall(r'<details class="onebrief".*?</details>', self.h['decide'], re.S)
        self.assertEqual(len(b), 4)
        for x in b:
            self.assertRegex(plain(x), r'Department')
            self.assertRegex(x, r'#page=\d+')


if __name__ == '__main__':
    unittest.main()
