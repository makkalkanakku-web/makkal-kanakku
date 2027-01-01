#!/usr/bin/env python3
"""Inspect a downloaded CAG statement and extract candidate receipts for review."""
import argparse
import calendar
import hashlib
import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from pathlib import Path

from evidence import read_source
from pdf_text import pdf_text

ROOT = Path(__file__).resolve().parents[1]

def extract(pdf):
    data = pdf.read_bytes()
    if not data.startswith(b'%PDF'):
        raise ValueError('Expected a CAG statement PDF.')
    text = pdf_text(pdf)
    if 'Government of Tamil Nadu' not in text[:700] or 'Accounts at a Glance' not in text[:700]:
        raise ValueError('Unrecognised state or publication.')
    period = re.search(r'As at the end of\s+([A-Za-z]+)[- ]+(\d{4})', text[:700], re.I)
    if not period or period[1].title() not in calendar.month_name:
        raise ValueError('Unable to identify the reporting month. Review the cover manually.')
    headings = {'revenueReceipts':r'\(1\)\s*Revenue Receipts','unionTaxes':r'\(vi\)\s*State.*?share of Union Taxes','grants':r'\(c\)\s*Grants-in-Aid and Contributions','nonTax':r'\(b\)\s*Non-Tax Revenue','totalTax':r'\(a\)\s*Tax Revenue[^\n]*?\)','revenueExpenditure':r'\(4\)\s*Revenue Expenditure','totalReceipts':r'\(3\)\s*Total Receipts[^\n]*?\)','totalExpenditure':r'\(7\)\s*Total Expenditure'}
    rows = {}
    for key, heading in headings.items():
        m = re.search(r'^\s*' + heading + r'\s+([-\d,]+\.\d{2})\s+([-\d,]+\.\d{2})', '\n'.join(text.split('\f')[:2]), re.M | re.I)
        if not m:
            raise ValueError(f'Column layout changed at {key}. Review the source manually.')
        rows[key] = {k:float(v.replace(',', '')) for k,v in zip(('budget','actual'),m.groups())}
    rows['ownTax'] = {k:round(rows['totalTax'][k]-rows['unionTaxes'][k],2) for k in ('actual','budget')}
    if abs(rows['revenueReceipts']['actual'] - sum(rows[k]['actual'] for k in ('ownTax','unionTaxes','grants','nonTax'))) > 0.03:
        raise ValueError('Components do not reconcile with the printed total.')
    return {'state':'Tamil Nadu','month':period[1],'year':int(period[2]),'unit':'INR crore','sha256':hashlib.sha256(data).hexdigest(),'status':'candidate','rows':rows}

HOSTS = ('cag.gov.in', 'www.cag.gov.in', 'd1jmc0u14z2tmp.cloudfront.net')
INDEX = 'https://cag.gov.in/ae/tamil-nadu/en'
MONTH = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
MONTH.update({name[:3]: i for name, i in list(MONTH.items())})

class IndexParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.context = ''; self.links = []; self.href = None; self.label = ''
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = dict(attrs).get('href'); self.label = ''
    def handle_data(self, data):
        if self.href is not None: self.label += ' ' + data
        self.context = (self.context + ' ' + data)[-500:]
    def handle_endtag(self, tag):
        if tag == 'a' and self.href is not None:
            self.links.append((self.href, self.label, self.context)); self.href = None

def discover(html, base=INDEX):
    """Find the newest dated MKI PDF link, failing closed if its date is unclear."""
    parser = IndexParser(); parser.feed(html)
    found = []
    for href, label, _ in parser.links:
        if ' '.join(label.split()).lower() != 'monthly key indicator': continue
        url = urljoin(base, href); parts = urlsplit(url)
        if parts.scheme != 'https' or parts.hostname not in HOSTS or not parts.path.lower().endswith('.pdf'):
            continue
        match = re.search(r'mki[-_ ]+(' + '|'.join(MONTH) + r')[a-z]*[-_ ]+(20\d{2})\b', parts.path, re.I)
        if match: found.append((int(match[2]), MONTH[match[1].lower()], url))
    if len(found) != 1: raise ValueError('Expected one dated Monthly Key Indicator PDF on the Tamil Nadu home page; inspect it manually.')
    year, month, url = found[0]
    return {'year': year, 'month': calendar.month_name[month], 'url': url}

def fetch(url):
    """Through the careful reader in evidence.py: these hosts only, checked again at every redirect."""
    return read_source(url, HOSTS)[0]

def check_index():
    item = discover(fetch(INDEX).decode('utf-8', errors='replace'))
    data = fetch(item['url'])
    if not data.startswith(b'%PDF'): raise ValueError('Discovered link did not return a PDF')
    item['sha256'] = hashlib.sha256(data).hexdigest()
    source = json.loads((ROOT/'dist/data/finance.json').read_text())['source']
    item['release_url'] = source['url']; item['release_sha256'] = source['sha256']
    item['url_changed'] = item['url'] != source['url']
    item['digest_changed'] = item['sha256'] != source['sha256']
    return item

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf', type=Path, nargs='?')
    ap.add_argument('--discover', action='store_true', help='Check the dated Tamil Nadu home-page indicator PDF and compare its digest to the release')
    ap.add_argument('--check-release', action='store_true', help='Require the current release digest and values to match')
    args=ap.parse_args()
    if args.discover:
        if args.pdf or args.check_release: ap.error('--discover cannot be combined with a PDF or --check-release')
        print(json.dumps(check_index(), indent=2))
    else:
        if not args.pdf: ap.error('supply a PDF or --discover')
        candidate=extract(args.pdf)
        if args.check_release:
            f=json.loads((ROOT/'dist/data/finance.json').read_text()); assert candidate['sha256']==f['source']['sha256'], 'PDF differs from release'
            for m in f['metrics']:
                if m['id'] in candidate['rows']:
                    assert candidate['rows'][m['id']]=={k:m[k] for k in ('actual','budget')}, m['id']
        print(json.dumps(candidate,indent=2))
