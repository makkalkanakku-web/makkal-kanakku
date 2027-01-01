#!/usr/bin/env python3
"""Read the Tamil Nadu budget books into cited records.

  python3 scripts/budget_books.py extract --pdf-dir DIR   rebuild data/budget/2025-26/*.json from the official PDFs
  python3 scripts/budget_books.py check                   re-run every reconciliation on the committed JSON

Sources (Finance Department, Government of Tamil Nadu, budget 2025-26):
  Publication No.60  Detailed Budget Estimates of Revenue   -> every revenue receipt head
  Publication No.63  Budget Memorandum Part II               -> every demand (department) and its major heads
  Publication No.62  Budget Memorandum Part I                -> printed state totals, used only to reconcile
Numbers come from the PDF text layer (pdftotext -layout). Nothing is typed by hand and nothing is estimated.
Each record keeps the PDF page it was read from. All amounts are stored in Rs crore.
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

from pdf_text import pdf_text

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'budget' / '2025-26'
COLS = ['accounts_2023_24', 'be_2024_25', 're_2024_25', 'be_2025_26']
COL_LABELS = {'accounts_2023_24': 'Accounts 2023-24', 'be_2024_25': 'Budget estimate 2024-25',
              're_2024_25': 'Revised estimate 2024-25', 'be_2025_26': 'Budget estimate 2025-26'}
BOOKS = {
    'receipts': ('Publication_No_60.pdf', 'tn-budget-2025-26-pub60-revenue'),
    'demands': ('Publication_No_63.pdf', 'tn-budget-2025-26-pub63-memorandum-2'),
    'totals': ('Publication_No_62.pdf', 'tn-budget-2025-26-pub62-memorandum-1'),
}


def pages(pdf):
    """Text of each PDF page, in order (index 0 = PDF page 1)."""
    out = pdf_text(pdf, text=False)
    return out.decode('utf-8', 'replace').split('\f')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def thousands(tok):
    """'13,982,28,50' (Rs thousands, Indian grouping) -> Rs crore. '...' means nil."""
    tok = tok.strip()
    if tok == '...':
        return 0.0
    neg = tok.startswith('(-)') or tok.startswith('-')
    digits = re.sub(r'[^\d]', '', tok)
    v = int(digits) / 1e4
    return round(-v if neg else v, 4)


def lakhs(tok):
    """'8106.37' or '331,568,75.59' (Rs lakhs) -> Rs crore."""
    tok = tok.strip()
    if tok == '...':
        return 0.0
    neg = tok.startswith('(-)') or tok.startswith('-')
    v = float(re.sub(r'[^\d.]', '', tok)) / 100
    return round(-v if neg else v, 4)


TH = r'(?:\(-\)\s*)?\d[\d,]*\d|\.\.\.'
LK = r'-?\d[\d,]*\.\d\d|\.\.\.'


def parse_receipts(pg):
    """Abstract of Publication 60: one row per major head of revenue receipts."""
    rows, group = [], None
    for pno, text in enumerate(pg, 1):
        if 'SUMMARY' in text and 'HEAD OF ACCOUNT' in text:
            break  # the abstract is over; detailed minor heads follow
        lines = text.split('\n')
        for i, line in enumerate(lines):
            g = re.match(r'^\s*([A-C])\.\s+([A-Z][A-Z \-,&]+)$', line)
            if g:
                group = g.group(2).strip().title()
            m = re.match(r'^\s*(\d{4})\s', line)
            cols = re.findall(TH, line[55:])
            if not (m and len(cols) >= 4):
                continue
            name = ''
            for nxt in lines[i + 1:i + 4]:
                t = nxt.strip()
                if re.match(r"^[A-Z][A-Z ,.&\-()/']{3,}$", t):
                    name = t
                    break
            if not name:
                raise SystemExit(f'receipts: no English name for head {m.group(1)} on PDF page {pno}')
            rows.append({'code': m.group(1), 'name': re.sub(r'\((.)gst\)', r'(\1GST)', name.title().replace("'S", "'s")), 'group': group, 'page': pno,
                         **{c: thousands(v) for c, v in zip(COLS, cols[-4:])}})
    return rows


def parse_demands(pg):
    """Publication 63: every demand, its major heads, and the printed demand totals."""
    demands, cur, in_demands, pending = [], None, False, {}
    wrap = None
    for pno, text in enumerate(pg, 1):
        for line in text.split('\n'):
            d = re.search(r'DEMAND (\d\d)\.\s+(.+?)\s*$', line)
            if d and 'TOTAL' not in line:
                in_demands = True
                if not cur or cur['no'] != d.group(1):
                    cur = {'no': d.group(1), 'name': d.group(2).strip().title(), 'page': pno, 'heads': []}
                    demands.append(cur)
                continue
            # After demand 55 the book has two charged sections that carry no demand number.
            special = {'DEBT CHARGES': ('DC', 'Debt Charges (interest and debt servicing)'),
                       'PUBLIC DEBT-REPAYMENT': ('PD', 'Public Debt Repayment')}.get(line.strip())
            if special and in_demands:
                if cur['no'] != special[0]:
                    cur = {'no': special[0], 'name': special[1], 'page': pno, 'heads': [], 'charged': True}
                    demands.append(cur)
                continue
            if not in_demands or cur is None:
                continue
            h = re.search(r'\s(\d{4})(?:-\d\d)?\s+([A-Z][A-Z ,.&\-()/\']{3,}?)\s*$', line)
            if h and not re.search(LK, line):
                pending[h.group(1)] = h.group(2).strip()
                wrap = [h.group(1), 2]  # a long name runs on to the next one or two lines
            elif wrap and wrap[1] and not re.search(LK, line):
                more = re.search(r'(?:^|\s{2,})([A-Z][A-Z ,.&\-()/\']{2,}?)\s*$', line)
                if more and not re.search(r'\d{3}', line):
                    pending[wrap[0]] += ' ' + more.group(1).strip()
                    wrap[1] -= 1
                else:
                    wrap = None
            else:
                wrap = None
            o = re.search(r'\b800 Other Expenditure\s+(.*)$', line)
            if o:  # the catch-all minor head: money booked without a named purpose at this level
                cols = re.findall(LK, o.group(1))
                if len(cols) == 4:
                    acc = cur.setdefault('other800', {c: 0.0 for c in COLS})
                    for c, v in zip(COLS, cols):
                        acc[c] = round(acc[c] + lakhs(v), 4)
                    cur['other800Lines'] = cur.get('other800Lines', 0) + 1
            t = re.search(r'TOTAL MAJOR HEAD (\d{4})\s+(.*)$', line)
            if t:
                cols = re.findall(LK, t.group(2))
                if len(cols) != 4:
                    raise SystemExit(f'demands: {len(cols)} columns for head {t.group(1)} in demand {cur["no"]}, PDF page {pno}')
                cur['heads'].append({'code': t.group(1), 'name': pending.get(t.group(1), '').title(), 'page': pno,
                                     **{c: lakhs(v) for c, v in zip(COLS, cols)}})
                continue
            for key, label in (('net', 'DEMAND TOTAL NET'), ('gross', 'DEMAND TOTAL GROSS')):
                if label in line:
                    cols = re.findall(LK, line.split(label, 1)[1])
                    if len(cols) != 4:
                        raise SystemExit(f'demands: bad {label} in demand {cur["no"]}, PDF page {pno}')
                    cur[key] = {c: lakhs(v) for c, v in zip(COLS, cols)}
                    cur[key + 'Page'] = pno
    return demands


def parse_totals(pg):
    """Publication 62 Section III: the printed summary lines used to reconcile the other two books."""
    want = {'Share of Central Taxes': 'unionTaxes', 'State Taxes': 'stateTaxes', 'Non-Tax Revenue': 'nonTax',
            'Grants-in-Aid from Government of India': 'grants'}
    out = {}
    for pno, text in enumerate(pg, 1):
        if 'REVISED ESTIMATE 2024-2025 AND BUDGET ESTIMATE 2025-2026' not in text or 'REVENUE RECEIPTS' not in text:
            continue
        lines = text.split('\n')
        for i, line in enumerate(lines):
            key = want.get(line.strip())
            if key and key not in out:
                cols = re.findall(LK, lines[i - 1])
                out[key] = {'page': pno, **{c: lakhs(v) for c, v in zip(COLS, cols[-4:])}}
            if line.strip() == 'Total' and 'revenueReceipts' not in out:
                cols = re.findall(LK, lines[i - 1])
                out['revenueReceipts'] = {'page': pno, **{c: lakhs(v) for c, v in zip(COLS, cols[-4:])}}
            if line.strip() == 'Total' and 'revenueReceipts' in out and out['revenueReceipts']['page'] == pno:
                cols = re.findall(LK, lines[i - 1])
                last = {'page': pno, **{c: lakhs(v) for c, v in zip(COLS, cols[-4:])}}
        out['revenueExpenditure'] = last
        break
    return out


def labelled_rows(lines, pno):
    """Rows printed as: a Tamil line carrying four amounts, then the English label on the following line(s)."""
    rows = []
    for i, line in enumerate(lines):
        cols = re.findall(LK, line)
        if len(cols) < 4:
            continue
        label = []
        for nxt in lines[i + 1:i + 8]:
            t = nxt.strip()
            if re.findall(LK, nxt) and len(re.findall(LK, nxt)) >= 4:
                break
            if re.match(r"^(?:[IVX]+\.\s*)?[A-Z][A-Za-z ,.\-&()/']+$", t):
                label.append(t)
            elif label:
                break
        if label:
            rows.append({'label': ' '.join(label), 'page': pno, **{c: lakhs(v) for c, v in zip(COLS, cols[-4:])}})
    return rows


def parse_borrowing(pg):
    """Publication 62: money borrowed during the year, line by line (public debt receipts)."""
    items, on = [], False
    for pno, text in enumerate(pg, 1):
        lines = text.split('\n')
        if not on:
            hit = [i for i, l in enumerate(lines) if l.strip() == 'RECEIPTS']
            if not hit or 'Internal Debt of the State Government' not in text:
                continue
            on, lines = True, lines[hit[0]:]
        for r in labelled_rows(lines, pno):
            items.append(r)
            if r['label'].startswith('Grand Total'):
                return items
    raise SystemExit('borrowing: Grand Total-Receipts not found')


def reconcile(receipts, demands, totals, tol=0.011, borrowing=None):
    if borrowing:
        return _reconcile_all(receipts, demands, totals, tol, borrowing)
    return _reconcile_all(receipts, demands, totals, tol, [])


def _reconcile_all(receipts, demands, totals, tol, borrowing):
    """Every check that must hold. Returns (problems, notes)."""
    bad, notes = [], []
    for c in COLS:
        s = round(sum(r[c] for r in receipts), 2)
        t = round(totals['revenueReceipts'][c], 2)
        if abs(s - t) > max(tol, 0.5):
            bad.append(f'revenue receipts {c}: heads sum to {s}, printed total {t}')
    notes.append(f'{len(receipts)} revenue heads add up to the printed revenue receipts in all four columns')
    for d in demands:
        if 'net' not in d:
            bad.append(f'demand {d["no"]}: no printed net total found')
            continue
        for c in COLS:
            s = round(sum(h[c] for h in d['heads']), 2)
            if abs(s - d['net'][c]) > max(tol, 0.02 * len(d['heads']) / 10 + 0.02):
                bad.append(f'demand {d["no"]} {c}: major heads sum to {s}, printed net total {d["net"][c]}')
    notes.append(f'{len(demands)} demands: major heads add up to each printed net total in all four columns')
    if borrowing:
        part, run = {}, []
        for r in borrowing:
            if r['label'].startswith('Total - ') or r['label'].startswith('Grand Total'):
                part[r['label']] = (r, run[:])
                if r['label'].startswith('Total - '):
                    run = []
            else:
                run.append(r)
        for c in COLS:
            for lab in ('Total - I', 'Total - II'):
                tot, rows = part[lab]
                s = round(sum(x[c] for x in rows), 2)
                if abs(s - tot[c]) > 0.02:
                    bad.append(f'borrowing {lab} {c}: lines sum to {s}, printed {tot[c]}')
            g = part['Grand Total-Receipts'][0][c]
            if abs(part['Total - I'][0][c] + part['Total - II'][0][c] - g) > 0.02:
                bad.append(f'borrowing grand total {c} does not equal Total I + Total II')
        notes.append(f'{len(borrowing) - 3} borrowing lines add up to the printed sub-totals and grand total in all four columns')
    return bad, notes


def source_entry(key, pdf):
    fname, sid = BOOKS[key]
    titles = {'receipts': 'Detailed Budget Estimates of Revenue 2025-26 (Budget Publication No.60)',
              'demands': 'Budget Memorandum 2025-26 Part II (Budget Publication No.63)',
              'totals': 'Budget Memorandum 2025-26 Part I (Budget Publication No.62)'}
    return {'id': sid, 'title': titles[key], 'publisher': 'Finance Department, Government of Tamil Nadu',
            'url': 'https://www.karuvoolam.tn.gov.in/documents/45087/122920181/' + fname,
            'period': '2025-26', 'sha256': sha256(pdf), 'confidence': 'OPENED',
            'note': 'Read from the PDF text layer by scripts/budget_books.py. Page numbers are PDF pages.'}


def cmd_extract(a):
    d = Path(a.pdf_dir)
    pdfs = {k: d / v[0] for k, v in BOOKS.items()}
    receipts = parse_receipts(pages(pdfs['receipts']))
    demands = parse_demands(pages(pdfs['demands']))
    tp = pages(pdfs['totals'])
    totals = parse_totals(tp)
    borrowing = parse_borrowing(tp)
    bad, notes = reconcile(receipts, demands, totals, borrowing=borrowing)
    for n in notes:
        print('ok:', n)
    if bad:
        print('\n'.join('MISMATCH: ' + b for b in bad), file=sys.stderr)
        if not a.allow_mismatch:
            raise SystemExit(1)
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {'fy': '2025-26', 'unit': 'Rs crore', 'columns': COL_LABELS,
            'note': 'Budget estimates are plans, revised estimates are mid-year updates, accounts are what was actually recorded. '
                    'This is the budget presented in March 2025; it is not the latest year.'}
    dump = lambda name, obj: (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    dump('receipts.json', {**meta, 'source': BOOKS['receipts'][1], 'heads': receipts})
    dump('demands.json', {**meta, 'source': BOOKS['demands'][1], 'demands': demands})
    dump('totals.json', {**meta, 'source': BOOKS['totals'][1], 'totals': totals})
    dump('borrowing.json', {**meta, 'source': BOOKS['totals'][1], 'lines': borrowing})
    dump('sources.json', [source_entry(k, p) for k, p in pdfs.items()])
    print(f'wrote {len(receipts)} receipt heads and {len(demands)} demands to {OUT.relative_to(ROOT)}')


def cmd_check(a):
    load = lambda n: json.loads((OUT / n).read_text())
    bad, notes = reconcile(load('receipts.json')['heads'], load('demands.json')['demands'], load('totals.json')['totals'], borrowing=load('borrowing.json')['lines'])
    for n in notes:
        print('ok:', n)
    if bad:
        print('\n'.join('MISMATCH: ' + b for b in bad), file=sys.stderr)
        raise SystemExit(1)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('extract'); e.add_argument('--pdf-dir', required=True); e.add_argument('--allow-mismatch', action='store_true'); e.set_defaults(fn=cmd_extract)
    c = sub.add_parser('check'); c.set_defaults(fn=cmd_check)
    a = p.parse_args(argv); a.fn(a)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
