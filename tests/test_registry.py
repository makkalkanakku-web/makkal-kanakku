import contextlib
import copy
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import registry as R  # noqa: E402

SRC = {'sources': [{'id': 'policy-note', 'url': 'https://example.gov.in/pn.pdf', 'confidence': 'OPENED'},
                   {'id': 'pay-rules', 'url': 'https://example.gov.in/go303.pdf', 'confidence': 'OPENED'}]}
PAY = {'levels': [{'level': '8', 'min': 19500, 'max': 71900, 'source': 'pay-rules'}],
       'allowanceFactor': {'value': 2.0, 'source': 'test factor'}}
DEPTS = {'revenue': {'id': 'revenue', 'nodes': [
    {'id': 'revenue', 'name': 'Revenue', 'kind': 'department', 'parent': None, 'status': 'needs_review', 'sources': ['policy-note']},
    {'id': 'revenue-vao', 'name': 'Village Administrative Officer', 'kind': 'field_level', 'parent': 'revenue',
     'status': 'unverified', 'sources': []}]}}


def ob(**kw):
    base = {'node': 'revenue-vao', 'metric': 'sanctioned_posts', 'value': 100, 'unit': 'posts', 'period': '2025-26',
            'source': 'policy-note', 'page': 12, 'method': 'reported', 'by': 'tester', 'at': '2026-11-23', 'status': 'needs_review',
            '_file': 'revenue', '_line': 1}
    base.update(kw)
    return base


class RegistryTest(unittest.TestCase):
    def check(self, obs, depts=DEPTS, src=SRC, pay=PAY):
        return R.validate(src, pay, depts, obs)

    def test_valid_registry_passes(self):
        errors, nodes, _ = self.check([ob(), ob(metric='pay_level', value='8', unit='level', _line=2)])
        self.assertEqual(errors, [])
        self.assertEqual(len(nodes), 2)

    def test_unknown_parent_source_and_metric_fail(self):
        d = copy.deepcopy(DEPTS)
        d['revenue']['nodes'][1]['parent'] = 'nowhere'
        errors, _, _ = self.check([ob(source='blog', metric='gossip')], depts=d)
        text = ' '.join(errors)
        self.assertIn('parent', text)
        self.assertIn('unknown source', text)
        self.assertIn('metric', text)

    def test_sourced_status_needs_source(self):
        d = copy.deepcopy(DEPTS)
        d['revenue']['nodes'][1]['status'] = 'verified'
        errors, _, _ = self.check([], depts=d)
        self.assertTrue(any('needs at least one source' in e for e in errors))

    def test_estimate_needs_range_and_duplicates_rejected(self):
        errors, _, _ = self.check([ob(method='estimated'), ob(_line=2), ob(_line=3)])
        self.assertTrue(any('estimate needs' in e for e in errors))
        self.assertTrue(any('duplicate' in e for e in errors))

    def test_http_source_rejected(self):
        src = {'sources': [{'id': 'x', 'url': 'http://example.gov.in', 'confidence': 'UNKNOWN'}]}
        errors, _, _ = self.check([], src=src, pay={'levels': []}, depts={})
        self.assertTrue(any('https' in e for e in errors))

    def test_what_a_line_may_not_say(self):
        for change, why in (({'stauts': 'x'}, 'unknown field'), ({'status': None}, 'status must be'), ({'status': 'checked'}, 'status must be'),
                            ({'by': 'agent:x', 'status': 'verified'}, 'only a person'), ({'by': ' Claude: x', 'status': 'verified'}, 'only a person'),
                            ({'page': None}, 'needs a page'), ({'page': '=1+1'}, 'page must be'), ({'page': 0}, 'page must be'), ({'page': True}, 'page must be'),
                            ({'period': '2026-13-01'}, 'period'), ({'period': '2026-02-30'}, 'period'), ({'period': '2025-27'}, 'period'), ({'period': '2025-07-BE'}, 'period'),
                            ({'at': '2026-99-99'}, 'real date'), ({'at': '2026'}, 'real date'), ({'at': '2999-01-01'}, 'future'), ({'table': 'x'}, 'table'),
                            ({'value': float('inf')}, 'number'), ({'unit': '=cmd'}, 'unit')):
            with self.subTest(change):
                self.assertTrue(any(why in e for e in self.check([ob(**change)])[0]))
        for fine in ({'by': 'person:x', 'status': 'verified'}, {'page': '12-14'}, {'period': '1999-00'}, {'period': '2026-07'}, {'period': '2025-26-BE'},
                     {'page': None, 'method': 'computed'}):
            with self.subTest(fine):
                self.assertEqual(self.check([ob(**fine)])[0], [])

    def test_names_are_safe_in_a_page_and_a_spreadsheet(self):
        for name in ('<b>x', '=1+1', '+1', '-x', '@x', 'two\nlines', '', 'x' * 201):
            d = copy.deepcopy(DEPTS)
            d['revenue']['nodes'][1]['name'] = name
            with self.subTest(name):
                self.assertTrue(any('name' in e for e in self.check([], depts=d)[0]))
        d = copy.deepcopy(DEPTS)
        d['revenue']['nodes'][1]['salary'] = 1
        self.assertTrue(any('unknown field' in e for e in self.check([], depts=d)[0]))
        src = copy.deepcopy(SRC)
        src['sources'][0]['wacth'] = 'x'
        self.assertTrue(any('unknown field' in e for e in self.check([], src=src)[0]))

    def test_old_lines_without_a_page_are_known_by_content(self):
        real = R.load()
        old = [o for o in real[3] if o['method'] == 'reported' and not o.get('page')]
        self.assertLessEqual(len(old), 26)
        self.assertEqual(R.validate(*real)[0], [])
        old[0]['value'] += 1
        self.assertTrue(any('needs a page' in e for e in R.validate(*real)[0]))

    def test_an_unchecked_line_never_replaces_a_verified_one(self):
        k = ('revenue-vao', 'sanctioned_posts')
        sure = ob(value=100, status='verified', at='2026-11-01')
        self.assertEqual(R.latest([sure, ob(value=1, at='2026-12-01', _line=2)])[k]['value'], 100)  # same edition
        self.assertEqual(R.latest([sure, ob(value=1, period='2026-27', at='2026-12-01', _line=2)])[k]['value'], 100)  # newer edition
        self.assertEqual(R.latest([sure, ob(value=7, period='2026-27', status='verified', _line=2)])[k]['value'], 7)
        self.assertEqual(R.latest([ob(value=100), ob(value=1, period='2026-27', _line=2)])[k]['value'], 1)  # neither is verified: newer wins

    def test_history_check_can_run_from_the_trusted_copy(self):
        with tempfile.TemporaryDirectory() as t:
            for side, text in (('base', '{"x":1}\n{"x":2}\n'), ('head', '{"x":1}\n')):
                Path(t, side, 'data/registry/observations').mkdir(parents=True)
                Path(t, side, 'data/registry/observations/a.jsonl').write_text(text)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(R.main(['append-only', '--base-root', t + '/base', '--head-root', t + '/head']), 1)
                self.assertEqual(R.main(['append-only', '--base-root', t + '/base', '--head-root', t + '/base']), 0)

    def test_latest_prefers_newer_period_then_verified(self):
        vals = R.latest([ob(value=90, period='2024-25'), ob(value=100, _line=2),
                         ob(value=101, status='verified', source='pay-rules', _line=3)])
        self.assertEqual(vals[('revenue-vao', 'sanctioned_posts')]['value'], 101)

    def test_append_only_newest_wins_same_source(self):
        vals = R.latest([ob(value=100, at='2026-11-01'), ob(value=105, at='2026-11-20', _line=2)])
        self.assertEqual(vals[('revenue-vao', 'sanctioned_posts')]['value'], 105)

    def test_reconcile_range_and_filled_estimate(self):
        obs = [ob(), ob(metric='pay_level', value='8', unit='level', _line=2),
               ob(metric='salary_spend', value=50_000_000, unit='INR', _line=3)]
        _, _, levels = self.check(obs)
        rec = R.reconcile('revenue-vao', R.latest(obs), levels, PAY['allowanceFactor'])
        self.assertEqual(rec['annualCostPerPost'], {'low': 468000, 'high': 1725600})
        self.assertEqual(rec['expectedSalary']['low'], 46_800_000)
        self.assertEqual(rec['salaryCheck'], 'within range')
        self.assertEqual(rec['filledPostsEstimate'], {'low': 28, 'high': 106})

    def test_cost_per_post_pairs_same_source(self):
        obs = [ob(metric='employee_cost', value=100, unit='INR crore', period='2023-24', source='policy-note'),
               ob(metric='working_posts', value=1000, period='2025-04-30', source='policy-note', _line=2),
               ob(metric='working_posts', value=500, period='2026-03-31', source='pay-rules', _line=3)]
        rec = R.reconcile('revenue-vao', R.latest(obs), {}, None,
                          {('revenue-vao', 'working_posts'): [o for o in obs if o['metric'] == 'working_posts']})
        self.assertEqual(rec['costPerWorkingPost'], 1_000_000)  # 100 cr / 1000, not / 500 from another document

    def test_inr_units(self):
        self.assertEqual(R.inr({'unit': 'INR crore', 'value': 2}), 2e7)
        self.assertEqual(R.inr({'unit': 'INR lakh', 'value': 3}), 3e5)
        self.assertIsNone(R.inr({'unit': 'posts', 'value': 3}))

    def test_rollup_sums_one_source_and_splits_tables(self):
        src = {**SRC, 'rollupSource': 'policy-note'}
        d = copy.deepcopy(DEPTS)
        d['revenue']['nodes'].append({'id': 'revenue-corp', 'name': 'A corporation', 'kind': 'psu', 'parent': 'revenue',
                                      'status': 'unverified', 'sources': [], 'note': 'placed with low confidence'})
        obs = [ob(metric='posts', value=100, table='government'),
               ob(node='revenue-corp', metric='posts', value=40, table='psu_board', _line=2),
               ob(node='revenue-corp', metric='posts', value=999, source='pay-rules', _line=3)]  # other source: ignored
        errors, nodes, levels = self.check(obs, depts=d, src=src)
        self.assertEqual(errors, [])
        root = next(n for n in R.compile_registry(src, PAY, d, obs, nodes, levels)['nodes'] if n['id'] == 'revenue')
        roll = root['postsRollup']
        self.assertEqual((roll['value'], roll['government'], roll['psuBoard'], roll['lowConfidence']), (140, 100, 40, 40))

    def test_explicit_cost_range_suppresses_single_figure(self):
        obs = [ob(metric='employee_cost', value=100, unit='INR crore'), ob(metric='working_posts', value=1000, _line=2),
               ob(metric='cost_per_post', value=10, unit='INR lakh per year', method='estimated', low=8, high=12, _line=3)]
        self.assertIsNone(R.reconcile('revenue-vao', R.latest(obs), {}, None, {}))

    def test_compile_counts_coverage(self):
        obs = [ob()]
        errors, nodes, levels = self.check(obs)
        data = R.compile_registry(SRC, PAY, DEPTS, obs, nodes, levels)
        self.assertEqual(data['coverage']['nodes'], 2)
        self.assertEqual(data['coverage']['withPosts'], 1)
        vao = next(n for n in data['nodes'] if n['id'] == 'revenue-vao')
        self.assertNotIn('_file', vao['values']['sanctioned_posts'])


if __name__ == '__main__':
    unittest.main()
