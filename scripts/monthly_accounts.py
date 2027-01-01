#!/usr/bin/env python3
"""Tamil Nadu monthly accounts, April 2010 onward, read from every "Accounts at a Glance" the Accountant General lists.

  python3 scripts/monthly_accounts.py extract --dir ../source-pdfs/cag-mki   # needs pdftotext and the PDFs
  python3 scripts/monthly_accounts.py check                                  # no PDFs needed (CI, build)

Each report prints every month of its own year and of the year before, so one month is printed in up to 26 reports.
All figures are unaudited, provisional, year to date, nominal Rs crore. Nothing is interpolated: a month no report prints stays empty.
A figure that changed between reports is kept as a revision, with both values.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path
from statistics import median

from pdf_text import pdf_text

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'accounts' / 'monthly-accounts.json'
MONTHS = ['april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december', 'january', 'february', 'march', 'marchs']
SHORT = ['Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar (preliminary)', 'Mar (supplementary)']
NUM = re.compile(r'-?\s?\d[\d,]*\.\d\d(?!\d)')
# Printed heading, letters only. The formula each heading carries is what defines a series; see `basis`.
TITLES = [
    ('sgst', r'taxrevenuegoodsandservicetax'), ('stamps', r'stampsandregistration'), ('land', r'taxrevenuelandrevenue'),
    ('sales', r'taxrevenue(salestax|taxesonsales)'), ('excise', r'stateexcise'), ('unionShare', r'shareofuniontaxes'),
    ('otherTaxes', r'othertaxesandduties'), ('nonTax', r'nontaxrevenue'), ('tax', r'^revenuereceiptstaxrevenue(rs)?$'),
    ('grants', r'^revenuereceiptsgrantsinaid'), ('revenueReceipts', r'^revenuereceipts$'),
    ('loanRecoveries', r'^capitalreceiptsrecoveryofloans'), ('otherCapital', r'^capitalreceiptsotherreceipts'),
    ('borrowings', r'^capitalreceiptsborrowing'), ('totalReceipts', r'^totalreceipts'),
    ('nonPlanRevenue', r'^nonplanexpenditureonrevenue'), ('planRevenue', r'^planexpenditureonrevenue'),
    ('revenueSpending', r'^(totalexpenditureonrevenueaccount|revenueexpenditure$)'),
    ('capitalSpending', r'^(totalexpenditureoncapitalaccount|capitalexpenditure$)'),
    ('interest', r'^(nonplan)?expenditureoninterest'), ('pension', r'^expenditureonpension'),
    ('totalSpending', r'^totalexpenditure(rs)?$'), ('loansGiven', r'^loansandadvancesdisbursed'),
    ('revenueBalance', r'^revenuesurplus'), ('fiscalBalance', r'^fiscalsurplus'),
]
KEYS = [k for k, _ in TITLES]
CORE = ['tax', 'nonTax', 'grants', 'loanRecoveries', 'borrowings', 'totalReceipts', 'revenueSpending', 'capitalSpending', 'interest', 'totalSpending', 'loansGiven', 'revenueBalance', 'fiscalBalance']


def label(fy):
    return f'{fy}-{(fy + 1) % 100:02d}'


def despace(line):
    """Some 2017-19 files put a space between every letter; words are then two spaces apart."""
    toks = line.split()
    if len(toks) > 5 and sum(len(t) <= 2 for t in toks) / len(toks) > .6:
        return re.sub(r'(?<=\S) (?=\S)', '', line)
    return line


CELL = re.compile(r'(?<![\w.,])-?\s?\d[\d,.]*\d(?!\w)')
CLEAN = re.compile(r'-?\s?\d[\d,]*\.\d\d')


def cells(line):
    """(right edge, value, printed cleanly) of each amount. A slip such as 1.04.65.51 or 28,32,89 is read as paise in the
    last two digits and flagged; it is used only where the report's own arithmetic confirms it."""
    out = []
    for m in CELL.finditer(line):
        t = m[0].replace(' ', '')
        if CLEAN.fullmatch(t):
            out.append((m.end(), float(t.replace(',', '')), True))
        elif re.search(r'[.,]', t) and re.search(r'[.,]\d\d$', t):
            d = re.sub(r'\D', '', t)
            out.append((m.end(), (-1 if t.startswith('-') else 1) * int(d) / 100, False))
        elif re.search(r'[.,]', t):
            out.append((m.end(), None, False))  # cut short in print: unreadable here
    return out


def number(s):
    return float(s.replace(',', '').replace(' ', ''))


def month_of(line):
    k = re.sub(r'[^a-z]', '', line.lower())
    if k.startswith('march') or k in ('mar', 'marp', 'mars'):
        return 'march'
    return next((m for m in MONTHS[:11] if k.startswith(m) or k == m[:3]), None)


def place(found, ref):
    """Columns for the amounts of one line: the left-to-right choice nearest the table's usual column edges."""
    if len(found) == 4 or not ref:
        return list(range(4)) if len(found) == 4 else None
    options = [c for n in [len(found)] for c in combinations(range(4), n)]
    return min(options, key=lambda c: sum(abs(ref[k] - f[0]) for k, f in zip(c, found))) if options and options[0] is not None else None


def read_table(lines):
    """Title and {month: [monthly, progressive, monthly the year before, progressive the year before]} of one page."""
    title, body = '', []
    for line in lines:
        m, found = month_of(line), cells(line)
        if not body and not m and not found:
            title += re.sub(r'[^a-z]', '', line.lower())
        if m or (body and found):
            body.append((m, found, len(line)))
    title = re.sub(r'(incroreofrupees|incrore|rsincrore|month(ly)?progressive|progressive|rupees).*', '', title)
    title = re.sub(r'month.*$', '', title)
    fours = [f for _, f, _ in body if len(f) == 4]
    ref = [median(f[k][0] for f in fours) for k in range(4)] if fours else None
    rows, order = {}, []
    for m, _, _ in body:
        if m:
            m = 'marchs' if m == 'march' and 'march' in order else m
            order.append(m)
    if order != MONTHS[:len(order)] or len(order) < 12:
        return title, None
    at = -1
    for m, found, _ in body:
        at += bool(m)
        cols = place(found, ref) if found else []
        if cols is None:
            return title, None
        target = at
        if not m and at + 1 < len(order) and any(rows.get(order[at], {}).get(c) for c in cols):
            target = at + 1  # amounts printed on the line above their label
        for c, f in zip(cols, found):
            rows.setdefault(order[target], {}).setdefault(c, f[1:])
    return title, rows


def read_report(pdf):
    text = pdf_text(pdf)
    pages = [[despace(l) for l in p.splitlines()] for p in text.split('\f')]
    tables, notes, other = {}, [], []
    for no, lines in enumerate(pages, 1):
        if no < 3:
            continue
        title, rows = read_table(lines)
        if no < 20 and re.fullmatch(r'grantsinaidandcontributions', title):
            title = 'revenuereceipts' + title  # one 2021 layout prints the main heading at the foot of the page
        if no < 20 and re.match(r'recoveryofloans|otherreceipts', title):
            title = 'capitalreceipts' + title
        key = next((k for k, rx in TITLES if re.search(rx, title)), None)
        if key is None:
            if 'month' in ' '.join(lines).lower():
                other.append((no, title[:60]))
            continue
        if not rows:
            notes.append(f'{key}, page {no}: layout not read')
            continue
        if key in tables:
            notes.append(f'{key} printed twice, pages {tables[key]["page"]} and {no}')
            continue
        tables[key] = {'page': no, 'rows': rows}
    front = [number(x) for lines in pages[:2] for line in lines for x in NUM.findall(line)]
    summary = [[round(abs(number(x)), 2) for line in lines for x in NUM.findall(line)] for lines in pages[:3]]
    cover = re.sub(r'\s+', '', ' '.join(' '.join(p) for p in pages[:1])[:1500]).lower()
    said = re.search(r'endof([a-z]+?)-?(20\d\d)', cover)
    return {'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(), 'tables': tables, 'front': front, 'summary': summary, 'notes': notes, 'other': other,
            'cover': said.groups() if said else None}


KEEP = ['tax', 'nonTax', 'grants', 'revenueSpending', 'capitalSpending', 'loansGiven', 'loanRecoveries', 'otherCapital',
        'interest', 'pension', 'stamps', 'excise', 'sales', 'sgst', 'unionShare', 'borrowings', 'totalReceipts']
FROM = {'sgst': 2017, 'unionShare': 2017, 'pension': 2017}  # first year any report prints the line
CUTS = [5, 7, 8]  # the forecast test is run from the September, November and December reports
NEAR = .055  # each printed figure is rounded, so three of them can miss by five paise-hundredths of a crore


def where(o, r):
    """Fiscal year and month a report covers, from its own tables and cover; the list on the website is wrong at least once."""
    depth = Counter(max((MONTHS.index(m) for m, c in t['rows'].items() if 1 in c), default=-1) for t in r['tables'].values())
    if not depth:
        return None
    at = depth.most_common(1)[0][0]
    if r['cover']:
        m, y = r['cover'][0], int(r['cover'][1])
        guess = next((i for i, x in enumerate(MONTHS[:12]) if m.startswith(x[:4]) or m[:3] == x[:3]), None)
        if guess != min(at, 11) or y - (guess > 8) != o['fy']:
            raise ValueError(f"{o['file']}: cover says {r['cover']}, tables say {MONTHS[at]} {o['fy']}")
    return o['fy'], at


def prints(L, R):
    """Every reading of every month: {(key, fy, month index): [(report order, value, proved, page)]}."""
    out, sums = defaultdict(list), Counter()
    for order, r in enumerate(R):
        front = Counter(round(abs(v), 2) for v in r['front'])
        for key, t in r['tables'].items():
            for col, fy in ((1, r['fy']), (3, r['fy'] - 1)):
                vals = [t['rows'].get(m, {}).get(col) for m in MONTHS]
                mon = [t['rows'].get(m, {}).get(col - 1) for m in MONTHS]
                links = [None] * 13
                for i in range(13):
                    before = 0.0 if i == 0 else (vals[i - 1] or (None,))[0]
                    if vals[i] and mon[i] and None not in (vals[i][0], mon[i][0], before):
                        links[i] = abs(before + mon[i][0] - vals[i][0]) <= NEAR
                        sums['ok' if links[i] else 'miss'] += 1
                for i in range(13):
                    if not vals[i] or vals[i][0] is None or (col == 1 and i > r['at']):
                        continue
                    v = vals[i][0]
                    proved = links[i] or (i < 12 and links[i + 1]) or (col == 1 and i == r['at'] and front[round(abs(v), 2)] > 0)
                    out[key, fy, i].append((order, v, bool(proved), t['page']))
    return out, sums


def build(folder):
    index = [o for o in json.loads((folder / 'index.json').read_text()) if (folder / o['file']).exists()]
    with ThreadPoolExecutor(6) as ex:
        R = list(ex.map(lambda o: read_report(folder / o['file']), index))
    unread = []
    for o, r in zip(index, R):
        w = where(o, r)
        if w is None:
            unread.append({'url': o['url'], 'listed': o['label'], 'why': 'The text layer is scrambled. Its months are taken from later reports.'})
            continue
        r['fy'], r['at'], r['url'], r['listed'] = *w, o['url'], o['label']
    R = sorted((r for r in R if 'at' in r), key=lambda r: (r['fy'], r['at']))
    assert len({(r['fy'], r['at']) for r in R}) == len(R), 'two reports for one month'
    P, sums = prints(index, R)
    years = range(2010, max(r['fy'] for r in R) + 1)
    series, revisions, unproved = {}, [], []
    for key in KEEP:
        series[key] = {}
        for fy in years:
            if fy < FROM.get(key, 0):
                continue
            vals, cite = [], []
            for i in range(13):
                all_ = P.get((key, fy, i), [])
                good = [x for x in all_ if x[2]]
                if not good:
                    vals.append(None), cite.append(None)
                    if all_:
                        unproved.append({'key': key, 'fy': fy, 'at': i, 'printed': sorted({x[1] for x in all_})})
                    continue
                seen = []
                for order, v, _, page in good:
                    if not seen or abs(seen[-1][1] - v) > NEAR:
                        seen.append((order, v, page))
                vals.append(good[-1][1]), cite.append([good[-1][0], good[-1][3]])
                if len(seen) > 1:
                    revisions.append({'key': key, 'fy': fy, 'at': i, 'steps': [[o, v, p] for o, v, p in seen]})
            if any(v is not None for v in vals):
                series[key][str(fy)] = {'v': vals, 'cite': cite}
    first = {}
    for key in KEEP:
        for order, r in enumerate(R):
            x = [q for q in P.get((key, r['fy'], r['at']), []) if q[0] == order and q[2]]
            if x:
                first.setdefault(key, {})[f"{r['fy']}:{r['at']}"] = x[0][1]
    out = {
        'unit': 'Rs crore', 'publisher': 'Principal Accountant General (Accounts and Entitlements), Tamil Nadu',
        'note': 'Unaudited provisional figures, nominal rupees, year to date from April. Thirteen points a year: April to February, March (preliminary), March (supplementary).',
        'index': 'https://cag.gov.in/ae/tamil-nadu/en/state-accounts-report?defuat_account_report_type=360',
        'reports': [{'fy': r['fy'], 'at': r['at'], 'url': r['url'], 'sha256': r['sha256']} for r in R],
        'unread': unread, 'breaks': SHIFTS, 'series': series, 'first': first, 'revisions': revisions, 'unproved': unproved,
        'reading': {'reports': len(R), 'sums': sums['ok'] + sums['miss'], 'slips': sums['miss']},
    }
    # Income and the gap are added up here. The summary at the front of each report prints them too: [PDF page or None] per report.
    out['summary'] = {key: [next((p for p, v in enumerate(r['summary'], 1) if any(abs(abs(first_print(out, key, r['fy'], r['at'])) - x) <= NEAR for x in v)), None) for r in R]
                      for key in ('revenueReceipts', 'revenueBalance')}
    # Reports for September, November and December that do not carry the last year's March (supplementary) yet.
    out['yearEndLater'] = sorted({r['fy'] for n, r in enumerate(R) if r['at'] in CUTS and r['fy'] > 2010 and not any(x[0] == n for x in P.get(('tax', r['fy'] - 1, 12), []))})
    return out


def identities(d):
    """Each month, two identities the books themselves print: what came in, and the gap that borrowing filled."""
    S, rows = d['series'], []
    for fy in S['tax']:
        for i in range(13):
            g = {k: (S[k].get(fy) or {'v': [None] * 13})['v'][i] for k in KEEP}
            receipts = [g['tax'], g['nonTax'], g['grants']]
            spend = [g['revenueSpending'], g['capitalSpending'], g['loansGiven']]
            if None in receipts or None in spend or g['totalReceipts'] is None:
                continue
            inflow = sum(receipts) + (g['loanRecoveries'] or 0) + (g['otherCapital'] or 0)
            rows.append((int(fy), i, round(sum(spend) - g['totalReceipts'], 2), round(sum(spend) - inflow - (g['borrowings'] or 0), 2)))
    return rows


# Where a line changes meaning. The lines on the page (income, running costs, building, interest) are not affected except where said.
SHIFTS = [
    'Before 2017-18 the reports print the share of Union taxes inside "Other taxes and duties", so this file has no separate line for it.',
    'SGST and the Union share were reclassified by the Accountant General in October 2018 and August 2021. The reports say so in footnotes. Total tax is not affected.',
    'GST replaced several state taxes in July 2017. Sales tax before and after that month is not the same tax base.',
    'Interest is printed as "Non-Plan interest" before 2018.',
]


# Months where the books' own identities differ, and why. Anything else fails the check.
EXPLAINED = [
    {'fy': 2014, 'at': [11, 12], 'gap': 16.28, 'side': 1, 'why': 'Other capital receipts of ₹16.28 crore are printed on a page this script does not read, so they are left out.'},
    {'fy': 2021, 'at': [6], 'gap': .99, 'side': 0, 'why': 'The printed total receipts for October 2021 differ by ₹0.99 crore from their parts.'},
    {'fy': 2024, 'at': [8, 9, 10, 11, 12], 'gap': 350.0, 'side': 0, 'why': '₹350 crore was moved to the Contingency Fund. The books list it apart from spending.'},
]


# May 2017: total left blank. March 2018 (preliminary): the printed total is not the sum of its parts.
# April 2019: the month table prints the income total on the tax line; the May report corrects it.
NO_TOTAL = [(2017, 1), (2017, 11), (2019, 0)]


def check(d=None, quiet=False):
    d = d or json.loads(OUT.read_text())
    bad, n = [], 0

    def need(ok, msg):
        nonlocal n
        n += 1
        if not ok:
            bad.append(msg)
    last = d['reports'][-1]
    for key in ['tax', 'nonTax', 'grants', 'revenueSpending', 'capitalSpending', 'loansGiven', 'interest']:
        years = d['series'][key]
        need([int(y) for y in years] == list(range(2010, last['fy'] + 1)), f'{key}: a year is missing')
        for fy, y in years.items():
            upto = last['at'] + 1 if int(fy) == last['fy'] else 13
            need(all(v is not None for v in y['v'][:upto]) and all(v is None for v in y['v'][upto:]), f'{key} {fy}: months missing or beyond the last report')
            need(all((v is None) == (c is None) for v, c in zip(y['v'], y['cite'])), f'{key} {fy}: a figure without its page')
    rows = identities(d)
    need(len(rows) >= 13 * (last['fy'] - 2010) + last['at'], 'too few months could be checked')
    for fy, i, a, b in rows:
        note = next((e for e in EXPLAINED if e['fy'] == fy and i in e['at']), None)
        for k, gap in enumerate((a, b)):
            need(abs(gap) <= .1 or (note is not None and abs(abs(gap) - note['gap']) <= .1), f'{SHORT[i]} {label(fy)}: identity {k + 1} differs by {gap}')
    for k, r in d['first'].items():
        for at, v in r.items():
            fy, i = map(int, at.split(':'))
            now = d['series'][k][str(fy)]['v'][i]
            changed = any(x['key'] == k and x['fy'] == fy and x['at'] == i for x in d['revisions'])
            need(now is not None and (abs(now - v) <= NEAR or changed), f'{k} {at}: a first print differs and no revision is recorded')
    for r, gap, income in zip(d['reports'], d['summary']['revenueBalance'], d['summary']['revenueReceipts'], strict=True):
        need(gap or (r['fy'], r['at']) == (2019, 0), f"{SHORT[r['at']]} {label(r['fy'])}: the gap worked out here is not on the report's summary")
        # reports before 2014-15 leave the income total blank
        need(income or r['fy'] < 2014 or (r['fy'], r['at']) in NO_TOTAL, f"{SHORT[r['at']]} {label(r['fy'])}: the income total worked out here is not on the report's summary")
    if not quiet:
        print(f'checks: {n}, problems: {len(bad)}; reading: {d["reading"]}')
        for b in bad:
            print(' -', b)
    return bad, n


def line(d, key, fy):
    """Thirteen year-to-date values of a line, or of the two calculated here from printed lines."""
    S, fy = d['series'], str(fy)
    if key == 'revenueReceipts':
        parts = [S[k][fy]['v'] for k in ('tax', 'nonTax', 'grants')]
        return [None if None in t else round(sum(t), 2) for t in zip(*parts)]
    if key == 'revenueBalance':
        return [None if None in t else round(t[0] - t[1], 2) for t in zip(line(d, 'revenueReceipts', fy), S['revenueSpending'][fy]['v'])]
    return S[key][fy]['v']


def first_print(d, key, fy, i):
    receipts = [('tax', 1), ('nonTax', 1), ('grants', 1)]
    parts = {'revenueReceipts': receipts, 'revenueBalance': receipts + [('revenueSpending', -1)]}.get(key, [(key, 1)])
    got = [d['first'].get(k, {}).get(f'{fy}:{i}') for k, _ in parts]
    return round(sum(v * s for v, (_, s) in zip(got, parts)), 2) if None not in got else line(d, key, fy)[i]


def as_known(d, when):
    """The data as it stood once the report for `when` (year, point) was out: corrections printed later are undone."""
    d = {**d, 'series': json.loads(json.dumps(d['series']))}
    for r in d['revisions']:
        old = [v for n, v, _ in r['steps'] if (d['reports'][n]['fy'], d['reports'][n]['at']) <= when]
        if old:
            d['series'][r['key']][str(r['fy'])]['v'][r['at']] = old[-1]
    return d


def backtest(d, key, i, drop=()):
    """Misses, in per cent, of the three methods fixed in docs/MONEY_COVERAGE.md before the test was run; one row per test year.
    A balance is measured against the year's receipts, and only by the baseline: a share of a figure that can change sign means nothing."""
    rows = []
    for fy in range(2015, d['reports'][-1]['fy']):
        if fy in drop:
            continue
        k = as_known(d, (fy, i))
        now, end, prev = first_print(d, key, fy, i), line(d, key, fy)[12], line(k, key, fy - 1)
        last = prev[11 if fy in d['yearEndLater'] else 12]  # the year-end figure the report itself carries
        got = {'S': now + last - prev[i]}
        if key != 'revenueBalance':
            got['P'] = now / (prev[i] / last)
            got['M'] = now / median(line(k, key, y)[i] / (last if y == fy - 1 else line(k, key, y)[12]) for y in range(fy - 5, fy) if y not in drop)
        base = line(d, 'revenueReceipts', fy)[12] if key == 'revenueBalance' else end
        rows.append({'fy': fy, 'end': end, **{m: round((v - end) / base * 100, 2) for m, v in got.items()}})
    return rows


SHOWN = [('revenueBalance', 'Income less running costs'), ('revenueReceipts', 'Income'), ('revenueSpending', 'Running costs'),
         ('capitalSpending', 'Building and equipment'), ('interest', 'Interest paid')]
TESTED = [('revenueReceipts', 'Income'), ('revenueSpending', 'Running costs'), ('capitalSpending', 'Building and equipment'), ('revenueBalance', 'Income less running costs')]


def tests(d):
    """Average and worst miss of each method at each cut-off, with and without 2020-21, and which methods pass the bar set beforehand."""
    out, passes = [], []
    for key, name in TESTED:
        for i in CUTS:
            row = {'key': key, 'name': name, 'at': i}
            for tag, drop in (('all', ()), ('without2020', (2020,))):
                r = backtest(d, key, i, drop)
                row[tag] = {'years': len(r), **{m: {'mean': round(sum(abs(x[m]) for x in r) / len(r), 1), 'worst': round(max(abs(x[m]) for x in r), 1)} for m in 'SPM' if m in r[0]}}
                row[tag + 'Beats'] = [m for m in 'PM' if m in r[0] and sum(abs(x[m]) for x in r) < sum(abs(x['S']) for x in r)]
            passes += [[key, i, m] for m in row['allBeats'] if m in row['without2020Beats'] and row['all']['years'] >= 10 and row['without2020']['years'] >= 10]
            out.append(row)
    return out, passes


def audited(d):
    """Year-end monthly accounts beside the audited Finance Accounts. The two are never merged; the difference is shown."""
    books = json.loads((ROOT / 'data' / 'accounts' / 'finance-accounts.json').read_text())['books']
    got = {}
    for b in books:
        for side, key in (('receipts', 'revenueReceipts'), ('revenueExpenditure', 'revenueSpending'), ('capitalExpenditure', 'capitalSpending')):
            t = b[side]['printedTotal']
            for col, fy in (('prev', b['previous']), ('cur', b['fy'])):
                if col == 'cur' or (int(fy[:4]), key) not in got:
                    got[int(fy[:4]), key] = [round(t[col], 2), b['source'], t['page']]
    return [{'fy': fy, 'key': k, 'monthly': line(d, k, fy)[12], 'audited': v[0], 'source': v[1], 'page': v[2]} for (fy, k), v in sorted(got.items())]


def latest_lines(d):
    """The newest month for lines the site also holds at the half-year: amount, same months last year, PDF page."""
    fy, at, S = d['reports'][-1]['fy'], d['reports'][-1]['at'], d['series']
    out = {}
    for name, key in [('nonTax', 'nonTax'), ('unionTaxes', 'unionShare'), ('grants', 'grants'), ('revenueExpenditure', 'revenueSpending'),
                      ('capitalExpenditure', 'capitalSpending'), ('loansDisbursed', 'loansGiven')]:
        now, was = S[key][str(fy)], S[key][str(fy - 1)]
        assert now['cite'][at][0] == len(d['reports']) - 1, f'{key}: the newest month is not from the newest report'
        out[name] = {'actual': now['v'][at], 'prior': was['v'][at], 'page': now['cite'][at][1]}
    tax, union = S['tax'], out['unionTaxes']  # the state's own tax is total tax less the Union share, as in finance.json
    out['ownTax'] = {'actual': round(tax[str(fy)]['v'][at] - union['actual'], 2), 'prior': round(tax[str(fy - 1)]['v'][at] - union['prior'], 2), 'page': tax[str(fy)]['cite'][at][1]}
    return out


def block(d=None):
    d = d or json.loads(OUT.read_text())
    R, years = d['reports'], [int(y) for y in d['series']['tax']]
    rows, passes = tests(d)
    if passes:
        raise SystemExit(f'A forecasting method now passes the bar: {passes}. The owner decides before anything is said about it.')
    return {
        'note': d['note'], 'publisher': d['publisher'], 'index': d['index'], 'months': SHORT, 'years': years,
        'latest': {'fy': R[-1]['fy'], 'at': R[-1]['at'], 'url': R[-1]['url'], 'sha256': R[-1]['sha256'],
                   'pages': {k: v[-1] for k, v in d['summary'].items()}, 'lines': latest_lines(d)},
        'lines': [{'key': k, 'name': n, 'values': {str(fy): line(d, k, fy) for fy in years}} for k, n in SHOWN],
        # tax is the first table of each report; the page after it onward holds every other line used here
        'books': {str(fy): {'url': R[c[0]]['url'], 'page': c[1], 'fy': R[c[0]]['fy'], 'at': R[c[0]]['at']} for fy in years for c in [[x for x in d['series']['tax'][str(fy)]['cite'] if x][-1]]},
        'audited': audited(d), 'tests': rows, 'projectionPublished': False,
        'reading': {**d['reading'], 'checks': check(d, quiet=True)[1], 'unread': len(d['unread']), 'unproved': len(d['unproved']), 'points': sum(v is not None for fy in years for v in line(d, 'revenueReceipts', fy))},
        'explained': [{**e, 'fy': label(e['fy']), 'at': [SHORT[i] for i in e['at']]} for e in EXPLAINED],
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('what', choices=['extract', 'check'])
    ap.add_argument('--dir', type=Path)
    a = ap.parse_args()
    if a.what == 'extract':
        OUT.write_text(json.dumps(build(a.dir), separators=(',', ':')) + '\n')
    problems, _ = check()
    sys.exit(1 if problems else 0)
