#!/usr/bin/env python3
"""Turn the audited Finance Accounts into the history block of budget.json.

Everything here is arithmetic on figures that scripts/finance_accounts.py has already reconciled to printed totals.
No figure is estimated, no gap is filled and no projection is published: the back-test below reports how far simple
methods would have been from the audited result, and that is all.
"""
import json, statistics, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finance_accounts as fa
import monthly_accounts

ROOT = Path(__file__).resolve().parent.parent
LABELS = {'receipts': 'Revenue receipts', 'revenueExpenditure': 'Revenue expenditure', 'capitalExpenditure': 'Capital expenditure'}
BREAKS = [
    {'fy': '2017-18', 'note': 'GST began on 1 July 2017. Sales-tax and entry-tax heads fall and the GST heads start, so head-level changes across this year are not like for like.'},
    {'fy': '2020-21', 'note': 'Covid-19 year. Receipts were flat and several heads moved sharply.'},
]
# A budget head whose audited figure sits under more than one CAG head in 2024-25. Figures are added, never adjusted.
RECLASSIFIED = {
    '0853': {'add': ['0803'], 'note': 'From 2024-25 the CAG book shows coal and lignite royalties under a new head, 0803; before that they were inside this head '
                                      '(footnote to Statement 3, Finance Accounts 2024-25 Volume I). The budget book has no head 0803, so the 2024-25 actual here adds the two heads.'},
}
# What the CAG's own footnotes say on the page a 2024-25 figure is read from. Quoted in substance; the page is cited with the figure.
SOURCE_NOTES = {
    '0049': 'CAG footnote on the source page: the "Other receipts" line of this head includes Rs 15,075 crore of interest on DCPS deposits with LIC, '
            'and the head includes a Rs 2,143 crore pro-rata adjustment for irrigation projects.',
    '0075': 'CAG footnote on the source page: includes a Rs 4.17 crore pro-rata pension adjustment from irrigation projects and Rs 8.97 crore gain on sale of securities.',
    '2015': 'CAG footnote on the source page: includes Rs 100 crore received from the Union government as reimbursement of election expenses.',
    '2701': 'CAG footnote on the source page: includes a Rs 1,059 crore pro-rata adjustment under irrigation heads of account.',
}
MIN_TRAIN = 4          # years of history before the first test year
MIN_TESTS_TO_PUBLISH = 10   # test years needed before an error range would mean anything


def pct(a, b):
    return None if not b else round(100 * (a - b) / abs(b), 1)


def sources(doc):
    out = {}
    for b in doc['books']:
        out[b['source']] = {
            'id': b['source'], 'title': f"Finance Accounts {b['fy']}, Volume II, Government of Tamil Nadu",
            'publisher': 'Comptroller and Auditor General of India; Accountant General (A&E), Tamil Nadu',
            'url': b['url'], 'period': b['fy'], 'sha256': b['sha256'], 'confidence': 'OPENED',
            'note': 'Audited accounts. Read from the PDF text layer by scripts/finance_accounts.py. Page numbers are PDF pages.'}
    return out


def totals(doc):
    """Printed grand totals, one per year. A year's own book wins over the next book's previous-year column."""
    out = []
    for key in fa.STATEMENTS:
        vals, cite = {}, {}
        for b in doc['books']:
            g = b[key]['printedTotal']
            for fy, col in ((b['previous'], 'prev'), (b['fy'], 'cur')):
                if col == 'prev' and fy in vals:
                    continue
                vals[fy] = g[col]
                cite[fy] = {'source': b['source'], 'page': g['page'], 'column': 'own' if col == 'cur' else 'previous-year'}
        out.append({'key': key, 'label': LABELS[key], 'values': dict(sorted(vals.items())), 'cite': cite})
    return out


def reconciliation(doc):
    problems, rep = fa.check(doc, quiet=True)
    flags = [{'fy': b['fy'], 'statement': key, 'code': c, 'flags': h['flags'], 'page': h['page']}
             for b in doc['books'] for key in fa.STATEMENTS for c, h in b[key]['heads'].items() if h.get('flags')]
    pairs = sum(len(set(b[key]['heads']) & set(n[key]['heads'])) for b in doc['books'] for n in doc['books'] if n['previous'] == b['fy'] for key in fa.STATEMENTS)
    return {'problems': problems, 'totalsChecked': len(rep['grandTotals']), 'totalsMatched': sum(g['ok'] for g in rep['grandTotals']),
            'headsComparedAcrossBooks': pairs, 'headsDifferentAcrossBooks': len(rep['crossBook']),
            'budgetBook': rep['budgetBook'], 'rowsNeedingCare': flags,
            'basis': 'Every statement is added up head by head and compared with the total the book prints, for the year and for the year before. '
                     'A year read from its own book is compared with the same year in the next book. '
                     'The 2023-24 figures are also compared with the "Accounts 2023-24" column of the 2025-26 budget books.'}


def estimates_2024_25(doc, budget_receipts, budget_demands, budget_totals):
    """What the 2024-25 budget and revised estimates said against what the audited accounts recorded."""
    book = next(b for b in doc['books'] if b['fy'] == '2024-25')

    def row(code, name, be, re, heads, page):
        parts = {c: heads[c]['cur'] for c in [code] + RECLASSIFIED.get(code, {}).get('add', []) if c in heads and 'cur' in heads[c]}
        actual = round(sum(parts.values()), 4)
        note = ' '.join(x for x in (RECLASSIFIED.get(code, {}).get('note'), SOURCE_NOTES.get(code)) if x)
        return {'code': code, 'name': name, 'be': be, 're': re, 'actual': actual, 'actualVsBudgetPct': pct(actual, be),
                'actualVsRevisedPct': pct(actual, re), 'page': page, **({'actualParts': parts} if len(parts) > 1 else {}), **({'note': note} if note else {})}

    tot = []
    for key, tkey in (('receipts', 'revenueReceipts'), ('revenueExpenditure', 'revenueExpenditure')):
        g = book[key]['printedTotal']
        t = {'code': None, 'name': LABELS[key], 'be': round(budget_totals[tkey]['be_2024_25'], 2), 're': round(budget_totals[tkey]['re_2024_25'], 2),
             'actual': g['cur'], 'page': g['page']}
        t.update(actualVsBudgetPct=pct(t['actual'], t['be']), actualVsRevisedPct=pct(t['actual'], t['re']))
        if key == 'receipts':
            t['note'] = 'The audited total includes head 0049 Interest Receipts, where a CAG footnote records Rs 15,075 crore of interest on DCPS deposits with LIC.'
        tot.append(t)
    folded = {c for v in RECLASSIFIED.values() for c in v['add']}
    unmatched = []

    def one_sided(statement, cag, budget_codes, budget_rows):
        for c, h in cag.items():
            if c not in budget_codes and c not in folded and h.get('cur'):
                unmatched.append({'statement': statement, 'code': c, 'name': h['name'], 'side': 'CAG book only', 'actual': h['cur'], 'page': h['page']})
        for c, (name, be, re) in budget_rows.items():
            if c not in cag and (be or re):
                unmatched.append({'statement': statement, 'code': c, 'name': name, 'side': 'budget book only', 'be': round(be, 4), 're': round(re, 4)})

    rh = book['receipts']['heads']
    rec = [row(h['code'], h['name'], h['be_2024_25'], h['re_2024_25'], rh, rh[h['code']]['page']) for h in budget_receipts if 'cur' in rh.get(h['code'], {})]
    one_sided('receipts', {c: h for c, h in rh.items() if c[0] != '4'}, {h['code'] for h in budget_receipts},
              {h['code']: (h['name'], h['be_2024_25'], h['re_2024_25']) for h in budget_receipts})
    spend = {}
    for d in budget_demands:
        for h in d['heads']:
            e = spend.setdefault(h['code'], {'name': h['name'], 'be': 0, 're': 0})
            e['be'] += h['be_2024_25']; e['re'] += h['re_2024_25']
    sp = []
    for key in ('revenueExpenditure', 'capitalExpenditure'):
        hs, firsts = book[key]['heads'], fa.STATEMENTS[key][4]
        for code, a in hs.items():
            if code in spend and 'cur' in a:
                sp.append(row(code, spend[code]['name'], round(spend[code]['be'], 4), round(spend[code]['re'], 4), hs, a['page']))
        one_sided(key, hs, set(spend), {c: (v['name'], v['be'], v['re']) for c, v in spend.items() if c[0] in firsts})
    return {'source': book['source'], 'totals': tot, 'receipts': rec, 'spending': sp, 'unmatched': unmatched,
            'basis': 'Budget and revised estimates are from the 2025-26 budget books. The actual is the audited figure in the CAG Finance Accounts 2024-25. '
                     'Spending estimates are added across demands by major head. Loan and debt heads are not compared. '
                     'Heads that appear in only one of the two books are listed, not dropped.'}


def _methods(train):
    last = train[-1]
    ratios = [b / a for a, b in zip(train, train[1:]) if a > 0 and b > 0]
    mean_growth = statistics.geometric_mean(ratios) if ratios else 1
    return {'same-as-last-year': last, 'average-past-growth': last * mean_growth, 'last-year-growth': last * (ratios[-1] if ratios else 1)}


def backtest(tot, heads):
    """Rolling one-year-ahead test on audited annual figures. Reports errors; publishes no projection."""
    def run(values):
        ys = sorted(values)
        rows = []
        for i in range(MIN_TRAIN, len(ys)):
            train = [values[y] for y in ys[:i]]
            actual = values[ys[i]]
            if actual == 0 or min(train) <= 0:
                continue
            rows.append({'fy': ys[i], 'actual': actual, 'errorPct': {m: round(100 * (v - actual) / abs(actual), 1) for m, v in _methods(train).items()}})
        return rows
    out_tot = []
    for t in tot:
        rows = run(t['values'])
        out_tot.append({'key': t['key'], 'label': t['label'], 'tests': rows,
                        'medianAbsErrorPct': {m: round(statistics.median(abs(r['errorPct'][m]) for r in rows), 1) for m in rows[0]['errorPct']}})
    pooled = {}
    n_heads = 0
    for key, hs in heads.items():
        for h in hs:
            v = h['values']
            if len(v) < 9 or v[max(v)] < 1000:
                continue
            n_heads += 1
            for r in run(v):
                for m, e in r['errorPct'].items():
                    pooled.setdefault(m, []).append(abs(e))
    n_tests = len(out_tot[0]['tests'])
    return {'method': f'Each test year is predicted from the audited years before it only, starting once {MIN_TRAIN} years are available. '
                      'Three simple methods are compared; the error is the prediction minus the audited figure, as a percentage.',
            'totals': out_tot,
            'largeHeads': {'heads': n_heads, 'basis': 'Major heads of Rs 1,000 crore or more in 2024-25 with all nine years present',
                           'medianAbsErrorPct': {m: round(statistics.median(v), 1) for m, v in pooled.items()}},
            'testYears': n_tests, 'projectionPublished': False,
            'whyNoProjection': f'Only {n_tests} test years, one of them the Covid-19 year, are too few to put an honest error range on a projection '
                               f'(this site asks for at least {MIN_TESTS_TO_PUBLISH}). Annual figures also say nothing about the months inside a year. '
                               f'The monthly accounts were tested separately: over {MONTHLY_TESTS} years, no method beat a simple baseline both with and without the Covid-19 year.'}


MONTHLY_TESTS = len(monthly_accounts.backtest(json.loads(monthly_accounts.OUT.read_text()), 'revenueReceipts', 7))


def compile_history(budget_receipts, budget_demands, budget_totals):
    doc = json.loads(fa.OUT.read_text())
    heads = fa.series(doc)
    tot = totals(doc)
    rec = reconciliation(doc)
    for hs in heads.values():
        for h in hs:
            n = RECLASSIFIED.get(h['code'], {}).get('note') or next((f'Shown separately by the CAG from 2024-25; earlier years are inside head {k}.' for k, v in RECLASSIFIED.items() if h['code'] in v['add']), None)
            if n:
                h['note'] = n
    books = [b['source'] for b in doc['books']]
    for row in tot + [h for hs in heads.values() for h in hs]:   # compact citation: [index into books, PDF page]
        row['cite'] = {fy: [books.index(c['source']), c['page']] for fy, c in row['cite'].items()}
    return {
        'books': books,
        'years': fa.years(doc), 'unit': 'Rs crore, nominal (not adjusted for inflation)', 'publisher': doc['publisher'],
        'note': 'Audited actuals from the CAG Finance Accounts, Volume II, Statements 14, 15 and 16. Loans, public debt and the Public Account are not in these three statements.',
        'gaps': ['The 2023-24 book is published as page images, so 2023-24 is read from the 2024-25 book\'s previous-year column.',
                 '2015-16 and earlier are not loaded: those books use the older Plan and Non-Plan layout and have not been reconciled.',
                 'History is by major head of account. History by department needs the Appropriation Accounts, and only 2024-25 is loaded.'],
        'breaks': BREAKS, 'totals': tot, 'heads': heads, 'reconciliation': rec,
        'estimates2024_25': estimates_2024_25(doc, budget_receipts, budget_demands, budget_totals),
        'backtest': backtest(tot, heads),
    }, sources(doc)


if __name__ == '__main__':
    b = ROOT / 'data' / 'budget' / '2025-26'
    h, _ = compile_history(json.loads((b / 'receipts.json').read_text())['heads'], json.loads((b / 'demands.json').read_text())['demands'],
                           json.loads((b / 'totals.json').read_text())['totals'])
    r = h['reconciliation']
    print('years', h['years'][0], 'to', h['years'][-1], '| totals', r['totalsMatched'], 'of', r['totalsChecked'], '| heads across books', r['headsComparedAcrossBooks'], 'different', r['headsDifferentAcrossBooks'])
    for t in h['totals']:
        print(t['label'], {k: round(v) for k, v in t['values'].items()})
    for t in h['estimates2024_25']['totals']:
        print('2024-25', t['name'], 'BE', t['be'], 'RE', t['re'], 'actual', t['actual'], t['actualVsBudgetPct'], t['actualVsRevisedPct'])
    for t in h['backtest']['totals']:
        print('backtest', t['label'], t['medianAbsErrorPct'], [(r['fy'], r['errorPct']) for r in t['tests']])
    print('large heads', h['backtest']['largeHeads'])
