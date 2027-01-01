import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import pr_guard as G

CALL = 'call 098765' + '43210'  # in two parts, so that the guard does not stop its own test


class Guard(unittest.TestCase):
    def go(self, old, new, body=None):
        with tempfile.TemporaryDirectory() as t:
            for side, fs in (('b', old), ('h', new)):
                (Path(t) / side).mkdir()
                for n, s in fs.items():
                    p = Path(t) / side / n
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(s if isinstance(s, bytes) else s.encode())
            return G.look(Path(t) / 'b', Path(t) / 'h', body)

    def test_each_kind_of_change_goes_to_the_right_people(self):
        r = self.go({}, {'data/i18n/ta/a.json': '1', 'data/village/ta.json': '1', 'data/village/village.json': '1', 'src/app.js': '1', '.github/workflows/ci.yml': '1', 'scripts/pr_guard.py': '1', 'README.md': '1', 'data/readings/a.json': '1'})
        self.assertEqual({k: len(v) for k, v in r['lanes'].items()}, {'words': 2, 'figures': 1, 'code': 1, 'rules': 2, 'papers': 1, 'readings': 1})

    def test_personal_details_stop_the_change_and_are_not_repeated(self):
        for bad in ('call +91 98765 43210', 'call 09876543210', 'id 2345 6789 0123', 'write to some.one@gmail.com'):
            r = self.go({}, {'data/x.json': bad})
            self.assertTrue(r['personal'], bad)
            self.assertNotIn(bad.split(' ', 1)[1], G.report(r))
        for fine in ('₹9876543210', '9,01,843 homes', 'office@tn.gov.in', '2025-26 2024-25', 'call 1100 or 15100'):
            self.assertFalse(self.go({}, {'data/x.json': fine})['personal'], fine)

    def test_only_new_lines_and_new_sites_are_reported(self):
        old = {'data/x.json': 'https://cag.gov.in/a\ncall 09876543210'}
        r = self.go(old, {'data/x.json': old['data/x.json'] + '\nhttps://cag.gov.in/b\nhttps://example.org/c'})
        self.assertEqual((r['newSites'], r['personal']), (['example.org'], []))
        self.assertEqual(self.go(old, old), {'lanes': {}, 'personal': [], 'newSites': [], 'careful': [], 'numbers': [], 'missing': [], 'links': [], 'settings': [], 'checksToo': []})

    def test_a_figure_without_a_filled_form_is_stopped(self):
        fig = {'data/x.json': '1'}
        self.assertEqual(len(self.go({}, fig, '**Source:**\n- [ ] I opened the source and the figure matches.')['missing']), 2)
        self.assertEqual(self.go({}, fig, 'https://cag.gov.in/a page 3\n- [x] I opened the source and the figure matches.')['missing'], [])
        self.assertEqual(self.go({}, {'src/app.js': '1'}, '')['missing'], [])

    def test_strong_words_go_to_a_law_reader(self):
        self.assertEqual(self.go({}, {'data/x.json': 'a scam', 'src/a.js': 'ஊழல்', 'data/y.json': 'not spent'})['careful'], ['data/x.json', 'src/a.js'])


    def lane(self, *names):
        return {n: l for l, fs in self.go({}, {n: '1' for n in names})['lanes'].items() for n in fs}

    def test_who_reads_what(self):
        want = {'code': ['models/x.py', 'models/notes.txt', 'vendor-build/charts-entry.js', 'vendor-build/package.json', 'src/vendor/charts-lite.js', 'src/app.js', 'src/layout.html', 'data/x.sh', 'a/b.mjs', 'scr/__pycache__/x.pyc'],
                'rules': ['AGENTS.md', 'src/AGENTS.md', 'docs/CLAUDE.md', 'AGENT_PROMPT.md', '.claude/settings.json', 'src/.claude/x.py', 'SOURCES.md', 'DISCLAIMER.md', 'schemas/a.json', 'LICENSE', 'LICENSES/a.txt', 'NOTICE.md',
                          'REUSE.toml', 'GOVERNANCE.md', 'SECURITY.md', 'CONTRIBUTING.md', 'data/site.json', 'data/reuse.json', '.gitignore', '.gitmodules', 'docs/launch-kit/ci.yml', 'docs/AGENT_DAILY_UPDATE.md', 'tests/test_x.py', 'service/answers.mjs', '.github/workflows/ci.yml'],
                'figures': ['data/x.json', 'dist/data/finance.json', 'dist/data/ministers.json', 'dist/tamil-nadu.svg', 'data/base/f.json', 'data/dist/f.json', 'data/node_modules/f.json', 'dist/data/new.json'],
                'built': ['dist/data/alerts.json', 'dist/data/budget.json', 'dist/data/community-evidence.json', 'dist/data/departments.json', 'dist/data/monthly-accounts.json', 'dist/data/release.json', 'dist/index.html'],
                'design': ['src/style.css'], 'papers': ['README.md', 'docs/dist/a.md', 'base/a.md']}
        for lane, names in want.items():
            self.assertEqual(self.lane(*names), {n: lane for n in names})

    def test_a_link_is_stopped_even_when_it_points_nowhere(self):
        with tempfile.TemporaryDirectory() as t:
            h = Path(t, 'h')
            (h / 'dist/site').mkdir(parents=True); (h / 'base').mkdir(); Path(t, 'out').write_text('private')
            (h / 'file').symlink_to(Path(t, 'out')); (h / 'none').symlink_to('/no/such'); (h / 'folder').symlink_to(t); (h / 'dist/site/in').symlink_to(Path(t, 'out'))
            r = G.look(h / 'base', h)
            self.assertEqual(r['links'], ['dist/site/in', 'file', 'folder', 'none'])
            self.assertTrue(G.stops(r))
            self.assertIn('STOP', G.report(r))

    def test_only_the_real_trusted_copy_is_left_out(self):
        with tempfile.TemporaryDirectory() as t:
            for n in ('base/data/a.json', 'data/base/a.json'):
                Path(t, n).parent.mkdir(parents=True, exist_ok=True); Path(t, n).write_text('1')
            self.assertEqual(G.look(Path(t, 'base'), t)['lanes'], {'figures': ['data/a.json', 'data/base/a.json']})  # one gone, one new

    def test_new_settings_for_an_ai_tool_are_refused(self):
        for n in ('.claude/settings.json', 'docs/.claude/x.md', '.Claude/a'):
            self.assertTrue(G.stops(self.go({}, {n: '1'})), n)
        self.assertFalse(G.stops(self.go({'.claude/a': '1'}, {'.claude/a': '2'})))  # a change to one we have goes to the owner

    def test_odd_bytes_and_escapes_hide_nothing(self):
        for bad in (b'\xff ' + CALL.encode(), CALL.replace('3', '\\u0033').encode(), CALL.encode('utf-16'), b'"a\\u0040gmail.com"'):
            self.assertTrue(self.go({}, {'data/x.json': bad})['personal'], bad)
        self.assertEqual(self.go({}, {'data/x.json': 'HTTPS://Example.org/a http:\\/\\/b.example\\/x http://[bad'})['newSites'], ['an address that cannot be read', 'b.example', 'example.org'])

    def test_a_plain_ten_digit_number_is_shown_not_stopped(self):
        r = self.go({}, {'data/x.json': CALL.replace('09', '9')})
        self.assertEqual((r['numbers'], G.stops(r)), (['data/x.json'], False))
        self.assertNotIn(CALL[-10:], G.report(r))

    def test_one_long_line_is_quick(self):
        start = time.monotonic()
        self.go({}, {'data/x.json': 'a' * 1_000_000})
        self.assertLess(time.monotonic() - start, 5)

    def test_figures_and_their_checks_together_ask_the_owner(self):
        r = self.go({}, {'data/x.json': '1', 'tests/test_x.py': '1'})
        self.assertEqual((r['checksToo'], G.stops(r)), (['tests/test_x.py'], False))
        self.assertIn('ASK THE OWNER', G.report(r))
        self.assertFalse(self.go({}, {'data/i18n/ta/a.json': '1', 'tests/test_x.py': '1'})['checksToo'])

    def test_a_file_name_cannot_write_in_the_report(self):
        self.assertEqual(G.report(self.go({}, {'data/a\n- approved': CALL})).count('\n'), 2)


class Phones(unittest.TestCase):
    def test_the_ways_people_write_a_mobile_number(self):
        a, b = '98765', '43210'
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.txt'
            for t in (f'(+91) {a} {b}', f'0091 {a} {b}', '+91 98 ' + '7654 3210', f'+91 {a}\u200b{b}', f'0{a}{b}'):
                p.write_text(t, encoding='utf-8')
                self.assertTrue(G.PERSONAL['a mobile number'].search(G.text(p)), t)
            for t in (f'{a} {b}', f'{a}-{b}'):
                self.assertTrue(G.PLAIN.search(t), t)
            for t in ('₹98765 43210', '2024-12-31', '9,87,65,43,210', '98765.43210'):
                self.assertFalse(G.PERSONAL['a mobile number'].search(t) or G.PLAIN.search(t), t)


if __name__ == '__main__':
    unittest.main()
