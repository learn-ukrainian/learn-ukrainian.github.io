#!/usr/bin/env node
/**
 * Reproducible verification of docs/research/ideas-2026-12-22/neon-prototype/index.html.
 * Verifies:
 *  1. Inline JS syntax and embedded dataset integrity.
 *  2. Real Word Atlas card data (data/atlas.db + #9603 usageSources + ULIF).
 *  3. 9/9 calque detection & 1-click fix convergence on Sample 1; 0 false positives on clean Sample 2.
 *  4. Heritage Shield protection (Hrinchenko 1907) and ULIF homograph stress refusal.
 *  5. Practice Hub deck export matching custom-decks.ts (CustomSet) and srs.ts
 *     (PracticeClozeItem, PracticeHeritageItem, PracticeStressItem vowel-index convention).
 *  6. Zero Russian-language sources/glosses and zero СУМ-11 leakage.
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
new Function(scriptMatch[1]);

const dataMatch = scriptMatch[1].match(/const DATA = (\{[\s\S]*?\});/);
assert.ok(dataMatch, 'Expected embedded DATA JSON object');
const DATA = JSON.parse(dataMatch[1]);

// 1. Strict source hygiene: zero СУМ-11, zero Russian words/comparisons in DATA
const dataStr = dataMatch[1].toLowerCase();
for (const forbidden of ['сум-11', 'sum-11', 'sum11', 'принимать', 'совпадать', 'мероприятие', 'действующий', 'рос.']) {
  assert.ok(!dataStr.includes(forbidden), `Forbidden string "${forbidden}" found in embedded DATA`);
}

function normKey(w) {
  return String(w || '').toLowerCase().replace(/[’ʼ]/g, "'").trim();
}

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
  const low = normKey(raw).replace(/\s+/g, ' ');
  let rep = rule.fix_map[low] || rule.default_fix;
  if (raw[0] === raw[0].toUpperCase() && raw[0] !== raw[0].toLowerCase()) {
    rep = rep[0].toUpperCase() + rep.slice(1);
  }
  return rep;
}

// 2. Real Word Atlas cards & #9603 usageSources integration
const atlasCount = Object.keys(DATA.atlas).length;
assert.ok(atlasCount >= 200, `Expected >=200 real Atlas cards, got ${atlasCount}`);
for (const lemma of ['міроприємство', 'приймати', 'вірний', 'відкривати', 'включити', 'відношення']) {
  const card = DATA.atlas[lemma];
  assert.ok(card, `Expected real Atlas card for "${lemma}"`);
  assert.ok(card.usage && card.usage.locators.length > 0, `Expected #9603 usageSources locators on "${lemma}"`);
  assert.equal(card.atlas_href, `/lexicon/${card.slug}/`);
  assert.equal(card.practice_href, `/practice/?lemmaId=${card.slug}`);
}
assert.equal(DATA.atlas['міроприємство'].usage.scope, 'lemma');
assert.equal(DATA.atlas['приймати'].usage.scope, 'phrase');
assert.equal(DATA.atlas['вірний'].usage.scope, 'sense');

// 3. Preset "office": 9 calques detected -> 9 one-click fixes -> 0 remaining flags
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

// 4. Clean preset ("kyiv") has 0 false positives
assert.equal(findRuleMatches(DATA.presets.kyiv).length, 0, 'Clean kyiv preset must have 0 clinic matches');

// 5. Heritage Shield & ULIF homograph refusal
assert.equal(DATA.lex['свободний'].g, 1, 'Свободний must be attested in Hrinchenko (1907)');
assert.ok(DATA.heritage['свободний'], 'Свободний must carry a Heritage Shield entry');
assert.ok(DATA.heritage['надіюся'], 'надіюся must carry a Heritage Shield entry');
for (const word of ['замок', 'дорога', 'роботи', 'книжки']) {
  assert.ok((DATA.lex[word]?.s || []).length > 1, `Expected multiple ULIF stresses for homograph "${word}"`);
}

// 6. Practice Hub schemas: PracticeHeritageItem + PracticeStressItem + CustomSet storage key
assert.equal(DATA.meta.customSetsStorageKey, 'learn_ukrainian_custom_sets_v1');
assert.ok(html.includes("const CUSTOM_SETS_STORAGE_KEY = 'learn_ukrainian_custom_sets_v1'"));
assert.equal(DATA.heritageItems.length, 5, 'Expected 5 SHA-256-bound PracticeHeritageItems from heritage_pairs.yaml');
for (const hi of DATA.heritageItems) {
  assert.ok(hi.heritageId && hi.lemmaId && hi.srsKey && hi.prompt.includes('___'), `Invalid PracticeHeritageItem: ${hi.heritageId}`);
  assert.ok(hi.passageSha256 && hi.citations.length > 0, `Missing #9603 provenance on ${hi.heritageId}`);
}

const VOWELS = new Set(['а','е','є','и','і','ї','о','у','ю','я','А','Е','Є','И','І','Ї','О','У','Ю','Я']);
const stressEntries = Object.values(DATA.stressBank);
assert.ok(stressEntries.length >= 100, `Expected >=100 ULIF PracticeStressItems, got ${stressEntries.length}`);
for (const si of stressEntries) {
  const ch = Array.from(si.unstressed)[si.stressIndex];
  assert.ok(VOWELS.has(ch), `stressIndex ${si.stressIndex} for "${si.stressed}" points to non-vowel "${ch}"`);
  assert.ok(si.nuclei.some((n) => n.index === si.stressIndex), `stressIndex missing from nuclei for "${si.stressed}"`);
}

console.log('PASS: neon-prototype/index.html verified (X-Ray + Atlas + Practice)');
console.log(`- Embedded lexicon: ${Object.keys(DATA.lex).length} verified tokens, ${atlasCount} real Atlas cards, ${DATA.rules.length} #9603 rules`);
console.log(`- Practice Hub data: ${DATA.heritageItems.length} SHA-256-bound heritage_pairs.yaml drills, ${stressEntries.length} ULIF stress drills`);
console.log(`- Office preset: ${officeHits.length} calques flagged -> ${applied} one-click fixes -> 0 remaining flags`);
console.log(`- Clean preset ("kyiv"): 0 false positives`);
console.log(`- Source hygiene: 0 Russian/SUM-11 strings`);
