#!/usr/bin/env python3
"""What the CAG says still needs action: State Finances Audit Report (SFAR) 2024-25, with the 2023-24 edition for comparison.

Reads the auditor's own tables on unsettled paperwork, unfinished projects, tax arrears, the timing of spending,
off-budget borrowing and guarantees. Every table must add up; several must also equal other books on this site.

  python3 scripts/audit_followup.py extract --pdf ../source-pdfs/cag-sfar/SFAR_2024-25.pdf --previous ../source-pdfs/cag-sfar/SFAR_2023-24.pdf
  python3 scripts/audit_followup.py check
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import finance_accounts as fa
import fiscal_rules

OUT = ROOT / 'data' / 'accounts' / 'audit-followup.json'
PREV_SOURCE = 'cag-tn-sfar-2023-24'
PREV_URL = 'https://cag.gov.in/webroot/uploads/download_audit_report/2025/English-SFAR-2023-24-068f705991fcd54.32361460.pdf'
MONTHS = ['Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar']
N = r'([\d,]+(?:\.\d+)?|-{2,3})'


def num(t):
    return 0.0 if set(t) == {'-'} else float(t.replace(',', ''))


class Book:
    def __init__(self, pdf):
        self.pages = fa.pages(Path(pdf))
        self.flat = [re.sub(r'\s+', ' ', p) for p in self.pages]
        self.sha = hashlib.sha256(Path(pdf).read_bytes()).hexdigest()

    def page(self, title):
        hits = [i for i, p in enumerate(self.flat) if title in p and 'TABLE OF CONTENTS' not in p]
        if len(hits) != 1:
            raise SystemExit(f'{title!r}: found on {len(hits)} pages')
        return hits[0]

    def rows(self, title, pattern, end='Total'):
        """Lines after a table title that match, up to and including the total line."""
        i = self.page(title)
        lines = self.pages[i].split('\n')
        start = next(k for k, l in enumerate(lines) if title in re.sub(r'\s+', ' ', l))
        out = []
        for l in lines[start + 1:]:
            m = re.match(pattern, re.sub(r'\s+', ' ', l.strip()))
            if m:
                out.append(m.groups())
            if re.match(rf'\s*{end}\b', l, re.I):
                break
        return i + 1, out

    def say(self, pattern):
        """The auditor's own words, matched exactly once."""
        hits = [(i, m.group(0)) for i, p in enumerate(self.flat) for m in re.finditer(pattern, p)]
        if len(hits) != 1:
            raise SystemExit(f'quote {pattern[:50]!r}: {len(hits)} matches')
        return {'page': hits[0][0] + 1, 'text': re.sub(r'(?<=\w)- (?=aid\b)', '-', hits[0][1])}


def extract(pdf, previous):
    b, o = Book(pdf), Book(previous)
    d = {'source': fiscal_rules.SOURCE, 'sha256': b.sha, 'asAt': '2025-03-31', 'unit': 'Rs crore',
         'previous': {'source': PREV_SOURCE, 'url': PREV_URL, 'sha256': o.sha}}

    pg, r = b.rows('Table 3.6: Age-wise pendency', rf'(Upto 2016-17|\d{{4}}-\d\d|Total) (\d+) {N}$')
    d['utilisation'] = {'page': pg, 'rows': [{'label': a, 'n': int(n), 'amount': num(x)} for a, n, x in r],
                        'said': b.say(r'As of March 2025, 310 outstanding UCs.*?relating to 13 grants'),
                        'risk': b.say(r'To the extent of non-submission of UCs, there is a risk.*?beneficiaries\.'),
                        'later': b.say(r'out of ₹802\.86 crore, ₹800 crore was towards.*?due date of submission\.')}
    pg, r = b.rows('Table 3.7: Age-wise pending adjustment of TA bills', rf'(More than .*?years|less than 1 year|TOTAL) (\d+) {N}$', 'TOTAL')
    d['advances'] = {'page': pg, 'rows': [{'label': a, 'n': int(n), 'amount': num(x)} for a, n, x in r],
                     'rule': b.say(r'Such advances are required to be adjusted.*?date of drawal of advances\.')}
    # Who holds them. Chart labels wrap, so each name is tied to its own figure and the order was checked on the page image.
    pg = b.page('Chart 3.2: Outstanding UCs in respect of four major Departments') + 1
    t = b.flat[pg - 1]
    t = t[t.index('Chart 3.2'):t.index('Amount of Outstanding Utilization')]
    v = [float(x) for x in re.findall(r'(?<![\d.])\d{3}\.\d\d', t)]
    g = [int(x) for x in re.findall(r'(?<![\d.])(\d\d)\)', t)]
    d['utilisation']['holders'] = {'page': pg, 'rows': [{'grant': a, 'amount': x} for a, x in zip(g, v)]}
    pg = b.page('Chart 3.3: Pending TA Bills in respect of five major Heads') + 1
    t = b.flat[pg - 1]
    t = t[t.index('Chart 3.3'):t.index('Amount of Pending DC bills')]
    names = ['Government Examinations', 'Public Libraries', 'Welfare of Differently Abled Persons', 'Social Welfare', 'Revenue Administration']
    for a in ('GOVERNMENT EXAMINATION', 'PUBLIC LIBRARIES', 'DIFFERENTLY ABLED', 'SOCIAL WELFARE', 'REVENUE ADMINISTRATION'):
        assert a in t, a
    d['advances']['holders'] = {'page': pg, 'rows': [{'label': a, 'amount': float(x)} for a, x in zip(names, re.findall(r'\d+\.\d\d', t))]}
    d['advances']['later'] = b.say(r'fours? bills under PAOs jurisdiction amounting to ₹12\.58 crore.*?October 2025\.')
    pg, r = b.rows('Table 3.13: Age-wise analysis of arrears of Accounts', r'(?:\d )?(Upto one year|More than .*? years|Total) (\d+)$')
    d['bodies'] = {'page': pg, 'rows': [{'label': a, 'n': int(n)} for a, n in r]}
    pg, r = b.rows('Table 3.15: Profile of misappropriations', rf'(\d+-\d+|21 and above|Total) (\d+) {N}$')
    i = b.pages[pg - 1]
    tail = [re.sub(r'\s+', ' ', l.strip()) for l in i[i.index('Table 3.16'):i.index('Analysis of a case')].split('\n')]
    reasons = [(m.group(1), int(m.group(2)), num(m.group(3))) for l in tail for m in [re.match(rf'\d (.+?) (\d+) {N}$', l)] if m]
    tot = next(m.groups() for l in tail for m in [re.match(rf'Total (\d+) {N}$', l)] if m)
    d['losses'] = {'page': pg, 'rows': [{'label': a, 'n': int(n), 'amount': num(x)} for a, n, x in r],
                   'reasons': [{'label': a.rstrip('.') + (' amount still pending' if a.endswith('recovery of the') else ''), 'n': n, 'amount': x} for a, n, x in reasons], 'reasonsTotal': {'n': int(tot[0]), 'amount': num(tot[1])}}
    at = b.page('(Reference: Paragraph 3.15, Page 104)')
    acc, label = [], ''
    for l in b.pages[at].split('\n'):
        s = re.sub(r'\s+', ' ', l.strip())
        m = re.match(r'(?:(\d{1,2}) )?(.*?) ?((?:\d[\d,.]* ){7}\d[\d,.]*)$', s)
        if m and (m.group(1) or m.group(2) == 'TOTAL'):
            x = m.group(3).split()
            acc.append({'label': (label + ' ' + m.group(2)).strip(), 'n': int(x[6]), 'lakh': num(x[7]), 'kinds': [int(x[0]), int(x[2]), int(x[4])]}); label = ''
        elif acc and s in ('husbandry', 'Education', 'Family Welfare', 'factories', 'Employment', 'Panchayat Raj'):
            acc[-1]['label'] += ' ' + s
        elif s in ('Animal', 'Elementary', 'Health and', 'Inspector of', 'Labour and', 'Rural'):
            label = s
    d['losses']['byDepartment'] = {'page': at + 1, 'rows': acc}
    at = b.page('(Reference: Paragraph 3.13, Page 101)')
    listed = {}   # serial number -> kind of body, from the sub-headings of Appendix 3.1
    kind = None
    for l in '\n'.join(b.pages[at:at + 3]).split('\n'):
        s = re.sub(r'\s+', ' ', l.strip())
        kind = {'University': 'Universities', 'Engineering Colleges': 'Engineering colleges', 'Arts And Science Colleges': 'Arts and science colleges',
                'Polytechnic Colleges': 'Polytechnic colleges', 'Others': 'Other bodies'}.get(s, kind)
        m = re.match(r'(\d{1,2})\. ', s + ' ')
        if m and kind:
            listed[int(m.group(1))] = kind
    d['bodies']['byKind'] = {'page': at + 1, 'last': max(listed), 'rows': [{'label': k, 'n': list(listed.values()).count(k)} for k in dict.fromkeys(listed.values())]}
    d['pac'] = b.say(r'Out of 273 pending paragraphs.*?November 2025\)\.')
    d['pac'].update(pending=273, discussed=31)
    d['pac']['duty'] = b.say(r'The line departments are also required to provide Action Taken Notes.*?within three months of tabling the Reports\.')

    pg, r = b.rows('Table 1.38: Age profile of incomplete projects', rf'(20\d\d|Total) (\d+) {N} {N} {N}$')
    d['projects'] = {'page': pg, 'byYear': [{'label': a, 'n': int(n), 'estimated': num(x), 'inYear': num(y), 'spent': num(z)} for a, n, x, y, z in r]}
    part = b.pages[pg - 1]
    part = part[part.index('1.39'):part.index('Only those projects')]
    acc, label = [], ''
    for l in part.split('\n')[1:]:
        s = re.sub(r'\s+', ' ', l.strip())
        m = re.match(rf'(.*?) ?(\d+) {N} {N} {N}$', s)
        if m:
            acc.append([(label + ' ' + m.group(1)).strip(), int(m.group(2)), *map(num, m.groups()[2:])]); label = ''
        elif s and acc:   # a department's name wraps above and below its figures
            nxt = s
            if s in ('Welfare', 'Endowments'):
                acc[-1][0] += ' ' + s
            else:
                label = (label + ' ' + nxt).strip()
    d['projects']['byDepartment'] = [{'label': re.sub(r'\s+', ' ', a), 'n': n, 'estimated': x, 'inYear': y, 'spent': z} for a, n, x, y, z in acc]
    d['projects']['note'] = 'Only projects whose target year of completion was 2024 or earlier, as listed in Appendix IX of the Finance Accounts.'
    d['projects']['later'] = b.say(r'the project was completed within the original administrative sanction, and the Completion Report was recorded on 11 November 2025\.')
    d['projects']['later']['project'] = b.say(r'restoration of the heritage building at the Government Arts College, Kumbakonam')['text']

    pg = b.page('Table 1.35: Arrears of revenue') + 1
    t = b.flat[pg - 1]
    t = t[t.index('Table 1.35'):t.index('(Source')]
    names = ['Registration Department', 'Prohibition and Excise', 'Transport Department', 'Commercial Taxes Department (other than GST)', 'Commercial Taxes Department (SGST)', 'Total']
    vals = [(num(a), num(c)) for a, c in re.findall(r'(\d[\d,]*\.\d\d) (\d[\d,]*(?:\.\d\d)?|---)(?= |$)', t)]
    d['arrears'] = {'page': pg, 'rows': [{'label': a, 'amount': x, 'over5': y} for a, (x, y) in zip(names, vals)], 'read': len(vals),
                    'pct': 27.18, 'ownRevenue': 213828.0, 'share': b.say(r'Arrears of revenue of the State accounted to 27\.18 per cent.*?crore\)\.'),
                    'reply': b.say(r'The department replied \(January 2026\) that the outstanding amount.*?recovery process\.')}
    m = re.search(r'under SGST and GST were ₹([\d.]+) crore and ₹([\d.]+) crore', d['arrears']['reply']['text'])
    d['arrears']['collectable'] = [float(m.group(1)), float(m.group(2))]

    pg = b.page('Chart 2.7: Trend analysis of expenditure (Month wise)') + 1
    chart = b.pages[pg - 1]
    chart = chart[:chart.index('Percent expenditure')]
    line = next(l for l in chart.split('\n') if len(re.findall(r'\d\d,\d{3}\.\d\d', l)) == 12)
    pct = [float(x) for x in re.findall(r'(?<![\d,.])\d{1,2}\.\d\d(?!\d)', chart)]
    pr, r = b.rows('Table 2.11: Rush of Expenditure during 2024-25', rf'(Last .*?of the year) \(.*?\) {N} {N}$', '\\(Source')
    d['timing'] = {'page': pg, 'months': dict(zip(MONTHS, [num(x) for x in re.findall(r'\d\d,\d{3}\.\d\d', line)])), 'printedPct': sorted(pct),
                   'rushPage': pr, 'rush': [{'label': a, 'amount': num(x), 'pct': num(y)} for a, x, y in r],
                   'rule': b.say(r'government funds should be evenly spent throughout the year.*?financial propriety\.'),
                   'quarters': b.say(r'the State Government has prescribed quarter-wise percentages viz\.,.*?phased manner\.'),
                   'why': b.say(r'Further scrutiny of March 2025 expenditure revealed that the increase was mainly due to major payments made.*?provident funds'),   # the sentence runs over the page break; its second half is whyRest
                   'whyRest': b.say(r'assignments to local bodies, capital expenditure on water supply and sanitation and Roads and bridges\.'),
                   'onlyMarch': b.say(r'for 122 sub heads, entire expenditure \(₹12,469\.02 crore\) was incurred only in the month of March 2025')}
    d['announced'] = [{'page': q['page'], 'text': q['text']} for q in (
        b.say(r'the Government had provided only ₹1,700 crore \(48\.57 per cent\) as against the budget commitment of ₹3,500 crore'),
        b.say(r'the Government had not provided any funds for the above scheme during 2024-25 as the scheme was administratively sanctioned and launched only during the month of August of the succeeding year\.'))]
    names = re.findall(r'announced a new scheme “([^”]+)”', b.flat[d['announced'][0]['page'] - 1])   # in the order the page discusses them
    if len(names) != 2 or d['announced'][0]['page'] != d['announced'][1]['page']:
        raise SystemExit(f'announced schemes: {names}')
    for r, name in zip(d['announced'], names):
        r['scheme'] = name

    pg = b.page('Table 3.1: Details of outstanding Off-Budget Borrowings') + 1
    t = b.flat[pg - 1]
    t = t[t.index('Table 3.1: Details'):t.index('(Source')]
    v = re.findall(rf'([\d,]+\.\d\d) (---?|[\d,]+\.\d\d) ([\d,]+\.\d\d) ([\d,]+\.\d\d)', t)
    who = ['Tamil Nadu Rural Housing and Infrastructure Development Corporation', 'Water and Sanitation Pooled Fund (Tamil Nadu Urban Infrastructure Financial Services Limited)',
           'Tamil Nadu Water Resources Conservation and River Restoration Corporation', 'Total']
    d['offBudget'] = {'page': pg, 'rows': [{'label': a, 'opening': num(x[0]), 'raised': num(x[1]), 'repaid': num(x[2]), 'closing': num(x[3])} for a, x in zip(who, v)], 'read': len(v),
                      'undisclosed': b.say(r'However, the Government had not disclosed the above borrowings as OBBs in their statements\.'),
                      'undisclosedOutstanding': {'page': pg + 1, 'TNUIFSL': 0.38, 'TUFIDCO': 9.15},
                      'said': b.say(r'Since these OBBs do not form part of the outstanding liabilities shown in the Finance Accounts, there was a lack of transparency.*?end of the year\.')}
    for k, amt in (('TNUIFSL', '0.38'), ('TUFIDCO', '9.15')):
        assert re.search(rf'{k} ?- ?{amt}', b.flat[pg]), k
    q = o.page('Table 2.30: Details of outstanding Off-Budget Borrowings')
    t = o.flat[q]
    m = re.search(r'Total ([\d,.]+) ([\d,.]+) ([\d,.]+) ([\d,.]+) \(Source', t[t.index('Table 2.30'):])
    d['offBudget']['previousEditionClosing'] = {'page': q + 1, 'value': num(m.group(4))}

    pg = b.page('Table 1.34: Guarantees given by the State Government') + 1
    ends = next(re.sub(r'\s+', ' ', l) for l in b.pages[pg - 1].split('\n') if len(re.findall(r'(?<!\d)\d{0,1},?\d\d,\d{3}(?!\d)', l)) == 10)
    d['guarantees'] = {'page': pg, 'yearEnd': dict(zip(fiscal_rules.YEARS, [num(x) for x in re.findall(r'[\d,]+', ends)])),
                       'said': b.say(r'the total outstanding guarantees of the State Government constituted 54\.80 per cent.*?prescribed for guarantees by the Government\.'),
                       'power': b.say(r'the outstanding guarantees for ₹1,45,011 crore as on 31 March 2025 related to Power Sector.*?Others \(₹25,187 crore\)\.'),
                       'parts': {'Power sector': 113435, 'State finance corporations': 5903, 'Co-operatives': 279, 'Urban development and housing': 207, 'Others': 25187},
                       'pctReceipts': 54.80, 'pctGsdp': 4.65,
                       'feeShortfall': b.say(r'against the estimated receivable guarantee fees of ₹776\.33 crore.*?₹55\.75 crore\.')}

    # Opening balances: the four with a footnote print the footnote number glued to the figure (12 + 29,540).
    g = d['guarantees']
    t = b.flat[pg - 1]
    row = t[t.index('Outstanding amount of guarantees'):t.index('at the beginning of the year')]
    noted = {int(k): num(v) for k, v in re.findall(r'\b(1[2-5])(\d\d,\d{3})\b', row)}
    plain = [num(v) for v in re.findall(r'(?<![\d,])(?:\d,)?\d\d,\d{3}(?![\d,])', row)]
    fn = {12: '2017-18', 13: '2019-20', 14: '2020-21', 15: '2021-22'}
    g['yearStart'] = {**dict(zip([y for y in fiscal_rules.YEARS if y not in fn.values()], plain)), **{fn[k]: v for k, v in noted.items()}}
    g['why'] = {}
    for k, y in fn.items():
        g['why'][y] = re.search(rf' {k} (Differs from .*?)(?= {k + 1} Differs| 53 ?$)', t).group(1).strip()
    d['backToBack'] = {**b.say(r'Outstanding back-to-back loan \(₹ 6,241 crore \(2020-21\).*?by the State to the GoI\.(?= As seen)'),
                       'values': {'2020-21': 6241, '2021-22': 14336, '2022-23': 14336, '2023-24': 3437, '2024-25': 3437}}
    d['targetSaid'] = {'above': b.say(r'Although the fiscal deficit marginally exceeded the three per cent threshold.*?gradual fiscal consolidation\.'),
                       'estimates': b.say(r'During the year 2024-25, the State was unable to contain the revenue surplus-GSDP and fiscal deficit-GSDP ratios.*?remained within the target\.'),
                       'within': b.say(r'For the year 2024-25, the State targeted the debt stock to be within 28\.90 per cent.*?within the targets fixed\.')}

    p = o.page('Table 1.4: Compliance with provisions of State TNFR Act')
    t = o.flat[p]
    five = fiscal_rules.YEARS[4:9]
    gs = re.search(r'GSDP at current ((?:[\d,]+ ){5})', t).group(1).split()
    fd = re.search(r'fiscal deficit to 3 per ((?:\(-\) [\d,]+ ){5})', t) or re.search(r'fiscal ((?:\(-\) [\d,]+ ){5})\(as percentage', t)
    fp = re.findall(r'\((\d\.\d\d)\)', t)[:5]
    ratio = re.search(r'29\.10 per cent ((?:\d\d\.\d\d ){5})', t).group(1).split()
    d['previousEdition'] = {'page': p + 1, 'gsdp': dict(zip(five, map(num, gs))), 'fiscalDeficitPct': dict(zip(five, map(float, fp))),
                            'liabilitiesPct': dict(zip(five, map(float, ratio))),
                            'misprint': {'fy': '2022-23', 'table': 3.46, 'chart': 3.42, 'chartPage': p},
                            'note': 'The 2023-24 edition counts off-budget borrowing in liabilities; the 2024-25 edition does not.'}
    assert '-3.42' in o.pages[p - 1], 'chart figure not on the page cited'
    OUT.write_text(json.dumps(d, indent=1, ensure_ascii=False) + '\n')
    return d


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

    adds('utilisation certificates', d['utilisation']['rows'], 9, ('n', 'amount'))
    eq('utilisation: 310 due less 198 cleared', 310 - 198, d['utilisation']['rows'][-1]['n'])
    eq('utilisation: amount due less cleared', 6632.30 - 4443.66, d['utilisation']['rows'][-1]['amount'], 0.011)
    adds('advances', d['advances']['rows'], 5, ('n', 'amount'))
    adds('bodies', d['bodies']['rows'], 4, ('n',))
    adds('losses', d['losses']['rows'], 6, ('n', 'amount'))
    adds('loss reasons', d['losses']['reasons'] + [d['losses']['reasonsTotal']], 6, ('n', 'amount'))
    for k in ('n', 'amount'):
        eq(f'losses: two tables agree on {k}', d['losses']['rows'][-1][k], d['losses']['reasonsTotal'][k])
    dep = d['losses']['byDepartment']['rows']
    adds('losses by department', dep, 26, ('n', 'lakh'), 0.02)
    eq('losses by department: cases', dep[-1]['n'], d['losses']['rows'][-1]['n'])
    eq('losses by department: amount in crore', dep[-1]['lakh'] / 100, d['losses']['rows'][-1]['amount'], 0.011)
    for r in dep:
        eq(f'losses, {r["label"]}: kinds add up', sum(r['kinds']), r['n'])
    kinds = d['bodies']['byKind']
    eq('late accounts by kind of body', sum(r['n'] for r in kinds['rows']), d['bodies']['rows'][-1]['n'])
    eq('late accounts: last serial number', kinds['last'], d['bodies']['rows'][-1]['n'])
    for name, want in (('utilisation', 4), ('advances', 5)):
        h = d[name]['holders']['rows']
        eq(f'{name}: holders read', len(h), want)
        n += 1
        if sum(r['amount'] for r in h) > d[name]['rows'][-1]['amount']:
            P.append(f'{name}: the largest holders exceed the total')
    eq('certificates: Grant 42 equals the figure in the text', d['utilisation']['holders']['rows'][0]['amount'], float(re.search(r'₹([\d.]+) crore', d['utilisation']['later']['text']).group(1)))
    eq('arrears: collectable figures read', len(d['arrears']['collectable']), 2)
    for t in ('byYear', 'byDepartment'):
        adds(f'projects {t}', d['projects'][t], 7 if t == 'byYear' else 6, ('n', 'estimated', 'inYear', 'spent'))
    for k in ('n', 'estimated', 'inYear', 'spent'):
        eq(f'projects: two tables agree on {k}', d['projects']['byYear'][-1][k], d['projects']['byDepartment'][-1][k])
    adds('arrears', d['arrears']['rows'], 6, ('amount', 'over5'))
    eq('arrears: lines on the page', d['arrears']['read'], 6)
    eq('arrears as a share of own revenue', round(100 * d['arrears']['rows'][-1]['amount'] / d['arrears']['ownRevenue'], 2), d['arrears']['pct'], 0.011)
    rules = json.loads(fiscal_rules.OUT.read_text())
    m = {r['no']: r['actual'] for r in rules['mtfp2024_25']['rows']}
    eq('own revenue equals own tax plus non-tax in the plan table', m[1] + m[2], d['arrears']['ownRevenue'], 1.1)

    M = d['timing']['months']
    total = sum(M.values())
    eq('months read', len(M), 12)
    for i, (a, b_) in enumerate(zip(sorted(round(100 * v / total, 2) for v in M.values()), d['timing']['printedPct'])):
        eq(f'monthly share {i}', a, b_, 0.011)
    eq('monthly shares printed', len(d['timing']['printedPct']), 12)
    R = d['timing']['rush']
    eq('last quarter', M['Jan'] + M['Feb'] + M['Mar'], R[0]['amount'], 0.011)
    eq('March', M['Mar'], R[1]['amount'])
    for r in R:
        eq(f'{r["label"]} share', round(100 * r['amount'] / total, 2), r['pct'], 0.011)
    app = json.loads((ROOT / 'data' / 'accounts' / 'appropriation-2024-25.json').read_text())
    eq('twelve months equal the Appropriation Accounts total', total, sum(app['totals']['Grand Total']['spent'].values()), 0.02)

    O = d['offBudget']['rows']
    adds('off-budget', O, 4, ('opening', 'raised', 'repaid', 'closing'))
    eq('off-budget lines on the page', d['offBudget']['read'], 4)
    for r in O:
        eq(f'off-budget {r["label"][:30]}', r['opening'] + r['raised'] - r['repaid'], r['closing'], 0.011)

    G, T = rules['gsdp']['values'], rules['table131']
    g = d['guarantees']
    end = g['yearEnd']['2024-25']
    eq('guarantee parts', sum(g['parts'].values()), end, 1.1)
    eq('guarantees against receipts', round(100 * end / m_prev_receipts(), 2), g['pctReceipts'], 0.011)
    eq('guarantees against GSDP', round(100 * end / G['2024-25'], 2), g['pctGsdp'], 0.011)
    L = {b['fy']: b for b in json.loads((ROOT / 'data' / 'accounts' / 'liabilities.json').read_text())['books']}
    for y, b_ in L.items():
        eq(f'guarantees {y} equal Statement 9', g['yearEnd'][y], b_['guarantees']['closing'], 1.0)
        eq(f'liabilities {y}: Statement 6 less back-to-back loans', b_['liabilities']['total']['closing'] - d['backToBack']['values'].get(y, 0), T['liabilities'][y], 1.0)

    eq('guarantee opening balances read', len(g['yearStart']), 10)
    for before, y in zip(fiscal_rules.YEARS, fiscal_rules.YEARS[1:]):
        if y in g['why']:
            eq(f'guarantees {y}: restated opening equals Statement 9', g['yearStart'][y], L[y]['guarantees']['opening'], 1.0)
        else:
            eq(f'guarantees {y}: opening equals the year before', g['yearStart'][y], g['yearEnd'][before])

    E = d['previousEdition']
    for y in E['gsdp']:
        slip = E['misprint'] if y == E['misprint']['fy'] else None
        if slip:   # the table's figure is kept as printed; the chart in the same report must match the arithmetic
            eq(f'2023-24 edition {y}: table figure as recorded', E['fiscalDeficitPct'][y], slip['table'])
            eq(f'2023-24 edition {y}: chart figure', round(100 * T['fiscalDeficit'][y] / E['gsdp'][y], 2), slip['chart'], 0.011)
        else:
            eq(f'2023-24 edition {y}: fiscal deficit ratio', round(100 * T['fiscalDeficit'][y] / E['gsdp'][y], 2), E['fiscalDeficitPct'][y], 0.011)
        n += 1
        if (E['fiscalDeficitPct'][y] > 3) != (T['fiscalDeficitPct'][y] > 3):
            P.append(f'{y}: the two editions disagree on which side of 3 per cent the deficit falls')
    if not quiet:
        print(f'figures checked: {n}, problems: {len(P)}')
        for p in P[:20]:
            print('  PROBLEM', p)
    return P, {'checked': n, 'monthsTotal': round(total, 2)}


def m_prev_receipts():
    """2023-24 revenue receipts as printed in the 2024-25 Finance Accounts."""
    return next(b for b in json.loads(fa.OUT.read_text())['books'] if b['fy'] == '2024-25')['receipts']['printedTotal']['prev']


def block(d=None):
    d = d or json.loads(OUT.read_text())
    problems, rep = check(d, quiet=True)
    R = json.loads(fiscal_rules.OUT.read_text())
    E = d['previousEdition']
    editions = [{'fy': y, 'gsdpNew': R['gsdp']['values'][y], 'gsdpOld': E['gsdp'][y], 'fdNew': R['table131']['fiscalDeficitPct'][y], 'fdOld': E['fiscalDeficitPct'][y]} for y in E['gsdp']]
    keep = {k: v for k, v in d.items() if k not in ('sha256', 'unit')}
    keep['timing'] = {k: v for k, v in d['timing'].items() if k != 'printedPct'}
    return {**keep, 'editions': editions, 'reconciliation': {**rep, 'problems': problems},
            'meaning': 'These are the auditor’s counts on 31 March 2025. A pending paper is not proof that money was lost, and some items have been settled since. They are questions to ask, not findings of wrongdoing.'}


def sources():
    d = json.loads(OUT.read_text())['previous']
    return {d['source']: {'id': d['source'], 'title': 'State Finances Audit Report of the Comptroller and Auditor General of India for the year ended 31 March 2024, Government of Tamil Nadu (Report No. 2 of 2025)',
                          'publisher': 'Comptroller and Auditor General of India', 'url': d['url'], 'sha256': d['sha256'], 'period': '2023-24', 'confidence': 'OPENED',
                          'short': 'CAG audit report 2023-24', 'note': 'Read for comparison with the 2024-25 edition: Tables 1.4 and 2.30. Page numbers are PDF pages.'}}


def main(argv):
    if len(argv) >= 2 and argv[1] == 'extract':
        extract(argv[argv.index('--pdf') + 1], argv[argv.index('--previous') + 1])
    return 1 if check()[0] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
