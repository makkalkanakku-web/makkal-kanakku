#!/usr/bin/env python3
"""A reading: one person's answer to one narrow question about one thing on the site. It is never an approval of the site.

  readings.py stamp <file> <pointer>   the fingerprint to put in a new reading
  readings.py check                    fails if a reading is badly formed
  readings.py status                   what has been read, and which readings are out of date
Readings live in data/readings/*.json. If the thing changes, its fingerprint changes and the reading stops counting. Standard library only."""
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYERS = ('figures', 'language', 'subject', 'law', 'security')
FIELDS = {'layer', 'file', 'at', 'sha256', 'question', 'answer', 'note', 'by', 'date', 'interest', 'showName'}
# A reader answers one question. These words would turn that into a seal the reader did not give.
SEAL = re.compile(r'\b(certif\w+|guarantee\w*|endorse\w*|legal (?:advice|opinion)|legally (?:safe|cleared)|(?:approved|cleared) by (?:a |the )?(?:judge|court|lawyer|advocate))\b', re.I)


def value(root, file, at):
    p = (root / file).resolve()
    if not p.is_relative_to(root.resolve()) or p.suffix != '.json':
        raise ValueError('file must be a .json file inside this project')
    v = json.loads(p.read_text())
    for k in [x.replace('~1', '/').replace('~0', '~') for x in at.split('/')[1:]]:
        v = v[int(k)] if isinstance(v, list) else v[k]
    return v


def stamp(root, file, at):
    return hashlib.sha256(json.dumps(value(root, file, at), ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def problems(r):
    if not isinstance(r, dict) or set(r) != FIELDS:
        return ['needs exactly these fields: ' + ', '.join(sorted(FIELDS))]
    bad = [f'{k} must be text' for k in FIELDS - {'showName'} if not isinstance(r[k], str)]
    if bad:
        return bad
    bad += [m for ok, m in (
        (r['layer'] in LAYERS, 'layer must be one of ' + ', '.join(LAYERS)),
        (r['answer'] in ('yes', 'no', 'unclear'), 'answer must be yes, no or unclear'),
        (r['at'].startswith('/'), 'at must point at one thing, such as /decisions/0/figure'),
        (re.fullmatch(r'[0-9a-f]{64}', r['sha256']), 'sha256 must come from: readings.py stamp'),
        (r['question'].strip().endswith('?'), 'question must be one question'),
        (re.fullmatch(r'[A-Za-z0-9-]{1,39}', r['by']), 'by must be a GitHub account name'),
        (r['interest'].strip(), 'interest must say "none" or name the link, such as an employer'),
        (r['showName'] in (True, False), 'showName must be true or false'),
        (not SEAL.search(r['question'] + ' ' + r['note']), 'a reading cannot certify, guarantee or give legal advice'),
        (r['layer'] != 'law' or r['answer'] == 'yes', 'send a legal worry privately (SECURITY.md), never in a public file')) if not ok]
    try:
        if date.fromisoformat(r['date']) > date.today():
            bad.append('date is in the future')
    except ValueError:
        bad.append('date must look like 2026-12-31')
    return bad


def load(root=ROOT):
    out = []
    for p in sorted((root / 'data' / 'readings').glob('*.json')):
        try:
            r = json.loads(p.read_text())
        except ValueError:
            out.append((p.name, None, ['is not valid JSON'], False))
            continue
        bad, now = problems(r), None
        if not bad:
            try:
                now = stamp(root, r['file'], r['at'])
            except (KeyError, IndexError, TypeError, ValueError, OSError):
                pass  # the thing is gone: the reading is out of date, not badly formed
        out.append((p.name, r, bad, bool(now) and now == r['sha256']))
    return out


def main(a):
    if a[:1] == ['stamp'] and len(a) == 3:
        print(stamp(ROOT, a[1], a[2]))
        return 0
    if a not in (['check'], ['status']):
        print(__doc__)
        return 2
    rows = load()
    for n, _, bad, _ in rows:
        for b in bad:
            print(f'{n}: {b}')
    good = [x for x in rows if not x[2]]
    print(f'{len(good)} readings, {sum(x[3] for x in good)} still match the site')
    if a == ['status']:
        for l in LAYERS:
            print(f'  {l}: {sum(x[3] for x in good if x[1]["layer"] == l)}')
        for n, *_ in [x for x in good if not x[3]]:
            print(f'  out of date, read again: {n}')
    return int(len(good) < len(rows))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
