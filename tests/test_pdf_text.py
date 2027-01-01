import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent.parent / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import pdf_text as P


class Pdf(unittest.TestCase):
    def test_what_is_refused_before_the_tool_starts(self):
        with tempfile.TemporaryDirectory() as d, patch.object(P.subprocess, 'run', side_effect=AssertionError('started')):
            f = Path(d, 'a.pdf')
            f.write_text('<html>not a pdf</html>')
            with self.assertRaisesRegex(P.PdfError, 'not a PDF'):
                P.pdf_text(f)
            f.write_bytes(b'%PDF-1.4 ' + b'x' * 20)
            with patch.object(P, 'LIMIT', 10), self.assertRaisesRegex(P.PdfError, 'larger'):
                P.pdf_text(f)

    def test_the_tool_gets_a_time_limit_and_a_name_that_is_not_an_option(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, '-opw.pdf')
            f.write_bytes(b'%PDF-1.4')
            with patch.object(P.subprocess, 'run') as run:
                P.pdf_text(f, text=False)
                self.assertEqual(run.call_args.args[0], ['pdftotext', '-layout', '--', str(f), '-'])
                self.assertEqual((run.call_args.kwargs['timeout'], run.call_args.kwargs['text']), (120, False))
                run.side_effect = subprocess.TimeoutExpired('pdftotext', 120)
                with self.assertRaisesRegex(P.PdfError, 'longer than'):
                    P.pdf_text(f)

    def test_no_other_script_starts_the_tool_itself(self):
        self.assertEqual([p.name for p in sorted(SCRIPTS.glob('*.py')) if "['pdftotext'" in p.read_text()], ['pdf_text.py'])


if __name__ == '__main__':
    unittest.main()
