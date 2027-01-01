#!/usr/bin/env python3
"""Audited spending against the grant, by department: CAG Appropriation Accounts, Summary of Appropriation Accounts.

Each grant has a voted and a charged line, with grant and expenditure for revenue, capital and loans (columns 2-7)
and saving or excess (columns 8-13) on the facing page. The book prints rupees in thousands; this file stores crore.

  python3 scripts/appropriation.py extract --pdf ../source-pdfs/cag-appropriation-accounts/AA_2024-25.pdf
  python3 scripts/appropriation.py check
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import finance_accounts as fa

OUT = ROOT / 'data' / 'accounts' / 'appropriation-2024-25.json'
URL = 'https://cag.gov.in/uploads/state_accounts_report/account-report-Appropriation-Accounts-2024-25-0699856fc64fc22-37231673.pdf'
SOURCE = 'cag-tn-appropriation-accounts-2024-25'
COLS = ('revenue', 'capital', 'loan')
CELL = re.compile(r'^(?:[\d,]+|\.\.|,,)$')
PCT = re.compile(r'^(?:\d+\.\d{2}|\.\.)$')


def th(c):   # thousands, as printed, to crore
    return 0.0 if c in ('..', ',,') else round(int(c.replace(',', '')) / 10000, 4)


def split(line):
    return [x for x in re.split(r'\s+', line.strip()) if x]


SPECIAL = (('Debt Charges', 'D1', 'Debt charges (interest)'), ('Public Debt', 'D2', 'Public debt repayment'))


def left(page, pno, totals=None):
    """Grant lines: name, voted or charged, grant and expenditure for revenue, capital, loan."""
    rows, grant = [], None
    for line in page.split('\n'):
        t = re.match(r'^\s*(Total Voted|Total Charged|Grand Total)\s+(.*)$', line)
        if t and totals is not None:
            cells = split(t.group(2))
            if len(cells) == 6 and all(CELL.match(c) for c in cells):
                totals[t.group(1)] = {'grantAmt': dict(zip(COLS, map(th, cells[:3]))), 'spent': dict(zip(COLS, map(th, cells[3:]))), 'page': pno}
            continue
        sp = next((x for x in SPECIAL if line.strip().startswith(x[0])), None)
        if sp:
            grant = {'no': sp[1], 'name': sp[2], 'nameExtra': []}
            line = line.replace(sp[0], '', 1).replace('-', ' ', 1)
        m = re.match(r'^\s*(\d{1,3})\.\s+(.*?)\s{2,}(Voted|Charged)\s+(.*)$', line) or re.match(r'^\s*()(.*?)\s*(Voted|Charged)\s+(.*)$', line)
        if not m:
            if grant and not str(grant['no']).startswith('D') and not re.search(r'\d', line) and line.strip() and not re.search(r'SUMMARY|Appropriation|Number and|Name of|\(\d\)|Revenue', line):
                grant['nameExtra'].append(line.strip())
            continue
        no, name, kind, rest = m.groups()
        cells = split(rest)
        if len(cells) != 6 or not all(CELL.match(c) for c in cells):
            continue
        if no:
            grant = {'no': int(no), 'name': name.strip(), 'nameExtra': []}
        if not grant:
            continue
        if name.strip() and not no and not sp and not str(grant['no']).startswith('D'):
            grant['nameExtra'].append(name.strip())
        rows.append({'grant': grant, 'kind': kind.lower(), 'grantAmt': dict(zip(COLS, map(th, cells[:3]))), 'spent': dict(zip(COLS, map(th, cells[3:]))), 'page': pno})
    return rows


def right(page, totals=None):
    """Facing page: saving and excess for revenue, capital, loan, then six percentage columns."""
    out, tail = [], []
    for line in page.split('\n'):
        cells = split(line)
        if cells and len(cells) in (3, 6) and all(CELL.match(c) for c in cells) and any(c not in ('..', ',,') for c in cells):
            tail.append(cells)
    if totals is not None and len(tail) == 3:   # Total Voted, Total Charged, Grand Total: saving (and excess where printed)
        for key, cells in zip(('Total Voted', 'Total Charged', 'Grand Total'), tail):
            totals.setdefault(key, {})['saving'] = dict(zip(COLS, map(th, cells[:3])))
            totals[key]['excess'] = dict(zip(COLS, map(th, cells[3:6]))) if len(cells) == 6 else dict.fromkeys(COLS, 0.0)
    for line in page.split('\n'):
        cells = split(line)
        if 9 <= len(cells) < 12 and all(c == '..' for c in cells):   # a line of nil cells can print with one fewer column
            cells = ['..'] * 12
        if len(cells) == 12 and all(CELL.match(c) for c in cells[:6]) and all(PCT.match(c) for c in cells[6:]):
            out.append({'saving': dict(zip(COLS, map(th, cells[:3]))), 'excess': dict(zip(COLS, map(th, cells[3:6]))),
                        'pct2023_24': {'revenue': cells[6], 'capital': cells[8], 'loan': cells[10]}, 'pct2024_25': {'revenue': cells[7], 'capital': cells[9], 'loan': cells[11]}})
    return out


def extract(pdf):
    pdf = Path(pdf)
    ps = fa.pages(pdf)
    rows, totals = [], {}
    for i, p in enumerate(ps[:40]):
        head = re.sub(r'\s+', ' ', p[:600])
        if 'SUMMARY OF' in head and 'Number and' in p and i + 1 < len(ps):
            L, R = left(p, i + 1, totals), right(ps[i + 1], totals)
            if len(L) != len(R):
                raise SystemExit(f'page {i + 1}: {len(L)} grant lines but {len(R)} saving lines on the facing page')
            for a, b in zip(L, R):
                rows.append({**a, **b, 'savingPage': i + 2})
    grants = {}
    for r in rows:
        g = r.pop('grant')
        e = grants.setdefault(str(g['no']), {'no': g['no'], 'name': ' '.join([g['name']] + g['nameExtra']).replace('  ', ' '), 'lines': {}})
        e['lines'][r['kind']] = r
    grand = None   # the last summary page prints the grand totals: voted, charged and both, for grant, expenditure and saving
    doc = {'fy': '2024-25', 'source': SOURCE, 'url': URL, 'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(), 'unit': 'Rs crore (book prints thousands)',
           'publisher': 'Comptroller and Auditor General of India; Principal Accountant General (A&E), Tamil Nadu',
           'note': 'Grants and appropriations are gross; expenditure here is gross and differs from the net figures in the Finance Accounts by recoveries. Exception stated by the CAG: grants 21, 39 and 40 carry suspense heads with net provision, so their expenditure is net.',
           'netGrants': [21, 39, 40], 'netGrantsPage': 22,
           'grants': sorted((g for g in grants.values() if isinstance(g['no'], int)), key=lambda g: g['no']),
           'appropriations': [g for g in grants.values() if not isinstance(g['no'], int)], 'totals': totals, 'stated': notes(ps)}
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    return doc


def grant_list(lines):
    """Grant numbers under REVENUE / CAPITAL / LOANS and Voted / Charged headings, as the CAG lists them."""
    out, part, kind = [], None, 'voted'
    for line in lines:
        t = line.strip()
        m = re.match(r'^(REVENUE|CAPITAL|LOANS?)\b(?:\s*\((Voted|Charged)\))?', t)
        if m:
            part, kind = m.group(1).rstrip('S').lower().replace('loan', 'loan'), (m.group(2) or 'Voted').lower()
            continue
        if re.match(r'^(Voted|Charged):?$', t):
            kind = t.rstrip(':').lower()
            continue
        g = re.match(r'^(\d{2})\s+\S', t)
        if g and part:
            out.append({'grant': int(g.group(1)), 'part': part, 'kind': kind})
    return out


def notes(ps):
    """What the CAG states in the summary: surrender above saving, persistent saving, and the reconciliation to the Finance Accounts."""
    out = {}
    for i, p in enumerate(ps[:40]):
        flat = re.sub(r'\s+', ' ', p)
        if 'surrendered during the year was in excess of the ultimate saving' in flat:
            lines = p.split('\n')
            j = next(k for k, l in enumerate(lines) if l.strip().startswith('Grants'))
            nxt = ps[i + 1].split('\n')
            stop = next((k for k, l in enumerate(nxt) if 'In respect of the following schemes' in l), len(nxt))
            out['surrenderAboveSaving'] = {'page': i + 1, 'cagWords': 'the amount surrendered during the year was in excess of the ultimate saving / excess, resulting in the assessment of the requirement not having been made properly',
                                           'grants': grant_list(lines[j + 1:] + nxt[:stop])}
        if 'which led to unauthorised expenditure' in flat or 'New Service/New Instrument of Service' in flat:
            sec, items = None, {'unauthorised': [], 'newService': []}
            printed = {}
            for l in p.split('\n'):
                if 'unauthorised expenditure' in l:
                    sec = 'unauthorised'
                elif 'New Service' in l and 'Rules' in l:
                    sec = 'newService'
                m = re.match(r'^\s*(\d{2})\s+(\d{4}\.\d{2}\.\d{3}\s*[A-Z]{1,3}(?:\s*\(C\))?)\s+([\d.]+)(?:\s+([\d.]+))?\s*\*?\s*$', l)
                t = re.match(r'^\s*Total\s+([\d.]+)(?:\s+([\d.]+))?\s*$', l)
                if m and sec:
                    items[sec].append({'grant': int(m.group(1)), 'head': re.sub(r'\s+', ' ', m.group(2)), 'lakh': float(m.group(4) or m.group(3)),
                                       **({'provisionLakh': float(m.group(3))} if m.group(4) else {})})
                elif t and sec:
                    printed[sec] = float(t.group(2) or t.group(1))
            out['withoutAuthority'] = {'page': i + 1, 'unit': 'Rs lakh', 'items': items, 'printedTotal': printed,
                                       'cagWords': {'unauthorised': 'expenditure was incurred without provision / reappropriation or after withdrawal of provision through reappropriation, which led to unauthorised expenditure',
                                                    'newService': 'Failure to observe the prescribed procedure had led to incurring of the expenditure on the schemes without the authority of the Legislature.'}}
        if 'Persistent saving occurred for more than 5 years' in flat:
            out['persistentSaving'] = {'page': i + 1, 'cagWords': 'Persistent saving occurred for more than 5 years under the following Grants/Appropriations', 'grants': grant_list(p.split('\n'))}
        if 'reconciliation between the total expenditure according to the Appropriation Accounts' in flat:
            six = [split(l)[-6:] for l in p.split('\n') if len(split(l)) >= 6 and all(CELL.match(c) for c in split(l)[-6:])]
            if len(six) >= 3:
                name = ('voted', 'charged')
                rows = [{k: dict(zip(COLS, map(th, r[3 * n:3 * n + 3]))) for n, k in enumerate(name)} for r in six[:3]]
                out['toFinanceAccounts'] = {'page': i + 1, 'gross': rows[0], 'recoveries': rows[1], 'net': rows[2]}
    return out


TOL = 0.0002   # crore: one thousand rupees, the book's own rounding unit


def check(doc=None, quiet=False):
    doc = doc or json.loads(OUT.read_text())
    problems, n = [], 0
    nos = [g['no'] for g in doc['grants']]
    if nos != list(range(1, max(nos) + 1)):
        problems.append(f'grant numbers not contiguous: missing {sorted(set(range(1, max(nos) + 1)) - set(nos))}')
    for g in doc['grants']:
        if 'voted' not in g['lines']:
            problems.append(f'grant {g["no"]}: no voted line')
        for kind, r in g['lines'].items():
            for c in COLS:
                n += 1
                gap = round(r['grantAmt'][c] - r['spent'][c], 4)
                if abs(gap - (r['saving'][c] - r['excess'][c])) > TOL:
                    problems.append(f'grant {g["no"]} {kind} {c}: grant {r["grantAmt"][c]} less spent {r["spent"][c]} is not saving {r["saving"][c]} less excess {r["excess"][c]}')
    T = doc.get('totals', {})
    if set(T) != {'Total Voted', 'Total Charged', 'Grand Total'} or any('saving' not in v or 'grantAmt' not in v for v in T.values()):
        problems.append('printed totals not read')
    else:
        everything = doc['grants'] + doc['appropriations']
        for key, kind in (('Total Voted', 'voted'), ('Total Charged', 'charged')):
            for field in ('grantAmt', 'spent', 'saving'):
                for c in COLS:
                    n += 1
                    got = round(sum(g['lines'].get(kind, {}).get(field, {}).get(c, 0) for g in everything), 4)
                    if abs(got - T[key][field][c]) > 0.0002 * len(everything):
                        problems.append(f'{key} {field} {c}: lines add to {got:,.4f}, printed {T[key][field][c]:,.4f}')
        for field in ('grantAmt', 'spent', 'saving'):
            for c in COLS:
                n += 1
                if abs(T['Total Voted'][field][c] + T['Total Charged'][field][c] - T['Grand Total'][field][c]) > 0.0002:
                    problems.append(f'Grand Total {field} {c} is not voted plus charged')
    st = doc.get('stated', {})
    rec = st.get('toFinanceAccounts')
    if not rec:
        problems.append('reconciliation to the Finance Accounts not read')
    else:
        for c in COLS:   # gross less recoveries is net, and gross equals the printed totals
            for k in ('voted', 'charged'):
                n += 1
                if abs(rec['gross'][k][c] - rec['recoveries'][k][c] - rec['net'][k][c]) > 0.0002:
                    problems.append(f'reconciliation {k} {c}: gross less recoveries is not net')
                if T and abs(rec['gross'][k][c] - T['Total ' + k.title()]['spent'][c]) > 0.0002:
                    problems.append(f'reconciliation {k} {c}: gross is not the printed total')
        acc = json.loads(fa.OUT.read_text())
        v2 = next(b for b in acc['books'] if b['fy'] == doc['fy'])
        for c, key in (('revenue', 'revenueExpenditure'), ('capital', 'capitalExpenditure')):
            n += 1
            net = rec['net']['voted'][c] + rec['net']['charged'][c]
            if abs(net - v2[key]['printedTotal']['cur']) > 0.05:   # the CAG notes rounding differences
                problems.append(f'net {c} {net:,.2f} differs from the Finance Accounts total {v2[key]["printedTotal"]["cur"]:,.2f}')
    wa = st.get('withoutAuthority')
    if not wa or set(wa['printedTotal']) != {'unauthorised', 'newService'}:
        problems.append('spending without authority not read')
    else:
        for k in ('unauthorised', 'newService'):
            n += 1
            if not wa['items'][k] or abs(sum(x['lakh'] for x in wa['items'][k]) - wa['printedTotal'][k]) > 0.011:
                problems.append(f'without authority {k}: items do not add to the printed total {wa["printedTotal"][k]}')
    for key in ('surrenderAboveSaving', 'persistentSaving'):
        if not st.get(key, {}).get('grants'):
            problems.append(f'{key} list not read')
    if not quiet:
        print(f'grants: {len(doc["grants"])}, cells checked: {n}, problems: {len(problems)}')
        for p in problems[:20]:
            print('  PROBLEM', p)
    return problems, {'grants': len(doc['grants']), 'cellsChecked': n}


def block(doc=None):
    """What the site shows: each grant's provision, gross spending and unspent amount, with the CAG's own lists."""
    doc = doc or json.loads(OUT.read_text())
    problems, rep = check(doc, quiet=True)
    st = doc['stated']
    persist = {(x['grant'], x['part']) for x in st['persistentSaving']['grants'] if x['kind'] == 'voted'}
    surr = {(x['grant'], x['part']) for x in st['surrenderAboveSaving']['grants']}
    rows = []
    for g in doc['grants']:
        v = g['lines']['voted']
        r = {'no': g['no'], 'name': g['name'], 'page': v['page'], 'savingPage': v['savingPage']}
        for c in COLS:
            r[c] = {'provision': v['grantAmt'][c], 'spent': v['spent'][c], 'unspent': round(v['saving'][c] - v['excess'][c], 4),
                    'unspentPct': None if not v['grantAmt'][c] else round(100 * (v['saving'][c] - v['excess'][c]) / v['grantAmt'][c], 1),
                    'cagPct2024_25': v['pct2024_25'][c], 'cagPct2023_24': v['pct2023_24'][c],
                    'persistentSaving': (g['no'], c) in persist, 'surrenderAboveSaving': (g['no'], c) in surr}
        rows.append(r)
    T = doc['totals']
    return {'fy': doc['fy'], 'source': doc['source'], 'unit': 'Rs crore', 'grants': rows,
            'totals': {k: {f: T[k][f] for f in ('grantAmt', 'spent', 'saving', 'excess')} for k in T}, 'totalsPage': T['Grand Total']['page'],
            'stated': {**{k: {kk: vv for kk, vv in st[k].items() if kk != 'grants'} for k in ('surrenderAboveSaving', 'persistentSaving', 'toFinanceAccounts')}, 'withoutAuthority': st['withoutAuthority']},
            'netGrants': doc['netGrants'], 'netGrantsPage': doc['netGrantsPage'],
            'note': doc['note'],
            'meaning': 'An unspent amount is provision that was not used. This table does not say why. Other pages of the book give reasons for some items. A project may have stalled, prices may have come in lower, a scheme may have started late, or the estimate may have been too high. It is a prompt to ask, not a finding.',
            'reconciliation': {**rep, 'problems': problems}}


def sources():
    d = json.loads(OUT.read_text())
    return {d['source']: {'id': d['source'], 'title': 'Appropriation Accounts 2024-25, Government of Tamil Nadu', 'publisher': d['publisher'], 'url': d['url'],
                          'sha256': d['sha256'], 'period': d['fy'], 'confidence': 'OPENED',
                          'note': 'Audited accounts. Summary of Appropriation Accounts read from the PDF text layer by scripts/appropriation.py. Page numbers are PDF pages.'}}


def main(argv):
    if len(argv) >= 2 and argv[1] == 'extract':
        extract(argv[argv.index('--pdf') + 1])
    return 1 if check()[0] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
