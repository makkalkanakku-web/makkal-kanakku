#!/usr/bin/env python3
"""Debt, guarantees, reserve funds and cash from the CAG Finance Accounts, Volume I.

Reads Statement 6 (public debt and other liabilities), Statement 9 (guarantees) and, for the latest book,
the figures the CAG states in Statements 1 and 2 and in the Notes to Accounts. Rupees crore, as printed.

  python3 scripts/liabilities.py extract --pdf-dir ../source-pdfs/cag-finance-accounts
  python3 scripts/liabilities.py check
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import finance_accounts as fa

OUT = ROOT / 'data' / 'accounts' / 'liabilities.json'
BASE = 'https://cag.gov.in/uploads/state_accounts_report/'
# Books on hand whose Volume I has a text layer. 2018-19 to 2020-21 Volume I are not loaded; 2023-24 is page images.
BOOKS = [  # year, local file, source id, file name on cag.gov.in
    ('2017-18', 'FA_2017-18.pdf', 'cag-tn-finance-accounts-2017-18', 'FINANCE_ACCOUNTS_2017_18.pdf'),
    ('2018-19', 'FA_2018-19_V1.pdf', 'cag-tn-finance-accounts-vol1-2018-19', 'account-report-FINANCE-ACCOUNTS-VOLUME-I-2018-19-060016ca877bd05-47666616.pdf'),
    ('2019-20', 'FA_2019-20_V1.pdf', 'cag-tn-finance-accounts-vol1-2019-20', 'account-report-FA-Vol-I-2019-20-0619bc6f73691d3-04782687.pdf'),
    ('2020-21', 'FA_2020-21_V1.pdf', 'cag-tn-finance-accounts-vol1-2020-21', 'account-report-FA-Volume-I-2020-21-0628b315c4e63d5-60320536.pdf'),
    ('2021-22', 'FA_2021-22_V1.pdf', 'cag-tn-finance-accounts-vol1-2021-22', 'account-report-FINANCE-ACCOUNTS-2021-22-VOLUME-I-063ce7b62c6faf6-89675658.pdf'),
    ('2022-23', 'FA_2022-23_V1.pdf', 'cag-tn-finance-accounts-vol1-2022-23', 'account-report-Finance-Accts-Vol-I-22-23-065d88622d755a9-42282986.pdf'),
    ('2024-25', 'FA_2024-25_V1.pdf', 'cag-tn-finance-accounts-vol1-2024-25', 'account-report-Finance-Accounts-VOL-I-2024-25-069985766ce7b13-16162327.pdf'),
]
NOT_LOADED = {'2023-24': 'the book is page images only'}

ROWS = [  # key, tests in order of preference; each test sees (the row's own text, that text with the label lines above it), lower-case
    ('total', [lambda o, j: 'total public debt and' in j]),
    ('publicDebt', [lambda o, j: re.search(r'total a\.? ?public debt', o)]),
    ('internalDebt', [lambda o, j: 'total 6003' in j, lambda o, j: '6003 internal debt' in o, lambda o, j: '6003 internal debt' in j and 'market' not in o]),
    ('centralLoans', [lambda o, j: 'total 6004' in j, lambda o, j: '6004 loans and' in j and 'advances from the' in o, lambda o, j, w='': '6004' in w and o.startswith('advances from'), lambda o, j: o == 'advances from the']),
    ('otherLiabilities', [lambda o, j: re.search(r'total b\.? ?other liabilities', o)]),
    ('marketLoans', [lambda o, j: o.startswith('market loans')]),
    ('smallSavings', [lambda o, j: o.startswith('small savings')]),
    ('reserveFundsNoInterest', [lambda o, j: re.search(r'reserve funds? not bearing', j)]),
    ('reserveFundsInterest', [lambda o, j: re.search(r'reserve funds? bearing', j) and not re.search(r'reserve funds? not bearing', j)]),
    ('depositsNoInterest', [lambda o, j: re.search(r'deposits? not bearing', o)]),
    ('depositsInterest', [lambda o, j: re.search(r'deposits? bearing', o)]),
]
LABEL = {'total': 'Public debt and other liabilities', 'publicDebt': 'Public debt', 'internalDebt': 'Internal debt', 'centralLoans': 'Loans from the Union government',
         'otherLiabilities': 'Other liabilities (Public Account)', 'marketLoans': 'Market loans', 'smallSavings': 'Small savings and provident funds',
         'reserveFundsInterest': 'Reserve funds bearing interest', 'reserveFundsNoInterest': 'Reserve funds not bearing interest',
         'depositsInterest': 'Deposits bearing interest', 'depositsNoInterest': 'Deposits not bearing interest'}
CELL = re.compile(r'^(?:\(?[-+]\)?\s*)?(?:[\d,]*\d\.\d{1,2}|\.\.|\. \.|,,)\s*[*#@$%&]*$')
TOL = 0.06   # crore; the books print "totals differ due to rounding"


def num(cell):
    c = re.sub(r'[*#@$%&\s]', '', cell)
    if c.startswith(('.', ',,')):
        return 0.0
    neg = c.startswith(('-', '(-)'))
    return (-1 if neg else 1) * float(re.sub(r'[^\d.]', '', c))


def cells(line):
    parts = [p for p in re.split(r'\s{2,}', line.strip()) if p]
    out = []
    for p in parts:   # a cell can hold two figures separated by one space
        sub = [p] if CELL.match(p) else p.split(' ')
        out += sub if all(CELL.match(x) for x in sub if x) and any(sub) else [p]
    return [x for x in out if x]


def statement6(ps):
    """Rows of Statement 6 (i): opening, receipts, repayments, closing, with the PDF page."""
    rows = []
    for i, p in enumerate(ps):
        head = p[:900]
        if not re.search(r'STATEMENT\s+OF\s+BORROWINGS', head[:500]) or 'Explanatory' in head or 'MATURITY' in head.upper():
            continue
        label = []
        for line in p.split('\n'):
            cs = cells(line)
            nums = [c for c in cs if CELL.match(c)]
            text = ' '.join(c for c in cs if not CELL.match(c))
            if len(nums) < 4:
                if text and not re.match(r'^[\d\s]+$', text):
                    label.append(text)
                continue
            norm = lambda t: re.sub(r'\s+', ' ', t).lower().strip()
            rows.append((norm(text), norm(' '.join(label[-2:] + [text])), nums, i + 1, norm(' '.join(label[-5:] + [text]))))
            label = []
    got = {}
    for key, tests in ROWS:
        for test in tests:
            hit = next((r for r in rows if (test(r[0], r[1], r[4]) if test.__code__.co_argcount == 3 else test(r[0], r[1]))), None)
            if hit:
                o, r, d, c = (num(x) for x in hit[2][:4])
                got[key] = {'opening': o, 'receipts': r, 'repayments': d, 'closing': c, 'page': hit[3]}
                break
    return got


def statement1(ps):
    """Statement 1 (financial position): internal debt and Union loans as on 31 March of this year and of the year before."""
    out = {}
    for i, p in enumerate(ps[:80]):
        if not re.search(r'STATEMENT\s+OF\s+FINANCIAL\s+POSITION', p[:500]) or 'Internal Debt' not in p:
            continue
        lines = p.split('\n')
        for key, pat in (('internalDebt', r'^\s*\(?(?:i|L)\)?\s+Internal Debt\b'), ('centralLoans', r'^\s*\(?ii\)?\s+Loans and Advances from')):
            for j, line in enumerate(lines):
                if re.search(pat, line):
                    for cand in lines[j:j + 1]:   # only the label line: the lines below it are the loan types, not the total
                        n = re.findall(r'[\d,]*\d\.\d{2}', cand)
                        if len(n) >= 2:
                            out[key] = {'cur': num(n[-2]), 'prev': num(n[-1]), 'page': i + 1}
                            break
                    break
        m = next((re.findall(r'[\d,]*\d\.\d{2}', l) for l in lines if re.search(r'Borrowings\s+\(?Public Debt\)?', l)), [])
        if len(m) >= 2:
            out['publicDebt'] = {'cur': num(m[-2]), 'prev': num(m[-1]), 'page': i + 1}
        break
    return out


def statement9(ps):
    """Guarantees: the total row, read as opening + additions - deletions = closing (principal)."""
    for i, p in enumerate(ps):
        head = p[:1200]
        if not ((re.search(r'STATEMENT\s+OF\s+GUARANTEES?\s+GIVEN', head[:400]) and 'SECTOR' in head.upper()) or
                ('Guarantees given by the State Government for repayment' in head and '*8$5$17((6' in head)):   # 2020-21 prints the title in a shifted font
            continue
        best = None
        for line in p.split('\n'):
            if not re.match(r'^\s*(Grand\s+)?(Total|7RWDO)\b', line):
                continue
            n = [num(c) for c in re.findall(r'[\d,]*\d\.\d{2}', line)]
            if len(n) < 5:
                continue
            opening = n[1]
            for x in range(2, len(n)):   # the columns run additions, deletions, closing, left to right
                for y in range(x + 1, len(n)):
                    for z in range(y + 1, len(n)):
                        if not best and abs(opening + n[x] - n[y] - n[z]) <= TOL:
                            best = {'maximumGuaranteed': n[0], 'opening': opening, 'additions': n[x], 'deletions': n[y], 'closing': n[z], 'page': i + 1}
            if best:
                return best
    return None


AMT = r'\D{0,4}?([\d,]+(?:\.\d+)?)\s*crore'
NOTES = [  # key, what the page must mention, pattern on that page's text with spaces collapsed, names of the captured amounts
    ('sdrf', 'State Disaster Response Fund (SDRF)', rf'received{AMT} as Central Government.s share\. The State Government.s share during the year is{AMT}\. The State Government transferred{AMT}.{{0,170}}?8121-122.{{0,40}}?The entire amount of{AMT} was defrayed from the Fund, leaving a (nil) balance as on 31 March 2025',
     ['unionShare', 'stateShare', 'paidIn', 'paidOut', 'closingText']),
    ('ndrf', '8235-125', rf'received{AMT} towards NDRF and transferred{AMT}.{{0,140}}?8235-125-AA-NDRF\.{AMT} was set off in the Major Head 2245 as expenditure met from the NDRF leaving a balance of{AMT} as on 31 March 2025',
     ['unionShare', 'paidIn', 'paidOut', 'closing']),
    ('sdmfIn', '8121-130', rf'received{AMT} as Central Government.s share\. The State Government.s share during the year is{AMT}\. The State Government transferred{AMT}.{{0,90}}?8121-130', ['unionShare', 'stateShare', 'paidIn']),
    ('sdmfOut', 'met from the SDMF', rf'An amount of{AMT} and{AMT} was set off in the Major Head 2245 as expenditure met from the SDMF and NDMF.{{0,90}}?there is{AMT} balance in the Fund under SDMF while the balance in NDMF is (nil)',
     ['paidOut', 'ndmfPaidOut', 'closing', 'ndmfClosingText']),
    ('sinkingFund', 'Consolidated Sinking Fund', rf'In the year 2024-25, Government contributed{AMT} as against the requirement of{AMT}\. The total accumulation of the Fund was{AMT} as on 31 March 2025 \({AMT} as on 31 March 2024\)',
     ['contributed', 'guidelineContribution', 'closing', 'previousClosing']),
    ('guaranteeRedemptionFund', 'likely invocation of outstanding guarantees', rf'2024-25, the Government contributed{AMT}\. The total accumulation of the Fund was{AMT} as on 31 March 2025 \({AMT} as on 31 March 2024\)',
     ['contributed', 'closing', 'previousClosing']),
    ('guaranteeRule', 'Tamil Nadu Fiscal Responsibility Act', rf'total outstanding guarantees of{AMT} as on 1 April 2024 works out to ([\d.]+) per cent of the GSDP for the year 2023-24 \({AMT}\) and ([\d.]+) per cent of the State Revenue Receipts \({AMT}\) and are (within the limit)',
     ['outstanding', 'pctOfGsdp', 'gsdp2023_24', 'pctOfRevenueReceipts', 'revenueReceipts2023_24', 'cagConclusion']),
    ('contingencyFund', 'Contingency Fund', rf'corpus of the Contingency Fund of the State of Tamil Nadu has been increased from{AMT} to{AMT} in 2024-25', ['previousCorpus', 'corpus']),
]
N2 = r'\(?[-+]?\)?([\d,]+\.\d{2})'
LINES = [  # key, pattern on a single line of a named statement, names: current year then previous year
    ('fiscalDeficit', r'STATEMENT OF RECEIPTS AND DISBURSEMENTS', rf'Fiscal Deficit \(a\)\s+{N2}\s+{N2}'),
    ('revenueDeficit', r'STATEMENT OF RECEIPTS AND DISBURSEMENTS', rf'Revenue Deficit\s+{N2}\s+{N2}'),
    ('generalCashBalance', r'CASH BALANCES AND INVESTMENTS', rf'Total \(A\) - General Cash Balances\s+{N2}\s+{N2}'),
    ('interestPaid', r'Explanatory Notes to Statement 6', rf'Total \(ii\)\s+{N2}\s+{N2}'),
    ('interestPctOfRevenueReceipts', r'Explanatory Notes to Statement 6', rf'Percentage of gross interest.{{0,60}}?revenue receipts\s+{N2}\s+{N2}'),
]


def flat(page):
    lines, prev = [], None
    for line in page.split('\n'):   # some pages carry every line twice; keep one copy
        t = re.sub(r'\s+', ' ', line).strip()
        if t and t != prev:
            lines.append(t)
        prev = t or prev
    return ' '.join(lines)


def notes(ps):
    out = {}
    for key, must, pat, names in NOTES:
        for i, p in enumerate(ps):
            t = flat(p)
            if must not in t:
                continue
            m = re.search(pat, t)
            if m:
                out[key] = {'page': i + 1, **{n: (num(v) if re.match(r'^[\d,.]+$', v) else v) for n, v in zip(names, m.groups())}}
                break
    for key, head, pat in LINES:
        for i, p in enumerate(ps):
            if not re.search(head, p[:700]):
                continue
            m = next((m for line in p.split('\n') for m in [re.search(pat, re.sub(r'\s+', ' ', line))] if m), None)
            if m:
                out[key] = {'page': i + 1, 'cur': num(m.group(1)), 'prev': num(m.group(2))}
                break
    return out


def extract(pdf_dir):
    pdf_dir = Path(pdf_dir)
    books = []
    for fy, name, sid, remote in BOOKS:
        f = pdf_dir / name
        ps = fa.pages(f)
        b = {'fy': fy, 'source': sid, 'url': BASE + remote, 'sha256': hashlib.sha256(f.read_bytes()).hexdigest(),
             'liabilities': statement6(ps), 'guarantees': statement9(ps), 'financialPosition': statement1(ps)}
        if fy == BOOKS[-1][0]:
            b['stated'] = notes(ps)
        books.append(b)
    doc = {'unit': 'Rs crore', 'publisher': 'Comptroller and Auditor General of India; Principal Accountant General (A&E), Tamil Nadu',
           'statement': 'Finance Accounts Volume I: Statement 6 (i), Statement 9, Statements 1 and 2, Notes to Accounts', 'notLoaded': NOT_LOADED, 'books': books}
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    return doc


def check(doc=None, quiet=False):
    """Every row must balance, every group must add up to its printed total, and consecutive books are compared."""
    doc = doc or json.loads(OUT.read_text())
    problems, rep = [], {'rowsChecked': 0, 'sumsChecked': 0, 'crossBook': [], 'bookPairsCompared': 0, 'againstStatements': [], 'statement1Checked': 0, 'openingRestated': []}
    for b in doc['books']:
        L, fy = b['liabilities'], b['fy']
        missing = [k for k, _ in ROWS if k not in L]
        if missing:
            problems.append(f'{fy}: Statement 6 rows not read: {missing}')
            continue
        for k, r in L.items():
            rep['rowsChecked'] += 1
            if abs(r['opening'] + r['receipts'] - r['repayments'] - r['closing']) > max(TOL, 1e-6 * r['closing']):
                problems.append(f'{fy} {k}: opening + receipts - repayments is not the closing balance')
        for whole, parts in (('publicDebt', ['internalDebt', 'centralLoans']), ('total', ['publicDebt', 'otherLiabilities']),
                             ('otherLiabilities', ['smallSavings', 'reserveFundsInterest', 'reserveFundsNoInterest', 'depositsInterest', 'depositsNoInterest'])):
            for col in ('opening', 'closing'):
                rep['sumsChecked'] += 1
                if abs(sum(L[p][col] for p in parts) - L[whole][col]) > TOL:
                    problems.append(f'{fy} {whole} {col}: parts add to {sum(L[p][col] for p in parts):,.2f}, printed {L[whole][col]:,.2f}')
        f1 = b.get('financialPosition', {})
        for k in ('internalDebt', 'centralLoans'):
            if k not in f1:
                if k == 'internalDebt':
                    problems.append(f'{fy}: Statement 1 {k} not read')
                continue   # the 2017-18 book prints Union loans by type in Statement 1, without a total
            rep['statement1Checked'] += 1
            if abs(f1[k]['cur'] - L[k]['closing']) > TOL:   # the same closing balance printed in two statements
                problems.append(f'{fy} {k}: Statement 1 prints {f1[k]["cur"]:,.2f}, Statement 6 closes at {L[k]["closing"]:,.2f}')
            if abs(f1[k]['prev'] - L[k]['opening']) > 1.0:   # the CAG restated the opening balance: report it, never hide it
                rep['openingRestated'].append({'fy': fy, 'key': k, 'asOnPreviousYearEnd': f1[k]['prev'], 'openingBalance': L[k]['opening'], 'page': f1[k]['page']})
        g = b['guarantees']
        if not g:
            problems.append(f'{fy}: Statement 9 total not read')
        elif abs(g['opening'] + g['additions'] - g['deletions'] - g['closing']) > TOL:
            problems.append(f'{fy}: guarantees do not balance')
    by = {b['fy']: b for b in doc['books']}
    for fy, b in by.items():
        nxt = by.get(f'{int(fy[:4]) + 1}-{str(int(fy[:4]) + 2)[2:]}')
        if nxt:
            rep['bookPairsCompared'] += 1
            for k in b['liabilities']:
                a, o = b['liabilities'][k]['closing'], nxt['liabilities'][k]['opening']
                if abs(a - o) > TOL:
                    rep['crossBook'].append({'key': k, 'closing': a, 'closingBook': fy, 'openingNextBook': o, 'nextBook': nxt['fy']})
            if b['guarantees'] and nxt['guarantees'] and abs(b['guarantees']['closing'] - nxt['guarantees']['opening']) > TOL:
                rep['crossBook'].append({'key': 'guarantees', 'closing': b['guarantees']['closing'], 'closingBook': fy, 'openingNextBook': nxt['guarantees']['opening'], 'nextBook': nxt['fy']})
    last = doc['books'][-1]
    st = last.get('stated', {})
    need = [k for k, *_ in NOTES] + [k for k, *_ in LINES]
    if [k for k in need if k not in st]:
        problems.append(f'{last["fy"]}: stated figures not found: {[k for k in need if k not in st]}')
    else:
        # The same fact printed in two places of the books must agree.
        acc = json.loads(fa.OUT.read_text())
        v2 = next(x for x in acc['books'] if x['fy'] == last['fy'])
        rr, re_ = v2['receipts']['printedTotal'], v2['revenueExpenditure']['printedTotal']
        pairs = [('Revenue deficit: Statement 2 against Statement 15 total minus Statement 14 total', st['revenueDeficit']['cur'], round(re_['cur'] - rr['cur'], 2)),
                 ('Interest paid: Statement 6 note against head 2049 in Statement 15', st['interestPaid']['cur'], round(v2['revenueExpenditure']['heads']['2049']['cur'], 2)),
                 ('Guarantees on 1 April 2024: Notes to Accounts against Statement 9', st['guaranteeRule']['outstanding'], last['guarantees']['opening']),
                 ('Revenue receipts 2023-24: Notes to Accounts against Statement 14', st['guaranteeRule']['revenueReceipts2023_24'], round(rr['prev'], 2)),
                 ('Disaster response fund: Union share plus state share against amount paid in', st['sdrf']['paidIn'], round(st['sdrf']['unionShare'] + st['sdrf']['stateShare'], 2))]
        for what, a, c in pairs:
            ok = abs(a - c) <= TOL
            rep['againstStatements'].append({'what': what, 'a': a, 'b': c, 'ok': ok})
            if not ok:
                problems.append(f'{last["fy"]}: {what}: {a:,.2f} against {c:,.2f}')
    if not quiet:
        print(f"rows balanced: {rep['rowsChecked']}, sums checked: {rep['sumsChecked']}, cross-book differences: {len(rep['crossBook'])}, problems: {len(problems)}")
        for x in rep['crossBook']:
            print('  differs between books:', x)
        for x in rep['againstStatements']:
            print('  ', 'OK ' if x['ok'] else 'NO ', x['what'], x['a'], x['b'])
        for p in problems:
            print('  PROBLEM', p)
    return problems, rep


def end_of(fy):
    return f'{int(fy[:4]) + 1}-03-31'


def position(doc=None):
    """The block the site shows. Year-end balances as printed; nothing filled in, nothing added across the three kinds of obligation."""
    doc = doc or json.loads(OUT.read_text())
    problems, rep = check(doc, quiet=True)
    acc = json.loads(fa.OUT.read_text())
    rr = {}   # audited revenue receipts by year, from Statement 14
    for b in acc['books']:
        rr.setdefault(b['previous'], b['receipts']['printedTotal']['prev'])
    for b in acc['books']:
        rr[b['fy']] = b['receipts']['printedTotal']['cur']
    books = [b['source'] for b in doc['books']]
    keys = ['publicDebt', 'marketLoans', 'internalDebt', 'centralLoans', 'otherLiabilities', 'total']
    series = {k: {'key': k, 'label': LABEL.get(k, k), 'values': {}, 'cite': {}, 'basis': {}} for k in keys + ['guarantees']}
    series['guarantees']['label'] = 'Guarantees outstanding (principal)'
    for i, b in enumerate(doc['books']):   # opening balances first, so a year's own closing balance wins
        opened = f'{b["fy"][:4]}-03-31'
        for k in keys:
            r = b['liabilities'][k]
            series[k]['values'][opened], series[k]['cite'][opened], series[k]['basis'][opened] = r['opening'], [i, r['page']], 'opening balance printed in the next book'
        g = b['guarantees']
        series['guarantees']['values'][opened], series['guarantees']['cite'][opened], series['guarantees']['basis'][opened] = g['opening'], [i, g['page']], 'opening balance printed in the next book'
    for i, b in enumerate(doc['books']):
        closed = end_of(b['fy'])
        for k in keys:
            r = b['liabilities'][k]
            series[k]['values'][closed], series[k]['cite'][closed], series[k]['basis'][closed] = r['closing'], [i, r['page']], 'closing balance'
        g = b['guarantees']
        series['guarantees']['values'][closed], series['guarantees']['cite'][closed], series['guarantees']['basis'][closed] = g['closing'], [i, g['page']], 'closing balance'
    restated = []
    for i, b in enumerate(doc['books']):
        opened, f1, Lb = f'{b["fy"][:4]}-03-31', b['financialPosition'], b['liabilities']
        if series['publicDebt']['basis'][opened] == 'closing balance':
            continue
        if 'centralLoans' not in f1:
            continue
        diff = {k: round(f1[k]['prev'] - Lb[k]['opening'], 2) for k in ('internalDebt', 'centralLoans')}
        if max(abs(v) for v in diff.values()) <= 1.0:
            continue
        printed = {'internalDebt': f1['internalDebt']['prev'], 'centralLoans': f1['centralLoans']['prev'],
                   'publicDebt': f1.get('publicDebt', {}).get('prev', round(f1['internalDebt']['prev'] + f1['centralLoans']['prev'], 2))}
        for k, v in printed.items():
            if abs(v - Lb[k]['opening']) > 1.0:
                series[k].setdefault('asPrintedAtYearEnd', {})[opened] = {'value': v, 'cite': [i, f1[k if k in f1 else 'internalDebt']['page']]}
        restated.append({'date': opened, 'book': b['fy'], 'publicDebtAtYearEnd': printed['publicDebt'], 'publicDebtOpening': Lb['publicDebt']['opening'],
                         'difference': round(printed['publicDebt'] - Lb['publicDebt']['opening'], 2), 'page': f1['internalDebt']['page']})
    for x in rep['crossBook']:   # the next book opens from a different figure: keep the year's own closing, show the other
        k = x['key']
        d = end_of(x['closingBook'])
        nb = next(i for i, b in enumerate(doc['books']) if b['fy'] == x['nextBook'])
        page = (doc['books'][nb]['guarantees'] if k == 'guarantees' else doc['books'][nb]['liabilities'][k])['page']
        series[k].setdefault('nextBookOpening', {})[d] = {'value': x['openingNextBook'], 'cite': [nb, page]}
    dates = sorted(series['total']['values'])
    span = [f'{y}-03-31' for y in range(int(dates[0][:4]), int(dates[-1][:4]) + 1)]
    last = doc['books'][-1]
    st, fy = last['stated'], last['fy']
    L = last['liabilities']
    ratio = [{'fy': b['fy'], 'publicDebt': b['liabilities']['publicDebt']['closing'], 'revenueReceipts': rr[b['fy']],
              'times': round(b['liabilities']['publicDebt']['closing'] / rr[b['fy']], 2)} for b in doc['books'] if b['fy'] in rr]
    g_close = last['guarantees']['closing']
    return {
        'unit': 'Rs crore, nominal', 'books': books, 'fy': fy, 'asAt': end_of(fy), 'dates': span, 'missingDates': [d for d in span if d not in dates],
        'series': list(series.values()), 'restated': restated,
        'latest': {
            'publicDebt': L['publicDebt'], 'otherLiabilities': L['otherLiabilities'], 'total': L['total'], 'guarantees': last['guarantees'],
            'fiscalDeficit': st['fiscalDeficit'], 'revenueDeficit': st['revenueDeficit'], 'interestPaid': st['interestPaid'],
            'interestPctOfRevenueReceipts': st['interestPctOfRevenueReceipts'], 'generalCashBalance': st['generalCashBalance'],
        },
        'debtAgainstRevenue': {'rows': ratio, 'basis': 'Calculated here: public debt at the end of the year divided by that year\'s audited revenue receipts. Both figures are cited; the ratio is not printed by the CAG.'},
        'cushions': {
            'note': 'What the books record about money set aside or on hand for emergencies in 2024-25. These are separate pots with separate rules; they are not added up, and no verdict is drawn. '
                    'A nil closing balance in the State Disaster Response Fund means the year\'s contribution was paid in and paid out within the year. '
                    'It does not say that relief went unfunded, and it does not say what would be available in a future emergency. Head 2245 nets these transfers, so it is not shown here as "relief spent".',
            'rows': [
                {'name': 'State Disaster Response Fund', 'paidIn': st['sdrf']['paidIn'], 'paidOut': st['sdrf']['paidOut'], 'closing': 0.0, 'page': st['sdrf']['page'],
                 'detail': f"Union share {st['sdrf']['unionShare']:,.2f}, state share {st['sdrf']['stateShare']:,.2f}. The CAG records that the entire amount was defrayed from the Fund, leaving a nil balance on 31 March 2025."},
                {'name': 'National Disaster Response Fund money held by the state', 'paidIn': st['ndrf']['paidIn'], 'paidOut': st['ndrf']['paidOut'], 'closing': st['ndrf']['closing'], 'page': st['ndrf']['page'],
                 'detail': f"Received from the Union: {st['ndrf']['unionShare']:,.2f}. Paid out is the amount set off against relief spending."},
                {'name': 'State Disaster Mitigation Fund', 'paidIn': st['sdmfIn']['paidIn'], 'paidOut': st['sdmfOut']['paidOut'], 'closing': st['sdmfOut']['closing'], 'page': st['sdmfOut']['page'],
                 'detail': f"Union share {st['sdmfIn']['unionShare']:,.2f}, state share {st['sdmfIn']['stateShare']:,.2f}. For mitigation projects, not relief."},
                {'name': 'Contingency Fund (corpus)', 'paidIn': None, 'paidOut': None, 'closing': st['contingencyFund']['corpus'], 'page': st['contingencyFund']['page'],
                 'detail': f"Raised from {st['contingencyFund']['previousCorpus']:,.0f} to {st['contingencyFund']['corpus']:,.0f} in 2024-25. An advance for urgent unforeseen spending, recouped later from the budget."},
                {'name': 'General cash balance', 'paidIn': None, 'paidOut': None, 'closing': st['generalCashBalance']['cur'], 'page': st['generalCashBalance']['page'],
                 'detail': f"{st['generalCashBalance']['prev']:,.2f} a year earlier. Day-to-day cash and its short-term investment, not an emergency reserve."},
            ]},
        'rules': [
            {'rule': 'Guarantee ceiling', 'kind': 'Law, tested by the CAG',
             'test': 'Tamil Nadu Fiscal Responsibility Act 2003, as described by the CAG: guarantees outstanding on 1 April must not exceed 100 per cent of the previous year\'s revenue receipts or 10 per cent of GSDP, whichever is lower.',
             'result': f"CAG, for 1 April 2024: guarantees of {st['guaranteeRule']['outstanding']:,.2f} were {st['guaranteeRule']['pctOfGsdp']} per cent of GSDP and {st['guaranteeRule']['pctOfRevenueReceipts']} per cent of revenue receipts, and \"within the limits prescribed\".",
             'after': f"By 31 March 2025 guarantees stood at {g_close:,.2f}, which is {round(100 * g_close / rr[fy], 1)} per cent of 2024-25 revenue receipts (calculated here). In its audit report for 2024-25 the CAG puts them at 54.80 per cent of the previous year\'s revenue receipts and 4.65 per cent of GSDP, \"well within the ceilings\"; see the audit follow-up page.",
             'status': 'Within the limits on the date the CAG tested', 'page': st['guaranteeRule']['page']},
            {'rule': 'Consolidated Sinking Fund contribution', 'kind': 'Guideline ("may contribute"), not a law',
             'test': 'Fund guidelines, as described by the CAG: a state may contribute at least 0.5 per cent of its outstanding liabilities at the end of the previous year.',
             'result': f"CAG: the government contributed {st['sinkingFund']['contributed']:,.2f} against a requirement of {st['sinkingFund']['guidelineContribution']:,.2f}. The Fund held {st['sinkingFund']['closing']:,.2f} on 31 March 2025 ({st['sinkingFund']['previousClosing']:,.2f} a year earlier).",
             'status': 'Below the guideline amount, as the CAG records', 'page': st['sinkingFund']['page']},
            {'rule': 'Guarantee Redemption Fund contribution', 'kind': 'Guideline',
             'test': 'Fund guidelines, as described by the CAG: contribute at least one fifth of invoked guarantees and of the amount likely to be invoked.',
             'result': f"CAG: no guarantee has been invoked, so the required contribution cannot be assessed. The government contributed {st['guaranteeRedemptionFund']['contributed']:,.2f}; the Fund held {st['guaranteeRedemptionFund']['closing']:,.2f} on 31 March 2025 ({st['guaranteeRedemptionFund']['previousClosing']:,.2f} a year earlier).",
             'status': 'Cannot be assessed, as the CAG records', 'page': st['guaranteeRedemptionFund']['page']},
            {'rule': 'Fiscal deficit and debt limits', 'kind': 'Law, tested by the CAG in another report',
             'test': 'A limit as a share of state income (GSDP). The Finance Accounts print neither the limit nor GSDP. The CAG tests both, year by year, in its State Finances Audit Report 2024-25; that table is on the fiscal rules page.',
             'result': f"The CAG records a fiscal deficit of {st['fiscalDeficit']['cur']:,.2f} for 2024-25 ({st['fiscalDeficit']['prev']:,.2f} in 2023-24) and a revenue deficit of {st['revenueDeficit']['cur']:,.2f} ({st['revenueDeficit']['prev']:,.2f}).",
             'status': 'See the fiscal rules page', 'page': st['fiscalDeficit']['page']},
        ],
        'notes': ['Public debt, other liabilities in the Public Account, and guarantees are three different kinds of obligation. A guarantee becomes a payment only if a borrower defaults. They are shown side by side and never added.',
                  'Two figures are printed for 31 March 2024. The statement of financial position shows the balance on that day; the debt statement opens 2024-25 from a lower figure. '
                  'The CAG explains that back-to-back loans given in place of GST compensation were repaid by the Union from the GST Compensation Fund, so the opening balance was corrected by a prior-period adjustment. '
                  'Both figures are shown; neither is adjusted here, and the total of public debt and other liabilities for that date carries the same correction.',
                  f"Interest paid in 2024-25 was {st['interestPaid']['cur']:,.2f}, which the CAG states as {st['interestPctOfRevenueReceipts']['cur']} per cent of revenue receipts ({st['interestPctOfRevenueReceipts']['prev']} per cent a year earlier)."],
        'gaps': ([f"Year-end balances for {', '.join('31 March ' + d[:4] for d in span if d not in dates)} are not shown because those books are not loaded. The gap is left empty, not estimated."] if [d for d in span if d not in dates] else []) + [
                 'For guarantees, the opening figure in one book sometimes differs from the closing figure in the book before. Guarantee figures are as furnished by the State Government to the CAG; both figures are shown and neither is adjusted.',
                 'The 2023-24 book is page images only, so 31 March 2024 is the opening balance printed in the 2024-25 book.',
                 'Debt of state companies (power, transport and others) is outside these accounts. Only the part the government has guaranteed appears, as a guarantee.',
                 'Loan-by-loan detail, the maturity profile and the full Public Account (Statements 17 and 21) are not loaded.'],
        'reconciliation': {**rep, 'problems': problems},
    }


def sources(doc=None):
    doc = doc or json.loads(OUT.read_text())
    return {b['source']: {'id': b['source'], 'title': f"Finance Accounts {b['fy']}, {'Volumes I and II' if 'vol1' not in b['source'] else 'Volume I'}, Government of Tamil Nadu",
                          'publisher': doc['publisher'], 'url': b['url'], 'sha256': b['sha256'], 'period': b['fy'], 'confidence': 'OPENED',
                          'note': 'Audited accounts. Statement 6, Statement 9 and the Notes to Accounts read from the PDF text layer by scripts/liabilities.py. Page numbers are PDF pages.'}
            for b in doc['books'] if 'vol1' in b['source']}


def main(argv):
    if len(argv) >= 2 and argv[1] == 'extract':
        extract(argv[argv.index('--pdf-dir') + 1])
    problems, _ = check()
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
