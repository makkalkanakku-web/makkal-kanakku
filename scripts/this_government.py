#!/usr/bin/env python3
"""What the present government announced on 5 August 2026, and what the next budget gave the village school heads.

  python3 scripts/this_government.py check
  python3 scripts/this_government.py verify <speech.pdf> <DemandBook_43.pdf>   # needs pdftotext

A promise and a later report are separate, dated records. No report found is not proof that nothing was done.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from pdf_text import pdf_text

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / 'data' / 'accounts' / 'this-government.json'
REPORTS = {'bids', 'started'}


def load():
    return json.loads(FILE.read_text())


def check(d=None, quiet=False):
    d = d or load()
    bad, n = [], 0

    def need(ok, msg):
        nonlocal n
        n += 1
        if not ok:
            bad.append(msg)
    need(len({p['id'] for p in d['promises']}) == len(d['promises']), 'an id is used twice')
    need('DT Next' in d['speech']['publisher'], 'the speech copy does not say who published it')
    for s in (d['speech'], d['schoolBook']):
        need(s['url'].startswith('https://') and re.fullmatch('[0-9a-f]{64}', s['sha256']), f"{s['title']}: no address or fingerprint")
    for p in d['promises']:
        said = ' '.join(q['text'] for q in p['quotes'])
        for v in [p['crore'], p.get('totalCrore'), *p['counts'].values()]:
            need(v is None or re.search(rf'(?<!\d)(?<!\d[,.]){re.escape(f"{v:,}")}(?![\d]|,\d|\.\d)', said), f"{p['id']}: {v} is not in the words quoted")
        r = p['report']
        need(r is None or (r['kind'] in REPORTS and r['url'].startswith('https://') and r['source'] and '2026-08-05' < r['date'] <= d['checkedOn']), f"{p['id']}: a report needs a date after the speech, a source and an address")
    s = next(p for p in d['promises'] if p['id'] == 'schools')['counts']
    need(s['primary'] + s['middle'] + s['high'] == s['schools'], 'the kinds of school do not add up')
    need(len({h['thousand'] for h in d['schoolBook']['villageSchools']}) == 1, 'the village school heads no longer carry the same sum')
    if not quiet:
        print(f'checks: {n}, problems: {len(bad)}', *bad, sep='\n - ')
    return bad, n


def verify(speech, book):
    """Every quotation must be on its page, and every head must carry its sum in the last column."""
    d, bad = load(), []
    flat = lambda t: re.sub(r'\s+', ' ', t).replace('- ', '-')
    text = {}
    for key, path in (('speech', speech), ('schoolBook', book)):
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != d[key]['sha256']:
            bad.append(f'{key}: this is not the file the figures were read from')
        text[key] = pdf_text(path).split('\f')
    for p in d['promises']:
        bad += [f"{p['id']}: the quotation is not on p. {q['page']}" for q in p['quotes'] if flat(q['text']) not in flat(text['speech'][q['page'] - 1])]
    for h in d['schoolBook']['villageSchools'] + d['schoolBook']['otherSchoolBuildings']:
        m = re.search(r'([\d,]+)\s+' + re.escape(h['code']), text['schoolBook'][h['page'] - 1])
        if not m or int(m.group(1).replace(',', '')) != h['thousand']:
            bad.append(f"{h['code']}: the sum is not on p. {h['page']}")
    print(f"{len(d['promises'])} promises and 5 heads read against the files, problems: {len(bad)}", *bad, sep='\n - ')
    return bad


def block():
    d = load()
    b = d['schoolBook']
    pages = lambda k: sorted({h['page'] for h in b[k]})
    return {'note': d['note'], 'checkedOn': d['checkedOn'], 'speech': d['speech'],
            'schoolBook': {**{k: b[k] for k in ('title', 'publisher', 'url', 'sha256', 'note')},
                           'eachRupees': b['villageSchools'][0]['thousand'] * 1000, 'eachPages': pages('villageSchools'),
                           'othersCrore': round(sum(h['thousand'] for h in b['otherSchoolBuildings']) / 10000, 4), 'othersPages': pages('otherSchoolBuildings')},
            'promises': [{**{k: v for k, v in p.items() if k != 'quotes'}, 'pages': sorted({q['page'] for q in p['quotes']})} for p in d['promises']]}


if __name__ == '__main__':
    sys.exit(1 if (verify(*sys.argv[2:4]) if sys.argv[1] == 'verify' else check()[0]) else 0)
