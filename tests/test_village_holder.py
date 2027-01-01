"""The picture beside the Chief Minister's contact details follows the post, not a person."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
load = lambda p: json.loads((ROOT / p).read_text())


class Holder(unittest.TestCase):
    def test_the_picture_is_of_whoever_holds_the_post(self):
        """When the holder changes in chief-ministers.json, this fails until `holder` in village.json is changed or taken out."""
        now = [h for t in load('data/people/chief-ministers.json')['terms'] for h in t['holders'] if h['to'] is None]
        self.assertEqual(len(now), 1)
        got = load('data/village/village.json').get('holder')
        if not got:
            return  # no picture is allowed: nobody has a right to one here
        photos = load('data/people/photos.json')
        photos = photos if isinstance(photos, list) else photos['photos']
        self.assertEqual(got['seat'], now[0]['seat'])
        photo = next(x for x in photos if x['constituencyNo'] == got['seat'] and x['name'] == now[0]['name'])
        for k in ('file', 'author', 'taken', 'license', 'licenseUrl', 'page'):
            self.assertEqual(got[k], photo[k], k)
        self.assertTrue((ROOT / 'src/people' / got['file']).exists())
        self.assertNotIn('name', got)  # the caption gives the post only


if __name__ == '__main__':
    unittest.main()
