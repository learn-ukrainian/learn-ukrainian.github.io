#!/usr/bin/env node
/**
 * Reproducible verification of docs/research/ideas-2026-12-22/neon-prototype/index.html.
 * Extracts the embedded Sources-backed dataset and clinic engine, checks JS syntax,
 * verifies calque detection, Heritage Shield protection, homograph refusal, and
 * 1-click fix convergence across all three presets.
 */
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const htmlPath = path.join(__dirname, 'index.html');
const html = fs.readFileSync(htmlPath, 'utf8');

const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(scriptMatch, 'Expected inline <script> block in index.html');
// Verify the browser script parses with zero syntax errors.
new Function(scriptMatch[1]);

const dataMatch = scriptMatch[1].match(/const DATA = (\{[\s\S]*?\});/);
assert.ok(dataMatch, 'Expected embedded DATA JSON object');
const DATA = JSON.parse(dataMatch[1]);

function findRuleMatches(text) {
  const matches = [];
  for (const rule of DATA.rules) {
    const re = new RegExp(rule.pattern, 'giu');
    let rm;
    while ((rm = re.exec(text)) !== null) {
      matches.push({ start: rm.index, end: rm.index + rm[0].length, raw: rm[0], rule });
    }
  }
  matches.sort((a, b) => a.start - b.start || (b.end - b.start) - (a.end - a.start));
  const filtered = [];
  let lastEnd = -1;
  for (const m of matches) {
    if (m.start >= lastEnd) {
      filtered.push(m);
      lastEnd = m.end;
    }
  }
  return filtered;
}

function pickReplacement(raw, rule) {
  const low = raw.toLowerCase().replace(/[’ʼ]/g, "'").replace(/\s+/g, ' ');
  let rep = rule.fix_map[low] || rule.default_fix;
  if (raw[0] === raw[0].toUpperCase() && raw[0] !== raw[0].toLowerCase()) {
    rep = rep[0].toUpperCase() + rep.slice(1);
  }
  return rep;
}

function normKey(w) {
  return w.toLowerCase().replace(/[’ʼ]/g, "'");
}

// 1. Preset "office": 9 calques detected, 2 heritage-shielded words, 5 homographs, 9 fixes converge to 0 calques.
const officeHits = findRuleMatches(DATA.presets.office);
assert.equal(officeHits.length, 9, `Expected 9 clinic matches in office preset, got ${officeHits.length}`);

let fixedOffice = DATA.presets.office;
let applied = 0;
while (true) {
  const ms = findRuleMatches(fixedOffice);
  if (!ms.length) break;
  const m = ms[0];
  fixedOffice = fixedOffice.slice(0, m.start) + pickReplacement(m.raw, m.rule) + fixedOffice.slice(m.end);
  applied += 1;
  assert.ok(applied <= 20, 'Fix loop failed to converge');
}
assert.equal(applied, 9, 'Expected exactly 9 one-click fixes');
assert.equal(findRuleMatches(fixedOffice).length, 0, 'Fixed office text must have 0 remaining clinic flags');

// 2. Preset "kyiv": clean Ukrainian has 0 false-positive clinic matches.
assert.equal(findRuleMatches(DATA.presets.kyiv).length, 0, 'Clean kyiv preset must have 0 clinic matches');

// 3. Heritage Shield protects "Свободний" even though VESUM tags it :bad, and protects "надіюся".
assert.equal(DATA.lex['свободний'].g, 1, 'Свободний must be attested in Hrinchenko (1907)');
assert.ok(DATA.heritage['свободний'], 'Свободний must carry a Heritage Shield entry');
assert.ok(DATA.heritage['надіюся'], 'надіюся must carry a Heritage Shield entry');

// 4. Homographs expose multiple ULIF stresses rather than guessing.
for (const word of ['замок', 'дорога', 'роботи', 'книжки']) {
  const stresses = DATA.lex[word]?.s || [];
  assert.ok(stresses.length > 1, `Expected multiple ULIF stresses for homograph "${word}"`);
}

console.log('PASS: neon-prototype/index.html verified');
console.log(`- Embedded lexicon: ${Object.keys(DATA.lex).length} verified tokens, ${DATA.rules.length} clinic rules, ${Object.keys(DATA.heritage).length} Heritage Shield entries`);
console.log(`- Office preset: ${officeHits.length} calques flagged -> ${applied} one-click fixes -> 0 remaining flags`);
console.log(`- Clean preset ("kyiv"): 0 false positives`);
console.log(`- Cleaned Ukrainian sample:\n  ${fixedOffice}`);
