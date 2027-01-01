"""The WhatsApp button that says "government" goes to the published number. The other one goes to people the reader picks."""
import html, json, re, subprocess, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'dist' / 'site'
class WhatsApp(unittest.TestCase):
    def test_each_button_goes_where_it_says(self):
        w = json.loads((ROOT / 'data/village/village.json').read_text())['path']['whatsapp']
        self.assertRegex(w['number'], r'^91\d{10}$')
        self.assertTrue(w['src'] and all(u.startswith('https://') for u in w['src']))
        for page, gov, near in (('en', 'Send to the government on WhatsApp', 'Tell neighbours on WhatsApp'), ('ta', 'அரசுக்கு வாட்ஸ்அப்பில் அனுப்புங்கள்', 'அக்கம்பக்கத்தாருக்கு வாட்ஸ்அப்பில் சொல்லுங்கள்')):
            code = "const f=require('fs'),D=JSON.parse(f.readFileSync(0,'utf8')),A=require(process.argv[1])(D[0],D[1],'/');process.stdout.write(A.screen({v:'karanai-944827',s:'ask'},process.argv[2])+A.screen({p:5,s:'ask'},process.argv[2]))"
            import sys; sys.path.insert(0, str(ROOT / 'scripts'))
            import village as V
            t = html.unescape(subprocess.run(['node', '-e', code, str(V.SRC / 'app.js'), page], input=json.dumps(list(V.load()[:2])), capture_output=True, text=True, check=True).stdout)
            links = dict((b, a) for a, b in re.findall(r'<a [^>]*href="(https://wa\.me/[^"]*)"[^>]*>([^<]*)</a>', t))
            self.assertEqual(links[gov], f"https://wa.me/{w['number']}?text=Hi")
            self.assertTrue(links[near].startswith('https://wa.me/?text='))
            self.assertEqual(t.count(gov), 2)
