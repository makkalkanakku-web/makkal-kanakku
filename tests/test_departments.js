// Renders the Departments tree for a fixture with a withheld pay figure. Run: node tests/test_departments.js
const fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert');
const src = fs.readFileSync(path.join(__dirname, '..', 'src', 'departments.js'), 'utf8');
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const db = {departments: {sources: [{id: 's', title: 'Budget book', url: 'https://example.gov.in/a.pdf'}], coverage: {}, nodes: [
  {id: 'd', name: 'Dept', kind: 'department', parent: null, status: 'unverified', children: ['tiny']},
  {id: 'tiny', name: 'Tiny office', kind: 'office', parent: 'd', status: 'unverified', children: [],
   values: {'object_head:301': {metric: 'object_head:301', unit: 'INR crore', period: '2023-24', source: 's', method: 'reported',
     suppressed: 'Withheld: fewer than 10 posts, so a per-post or salary figure could reveal one person\'s pay.'},
     posts: {metric: 'posts', value: 3, unit: 'posts', period: '2023-12-31', source: 's', method: 'reported'}},
   reconciliation: {suppressed: 'Pay comparison withheld: fewer than 10 stated posts.'}}]}};
const ctx = {db, esc, safeHref: u => u, headings: t => `<h1>${esc(t)}</h1>`, link: (a, b) => b, missing: () => 'missing',
  sourcelist: () => '', hbars: () => ''};
vm.createContext(ctx);
vm.runInContext(src + '\nthis.depTree=depTree;', ctx);
const html = ctx.depTree('d');
assert(html.includes('<b>Withheld</b>'), 'withheld label shown');
assert(html.includes('could reveal one person'), 'reason shown');
assert(html.includes('Pay comparison withheld'), 'reconciliation note shown');
assert(!/NaN|undefined/.test(html), 'no NaN or undefined in output');
console.log('departments render: passed');
