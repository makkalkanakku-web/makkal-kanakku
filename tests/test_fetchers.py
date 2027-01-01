"""The scripts that read outside pages. Nothing here goes online: every server is on this computer or made up."""
import email.message
import io
import json
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import evidence as E
import fiscal_feed as F
import registry as R
import village_fetch as V

PAGE = 'https://www.tn.gov.in/a'


def answer(status=200, body=b'hello', **headers):
    r = Mock(status=status)
    r.getheader.side_effect = lambda k, d=None: {'Content-Type': 'text/plain', **headers}.get(k, d)
    r.read.return_value = body
    return Mock(), r


class Careful(unittest.TestCase):
    def slow(self, talk):
        """A real encrypted server on this computer that talks as slowly as told."""
        if not shutil.which('openssl'):
            self.skipTest('no openssl')
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', d + '/k', '-out', d + '/c', '-days', '1', '-subj', '/CN=x'], check=True, capture_output=True)
        side = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        side.load_cert_chain(d + '/c', d + '/k')
        door = socket.create_server(('127.0.0.1', 0))
        self.addCleanup(door.close)

        def run():
            try:
                with side.wrap_socket(door.accept()[0], server_side=True) as s:
                    s.recv(4096)
                    talk(s)
            except OSError:
                pass
        threading.Thread(target=run, daemon=True).start()
        real, loose = socket.create_connection, ssl._create_unverified_context()
        return (patch.object(E, 'public_addresses', lambda host: ['127.0.0.1']), patch.object(E.ssl, 'create_default_context', lambda: loose),
                patch.object(E.socket, 'create_connection', lambda a, t: real(door.getsockname(), t)))

    def timed(self, talk):
        a, b, c = self.slow(talk)
        start = time.monotonic()
        with a, b, c, patch.object(E, 'TOTAL_SECONDS', 1.5), self.assertRaises((E.EvidenceError, OSError)):
            E.read_source(PAGE)
        self.assertLess(time.monotonic() - start, 5)

    def test_a_slow_body_or_slow_headers_end_at_the_deadline(self):
        def body(s):
            s.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\n')
            for _ in range(40):
                s.sendall(b'x'); time.sleep(.25)

        def headers(s):
            s.sendall(b'HTTP/1.1 200 OK\r\n')
            for i in range(40):
                s.sendall(b'X-%d: y\r\n' % i); time.sleep(.25)
        self.timed(body)
        self.timed(headers)

    def test_an_ordinary_answer_still_arrives_whole_with_a_neutral_name(self):
        heard = []

        def talk(s):
            s.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\nall of it')
        a, b, c = self.slow(talk)
        put = E.PinnedHTTPSConnection.putheader
        with a, b, c, patch.object(E.PinnedHTTPSConnection, 'putheader', lambda self, *h: (heard.append(h), put(self, *h))):
            self.assertEqual(E.read_source(PAGE)[0], b'all of it')
        self.assertIn(('User-Agent', 'public-records-reader/1.0'), heard)

    def test_the_monthly_paper_is_read_from_its_own_hosts_only(self):
        with patch.object(E, 'connect_source', return_value=answer(302, Location='https://www.tn.gov.in/x')) as c:
            with self.assertRaisesRegex(ValueError, 'unexpected source host'):
                F.fetch('https://cag.gov.in/x')
            c.assert_called_once()
        with patch.object(E, 'connect_source', return_value=answer()):
            self.assertEqual(F.fetch('https://cag.gov.in/x'), b'hello')

    def test_the_water_table_reader_stays_on_its_site(self):
        for bad in ('file:///etc/passwd', 'http://ejalshakti.gov.in/', 'https://ejalshakti.gov.in.example.org/', 'https://x@ejalshakti.gov.in/', 'https://ejalshakti.gov.in:8443/'):
            with self.subTest(bad), patch.object(V.time, 'sleep'), patch.object(V.opener, 'open', side_effect=AssertionError('opened')), self.assertRaisesRegex(ValueError, 'another address'):
                V.get(bad)
        with self.assertRaisesRegex(ValueError, 'another address'):
            V.SameSite().redirect_request(V.R.Request(V.URL), None, 302, 'Found', email.message.Message(), 'http://127.0.0.1/')
        self.assertTrue(any(isinstance(h, V.SameSite) for h in V.opener.handlers))
        self.assertEqual(V.opener.addheaders, [('User-Agent', 'public-records-reader/1.0')])

    def test_the_water_table_reader_has_a_size_and_a_time_limit(self):
        with patch.object(V.time, 'sleep'), patch.object(V, 'LIMIT', 3), patch.object(V.opener, 'open', return_value=io.BytesIO(b'four')), self.assertRaisesRegex(ValueError, 'larger'):
            V.get(V.URL)
        with patch.object(V, 'SECONDS', 1), patch.object(V.opener, 'open', side_effect=lambda *a, **k: threading.Event().wait(8)), self.assertRaises(TimeoutError):
            V.get(V.URL)


class Watch(unittest.TestCase):
    def go(self, sources, fetch):
        with tempfile.TemporaryDirectory() as d:
            reg, waits, out = Path(d), [], io.StringIO()
            (reg / 'departments').mkdir(); (reg / 'observations').mkdir()
            (reg / 'sources.json').write_text(json.dumps({'sources': [{'id': f's{i}', 'url': PAGE, 'confidence': 'UNKNOWN', **s} for i, s in enumerate(sources)]}))
            with redirect_stdout(out), patch.object(socket, 'create_connection', side_effect=AssertionError('went online')):
                code = R.watch(reg, fetch, waits.append)
            return code, waits, sorted(p.name for p in reg.glob('queue/*')), out.getvalue()

    def test_each_address_is_read_once_with_a_pause(self):
        asked = []

        def fetch(u):
            asked.append(u)
            return {'sha256': 'a' * 64}
        code, waits, notices, _ = self.go([{'watch': PAGE}, {'watch': PAGE}, {'watch': PAGE + '2'}, {'watch': PAGE, 'watchSha256': 'a' * 64}], fetch)
        self.assertEqual((code, asked, waits), (0, [PAGE, PAGE + '2'], [2]))
        self.assertEqual(notices, ['s0-aaaaaaaaaaaa.json', 's1-aaaaaaaaaaaa.json', 's2-aaaaaaaaaaaa.json'])

    def test_a_host_outside_the_official_list_is_never_opened(self):
        fetch = Mock()
        code, _, notices, out = self.go([{'watch': 'https://127.0.0.1/x'}, {'watch': 'https://example.org/x'}], fetch)
        fetch.assert_not_called()
        self.assertEqual((code, notices), (0, []))
        self.assertIn('allowlist', out)

    def test_nothing_is_fetched_when_the_list_is_not_valid(self):
        fetch = Mock()
        self.assertEqual(self.go([{'id': '../../x', 'watch': PAGE}], fetch)[0], 1)
        fetch.assert_not_called()

    def test_an_unreachable_page_does_not_end_the_run(self):
        code, _, notices, out = self.go([{'watch': PAGE}, {'watch': PAGE}], Mock(side_effect=TimeoutError('slow')))
        self.assertEqual((code, notices), (0, []))
        self.assertEqual(out.count('not read'), 1)


if __name__ == '__main__':
    unittest.main()
