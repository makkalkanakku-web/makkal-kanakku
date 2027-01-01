import sys
import tempfile
import threading
import unittest
from functools import partial
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from intake import ReviewHandler


class Quiet(ReviewHandler):
    def log_message(self, *a):
        pass


class Intake(unittest.TestCase):
    def test_only_this_computers_own_names_are_answered(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'index.html').write_text('page')
            app = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=d))
            threading.Thread(target=app.serve_forever, daemon=True).start()
            self.addCleanup(app.server_close); self.addCleanup(app.shutdown)
            port = app.server_port

            def ask(method, host, path='/', **headers):
                c = HTTPConnection('127.0.0.1', port, timeout=5)
                c.putrequest(method, path, skip_host=True)
                for k, v in ([('Host', host)] if host else []) + list(headers.items()):
                    c.putheader(k, v)
                c.endheaders()
                r = c.getresponse()
                r.read(); c.close()
                return r.status
            for method in ('GET', 'HEAD', 'POST'):
                for host in ('evil.example', f'evil.example:{port}', 'localhost', None):
                    self.assertEqual(ask(method, host), 403, (method, host))
            self.assertEqual(ask('GET', 'evil.example', '/api/intake'), 403)
            for name in ('localhost', '127.0.0.1'):
                self.assertEqual(ask('GET', f'{name}:{port}'), 200)
                self.assertEqual(ask('HEAD', f'{name}:{port}'), 200)
            self.assertEqual(ask('POST', f'localhost:{port}', '/api/intake', Origin='http://evil.example'), 403)
            self.assertEqual(ask('POST', f'localhost:{port}', '/api/intake', Origin=f'http://localhost:{port}'), 415)


if __name__ == '__main__':
    unittest.main()
