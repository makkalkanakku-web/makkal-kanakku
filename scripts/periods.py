#!/usr/bin/env python3
"""Who was Chief Minister, and the same four money measures for each Assembly term.

  python3 scripts/periods.py check

A financial year runs April to March; every change of government since 2011 came in May. The year that begins that April is
counted with the new term, so about six weeks of each term's first year belong to the government before it. The page says so.
"""
import hashlib
import json
import sys
from pathlib import Path

import monthly_accounts as M
import people

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / 'data' / 'people' / 'chief-ministers.json'
LINES = {'income': 'revenueReceipts', 'running': 'revenueSpending', 'assets': 'capitalSpending', 'interest': 'interest', 'borrowed': 'borrowings'}


def load():
    return json.loads(FILE.read_text())


def year(d, fy, at):
    """The five lines of one year at one month, or None if any is missing. Nothing is filled in."""
    v = {k: M.line(d, line, fy)[at] for k, line in LINES.items()}
    return None if None in v.values() else v


def block(c=None, d=None):
    c, d = c or load(), d or json.loads(M.OUT.read_text())
    last = d['reports'][-1]
    years = {}
    for t in c['terms']:
        for fy in range(t['start'], min(t['end'], last['fy']) + 1):
            end = next((i for i in (12, 11) if year(d, fy, i)), None)
            cite = lambda at: {k: {'url': d['reports'][x[0]]['url'], 'page': x[1]} for k, s in (('interest', 'interest'), ('assets', 'capitalSpending'), ('borrowed', 'borrowings'), ('income', 'tax')) for x in [d['series'][s][str(fy)]['cite'][at]]}
            years[str(fy)] = {'full': end is not None and {**year(d, fy, end), 'cite': cite(end)} or None,
                              'same': year(d, fy, last['at']) and {**year(d, fy, last['at']), 'cite': cite(last['at'])}}
    return {**c, 'years': years, 'latest': {'fy': last['fy'], 'at': last['at']}}


def check(c=None, quiet=False):
    c = c or load()
    d = json.loads(M.OUT.read_text())
    bad, n = [], 0

    def need(ok, msg):
        nonlocal n
        n += 1
        if not ok:
            bad.append(msg)
    T = c['terms']
    for a, b in zip(T, T[1:]):
        need(a['end'] + 1 == b['start'], f"{b['id']}: a year is missing or counted twice")
        need(a['holders'][-1]['to'] == b['holders'][0]['from'], f"{b['id']}: the office is empty between terms")
    for t in T:
        for a, b in zip(t['holders'], t['holders'][1:]):
            need(a['to'] == b['from'], f"{b['name']}: the office is empty before {b['from']}")
        need(t['holders'][0]['from'] == f"{t['start']}-05", f"{t['id']}: the term does not begin in May")
    need(T[-1]['holders'][-1]['to'] is None, 'nobody holds the office now')
    B = block(c, d)
    for fy, y in B['years'].items():
        need(y['same'] is not None, f'{fy}: a line is missing at the latest month')
        need(y['full'] is not None or int(fy) == B['latest']['fy'], f'{fy}: no full year')
        for v in filter(None, (y['full'], y['same'])):
            need(0 < v['interest'] < v['running'] and v['assets'] > 0 and v['income'] > 0, f'{fy}: a line is out of order')
        # the accounts' "borrowings and other liabilities" is this gap: net loans, deposits, contingency fund and cash used (SFAR 2024-25, note to the deficit table). ₹350 crore in 2024-25 went to the Contingency Fund (monthly_accounts.EXPLAINED).
        at = next((i for i in (12, 11) if y['full'] and year(d, fy, i)), B['latest']['at'])
        v, o = y['full'] or y['same'], {k: (d['series'][k].get(fy) or {'v': [0] * 13})['v'][at] or 0 for k in ('loansGiven', 'loanRecoveries', 'otherCapital')}
        gap = v['running'] + v['assets'] + o['loansGiven'] - o['loanRecoveries'] - o['otherCapital'] - v['income']
        need(abs(gap - v['borrowed']) < (351 if fy == '2024' else 17), f'{fy}: borrowing {v["borrowed"]} does not match the gap {gap:.0f}')
    for k, p in c['photos'].items():
        f = ROOT / 'src' / 'people' / p['file']
        need(f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == p['sha256'], f'{k}: not the photo that was checked')
        need(p['license'] in people.LICENCES and p['page'].startswith('https://commons.wikimedia.org/') and p['author'], f'{k}: no reusable licence')
    if not quiet:
        print(f'checks: {n}, problems: {len(bad)}', *bad, sep='\n - ')
    return bad, n


if __name__ == '__main__':
    sys.exit(1 if check()[0] else 0)
