"""Text of a downloaded PDF, page by page as printed. Every script that reads a PDF comes through here.

It refuses a file that is not a PDF or is over 200 MB, and stops after two minutes. It does not limit memory, and a fault in
pdftotext itself would still run with your rights: open only files from the official source, and keep pdftotext up to date."""
import subprocess
from pathlib import Path

LIMIT, SECONDS = 200 * 1024 * 1024, 120


class PdfError(ValueError):
    pass


def pdf_text(path, text=True):
    """The words of the PDF, or the raw bytes with text=False. Pages are divided by a form feed."""
    path = Path(path)
    if path.stat().st_size > LIMIT:
        raise PdfError(f'{path.name}: larger than {LIMIT // 1024 ** 2} MB')
    with path.open('rb') as f:
        if b'%PDF-' not in f.read(1024):
            raise PdfError(f'{path.name}: not a PDF')
    try:
        return subprocess.run(['pdftotext', '-layout', '--', str(path), '-'], capture_output=True, check=True, text=text, timeout=SECONDS).stdout
    except FileNotFoundError:
        raise PdfError('pdftotext is not installed (it comes with poppler)')
    except subprocess.TimeoutExpired:
        raise PdfError(f'{path.name}: reading it took longer than {SECONDS} seconds')
