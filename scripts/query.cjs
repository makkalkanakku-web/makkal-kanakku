#!/usr/bin/env node
/* Offline command-line access to the same deterministic agent as the dashboard. */
const fs = require('node:fs');
const path = require('node:path');
const {ledgerAnswer, ledgerAlerts} = require('../src/agent.js');
globalThis.ledgerAnswer = ledgerAnswer;
const {askLedger} = require('../src/ask.js');
try {
  const args = process.argv.slice(2);
  const db = JSON.parse(fs.readFileSync(path.join(__dirname, '../dist/data/release.json'), 'utf8'));
  let scope = {};
  const index = args.indexOf('--scope');
  if (index !== -1) {
    if (!args[index + 1]) throw new Error('--scope requires a JSON object');
    scope = JSON.parse(args[index + 1]);
    if (!scope || Array.isArray(scope) || typeof scope !== 'object') throw new Error('--scope requires a JSON object');
    args.splice(index, 2);
  }
  if (!args.length) throw new Error('Usage: node scripts/query.cjs --alerts | "question" [--scope JSON]');
  if (args.includes('--alerts') && (args.length !== 1 || index !== -1)) throw new Error('--alerts takes no other arguments');
  const result = args[0] === '--alerts' ? ledgerAlerts(db) : askLedger(db, args.join(' '), scope);
  process.stdout.write(JSON.stringify(result, null, 2) + '\n');
} catch (error) {
  process.stderr.write(error.message + '\n');
  process.exitCode = 1;
}
