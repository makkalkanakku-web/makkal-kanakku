#!/usr/bin/env python3
"""The auditor's waiting lists in six State Finances Audit Reports (2019-20 to 2024-25).

The point is direction, so each change in how a list was counted is stored as a break, with the auditor's own words.
Figures on two sides of a break must not be compared. Missing tables stay missing. The 2024-25 figures are not read
again here: they come from audit-followup.json. The 2018-19 report is a scan with no text and is not used.

  python3 scripts/audit_history.py extract --dir ../source-pdfs/cag-sfar
  python3 scripts/audit_history.py check
"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import audit_followup as af

OUT = ROOT / 'data' / 'accounts' / 'audit-history.json'
BASE = 'https://cag.gov.in/uploads/download_audit_report/'
LAST = '2024-25'
FYS = ['2019-20', '2020-21', '2021-22', '2022-23', '2023-24']
URLS = {'2019-20': BASE + '2021/SFAR%20-%202019-20-061dbff08d26f09.85133312.pdf',
        '2020-21': BASE + '2021/State-Finances-English-Report_webhosting-0635289b1e818a4.30600857.pdf',
        '2021-22': BASE + '2022/Report-No-1-of-2023-SFAR-2021-22-English-064427b15354d25.22521160.pdf',
        '2022-23': BASE + '2023/Report-No-2-of-2024-SFAR-English-0675955f21ba460.87039330.pdf',
        '2023-24': af.PREV_URL}
REPORT = {'2019-20': 'No. 4 of 2021', '2020-21': 'No. 1 of 2022', '2021-22': 'No. 1 of 2023', '2022-23': 'No. 2 of 2024', '2023-24': 'No. 2 of 2025'}
UC = {'2019-20': '4.3', '2020-21': '4.3', '2021-22': '4.3', '2022-23': '4.4', '2023-24': '4.4'}
TA = {'2019-20': '4.4', '2020-21': '4.5', '2021-22': '4.5', '2022-23': '4.5', '2023-24': '4.5'}
BO = {'2019-20': '4.6', '2020-21': '4.10', '2021-22': '4.10', '2022-23': '4.15', '2023-24': '4.15'}
LO = {'2019-20': ('4.8', '4.9'), '2020-21': ('4.11', '4.12'), '2021-22': ('4.12', '4.13'), '2022-23': ('4.16', '4.17'), '2023-24': ('4.16', '4.17')}
AMT = r'([\d,]+\.\d+)'


def flat(s):
    return re.sub(r'\s+', ' ', s).strip()


def sid(fy):
    return 'cag-tn-sfar-' + fy


def table(b, title, pattern):
    """Lines below a table title that match, up to the total line. Returns the PDF page and the matches."""
    hits = [(i, k) for i, p in enumerate(b.pages) for k, l in enumerate(p.split('\n')) if re.match(title, flat(l))]
    if len(hits) != 1:
        raise SystemExit(f'{title!r}: {len(hits)} tables')
    i, k = hits[0]
    out = []
    for l in b.pages[i].split('\n')[k + 1:]:
        m = re.match(pattern, flat(l))
        if m:
            out.append(m)
        if re.match(r'Total\b', flat(l)):
            break
    return i + 1, out


def one(b, pattern):
    """A sentence found once in the body of the report (the executive summary repeats some)."""
    hits = [(i + 1, m) for i, p in enumerate(b.flat) for m in re.finditer(pattern, p) if i > 20]
    if len(hits) != 1:
        raise SystemExit(f'{pattern[:60]!r}: {len(hits)} matches')
    return hits[0]


def counted(ms, scale=1):
    rows = [{'n': int(m['n'].replace(',', ''))} | ({'amount': af.num(m['a'])} if m.groupdict().get('a') else {}) for m in ms]
    return rows


def read(fy, b):
    d = {}
    pg, m = table(b, rf'Table {re.escape(UC[fy])}: Year wise', rf'(?:(?P<y>\d{{4}}-\d\d) |Total )?(?P<n>\d+) (?P<a>{AMT[1:-1]})\b')
    ownyear = next(x for x in m if x['y'] == fy)
    d['utilisation'] = {'page': pg, 'rows': counted(m), 'sameYear': {'n': int(ownyear['n']), 'amount': af.num(ownyear['a'])}}
    pg, m = table(b, rf'Table {re.escape(TA[fy])}: Age-wise analysis of advances', rf'(?:\d (?:More|Less) .*?years?|Total) (?P<n>[\d,]+) (?P<a>{AMT[1:-1]})$')
    d['advances'] = {'page': pg, 'rows': counted(m)}
    pg, m = table(b, rf'Table {re.escape(BO[fy])}: Age-wise analysis of arrears of Accounts', r'(?:\d (?:Upto|More|Five) .*?(?:years?|above)|Total) (?P<n>\d+)$')
    q, s = one(b, r'The Annual Accounts of (\d+) [Ii]nstitutions/[Bb]odies due upto [\d-]+ were not received \((August \d{4})\)')
    d['bodies'] = {'page': pg, 'rows': counted(m), 'said': int(s[1]), 'when': s[2]}
    pg, m = table(b, rf'Table {re.escape(LO[fy][0])}: Age Profile', rf'(?:0 ?[-–] ?5|6 ?[-–] ?10|11 ?[-–] ?15|16 ?[-–] ?20|21 and above|Total) (?P<n>\d+) (?P<a>{AMT[1:-1]})$')
    q, r = table(b, rf'Table {re.escape(LO[fy][1])}: Reasons for pendency', rf'(?:.*? )?(?P<n>\d+) (?P<a>{AMT[1:-1]})$')
    d['losses'] = {'page': pg, 'reasonsPage': q, 'printedUnit': 'lakh' if fy < '2022-23' else 'crore', 'rows': counted(m), 'reasons': counted(r)}
    if fy in ('2019-20', '2020-21'):
        pg, m = table(b, r'Table 2\.7: Arrears of revenue', rf'(?:\d (?P<l>.*?)|Total) (?P<a>{AMT[1:-1]}) (?:{AMT[1:-1]}|--)$')
        d['arrears'] = {'page': pg, 'rows': [{'label': x['l'] or 'Total', 'amount': af.num(x['a'])} for x in m]}
    if fy in ('2022-23', '2023-24'):
        pg, m = table(b, r'Table 2\.24: Department-wise profile of incomplete', rf'(?:Buildings|Irrigation|Roads and Bridges|Others|Total) (?P<n>\d+) (?P<a>{AMT[1:-1]}) {AMT}$')
        lines = b.pages[pg - 1].split('\n')
        i = next(k for k, l in enumerate(lines) if 'Table 2.25 Age-wise' in flat(l))
        ages = [re.match(r'[<>] \d years? (\d+|--) ([\d,.]+|--) ', flat(l)) for l in lines[i:]]
        d['projects'] = {'page': pg, 'rows': counted(m), 'ages': [{'n': int(af.num(a[1])), 'amount': af.num(a[2])} for a in ages if a]}
    if fy == '2023-24':
        q, a = one(b, r'Out of (\d+) paragraphs/reviews pending for discussion, (\d+) paragraphs/reviews were selected for discussion')
        _, c = one(b, r'out of which (\d+) paragraphs/reviews have been discussed \(as of (August 2024)\)')
        d['pac'] = {'page': q, 'pending': int(a[1]), 'selected': int(a[2]), 'discussed': int(c[1]), 'when': c[2]}
    else:
        q, a = one(b, r'As of (\w+ \d{4}), out of (\d+) paragraphs/reviews selected for discussion .*? (\d+) paragraphs/reviews have been discussed and (\d+) paragraphs/reviews are pending')
        d['pac'] = {'page': q, 'when': a[1], 'selected': int(a[2]), 'discussed': int(a[3]), 'pending': int(a[4])}
    return d


def extract(folder):
    folder = Path(folder)
    with ThreadPoolExecutor(6) as ex:
        books = dict(zip(FYS + [LAST], ex.map(lambda y: af.Book(folder / f'SFAR_{y}.pdf'), FYS + [LAST])))
    d = {'unit': 'Rs crore unless a table says lakh', 'editions': [{'fy': y, 'source': sid(y), 'url': URLS[y], 'report': REPORT[y], 'sha256': books[y].sha} for y in FYS],
         'years': {y: read(y, books[y]) for y in FYS}}

    def said(fy, pattern):
        q, m = one(books[fy], pattern)
        return {'fy': fy, 'page': q, 'text': m[0].replace('ofthe', 'of the')}  # the 2020-21 scan runs these two words together
    # A break sits before the year named in `from`. `why` is this site's one-line reading of the auditor's words in `said`.
    d['breaks'] = {
        'utilisation': [
            {'from': '2020-21', 'why': 'The time allowed changed from 18 months to the end of June in the next year.', 'said': [said('2019-20', r'within 18 months from the date of release of the grants, unless specified otherwise'), said('2020-21', r'by the end of June for the grant received upto March of ?the previous financial year')]},
            # 2022-23 says 15 months, which is the same end-of-June rule in other words: no break there.
            {'from': '2023-24', 'why': 'The time allowed was fixed at 12 months.', 'said': [said('2023-24', r'12 months has been fixed as timeline for submission of Utilisation Certificate')]},
            {'from': LAST, 'why': 'The table is headed “UC due year” and stops at 2023–24. Earlier tables run up to the report’s own year.', 'said': [said(LAST, r'As of March 2025, 310 outstanding UCs amounting to ₹6,632\.30 crore became due for submission')]}],
        'losses': [{'from': '2022-23', 'why': 'The auditor reworked the cases of past years.', 'said': [said('2022-23', r'Based on information made available during 2022-23, the number and amount involved during past years have been reworked')]}],
        'projects': [{'from': LAST, 'why': 'The note on which projects are listed is worded differently. The report does not explain the lower count.', 'said': [said('2023-24', r'Only those projects scheduled to be completed before 31 March 2024 were included'), said(LAST, r'Only those projects whose target year of completion is mentioned as 2024 are included as per Appendix IX of Finance Accounts 2024-25')]}],
        'bodies': [{'from': LAST, 'why': 'The list stops at five years. The row for older delays, 26 bodies a year earlier, is not printed.', 'said': [said(LAST, r'there are 86 Institutions/Bodies whose Accounts were pending for the period ranging from 1 year to 5 years')]}],
        'pac': [{'from': '2023-24', 'why': 'The report prints 183 pending and 162 selected; earlier ones print only those selected.', 'said': [said('2023-24', r'Out of 183 paragraphs/reviews pending for discussion, 162 paragraphs/reviews were selected for discussion')]},
                {'from': LAST, 'why': 'The report prints 273 pending and 31 discussed, and does not say whether the 31 are part of the 273.', 'said': [{'fy': LAST, 'page': books[LAST].say(r'Out of 273 pending paragraphs.*?November 2025\)\.')['page'], 'text': books[LAST].say(r'Out of 273 pending paragraphs.*?November 2025\)\.')['text']}]}],
        'arrears': [{'from': LAST, 'why': 'The later table adds the Transport Department. The three reports in between print no such table that we found.', 'said': [said('2020-21', r'Arrears of revenue as on 31 March 2021 in some principal revenue heads are as given in Table 2\.7')]}],
        'advances': []}
    # What each report says about the year before it. The words must match the earlier report's own table.
    d['restated'] = []
    for fy, pat in [('2020-21', r'increased from (?P<n0>1,752) to (?P<n1>[\d,]+) and the unadjusted amount increased from ?\W? ?(?P<a0>[\d.]+) crore to ?\W? ?(?P<a1>[\d.]+) crore'),
                    ('2022-23', r'decreased from (?P<n0>1,649) in 2021-22 to (?P<n1>[\d,]+) in 2022-23\. And the unadjusted amount decreased from ₹(?P<a0>[\d.]+) crore in 2021-22 to ₹(?P<a1>[\d.]+) crore'),
                    ('2023-24', r'1,649 in 2021-22, (?P<n0>\d+) in 2022-23 and (?P<n1>\d+) in 2023-24\. The unadjusted amount decreased from ₹317\.81 crore in 2021-22 to ₹(?P<a0>[\d.]+) crore in 2022-23 and further to ₹(?P<a1>[\d.]+) crore')]:
        q, m = one(books[fy], pat)
        d['restated'].append({'fy': fy, 'page': q, 'before': [af.num(m['n0']), af.num(m['a0'])], 'now': [af.num(m['n1']), af.num(m['a1'])]})
    n = ' '.join(books['2021-22'].flat)
    m = re.search(r'(2,076) in 2020-21 to (1,649) in 2021-22\. And the unadjusted amount decreased from ₹ ?(612\.26) crore in 2020-21 to ₹ ?(317\.81) crore', n)
    d['restated'].append({'fy': '2021-22', 'page': 124, 'before': [af.num(m[1]), af.num(m[3])], 'now': [af.num(m[2]), af.num(m[4])]})
    d['restated'].sort(key=lambda r: r['fy'])
    d['auditorSays'] = {'advances': said('2023-24', r'The unadjusted amount decreased from ₹317\.81 crore in 2021-22 to ₹296\.97 crore in 2022-23 and further to ₹216\.46 crore in 2023-24\.'),
                        'projects': said('2023-24', r'The number of incomplete projects has significantly increased to 732 this year, compared to 167 in the previous year\.')}
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n')


def check(d=None, quiet=False):
    d = d or json.loads(OUT.read_text())
    P, n = [], 0

    def eq(name, a, b, tol=0.006):
        nonlocal n
        n += 1
        if abs(a - b) > tol:
            P.append(f'{name}: {a:,.2f} against {b:,.2f}')

    def adds(name, rows, want, keys, tol=0.011):
        eq(f'{name}: lines read', len(rows), want)
        for k in keys:
            eq(f'{name} {k}', sum(r[k] for r in rows[:-1]), rows[-1][k], tol)

    eq('editions', len(d['years']), 5)
    lines = {'2019-20': 4, '2020-21': 4, '2021-22': 4, '2022-23': 7, '2023-24': 7}
    for fy, y in d['years'].items():
        adds(f'{fy} certificates', y['utilisation']['rows'], lines[fy], ('n', 'amount'))
        adds(f'{fy} advances', y['advances']['rows'], 5, ('n', 'amount'))
        adds(f'{fy} bodies', y['bodies']['rows'], 5, ('n',))
        eq(f'{fy} bodies: sentence and table', y['bodies']['said'], y['bodies']['rows'][-1]['n'])
        L = y['losses']
        adds(f'{fy} losses', L['rows'], 6, ('n', 'amount'))
        adds(f'{fy} loss reasons', L['reasons'], 6, ('n', 'amount'))
        eq(f'{fy} loss tables agree on cases', L['rows'][-1]['n'], L['reasons'][-1]['n'])
        eq(f'{fy} loss tables agree on money', L['rows'][-1]['amount'] / (100 if L['printedUnit'] == 'lakh' else 1), L['reasons'][-1]['amount'])
        if 'arrears' in y:
            adds(f'{fy} arrears', y['arrears']['rows'], 5, ('amount',))
        if 'projects' in y:
            adds(f'{fy} projects', y['projects']['rows'], 5, ('n', 'amount'))
            for k in ('n', 'amount'):
                eq(f'{fy} project tables agree on {k}', sum(a[k] for a in y['projects']['ages']), y['projects']['rows'][-1][k], 0.011)
        if fy != '2023-24':
            eq(f'{fy} committee: selected less discussed', y['pac']['selected'] - y['pac']['discussed'], y['pac']['pending'])
    eq('restatements read', len(d['restated']), 4)
    for r in d['restated']:
        old, new = d['years'][FYS[FYS.index(r['fy']) - 1]]['advances']['rows'][-1], d['years'][r['fy']]['advances']['rows'][-1]
        for name, want, row in (('before', r['before'], old), ('now', r['now'], new)):
            eq(f'{r["fy"]} advances {name}, cases', want[0], row['n'])
            eq(f'{r["fy"]} advances {name}, money', want[1], row['amount'])
    F = json.loads(af.OUT.read_text())
    # The 2023-24 edition is read by both scripts, so it must be the same file.
    n += 1
    if d['editions'][-1]['sha256'] != F['previous']['sha256']:
        P.append('2023-24 report differs from the one audit_followup.py read')
    if not quiet:
        print(f'figures checked: {n}, problems: {len(P)}')
        for p in P:
            print('  PROBLEM', p)
    return P, {'checked': n}


ORDER = ['advances', 'losses', 'utilisation', 'projects', 'bodies', 'arrears', 'pac']


def block(d=None):
    """Six year-ends per list. `run` numbers the stretches that were counted the same way."""
    d = d or json.loads(OUT.read_text())
    problems, rep = check(d, quiet=True)
    F = json.loads(af.OUT.read_text())
    src = {y: sid(y) for y in FYS} | {LAST: F['source']}
    now = {'utilisation': F['utilisation'], 'advances': F['advances'], 'bodies': F['bodies'], 'losses': F['losses'], 'arrears': F['arrears']}
    lists = {}
    for key in ORDER:
        cuts = [b['from'] for b in d['breaks'][key]]
        pts = []
        for fy in FYS + [LAST]:
            y = d['years'].get(fy, {}).get(key)
            p = {'fy': fy, 'source': src[fy], 'run': sum(fy >= c for c in cuts)}
            if key == 'pac':
                q = F['pac'] | {'when': 'November 2025'} if fy == LAST else y
                p |= {'page': q['page'], 'when': q['when'], 'discussed': q['discussed'], 'of': q.get('selected', q['pending'])}
            elif key == 'projects' and fy == LAST:
                t = F['projects']['byYear'][-1]
                p |= {'page': F['projects']['page'], 'n': t['n'], 'amount': t['estimated']}
            elif fy == LAST or y:
                q = now[key] if fy == LAST else y
                t = q['rows'][-1]
                p |= {'page': q['page']} | {k: t[k] for k in ('n', 'amount') if k in t}
                if key == 'losses' and fy != LAST:
                    p['amount'] = y['reasons'][-1]['amount']
                    p['page'] = y['reasonsPage']
                if key == 'bodies' and fy != LAST:
                    p['when'] = y['when']
                if key == 'utilisation' and fy != LAST:
                    p['sameYear'] = y['sameYear']
            else:
                p['missing'] = True
            pts.append(p)
        lists[key] = {'points': pts, 'breaks': [{**b, 'said': [{**s, 'source': src[s['fy']]} for s in b['said']]} for b in d['breaks'][key]]}
    says = {k: {**v, 'source': src[v['fy']]} for k, v in d['auditorSays'].items()}
    return {'order': ORDER, 'lists': lists, 'auditorSays': says, 'reconciliation': {**rep, 'problems': problems}}


def sources():
    d = json.loads(OUT.read_text())
    return {e['source']: {'id': e['source'], 'title': f'State Finances Audit Report of the Comptroller and Auditor General of India for the year ended 31 March 20{e["fy"][-2:]}, Government of Tamil Nadu (Report {e["report"]})',
                          'publisher': 'Comptroller and Auditor General of India', 'url': e['url'], 'sha256': e['sha256'], 'period': e['fy'], 'confidence': 'OPENED',
                          'short': f'CAG audit report {e["fy"]}', 'note': 'Read for the waiting lists in earlier years. Page numbers are PDF pages.'}
            for e in d['editions'] if e['fy'] != '2023-24'}


def main(argv):
    if len(argv) >= 2 and argv[1] == 'extract':
        extract(argv[argv.index('--dir') + 1])
    return 1 if check()[0] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
