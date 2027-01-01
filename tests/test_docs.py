"""The papers must match the files: every path they name exists, every link opens, and nobody says more than is true."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPERS = [*ROOT.glob('*.md'), *(ROOT / 'docs').glob('*.md'), *(ROOT / 'docs' / 'decisions').glob('*.md'), ROOT / 'data' / 'village' / 'README.md', ROOT / 'src' / 'fonts' / 'README.md', ROOT / 'src' / 'vendor' / 'README.md']
NEW = ['README.md', 'TO_THE_DEPARTMENTS.md', 'AGENTS.md', 'CONTRIBUTING.md', 'NOTICE.md', 'SOURCES.md', 'SECURITY.md', 'GOVERNANCE.md', 'SUPPORT.md', 'CODE_OF_CONDUCT.md', 'CHANGELOG.md',
       'docs/ARCHITECTURE.md', 'docs/INTEGRATE.md', 'docs/SECURITY_ARCHITECTURE.md', 'docs/SOURCES_FULL.md', 'docs/READING_A_NEW_EDITION.md', 'docs/EVIDENCE_CASES.md', 'docs/GEOGRAPHY.md', 'data/village/README.md']


class DocsTest(unittest.TestCase):
    def test_links_between_papers_open(self):
        bad = []
        for p in PAPERS:
            for link in re.findall(r'\]\((?!https?:|mailto:|#)([^)#\s]+)', p.read_text()):
                if not (p.parent / link).exists():
                    bad.append(f'{p.relative_to(ROOT)}: {link}')
        self.assertFalse(bad)

    def test_files_named_in_the_papers_exist(self):
        bad = []
        for name in NEW:
            for path in re.findall(r'`((?:data|docs|scripts|src|tests|schemas|service|models|dist/data)/[\w./-]+\.\w+)`', (ROOT / name).read_text()):
                if not (ROOT / path).exists() and path != 'docs/launch-kit/ci.yml':  # it sits in .github/workflows/ once switched on
                    bad.append(f'{name}: {path}')
        self.assertFalse(bad)

    def test_licences_are_whole_and_all_named(self):
        self.assertIn('GNU AFFERO GENERAL PUBLIC LICENSE', (ROOT / 'LICENSE').read_text()[:200])
        used = set(re.findall(r'[\w.-]+', ' '.join(re.findall(r'SPDX-License-Identifier = "(.*)"', (ROOT / 'REUSE.toml').read_text())))) - {'AND'}
        self.assertEqual(used, {p.stem for p in (ROOT / 'LICENSES').glob('*.txt')})
        photos = {x['file'] for x in json.loads((ROOT / 'data/people/photos.json').read_text())['photos']}
        self.assertFalse([f for f in photos if f not in (ROOT / 'NOTICE.md').read_text() or f not in (ROOT / 'REUSE.toml').read_text()])

    def test_tap_data_notice_tells_the_same_story_everywhere(self):
        for name in ('README.md', 'SOURCES.md', 'NOTICE.md', 'data/village/README.md', 'docs/SOURCES_FULL.md', 'docs/INTEGRATE.md'):
            text = (ROOT / name).read_text()
            self.assertRegex(text, r'(?i)by email[^.]*30 December 2026|30 December 2026', name)
            self.assertRegex(text, r'(?i)no reply yet|none yet', name)

    def test_nothing_claims_an_approval_or_a_badge(self):
        for name in NEW:
            text = (ROOT / name).read_text()
            self.assertNotRegex(text, r'(?i)\b(?:fully compliant|we are compliant|unhackable|certified by|government[- ]approved|hack[- ]?proof)\b', name)
            self.assertNotRegex(text, r'\[OWNER|@@')

    def test_dist_holds_only_the_files_we_know(self):
        known = {'alerts', 'assembly', 'budget', 'community-evidence', 'context', 'departments', 'detection', 'district-map', 'districts', 'finance', 'ministers', 'monthly-accounts',
                 'officers', 'release', 'schemes', 'sectors', 'service-directories', 'welfare-local', 'work'}
        self.assertEqual({p.name for p in (ROOT / 'dist' / 'data').iterdir() if p.name != '.DS_Store'}, {k + '.json' for k in known})
        self.assertFalse({p.name for p in (ROOT / 'dist').iterdir()} - {'data', 'site', 'index.html', '.DS_Store'})

    def test_figure_schema_matches_the_figures(self):
        s = json.loads((ROOT / 'schemas/observation.schema.json').read_text())
        for f in (ROOT / 'data/registry/observations').glob('*.jsonl'):
            for i, line in enumerate(f.read_text().splitlines(), 1):
                if line.strip():
                    o = json.loads(line)
                    self.assertFalse(set(o) - set(s['properties']) or set(s['required']) - set(o), f'{f.name}:{i}')
                    for k, rule in s['properties'].items():
                        if k in o and 'pattern' in rule:
                            self.assertRegex(str(o[k]), rule['pattern'], f'{f.name}:{i} {k}')
                        if k in o and 'enum' in rule:
                            self.assertIn(o[k], rule['enum'], f'{f.name}:{i} {k}')


if __name__ == '__main__':
    unittest.main()
