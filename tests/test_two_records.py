"""Two records, one question: the pairs hold together, and the pages say no more than the records do."""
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
import two_records as R  # noqa: E402


def plain(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h)))


class Data(unittest.TestCase):
    def test_the_check_passes_and_catches_a_broken_pair(self):
        good = R.load()
        self.assertEqual(R.check(good, quiet=True)[0], [])
        for path, v in ((('roads', 'ncrb', 'road'), 20390), (('water', 'register', 'contaminated'), 700000), (('gas', 'announced'), 7)):
            c = copy.deepcopy(good)
            at = c
            for k in path[:-1]:
                at = at[k]
            at[path[-1]] = v
            self.assertTrue(R.check(c, quiet=True)[0], path)


@unittest.skipUnless(shutil.which('node') and (ROOT / 'dist' / 'index.html').is_file(), 'needs node and a built dist/index.html')
class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(['node', str(ROOT / 'scripts' / 'prerender.cjs')], input='["records","overview","decide"]', capture_output=True, text=True, cwd=ROOT, check=True)
        cls.h = {k: v['html'] for k, v in json.loads(r.stdout).items()}
        cls.d = R.load()

    def card(self, k):
        return re.search(rf'<article class="rec" id="r-{k}">.*?</article>', self.h['records'], re.S).group(0)

    def test_the_picture_matches_the_figure(self):
        grids = re.findall(r'<div class="hundred"[^>]*>(.*?)</div>', self.card('water'), re.S)
        self.assertEqual([g.count('<i') for g in grids], [100] * 3)
        self.assertEqual([g.count('class="x"') for g in grids], [0, round(100 - self.d['water']['survey']['passed']), 100])
        self.assertEqual(self.card('gas').count('<svg viewBox="0 0 40 60" class="on"'), self.d['gas']['promised'] + self.d['gas']['announced'])

    def test_water_says_why_the_two_can_differ(self):
        t = plain(self.card('water'))
        for s in ('6,63,918', 'August to October 2024, before the present government took office', 'does not say which test the samples failed', 'may mean a fault in testing or recording', 'does not say how many samples were tested', 'That year bacteria were not tested', 'should not be compared directly with earlier rounds', 'That does not mean none were done', 'Union Ministry of Jal Shakti'):
            self.assertIn(s, t)
        self.assertEqual(self.card('water').count('<tr><td>'), 37)

    def test_gas_is_labelled_as_news_and_not_as_an_order(self):
        t = plain(self.card('gas'))
        self.assertIn('This is a news report', t)
        self.assertIn('We found no government order', t)

    def test_roads_compares_like_with_like(self):
        t = plain(self.card('roads'))
        self.assertEqual(plain(re.search(r'<div class="recpair same">.*?</div>', self.card('roads'), re.S).group(0)).count('18,449'), 2)
        self.assertIn('died on railway tracks and at crossings, so it is a different measure', t)
        self.assertIn('one count printed in two places', t)

    def test_whose_time_the_figures_are_from_is_on_the_face(self):
        face = lambda page: plain(re.sub(r'<details.*?</details>', '', self.h[page], flags=re.S))
        self.assertIn('The 2024 survey was done before the present government took office.', face('records'))
        self.assertIn('2024 was before the present government took office. In November 2026 it ordered 494 road safety works.', face('records'))
        y, w = self.d['roads']['byYear']['2025'], round(100 - self.d['water']['survey']['passed'])
        for page in ('overview', 'decide'):
            for t in (f'DMK government, 2025 {y:,} people died', f'DMK government, 2024 {w} of 100 samples failed', 'TVK government, since May 2026 494 road safety works ordered, no yearly count yet', '3 a year announced, no order found yet'):
                self.assertIn(t, face(page), page)

    def test_road_works_ordered_are_the_same_on_the_page_and_in_the_record(self):
        o = self.d['roads']['ordered']
        t = plain(self.h['records'])
        self.assertIn(f"it ordered {o['works']} road safety works for ₹{o['crore']:.0f} crore", t)
        self.assertIn(f"The {o['department']} Department gave the November order.", t)

    def test_no_one_is_accused(self):
        t = plain(self.h['records'])
        for bad in ('Vijay', 'scam', 'corrupt', 'lied', 'false', 'NaN', 'undefined'):
            self.assertNotIn(bad, t)
        self.assertIn('not proof that anyone did wrong', t)

    def test_each_subject_can_be_sent_from_the_question_box(self):
        for page in ('records', 'overview'):
            for k in ('water', 'gas', 'roads'):
                self.assertIn(f'<option value="r-{k}">', self.h[page])

    def test_the_decision_page_does_not_pretend_to_take_comments(self):
        s = re.search(r'id="feedback">.*?</section>', self.h['decide'], re.S).group(0)
        self.assertIn('Not open yet', plain(s))
        self.assertNotRegex(s, r'<form|<textarea|<input')


if __name__ == '__main__':
    unittest.main()
