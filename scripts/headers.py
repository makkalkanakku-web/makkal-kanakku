"""Browser safety rules for the published site. Written to dist/site/_headers, which Cloudflare Pages reads.
Every script written inside a page is named by its fingerprint, so a browser refuses any other one."""
import base64
import hashlib
import re

INLINE = re.compile(r'<script(?![^>]*\bsrc=)(?![^>]*\btype="application/)[^>]*>([\s\S]*?)</script>')
# Cloudflare adds its visit counter to each page of the live site. It reports to /cdn-cgi/rum on our own address, so connect-src stays 'self'.
COUNTER = ('https://static.cloudflareinsights.com/beacon.min.js', 'https://static.cloudflareinsights.com/beacon.min.js/')
MOST = 5  # more than this means a page puts data in a script. Use <script type="application/json"> for data


def inline_scripts(site):
    found = {}
    for p in sorted(site.rglob('*.html')):
        for body in INLINE.findall(p.read_text()):
            found.setdefault(body, str(p.relative_to(site)))
    return found


def policy(scripts):
    marks = ' '.join(sorted("'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'" for s in scripts))
    return '; '.join([
        "default-src 'none'", f"script-src 'self' {' '.join(COUNTER)} {marks}".strip(),
        "style-src 'self' 'unsafe-inline'",  # pages set bar widths and colours in style="..."
        "img-src 'self' data:", "font-src 'self'", "connect-src 'self'", "form-action 'self'",
        "base-uri 'none'", "frame-ancestors 'none'", "object-src 'none'"])


def write(site):
    scripts = inline_scripts(site)
    if len(scripts) > MOST:
        raise SystemExit(f'{len(scripts)} different scripts are written inside pages. The limit is {MOST}. One is in {list(scripts.values())[-1]}')
    rules = policy(scripts)
    if len(rules) > 1900:
        raise SystemExit('The content policy is too long for one line of _headers')
    (site / '_headers').write_text(f"""/*
  Content-Security-Policy: {rules}
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=()
  Cross-Origin-Opener-Policy: same-origin
  Strict-Transport-Security: max-age=31536000

/api/*
  Access-Control-Allow-Origin: *
""")
    return len(scripts)
