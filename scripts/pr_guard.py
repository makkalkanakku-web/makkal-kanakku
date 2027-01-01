#!/usr/bin/env python3
"""First look at a proposed change, before any person reads it. It never approves anything.

  python3 scripts/pr_guard.py --base <trusted copy> --head <proposed copy> [--body <the sender's filled form>]
Fails if the change adds someone's personal details, a link to another file, or new settings for an AI tool, or changes a figure without a filled form.
Otherwise prints who has to approve it, and any source website not used before. Use clean copies: every file in them is looked at, even in hidden folders.
In CI, run the copy from the trusted base, so a change cannot switch off its own check. Standard library only."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

SKIP = ('.git/', 'graphify-out/', 'dist/site/')  # these exact places only, never a folder name anywhere
BUILT = r'dist/(index\.html|data/(alerts|budget|community-evidence|departments|monthly-accounts|release)\.json)$'
LANES = [(l, re.compile(r, re.I), w) for l, r, w in (  # first match wins, from the start of the path
    ('rules', r'\.(github|claude|cursor|vscode)/|\.git\w+$|scripts/|tests/|service/|schemas/|LICENSE|NOTICE|REUSE\.toml|GOVERNANCE|SECURITY|CONTRIBUTING|SOURCES|DISCLAIMER|data/(site|reuse)\.json$'
              r'|docs/(launch-kit/|AGENT_DAILY_UPDATE|SECURITY)|(.*/)?((AGENTS|CLAUDE|AGENT_PROMPT)[^/]*|\.mcp\.json)$|.*/\.claude/', 'the owner, and a second person as soon as there is one'),
    ('code', r'models/|vendor-build/|src/vendor/|(?!dist/index\.html$).*\.(py|pyc|js|cjs|mjs|sh|html)$', 'one maintainer who read every line'),
    ('words', r'data/(i18n/|village/[a-z]{2}\.json$)', 'a person who reads both languages'),
    ('readings', r'data/readings/', 'the owner, who checks that the reader sent it'),
    ('built', BUILT, 'a fresh build that gives the same files. Until the automatic check is on, the owner builds and compares'),
    ('figures', r'(data|dist)/', 'a figure checker who opened the source, and who did not send the change'),
    ('design', r'src/', 'one maintainer'),
    ('papers', r'', 'one maintainer'))]
PERSONAL = {'a mobile number': re.compile(r'(?<![\d.])(?:\(?(?:\+|00)91\)?[\s-]*|0)[6-9](?:[\s-]?\d){9}(?!\d)'),
            'an Aadhaar-like number': re.compile(r'(?<![\d,.-])[2-9]\d{3}[ -]\d{4}[ -]\d{4}(?![\d,.-])'),
            'a private email address': re.compile(r'[\w.+-]{1,64}@(?:gmail|yahoo|outlook|hotmail|icloud|rediffmail|proton(?:mail)?)\.\w+', re.I)}
CAREFUL = re.compile(r'\b(?:scam|fraud\w*|corrupt\w*|stole|stolen|theft|thief|loot\w*|brib\w*|criminal\w*)\b|ஊழல்|மோசடி|திருட|கொள்ளை|லஞ்ச', re.I)
LINK = re.compile(r'https?://[^\s"\'<>)\]}]+', re.I)
PLAIN = re.compile(r'(?<![\d.,₹])[6-9]\d{4}[ -]?\d{5}(?![\d,]|\.\d)')  # a phone number or a sum in rupees: only a person can tell


def walk(root, base):
    """Everything in the copy, except the trusted copy when it sits inside this one."""
    root, base = Path(root).resolve(), Path(base).resolve()
    for p in root.rglob('*'):
        if root == base or not p.is_relative_to(base):
            yield p.relative_to(root).as_posix(), p


def files(root, base):
    return {n: p for n, p in walk(root, base) if not n.startswith(SKIP) and not p.is_symlink() and p.is_file()}


def text(p):
    """The words of a file. A bad byte hides nothing, and \u0039 is read as the 9 it stands for."""
    raw = p.read_bytes() if p else b''
    s = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8', 'replace')
    s = re.sub('[\u00ad\u200b-\u200f\u2060\ufeff]', '', s)  # letters nobody can see
    return re.sub(r'\\u([0-9a-f]{4})', lambda m: chr(int(m[1], 16)), s, flags=re.I).replace('\\/', '/')


def hosts(s):
    out = set()
    for u in LINK.findall(s):
        try:
            out.add(urlsplit(u).hostname or '')
        except ValueError:
            out.add('an address that cannot be read')
    return out


def form(lanes, body):
    """What the sender left out. A changed figure needs a source link and a tick that they opened it."""
    if 'figures' not in lanes:
        return []
    ticked = re.search(r'^\s*- \[[xX]\] I opened the source', body, re.M)
    return [m for ok, m in ((LINK.search(body), 'a link to the source'), (ticked, 'the tick that says you opened the source')) if not ok]


def look(base, head, body=None):
    old, new = files(base, base), files(head, base)
    changed = sorted(n for n in old.keys() | new.keys() if n not in old or n not in new or old[n].read_bytes() != new[n].read_bytes())
    lanes, personal, sites, careful, numbers = {}, [], set(), [], []
    known = set().union(*(hosts(text(p)) for n, p in old.items() if n.startswith(('data/', 'dist/data/'))), set())
    for n in changed:
        lane = next(l for l, r, _ in LANES if r.match(n))
        lanes.setdefault(lane, []).append(n)
        if lane == 'built':  # made from files that are read here
            continue
        was = set(text(old.get(n)).splitlines())
        added = '\n'.join(l for l in text(new.get(n)).splitlines() if l not in was)
        personal += [(n, what) for what, r in PERSONAL.items() if r.search(added)]
        if PLAIN.search(added):
            numbers.append(n)
        if n.startswith(('data/', 'dist/', 'src/')) and CAREFUL.search(added):
            careful.append(n)
        if n.startswith(('data/', 'dist/')):
            sites |= hosts(added) - known
    return {'lanes': lanes, 'personal': personal, 'newSites': sorted(sites), 'careful': careful, 'numbers': numbers, 'missing': [] if body is None else form(lanes, body),
            'links': sorted(n for n, p in walk(head, base) if not n.startswith('.git/') and p.is_symlink()),
            'settings': [n for n in changed if n not in old and '.claude' in n.lower().split('/')],
            'checksToo': [n for n in changed if n.startswith(('scripts/', 'tests/', 'schemas/'))] if 'figures' in lanes else []}


def stops(r):
    return bool(r['personal'] or r['missing'] or r['links'] or r['settings'])


def report(r):
    who = {l: w for l, _, w in LANES}
    name = lambda n: ''.join(c if c.isprintable() and c not in '`<>[]' else '?' for c in n)[:200]  # a file name must not be able to write a line of this report
    out = [f'- **{l}** ({len(f)} files): needs {who[l]}' for l, f in r['lanes'].items()] or ['- No files changed.']
    out += [f'- New source website, open it before approving: {name(s)}' for s in r['newSites']]
    out += [f'- Strong word in {name(n)}: a law reader should see it. Is it the source\'s own word?' for n in r['careful']]
    out += [f'- A plain 10-digit number in {name(n)}: is it a sum, or someone\'s phone?' for n in r['numbers']]
    if r['checksToo']:
        out += [f'- ASK THE OWNER: figures and the checks on them change together ({", ".join(map(name, r["checksToo"][:5]))}{" and more" if len(r["checksToo"]) > 5 else ""}). This needs the owner\'s clear yes, after reading the checks first.']
    out += [f'- STOP: the form is missing {m}.' for m in r['missing']]
    out += [f'- STOP: {name(n)} is a link to another file or folder. Send the file itself.' for n in r['links']]
    out += [f'- STOP: {name(n)} is a new settings file for an AI tool. It can run commands on a reader\'s computer. Remove it.' for n in r['settings']]
    # Say where, never what: the report is public.
    out += [f'- STOP: {name(n)} adds {what}. Remove it.' for n, what in r['personal']]
    return '\n'.join(['### First look (automatic, not an approval)', *out])


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--base', required=True)
    a.add_argument('--head', required=True)
    a.add_argument('--body', type=Path)
    a.add_argument('--json', action='store_true')
    a = a.parse_args()
    r = look(a.base, a.head, a.body and a.body.read_text(errors='replace'))
    print(json.dumps(r, indent=1) if a.json else report(r))
    sys.exit(stops(r))
