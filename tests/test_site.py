"""The multi-page site: every route is a real page with one h1, real links, valid JSON-LD, and agent files."""
import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))


import headers
import sitegen


@unittest.skipUnless(shutil.which('node') and (ROOT / 'dist' / 'index.html').is_file(), 'needs node and a built dist/index.html')
class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sitegen
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / 'site'
        cls.routes = sitegen.build(out=cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, route):
        return (self.out / ('index.html' if route == 'overview' else f'{route}/index.html')).read_text()

    def test_every_route_is_a_real_page(self):
        self.assertGreater(len(self.routes), 150)
        for r in self.routes:
            html = self.page(r)
            self.assertEqual(len(re.findall(r'<h1[\s>]', html)), 1, r)
            self.assertNotRegex(html, r'href="#(?!main")', f'{r} still has a hash-route link')
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
                json.loads(block)

    def test_department_pages_carry_dataset_markup_without_assumed_licence(self):
        html = self.page('departments/energy')
        ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
        ds = [g for g in ld['@graph'] if g['@type'] == 'Dataset'][0]
        self.assertIn('Energy', ds['name'])
        self.assertNotIn('license', ds)  # licence is an owner decision (data/site.json)

    def test_agent_files(self):
        llms = (self.out / 'llms.txt').read_text()
        self.assertTrue(llms.startswith('# Makkal Kanakku Tamil Nadu'))
        self.assertIn('api/departments.json', llms)
        self.assertIn('no reply yet', llms)
        listed = json.loads((self.out / 'api' / 'datapackage.json').read_text())
        files = {r['path']: r for r in listed['resources']}
        self.assertEqual(set(files) | {'datapackage.json'}, {p.name for p in (self.out / 'api').iterdir()})
        for name, r in files.items():
            raw = (self.out / 'api' / name).read_bytes()
            self.assertEqual((r['bytes'], r['hash']), (len(raw), 'sha256:' + hashlib.sha256(raw).hexdigest()), name)
            self.assertTrue(r['sources'], name)
        for name in ('detection.json', 'sectors.json', 'districts.json'):
            self.assertEqual(files[name]['mk:reuse']['sourceStatus'], 'permission_required')
        self.assertNotIn('licenses', listed)  # a package-wide licence would seem to cover the publishers' figures
        self.assertTrue({'village/', 'api/detection.json'} <= set(listed['mk:tapWater']['where']))
        rows = (self.out / 'api' / 'posts.csv').read_text().splitlines()
        self.assertGreater(len(rows), 500)  # both editions, not only the newest
        self.assertTrue((self.out / 'assets' / 'vendor' / 'charts-lite.js').is_file())

    def test_browser_safety_rules_allow_only_known_scripts(self):
        rules = (self.out / '_headers').read_text()
        scripts = re.search(r"script-src ([^;]*);", rules).group(1)
        self.assertNotIn('unsafe', scripts)
        self.assertEqual([s for s in scripts.split() if not s.startswith("'")], list(headers.COUNTER))  # the visit counter, and no other outside script
        self.assertIn("connect-src 'self';", rules)
        for page in ('index.html', 'ta/index.html', 'village/index.html', 'cm/index.html', '404.html', next(p for p in (self.out / 'village').rglob('index.html') if len(p.relative_to(self.out).parts) == 3).relative_to(self.out)):
            text = (self.out / page).read_text()
            self.assertNotRegex(text, r'<[a-z][^>]* on[a-z]+="')  # a handler in the page would be refused
            self.assertNotRegex(text, r'<script[^>]*src="(?!/)')
            for body in headers.INLINE.findall(text):
                self.assertIn(base64.b64encode(hashlib.sha256(body.encode()).digest()).decode(), scripts)
        for line in ("frame-ancestors 'none'", 'nosniff', 'Referrer-Policy', 'Strict-Transport-Security'):
            self.assertIn(line, rules)

    def test_an_old_saved_style_or_script_never_meets_a_new_page(self):
        """The live address lets browsers keep these files for hours, so each page names them by their content."""
        for page in ('index.html', 'ta/index.html', '404.html', 'cm/index.html', 'village/index.html'):
            found = re.findall(r'(?:src|href)="/(assets/[^"]+\.(?:css|js))([^"]*)"', (self.out / page).read_text())
            self.assertGreater(len(found), 2, page)
            for name, mark in found:
                self.assertEqual(mark, '?v=' + hashlib.sha256((self.out / name).read_bytes()).hexdigest()[:10], f'{page}: {name}')

    def test_a_crafted_link_cannot_put_words_on_the_site(self):
        bad = ['constructor/Notice:&#32;the&#32;office&#32;is&#32;closed', 'constructor/<img src=x onerror=alert(1)>', '__proto__', 'toString', 'valueOf/x', 'hasOwnProperty', '/example.invalid', '//example.invalid', 'finances/<b>x</b>', 'ask/a b']
        quiet = ['ask/The-office-is-closed/Call-00000', 'ask/constructor/closed']
        good = ['finances', 'moneymap/debt', 'read-first', 'overview']
        run = subprocess.run(['node', str(ROOT / 'scripts' / 'prerender.cjs')], input=json.dumps(bad + quiet + good + ['main']), capture_output=True, text=True, check=True)
        drawn = json.loads(run.stdout)
        for r in bad:
            self.assertEqual(drawn[r]['h1'], 'Record unavailable', r)
            self.assertNotRegex(drawn[r]['html'], r'closed|<img|<b>x|\[object|example\.invalid', r)
        for r in quiet:
            self.assertNotRegex(drawn[r]['html'], r'closed|00000', r)
        self.assertEqual(drawn['main']['h1'], drawn['overview']['h1'])  # after "Skip to content"
        for r in good:
            self.assertNotEqual(drawn[r]['h1'], 'Record unavailable', r)

    def test_translations_add_no_html(self):
        tags = lambda t: sorted(re.findall(r'<[A-Za-z!/?][^>]*>?', t))
        words = json.loads((ROOT / 'data' / 'i18n' / 'ta.json').read_text())['strings']
        self.assertFalse([k[:80] for k, v in words.items() if isinstance(v, str) and tags(k) != tags(v)])

    def test_data_with_html_stops_the_build(self):
        import build
        self.assertEqual(build.markup({'a': ['under 10 < 20', 'plain']}), [])
        self.assertTrue(build.markup({'a': [{'b': 'x<img src=q onerror=alert(1)>'}]}))
        with self.assertRaises(SystemExit):
            build.ids([{'id': 'x"><img>'}])

    def test_a_bad_id_cannot_write_outside_the_site(self):
        for bad in ('../x', 'a/../../x', '/etc', 'a/b/c', ''):
            with self.assertRaises(SystemExit):
                sitegen.place(bad)
        self.assertEqual(sitegen.place('sectors/water'), 'sectors/water/index.html')

    def test_a_cell_never_starts_a_spreadsheet_formula(self):
        self.assertFalse(re.search(r'(?:^|,)"?[=+@-]', (self.out / 'api' / 'posts.csv').read_text(), re.M))

    def test_every_page_names_the_public_address(self):
        site = 'https://makkalkanakku.org'
        listed = re.findall(r'<loc>(.*?)</loc>', (self.out / 'sitemap.xml').read_text())
        self.assertEqual(len(listed), len(set(listed)))
        self.assertLess(len(listed), 50000)  # the limit for one sitemap file
        self.assertIn(f'Sitemap: {site}/sitemap.xml', (self.out / 'robots.txt').read_text())
        for u in listed:
            self.assertTrue(u.startswith(site + '/') and u.endswith('/'), u)
            head = (self.out / u[len(site) + 1:] / 'index.html').read_text().split('</head>')[0]
            self.assertIn(f'<link rel="canonical" href="{u}">', head, u)
            self.assertIn(f'<meta property="og:url" content="{u}">', head, u)
        for p in self.out.rglob('*'):
            if p.suffix in ('.html', '.js', '.json', '.txt', '.xml', '.css', '.csv'):
                self.assertNotRegex(p.read_text(), r'trycloudflare|pages\.dev|localhost:\d', p)
                self.assertNotIn('Makkal Ledger', p.read_text(), p)  # one name everywhere
        self.assertNotIn('rel="canonical"', (self.out / '404.html').read_text())

    def test_shared_words_and_pictures_carry_the_public_address(self):
        self.assertIn('"origin":"https://makkalkanakku.org"', self.page('cm'))
        app = (ROOT / 'src' / 'village' / 'app.js').read_text()
        self.assertEqual(app.count('location.origin'), 1)  # only as the fallback for a copy with no address
        self.assertNotIn('location.host', app)

    def test_buttons_to_the_3d_pages_open_the_whole_page(self):
        """The front app must not catch clicks to pages it cannot draw: they showed 'Record unavailable'."""
        full = re.search(r"STANDALONE=/(.*?)/;", (ROOT / 'src' / 'app.js').read_text()).group(1).replace('\\/', '/')
        for d in sorted(p for p in self.out.iterdir() if (p / 'index.html').is_file()):
            if 'src="/assets/village/app.js' in (d / 'index.html').read_text():
                self.assertRegex(d.name, full)
        self.assertRegex('now/2', full)
        self.assertNotRegex('finances', full)

    def test_wide_tables_scroll_in_their_own_box(self):
        css = (ROOT / 'src' / 'style.css').read_text()
        self.assertRegex(css, r'\.tablewrap\{[^}]*overflow-x:auto')
        self.assertNotRegex(css, r'\.gapnote\{[^}]*display:flex')  # flex turned links inside notes into columns


if __name__ == '__main__':
    unittest.main()
