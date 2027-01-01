import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import people  # noqa: E402
import sitegen  # noqa: E402


class People(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()  # dist/site is not in git, so build a copy here
        cls.site = Path(cls.tmp.name) / 'site'
        sitegen.build(out=cls.site)
        cls.photos, cls.folios = people.load()
        cls.seats = json.loads((ROOT / 'dist/data/assembly.json').read_text())
        cls.ministers = json.loads((ROOT / 'dist/data/ministers.json').read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_data_holds_together(self):
        self.assertEqual(people.check(quiet=True)[0], [])

    def test_check_catches_a_changed_member_licence_and_budget_line(self):
        p = copy.deepcopy(self.photos)
        p['photos'][0]['name'] = 'Someone else'
        p['photos'][1]['license'] = 'All rights reserved'
        f = copy.deepcopy(self.folios)
        f['ministers'][0]['demands'].remove('22')
        bad = ' '.join(people.check(p, f, quiet=True)[0])
        for part in ('no longer held', 'licence not on the list', "'22'"):
            self.assertIn(part, bad)

    def test_every_photo_shown_has_its_credit_on_the_page(self):
        for x in self.photos['photos']:
            page = (self.site / 'assembly' / f"ac-{x['constituencyNo']}" / 'index.html').read_text()
            for part in (x['file'], x['page'].split('?')[0].split('/')[-1][:12], x['licenseUrl'], x['taken']):
                self.assertIn(part, page)
            self.assertTrue((self.site / 'assets/people' / x['file']).is_file())

    def test_every_page_that_shows_a_photo_credits_it(self):
        by = {x['file']: x for x in self.photos['photos']}
        for page in self.site.glob('**/index.html'):
            text = page.read_text()
            for f in set(re.findall(r'assets/people/([\w.-]+)', text)):
                self.assertIn(by[f]['page'], text, f'{page}: {f} has no credit')
                self.assertIn(by[f]['licenseUrl'], text, f'{page}: {f} has no licence')

    def test_every_page_that_draws_a_district_credits_the_map(self):
        drawn = 0
        for page in self.site.glob('**/index.html'):
            text = page.read_text()
            if '<svg class="atlas"' in text or '<svg class="face' in text:
                drawn += 1
                self.assertIn('https://www.geoboundaries.org/', text, page)
                self.assertIn('https://opendatacommons.org/licenses/odbl/1-0/', text, page)
        self.assertGreater(drawn, 200)

    def test_no_photo_for_anyone_else(self):
        listed = {x['file'] for x in self.photos['photos']}
        self.assertEqual({p.name for p in (ROOT / 'src/people').glob('*')}, listed)
        used = set()
        for page in [*self.site.glob('assembly/**/index.html'), *self.site.glob('ministers/**/index.html')]:
            used |= set(re.findall(r'assets/people/([\w.-]+)', page.read_text()))
        self.assertEqual(used, listed)

    def test_every_member_and_minister_has_a_page(self):
        for s in self.seats:
            self.assertIn(s['name'] or 'No member listed', (self.site / 'assembly' / s['id'] / 'index.html').read_text())
        old = {m['id'] for m in self.ministers if '<h2>Older department files' in (self.site / 'ministers' / m['id'] / 'index.html').read_text()}
        self.assertTrue(old)  # an empty set would make the checks below say nothing
        for m in self.ministers:
            page = (self.site / 'ministers' / m['id'] / 'index.html').read_text()
            self.assertIn(m['name'], page)
            if m['id'] in old:
                self.assertIn('Older department files, from before the present government took office', page)
                self.assertIn('Older audit lists belong to the department, not to a person.', page)
                self.assertIn('A listed case is not proof that a person did wrong.', page)

    def test_the_older_tap_figure_points_to_the_newer_one(self):
        self.assertIn('href="/cm/7/"', (self.site / 'sectors/water/index.html').read_text())
        ids = [x['id'] for x in json.loads((ROOT / 'data/village/village.json').read_text())['decisions']]
        self.assertEqual(ids[7], 'taps')  # /cm/7/ is the tap page

    def test_no_pay_on_people_pages(self):
        for page in [*self.site.glob('assembly/**/index.html'), *self.site.glob('ministers/**/index.html')]:
            body = re.search(r'<main[\s\S]*?</main>', page.read_text()).group(0)
            self.assertNotRegex(body.lower(), r'\bsalary\b|\bpay of\b|allowance')


if __name__ == '__main__':
    unittest.main()
