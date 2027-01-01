#!/usr/bin/env python3
"""Compile the budget books and the coverage map into dist/data/budget.json.

  python3 scripts/money_map.py            write dist/data/budget.json
  python3 scripts/money_map.py --print    print the coverage summary and the checks

Three coverage measures are kept apart, each with its denominator:
  accounting    rupees tied to a cited line that adds up to the printed total
  purpose       rupees booked under a named purpose rather than the catch-all "Other expenditure" (minor head 800)
  final use     rupees that can be followed to a district, an office or a payee
Checks are arithmetic on cited figures. Each is typed: a "ledger check" (a fixed rule) or a "statistical outlier"
(unusual next to the other departments). Neither is an audit finding and neither says anything was done wrong.
"""
import json, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
SRC = ROOT / 'data' / 'budget' / '2025-26'
RULES_VERSION = '2026-12-09.2'
DISCLAIMER = ('A prompt to look at the source, not a finding. Budget figures are plans; a change can have an ordinary reason, '
              'such as a disaster, a new scheme or a reclassified head. This rests on one budget cycle; a pattern needs three years.')
UNION_SHARE = {'0005', '0008', '0020', '0021', '0028', '0032', '0037', '0038', '0044', '0045'}
BE, RE, BE0, ACC = 'be_2025_26', 're_2024_25', 'be_2024_25', 'accounts_2023_24'


def load(name):
    return json.loads((SRC / name).read_text())


def pct(a, b):
    return None if not b else round(100 * (a - b) / abs(b), 1)


def fmt(v):
    return f'Rs {v:,.0f} crore' if abs(v) >= 100 else f'Rs {v:,.2f} crore'


def group_of(h):
    if h['code'] == '1601':
        return 'grants'
    if h['code'] in UNION_SHARE:
        return 'unionTaxes'
    return 'stateTaxes' if h['code'] < '0046' else 'nonTax'


AUDITED_DISCLAIMER = ('A prompt to look at the source, not a finding. The actual is the audited figure in the CAG Finance Accounts; '
                      'an estimate can miss for ordinary reasons, such as a tax change, a delayed Union transfer, a disaster or a reclassified head.')


def flag(kind, rule, subject, fact, threshold, numbers, source, page, disclaimer=None):
    return {'flagType': kind, 'rule': rule, 'ruleVersion': RULES_VERSION, 'subject': subject, 'observedFact': fact,
            'threshold': threshold, 'numbers': numbers, 'source': source, 'page': page, 'auditStatus': 'not an audit finding',
            'disclaimer': disclaimer or DISCLAIMER}


def history_checks(history, receipts):
    """Checks that need audited actuals: how far the 2024-25 estimates were from the result, and whether the
    2025-26 estimate asks for growth well above anything the audited years show."""
    out, est = [], history['estimates2024_25']
    for kind, rows, floor in (('receipt', est['receipts'], 500), ('spending-head', est['spending'], 1000)):
        for r in rows:
            miss = r['actualVsBudgetPct']
            if r['be'] < floor or miss is None or abs(miss) < 15:
                continue
            word = 'below' if miss < 0 else 'above'
            out.append(flag('ledger-check', 'estimate-far-from-actual', {'kind': kind, 'code': r['code'], 'name': r['name']},
                            f'{r["name"]}: budgeted at {fmt(r["be"])} for 2024-25, revised to {fmt(r["re"])}, and the audited actual was {fmt(r["actual"])} '
                            f'({abs(miss)}% {word} the budget estimate).' + (' ' + r['note'] if r.get('note') else ''),
                            f'Audited 2024-25 actual 15% or more away from the budget estimate; estimates of Rs {floor:,} crore or more.',
                            {k: r[k] for k in ('be', 're', 'actual', 'actualVsBudgetPct', 'actualVsRevisedPct')}, est['source'], r['page'], AUDITED_DISCLAIMER))
    series = {h['code']: h for h in history['heads']['receipts']}
    for h in receipts:
        s = series.get(h['code'])
        if not s or h[BE] < 1000 or '2024-25' not in s['values'] or s['values']['2024-25'] <= 0:
            continue
        ys = sorted(s['values'])
        est_row = next((r for r in est['receipts'] if r['code'] == h['code']), {})
        vals = dict(s['values'])
        for sib in est_row.get('actualParts', {}):   # a head the CAG split in two: compare like with like by adding the parts
            if sib != h['code']:
                for fy, v in series[sib]['values'].items():
                    vals[fy] = round(vals.get(fy, 0) + v, 4)
        growth = [pct(vals[b], vals[a]) for a, b in zip(ys, ys[1:]) if vals[a] > 0]
        if len(growth) < 5:
            continue
        ask, best = pct(h[BE], vals['2024-25']), max(growth)
        if ask >= 20 and ask > best:
            out.append(flag('ledger-check', 'estimate-above-any-audited-year', {'kind': 'receipt', 'code': h['code'], 'name': h['name']},
                            f'{h["name"]}: the 2025-26 budget estimate of {fmt(h[BE])} is {ask}% above the audited 2024-25 actual of {fmt(vals["2024-25"])}. '
                            f'The largest one-year rise in the audited years {ys[0]} to {ys[-1]} was {best}%.' + (' ' + est_row['note'] if est_row.get('note') else ''),
                            'Budget estimate 20% or more above the last audited actual and above the largest audited one-year rise; heads of Rs 1,000 crore or more.',
                            {'askPct': ask, 'largestAuditedRisePct': best, 'actual2024_25': vals['2024-25'], BE: h[BE]},
                            history['books'][s['cite']['2024-25'][0]], s['cite']['2024-25'][1], AUDITED_DISCLAIMER))
    return out


def checks(receipts, demands, rsrc, dsrc):
    out = []
    for h in receipts:
        subj = {'kind': 'receipt', 'code': h['code'], 'name': h['name']}
        nums = {k: h[k] for k in (ACC, BE0, RE, BE)}
        miss = pct(h[RE], h[BE0])
        if h[BE0] >= 100 and miss is not None and miss <= -10 and h[BE] >= h[BE0]:
            out.append(flag('ledger-check', 'estimate-missed-then-raised', subj,
                            f'{h["name"]}: the 2024-25 estimate of {fmt(h[BE0])} was revised down to {fmt(h[RE])} ({miss}%). '
                            f'The 2025-26 estimate is {fmt(h[BE])}, at or above the estimate that was missed.',
                            'Revised estimate at least 10% below the budget estimate, and the next budget estimate not lower; heads of Rs 100 crore or more.',
                            nums, rsrc, h['page']))
        jump = pct(h[BE], h[RE])
        if jump is not None and jump >= 25 and h[BE] - h[RE] >= 500:
            out.append(flag('ledger-check', 'large-planned-rise', subj,
                            f'{h["name"]}: the 2025-26 estimate of {fmt(h[BE])} is {jump}% above the 2024-25 revised estimate of {fmt(h[RE])}.',
                            'Budget estimate at least 25% and Rs 500 crore above the previous revised estimate.', nums, rsrc, h['page']))
    growth = {}
    for d in demands:
        n = d['net']
        subj = {'kind': 'demand', 'code': d['no'], 'name': d['name']}
        nums = {k: n[k] for k in (ACC, BE0, RE, BE)}
        rev = pct(n[RE], n[BE0])
        if rev is not None and abs(rev) >= 10 and abs(n[RE] - n[BE0]) >= 500:
            word = 'down' if rev < 0 else 'up'
            tail = f' ({rev:+}%)' if n[BE0] >= 1 else ' (the original was a token provision)'
            out.append(flag('ledger-check', 'mid-year-revision', subj,
                            f'{d["name"]}: the 2024-25 provision of {fmt(n[BE0])} was revised {word} to {fmt(n[RE])}{tail}.',
                            'Revised estimate at least 10% and Rs 500 crore away from the budget estimate.', nums, dsrc, d.get('netPage', d['page'])))
        jump = pct(n[BE], n[RE])
        if jump is not None and n[RE] >= 500:
            growth[d['no']] = jump
        if jump is not None and abs(jump) >= 25 and abs(n[BE] - n[RE]) >= 1000:
            word = 'above' if jump > 0 else 'below'
            out.append(flag('ledger-check', 'large-planned-change', subj,
                            f'{d["name"]}: the 2025-26 provision of {fmt(n[BE])} is {abs(jump)}% {word} the 2024-25 revised estimate of {fmt(n[RE])}.',
                            'Budget estimate at least 25% and Rs 1,000 crore away from the previous revised estimate.', nums, dsrc, d.get('netPage', d['page'])))
        o = d.get('other800', {}).get(BE, 0)
        if n[BE] and o >= 500 and o / n[BE] >= 0.25:
            out.append(flag('ledger-check', 'other-head-concentration', subj,
                            f'{d["name"]}: {fmt(o)} of the {fmt(n[BE])} provision ({round(100 * o / n[BE], 1)}%) is under the catch-all '
                            f'"Other expenditure" minor head, so its purpose is not named at this level.',
                            'At least 25% and Rs 500 crore of a demand under minor head 800.', {**nums, 'other800': o}, dsrc, d['page']))
    if len(growth) >= 30:  # robust peer comparison needs enough departments to mean anything
        med = statistics.median(growth.values())
        mad = statistics.median(abs(v - med) for v in growth.values()) or 1e-9
        for d in demands:
            g = growth.get(d['no'])
            if g is None:
                continue
            z = round(0.6745 * (g - med) / mad, 1)
            if abs(z) >= 3.5:
                out.append(flag('statistical-outlier', 'growth-outlier', {'kind': 'demand', 'code': d['no'], 'name': d['name']},
                                f'{d["name"]}: planned change of {g:+}% over the revised estimate, against a median of {med:+}% across {len(growth)} demands.',
                                'Robust z-score (median absolute deviation) of 3.5 or more; demands of Rs 500 crore or more.',
                                {'growthPct': g, 'medianPct': med, 'robustZ': z}, dsrc, d.get('netPage', d['page'])))
    return out


def coverage(receipts, demands, totals, borrowing):
    spend = round(sum(d['net'][BE] for d in demands), 2)
    other = round(sum(d.get('other800', {}).get(BE, 0) for d in demands), 2)
    rev = round(totals['revenueReceipts'][BE], 2)
    debt = round(next(b[BE] for b in borrowing if b['label'].startswith('Grand Total')), 2)
    return {
        'year': '2025-26 budget estimates',
        'accounting': [
            {'what': 'Revenue receipts', 'pct': 100.0, 'amount': rev, 'denominator': 'printed revenue receipts',
             'basis': f'{len(receipts)} major heads add up to the printed total'},
            {'what': 'Borrowing', 'pct': 100.0, 'amount': debt, 'denominator': 'printed public-debt receipts',
             'basis': f'{len(borrowing) - 3} lender lines add up to the printed total'},
            {'what': 'Spending', 'pct': 100.0, 'amount': spend, 'denominator': 'all demands, debt charges and debt repayment',
             'basis': f'{sum(len(d["heads"]) for d in demands)} major heads add up to {len(demands)} printed demand totals'},
        ],
        'purpose': {'pct': round(100 * (spend - other) / spend, 1), 'named': round(spend - other, 2), 'other': other, 'denominator': spend,
                    'basis': 'Share of provisions under a named minor head. The rest is under the catch-all "Other expenditure" (minor head 800).'},
        'finalUse': [{'level': 'District', 'pct': 0}, {'level': 'Office', 'pct': 0}, {'level': 'Supplier or beneficiary', 'pct': 0}],
        'finalUseBasis': 'No public document gives state spending by district, office or payee.',
        'limits': ['These percentages describe the state government\'s own accounts only. State companies, local bodies and Union money '
                   'that bypasses the state budget are outside this perimeter and are listed separately.',
                   'Budget and revised estimates are plans. Audited actuals are shown separately, for 2016-17 to 2024-25, by major head.',
                   'Year-end debt, guarantees and the disaster and reserve funds are shown separately from the CAG accounts. Loan recoveries, loan-by-loan debt and the full Public Account are not loaded yet.'],
    }


def compile_budget():
    receipts, demands = load('receipts.json'), load('demands.json')
    totals, borrowing = load('totals.json')['totals'], load('borrowing.json')['lines']
    for h in receipts['heads']:
        h['groupId'] = group_of(h)
    sources = {s['id']: s for s in load('sources.json')}
    ch = json.loads((ROOT / 'data' / 'coverage' / 'channels.json').read_text())
    amounts = {**{k: round(totals[k][BE], 2) for k in ('stateTaxes', 'unionTaxes', 'nonTax', 'grants')},
               'borrowing': round(next(b[BE] for b in borrowing if b['label'].startswith('Grand Total')), 2),
               'demands': round(sum(d['net'][BE] for d in demands['demands']), 2)}
    for c in ch['channels']:
        if c.get('compute'):
            c['amount'] = amounts[c.pop('compute')]
    re_be = round(100 * totals['revenueReceipts'][RE] / totals['revenueReceipts'][BE0], 1)
    import accounts_history
    history, hist_sources = accounts_history.compile_history(receipts['heads'], demands['demands'], totals)
    if history['reconciliation']['problems']:
        raise SystemExit('audited accounts do not reconcile: ' + '; '.join(history['reconciliation']['problems']))
    sources.update(hist_sources)
    import liabilities
    position = liabilities.position()
    if position['reconciliation']['problems']:
        raise SystemExit('debt and guarantees do not reconcile: ' + '; '.join(position['reconciliation']['problems']))
    sources.update(liabilities.sources())
    import appropriation
    grants = appropriation.block()
    if grants['reconciliation']['problems']:
        raise SystemExit('appropriation accounts do not reconcile: ' + '; '.join(grants['reconciliation']['problems']))
    sources.update(appropriation.sources())
    import fiscal_rules
    rules = fiscal_rules.block()
    if rules['reconciliation']['problems']:
        raise SystemExit('fiscal rules table does not reconcile: ' + '; '.join(rules['reconciliation']['problems']))
    sources.update(fiscal_rules.sources())
    import audit_followup
    followup = audit_followup.block()
    if followup['reconciliation']['problems']:
        raise SystemExit('audit follow-up tables do not reconcile: ' + '; '.join(followup['reconciliation']['problems']))
    sources.update(audit_followup.sources())
    import audit_history
    followup['history'] = audit_history.block()
    if followup['history']['reconciliation']['problems']:
        raise SystemExit('earlier audit reports do not reconcile: ' + '; '.join(followup['history']['reconciliation']['problems']))
    sources.update(audit_history.sources())
    return {'fy': '2025-26', 'unit': 'Rs crore', 'columns': receipts['columns'], 'note': receipts['note'], 'sources': sources,
            'totals': totals, 'receipts': receipts['heads'],
            'groupNote': 'Each head is placed in one group. Head 0045 holds both a small state levy and a Union share, so group totals shown on the site are the printed ones, not sums of heads.', 'receiptsSource': receipts['source'],
            'borrowing': borrowing, 'borrowingSource': load('borrowing.json')['source'],
            'demands': demands['demands'], 'demandsSource': demands['source'],
            'coverage': coverage(receipts['heads'], demands['demands'], totals, borrowing),
            'credibility': {'revenueRevisedVsBudgetPct': re_be,
                            'basis': 'Revenue receipts in the 2024-25 revised estimate as a share of the original budget estimate. '
                                     'A revised estimate is still an estimate; the audited figure comes later.'},
            'checks': checks(receipts['heads'], demands['demands'], receipts['source'], demands['source']) + history_checks(history, receipts['heads']),
            'history': history,
            'position': position,
            'grants': grants,
            'rules': rules,
            'followup': followup,
            'map': ch}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    b = compile_budget()
    if '--print' in argv:
        c = b['coverage']
        for a in c['accounting']:
            print(f"accounting  {a['what']:<17} {a['pct']}% of {a['amount']:,.2f} ({a['basis']})")
        print(f"purpose     {c['purpose']['pct']}% named; {c['purpose']['other']:,.2f} under Other expenditure")
        print('final use   0% district, office, payee')
        for f in b['checks']:
            print(f"[{f['flagType']}] {f['rule']}: {f['observedFact']}")
        return 0
    out = ROOT / 'dist' / 'data' / 'budget.json'
    out.write_text(json.dumps(b, ensure_ascii=False, indent=1) + '\n')
    print(f'budget.json: {len(b["receipts"])} receipt heads, {len(b["demands"])} demands, {len(b["checks"])} checks')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
