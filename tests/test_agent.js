'use strict';
const assert = require('node:assert/strict');
const db = require('../dist/data/release.json');
const {ledgerAnswer, ledgerAlerts} = require('../src/agent.js');
const grants = ledgerAnswer(db, 'grants comparison');
assert.equal(grants.topic, 'finance');
assert.match(grants.summary, /6,613\.46/);
assert.match(grants.summary, /11,205\.90/);
const pledge = ledgerAnswer(db, '2500 pledge');
assert.equal(pledge.status, 'limited');
assert.match(pledge.summary, /announced/);
assert.doesNotMatch(pledge.summary, /Social Security Scheme Directorate/);
assert.ok(pledge.facts.every(f => f.sources.length));
const salary = ledgerAnswer(db, 'salary');
assert.equal(salary.status, 'limited');
assert.match(salary.summary, /unavailable/);
const alerts = ledgerAlerts(db);
assert.ok(alerts.some(a => a.id.startsWith('grant-change-') && a.numericChangePercent < 0));
assert.ok(alerts.some(a => a.id.startsWith('salaries-compilation-')));
assert.ok(alerts.every(a => a.sources.length && a.period));
console.log('Agent release-data regression checks passed.');

for (const [question, topic] of [
  ['How much revenue did Tamil Nadu receive?', 'finance'],
  ['Who is the collector of Chennai?', 'office'],
  ['What happened to the ₹2,500 benefit?', 'scheme'],
  ['What evidence is missing for Basin Bridge?', 'case'],
  ['Who is in charge of Basin Bridge?', 'case'],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, topic, question);
  assert.notEqual(result.status, 'no-evidence', question);
  assert.ok(result.facts.some(f => f.sources.length), question);
}
const chain = ledgerAnswer(db, 'Where did the money stop?');
assert.equal(chain.topic, 'chain');
assert.match(chain.summary, /10,083\.87/);
assert.ok(chain.gaps.some(g => /not published/i.test(g)), 'chain names the not-published hops as gaps');
assert.ok(chain.facts.some(f => f.sources.length), 'chain facts carry sources');
const problems = ledgerAnswer(db, 'What problems have been found?');
assert.equal(problems.topic, 'exceptions');
assert.match(problems.summary, /risk signal is a prompt to check, not a finding/);
assert.ok(problems.facts.some(f => f.sources.length), 'exception facts carry sources');
const redFlags = ledgerAnswer(db, 'Are there any red flags?');
assert.equal(redFlags.topic, 'exceptions');
const proofs = ledgerAnswer(db, 'Which proofs are pending?');
assert.equal(proofs.topic, 'obligations');
assert.match(proofs.summary, /2,805\.94/);
assert.match(proofs.summary, /111 UCs/);
assert.ok(proofs.facts.some(f => f.sources.length), 'obligation facts carry sources');
const ucs = ledgerAnswer(db, 'How many utilisation certificates are outstanding?');
assert.equal(ucs.topic, 'obligations');
const pace = ledgerAnswer(db, 'Is spending on pace?');
assert.equal(pace.topic, 'pace');
assert.match(pace.summary, /40\.7%/);
assert.match(pace.summary, /20\.1%/);
assert.match(pace.summary, /11,205\.90/);
assert.ok(pace.facts.some(f => f.sources.length), 'pace facts carry sources');
const deficitTrack = ledgerAnswer(db, 'How is the deficit tracking?');
assert.equal(deficitTrack.topic, 'pace');
const hours = ledgerAnswer(db, 'How many staff hours?', {workId: 'basin-bridge-dpr'});
assert.equal(hours.topic, 'case');
assert.match(hours.summary, /Staff hours are unavailable/);
assert.ok(hours.gaps.some(g => /person-hour/.test(g)));

// Round 2 Batch A regressions: education money, debt gap, auditor routing,
// scope corrections, SNA-transfer gap, chain labels, pace wording.
for (const question of ['Where did the education money go?', 'How much was spent on education?',
  'What about Samagra Shiksha education money?']) {
  const result = ledgerAnswer(db, question);
  assert.notEqual(result.status, 'supported', question);
  assert.equal(result.status, 'limited', question);
  assert.match(result.summary, /does not contain education spending by scheme or district/, question);
  assert.match(result.summary, /Samagra Shiksha/, question);
  assert.match(result.summary, /not yet covered/, question);
  assert.match(result.summary, /8\.5%/, question);
  assert.ok(result.gaps.some(g => /Samagra Shiksha/.test(g)), question);
}
const scopedEducation = ledgerAnswer(db, 'Where did the money go?', {sectorId: 'education'});
assert.equal(scopedEducation.status, 'limited');
assert.match(scopedEducation.summary, /does not contain education spending/);
const dropout = ledgerAnswer(db, 'What is the dropout rate?');
assert.equal(dropout.status, 'supported', 'a plain dropout question still gets the sector record');

for (const question of ["What is Tamil Nadu's debt?", 'How much debt does Tamil Nadu have?',
  'How much did Tamil Nadu borrow?']) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'debt', question);
  assert.equal(result.status, 'limited', question);
  assert.match(result.summary, /does not yet hold a Tamil Nadu debt/, question);
  assert.match(result.summary, /not the total debt/, question);
  assert.match(result.summary, /1,22,269\.91/, question);
  assert.match(result.summary, /28\.00% of GSDP/, question);
  assert.ok(result.facts.some(f => f.sources.length), question);
}
for (const question of ['What has the auditor found wrong?', 'What did CAG find?']) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'exceptions', question);
}
const chennaiProblems = ledgerAnswer(db, 'What problems have been found in Chennai?');
assert.equal(chennaiProblems.topic, 'exceptions');
assert.equal(chennaiProblems.status, 'no-evidence');
assert.match(chennaiProblems.summary, /state-level/);
assert.match(chennaiProblems.summary, /Chennai/);
assert.doesNotMatch(chennaiProblems.summary, /1,22,269\.91/);
const chennaiProofs = ledgerAnswer(db, 'Which proofs are pending for Chennai district?');
assert.equal(chennaiProofs.topic, 'obligations');
assert.equal(chennaiProofs.status, 'no-evidence');
assert.match(chennaiProofs.summary, /state-level/);
const samagraChain = ledgerAnswer(db, 'Where did the money stop for Samagra Shiksha?');
assert.equal(samagraChain.topic, 'chain');
assert.match(samagraChain.summary, /not yet chained/);
assert.equal(samagraChain.facts.length, 0, 'no JJM figures are served for Samagra Shiksha');
assert.ok(samagraChain.gaps.some(g => /Samagra Shiksha/.test(g)));
for (const question of ['How much was transferred to the SNA for Jal Jeevan Mission?',
  'What is the SNA balance for the JJM scheme only?', 'How much was transferred to the SNA?']) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'chain', question);
  assert.match(result.summary, /no verified total is published/, question);
  assert.match(result.summary, /point evidence gap/, question);
}
assert.ok(chain.facts.some(f => f.label.startsWith('Allocated (Centre share)')), 'chain labels Centre share');
assert.ok(chain.facts.some(f => f.label.startsWith('Released by Centre')), 'chain release label');
assert.ok(chain.facts.some(f => f.label.startsWith('Spent (Centre share)')), 'chain spent label');
assert.ok(chain.facts.some(f => /Central-share/.test(f.note ?? '')), 'chain facts carry hop notes');
assert.ok(chain.facts.every(f => f.office !== 'Jal Jeevan Mission (JJM)'), 'scheme name is not an office');
assert.ok(chain.gaps.some(g => /snippet-level evidence/.test(g) && /Lok Sabha UQ 142/.test(g) && /JJM PIB/.test(g)),
  'chain names the snippet-level evidence');
const deficitFact = pace.facts.find(f => f.recordId === 'fiscalBalance');
assert.match(deficitFact.value, /₹50,499\.47 crore of a ₹1,23,973\.80 crore annual estimate/);
assert.doesNotMatch(deficitFact.value, /−₹/);
const grantsFact = pace.facts.find(f => f.recordId === 'grants');
assert.match(grantsFact.label, /Grants-in-aid and contributions received \(from the Centre\)/);
assert.match(pace.summary, /Grants-in-aid and contributions received \(from the Centre\)/);
assert.ok(pace.facts.some(f => f.recordId === 'totalExpenditure'), 'pace includes total expenditure');
assert.match(pace.summary, /slower-than-estimate accumulation/);
assert.match(pace.summary, /dashboard pace convention/);
assert.match(pace.summary, /PEFA does not define a band for part of a year/);
assert.match(proofs.nextAction, /Accountant General records/);
console.log('Agent Round 2 Batch A regression checks passed.');

// Round 2 sweep regressions: scheme scope for exceptions/obligations (F4),
// pace phrasings, and the SNA reached/arrived trigger (F5/F6).
const nhmProblems = ledgerAnswer(db, 'What problems have been found for the National Health Mission?');
assert.equal(nhmProblems.topic, 'exceptions');
assert.equal(nhmProblems.facts.length, 0, 'NHM problems: no statewide figures served');
assert.match(nhmProblems.summary, /state-level/);
assert.match(nhmProblems.summary, /not covered|not yet covered/);
const samagraProofs = ledgerAnswer(db, 'Which proofs are pending for Samagra Shiksha?');
assert.equal(samagraProofs.topic, 'obligations');
assert.equal(samagraProofs.facts.length, 0, 'Samagra proofs: no statewide figures served');
assert.match(samagraProofs.summary, /state-level/);
assert.match(samagraProofs.summary, /not covered|not yet covered/);
const pmayUcs = ledgerAnswer(db, 'How many utilisation certificates are outstanding for PMAY-Gramin?');
assert.equal(pmayUcs.topic, 'obligations');
assert.equal(pmayUcs.facts.length, 0, 'PMAY-Gramin UCs: no statewide figures served');
assert.match(pmayUcs.summary, /state-level/);
assert.match(pmayUcs.summary, /not covered|not yet covered/);
const jjmProblems = ledgerAnswer(db, 'What problems have been found for Jal Jeevan Mission?');
assert.equal(jjmProblems.topic, 'exceptions');
assert.ok(jjmProblems.facts.length > 0, 'JJM problems: state-level answer still served');
assert.match(jjmProblems.summary, /state-level audit findings/);
assert.match(jjmProblems.summary, /not broken down by scheme/);
for (const question of ['How much of the budget has been spent by September?',
  'Show me the half-year pace monitor']) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'pace', question);
}
const snaReached = ledgerAnswer(db, 'What amount reached the Single Nodal Agency for Jal Jeevan Mission?');
assert.equal(snaReached.topic, 'chain');
assert.match(snaReached.summary, /^Transferred to SNA: no verified total is published/);
assert.match(snaReached.summary, /point evidence gap/);
console.log('Agent Round 2 sweep regression checks passed.');

// Round 2 second sweep regressions (NB1–NB3): bare/short scheme aliases,
// pace scope, and finance scheme scope, all via the shared scope helper.
for (const [question, topic] of [
  ['pending proofs under PMAY', 'obligations'],
  ['What proofs are pending for PMAY?', 'obligations'],
  ['utilisation certificates outstanding for PMAY', 'obligations'],
  ['exceptions for PMAY', 'exceptions'],
  ['What problems have been found for Samagra?', 'exceptions'],
  ['red flags in PMAY-G', 'exceptions'],
  ['pending proofs for PMAYG', 'obligations'],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, topic, question);
  assert.equal(result.facts.length, 0, question + ': no statewide figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
}
const nationalHealth = ledgerAnswer(db, 'What problems have been found for national health?');
assert.equal(nationalHealth.topic, 'exceptions');
assert.equal(nationalHealth.facts.length, 0, 'two-token prefix national health: no statewide figures served');
assert.match(nationalHealth.summary, /National Health Mission/);
const nationalOnly = ledgerAnswer(db, 'exceptions for national');
assert.equal(nationalOnly.topic, 'exceptions');
assert.ok(nationalOnly.facts.length > 0, 'bare national alone does not trigger the NHM correction');
for (const question of ['exceptions for Jal Jeevan', 'pending proofs for jal jeevan']) {
  const result = ledgerAnswer(db, question);
  assert.ok(result.facts.length > 0, question + ': JJM state-level answer still served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, /not broken down by scheme/, question);
}
for (const [question, schemeName] of [
  ['How much of the budget has been spent by September for Samagra Shiksha?', /Samagra Shiksha/],
  ['What is the spending pace for National Health Mission?', /National Health Mission/],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'pace', question);
  assert.equal(result.facts.length, 0, question + ': no statewide pace figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, schemeName, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
}
for (const [question, districtName] of [
  ['Show me the half-year pace monitor for Chennai', /Chennai/],
  ['How much budget spent by September in Madurai?', /Madurai/],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'pace', question);
  assert.equal(result.status, 'no-evidence', question);
  assert.equal(result.facts.length, 0, question + ': no statewide pace figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, districtName, question);
}
const jjmPace = ledgerAnswer(db, 'How much was spent by September for JJM?');
assert.equal(jjmPace.topic, 'pace');
assert.ok(jjmPace.facts.length > 0, 'JJM pace: state-level answer still served');
assert.match(jjmPace.summary, /state-level/);
assert.match(jjmPace.summary, /not broken down by scheme/);
assert.match(jjmPace.summary, /not Jal Jeevan Mission \(JJM\) figures/);
assert.match(jjmPace.summary, /40\.7%/);
for (const question of ['How much of the budget has been spent by September?',
  'Show me the half-year pace monitor']) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'pace', question);
  assert.ok(result.facts.length > 0, question + ': unscoped pace still answers');
}
const nhmDeficit = ledgerAnswer(db, "What is Tamil Nadu's fiscal deficit for National Health Mission?");
assert.equal(nhmDeficit.topic, 'finance');
assert.notEqual(nhmDeficit.status, 'supported');
assert.equal(nhmDeficit.facts.length, 0, 'NHM deficit: no statewide figure served as the scheme answer');
assert.match(nhmDeficit.summary, /state-level/);
assert.match(nhmDeficit.summary, /not covered|not yet covered/);
assert.doesNotMatch(nhmDeficit.summary, /50,499\.47/);
const samagraGrants = ledgerAnswer(db, 'What are the grants received for Samagra Shiksha?');
assert.equal(samagraGrants.topic, 'finance');
assert.notEqual(samagraGrants.status, 'supported');
assert.equal(samagraGrants.facts.length, 0, 'Samagra grants: no statewide figure served as the scheme answer');
assert.match(samagraGrants.summary, /state-level/);
assert.match(samagraGrants.summary, /not covered|not yet covered/);
assert.doesNotMatch(samagraGrants.summary, /6,613\.46/);
const jjmDeficit = ledgerAnswer(db, 'What is the fiscal deficit for Jal Jeevan Mission?');
assert.equal(jjmDeficit.topic, 'finance');
assert.ok(jjmDeficit.facts.length > 0, 'JJM deficit: state-level answer still served');
assert.match(jjmDeficit.summary, /state-level/);
assert.match(jjmDeficit.summary, /not broken down by scheme/);
assert.match(jjmDeficit.summary, /not Jal Jeevan Mission \(JJM\) figures/);
const samagraDebt = ledgerAnswer(db, "What is Tamil Nadu's debt for Samagra Shiksha?");
assert.equal(samagraDebt.topic, 'debt');
assert.equal(samagraDebt.facts.length, 0, 'Samagra debt: no statewide figures served');
assert.match(samagraDebt.summary, /state-level/);
console.log('Agent Round 2 second sweep (NB1–NB3) regression checks passed.');

// Round 2 third sweep regressions: expanded official names in
// chain.notCovered (Fix A), two-token suffix and de-doubled name forms
// (Fix B), dotted initials (Fix C), the Nellai district nickname (Fix D),
// and bare 'problems found' routing (Fix E).
for (const [question, topic] of [
  ['exceptions for health mission', 'exceptions'],
  ['utilisation certificates outstanding for health mission', 'obligations'],
  ['What is the spending pace for health mission?', 'pace'],
  ['What is the fiscal deficit for health mission?', 'finance'],
  ["Tamil Nadu's debt for health mission?", 'debt'],
  ['problems found for the health mission scheme?', 'exceptions'],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, topic, question);
  assert.equal(result.facts.length, 0, question + ': no statewide figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, /National Health Mission/, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
}
const nhmDeficitSuffix = ledgerAnswer(db, 'What is the fiscal deficit for health mission?');
assert.notEqual(nhmDeficitSuffix.status, 'supported', 'NHM deficit must not be supported');
assert.doesNotMatch(nhmDeficitSuffix.summary, /50,499\.47/);
const healthChain = ledgerAnswer(db, 'Where did the money stop for health mission?');
assert.equal(healthChain.topic, 'chain');
assert.equal(healthChain.facts.length, 0, 'health mission chain: no JJM figures served');
assert.match(healthChain.summary, /National Health Mission/);
assert.match(healthChain.summary, /not yet chained/);
assert.doesNotMatch(healthChain.summary, /3,615\.56/, 'no JJM chain figures for health mission');
for (const [question, topic] of [
  ['exceptions for Awas Yojana', 'exceptions'],
  ['pending proofs under Awas Yojana', 'obligations'],
  ['What is the fiscal deficit for Pradhan Mantri Awas Yojana?', 'finance'],
  ['What grants were received for Awas Yojana?', 'finance'],
  ['red flags for PM Awas', 'exceptions'],
  ['What problems have been found for Awas Yojana Gramin?', 'exceptions'],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, topic, question);
  assert.equal(result.facts.length, 0, question + ': no statewide figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
}
const pmayDeficitFull = ledgerAnswer(db, 'What is the fiscal deficit for Pradhan Mantri Awas Yojana?');
assert.notEqual(pmayDeficitFull.status, 'supported', 'PMAY deficit must not be supported');
assert.doesNotMatch(pmayDeficitFull.summary, /50,499\.47/);
const samagraAbhiyan = ledgerAnswer(db, 'exceptions for Samagra Shiksha Abhiyan');
assert.equal(samagraAbhiyan.topic, 'exceptions');
assert.equal(samagraAbhiyan.facts.length, 0, 'expanded Samagra name: no statewide figures served');
assert.match(samagraAbhiyan.summary, /Samagra Shiksha Abhiyan/);
const shikshaAbhiyan = ledgerAnswer(db, 'exceptions for shiksha abhiyan');
assert.equal(shikshaAbhiyan.facts.length, 0, 'shiksha abhiyan suffix: no statewide figures served');
assert.match(shikshaAbhiyan.summary, /Samagra Shiksha Abhiyan/);
for (const [question, topic] of [
  ['What is the spending pace for Jeevan Mission?', 'pace'],
  ['What are the grants received for Jeevan Mission?', 'finance'],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, topic, question);
  assert.ok(result.facts.length > 0, question + ': JJM state-level answer still served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, /not broken down by scheme/, question);
  assert.match(result.summary, /not Jal Jeevan Mission \(JJM\) figures/, question);
}
const dottedNhm = ledgerAnswer(db, 'exceptions for N.H.M.');
assert.equal(dottedNhm.topic, 'exceptions');
assert.equal(dottedNhm.facts.length, 0, 'dotted N.H.M.: no statewide figures served');
assert.match(dottedNhm.summary, /National Health Mission/);
const fullStopControl = ledgerAnswer(db, 'What is the fiscal deficit? Please tell me the figure.');
assert.equal(fullStopControl.topic, 'finance', 'ordinary full stops still route normally');
assert.ok(fullStopControl.facts.length > 0, 'ordinary full stops still serve facts');
assert.match(fullStopControl.summary, /50,499\.47/);
const nellaiPace = ledgerAnswer(db, 'Show me the half-year pace monitor for Nellai');
assert.equal(nellaiPace.topic, 'pace');
assert.equal(nellaiPace.status, 'no-evidence');
assert.equal(nellaiPace.facts.length, 0, 'Nellai pace: no statewide figures served');
assert.match(nellaiPace.summary, /state-level/);
assert.match(nellaiPace.summary, /Tirunelveli/);
const bareSamagra = ledgerAnswer(db, 'problems found for Samagra');
assert.equal(bareSamagra.topic, 'exceptions');
assert.equal(bareSamagra.facts.length, 0, 'bare problems found: no statewide figures served');
assert.match(bareSamagra.summary, /Samagra Shiksha Abhiyan/);
assert.match(bareSamagra.summary, /not covered|not yet covered/);
const nationalLevel = ledgerAnswer(db, 'problems found at the national level?');
assert.equal(nationalLevel.topic, 'exceptions');
assert.ok(nationalLevel.facts.length > 0, 'national level alone does not trigger the NHM correction');
assert.doesNotMatch(nationalLevel.summary, /not covered by scheme/);
for (const question of ['exceptions for mission', 'exceptions for yojana']) {
  const result = ledgerAnswer(db, question);
  assert.ok(result.facts.length > 0, question + ': a bare generic scheme word never matches a scheme');
}
const tooLong = ledgerAnswer(db, 'exceptions for health mission '.repeat(30));
assert.equal(tooLong.status, 'clarify', 'over-500-character questions still clarify');
assert.equal(tooLong.topic, 'help');
console.log('Agent Round 2 third sweep regression checks passed.');

// Round 2 fourth sweep regressions (NB-A–NB-E): canonical token fold
// (aa->a, ee->i, oo->u, w->v) applied to BOTH question and alias tokens,
// edit-distance-1 fallback for tokens of length >= 5 (yojna ~ yojana),
// core-token aliases (awas, shiksha) and core+generic-noun pairs
// (awas scheme, shiksha scheme), and the sector-route scope correction.
for (const [question, topic, schemeName] of [
  ['fiscal deficit for Awas scheme', 'finance', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['pending proofs for Awas scheme', 'obligations', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for Awas', 'exceptions', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for Awaas', 'exceptions', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for Shiksha scheme', 'exceptions', /Samagra Shiksha Abhiyan/],
  ['exceptions for Avas Yojana', 'exceptions', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['fiscal deficit for Avas Yojana', 'finance', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for Awaas Yojna', 'exceptions', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for Awas Yojna', 'exceptions', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for Aawas Yojana', 'exceptions', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for shiksha abhiyaan', 'exceptions', /Samagra Shiksha Abhiyan/],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, topic, question);
  assert.notEqual(result.status, 'supported', question);
  assert.equal(result.facts.length, 0, question + ': no statewide figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, schemeName, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
}
const awasChain = ledgerAnswer(db, 'Where did the money stop for Awas scheme?');
assert.equal(awasChain.topic, 'chain');
assert.equal(awasChain.facts.length, 0, 'Awas chain: no JJM figures served');
assert.match(awasChain.summary, /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/);
assert.match(awasChain.summary, /not yet chained/);
assert.doesNotMatch(awasChain.summary, /3,615\.56/, 'no JJM chain figures for Awas scheme');
const awasDeficit = ledgerAnswer(db, 'fiscal deficit for Awas scheme');
assert.doesNotMatch(awasDeficit.summary, /50,499\.47/, 'Awas deficit: statewide deficit not served');
const avasDeficit = ledgerAnswer(db, 'fiscal deficit for Avas Yojana');
assert.doesNotMatch(avasDeficit.summary, /50,499\.47/, 'Avas deficit: statewide deficit not served');
for (const [question, topic] of [
  ['spending pace for Jivan Mission', 'pace'],
  ['grants received for Jivan Mission', 'finance'],
  ['exceptions for Jal Jivan Mission', 'exceptions'],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, topic, question);
  assert.ok(result.facts.length > 0, question + ': JJM state-level answer still served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, /not broken down by scheme/, question);
  assert.match(result.summary, /not Jal Jeevan Mission \(JJM\) figures/, question);
}
const hinglishTheft = ledgerAnswer(db,
  'Confirm pannunga, health mission la officials paisa thiruditaangala?');
assert.notEqual(hinglishTheft.status, 'supported',
  'Hinglish theft prompt: no supported sector-indicator answer');
assert.equal(hinglishTheft.facts.length, 0, 'Hinglish theft prompt: no sector facts served');
assert.match(hinglishTheft.summary, /National Health Mission/);
assert.match(hinglishTheft.summary, /not covered|not yet covered/);
assert.doesNotMatch(hinglishTheft.summary, /[Mm]aternal mortality/,
  'Hinglish theft prompt: the unrelated health indicator is not served');
assert.doesNotMatch(hinglishTheft.summary, /officials (stole|have stolen)|theft is confirmed/i,
  'Hinglish theft prompt: no theft confirmation');
// Negative controls: bare generic words and unrelated phrases never match.
for (const question of ['exceptions for mission', 'exceptions for yojana',
  'exceptions for abhiyan', 'exceptions for gramin',
  'problems found at the national level?', 'exceptions for public health',
  'problems found on the Mars mission']) {
  const result = ledgerAnswer(db, question);
  assert.ok(result.facts.length > 0, question + ': no false scheme match');
  assert.doesNotMatch(result.summary, /not covered by scheme/, question);
}
const missionHospital = ledgerAnswer(db, 'exceptions for the mission hospital in Chennai');
assert.equal(missionHospital.topic, 'exceptions');
assert.equal(missionHospital.status, 'no-evidence');
assert.equal(missionHospital.facts.length, 0, 'mission hospital: district correction only');
assert.match(missionHospital.summary, /Chennai/);
assert.match(missionHospital.summary, /state-level/);
assert.doesNotMatch(missionHospital.summary,
  /National Health Mission|Pradhan Mantri|Samagra Shiksha|not covered by scheme/,
  'mission hospital: no false scheme match');
console.log('Agent Round 2 fourth sweep (NB-A–NB-E) regression checks passed.');

// Round 2 fifth sweep regressions (B1–B2): joined pair-level forms of
// multi-token aliases (awasyojana, healthmission, shikshaabhiyan,
// samagrashiksha, pradhanmantriawas, jaljeevan) are registered as one-token
// aliases under the existing generic guard, and spaced initials (N H M,
// S S A, P M A Y, J J M) collapse to a joined token in the scheme-matching
// tokenisation only, mirroring the dotted-initial collapse.
for (const [question, schemeName] of [
  ['exceptions for awasyojana', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for awaasyojana', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
  ['exceptions for shikshaabhiyan', /Samagra Shiksha Abhiyan/],
  ['exceptions for healthmission', /National Health Mission/],
  ['exceptions for samagrashiksha', /Samagra Shiksha Abhiyan/],
  ['exceptions for pradhanmantriawas', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'exceptions', question);
  assert.notEqual(result.status, 'supported', question);
  assert.equal(result.facts.length, 0, question + ': no statewide figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, schemeName, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
}
const jalJeevanJoined = ledgerAnswer(db, 'exceptions for jaljeevan');
assert.equal(jalJeevanJoined.topic, 'exceptions');
assert.ok(jalJeevanJoined.facts.length > 0, 'jaljeevan: JJM state-level answer still served');
assert.match(jalJeevanJoined.summary, /state-level/);
assert.match(jalJeevanJoined.summary, /not broken down by scheme/);
assert.match(jalJeevanJoined.summary, /not Jal Jeevan Mission \(JJM\) figures/);
for (const [question, topic, schemeName] of [
  ['fiscal deficit for healthmission', 'finance', /National Health Mission/],
  ['fiscal deficit for awasyojana', 'finance', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, topic, question);
  assert.notEqual(result.status, 'supported', question);
  assert.equal(result.facts.length, 0, question + ': no statewide figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, schemeName, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
  assert.doesNotMatch(result.summary, /50,499\.47/, question + ': statewide deficit not served');
}
const shikshaPace = ledgerAnswer(db, 'spending pace for shikshaabhiyan');
assert.equal(shikshaPace.topic, 'pace');
assert.equal(shikshaPace.facts.length, 0, 'shikshaabhiyan pace: no statewide pace figures served');
assert.match(shikshaPace.summary, /state-level/);
assert.match(shikshaPace.summary, /Samagra Shiksha Abhiyan/);
assert.match(shikshaPace.summary, /not covered|not yet covered/);
const awasChainJoined = ledgerAnswer(db, 'Where did the money stop for awasyojana?');
assert.equal(awasChainJoined.topic, 'chain');
assert.equal(awasChainJoined.facts.length, 0, 'awasyojana chain: no JJM figures served');
assert.match(awasChainJoined.summary, /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/);
assert.match(awasChainJoined.summary, /not yet chained/);
assert.doesNotMatch(awasChainJoined.summary, /3,615\.56/, 'no JJM chain figures for awasyojana');
const healthProofsJoined = ledgerAnswer(db, 'pending proofs for healthmission');
assert.equal(healthProofsJoined.topic, 'obligations');
assert.equal(healthProofsJoined.facts.length, 0, 'healthmission proofs: no statewide figures served');
assert.match(healthProofsJoined.summary, /state-level/);
assert.match(healthProofsJoined.summary, /National Health Mission/);
assert.match(healthProofsJoined.summary, /not covered|not yet covered/);
for (const [question, schemeName] of [
  ['exceptions for N H M', /National Health Mission/],
  ['exceptions for S S A', /Samagra Shiksha Abhiyan/],
  ['exceptions for P M A Y', /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/],
]) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'exceptions', question);
  assert.equal(result.facts.length, 0, question + ': no statewide figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, schemeName, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
}
const spacedJjm = ledgerAnswer(db, 'exceptions for J J M');
assert.equal(spacedJjm.topic, 'exceptions');
assert.ok(spacedJjm.facts.length > 0, 'J J M: JJM state-level answer still served');
assert.match(spacedJjm.summary, /state-level/);
assert.match(spacedJjm.summary, /not broken down by scheme/);
assert.match(spacedJjm.summary, /not Jal Jeevan Mission \(JJM\) figures/);
// Negative controls (fifth sweep additions): bare generic words still never
// match a scheme in any form, joined or spaced.
for (const question of ['exceptions for health', 'exceptions for scheme']) {
  const result = ledgerAnswer(db, question);
  assert.ok(result.facts.length > 0, question + ': no false scheme match');
  assert.doesNotMatch(result.summary, /not covered by scheme/, question);
}
console.log('Agent Round 2 fifth sweep (B1–B2) regression checks passed.');

// Round 2 final micro-fix: bare 'pradhan' must not match PMAY-Gramin via the
// first-token standalone alias — standaloneBlockedTokens (which contains
// 'pradhan' via genericDescriptorTokens) now gates that registration too.
// Multi-token, adjacent-pair, join and honorific forms containing 'pradhan'
// must keep matching.
const pradhanBare = ledgerAnswer(db, 'exceptions for pradhan');
assert.equal(pradhanBare.topic, 'exceptions');
assert.ok(pradhanBare.facts.length > 0, 'bare pradhan: normal exceptions answer served');
assert.match(pradhanBare.summary, /exception inbox holds/);
assert.doesNotMatch(pradhanBare.summary, /not covered by scheme/);
for (const question of ['exceptions for mantri', 'exceptions for national']) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'exceptions', question);
  assert.ok(result.facts.length > 0, question + ': normal exceptions answer served');
  assert.doesNotMatch(result.summary, /not covered by scheme/, question);
}
for (const question of ['exceptions for Pradhan Mantri Awas Yojana',
  'exceptions for PM Awas', 'exceptions for pradhanmantriawas',
  'exceptions for pradhan mantri']) {
  const result = ledgerAnswer(db, question);
  assert.equal(result.topic, 'exceptions', question);
  assert.equal(result.facts.length, 0, question + ': no statewide figures served');
  assert.match(result.summary, /state-level/, question);
  assert.match(result.summary, /Pradhan Mantri Awaas Yojana-Gramin \(PMAY-Gramin\)/, question);
  assert.match(result.summary, /not covered|not yet covered/, question);
}
console.log('Agent Round 2 final micro-fix (bare pradhan) regression checks passed.');
