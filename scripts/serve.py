#!/usr/bin/env python3
"""See the built site on this computer, with the same browser safety rules as the real one: python3 scripts/serve.py [port]
Nobody else on the network can open it."""
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / 'dist' / 'site'


def rules(text):
    out, path = [], None
    for line in text.splitlines():
        if line and not line[0].isspace():
            path = line.strip().rstrip('*')
        elif ':' in line and 'Strict-Transport-Security' not in line:  # this copy has no https
            out.append((path, *(x.strip() for x in line.split(':', 1))))
    return out


class Page(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(SITE), **k)

    def translate_path(self, path):
        found = super().translate_path(path)
        return found if Path(found).resolve().is_relative_to(SITE.resolve()) else str(SITE / 'no-such-page')

    def end_headers(self):
        for path, name, value in self.server.rules:
            if getattr(self, 'path', '/').startswith(path):
                self.send_header(name, value)
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        page = SITE / '404.html'
        if code != 404 or not page.is_file():
            return super().send_error(code, message, explain)
        body = page.read_bytes()
        self.send_response(404)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def list_directory(self, path):
        self.send_error(404)


def main():
    if not (SITE / 'index.html').is_file():
        raise SystemExit('Build the site first: python3 scripts/build.py')
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(('127.0.0.1', port), Page)
    server.rules = rules((SITE / '_headers').read_text())
    print(f'Open http://localhost:{port}   (stop with Control-C)')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
