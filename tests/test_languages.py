"""Tamil pages must show the same figures as the English ones, and say what is not translated. Drawings must be the recorded ones."""
import hashlib
import html
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'dist' / 'site'
sys.path.insert(0, str(ROOT / 'scripts'))
import i18n  # noqa: E402
import village  # noqa: E402

LANGS = [p.stem for p in sorted((ROOT / 'data' / 'i18n').glob('??.json'))]


def body(p):
    t = re.search(r'<main[\s\S]*?</main>', p.read_text()).group(0)
    return re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', t)


def text(h):
    return html.unescape(re.sub(r'<[^>]+>', ' ', h))


PLACE = re.compile(r'<a [^>]*href="/village/[a-z0-9-]+-\d+/[^>]*>[^<]*</a>')  # a village's name alone: 'Nilaiyur I Bit' is 'நிலையூர் 1 பிட்'


def numbers(h):
    return Counter(re.findall(r'\d[\d,.]*\d|\d', text(h)))


@unittest.skipUnless((SITE / 'index.html').is_file(), 'needs a built site')
class Languages(unittest.TestCase):
    def pages(self):
        for lang in LANGS:
            for p in (SITE / lang).rglob('index.html'):
                yield lang, p, SITE / p.relative_to(SITE / lang)

    def test_every_page_exists_with_the_same_numbers(self):
        for lang in LANGS:
            self.assertEqual({str(p.relative_to(SITE / lang)) for p in (SITE / lang).rglob('index.html')},
                             {str(p.relative_to(SITE)) for p in SITE.rglob('index.html') if p.relative_to(SITE).parts[0] not in LANGS
                              and not village.is_place(p.relative_to(SITE).parent.as_posix())})  # a village page holds every language; village.py check compares its figures
        for lang, p, en in self.pages():
            a, b = numbers(PLACE.sub('', body(en))), numbers(PLACE.sub('', body(p)))
            self.assertEqual(a, b, f'{p.relative_to(SITE)}: {(a - b) + (b - a)}')

    def test_dictionaries_keep_every_slot(self):
        for lang in LANGS:
            self.assertEqual(i18n.problems(json.loads((ROOT / 'data' / 'i18n' / f'{lang}.json').read_text())), [])

    def test_pages_name_their_language_and_link_the_other(self):
        for lang, p, en in self.pages():
            t = p.read_text()
            self.assertIn(f'<html lang="{lang}">', t)
            self.assertIn('data-lang="en"', t)
            self.assertIn(f'data-lang="{lang}"', en.read_text())

    def test_untranslated_text_is_marked(self):
        """Any English sentence left on a translated page sits inside lang="en" (or is a name or a printed title)."""
        for lang, p, _ in self.pages():
            t = re.sub(r'<(\w+)[^>]* (?:lang="en"|translate="no")[^>]*>[\s\S]*?</\1>', ' ', body(p))
            for run in re.findall(r'>([^<]+)<', t):
                words = [w for w in re.findall(r'[A-Za-z]{3,}', html.unescape(run)) if not w.isupper()]  # scheme acronyms stay as printed
                self.assertLess(len(words), 14, f'{p.relative_to(SITE)}: {run[:160]}')


class Drawings(unittest.TestCase):
    def test_files_match_the_record(self):
        m = json.loads((ROOT / 'data' / 'scenes' / 'scenes.json').read_text())
        want = {n: s for x in m['scenes'] for n, s in x['files'].items()}
        have = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT / 'src' / 'scenes').glob('*')}
        self.assertEqual(want, have)

    @unittest.skipUnless((SITE / 'index.html').is_file(), 'needs a built site')
    def test_every_drawing_is_labelled(self):
        for p in SITE.rglob('index.html'):
            t = p.read_text()
            self.assertEqual(t.count('<figure class="scene">'), len(re.findall(r'<figure class="scene">.*?<figcaption>[^<]*AI', t)), p)


if __name__ == '__main__':
    unittest.main()
