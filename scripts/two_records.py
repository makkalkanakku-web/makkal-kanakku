#!/usr/bin/env python3
"""Two public records on one subject, side by side.

  python3 scripts/two_records.py check
  python3 scripts/two_records.py verify <survey.pdf> <morth.pdf> <ncrb.pdf> <madurai-2022.pdf>   # needs pdftotext

Pairs that agree are kept as well as pairs that do not. A difference is a question, never a finding.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from pdf_text import pdf_text

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / 'data' / 'accounts' / 'two-records.json'


def load():
    return json.loads(FILE.read_text())


def inr(n):
    s = str(n)
    return s if len(s) < 4 else re.sub(r'(?<=\d)(?=(\d\d)+$)', ',', s[:-3]) + ',' + s[-3:]


def check(d=None, quiet=False):
    d = d or load()
    bad, n = [], 0

    def need(ok, msg):
        nonlocal n
        n += 1
        if not ok:
            bad.append(msg)
    for k, s in d['sources'].items():
        need(s['url'].startswith('https://') and s['publisher'] and s['note'], f'{k}: no address, publisher or note')
        need(re.fullmatch('[0-9a-f]{64}', s.get('sha256', '')) or s.get('asOn') or s.get('date'), f'{k}: neither a fingerprint nor a date')
    r, s = d['water']['register'], d['water']['survey']
    need(0 <= r['actionTaken'] <= r['contaminated'] <= r['tested'], 'the register does not hold together')
    need(len({x['id'] for x in s['districts']}) == len(s['districts']) == 37, 'the survey should have 37 districts: all but Chennai')
    need('chennai' not in {x['id'] for x in s['districts']}, 'Chennai has no villages, so it cannot be in the survey')
    need(all(0 <= x['passed'] <= 100 and x['homes'] > 0 for x in s['districts']), 'a district result is out of range')
    need(min(x['passed'] for x in s['districts']) <= s['passed'] <= max(x['passed'] for x in s['districts']), 'the state result is outside its districts')
    m = d['water']['madurai2022']
    need(m['bacteriaTested'] is False and 0 < m['passed'] <= 100, 'Madurai 2022: the page says bacteria were not tested')
    need(d['roads']['plan']['safetyFundCrore'] > 0, 'road safety fund: no sum')
    g = d['gas']
    need(0 < g['announced'] <= g['promised'], 'gas: the numbers do not fit')
    b = d['roads']
    need(b['byYear'][str(b['ncrb']['year'])] == b['ncrb']['road'], 'road deaths: the page says the two records agree, and they do not')
    need(b['ncrb']['allTraffic'] > b['ncrb']['road'], 'all traffic deaths must include road deaths')
    if not quiet:
        print(f'checks: {n}, problems: {len(bad)}', *bad, sep='\n - ')
    return bad, n


def verify(survey, morth, ncrb, madurai):
    d, bad = load(), []
    pages = {}
    for key, path in (('survey', survey), ('morth', morth), ('ncrb', ncrb), ('madurai2022', madurai)):
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != d['sources'][key]['sha256']:
            bad.append(f'{key}: this is not the file the figures were read from')
        pages[key] = pdf_text(path).split('\f')

    def on(key, page, pattern, what):
        if not re.search(pattern, pages[key][page - 1], re.M):
            bad.append(f'{what}: not on p. {page} of {key}')
    s = d['water']['survey']
    on('survey', s['page'], rf"76%\s+{re.escape(str(s['passed']))}%", 'state result')
    for x in s['districts']:
        part = pages['survey'][x['page'] - 1]
        part = part.split('Household District Wise')[1] if x['page'] == 27 else part.split('5.2.5')[0]
        if not re.search(rf"^ ?{x['printed']}\s+{x['passed']:.1f}%", part, re.M):
            bad.append(f"{x['printed']}: result not on p. {x['page']}")
        on('survey', s['homesPage'], rf"^ ?{x['printed']}\s+{x['homes']}\s+0$", x['printed'] + ' homes')
    m = d['water']['madurai2022']
    on('survey', s['changesPage'], r'third-party NABL[\s\S]*not directly comparable with previous rounds', 'what changed')
    on('survey', s['boardPage'], r'TWAD Board at the state level', 'the board')
    on('madurai2022', m['page'], rf"Not Potable\s+{m['passed']}%[\s\S]*Nh={m['homes']}", 'Madurai 2022 result')
    on('madurai2022', m['testsPage'], r'Bacteriological Test \(Absence\)\s+Not tested', 'Madurai 2022 bacteria test')
    b = d['roads']
    on('morth', b['morthPage'], r'Tamil Nadu\s+' + r'\s+'.join(inr(v) for v in b['byYear'].values()), 'road deaths by year')
    on('ncrb', b['ncrb']['roadPage'], rf"ROAD ACCIDENT DEATHS {b['ncrb']['year']}[\s\S]*Tamil Nadu[\s\S]*Kerala\s+{inr(b['ncrb']['road'])}", 'road deaths')
    on('ncrb', b['ncrb']['allTrafficPage'], rf"Tamil Nadu \({inr(b['ncrb']['allTraffic'])}", 'all traffic deaths')
    print(f"{len(s['districts'])} districts and 2 road records read against the files, problems: {len(bad)}", *bad, sep='\n - ')
    return bad


def block():
    return load()


if __name__ == '__main__':
    sys.exit(1 if (verify(*sys.argv[2:6]) if sys.argv[1] == 'verify' else check()[0]) else 0)
