#!/usr/bin/env python3
"""Serve the review dashboard locally and accept append-only pending submissions."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from evidence import CASE_LIMIT, EVIDENCE, ROOT, EvidenceError, check_target, unique_fields, validate_case, write_json


class ReviewHandler(SimpleHTTPRequestHandler):
    def reply(self, status, obj):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def parse_request(self):
        """Runs before every method. A page on another website can point its own name at this computer; its Host gives it away."""
        if not super().parse_request():
            return False
        if self.headers.get_all('Host', []) not in ([f'{name}:{self.server.server_port}'] for name in ('localhost', '127.0.0.1')):
            self.reply(403, {'error': 'Open this server as localhost or 127.0.0.1.'})
            return False
        return True

    def do_GET(self):
        if self.path == '/api/intake':
            return self.reply(200, {'localIntake': True})
        return super().do_GET()

    def do_POST(self):
        if self.path != '/api/intake':
            return self.reply(404, {'error': 'Unknown endpoint'})
        if self.headers.get('Origin') != 'http://' + self.headers['Host']:
            return self.reply(403, {'error': 'Use the form on this local review server.'})
        if self.headers.get_content_type() != 'application/json':
            return self.reply(415, {'error': 'Expected JSON.'})
        try:
            size = int(self.headers.get('Content-Length', '-1'))
            if not 0 < size <= CASE_LIMIT:
                return self.reply(413, {'error': 'A record must fit in 64 KiB.'})
            case = json.loads(self.rfile.read(size), object_pairs_hook=unique_fields)
            validate_case(case, 'pending')
            check_target(case, ROOT, {})
            if 'supersedes' in case and not (ROOT / EVIDENCE / 'verified' / (case['supersedes'] + '.json')).is_file():
                raise EvidenceError('Correction must reference a verified case.')
            directory = ROOT / EVIDENCE / 'pending'
            directory.mkdir(parents=True, exist_ok=True)
            write_json(directory / (case['id'] + '.json'), json.dumps(case, ensure_ascii=False, indent=2)+'\n', replace=False)
        except FileExistsError:
            return self.reply(409, {'error': 'This submission ID already exists.'})
        except (EvidenceError, ValueError, TypeError, RecursionError) as error:
            return self.reply(400, {'error': str(error)})
        return self.reply(201, {'status': 'pending', 'id': case['id']})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default=8765, type=int)
    args = parser.parse_args()
    app = ThreadingHTTPServer(('127.0.0.1', args.port), partial(ReviewHandler, directory=str(ROOT / 'dist')))
    print(f'Review dashboard: http://127.0.0.1:{app.server_port}', flush=True)
    app.serve_forever()
