"""The AI lamps on the front page must say what data/village/projects.json says."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class FrontAI(unittest.TestCase):
    def test_lamps_match_the_project_records(self):
        front = (ROOT / 'src/front.js').read_text()
        ai = {x['id']: x for x in json.loads((ROOT / 'data/village/projects.json').read_text())['list'] if x['kind'] == 'ai'}
        got = {}
        for name in ('AILIT', 'AIDARK'):
            body = re.search(name + r"=(\[\[.*?\]\])", front).group(1)
            got[name] = re.findall(r"\['([^']+)','([^']+)','([^']+)'\]", body)
        moved = {k for k, x in ai.items() if {'order', 'moving', 'reached'} & set(x['steps'])}
        self.assertEqual({r[0] for r in got['AILIT']}, moved)
        self.assertEqual({r[0] for r in got['AIDARK']}, set(ai) - moved)
        orders = set(re.findall(r"'(\w+)'", re.search(r'AIORDER=\[(.*?)\]', front).group(1)))
        self.assertEqual(orders, {k for k in moved if ai[k]['steps'].get('order', {}).get('basis') == 'order'})
        for i, name, figure in got['AILIT'] + got['AIDARK']:
            self.assertEqual((name, figure), (ai[i]['name']['en'], ai[i]['figure']['en']))
        self.assertIn(f'data-n="{len(ai)},{len(moved)}"', front)
        self.assertEqual((len(ai), len(moved)), (8, 5), 'the words on the page say eight and five')

    def test_the_coin_board_matches_the_interest_figure(self):
        front = (ROOT / 'src/front.js').read_text()
        use = next(x for x in json.loads((ROOT / 'data/village/village.json').read_text())['now'] if x['id'] == 'use')
        n = next(r['n'] for r in use['rows'] if r['name']['en'] == 'Interest on loans')
        self.assertIn(f'data-n="{n},{100 - n}"', front)
        self.assertIn(f'₹{n} goes only to interest', front)


if __name__ == '__main__':
    unittest.main()
