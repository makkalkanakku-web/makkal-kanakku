"""The one-command check, and the plan for the automatic one. The full run and the GitHub run are not tested here."""
import io
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import check as C


class Check(unittest.TestCase):
    def test_what_is_missing_is_said_plainly(self):
        self.assertIn('Python 3.12', C.missing(True, version=(3, 9, 6)))
        self.assertIn('Node 22', C.missing(False, node=None))
        self.assertEqual(C.missing(True, node=None), '')

    def test_each_step_says_ok_or_why_not_and_the_rest_still_run(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'scripts').mkdir()
            Path(d, 'scripts/good.py').write_text('print("quiet")')
            Path(d, 'scripts/bad.py').write_text('import sys; print("the total is 3, not 4"); sys.exit(1)')
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(C.run([('Bad', 'bad.py'), ('Good', 'good.py')], root=d), 1)
                self.assertEqual(C.run([('Good', 'good.py')], root=d), 0)
        said = out.getvalue()
        for s in ('FAIL  Bad', 'the total is 3, not 4', 'ok    Good', '1 of 2 checks failed: Bad', 'python3 scripts/bad.py', 'All 1 checks passed.'):
            self.assertIn(s, said)
        self.assertNotIn('quiet', said)

    def test_every_script_exists_and_the_models_are_scored(self):
        for _, step in C.DATA + C.REST:
            w = step.split()
            self.assertTrue(w[0] == '-m' or (ROOT / (w[1] if w[0] == 'node' else 'scripts/' + w[0])).is_file(), step)
        self.assertIn('models.py score', [s for _, s in C.REST])
        self.assertEqual({p.name for p in (ROOT / 'tests').glob('*.js')}, {s.split('/')[-1] for _, s in C.REST if s.startswith('node tests/')})


class Plan(unittest.TestCase):
    def setUp(self):
        found = [p for p in (ROOT / '.github/workflows/ci.yml', ROOT / 'docs/launch-kit/ci.yml') if p.is_file()]
        self.assertEqual(len(found), 1)
        self.all = found[0].read_text()
        self.trusted, self.proposed = self.all.split('\n  trusted:\n')[1].split('\n  proposed:\n')

    def test_outside_actions_are_fixed_to_one_exact_version(self):
        used = re.findall(r'uses: (\S+)', self.all)
        self.assertTrue(used)
        for u in used:
            self.assertRegex(u, r'^actions/[a-z-]+@[0-9a-f]{40}$')
        self.assertEqual(self.all.count('actions/checkout@'), self.all.count('persist-credentials: false'))

    def test_the_key_is_only_where_no_proposed_code_runs(self):
        self.assertIn('GH_TOKEN', self.trusted)
        for word in ('GH_TOKEN', 'github.token', 'secrets.'):
            self.assertNotIn(word, self.proposed)
        ran = re.findall(r'(?:python3|node)\s+(?:-I\s+)?(\S+)', self.trusted)
        self.assertEqual({r.split('/')[0] for r in ran}, {'base'})
        self.assertIn('--head-root head', self.trusted)
        self.assertIn('\npermissions: {}', self.all)
        self.assertNotIn('write', re.sub(r'#.*', '', self.all))
        self.assertNotIn('pull_request_target', self.all)

    def test_the_build_comes_before_the_tests(self):
        p = self.proposed
        self.assertLess(p.index('scripts/build.py'), p.index('unittest'))
        self.assertLess(p.index('scripts/build.py'), p.index('git diff --exit-code'))
        self.assertNotIn('source.zip', self.all)
        self.assertIn('node-version: "22"', p)


if __name__ == '__main__':
    unittest.main()
