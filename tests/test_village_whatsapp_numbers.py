"""Each government WhatsApp number shows only where it belongs: the right subject, the right district, and nowhere else."""
import html, json, re, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import village as V
TOPICS = [None, 'ration', 'hospital', 'bus', 'pension', 'work', 'drought', 'money', 'sabha']
# Up to two villages in each district: one where the record shows homes with no tap, one where it shows none.
CODE = """const f=require('fs'),D=JSON.parse(f.readFileSync(0,'utf8')),A=require(process.argv[1])(D[0],D[1],'/'),d=D[0],pick={},out=[];
for(const v in d.villages){const g=d.blocks[d.villages[v].block].district,left=d.villages[v].parts.some(p=>p[1]>p[2]);pick[g+left]??=[g,v]}
for(const [g,v] of Object.values(pick))for(const L of ['en','ta']){for(const q of TOPICS)out.push([g,v,L,q,A.screen({v,s:'ask',...(q?{q}:{})},L)]);out.push([g,v,L,'more',A.screen({v,s:'more'},L)])}
for(const L of ['en','ta'])out.push([null,null,L,'state',A.screen({p:5,s:'ask'},L)]);
process.stdout.write(JSON.stringify([out,A.letter({v:'karanai-944827',s:'ask'},'en','local',{to:'Water office'}).split('\\n')[0]]))""".replace('TOPICS', json.dumps(TOPICS))


class Numbers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = V.load()[:2]
        run = subprocess.run(['node', '-e', CODE, str(V.SRC / 'app.js')], input=json.dumps(list(data)), capture_output=True, text=True, check=True)
        cls.pages, cls.to = json.loads(run.stdout)
        cls.districts = set(data[0]['districts'])
        cls.path = json.loads((ROOT / 'data/village/village.json').read_text())['path']

    def test_every_page_shows_exactly_the_numbers_that_belong(self):
        w, general = self.path['waTo'], self.path['whatsapp']['number']
        self.assertEqual({p[0] for p in self.pages if p[0]}, self.districts)
        for district, village, page, q, text in self.pages:
            want = {w['power']['number'], w['bribe']['number']} if q == 'more' else {general}
            if q is None:
                want.add(w['water']['number'])
            if q != 'more' and district in w['district']:
                want.add(w['district'][district]['number'])
            with self.subTest(village=village, page=page, q=q):
                self.assertEqual(set(re.findall(r'https://wa\.me/(\d+)', text)), want)

    def test_numbers_are_written_out_and_have_a_source(self):
        w = self.path['waTo']
        for x in [w['water'], w['power'], w['bribe'], *w['district'].values()]:
            self.assertRegex(x['number'], r'^91[6-9]\d{9}$')
            self.assertTrue(x['src'] and all(u.startswith('https://') for u in x['src']))
            shown = x['number'][2:7] + ' ' + x['number'][7:]
            self.assertTrue(any(shown in t and x['src'][0] in html.unescape(t) for *_, t in self.pages))

    def test_the_link_never_carries_the_letter(self):
        for *_, t in self.pages:
            for link in re.findall(r'https://wa\.me/\d+([^"]*)"', t):
                self.assertIn(link, ('', '?text=Hi'))

    def test_the_letter_names_the_office_it_goes_to(self):
        self.assertEqual(self.to, 'To: Water office')
