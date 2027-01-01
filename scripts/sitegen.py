#!/usr/bin/env python3
"""Multi-page static site for search engines, AI agents and fast first paint.

Builds dist/site/ from the single-file build (dist/index.html):
  <route>/index.html   one real page per route, prerendered HTML, JSON-LD, Open Graph, canonical
  assets/              app.js (client), release.js (data), style.css
  api/                 every dataset as JSON, plus CSV for posts; datapackage.json lists them, with what may be reused
  _headers             browser safety rules (scripts/headers.py)
  llms.txt, llms-full.txt, sitemap.xml, robots.txt, 404.html
The page content is the same HTML the app renders, so the site and the app never disagree.
Standard library only (plus node for scripts/prerender.cjs). Run by scripts/build.py.
"""
import csv
import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
SITE = DIST / 'site'
CONFIG = ROOT / 'data' / 'site.json'
NAME = 'Makkal Kanakku Tamil Nadu'


def load_config():
    cfg = json.loads(CONFIG.read_text()) if CONFIG.is_file() else {}
    base = os.environ.get('SITE_BASE_URL', cfg.get('baseUrl') or '')
    return {'baseUrl': base.rstrip('/'), 'basePath': cfg.get('basePath', '/'), 'dataLicense': cfg.get('dataLicense')}


def routes(db):
    """Every page worth a URL. Detail pages come from the data, so new records get pages automatically."""
    out = ['overview', 'decide', 'finances', 'moneymap', 'departments', 'moneytrail', 'exceptions', 'obligations', 'alerts', 'welfare',
           'sectors', 'geography', 'assembly', 'ministers', 'officers', 'casebook', 'sources', 'method', 'contribute',
           'brief', 'ask', 'periods', 'earlier', 'records', 'read-first']
    out += [f'finances/{m["id"]}' for m in db['finance']['metrics']]
    out += [f'welfare/{s["id"]}' for s in db['schemes']]
    out += [f'sectors/{s["id"]}' for s in db['sectors']]
    out += [f'casebook/{w["id"]}' for w in db['works']]
    out += [f'assembly/{s["id"]}' for s in db['assembly']] + [f'ministers/{m["id"]}' for m in db['ministers']]
    out += [f'geography/{d["id"]}' for d in db['districts']]
    out += [f'departments/{n["id"]}' for n in db.get('departments', {}).get('nodes', []) if n['kind'] == 'department']
    out += [f'moneymap/{d["no"]}' for d in db.get('budget', {}).get('demands', [])] + (['moneymap/history'] if db.get('budget', {}).get('history') else []) + (['moneymap/debt'] if db.get('budget', {}).get('position') else []) + (['moneymap/grants'] if db.get('budget', {}).get('grants') else []) + (['moneymap/rules'] if db.get('budget', {}).get('rules') else []) + (['moneymap/followup'] if db.get('budget', {}).get('followup') else []) + (['moneymap/monthly'] if db.get('monthly') else [])
    return out


def path_of(route, base):
    return base if route == 'overview' else f'{base}{route}/'


def rewrite_links(fragment, base):
    """App links are hash routes (#departments/energy); real pages need real paths (/departments/energy/)."""
    def sub(m):
        target = m.group(1)
        if target in ('', 'main') or target.startswith('main'):
            return m.group(0)
        return f'href="{path_of(target, base)}"'
    return re.sub(r'href="#([^"]*)"', sub, fragment)


def jsonld(route, page, db, cfg):
    url = cfg['baseUrl'] + path_of(route, cfg['basePath']) if cfg['baseUrl'] else None
    crumbs = [{'@type': 'ListItem', 'position': 1, 'name': NAME, 'item': (cfg['baseUrl'] + cfg['basePath']) or None}]
    parts = route.split('/')
    if route != 'overview':
        crumbs.append({'@type': 'ListItem', 'position': 2, 'name': parts[0].capitalize(),
                       'item': (cfg['baseUrl'] + path_of(parts[0], cfg['basePath'])) if cfg['baseUrl'] else None})
    if len(parts) > 1:
        crumbs.append({'@type': 'ListItem', 'position': 3, 'name': page['h1'], 'item': url})
    graph = [{'@type': 'BreadcrumbList', 'itemListElement': [{k: v for k, v in c.items() if v} for c in crumbs]}]
    publisher = {'@type': 'Organization', 'name': f'{NAME} contributors'}
    if route == 'overview':
        site = {'@type': 'WebSite', 'name': NAME, 'alternateName': 'மக்கள் கணக்கு தமிழ்நாடு', 'inLanguage': 'en',
                'description': 'A volunteer website, not a government one. It collects public records on Tamil Nadu’s money, '
                               'departments, schemes and districts, and links to them.', 'publisher': publisher}
        if cfg['baseUrl']:
            site['url'] = cfg['baseUrl'] + cfg['basePath']
            site['potentialAction'] = {'@type': 'SearchAction', 'query-input': 'required name=q',
                                       'target': cfg['baseUrl'] + path_of('ask', cfg['basePath']) + '?q={q}'}
        graph.append(site)
    if parts[0] == 'departments' and len(parts) > 1:
        node = next((n for n in db['departments']['nodes'] if n['id'] == parts[1]), None)
        if node:
            ds = {'@type': 'Dataset', 'name': f'{node["name"]}: posts and bodies',
                  'description': f'Offices, public companies and boards under the {node["name"]} of the '
                                 'Government of Tamil Nadu, with posts from the Budget Memorandum (Appendix XV), '
                                 'each figure cited to its source page.',
                  'creator': publisher, 'isAccessibleForFree': True, 'inLanguage': 'en',
                  'about': {'@type': 'GovernmentOrganization', 'name': node['name'],
                            'parentOrganization': {'@type': 'GovernmentOrganization', 'name': 'Government of Tamil Nadu'}},
                  'variableMeasured': 'Number of posts (as printed in the Budget Memorandum)',
                  'spatialCoverage': {'@type': 'Place', 'name': 'Tamil Nadu, India'}}
            if cfg['dataLicense']:
                ds['license'] = cfg['dataLicense']
            roll = node.get('postsRollup')
            if roll:
                ds['temporalCoverage'] = roll['period']
            if cfg['baseUrl']:
                ds['url'] = url
                ds['distribution'] = [{'@type': 'DataDownload', 'encodingFormat': 'application/json',
                                       'contentUrl': cfg['baseUrl'] + cfg['basePath'] + 'api/departments.json'},
                                      {'@type': 'DataDownload', 'encodingFormat': 'text/csv',
                                       'contentUrl': cfg['baseUrl'] + cfg['basePath'] + 'api/posts.csv'}]
            graph.append(ds)
    return {'@context': 'https://schema.org', '@graph': graph}


def languages():
    """Every finished dictionary in data/i18n/. English is the source and needs none."""
    return {p.stem: json.loads(p.read_text()) for p in sorted((ROOT / 'data' / 'i18n').glob('??.json'))}


def shell(route, page, db, cfg, header, footer, lang='en', others=()):
    base = cfg['basePath']
    home = base if lang == 'en' else f'{base}{lang}/'
    title = html.escape(page['title'])
    desc = html.escape(page['description'] or 'Public records on Tamil Nadu’s money, departments and schemes, with links to them.')
    canon = cfg['baseUrl'] + path_of(route, home) if cfg['baseUrl'] and route != '404' else ''
    head = [f'<title>{title}</title>', f'<meta name="description" content="{desc}">',
            f'<meta property="og:title" content="{title}">', f'<meta property="og:description" content="{desc}">',
            '<meta property="og:type" content="website">', f'<meta property="og:site_name" content="{NAME}">',
            '<meta name="twitter:card" content="summary">',
            f'<link rel="alternate" type="text/plain" href="{base}llms.txt" title="Summary for language models">']
    if canon:
        head += [f'<link rel="canonical" href="{canon}">', f'<meta property="og:url" content="{canon}">']
    if others and route != '404':
        at = lambda l: cfg['baseUrl'] + path_of(route, base if l == 'en' else f'{base}{l}/')
        head += [f'<link rel="alternate" hreflang="{l}" href="{at(l)}">' for l in ('en', *others)]
    if route != '404':
        cur = '' if route == 'overview' else route + '/'
        header = re.sub(r'<a href="[^"]*" data-lang="(\w+)"', lambda m: f'<a href="{base}{"" if m.group(1) == "en" else m.group(1) + "/"}{cur}" data-lang="{m.group(1)}"' + (' aria-current="true"' if m.group(1) == lang else ''), header)
    ld = json.dumps(jsonld(route, page, db, cfg), ensure_ascii=False).replace('<', '\\u003c')
    head.append(f'<script type="application/ld+json">{ld}</script>')
    body = rewrite_links(page['html'], home)
    return (f'<!doctype html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="theme-color" content="#00495f">\n'
            + '\n'.join(head) +
            f'\n<link rel="icon" href="{base}assets/icon.svg"><link rel="preload" href="{base}assets/fonts/{"newsreader-display" if lang == "en" else "noto-serif-tamil"}.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{base}assets/style.css">\n'
            f'<script>window.__SITE__={{base:{json.dumps(base)},lang:{json.dumps(lang)}}};try{{if(localStorage.getItem("theme")==="dark")document.documentElement.dataset.theme="dark"}}catch(e){{}}</script>\n'
            + ('' if lang == 'en' else f'<script defer src="{base}assets/i18n-{lang}.js"></script>') +
            f'<script defer src="{base}assets/release.js"></script><script defer src="{base}assets/app.js"></script>\n'
            '</head>\n<body>\n' + header +
            f'\n<main class="shell" id="main" tabindex="-1" data-route="{html.escape(route)}">{body}</main>\n'
            + footer + '\n<div id="tip" aria-hidden="true"></div>\n</body></html>\n')


def llms_txt(db, cfg, pages):
    base = cfg['baseUrl'] + cfg['basePath']
    roots = [n for n in db['departments']['nodes'] if n['kind'] == 'department' and n.get('postsRollup')]
    g = sum(n['postsRollup']['government'] for n in roots)
    pb = sum(n['postsRollup']['psuBoard'] for n in roots)
    period = roots[0]['postsRollup']['period'] if roots else ''
    lines = [f'# {NAME}', '',
             '> A volunteer website, not a government one. It collects public records on Tamil Nadu’s money and links to '
             'them: state accounts, departments and posts, welfare schemes, sectors and districts. Most are government '
             'and auditor reports. A few are newspapers or other public pages. We link to the source and give its date. '
             'A flag is a prompt to check, not a finding of wrongdoing. A volunteer project, made with a lot of help from AI: '
             'not proof, check the source before repeating a figure.', '',
             'Rules for using this data: quote figures with their period and source; say "not published" when a '
             'figure is missing instead of estimating; government rows count posts, not people in service; public '
             'company and board rows print a total without saying whether it counts posts or employees; never '
             'attribute pay to a named person.', '',
             f'Key figure: {g:,} government posts and {pb:,} posts or employees in public companies and statutory '
             f'boards, as on {period} (Budget Memorandum, Appendix XV).', '',
             '## Data (JSON and CSV)', '']
    for name, desc in API_FILES.items():
        lines.append(f'- [{name}]({base}api/{name}): {desc}')
    lines += ['', f'- [File list]({base}api/datapackage.json): size, fingerprint, sources and reuse status of each file. Read it first', '',
              'Licence: CC BY 4.0 covers only our own words and arrangement. The figures come from the publishers named in each file, and their terms apply. '
              'Tap-water figures come from the Jal Jeevan Mission, which asks for permission before reuse. We asked by email on 30 December 2026 and have no reply yet.', '',
              '## Pages', '']
    for r in ['overview', 'records', 'decide', 'finances', 'periods', 'earlier', 'departments', 'welfare', 'sectors', 'geography', 'exceptions', 'sources', 'method']:
        lines.append(f'- [{pages[r]["h1"] or r}]({base}{"" if r == "overview" else r + "/"}): {pages[r]["description"]}')
    lines += [f'- [Your village]({base}village/): homes with and without a tap in each village panchayat of all 37 rural districts, on the government record as read on 27 and 28 December 2026', f'- [For the Chief Minister]({base}cm/): twelve questions we chose, each with what is known, what has no answer, and our own ideas: two ways to do it, a draft order and the office to ask', f'- [Read this first]({base}read-first/): a volunteer project, made with a lot of help from AI; not proof; check the source']
    lines += ['', '## Optional', '', f'- [Full text of every page]({base}llms-full.txt)']
    return '\n'.join(lines) + '\n'


def llms_full(pages, cfg):
    out = [f'# {NAME}: full text of every page', '',
           'A volunteer project, made with a lot of help from AI. Not proof. Our licence (CC BY 4.0) covers only our own words. Figures keep their publishers\' terms. '
           'Tap-water figures come from the Jal Jeevan Mission: we asked for permission by email on 30 December 2026 and have no reply yet.', '']
    for r, p in pages.items():
        text = re.sub(r'<(script|style)[\s\S]*?</\1>', '', p['html'])
        text = re.sub(r'<(h[1-3])[^>]*>', '\n## ', text)
        text = re.sub(r'<(p|li|tr|div|br)[^>]*>', '\n', text)
        text = html.unescape(re.sub(r'<[^>]+>', ' ', text))
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n\s*\n+', '\n', text).strip()
        out += [f'# Page: {r} ({cfg["basePath"]}{"" if r == "overview" else r + "/"})', text, '']
    return '\n'.join(out) + '\n'


API_FILES = {
    'budget.json': 'the 2025-26 budget books: every income head, borrowing line and demand, the coverage map and the checks',
    'departments.json': 'every department, office, public company and board, with posts and spending by source',
    'posts.csv': 'posts by office for every edition loaded (Budget Memorandum Appendix XV), one row per figure, with page',
    'monthly-accounts.json': 'monthly accounts since April 2010: 17 lines, year to date, with the report and page of each figure and every later correction',
    'finance.json': 'state accounts: receipts, spending, deficits, with period and source',
    'schemes.json': 'welfare schemes and pledges, delivery stage and evidence',
    'sectors.json': 'sector indicators and evidence gaps',
    'districts.json': 'the 38 districts',
    'assembly.json': 'the 234 assembly constituencies',
    'officers.json': 'senior officials by post, with source and date',
    'detection.json': 'exception flags: prompts to check, not findings',
    'alerts.json': 'published deadlines and evidence alerts',
}


def posts_csv(db):
    """Every posts figure in the registry, one row per edition (not only the newest), with its source page."""
    import sys
    sys.path.insert(0, str(ROOT / 'scripts'))
    import registry
    _, _, depts, obs = registry.load()
    names = {n['id']: n for d in depts.values() for n in d['nodes']}
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['node_id', 'name', 'kind', 'parent', 'value', 'unit', 'as_on', 'table', 'source_id', 'page', 'method', 'status'])
    # A spreadsheet runs a cell that starts with one of these as a formula. A quote mark stops it.
    safe = lambda v: "'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@', '\t', '\r')) else v
    for o in sorted(obs, key=lambda o: (o['node'], str(o['period']))):
        if o['metric'] == 'posts':
            n = names.get(o['node'], {})
            w.writerow([safe(x) for x in [o['node'], n.get('name', ''), n.get('kind', ''), n.get('parent') or '', o['value'], o.get('unit', ''),
                        o['period'], o.get('table', ''), o['source'], o.get('page', ''), o['method'], o.get('status', '')]])
    return buf.getvalue()


SAFE = re.compile(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)?')


def place(route):
    """Where a page goes. An id with ../ in it must never write outside the site folder."""
    if not SAFE.fullmatch(route):
        raise SystemExit(f'unsafe page address: {route!r}')
    return 'index.html' if route == 'overview' else f'{route}/index.html'


def sync(new, old):
    """Make folder `old` match `new`, touching only files that differ. Returns how many were written or removed."""
    want = {p.relative_to(new): p for p in new.rglob('*') if p.is_file()}
    have = {p.relative_to(old): p for p in old.rglob('*') if p.is_file()} if old.exists() else {}
    changed = 0
    for rel, src in want.items():
        data = src.read_bytes()
        if rel not in have or have[rel].stat().st_size != len(data) or have[rel].read_bytes() != data:
            (old / rel).parent.mkdir(parents=True, exist_ok=True)
            (old / rel).write_bytes(data)
            changed += 1
    for rel in set(have) - set(want):
        have[rel].unlink()
        changed += 1
    for d in sorted((d for d in old.rglob('*') if d.is_dir()), key=lambda d: -len(d.parts)):
        if not any(d.iterdir()):
            d.rmdir()
    return changed


def build(db_path=DIST / 'data' / 'release.json', out=None):
    """Write the site to a temporary folder first, so dist/site is never half built."""
    global SITE
    final = Path(out) if out else DIST / 'site'
    with tempfile.TemporaryDirectory() as tmp:
        SITE = Path(tmp) / 'site'
        try:
            rs = write_site(db_path)
            print(f'site: {sync(SITE, final)} files changed')
        finally:
            SITE = final
    return rs


def prerender(rs, cfg, lang='en'):
    r = subprocess.run(['node', str(ROOT / 'scripts' / 'prerender.cjs')], input=json.dumps(rs), capture_output=True, text=True, cwd=ROOT,
                       env={**os.environ, 'SITE_FACES': cfg['basePath'] + 'assets/people/', 'SITE_SCENES': cfg['basePath'] + 'assets/scenes/', 'SITE_LANG': lang, 'SITE_CHROME': '1'})
    if r.returncode:
        raise SystemExit('prerender failed:\n' + r.stderr[-2000:])
    return json.loads(r.stdout)


def stamp(site):
    """Name each style and script by its content. Browsers keep these files for hours, and an old one must never meet a new page."""
    marks = {}

    def mark(m):
        name = m.group(2)
        if name not in marks:
            marks[name] = hashlib.sha256((site / name).read_bytes()).hexdigest()[:10]
        return f'{m.group(1)}{name}?v={marks[name]}"'
    for p in site.rglob('*.html'):
        p.write_text(re.sub(r'((?:src|href)="[^"]*?)(assets/[^"?]+\.(?:css|js))"', mark, p.read_text()))


def write_site(db_path):
    cfg = load_config()
    db = json.loads(Path(db_path).read_text())
    rs = routes(db)
    pages = prerender(rs, cfg)
    pages.pop('__chrome__')
    langs = languages()
    layout = (ROOT / 'src' / 'layout.html').read_text()
    header = rewrite_links(re.search(r'(<a class="skip"[\s\S]*?</header>[\s\S]*?</nav></div>)\s*<main', layout).group(1), cfg['basePath'])
    contract = re.search(r'<!-- DIRECTION CONTRACT[\s\S]*?-->', layout)
    header = (contract.group(0) + '\n' if contract else '') + header
    footer = rewrite_links(re.search(r'(<footer>[\s\S]*?</footer>)', layout).group(1), cfg['basePath'])
    (SITE / 'assets').mkdir(parents=True)
    (SITE / 'api').mkdir()
    for route in rs:
        out = SITE / place(route)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(shell(route, pages[route], db, cfg, header, footer, others=tuple(langs)))
    for lang, table in langs.items():
        lp = prerender(rs, cfg, lang)
        chrome, home = lp.pop('__chrome__'), f'{cfg["basePath"]}{lang}/'
        lh, lf = (rewrite_links(chrome[k], home) for k in ('header', 'footer'))
        for route in rs:
            out = SITE / lang / place(route)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(shell(route, lp[route], db, cfg, lh, lf, lang, tuple(langs)))
        (SITE / 'assets' / f'i18n-{lang}.js').write_text('window.__TR__=' + json.dumps({k: table[k] for k in ('names', 'strings')}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c') + ';\n')
    missing = {'title': f'Page not found · {NAME}', 'h1': 'Page not found', 'description': 'This page does not exist.',
               'html': '<section class="routeHead"><h1>Page not found</h1><p class="lead">This page does not exist. '
                       '<a href="#overview">Go to the overview</a>.</p></section>'}
    (SITE / '404.html').write_text(shell('404', missing, db, cfg, header, footer))
    # assets
    single = (DIST / 'index.html').read_text()
    js = re.search(r'<script>([\s\S]*)</script>\s*</body>', single).group(1)
    (SITE / 'assets' / 'app.js').write_text(js)
    full = json.loads(re.search(r'<script type="application/json" id="release">([\s\S]*?)</script>', single).group(1))
    (SITE / 'assets' / 'release.js').write_text('window.__RELEASE__=' + json.dumps(full, ensure_ascii=False,
                                                separators=(',', ':')).replace('<', '\\u003c') + ';\n')
    (SITE / 'assets' / 'style.css').write_text((ROOT / 'src' / 'style.css').read_text())
    (SITE / 'assets' / 'fonts').mkdir()
    for v in sorted([*(ROOT / 'src' / 'fonts').glob('*.woff2'), ROOT / 'src' / 'fonts' / 'OFL.txt']):
        shutil.copy(v, SITE / 'assets' / 'fonts' / v.name)
    (SITE / 'assets' / 'people').mkdir()
    for x in db['people']['photos']:
        shutil.copy(ROOT / 'src' / 'people' / x['file'], SITE / 'assets' / 'people' / x['file'])
    (SITE / 'assets' / 'scenes').mkdir()
    for v in sorted((ROOT / 'src' / 'scenes').glob('*.webp')):
        shutil.copy(v, SITE / 'assets' / 'scenes' / v.name)
    (SITE / 'assets' / 'vendor').mkdir()
    for v in sorted([*(ROOT / 'src' / 'vendor').glob('*.js'), ROOT / 'src' / 'vendor' / 'LICENSES.txt']):
        shutil.copy(v, SITE / 'assets' / 'vendor' / v.name)
    icon = re.search(r'<link rel="icon" href="data:image/svg\+xml,([^"]+)"', layout).group(1)
    from urllib.parse import unquote
    (SITE / 'assets' / 'icon.svg').write_text(unquote(icon))
    import village  # full-screen pages: your village, and the Chief Minister's decisions
    own = village.build(SITE, cfg)
    stamp(SITE)
    # data API
    for name in API_FILES:
        if name.endswith('.json') and (DIST / 'data' / name).is_file():
            shutil.copy(DIST / 'data' / name, SITE / 'api' / name)
    (SITE / 'api' / 'posts.csv').write_text(posts_csv(db))
    # agents and crawlers
    (SITE / 'llms.txt').write_text(llms_txt(db, cfg, pages))
    (SITE / 'llms-full.txt').write_text(llms_full(pages, cfg))
    robots = ['User-agent: *', 'Allow: /', '']
    if cfg['baseUrl']:
        robots.append(f'Sitemap: {cfg["baseUrl"]}{cfg["basePath"]}sitemap.xml')
        urls = ''.join(f'<url><loc>{html.escape(cfg["baseUrl"] + path_of(r, cfg["basePath"] + p))}</loc></url>' for p in ('', *(l + '/' for l in langs)) for r in rs)
        urls += ''.join(f'<url><loc>{html.escape(cfg["baseUrl"] + cfg["basePath"] + r)}</loc></url>' for r in own)
        (SITE / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/'
                                          f'schemas/sitemap/0.9">{urls}</urlset>\n')
    (SITE / 'robots.txt').write_text('\n'.join(robots) + '\n')
    for name in ('LICENSE', 'NOTICE.md', 'DISCLAIMER.md'):  # who made each part, and on what terms, travels with the site
        shutil.copy(ROOT / name, SITE / (name.removesuffix('.md').lower() + '.txt'))
    import headers
    import manifest
    sources = {s['id']: s['url'] for s in db['departments']['sources']}
    hosts = {urlsplit(sources[r['source_id']]).hostname for r in csv.DictReader(io.StringIO((SITE / 'api' / 'posts.csv').read_text()))}
    (SITE / 'api' / 'datapackage.json').write_text(json.dumps(manifest.build(SITE, API_FILES, cfg, hosts), ensure_ascii=False, indent=1) + '\n')
    print(f'safety rules: {headers.write(SITE)} known scripts inside pages')
    print(f'site: {len(rs)} pages, {len(API_FILES)} data files'
          + ('' if cfg['baseUrl'] else ' (no baseUrl set: canonical links and sitemap skipped)'))
    return rs


if __name__ == '__main__':
    build()
