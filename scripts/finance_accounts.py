#!/usr/bin/env python3
"""Read the audited Finance Accounts of Tamil Nadu (Comptroller and Auditor General) into cited records.

  python3 scripts/finance_accounts.py extract --pdf-dir DIR   rebuild data/accounts/finance-accounts.json from the PDFs
  python3 scripts/finance_accounts.py check                   re-run every reconciliation on the committed JSON

Source: Finance Accounts Volume II, one book per year, published by the Accountant General (A&E), Tamil Nadu.
  Statement 14  revenue and capital receipts by minor head      -> every receipt major head
  Statement 15  revenue expenditure by minor head               -> every revenue-expenditure major head
  Statement 16  capital expenditure by minor head and sub head  -> every capital-outlay major head
Each book prints the year and the year before, so seven books give nine years (2016-17 to 2024-25). A year read from its own book
is kept apart from the same year read from the next book's "previous year" column; the two are compared, not merged.

Numbers come from the PDF text layer (pdftotext -layout). Nothing is typed by hand, nothing is estimated and no
gap is filled. The 2024-25 book stores most of its text in fonts without a Unicode map: every character code is
29 below the real one. unshift() reverses that, and the reconciliations below prove the result.
All amounts are stored in Rs crore (the books print Rs lakh).
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

from pdf_text import pdf_text

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'accounts' / 'finance-accounts.json'
CDN = 'https://cag.gov.in/uploads/state_accounts_report/'
VOLUMES = [   # fy, file name in --pdf-dir, text layer needs decoding, file name on cag.gov.in
    ('2017-18', 'FA_2017-18.pdf', False, 'FINANCE_ACCOUNTS_2017_18.pdf'),
    ('2018-19', 'FA_2018-19_V2.pdf', False, 'account-report-FINANCE-ACCOUNTS-VOLUME-II-2018-19-060016cf3a14d34-15689171.pdf'),
    ('2019-20', 'FA_2019-20_V2.pdf', True, 'account-report-FA-Vol-II-2019-20-0619bc54366ae88-71006628.pdf'),
    ('2020-21', 'FA_2020-21_V2.pdf', True, 'account-report-FA-Volume-II-2020-21-0628b3180184354-44664655.pdf'),
    ('2021-22', 'FA_2021-22_V2.pdf', False, 'account-report-FINANCE-ACCOUNTS-2021-22-VOLUME-II-063ce7b89b45f10-33952371.pdf'),
    ('2022-23', 'FA_2022-23_V2.pdf', False, 'account-report-Finance-Accts-Vol-II-22-23-065d8865a395be0-32026989.pdf'),
    ('2024-25', 'FA_2024-25_V2.pdf', True, 'account-report-Finnace-Accounts-VOL-II-2024-25-069985791c52995-23338048.pdf'),
]
# statement -> (title in the page header, numbers on a full total row, index of this year, index of the year before, valid first digits, grand-total label)
STATEMENTS = {
    'receipts': ('DETAILED STATEMENT OF REVENUE AND CAPITAL RECEIPTS', 3, 0, 1, '014', r'TOTAL\s*:?\s*REVENUE RECEIPTS'),
    'revenueExpenditure': ('DETAILED STATEMENT OF REVENUE EXPENDITURE', 5, 2, 3, '23', r'Total\s*-?\s*Expenditure Heads'),
    'capitalExpenditure': ('DETAILED STATEMENT OF CAPITAL EXPENDITURE', 6, 3, 0, '45', r'Total\s*:?\s*CAPITAL EXPENDITURE'),
}
STATEMENT_NO = {'receipts': 14, 'revenueExpenditure': 15, 'capitalExpenditure': 16}
NUM = re.compile(r'\(\s*[-+]\s*\)\s*\d[\d,.]*\.\d{0,2}(?![\d.])|(?<![\w.,)])[-+]\s*\d[\d,.]*\.\d{1,2}(?![\d.])|(?<![\w.,])\d[\d,.]*\.\d{0,2}(?![\d.])'
                 r'|(?<![.\w])\.\.(?![.\w])|(?<![,\w]),,(?![,\w])')
NIL = ('..', ',,')
MAJ = re.compile(r'^\s{0,12}(\d{4})\s+([A-Za-z].*?)\s*$')
TOT = re.compile(r'^\s*Total\s*:?\s*(\d{4})?\b(.*)$')
CLEARNUM = re.compile(rb'^[\d,.()+\-]{2,}$|^\.\.$')


def prev_fy(fy):
    a = int(fy[:4]) - 1
    return f'{a}-{str(a + 1)[2:]}'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _up(tok):
    return bytes(b + 29 if b + 29 < 127 else b for b in tok)


def unshift_token(tok, page_shifted):
    """Undo the 29-below character codes. Tokens that are already readable are left alone."""
    if any(0x0e <= b < 0x20 or b == 3 for b in tok):   # control characters can only be shifted text
        if page_shifted or (re.search(rb'[A-Z]', tok) and not re.search(rb'[0-9a-z]', tok)):
            return _up(tok)
        return bytes(b + 29 if (0x0e <= b < 0x20 or b == 3) else b for b in tok)   # a stray shifted glyph inside readable text
    if not page_shifted or CLEARNUM.match(tok) or re.search(rb'[a-z]', tok) or any(b > 0x7e for b in tok) or len(tok) < 2:
        return tok
    return _up(tok)


def is_shifted(page):
    """True when most of a page is set in fonts without a Unicode map (shifted runs outnumber readable words)."""
    toks = page.split()
    shifted = sum(1 for t in toks if any(0x0e <= b < 0x20 or b == 3 for b in t))
    clear = sum(1 for t in toks if re.fullmatch(rb'[A-Za-z]?[a-z]{3,}[,.:;]?', t))
    return shifted > clear


def unshift(raw, page_shifted):
    out = []
    for line in raw.split(b'\n'):
        parts = re.split(rb'( +)', line)
        out.append(b''.join(p if p.startswith(b' ') or not p else unshift_token(p, page_shifted) for p in parts))
    return b'\n'.join(out)


def pages(pdf):
    """Text of each PDF page, decoded where the page needs it."""
    raw = pdf_text(pdf, text=False)
    return [unshift(p, is_shifted(p)).decode('utf-8', 'replace') for p in raw.split(b'\f')]


def val(tok):
    """'(-)8.15' or '- 8.15' or '12,34,567.89' (Rs lakh) -> float. '..' means nil."""
    if tok in NIL:
        return 0.0
    digits = re.sub(r'[^\d.]', '', tok).rstrip('.')
    if digits.count('.') > 1:   # the 2017-18 book prints one figure as 2,85.73.69: a full stop where a comma belongs
        head, _, tail = digits.rpartition('.')
        digits = head.replace('.', '') + '.' + tail
    v = float(digits or 0)
    return -v if '-' in tok else v


def clipped(tok):
    """True when the text layer lost the last digits of a number (fewer than two decimals survive)."""
    return tok not in NIL and not re.search(r'\.\d\d$', tok.strip())


def change_ok(cur, prev, last):
    """The last column prints the change: a percentage in recent books, the rupee difference in older ones."""
    if prev == 0 or abs(last) == 100:
        return True
    d = (cur - prev) / abs(prev) * 100
    slack = 0.02 + 1500 / max(abs(prev), 1)   # a clipped digit moves the percentage a little
    return min(abs(d - last), abs(d + last)) <= slack or abs(abs(cur - prev) - abs(last)) <= 0.011


def pick(rows, above, full, ic, ip):
    """Choose this-year and previous-year figures for one total. Returns (cur, prev, flags) or None.

    Normal case: one line carries the whole row, and the printed change column agrees with the two figures.
    When the text layer scattered or clipped the row, the pieces are pooled and the printed change must single
    out exactly one pair of numbers; otherwise the total is reported as unreadable.
    """
    best = max(rows, key=len) if rows else []
    pool = [x for r in rows for x in r]
    cands = [(best, None), (pool, 'pooled')]
    if not pool:
        cands.append((above, 'row-above-label'))   # the whole row sits on the line above the label
    for cand, how in cands:
        if len(cand) not in (full, full - 1):
            continue
        c, p = val(cand[ic]), val(cand[ip])
        last = cand[-1]
        odd = len(cand) == full and last not in NIL and not change_ok(c, p, val(last))
        if odd and how:
            continue
        if len(cand) == full - 1 and re.match(r'\(?\s*[-+]', last) and not change_ok(c, p, val(last)):
            continue   # a figure is missing from the middle of the row, so positions cannot be trusted
        flags = [how] if how else []
        if odd:   # a whole row on one line is trusted by position; the disagreement is reported, not hidden
            flags.append('change-column-disagrees')
        if clipped(cand[ic]) or clipped(cand[ip]):
            flags.append('clipped')
        return c, p, flags
    pool = above + pool
    signed = [x for x in pool if re.match(r'\(?\s*[-+]', x)]
    if not signed:
        return None
    last = val(signed[-1])
    nums = [x for x in pool if x is not signed[-1] and x not in NIL]
    pairs = set()
    for a in nums:
        for b in nums:
            c, p = val(a), val(b)
            if a is b or p == 0 or c == p:
                continue
            if abs((c - p) / abs(p) * 100 - last) <= 0.006 or abs((c - p) - last) <= 0.011:
                pairs.add((c, p))
    if len(pairs) != 1:
        return None
    (c, p), = pairs
    return c, p, ['recovered-from-change-column']


def norm(s):
    return re.sub(r'[^a-z]', '', s.lower())


def clean_name(s):
    s = re.sub(r'\s*-?\s*\bCon\w{1,3}d\b\.?\s*$', '', s, flags=re.I)
    return re.sub(r'\s+', ' ', s).strip(' -')


def parse_statement(ps, key):
    title, full, ic, ip, firsts, grand_label = STATEMENTS[key]
    heads, names, cur_code, grand, npages = {}, {}, None, None, 0
    for pi, page in enumerate(ps):
        lines = page.split('\n')
        header = re.sub(r'\s+', ' ', ' '.join(lines[:4]).upper())
        if title not in header or 'EXPLANATORY' in header:
            continue
        npages += 1
        for li, l in enumerate(lines):
            m = MAJ.match(l)
            if m and not NUM.search(m.group(2)) and m.group(1)[0] in firsts:
                cur_code = m.group(1)
                names.setdefault(cur_code, clean_name(m.group(2)))
                continue
            is_grand = re.search(grand_label, l)
            t = TOT.match(l)
            if not t and not is_grand:   # "4058 Capital Outlay on ...  2,327.25 ..." : the total row printed without the word Total
                m2 = re.match(r'^\s*(\d{4})\s+([A-Za-z].*)$', l)
                if m2 and m2.group(1) == cur_code and len(NUM.findall(m2.group(2))) >= full - 1:
                    t = TOT.match('Total ' + l.strip())
            if not t and not is_grand:
                continue
            code = None
            if not is_grand:
                code = t.group(1)
                if code and code[0] not in firsts:
                    continue
                if not code:   # the book sometimes drops or garbles the code on the total line
                    label = norm(NUM.sub('', re.sub(r'^\s*\d\b', '', t.group(2))))
                    if cur_code and label and label == norm(names.get(cur_code, ''))[:len(label)] and len(label) >= min(len(norm(names[cur_code])), 25):
                        code = cur_code
                    else:
                        continue
            rows = []
            for k in range(li, min(li + 5, len(lines))):
                if k > li and (MAJ.match(lines[k]) or re.match(r'^\s*Total\b', lines[k], re.I) or re.match(r'^\s{0,8}\d{2,3}\s+[A-Z]', lines[k])):
                    break
                seg = lines[k] if (k > li or is_grand) else t.group(2)
                rows.append(NUM.findall(re.sub(r'[*#$@&]', ' ', seg)))
            above = []
            for k in range(li - 1, max(li - 4, -1), -1):   # number-only lines just above belong to a scattered row
                if re.search(r'[A-Za-z]{3}', lines[k]):
                    break
                above = NUM.findall(re.sub(r'[*#$@&]', ' ', lines[k])) + above
            got = pick(rows, above, full, ic, ip)
            if is_grand:
                if got and grand is None:
                    grand = {'page': pi + 1, 'cur': round(got[0] / 100, 4), 'prev': round(got[1] / 100, 4), 'flags': got[2]}
                continue
            rec = {'page': pi + 1}
            if got:
                rec.update(cur=round(got[0] / 100, 4), prev=round(got[1] / 100, 4))
                if got[2]:
                    rec['flags'] = got[2]
            else:
                rec['unreadable'] = True
            if code in heads and 'cur' in heads[code] and 'cur' not in rec:
                continue
            heads[code] = rec
    for c in heads:
        heads[c]['name'] = names.get(c, '')
    return {'pages': npages, 'printedTotal': grand, 'heads': dict(sorted(heads.items()))}


def extract(pdf_dir):
    pdf_dir = Path(pdf_dir)
    books = []
    for fy, fname, shifted, remote in VOLUMES:
        pdf = pdf_dir / fname
        ps = pages(pdf)
        book = {'fy': fy, 'previous': prev_fy(fy), 'source': f'cag-tn-finance-accounts-{fy}', 'url': CDN + remote,
                'sha256': sha256(pdf), 'textLayer': 'partly decoded (character codes 29 below)' if shifted else 'plain'}
        for key in STATEMENTS:
            book[key] = parse_statement(ps, key)
        books.append(book)
    doc = {
        'unit': 'Rs crore',
        'publisher': 'Comptroller and Auditor General of India; Accountant General (A&E), Tamil Nadu',
        'note': 'Audited actuals in nominal rupees. Each book prints its own year (cur) and the year before (prev). '
                'Page numbers are PDF pages. The 2023-24 book is published as page images, so 2023-24 is read only from the 2024-25 book.',
        'statements': {k: STATEMENT_NO[k] for k in STATEMENTS},
        'books': books,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    return doc


def series(doc):
    """One value per head per year. A year's own book wins; the next book's previous-year column fills the rest."""
    out = {}
    for key in STATEMENTS:
        heads = {}
        for book in doc['books']:
            for code, h in book[key]['heads'].items():
                if 'cur' not in h:
                    continue
                e = heads.setdefault(code, {'code': code, 'name': h['name'], 'values': {}, 'cite': {}})
                if h['name'] and len(h['name']) > len(e['name']):
                    e['name'] = h['name']
                for fy, col in ((book['fy'], 'cur'), (book['previous'], 'prev')):
                    own = col == 'cur'
                    if fy in e['values'] and not own and e['cite'][fy]['column'] == 'own':
                        continue
                    if fy in e['values'] and not own:
                        continue
                    e['values'][fy] = h[col]
                    e['cite'][fy] = {'source': book['source'], 'page': h['page'], 'column': 'own' if own else 'previous-year',
                                     **({'flags': h['flags']} if h.get('flags') else {})}
        out[key] = [heads[c] for c in sorted(heads)]
    return out


def years(doc):
    ys = set()
    for b in doc['books']:
        ys |= {b['fy'], b['previous']}
    return sorted(ys)


def check(doc=None, quiet=False):
    """Every reconciliation. Returns (problems, report). problems must be empty for the build to pass."""
    doc = doc or json.loads(OUT.read_text())
    problems, report = [], {'grandTotals': [], 'crossBook': [], 'budgetBook': {}, 'unreadable': []}
    books = {b['fy']: b for b in doc['books']}
    for b in doc['books']:
        for key in STATEMENTS:
            st = b[key]
            for code, h in st['heads'].items():
                if 'cur' not in h:
                    report['unreadable'].append({'fy': b['fy'], 'statement': key, 'code': code, 'page': h['page']})
            g = st['printedTotal']
            if not g:
                problems.append(f"{b['fy']} {key}: printed grand total not read")
                continue
            for col, fy in (('cur', b['fy']), ('prev', b['previous'])):
                s = round(sum(h.get(col, 0) for c, h in st['heads'].items() if not (key == 'receipts' and c[0] == '4')), 4)
                diff = round(s - g[col], 4)
                ok = abs(diff) <= 0.05
                report['grandTotals'].append({'fy': fy, 'book': b['fy'], 'statement': key, 'heads': len(st['heads']), 'sumOfHeads': s,
                                              'printed': g[col], 'page': g['page'], 'difference': diff, 'ok': ok})
                if not ok:
                    problems.append(f"{b['fy']} {key} {col}: heads sum to {s}, the book prints {g[col]} (difference {diff})")
    # a year in its own book against the same year in the next book's previous-year column
    for fy, b in books.items():
        nxt = next((x for x in doc['books'] if x['previous'] == fy), None)
        if not nxt:
            continue
        for key in STATEMENTS:
            a, c = b[key]['heads'], nxt[key]['heads']
            for code in sorted(set(a) | set(c)):
                x, y = a.get(code, {}).get('cur'), c.get(code, {}).get('prev')
                if x is None or y is None:
                    if (x or 0) != 0 or (y or 0) != 0:
                        report['crossBook'].append({'fy': fy, 'statement': key, 'code': code, 'own': x, 'nextBook': y, 'kind': 'in one book only'})
                elif abs(x - y) > 0.011:
                    report['crossBook'].append({'fy': fy, 'statement': key, 'code': code, 'own': x, 'nextBook': y, 'kind': 'restated or misread'})
    # the Finance Department's budget book prints "Accounts 2023-24"; it must be the same figure
    rec_path = ROOT / 'data' / 'budget' / '2025-26' / 'receipts.json'
    if rec_path.exists() and '2024-25' in books:
        bud = {h['code']: h['accounts_2023_24'] for h in json.loads(rec_path.read_text())['heads']}
        mine = {c: h['prev'] for c, h in books['2024-25']['receipts']['heads'].items() if 'prev' in h}
        diffs = [{'code': c, 'cag': mine.get(c), 'budgetBook': bud.get(c)} for c in sorted(set(bud) | set(mine))
                 if abs((mine.get(c) or 0) - (bud.get(c) or 0)) > 0.011]
        report['budgetBook']['receipts2023_24'] = {'headsCompared': len(set(bud) | set(mine)), 'different': diffs}
        if diffs:
            problems.append(f'2023-24 receipts: {len(diffs)} heads differ between the CAG book and the budget book')
        dem = json.loads((ROOT / 'data' / 'budget' / '2025-26' / 'demands.json').read_text())['demands']
        spend = {}
        for d in dem:
            for h in d['heads']:
                spend[h['code']] = round(spend.get(h['code'], 0) + h['accounts_2023_24'], 4)
        for key in ('revenueExpenditure', 'capitalExpenditure'):
            mine = {c: h['prev'] for c, h in books['2024-25'][key]['heads'].items() if 'prev' in h}
            firsts = STATEMENTS[key][4]
            codes = sorted(c for c in set(spend) | set(mine) if c[0] in firsts)
            diffs = [{'code': c, 'cag': mine.get(c), 'budgetBook': spend.get(c)} for c in codes if abs((mine.get(c) or 0) - (spend.get(c) or 0)) > 0.011]
            report['budgetBook'][key + '2023_24'] = {'headsCompared': len(codes), 'different': diffs}
    if not quiet:
        for g in report['grandTotals']:
            print(('ok  ' if g['ok'] else 'FAIL'), g['fy'], f"(book {g['book']})", g['statement'], g['heads'], 'heads', g['sumOfHeads'], 'printed', g['printed'], 'diff', g['difference'])
        print('cross-book differences:', len(report['crossBook']))
        for k, v in report['budgetBook'].items():
            print('budget book', k, 'compared', v['headsCompared'], 'different', len(v['different']))
        print('unreadable totals:', report['unreadable'])
        for p in problems:
            print('PROBLEM', p)
    return problems, report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['extract', 'check'])
    ap.add_argument('--pdf-dir')
    a = ap.parse_args(argv)
    if a.cmd == 'extract':
        if not a.pdf_dir:
            sys.exit('extract needs --pdf-dir')
        extract(a.pdf_dir)
    problems, _ = check()
    if problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
