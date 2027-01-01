#!/usr/bin/env python3
"""Fiscal rules as the CAG tests them: State Finances Audit Report (SFAR) 2024-25, Tables 1.2, 1.29 (last rows), 1.31, 1.32.

The site does not test the Tamil Nadu Fiscal Responsibility Act itself. It publishes the CAG's own table of
targets and achievements, and checks that table: each ratio against the CAG's GSDP, each amount against another
table in the same report, and the revenue deficit against the Finance Accounts already loaded.

  python3 scripts/fiscal_rules.py extract --pdf ../source-pdfs/cag-sfar/SFAR_2024-25.pdf
  python3 scripts/fiscal_rules.py check
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import finance_accounts as fa

OUT = ROOT / 'data' / 'accounts' / 'fiscal-rules.json'
SOURCE = 'cag-tn-sfar-2024-25'
URL = 'https://www.digitalreports.cag.gov.in/states/tamilnadu/Tamilnadu.pdf'
YEARS = [f'{y}-{str(y + 1)[2:]}' for y in range(2015, 2025)]
NUM = re.compile(r'^\(?-?[\d,]+(?:\.\d+)?\)?$')


def val(t):
    return float(t.strip('()').replace(',', ''))


def tail10(line):
    toks = re.sub(r'\(-\)\s*', '-', line).split()
    nums = [t for t in toks if NUM.match(t)]
    return nums[-10:] if len(nums) >= 10 and all(NUM.match(t) for t in toks[-10:]) else None


def find_page(ps, needle):
    return next(i for i, p in enumerate(ps) if needle in re.sub(r'\s+', ' ', p))


def rows10(page, start):
    lines = page.split('\n')
    j = next(k for k, l in enumerate(lines) if start in l)
    return [[val(t) for t in r] for r in (tail10(l) for l in lines[j:]) if r]


def extract(pdf):
    pdf = Path(pdf)
    ps = fa.pages(pdf)
    g = find_page(ps, 'Table 1.2: Trends in GDP and GSDP')
    gdp, gsdp, pci_in, pci_tn = rows10(ps[g], 'Table 1.2')[:4]
    t = find_page(ps, 'Table 1.31: Compliance with provisions of TNFR Act')
    r = rows10(ps[t], 'Table 1.31')
    if len(r) != 7:
        raise SystemExit(f'Table 1.31: expected 7 rows of 10 figures, found {len(r)}')
    rd, fd_target, fd, fd_pct, debt_target, debt, debt_pct = r
    o = find_page(ps, '13 Gross Fiscal Deficit')
    gfd = next([val(x) for x in tail10(l)] for l in ps[o].split('\n') if 'Gross Fiscal Deficit' in l and tail10(l))
    m = find_page(ps, 'Table 1.32: Actuals vis-à-vis projection in MTFP')
    mtfp = []
    for l in ps[m].split('\n'):
        x = re.match(r'^\s*(\d{1,2})\s+(.+?)\s{2,}([\d,.]+)\s+([\d,.]+)#?\s*(?:(\(-\))?\s*([\d.]+))?\s*$', l)
        if x:
            mtfp.append({'no': int(x.group(1)), 'item': re.sub(r'\s+', ' ', x.group(2)).strip(), 'projection': val(x.group(3)), 'actual': val(x.group(4)),
                         'variationPct': None if not x.group(6) else (-1 if x.group(5) else 1) * float(x.group(6))})
    flat = lambda i: re.sub(r'\s+', ' ', ps[i])
    said = {
        'targets': {'page': t + 1, 'text': re.search(r'As per the Tamil Nadu Fiscal Responsibility.*?off-budget borrowings\.', flat(t)).group(0)},
        'fiscalDeficit': {'page': t + 2, 'text': re.search(r'Though the State could not contain.*?encouraging trend\.', flat(t + 1)).group(0)},
        'revenueDeficit': {'page': t + 2, 'text': re.search(r'Audit observed that though the State had improved.*?onwards\.', flat(t + 1)).group(0)},
        'postAudit': {'page': o + 1, 'text': re.search(r'From Table 1\.30 above, it could be seen that, the post audit Revenue Deficit works out to.*?GSDP\)\.', flat(o)).group(0)},
        'offBudget': {'page': f'{o + 1}-{o + 2}', 'text': re.sub(r'\s*\d+\s+Chapter I – Overview of Finance of the State\s*', ' ',
                      re.search(r'However, if Off Budget Borrowings.*?3\.27 per cent\.', flat(o) + ' ' + flat(o + 1)).group(0))},
        'debtExcludes': {'page': t + 1, 'text': 'After excluding outstanding back-to-back loans received from GoI in lieu of GST compensation, since these are non-repayable by the State to the GoI.'},
    }
    doc = {'source': SOURCE, 'url': URL, 'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(), 'unit': 'Rs crore; ratios in per cent',
           'title': 'State Finances Audit Report of the Comptroller and Auditor General of India for the year ended 31 March 2025, Government of Tamil Nadu (Report No. 2 of 2026)',
           'years': YEARS,
           'gsdp': {'page': g + 1, 'values': dict(zip(YEARS, gsdp)), 'gdp': dict(zip(YEARS, gdp)), 'pciTN': dict(zip(YEARS, pci_tn)), 'pciIndia': dict(zip(YEARS, pci_in)),
                    'basis': 'Current prices, 2011-12 series, from MoSPI as printed by the CAG. 2022-23 final, 2023-24 first revised, 2024-25 provisional estimate: later revisions can change every ratio.'},
           'table131': {'page': t + 1, 'revenueDeficit': dict(zip(YEARS, rd)), 'fiscalDeficit': dict(zip(YEARS, fd)), 'fiscalDeficitPct': dict(zip(YEARS, fd_pct)),
                        'fiscalDeficitTargetPct': dict(zip(YEARS, fd_target)), 'liabilities': dict(zip(YEARS, debt)), 'liabilitiesPct': dict(zip(YEARS, debt_pct)),
                        'liabilitiesTargetPct': dict(zip(YEARS, debt_target))},
           'grossFiscalDeficitTable129': {'page': o + 1, 'values': dict(zip(YEARS, gfd))},
           'mtfp2024_25': {'page': m + 1, 'rows': mtfp},
           'said': said}
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    return doc


def accounts_rd():
    """Revenue deficit from the Finance Accounts already loaded: revenue spending less revenue receipts, printed totals, Rs crore."""
    acc = json.loads(fa.OUT.read_text())
    out = {}
    for b in acc['books']:
        for when, fy in (('cur', b['fy']), ('prev', b['previous'] if isinstance(b.get('previous'), str) else None)):
            if fy and fy not in out:
                out[fy] = round(b['revenueExpenditure']['printedTotal'][when] - b['receipts']['printedTotal'][when], 2)
    return out


def check(doc=None, quiet=False):
    doc = doc or json.loads(OUT.read_text())
    T, G, problems, n = doc['table131'], doc['gsdp']['values'], [], 0
    for y in doc['years']:
        for amt, pct in (('fiscalDeficit', 'fiscalDeficitPct'), ('liabilities', 'liabilitiesPct')):
            n += 1
            if abs(round(100 * T[amt][y] / G[y], 2) - T[pct][y]) > 0.011:
                problems.append(f'{y} {pct}: {T[amt][y]:,.0f} / GSDP {G[y]:,.0f} = {100 * T[amt][y] / G[y]:.2f}, table prints {T[pct][y]}')
        n += 1
        if T['fiscalDeficit'][y] != doc['grossFiscalDeficitTable129']['values'][y]:
            problems.append(f'{y} fiscal deficit differs between Table 1.31 and the deficit table')
    rd = accounts_rd()
    for y, v in rd.items():
        if y in T['revenueDeficit']:
            n += 1
            if abs(v - T['revenueDeficit'][y]) > 1.0:   # report rounds to the crore
                problems.append(f'{y} revenue deficit: Finance Accounts {v:,.2f}, CAG table {T["revenueDeficit"][y]:,.0f}')
    # Table 1.31's liability row is the CAG's own sum: public debt plus Public Account liabilities (Statement 6 total),
    # less GST-compensation back-to-back loans. Where those loans did not exist the two must agree; for 2024-25 the
    # difference must be the 3,437 crore the CAG states. Other differences are reported, not hidden.
    L = json.loads((ROOT / 'data' / 'accounts' / 'liabilities.json').read_text())
    liab_diff = {}
    for b in L['books']:
        y = b['fy']
        if y in T['liabilities']:
            n += 1
            diff = round(b['liabilities']['total']['closing'] - T['liabilities'][y], 2)
            liab_diff[y] = diff
            expect = 3437 if y == '2024-25' else (0 if y < '2020-21' else None)
            if expect is not None and abs(diff - expect) > 1:
                problems.append(f'{y}: Statement 6 total less the CAG liability row is {diff:,.2f}, expected {expect:,}')
    M = {r['no']: r for r in doc['mtfp2024_25']['rows']}
    if sorted(M) != list(range(1, 11)):
        problems.append(f'MTFP table rows read: {sorted(M)}')
    else:
        for c in ('projection', 'actual'):
            n += 2
            if abs(M[1][c] + M[2][c] + M[3][c] + M[4][c] - M[5][c]) > 2:
                problems.append(f'MTFP {c}: rows 1-4 do not add to revenue receipts')
            if abs(M[6][c] - M[5][c] - M[7][c]) > 2:
                problems.append(f'MTFP {c}: revenue spending less receipts is not the revenue deficit')
        for k in range(1, 9):
            n += 1
            if abs(round(100 * (M[k]['actual'] - M[k]['projection']) / M[k]['projection'], 2) - M[k]['variationPct']) > 0.011:
                problems.append(f'MTFP row {k}: variation does not recompute')
        y = '2024-25'
        for k, v in ((7, T['revenueDeficit'][y]), (8, T['fiscalDeficit'][y]), (9, T['liabilitiesPct'][y])):
            n += 1
            if M[k]['actual'] != v:
                problems.append(f'MTFP row {k} actual {M[k]["actual"]} differs from Table 1.31 {v}')
        n += 1
        if abs(round(100 * (G['2024-25'] / G['2023-24'] - 1), 2) - M[10]['actual']) > 0.011:
            problems.append('GSDP growth in the MTFP table does not match Table 1.2')
        acc = json.loads(fa.OUT.read_text())
        last = next(b for b in acc['books'] if b['fy'] == '2024-25')
        for k, key in ((5, 'receipts'), (6, 'revenueExpenditure')):
            n += 1
            if abs(M[k]['actual'] - last[key]['printedTotal']['cur']) > 1:
                problems.append(f'MTFP row {k} actual differs from the Finance Accounts')
    if not quiet:
        print(f'figures checked: {n}, problems: {len(problems)}')
        for p in problems[:20]:
            print('  PROBLEM', p)
    return problems, {'checked': n, 'liabilityDifference': liab_diff, 'accountsYears': sorted(y for y in rd if y in T['revenueDeficit'])}


def block(doc=None):
    doc = doc or json.loads(OUT.read_text())
    problems, rep = check(doc, quiet=True)
    T = doc['table131']
    years = doc['years']
    rows = [{'fy': y, 'revenueDeficit': T['revenueDeficit'][y], 'fiscalDeficit': T['fiscalDeficit'][y], 'fiscalDeficitPct': T['fiscalDeficitPct'][y],
             'fiscalDeficitTargetPct': T['fiscalDeficitTargetPct'][y], 'aboveFdCeiling': T['fiscalDeficitPct'][y] > T['fiscalDeficitTargetPct'][y],
             'liabilities': T['liabilities'][y], 'liabilitiesPct': T['liabilitiesPct'][y], 'liabilitiesTargetPct': T['liabilitiesTargetPct'][y],
             'withinDebtTarget': T['liabilitiesPct'][y] <= T['liabilitiesTargetPct'][y], 'gsdp': doc['gsdp']['values'][y]} for y in years]
    return {'source': doc['source'], 'page': T['page'], 'gsdpPage': doc['gsdp']['page'], 'gsdpBasis': doc['gsdp']['basis'], 'rows': rows,
            'mtfp': doc['mtfp2024_25'], 'said': doc['said'],
            'meaning': 'The comparison of each year against its target is the CAG’s, printed in its own table. This site checks the table’s arithmetic and does not set or test any target itself. The Act allows 0.5 per cent more fiscal deficit if power-sector conditions are met; the CAG’s table shows 3.00.',
            'reconciliation': {**rep, 'problems': problems}}


def sources():
    d = json.loads(OUT.read_text())
    return {d['source']: {'id': d['source'], 'title': d['title'], 'publisher': 'Comptroller and Auditor General of India', 'url': d['url'], 'sha256': d['sha256'],
                          'period': '2024-25', 'confidence': 'OPENED',
                          'short': 'CAG audit report 2024-25', 'note': 'Report No. 2 of 2026. Tables 1.2, 1.29, 1.31 and 1.32 read from the PDF text layer by scripts/fiscal_rules.py. Page numbers are PDF pages.'}}


def main(argv):
    if len(argv) >= 2 and argv[1] == 'extract':
        extract(argv[argv.index('--pdf') + 1])
    return 1 if check()[0] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
