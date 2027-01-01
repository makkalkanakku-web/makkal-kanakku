import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import readings as R

GOOD = {'layer': 'figures', 'file': 'data/x.json', 'at': '/a/0/n', 'sha256': '0' * 64, 'question': 'Does 24 match page 3 of the order?', 'answer': 'yes',
        'note': '', 'by': 'some-reader', 'date': '2026-12-30', 'interest': 'none', 'showName': False}


class Readings(unittest.TestCase):
    def test_the_real_folder_is_well_formed(self):
        self.assertEqual([x for x in R.load() if x[2]], [])

    def test_a_reading_stops_counting_when_the_figure_changes(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / 'data/readings').mkdir(parents=True)
            put = lambda n: (t / 'data/x.json').write_text(json.dumps({'a': [{'n': n}], 'other': n * 2}))
            put(24)
            (t / 'data/readings/one.json').write_text(json.dumps({**GOOD, 'sha256': R.stamp(t, 'data/x.json', '/a/0/n')}))
            self.assertTrue(R.load(t)[0][3])
            put(25)
            self.assertEqual(R.load(t)[0][2:], ([], False))
            (t / 'data/x.json').write_text('{}')
            self.assertEqual(R.load(t)[0][2:], ([], False))

    def test_what_a_reading_may_not_say(self):
        self.assertEqual(R.problems(GOOD), [])
        for change in ({'note': 'Certified correct'}, {'note': 'approved by a judge'}, {'note': 'This is my legal opinion'}, {'layer': 'law', 'answer': 'no'},
                       {'layer': 'law', 'answer': 'unclear'}, {'layer': 'judge'}, {'question': 'Fine.'}, {'interest': ' '}, {'date': '2999-01-01'}, {'by': 'a@b.in'}, {'at': ''}, {'phone': '1'}):
            self.assertTrue(R.problems({**GOOD, **change}), change)
        self.assertEqual(R.problems({**GOOD, 'layer': 'law'}), [])

    def test_it_cannot_point_outside_the_project(self):
        for f in ('../x.json', '/etc/hosts', 'README.md'):
            with self.assertRaises(ValueError):
                R.stamp(R.ROOT, f, '/a')


if __name__ == '__main__':
    unittest.main()
