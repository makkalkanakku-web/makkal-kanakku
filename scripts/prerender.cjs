// Render app routes to HTML in node, without a browser. Used by scripts/sitegen.py for the multi-page site.
// Input: dist/index.html (single-file build) and a JSON list of routes on stdin. Output: JSON on stdout.
'use strict';
const fs = require('fs'), vm = require('vm'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, '..', 'dist', 'index.html'), 'utf8');
const data = html.match(/<script type="application\/json" id="release">([\s\S]*?)<\/script>/)[1];
const js = html.match(/<script>([\s\S]*)<\/script>\s*<\/body>/)[1];

const el = () => ({innerHTML: '', textContent: '', style: {}, dataset: {}, hidden: false,
  classList: {add() {}, remove() {}, toggle() {}}, setAttribute() {}, removeAttribute() {}, addEventListener() {},
  querySelector() { return null; }, querySelectorAll() { return []; }, focus() {}});
const strip = s => s.replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&#39;/g, "'").replace(/&quot;/g, '"')
  .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/\s+/g, ' ').trim();
const main = el();
main.querySelector = s => {
  const m = s === 'h1' && main.innerHTML.match(/<h1[^>]*>([\s\S]*?)<\/h1>/);
  return m ? {textContent: strip(m[1])} : null;
};
const subnav = el();
subnav.querySelector = () => el();
const document = {title: '', getElementById: id => id === 'release' ? {textContent: data} : id === 'subnav' ? subnav : null,
  querySelector: s => s === 'main' ? main : el(), querySelectorAll: () => [], addEventListener() {},
  documentElement: el(), body: el(), createElement: el};
const ctx = {document, location: {hash: '', pathname: '/', search: ''}, navigator: {language: 'en'},
  localStorage: {getItem: () => null, setItem() {}}, matchMedia: () => ({matches: false, addEventListener() {}}),
  scrollTo() {}, console, setTimeout, clearTimeout, URL, Intl, requestAnimationFrame: () => 0,
  getComputedStyle: () => ({}), addEventListener() {}, history: {replaceState() {}, pushState() {}}};
ctx.__FACES__ = process.env.SITE_FACES || '';
ctx.__SCENES__ = process.env.SITE_SCENES || '';
const lang = process.env.SITE_LANG || 'en';
if (lang !== 'en') { // links stay hash routes here; sitegen turns them into /<lang>/ paths
  ctx.__LANG__ = lang;
  ctx.__TR__ = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'i18n', lang + '.json'), 'utf8'));
}
ctx.window = ctx; ctx.self = ctx;
vm.createContext(ctx);
vm.runInContext(js, ctx, {filename: 'app.js'});

if (process.env.I18N_MISS) vm.runInContext('I18.miss={}', ctx);
const routes = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = Object.create(null);  // a page may be called __proto__ in a test
for (const r of routes) {
  ctx.location.hash = '#' + r;
  vm.runInContext('render()', ctx);
  const lead = main.innerHTML.match(/<p class="lead">([\s\S]*?)<\/p>/);
  out[r] = {title: document.title, h1: (main.querySelector('h1') || {}).textContent || '',
    description: lead ? strip(lead[1]) : '', html: main.innerHTML};
}
if (process.env.I18N_MISS) vm.runInContext(`for(const side of ['in','out'])for(let i=0;i<coinRows(side).length;i++)L(coinBox(side,i));for(const d of db.districts){L(placeCard(d.id));L(waterPlace(d.id))}
 for(const t of cmTopics())for(const s of [...t.say,...t.ask,t.src,...(t.also||[]).map(a=>a.src)])L('<p>'+esc(s)+'</p>');for(const s of ['To the Chief Minister of Tamil Nadu','What about my district?','Source','Copied. Now open the helpline and paste it.','Select the text and copy it.','Stop'])L('<p>'+s+'</p>');for(const a of PER().terms)for(const b of PER().terms)L(periodsBody(a.id,b.id));
 for(const [rows,card] of [[detFlags('exceptions'),flagCard],[schemes,scard],[sectors,sectorCard],[cases,caseCard],[db.officers,v=>memberCard(v,'officers')],[db.assembly,seatPanel]])for(const x of rows)L(card(x));for(const m of f.metrics)L('<table><tr><td><a>'+esc(m.label)+'</a></td><td>'+fmt(null)+'</td></tr></table>');for(const s of sourceRows){L(sourcelist([s]));L('<span class="cap">'+esc(s.area)+' · Government host</span><span class="cap">'+esc(s.area)+' · External host</span>');}L('<h2 id="coinHead">Where does every ₹100 come from?</h2>');
 for(const t of ['Night','Day','3 of 9 records','All 9 seats','1 seat','9 seats','1 minister','9 ministers','no member listed'])L('<p>'+t+'</p>')`, ctx);
const layout = fs.readFileSync(path.join(__dirname, '..', 'src', 'layout.html'), 'utf8');
ctx.__part = [layout.match(/(<a class="skip"[\s\S]*?<\/header>[\s\S]*?<\/nav><\/div>)\s*<main/)[1], layout.match(/(<footer>[\s\S]*?<\/footer>)/)[1]];
const parts = vm.runInContext('__part.map(L)', ctx);
if (process.env.SITE_CHROME) out.__chrome__ = {header: parts[0], footer: parts[1]};
if (process.env.I18N_MISS) fs.writeFileSync(process.env.I18N_MISS, JSON.stringify(vm.runInContext('I18.miss', ctx), null, 1));
process.stdout.write(JSON.stringify(out));
