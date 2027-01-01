"""Your village and the Chief Minister's page: facts add up, both languages agree, and every page says it is not proof."""
import copy
import functools
import html
import json
import re
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'dist' / 'site'
sys.path.insert(0, str(ROOT / 'scripts'))
import village as V  # noqa: E402


K = 'karan-151032'


@functools.lru_cache(None)
def pages():
    """Every page of the site, read once: {path inside the site: its text}."""
    files = list(SITE.rglob('index.html'))
    with ThreadPoolExecutor(8) as pool:
        return dict(zip((f.relative_to(SITE).as_posix() for f in files), pool.map(Path.read_text, files)))


@functools.lru_cache(None)
def exists(href):
    return (SITE / href.strip('/') / 'index.html').is_file() or (SITE / href.strip('/')).is_file()


class Facts(unittest.TestCase):
    def test_the_district_is_whole(self):
        d = V.load()[0]
        self.assertEqual(len(d['districts']), 37)
        whole = [len(d['blocks']), len(d['villages']), *(sum(x[f] for x in d['blocks'].values()) for f in ('hamlets', 'homes', 'taps'))]
        self.assertEqual(whole, [388, 12521, 79339, 12522219, 11620376])
        mine = {k: b for k, b in d['blocks'].items() if b['district'] == 'ramanathapuram'}
        self.assertEqual((len(mine), sum(v['block'] in mine for v in d['villages'].values())), (11, 429))
        self.assertEqual([sum(x[f] for x in mine.values()) for f in ('hamlets', 'homes', 'taps')], [2305, 332191, 159241])
        # Read by hand from the village profile page: revenue village Karan is this panchayat and three hamlets of Vellariodai.
        rest = [p for k, v in d['villages'].items() if k.startswith('vellariodai') for p in v['parts'] if p[0] in ('Nathakulam', 'Thampiranthan', 'Vellariodai')]
        self.assertEqual([sum(p[i] for p in d['villages'][K]['parts'] + rest) for i in (1, 2)], [1404, 526])

    def test_tampering_is_caught(self):
        data, words = V.load()
        self.assertEqual(V.check(data, words, quiet=True)[0], [])
        for change in (lambda d, w: d['villages'][K]['parts'][1].__setitem__(2, 139), lambda d, w: d['villages'][K]['parts'][0].__setitem__(2, 99),
                       lambda d, w: d['villages'].pop(K), lambda d, w: d['villages'][K]['name'].update(ta='Karan'), lambda d, w: d['blocks']['4522'].update(taps=1), lambda d, w: d['decisions'][1].update(links=[]),
                       lambda d, w: d['decisions'][1]['stuck'].update(ta='₹2,000 கோடி'), lambda d, w: d['decisions'][2].pop('officeIsOurReading'),
                       lambda d, w: d['decisions'][6]['links'].append('http://example.org'), lambda d, w: d['decisions'][3].update({'from': 'nothing'}), lambda d, w: d['decisions'][3]['stuck'].update(en='₹51,000 crore in 2028–29.', ta='2028–29-இல் ₹51,000 கோடி.'), lambda d, w: d['decisions'][0].update(links=[]), lambda d, w: d['decisions'][4]['order'].update(en='Publish the 500 works.', ta='500 பணிகளை வெளியிடுங்கள்.'), lambda d, w: w['ta'].pop('Ask when'),
                       lambda d, w: w['ta'].update({'Ask when': 'எப்போது 5'})):
            d, w = copy.deepcopy(data), copy.deepcopy(words)
            change(d, w)
            self.assertTrue(V.check(d, w, quiet=True)[0])

    def test_drought_follows_the_order(self):
        data, words = V.load()
        for change in (lambda d: d['drought']['districts'].pop(), lambda d: d['drought']['districts'].__setitem__(0, 'salem'), lambda d: d['drought']['links'].append('x')):
            d = copy.deepcopy(data)
            change(d)
            self.assertTrue(V.check(d, words, quiet=True)[0])
        self.assertNotIn('ramanathapuram', data['drought']['districts'])
        self.assertTrue(all(u.endswith('/538_Ex_II_1_2026.pdf') for u in data['drought']['links'] + data['decisions'][1]['links']))

    def test_chief_ministers_page_opens_with_the_money_and_lists_every_decision(self):
        data, _ = V.load()
        ids = [x['id'] for x in data['decisions']]
        self.assertEqual(ids, ['opening', 'drought', 'gas', 'debt', 'roads', 'water', 'courts', 'taps', 'works', 'grants', 'schools', 'homes', 'proofs', 'missing'])
        # what has a date comes first, and every order names an office
        self.assertEqual([x['id'] for x in data['decisions'] if 'due' in x], ['drought', 'gas', 'works', 'grants'])
        self.assertTrue(all(x['order']['en'] and x['office']['en'] for x in data['decisions'][1:]))

    def test_the_opening_page_draws_the_debt_to_scale_and_leads_to_every_decision(self):
        data, words = V.load()
        debt = next(x for x in data['now'] if x['id'] == 'debt')
        for l in ('en', 'ta'):
            t = pages()[('' if l == 'en' else 'ta/') + 'cm/index.html']
            main = re.search(r'<main[\s\S]*?</main>', t).group(0)
            wide = [float(w) for w in re.findall(r'<i aria-hidden="true" style="width:([\d.]+)%"', main)]
            self.assertEqual(wide, [round(float(n) / 10.99 * 100, 1) for n in debt['amounts']])
            for cap, n in zip(debt['cap'], debt['amounts']):
                self.assertRegex(main, re.escape(cap[l]) + r'</span> <b>₹' + re.escape(n))  # in words, so the model is never the only way
            self.assertIn(html.escape(debt['note'][l], quote=False), main)
            base = '/cm/' if l == 'en' else '/ta/cm/'
            for i, x in enumerate(data['decisions'][1:], 1):
                card = re.findall(rf'<a data-open="{i}" aria-haspopup="dialog" href="{base}{i}/">(.*?)</a>', main)
                self.assertTrue(card, i)
                n = next((y for y in data['now'] if y['id'] == x.get('from')), {})
                for want in (x.get('figure', n.get('figure')), *((x.get(k) or n.get(k) or {}).get(l) for k in ('tag', 'due', 'head'))):
                    self.assertIn(html.escape(want or '', quote=False), card[0], (l, i))
            for u in {*debt['links'], *data['decisions'][0]['links'], *(m['link'] for m in data['moving'])}:
                self.assertIn(html.escape(u), main)
            self.assertRegex(main, r'<details class="solid" open hidden>')  # shown only when the phone can draw it
            ids = re.findall(r'aria-labelledby="([^"]+)"', main)
            self.assertTrue(ids and all(f'<h2 id="{k}">' in main for k in ids))

    def test_every_colour_has_words_and_a_reason(self):
        data, words = V.load()
        ds = data['decisions'][1:-1]
        for l in ('en', 'ta'):
            main = pages()[('' if l == 'en' else 'ta/') + 'cm/index.html']
            say = lambda s: s if l == 'en' else words['ta'][s]
            for k, label in (('done', 'Completed'), ('part', 'Waiting for the rest of the money'), ('set', 'Money announced or set aside, result not seen'), ('unknown', 'We cannot tell yet')):
                n = sum(x['state']['is'] == k for x in ds)
                self.assertRegex(main, rf'data-i="{k}"[^>]*>.*?<b>{n}</b> <span>' + re.escape(say(label)))
                self.assertEqual(len(re.findall(rf'<li data-st="{k}"[^>]*><a data-open', main)), n)
            for a, b in re.findall(r'<li data-st="(\w+)"[^>]*><a[^>]*>(.*?)</a>', main):
                self.assertIn('class="st"', b)
        for change in (lambda x: x['state'].pop('why'), lambda x: x['state'].update({'is': 'late'}), lambda x: x['state'].update(part=[25, 38]), lambda x: x['state']['why'].update(en='₹2,000 crore is ordered.', ta='₹2,000')):
            d = copy.deepcopy(data)
            change(d['decisions'][1])
            self.assertTrue(V.check(d, words, quiet=True)[0])

    def test_every_project_step_has_a_date_and_a_source(self):
        data, words = V.load()
        P = data['projects']
        for l in ('en', 'ta'):
            for route in ('cm', 'projects'):
                t = pages()[('' if l == 'en' else 'ta/') + route + '/index.html']
                for x in P['list']:
                    row = re.search(rf'<li data-st="{x["state"]["is"]}" id="p-{x["id"]}">(.*?)</details></li>', t).group(1)
                    self.assertEqual(row.split('</summary>')[0].count('<i class="on">'), len(x['steps']))
                    for f in (x['figure'], x['name'], x['money'], x['state']['why'], x['left']):
                        self.assertIn(html.escape(f[l], quote=False), row)
                    for s in x['steps'].values():
                        self.assertIn(f'#page={s["page"]}"' if s['basis'] == 'speech' else html.escape(s['link']), row)
        self.assertEqual(len(P['list']), 20)  # the front page says 20
        for change in (lambda x: x['steps']['announced'].pop('date'), lambda x: x['steps'].pop('announced'), lambda x: x['steps']['money'].update(link=''), lambda x: x['state'].update({'is': 'done'}),
                       lambda x: x['state'].update(part=[20, 50]), lambda x: x['state'].pop('why'), lambda x: x['money'].update(ta='₹9 கோடி')):
            d = {**data, 'projects': copy.deepcopy(P)}
            change(d['projects']['list'][0])
            self.assertTrue(V.projects(d), 'a broken project was accepted')

    def test_red_is_kept_for_danger(self):
        css, scene = ((V.SRC / f).read_text() for f in ('style.css', 'scene.js'))
        self.assertRegex(css, r'hloans1 i\{background:var\(--owed\)')
        self.assertIn('--owed:#1d3a8a', css)
        self.assertNotIn('#d8483c', css + scene)  # the old red for loans, in the bars and in the coins

    def test_place_names_are_never_translated(self):
        data, _ = V.load()
        for k in ('kozhi-pakkam-925845', 'kolikudipatti-969844'):
            t = (V.ROOT / 'dist' / 'site' / 'village' / k / 'index.html').read_text()
            main = re.search(r'<main[\s\S]*?</main>', t).group(0)
            name = data['villages'][k]['name']['ta']
            text = re.sub(r'<(select|textarea)[\s\S]*?</\1>|<span translate="no">[^<]*</span>|<[^>]*>', '', main)
            self.assertIn(f'<span translate="no">{name}</span>', main)
            self.assertNotIn(name, text)
        # Spellings that did not match the record, or changed the meaning, stay in English until a person confirms them.
        for k in ('thoravi-1000666', 'vettaiyankinar-940763', 'kolipuliyur-987787', 'indili-1874881'):
            self.assertNotIn('ta', data['villages'][k]['name'])

    def test_new_decisions_follow_the_records(self):
        data, words = V.load()
        at = {x['id']: i for i, x in enumerate(data['decisions'])}
        for k, f, a, b in (('works', 'doing', '17,542', '17,524'), ('grants', 'doing', '6,613', '6,631'), ('schools', 'doing', '2,132', '2,123'), ('homes', 'doing', '14,194', '14,149'), ('proofs', 'doing', '2,189', '2,198'), ('debt', 'doing', '53,933', '53,393'), ('taps', 'doing', '93', '39'), ('opening', 'head', ('twelve', 'பன்னிரண்டு'), ('eleven', 'பதினொரு')), ('gas', 'proof', '.', ' 7.')):
            d = copy.deepcopy(data)
            x = d['decisions'][at[k]][f]
            for n, l in enumerate(('en', 'ta')):
                x[l] = x[l].replace(a, b) if isinstance(a, str) else x[l].replace(a[n], b[n])
            if k == 'gas':
                x['ta'] = data['decisions'][at[k]][f]['ta']
            self.assertTrue(V.check(d, words, quiet=True)[0], k)
        for change in (lambda x: x[1].pop('basis'), lambda x: x[2].pop('ways'), lambda x: x[4].pop('group')):
            d = copy.deepcopy(data)
            change(d['decisions'])
            self.assertTrue(V.check(d, words, quiet=True)[0])

    def test_money_story_follows_the_plan_and_the_accounts(self):
        data, words = V.load()
        self.assertEqual([x['id'] for x in data['now']], ['debt', 'source', 'why', 'use', 'departments', 'roads', 'water', 'gas'])
        for change in (lambda n: n[1]['rows'][2].update(crore=1), lambda n: n[1]['rows'][0].update(n=50), lambda n: n[4]['rows'][0].update(crore=99999), lambda n: n[5].update(figure='52'), lambda n: n[0]['now']['text'].update(en='₹9 lakh crore', ta='₹9 லட்சம் கோடி')):
            d = copy.deepcopy(data)
            change(d['now'])
            self.assertTrue(V.check(d, words, quiet=True)[0])
        # the front page prints the same three figures
        front = (V.ROOT / 'src' / 'front.js').read_text()
        self.assertTrue(all(f"{data['now'][i]['figure']} {rest}" in front for i, rest in ((0, 'lakh crore'), (1, 'of every ₹100'), (3, 'of every ₹100'))))

    def test_every_sentence_in_the_app_is_seen_by_the_check(self):
        self.assertTrue({'Ask when', 'All decisions', 'Front page', '{n} in every 100 homes have no tap.', '22 special courts were working on 1 November.'} <= V.sentences())
        self.assertEqual({s for s in V.load()[1]['ta'] if s != 'Skip to content'}, V.sentences())


@unittest.skipUnless((SITE / 'village' / 'index.html').is_file(), 'needs a built site')
class Pages(unittest.TestCase):
    def own(self):
        data, words = V.load()
        for l, r in V.routes(data, ['en', *words]):
            yield l, r, pages()[f"{'' if l == 'en' or V.is_place(r) else l + '/'}{r}/index.html"]

    def test_grama_sabha_line_matches_the_list(self):
        d = V.load()[0]
        self.assertEqual((d['sabha']['waiting'], d['sabha']['confirmed']), (346, 9168))
        waiting, confirmed = 'இதற்கு ஒப்புதல் தந்ததாகப் பதிவில் இல்லை', 'உங்கள் கிராம சபை சான்றளித்ததாகப் பதிவு சொல்கிறது'
        for k, v in d['villages'].items():
            t = pages()[f'village/{k}/index.html']
            self.assertEqual((waiting in t, confirmed in t), (v.get('gs') == 0, v.get('gs') == 1), k)

    def test_every_saved_page_holds_its_own_screen(self):
        """/now/, /works/ and /rupee/ once held the district picker until the script ran."""
        data, _ = V.load()
        for l in ('en', 'ta'):
            read = lambda r: html.unescape((SITE / ('' if l == 'en' else l) / r / 'index.html').read_text())
            for kind, rows, word in (('now', data['now'], 'head'), ('works', data['works'], 'name')):
                for i, x in enumerate(rows):
                    t = read(f'{kind}/{i + 1}' if i else kind)
                    self.assertIn(x[word][l], re.search(r'<main[\s\S]*?</main>', t).group(0), (l, kind, i))
                    self.assertIn(x[word][l].rstrip('.'), re.search(r'<title>(.*?)</title>', t).group(1), (l, kind, i))
            self.assertIn(data['rupee']['out'][0]['name'][l], re.search(r'<h1[\s\S]*?</h1>', read('rupee')).group(0))

    def test_a_tap_on_record_is_never_called_water(self):
        data, words = V.load()
        thiruporur = data['villages']['karanai-944827']
        self.assertEqual([sum(p[i] for p in thiruporur['parts']) for i in (1, 2)], [427, 427])
        out = self.app("""const S={v:'karanai-944827',s:'show'},r=l=>['show','ask','record'].map(s=>A.screen({...S,s},l));
        return{en:r('en'),ta:r('ta'),gap:A.screen({v:'%s',s:'record'},'en')}""" % K)
        self.assertIn('all 427 homes in <span translate="no">Karanai</span> panchayat have a tap connection', out['en'][0])
        self.assertIn('A tap connection does not prove that water comes', out['en'][0])
        for t in out['en'] + out['ta']:
            self.assertNotRegex(html.unescape(t), r'every home gets water|746')
        self.assertIn('Nothing has been sent from here.', out['en'][1])
        for t in (out['en'][2], out['ta'][2], out['gap']):  # only our own draft is filled in; nothing else has a document
            self.assertEqual((t.count('<li class="done">'), t.count('<li>'), t.count('₹')), (1, 3, 0))
        self.assertIn('water:karanai-944827', out['en'][2])
        self.assertIn('We have not seen the resolution.', out['en'][2])
        self.assertNotRegex(out['gap'], 'resolution|certificate')  # Karan is not on that list at all
        self.assertIn('Finishing date', out['gap'])
        self.assertNotIn('Finishing date', out['en'][2])

    def test_back_leads_to_the_screen_before(self):
        self.assertEqual(self.app("return ['ration','bus','drought','money','sabha',undefined].map(q=>A.before({v:'x',s:'ask',q}).s)"), ['more', 'more', 'drought', 'money', 'show', 'show'])
        self.assertEqual(self.app("return A.path(A.before({s:'cm',i:4}),'en')+' '+A.backTo({s:'cm',i:4},'en')"), '/cm/ /cm/')

    def test_amounts_are_read_with_the_word_rupees_after_them(self):
        got = self.app("return[A.spoken('₹11 lakh crore is what the state plans to owe by March 2027.','en'),A.spoken('₹15 of every ₹100, ₹1,82,895 crore','en'),A.spoken('₹11 லட்சம் கோடி: மார்ச் 2027','ta')]")
        self.assertEqual(got, ['11 lakh crore rupees is what the state plans to owe by March 2027.', '15 rupees of every 100 rupees, 182895 crore rupees', '11 லட்சம் கோடி ரூபாய்: மார்ச் 2027'])

    def test_the_plan_is_called_a_plan(self):
        now = {x['id']: x for x in V.load()[0]['now']}
        for k in ('source', 'why', 'use'):
            self.assertIn('plan', now[k]['head']['en'])
            self.assertIn('திட்ட', now[k]['head']['ta'])
        self.assertIn('average', now['roads']['head']['en'])
        self.assertIn('சராசரி', now['roads']['head']['ta'])

    def app(self, code):
        data, words = V.load()
        r = subprocess.run(['node', '-e', "const[D,T]=JSON.parse(require('fs').readFileSync(0,'utf8')),A=require(process.argv[1])(D,T,'/');process.stdout.write(JSON.stringify((()=>{" + code + "})()))", str(V.SRC / 'app.js')], input=json.dumps([data, words]), capture_output=True, text=True, check=True)
        return json.loads(r.stdout)

    def test_a_district_page_lists_only_its_own_villages(self):
        d = V.load()[0]
        for slug in d['districts']:
            page = (SITE / 'village' / f'in-{slug}' / 'index.html').read_text()
            shown = set(re.findall(r'/village/([a-z0-9-]+-\d+)/', page))
            self.assertEqual(shown, {k for k, v in d['villages'].items() if d['blocks'][v['block']]['district'] == slug})

    def test_every_page_stands_without_javascript(self):
        for l, r, t in self.own():
            self.assertEqual(len(re.findall(r'<h1[\s>]', t)), 1, (l, r))
            self.assertNotRegex(html.unescape(t), r'undefined|NaN|\{\w+\}(?!\})', (l, r))
            for href in re.findall(r'href="(/[^"#?]*)"', t):
                self.assertTrue(exists(href), (l, r, href))

    def test_every_page_of_the_site_carries_the_notice(self):
        say = {'en': 'A volunteer project, made with a lot of help from AI. Not proof. Check the source.', 'ta': 'AI-யின் பெரும் உதவியுடன் உருவான தன்னார்வ முயற்சி. இது சான்று அல்ல. மூலத்தைச் சரிபார்க்கவும்.'}
        for rel, t in pages().items():
            rel = Path(rel)
            l = 'ta' if rel.parts[0] == 'ta' or V.is_place(rel.parent.as_posix()) else 'en'
            foot = re.search(r'<footer[\s\S]*?</footer>', t).group(0)
            self.assertIn(say[l], foot, rel)
            self.assertIn('/ta/read-first/' if l == 'ta' else '"/read-first/"', foot, rel)

    def test_every_page_says_it_is_not_the_government(self):
        """Read in the words a person sees, not in the scripts: first thing on the page, in its own language, and the purpose at the foot."""
        seen = {**pages(), '404.html': (SITE / '404.html').read_text()}
        for rel, t in seen.items():
            rel = Path(rel)
            ta = rel.parts[0] == 'ta' or V.is_place(rel.parent.as_posix())
            top = re.sub(r'<script[\s\S]*?</script>|<[^>]+>', ' ', t[t.index('<body'):t.index('<main')])
            foot = re.search(r'<footer[\s\S]*?</footer>', t).group(0)
            self.assertIn('அரசு இணையதளம் அல்ல' if ta else 'ot a government website', top, rel)
            self.assertIn('இன்றைய தமிழ்நாட்டு அரசுக்கும் மக்களுக்கும் உதவவே' if ta else 'Made to help the government and the people of Tamil Nadu today.', foot, rel)

    def test_letters_and_drafts_name_no_person(self):
        """Letters and draft orders go to an office. No minister, member or officer is named in one."""
        got = self.app("""const out=[];for(const L of ['en','ta']){for(let i=1;i<D.decisions.length;i++)out.push(A.order({s:'cm',i},L));
            for(const q of ['ration','hospital','bus','drought','money','work','sabha','pension',undefined])for(const id of ['local','collector','cm','rti'])out.push(A.letter({v:'karanai-944827',s:'ask',q},L,id));
            for(let p=0;p<D.now.length;p++)for(const id of ['cm','rti'])out.push(A.letter({p,s:'ask'},L,id))}return out""")
        r = json.loads((SITE.parent / 'data' / 'release.json').read_text())
        names = {m[k].strip() for g in ('assembly', 'ministers', 'officers') for m in r[g] for k in ('name', 'nameTa') if isinstance(m.get(k), str) and len(m[k].strip()) > 5}
        self.assertGreater(len(names), 200)
        for t in got:
            self.assertFalse([n for n in names if n in t], t[:200])
        for t in got[:len(V.load()[0]['decisions']) - 1]:
            self.assertTrue(t.startswith('A suggestion from an independent site. This is not a government paper.'))
        self.assertEqual(sum(t.startswith('இது சுதந்திரமான ஒரு தளத்தின் யோசனை. அரசு ஆவணம் அல்ல.') and 'உத்தரவுக்கான யோசனை:' in t and 'Suggested' not in t for t in got), len(V.load()[0]['decisions']) - 1)
        for t in got[:len(V.load()[0]['decisions']) - 1]:
            self.assertIn('https://', t)

    def test_a_visitor_is_asked_for_nothing(self):
        """No cookie, no field that is sent, no outside script written by us. The host's visit counter is described on the page people read first. A typed search must not reach the address, where a host would log it."""
        for rel in ('index.html', 'ta/index.html', 'cm/index.html', 'ask/index.html', 'village/karanai-944827/index.html'):
            t = pages()[rel]
            self.assertNotRegex(t, r'<(?:input|textarea|select)[^>]*\sname=', rel)
            self.assertNotRegex(t, r'<script[^>]*src="https?:', rel)
        self.assertIn('We count visits', pages()['read-first/index.html'])
        self.assertIn('வருகைகளை எண்ணுகிறோம்', pages()['ta/read-first/index.html'])
        self.assertIn('<form id="submission" method="dialog"', (SITE / 'contribute' / 'index.html').read_text())  # sends nothing, even without scripts
        code = ''.join(p.read_text() for p in (SITE / 'assets').rglob('*.js') if 'village/in-' not in p.as_posix())
        self.assertNotRegex(code, r'document\.cookie|sendBeacon|google-analytics|gtag\(')
        # The one call that can send an answer needs an address, and no built page has one. It would send two things: the village, and Yes or No.
        app = (SITE / 'assets' / 'village' / 'app.js').read_text()
        self.assertEqual(re.findall(r'fetch\(([^,)]*)', app), ['answers+q'])
        self.assertEqual(re.findall(r'JSON\.stringify\(([^)]*)\)', app), ['{village:v,water}'])
        self.assertFalse([r for r, t in pages().items() if '"answers":' in t.split('</head>')[0].split('id="place"')[0]])

    def test_the_water_question_is_only_for_villages_with_every_tap_on_record(self):
        saved = json.loads((ROOT / 'service' / 'villages.json').read_text())
        self.assertEqual(saved, V.answer_places(V.load()[0]))
        self.assertEqual({k for k in V.load()[0]['villages'] if '<button class="b" data-a="yes">' in pages()[f'village/{k}/index.html']}, set(saved))

    def test_whom_to_tell_goes_from_the_village_to_the_court(self):
        """Every question has a path. Letters are drafts with blanks, and no page says anything was sent."""
        got = self.app("""const v={v:'karanai-944827',s:'ask'},n={p:5,s:'ask'};return {
            water:A.ladder(v,'en').map(x=>x.id),state:A.ladder(n,'en').map(x=>x.id),src:[v,n].every(s=>A.ladder(s,'en').every(x=>x.src.length||x.ours)),
            all:['ration','hospital','bus','drought','money','work','sabha','pension',undefined].every(q=>['local','collector','cm','rti'].every(i=>A.letter({...v,q},'ta',i).includes('__________'))),
            letter:A.letter(v,'en','cm',{number:'777',date:'3 January'}),rti:A.letter(n,'en','rti'),page:A.screen(v,'en'),ta:A.screen(v,'ta')}""")
        self.assertEqual(got['water'], ['local', 'collector', 'cm', 'again', 'rti', 'court'])
        self.assertEqual(got['state'], ['cm', 'again', 'rti', 'court'])
        self.assertTrue(got['src'] and got['all'])
        for want in ('Chennai 600009', '777', '3 January', 'Karanai panchayat', 'Made with AI'):
            self.assertIn(want, got['letter'])
        self.assertIn('Right to Information Act', got['rti'])
        self.assertIn('Highways', got['rti'])
        self.assertIn('We cannot promise that the Chief Minister will read it in person.', got['page'])
        self.assertIn('Nothing has been sent from here.', got['page'])
        self.assertIn('tel:15100', got['ta'])

    def test_every_money_screen_tells_its_story(self):
        """Each part of the ₹100 says what it is, and loans are named as loans."""
        got = self.app("return [0,1,2,3,4,5,6,7].map(p=>[A.story({p,s:'now'},'en'),A.story({p,s:'now'},'ta'),A.whats({p,s:'now'},'en')])")
        self.assertTrue(all(len(en) == len(ta) >= 3 for en, ta, _ in got))
        self.assertIn('not income', got[0][0][0]['t'])
        self.assertEqual(['not a loan' in w for w in got[1][2]], [True, True, False])
        self.assertIn('must be paid back', got[1][2][2])
        self.assertTrue(all(got[3][2]))
        self.assertEqual(self.app("return A.story({p:1,s:'ask'},'en')"), [])
        for change in (lambda n: n[5]['story'][0].update(en=n[5]['story'][0]['en'].replace('18,503', '18,530'), ta=n[5]['story'][0]['ta'].replace('18,503', '18,530')), lambda n: n[0].update(amounts=['5.19', '8.75', '10.99'])):
            d = json.loads(json.dumps(V.load()[0]))
            change(d['now'])
            self.assertTrue(V.check(d, quiet=True)[0])
        self.assertIn('5.19 lakh crore', self.app("return A.screen({s:'cm',i:0},'en')").split('</i>')[0])

    def test_the_coins_match_the_budget_page(self):
        for l in ('', 'ta/'):
            t = html.unescape((SITE / l / 'moneymap' / 'index.html').read_text())
            for r in V.load()[0]['rupee']['out']:
                self.assertIn(f'<b>₹{r["n"]}</b><span>{r["name"]["ta" if l else "en"]}</span>', t)

    def test_taken_back_money_matches_the_accounts(self):
        book = {w['id']: w for w in json.loads((SITE.parent / 'data' / 'release.json').read_text())['unspentWorks']['works']}
        self.assertEqual(V.load()[0]['works'][0]['id'], 'village-schools')  # the first question is about schools
        for w in V.load()[0]['works']:
            b = book[w['id']]
            self.assertEqual((w['given'], w['back'], w['page'], w['reason']), (round(b['given']), round(b['back']), b['page'], b['reasonKind']))

    def test_shared_messages_carry_the_warning(self):
        for l, r, t in self.own():
            for u in re.findall(r'https://wa\.me/\?text=([^"]+)', t):
                from urllib.parse import unquote
                self.assertIn('Made with AI' if l == 'en' else 'AI உதவியுடன் உருவானது', unquote(u), (l, r))

    def test_the_notice_claims_nothing_untrue(self):
        t = (SITE / 'read-first' / 'index.html').read_text()
        for bad in ('NGO', 'guarantee', 'cannot be sued', 'official website'):
            self.assertNotIn(bad, t)

    def test_no_one_is_named_as_at_fault(self):
        villages = V.load()[0]['villages']
        for l, r, t in self.own():
            for part in villages.get(r.rpartition('/')[2], {'parts': []})['parts']:
                t = t.replace(html.escape(part[0]), '').replace(part[0], '')  # a hamlet may be called Vijay Nagar
            self.assertNotRegex(t, r'\bVijay\b|\bStalin\b|(?i:\bscam|corrupt)', (l, r))  # whole words: Vijayapuram is a village


if __name__ == '__main__':
    unittest.main()
