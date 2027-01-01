#!/usr/bin/env python3
"""Languages: find what is not translated yet, join the parts, and check them.

  python3 scripts/i18n.py missing ta     write data/i18n/ta.missing.json (sentences still in English, most used first)
  python3 scripts/i18n.py join ta        join data/i18n/ta/*.json into data/i18n/ta.json, then check it
  python3 scripts/i18n.py check ta       every number, name slot and tag in a sentence must appear in its translation exactly as often
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / 'data' / 'i18n'
SLOT = re.compile(r'\{\d+\}|\[\d+\]|</?[a-z]>')


def problems(table):
    out = []
    for k, v in table['strings'].items():
        if not isinstance(v, str) or not v.strip():
            out.append(f'empty: {k[:80]}')
        elif Counter(SLOT.findall(k)) != Counter(SLOT.findall(v)):
            out.append(f'slots differ: {k[:80]} -> {v[:80]}')
        elif re.search(r'\d', SLOT.sub('', v)) or re.search('[௦-௲]', v):
            out.append(f'a number was typed in: {k[:80]} -> {v[:80]}')
    out += [f'name has a number: {k}' for k, v in table['names'].items() if re.search(r'\d', v)]
    return out


def missing(lang):
    sys.path.insert(0, str(ROOT / 'scripts'))
    import sitegen
    db = json.loads((ROOT / 'dist' / 'data' / 'release.json').read_text())
    with tempfile.NamedTemporaryFile(suffix='.json') as f:
        r = subprocess.run(['node', str(ROOT / 'scripts' / 'prerender.cjs')], input=json.dumps(sitegen.routes(db)), text=True, capture_output=True,
                           env={**os.environ, 'SITE_LANG': lang, 'I18N_MISS': f.name, 'SITE_FACES': '/assets/people/', 'SITE_SCENES': '/assets/scenes/'})
        if r.returncode:
            raise SystemExit(r.stderr[-1500:])
        return dict(sorted(json.loads(Path(f.name).read_text()).items(), key=lambda x: -x[1])), json.loads(r.stdout)


def join(lang):
    table = {'language': json.loads((DIR / f'{lang}.json').read_text())['language'], 'reviewed': False, 'names': {}, 'strings': {}}
    for p in sorted((DIR / lang).glob('*.json')):
        part = json.loads(p.read_text())
        # Only the 0x files hold names that are looked up inside sentences. A name added later would renumber the [0] slots.
        table['names' if p.name < '1' else 'strings'].update(part.get('names', {}))
        table['strings'].update(part.get('strings', {}))
    (DIR / f'{lang}.json').write_text(json.dumps(table, ensure_ascii=False, indent=0, sort_keys=True) + '\n')
    return table


if __name__ == '__main__':
    cmd, lang = sys.argv[1], sys.argv[2]
    if cmd == 'missing':
        m, _ = missing(lang)
        (DIR / f'{lang}.missing.json').write_text(json.dumps(m, ensure_ascii=False, indent=0) + '\n')
        print(len(m), 'sentences not translated,', sum(map(len, m)), 'characters')
    else:
        t = join(lang) if cmd == 'join' else json.loads((DIR / f'{lang}.json').read_text())
        bad = problems(t)
        print(len(t['names']), 'names,', len(t['strings']), 'sentences, problems:', len(bad))
        print('\n'.join(bad[:40]))
        sys.exit(bool(bad))
