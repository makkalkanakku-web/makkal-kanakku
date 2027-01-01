#!/usr/bin/env python3
"""Photographs and portfolios for the people pages.

  python3 scripts/people.py check

Photographs: only listed licences, a page that shows the licence, and the exact file that was checked.
Portfolios: seniority as printed in the Gazette, and the budget lines matched by hand to the subjects it lists.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / 'data' / 'people'
LICENCES = {'GODL-India', 'CC0', 'CC BY-SA 4.0', 'CC BY-SA 3.0', 'CC BY 4.0'}


def load():
    return json.loads((DIR / 'photos.json').read_text()), json.loads((DIR / 'portfolios.json').read_text())


def check(photos=None, folios=None, ministers=None, seats=None, demands=None, quiet=False):
    p, f = load()
    photos, folios = photos or p, folios or f
    data = lambda n: json.loads((ROOT / 'dist' / 'data' / f'{n}.json').read_text())
    ministers, seats = ministers or data('ministers'), seats or data('assembly')
    demands = demands or [d['no'] for d in data('budget')['demands']]
    bad, n = [], 0

    def need(ok, msg):
        nonlocal n
        n += 1
        if not ok:
            bad.append(msg)
    names = {s['constituencyNo']: s['name'] for s in seats}
    for x in photos['photos']:
        file = ROOT / 'src' / 'people' / x['file']
        need(file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest() == x['sha256'], f"{x['file']}: not the file that was checked")
        need(x['license'] in LICENCES and x['licenseUrl'].startswith('https://'), f"{x['file']}: licence not on the list")
        need(x['page'].startswith('https://commons.wikimedia.org/') and x['author'] and x['taken'], f"{x['file']}: no source page, author or date")
        need(names.get(x['constituencyNo']) == x['name'], f"{x['file']}: seat {x['constituencyNo']} is no longer held by {x['name']}")
    rows = folios['ministers']
    need([r['seniority'] for r in rows] == list(range(1, len(rows) + 1)), 'seniority has a gap')
    need({r['constituencyNo'] for r in rows} == {m['constituencyNo'] for m in ministers} and len(rows) == len(ministers), 'ministers and portfolios differ')
    for m in ministers:
        need(names.get(m['constituencyNo']) == m['name'], f"{m['name']}: not the member for seat {m['constituencyNo']}")
    used = {d for r in rows for d in r['demands']}
    need(used | set(folios['unmatched']) == set(demands) and not used & set(folios['unmatched']), f"budget lines unplaced or unknown: {sorted((used | set(folios['unmatched'])) ^ set(demands))}")
    if not quiet:
        print(f'checks: {n}, problems: {len(bad)}')
        for b in bad:
            print(' -', b)
    return bad, n


def block():
    photos, folios = load()
    return {'photos': photos['photos'], 'photoNote': photos['note'], **{k: folios[k] for k in ('note', 'source', 'unmatched', 'ministers')}}


if __name__ == '__main__':
    sys.exit(1 if check()[0] else 0)
