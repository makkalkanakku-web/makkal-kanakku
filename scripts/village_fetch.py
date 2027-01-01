#!/usr/bin/env python3
"""Read one district's tap-water record from the public Jal Jeevan Mission table (Format J5), one page at a time.

  python3 scripts/village_fetch.py <district code> <output.json>     e.g. 438 for Ramanathapuram
Run by hand, never by the build. About 30 requests, 1.5 seconds apart. It stops at the first refusal, and at any block that does not add up
to the block total the same site prints. The output is raw: turn it into data/village/places/<code>.json, with Tamil names checked by eye."""
import html
import http.cookiejar
import json
import re
import signal
import sys
import time
import urllib.request as R
from urllib.parse import urlencode, urljoin, urlsplit

URL = 'https://ejalshakti.gov.in/JJM/JJMReports/Physical/JJMRep_FHTCCoverage.aspx'
F = 'ctl00$CPHPage$'
HOST, LIMIT, SECONDS = 'ejalshakti.gov.in', 25 * 1024 * 1024, 120


def same_site(url):
    u = urlsplit(url)
    if (u.scheme, u.netloc.lower()) != ('https', HOST):
        raise ValueError(f'the page points to another address, so nothing more was read: {url[:200]}')
    return url


class SameSite(R.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, same_site(newurl))


opener = R.build_opener(R.HTTPCookieProcessor(http.cookiejar.CookieJar()), SameSite())
opener.addheaders = [('User-Agent', 'public-records-reader/1.0')]


def late(*_):
    raise TimeoutError(f'one page took longer than {SECONDS} seconds')


def get(url, data=None):
    time.sleep(1.5)
    signal.signal(signal.SIGALRM, late)
    signal.alarm(SECONDS)  # for the whole page, not for each wait
    try:
        with opener.open(R.Request(same_site(url), data=data), timeout=60) as r:
            page = r.read(LIMIT + 1)
    finally:
        signal.alarm(0)
    if len(page) > LIMIT:
        raise ValueError('the page is larger than 25 MB')
    return page.decode('utf8', 'replace')


def fields(s):
    out = {}
    for t in re.findall(r'<input[^>]*>', s):
        a = dict(re.findall(r'(\w+)="([^"]*)"', t))
        if a.get('type') in ('hidden', 'text') and a.get('name'):
            out[a['name']] = html.unescape(a.get('value', ''))
    for n, b in re.findall(r'<select[^>]*name="([^"]+)"[^>]*>(.*?)</select>', s, re.S):
        m = re.search(r'<option selected="selected" value="([^"]*)"', b) or re.search(r'<option[^>]*value="([^"]*)"', b)
        out[n] = m[1] if m else ''
    return out


def post(s, target='', button='', **change):
    f = {**fields(s), **{F + k: v for k, v in change.items()}, '__EVENTTARGET': target and F + target, '__EVENTARGUMENT': ''}
    if button:
        f[F + button] = 'Show'
    return get(urljoin(URL, html.unescape(re.search(r'<form[^>]*action="([^"]+)"', s)[1])), urlencode(f).encode())


def rows(s, width):
    out = [[re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)] for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S)]
    return [r for r in out if len(r) == width and r[0].isdigit()]


def main(district, target):
    s = post(get(URL), 'ddState', ddState='29')
    s = post(post(s, 'ddDistrict', ddDistrict=district), button='btnShow', ddDistrict=district)
    blocks, got = rows(s, 22), []
    assert blocks, 'no blocks: the page has changed'
    for n, b in enumerate(blocks, 1):
        p = post(s, f'rpt$ctl{n:02d}$lnkTotHab', ddDistrict=district)
        if 'value="2">Page No. 2' in p:
            p = post(p, 'ddPagrno', ddPagrno='0')
        r = rows(p, 11)
        want = [int(b[2]), sum(int(b[i]) for i in range(5, 21, 3)), sum(int(b[i]) for i in range(6, 22, 3))]
        assert [len(r), sum(int(x[9]) for x in r), sum(int(x[10]) for x in r)] == want, f'{b[1]} does not add up'
        print(b[1], *want, flush=True)
        got += r
    with open(target, 'w') as f:
        json.dump({'read': time.strftime('%Y-%m-%d'), 'district': district, 'summary': blocks, 'rows': got}, f, ensure_ascii=False)


if __name__ == '__main__':
    main(*sys.argv[1:3])
