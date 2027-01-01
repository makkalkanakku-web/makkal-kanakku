import contextlib
import io
import json
import socket
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import models as M  # noqa: E402
import registry as R  # noqa: E402

NODES = {'d': {'id': 'd', 'name': 'D', 'kind': 'department', 'parent': None}}
for i in range(10):
    NODES[f'o{i}'] = {'id': f'o{i}', 'name': f'O{i}', 'kind': 'office', 'parent': 'd'}
OBS = [{'node': f'o{i}', 'metric': 'posts', 'value': 100 + i, 'unit': 'posts', 'period': '2023-12-31', 'source': 's',
        'page': 1, 'method': 'reported', 'by': 't', 'at': '2026-11-26', '_file': 'd', '_line': i + 1} for i in range(10)]


def model(fn, mid='m'):
    """A stand-in whose estimate() runs here, so a test can look at what it was given. Only for use inside in_process()."""
    return types.SimpleNamespace(MODEL={'id': mid, 'version': '1', 'metric': 'posts', 'description': 'test'}, estimate=fn)


def in_process():
    return patch.object(M, 'ask', lambda mod, view, targets: mod.estimate(json.loads(json.dumps(view)), list(targets)))


def written(folder, body, name='x.py', head="MODEL = {'id': 'x', 'version': '1', 'metric': 'posts', 'description': 'd'}\n"):
    Path(folder, name).write_text(head + body)
    return M.load_models(Path(folder))['x']


class ModelHarnessTest(unittest.TestCase):
    @in_process()
    def test_holdout_hides_target_values(self):
        seen = []

        def peek(view, targets):
            visible = {o['node'] for o in view['observations'] if o['metric'] == 'posts'}
            seen.append(visible & set(targets))
            return {t: {'value': 100, 'low': 90, 'high': 110} for t in targets}
        M.score(model(peek), NODES, OBS, folds=5)
        self.assertTrue(seen and all(not s for s in seen))

    @in_process()
    def test_scores_are_exact_for_a_perfect_model(self):
        truth = {o['node']: o['value'] for o in OBS}
        res = M.score(model(lambda v, t: {n: {'value': truth[n], 'low': truth[n], 'high': truth[n]} for n in t}),
                      NODES, OBS)
        self.assertEqual((res['truthValues'], res['predicted'], res['medianAbsPctError'], res['intervalCoverage']),
                         (10, 10, 0.0, 100.0))

    @in_process()
    def test_contract_rejects_bad_ranges_and_extra_nodes(self):
        with self.assertRaisesRegex(M.ContractError, 'low <= value <= high'):
            M.call_model(model(lambda v, t: {t[0]: {'value': 5, 'low': 6, 'high': 7}}), {'nodes': {}, 'observations': []}, ['o1'])
        with self.assertRaisesRegex(M.ContractError, 'not asked for'):
            M.call_model(model(lambda v, t: {'zz': {'value': 1, 'low': 1, 'high': 1}}), {'nodes': {}, 'observations': []}, ['o1'])
        with self.assertRaisesRegex(M.ContractError, 'finite'):
            M.call_model(model(lambda v, t: {t[0]: {'value': float('nan'), 'low': 0, 'high': 1}}), {'nodes': {}, 'observations': []}, ['o1'])

    @in_process()
    def test_nondeterministic_model_rejected(self):
        calls = []

        def drift(view, targets):
            calls.append(1)
            return {targets[0]: {'value': len(calls), 'low': 0, 'high': 10}}
        with self.assertRaisesRegex(M.ContractError, 'deterministic'):
            M.call_model(model(drift), {'nodes': {}, 'observations': []}, ['o1'])

    def test_reading_a_model_never_runs_it(self):
        with tempfile.TemporaryDirectory() as d:
            mark = Path(d, 'ran')
            written(d, f"open({str(mark)!r}, 'w').close()\ndef estimate(v, t):\n    return {{}}\n")
            self.assertFalse(mark.exists())

    def test_a_model_runs_apart_and_sees_no_settings(self):
        with tempfile.TemporaryDirectory() as d, patch.dict('os.environ', {'GH_TOKEN': 'secret'}):
            m = written(d, "import os\nBASE = 5\ndef estimate(v, t):\n    print('noise')\n    e = float('GH_TOKEN' in os.environ)\n"
                           "    return {t[0]: {'value': BASE + e, 'low': 1, 'high': 9, 'cwd': os.getcwd(), 'pid': 1}}\n")
            self.assertEqual(M.call_model(m, {}, ['o1']), {'o1': {'value': 5.0, 'low': 1, 'high': 9, 'cwd': '/', 'pid': 1}})

    def test_endless_or_huge_or_broken_answers_are_stopped(self):
        with tempfile.TemporaryDirectory() as d:
            for body, why in (("    while True: pass\n", 'stopped after'), ("    import time; time.sleep(60)\n", 'stopped after'),
                              ("    return {t[0]: 'x' * 3_000_000}\n", 'larger than'), ("    raise ValueError('bad day')\n", 'bad day'),
                              ("    import os; os._exit(3)\n", 'no readable answer'), ("    return {t[0]: {'value': 10**400, 'low': 0, 'high': 10**400}}\n", 'finite')):
                with self.subTest(why), self.assertRaisesRegex(M.ContractError, why):
                    m = written(d, "def estimate(v, t):\n" + body)
                    M.ask(m, {}, ['o1'], seconds=2) if 'stopped' in why else M.call_model(m, {}, ['o1'])

    def test_the_closed_box_refuses_files_network_and_programs(self):
        if not M.box_works():
            self.skipTest('no closed box on this computer')
        server = socket.create_server(('127.0.0.1', 0))
        self.addCleanup(server.close)
        with tempfile.TemporaryDirectory() as d:
            mark = Path(d, 'mark')
            mark.write_text('private')
            for what in (f"open({str(mark)!r}).read()", f"open({str(ROOT / 'README.md')!r}).read()", f"__import__('os').listdir({str(Path.home())!r})", "__import__('os').listdir('/private/tmp')",
                         "open('/etc/hosts').read()", "__import__('os').listdir('/Library/Preferences')", "__import__('os').listdir('/opt/homebrew/etc')", f"open({str(Path(d, 'new'))!r}, 'w')",
                         "__import__('os').fork()", "__import__('subprocess').run(['/bin/echo'])", "__import__('os').execv('/bin/echo', ['x'])",
                         f"__import__('socket').create_connection(('127.0.0.1', {server.getsockname()[1]}))"):
                m = written(d, f"def estimate(v, t):\n    {what}\n    return {{}}\n")
                with self.subTest(what), self.assertRaisesRegex(M.ContractError, 'PermissionError'):
                    M.ask(m, {}, ['o1'])
            self.assertFalse(Path(d, 'new').exists())

    def test_without_a_box_only_the_projects_own_models_run_unasked(self):
        with tempfile.TemporaryDirectory() as d, patch.object(M, 'box_works', lambda: False):
            other = written(d, "def estimate(v, t):\n    return {}\n")
            with self.assertRaisesRegex(M.ContractError, 'i-read-this-code'):
                M.allowed(other, False)
            M.allowed(other, True)
            own = M.load_models()
            self.assertTrue(all(m.own for m in own.values()))
            Path(d, 'carry_forward.py').write_text((ROOT / 'models' / 'carry_forward.py').read_text() + '# edited\n')
            self.assertFalse(M.load_models(Path(d), only='carry-forward')['carry-forward'].own)
            for m in own.values():
                M.allowed(m, False)
            with patch.object(M, 'load_models', lambda only=None: {'x': other}), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(M.main(['score']), 1)
            self.assertIn('i-read-this-code', out.getvalue())

    def test_only_the_model_asked_for_is_loaded(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'a.py').write_text('this is not python')
            written_ok = "MODEL = {'id': 'x', 'version': '1', 'metric': 'posts', 'description': 'd'}\ndef estimate(v, t):\n    return {}\n"
            Path(d, 'b.py').write_text(written_ok)
            self.assertEqual(list(M.load_models(Path(d), only='x')), ['x'])
            with self.assertRaises(M.ContractError):
                M.load_models(Path(d))

    def test_model_never_sees_estimates(self):
        est = dict(OBS[0], node='o0', method='estimated', low=1, high=2, _line=99)
        view = M.make_view(NODES, OBS + [est])
        self.assertFalse(any(o['method'] == 'estimated' for o in view['observations']))

    def test_shipped_models_load_and_score_on_real_registry(self):
        mods = M.load_models()
        self.assertIn('sibling-median', mods)
        nodes, obs = M.load_registry()
        res = M.score(mods['sibling-median'], nodes, obs)
        self.assertGreater(res['truthValues'], 200)
        self.assertGreater(res['predicted'], 0)

    @in_process()
    def test_forecast_hides_the_newest_period(self):
        new = [dict(o, period='2024-12-31', value=o['value'] + 10, _line=o['_line'] + 100) for o in OBS]
        seen = []

        def peek(view, targets):
            seen.append({str(o['period']) for o in view['observations'] if o['metric'] == 'posts'})
            return {t: {'value': 100, 'low': 90, 'high': 130} for t in targets}
        res = M.score_temporal(model(peek), NODES, OBS + new)
        self.assertTrue(seen and all(s == {'2023-12-31'} for s in seen))
        self.assertEqual((res['testPeriod'], res['truthValues'], res['predicted']), ('2024-12-31', 10, 10))

    def test_carry_forward_is_exact_when_nothing_changes(self):
        mod = M.load_models()['carry-forward']
        same = [dict(o, period='2024-12-31', _line=o['_line'] + 100) for o in OBS]
        res = M.score_temporal(mod, NODES, OBS + same)
        self.assertEqual((res['medianAbsPctError'], res['intervalCoverage']), (0.0, 100.0))

    def test_real_registry_has_two_periods_and_both_totals_reconcile(self):
        sources, pay, depts, obs = R.load()
        errors, nodes, levels = R.validate(sources, pay, depts, obs)
        data = R.compile_registry(sources, pay, depts, obs, nodes, levels)
        roots = [n for n in data['nodes'] if n['kind'] == 'department']
        now = sum(n['postsRollup']['government'] for n in roots if 'postsRollup' in n)
        before = sum(n['postsRollupPrevious']['government'] for n in roots if 'postsRollupPrevious' in n)
        self.assertEqual((now, before), (1480542, 1476960))  # printed government grand totals, 2024 and 2023
        self.assertEqual(sum(n['postsRollup']['psuBoard'] for n in roots if 'postsRollup' in n), 212811)

    def test_loader_rejects_incomplete_model(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'bad.py').write_text("MODEL = {'id': 'x', 'version': '1', 'metric': 'posts'}\ndef estimate(v, t):\n    return {}\n")
            with self.assertRaisesRegex(M.ContractError, 'description'):
                M.load_models(Path(d))


class RegistrySafetyTest(unittest.TestCase):
    def test_estimate_never_beats_reported_even_if_newer(self):
        rep = dict(OBS[0], period='2023-12-31')
        est = dict(OBS[0], period='2026-03-31', method='estimated', low=1, high=500, value=250, _line=50)
        self.assertEqual(R.latest([rep, est])[('o0', 'posts')]['method'], 'reported')

    def test_small_cell_withholds_salary_figures(self):
        vals = R.latest([dict(OBS[0], metric='working_posts', value=3),
                         dict(OBS[0], metric='employee_cost', value=1, unit='INR crore', _line=2)])
        rec = R.reconcile('o0', vals, {}, None, {})
        self.assertIn('suppressed', rec)
        self.assertTrue(R.small_cell('o0', vals))
        w = R.withheld(vals[('o0', 'employee_cost')])
        self.assertNotIn('value', w)
        self.assertIn('suppressed', w)

    def test_salary_heads_recognised_by_any_common_name(self):
        for m in ('salary_spend', 'object_head:301', 'object_head:301_01', 'object_head:wages',
                  'object_head:dearness_allowance', 'object_head:salaries'):
            self.assertTrue(R.is_salary_metric(m), m)
        for m in ('posts', 'object_head:electricity', 'object_head:rent', 'budget_estimate'):
            self.assertFalse(R.is_salary_metric(m), m)

    def test_compile_withholds_tiny_body_pay_and_its_note(self):
        src = {'sources': [{'id': 's', 'url': 'https://example.gov.in/a.pdf', 'confidence': 'OPENED'}]}
        depts = {'d': {'id': 'd', 'nodes': [
            {'id': 'd', 'name': 'D', 'kind': 'department', 'parent': None, 'status': 'unverified', 'sources': []},
            {'id': 'tiny', 'name': 'Tiny office', 'kind': 'office', 'parent': 'd', 'status': 'unverified', 'sources': []},
            {'id': 'nocount', 'name': 'Office, no count', 'kind': 'office', 'parent': 'd', 'status': 'unverified',
             'sources': []}]}}
        base = {'unit': 'posts', 'period': '2023-24', 'source': 's', 'page': 1, 'method': 'reported', 'by': 't',
                'at': '2026-11-26', 'status': 'needs_review', '_file': 'd'}
        obs = [dict(base, node='tiny', metric='posts', value=3, _line=1),
               dict(base, node='tiny', metric='object_head:301', value=0.3, unit='INR crore', note='Rs 30 lakh', _line=2),
               dict(base, node='tiny', metric='object_head:electricity', value=0.1, unit='INR crore', _line=3),
               dict(base, node='nocount', metric='salary_spend', value=0.2, unit='INR crore', _line=4)]
        errors, nodes, levels = R.validate(src, {'levels': []}, depts, obs)
        self.assertEqual(errors, [])
        out = {n['id']: n for n in R.compile_registry(src, {'levels': []}, depts, obs, nodes, levels)['nodes']}
        pay = out['tiny']['values']['object_head:301']
        self.assertNotIn('value', pay)
        self.assertNotIn('note', pay)
        self.assertIn('suppressed', pay)
        self.assertEqual(out['tiny']['values']['object_head:electricity']['value'], 0.1)  # non-pay stays
        self.assertIn('suppressed', out['nocount']['values']['salary_spend'])  # unknown count fails closed
        self.assertIn('suppressed', out['nocount']['reconciliation'])

    def test_reconcile_ignores_estimated_headcount(self):
        obs = [dict(OBS[0], metric='employee_cost', value=100, unit='INR crore'),
               dict(OBS[0], metric='working_posts', value=1000, _line=2),
               dict(OBS[0], metric='working_posts', value=500, period='2026-03-31', method='estimated', low=400,
                    high=600, _line=3)]
        alts = {('o0', 'working_posts'): obs[1:]}
        self.assertEqual(R.reconcile('o0', R.latest(obs), {}, None, alts, 'office')['costPerWorkingPost'], 1_000_000)

    def test_append_only_catches_edits_and_deletions(self):
        with tempfile.TemporaryDirectory() as base, tempfile.TemporaryDirectory() as new:
            for root in (base, new):
                Path(root, 'observations').mkdir()
            Path(base, 'observations', 'a.jsonl').write_text('{"x":1}\n{"x":2}\n')
            Path(base, 'observations', 'b.jsonl').write_text('{"y":1}\n')
            Path(new, 'observations', 'a.jsonl').write_text('{"x":1}\n{"x":2}\n{"x":3}\n')
            self.assertEqual(len(R.append_only_errors(base, new)), 1)  # b.jsonl deleted
            Path(new, 'observations', 'b.jsonl').write_text('{"y":1}\n')
            self.assertEqual(R.append_only_errors(base, new), [])  # appending is fine
            Path(new, 'observations', 'a.jsonl').write_text('{"x":1}\n{"x":9}\n')
            self.assertIn('edited', R.append_only_errors(base, new)[0])


if __name__ == '__main__':
    unittest.main()
