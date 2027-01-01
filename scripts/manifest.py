"""The list of data files the site offers: size, fingerprint, sources and what may be reused. Written to api/datapackage.json.
Follows the Data Package standard (https://datapackage.org). There is no build time in it, so two builds give the same bytes."""
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
URL = re.compile(r'https?://[^\s"\\<>]+')
ASKED = 'Permission asked by email on 30 December 2026. No reply yet, as of 31 December 2026.'
# Every built page and file that shows the Mission's tables is found by these hosts. A word search finds the rest.
TAP = re.compile(r'(?:ejalshakti|jaljeevanmission)\.gov\.in|Jal Jeevan|ஜல் ஜீவன்')
PERIOD = {
    'budget.json': '2025-26 budget, with 2023-24 accounts and 2024-25 changed plan', 'departments.json': 'Mostly posts as on 31 December 2024',
    'posts.csv': 'As on 31 December 2023 and 31 December 2024', 'monthly-accounts.json': 'From April 2010', 'finance.json': 'See asOf in the file',
    'schemes.json': 'See each row', 'sectors.json': 'See each row', 'districts.json': 'See each row', 'assembly.json': 'See each row',
    'officers.json': 'See asOf in each row', 'detection.json': 'See each flag', 'alerts.json': 'See each row',
}
COLUMNS = {'value': 'number', 'as_on': 'date'}


def load():
    return json.loads((ROOT / 'data' / 'reuse.json').read_text())


def status(host, reuse):
    """The status of the longest listed host that this one is or belongs to."""
    hits = [h for h in reuse['hosts'] if host == h or host.endswith('.' + h)]
    return reuse['hosts'][max(hits, key=len)] if hits else 'not_checked'


def resource(name, title, raw, reuse, hosts=None):
    hosts = sorted(hosts if hosts is not None else {urlsplit(u).hostname for u in URL.findall(raw.decode())} - {None})
    found = {h: status(h, reuse) for h in hosts}
    own = reuse['files'].get(name)
    worst = min([*found.values(), *([own['status']] if own else [])] or ['not_checked'], key=reuse['order'].index)
    out = {'name': name.rsplit('.', 1)[0], 'path': name, 'title': title, 'format': name.rsplit('.', 1)[1],
           'mediatype': 'text/csv' if name.endswith('.csv') else 'application/json', 'encoding': 'utf-8',
           'bytes': len(raw), 'hash': 'sha256:' + hashlib.sha256(raw).hexdigest(), 'mk:period': PERIOD.get(name),
           'mk:reuse': {'ourPart': 'CC-BY-4.0', 'sourceStatus': worst, 'needPermission': sorted({h for h, s in found.items() if s == 'permission_required'} | set(own.get('from', []) if own else []))},
           'sources': [{'title': reuse['publishers'].get(h, h), 'path': f'https://{h}/'} for h in hosts]}
    if own:
        out['mk:reuse']['why'] = own['why']
    if name.endswith('.csv'):
        head = next(csv.reader(io.StringIO(raw.decode())))
        out['type'] = 'table'
        out['schema'] = {'fields': [{'name': c, 'type': COLUMNS.get(c, 'string')} for c in head], 'primaryKey': ['node_id', 'as_on', 'source_id']}
    return out


def tap_places(site):
    """Top folders and files of the built site that hold or name the Mission's record. Better one too many than one missed."""
    out = set()
    for p in site.rglob('*'):
        if p.suffix in ('.html', '.js', '.json', '.txt', '.csv') and p.name not in ('datapackage.json', 'notice.txt', 'disclaimer.txt') and TAP.search(p.read_text(errors='replace')):
            rel = p.relative_to(site).parts
            deep = 3 if rel[0] == 'ta' else 2
            out.add('/'.join(rel[:deep - 1]) + '/' if len(rel) >= deep and rel[0] not in ('assets', 'api') else '/'.join(rel[:2]) + ('/' if len(rel) > 2 else ''))
    return sorted(out)


def build(site, files, cfg, posts_hosts):
    """`files` is {name: title}. Reads what is already in site/api and returns the manifest."""
    reuse = load()
    items = [resource(n, t, (site / 'api' / n).read_bytes(), reuse, posts_hosts if n == 'posts.csv' else None) for n, t in files.items() if (site / 'api' / n).is_file()]
    return {'$schema': 'https://datapackage.org/profiles/2.0/datapackage.json', 'name': 'makkal-kanakku', 'title': 'Makkal Kanakku Tamil Nadu data files',
            'version': '1.0.0', **({'homepage': cfg['baseUrl'] + cfg['basePath']} if cfg['baseUrl'] else {}),
            'description': 'A volunteer project, made with a lot of help from AI. Not proof. Open the source before you repeat a figure. '
                           'CC BY 4.0 covers only our own words, selection and arrangement. The figures come from the publishers named in each file, and their terms apply. '
                           'We cannot give permission for them.',
            # No package-wide licence field: a tool would read it as covering the figures too.
            'mk:ourLicence': {'name': 'CC-BY-4.0', 'covers': 'Our own words, selection and arrangement only', 'path': 'https://creativecommons.org/licenses/by/4.0/'},
            'mk:statusMeaning': reuse['meaning'],
            'mk:tapWater': {'what': 'Tap connections by village and village water tests, from the Jal Jeevan Mission', 'ourLicenceCoversIt': False, 'permission': ASKED,
                            'where': tap_places(site)},
            'resources': items}
