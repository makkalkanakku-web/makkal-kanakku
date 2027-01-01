#!/usr/bin/env python3
"""Named works whose money was withdrawn in the audited year, with the reason printed beside them.

  python3 scripts/unspent_works.py check
  python3 scripts/unspent_works.py verify ../source-pdfs/cag-appropriation-accounts/AA_2024-25.pdf   # needs pdftotext

A full withdrawal is a question to ask. Money can be moved to another head, so it is not proof that a work stopped.
"""
import json
import re
import sys
from pathlib import Path

from pdf_text import pdf_text

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / 'data' / 'accounts' / 'unspent-works.json'
KINDS = {'none', 'late-centre', 'tender-land', 'less-needed'}


def load():
    return json.loads(FILE.read_text())


def sums(w):
    given, back, spent = (round(sum(x), 2) for x in zip(*[(o + s, r, a) for o, s, r, a in w['lines']]))
    return given, back, spent


def check(d=None, quiet=False):
    d = d or load()
    grants = json.loads((ROOT / 'data' / 'accounts' / 'appropriation-2024-25.json').read_text())
    by = {int(g['no']): g for g in grants['grants']}
    bad, n = [], 0

    def need(ok, msg):
        nonlocal n
        n += 1
        if not ok:
            bad.append(msg)
    need(len({w['id'] for w in d['works']}) == len(d['works']), 'an id is used twice')
    for w in d['works']:
        for o, s, r, a in w['lines']:
            need(abs(o + s - r - a) <= .02, f"{w['id']}: given less withdrawn is not what was spent")
        need(w['reasonKind'] in KINDS and len(w['quote']) > 40, f"{w['id']}: no printed reason")
        need(('not been furnished' in w['quote']) == (w['reasonKind'] == 'none'), f"{w['id']}: the reason and the quote disagree")
        need(all(x['page'] >= w['page'] and x['spent'] > 0 for x in w.get('others', [])), f"{w['id']}: another line without a page or a sum")
        need('context' not in w or (w['context']['url'].startswith('https://') and w['context']['source'][-4:].isdigit()), f"{w['id']}: context needs a dated source")
        need(w['grant'] in by and sums(w)[1] / 100 <= by[w['grant']]['lines']['voted']['saving']['capital'] * 1.35, f"{w['id']}: more than the department left, allowing for lines that ran over")
    if not quiet:
        print(f'checks: {n}, problems: {len(bad)}', *bad, sep='\n - ')
    return bad, n


def verify(pdf):
    """Every amount and every quotation must be on the page it is cited to."""
    d, bad = load(), []
    pages = pdf_text(pdf).split('\f')
    flat = lambda t: re.sub(r'\s+', ' ', t)
    for w in d['works']:
        text = flat(' '.join(pages[p - 1] for p in range(w['page'], w.get('reasonPage', w['page']) + 1)))
        nums = {float(x.replace(',', '')) for x in re.findall(r'\d[\d,]*\.\d\d', text)}
        bad += [f"{w['id']}: {v} is not on the page" for line in w['lines'] for v in line if v and round(v, 2) not in nums]
        bad += [f"{w['id']}: {x['spent']} is not on p. {x['page']}" for x in w.get('others', []) if f"{x['spent']:,.2f}" not in pages[x['page'] - 1]]
        if flat(w['quote']) not in text:
            bad.append(f"{w['id']}: the quotation is not on the page")
    print(f"{len(d['works'])} works read against the book, problems: {len(bad)}", *bad, sep='\n - ')
    return bad


def block():
    d, out = load(), []
    for w in d['works']:
        g, b, s = sums(w)
        more = {'context': w['context']} if 'context' in w else {}
        if 'others' in w:
            more['others'] = {'spent': round(sum(x['spent'] for x in w['others']) / 100, 4), 'pages': [x['page'] for x in w['others']]}
        out.append({**more, **{k: w[k] for k in ('id', 'grant', 'page', 'place', 'name', 'reasonKind', 'quote')}, 'reasonPage': w.get('reasonPage', w['page']),
                    'given': round(g / 100, 4), 'back': round(b / 100, 4), 'spent': round(s / 100, 4)})
    return {'note': d['note'], 'source': d['source'], 'reasonsAsOf': d['reasonsAsOf'], 'works': out}


if __name__ == '__main__':
    sys.exit(1 if (verify(sys.argv[2]) if sys.argv[1] == 'verify' else check()[0]) else 0)
