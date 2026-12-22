#!/usr/bin/env node
/**
 * Automated verification for the Text X-Ray + UA-GEC Exercise + Atlas + Practice prototype.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const DIR = path.dirname(fileURLToPath(import.meta.url));
const E = require(path.join(DIR, 'engine.js'));

function readJson(rel) {
  return JSON.parse(fs.readFileSync(path.join(DIR, rel), 'utf8'));
}

const html = fs.readFileSync(path.join(DIR, 'index.html'), 'utf8');
const rules = readJson('data/xray-rules.v1.json');
const exercises = readJson('data/ua-gec-exercises.v1.json');
const forms = readJson('data/vesum-ulif-forms.v1.json');
const atlas = readJson('data/atlas-cards.v1.json');
const bundle = { rules, exercises, forms, atlas };

// 1. No linguistic dataset packed inside index.html; zero SUM-11 anywhere
assert.ok(html.length < 20000, `index.html unexpectedly large (${html.length} bytes)`);
for (const [name, content] of [
  ['index.html', html],
  ['xray-rules.v1.json', JSON.stringify(rules)],
  ['ua-gec-exercises.v1.json', JSON.stringify(exercises)],
  ['vesum-ulif-forms.v1.json', JSON.stringify(forms)],
  ['atlas-cards.v1.json', JSON.stringify(atlas)],
]) {
  assert.ok(!/сум-11|sum-11|sum11/i.test(content), `SUM-11 leaked in ${name}`);
}
// Retired folk/readings track references must never appear in exported Atlas cards
assert.ok(!/"folk\s*·|"readings\s*·/i.test(JSON.stringify(atlas)), 'retired folk/readings leaked in atlas-cards.v1.json');

// 2. Screen 1: Check my own text — calques, convergence, Heritage Shield, homograph refusal
const s1 = exercises.samples.find((s) => s.id === 'sample-office-calques');
const a1 = E.analyzeText(s1.text, bundle);
assert.equal(a1.findings.length, 9, `expected 9 calques on sample 1, got ${a1.findings.length}`);
assert.ok(a1.shieldHits.some((h) => h.lemma === 'надіятися'), 'missing Heritage Shield for надіятися');
assert.ok(a1.homographs.some((h) => h.key === 'замок' && h.variants.length === 2), 'homograph замок not refused');
assert.ok(a1.homographs.some((h) => h.key === 'дорога' && h.variants.length === 2), 'homograph дорога not refused');

let fixed = s1.text;
for (let step = 0; step < 20; step += 1) {
  const res = E.analyzeText(fixed, bundle);
  if (res.findings.length === 0) break;
  fixed = E.applyFix(fixed, res.findings[0]);
}
assert.equal(E.analyzeText(fixed, bundle).findings.length, 0, 'applyFix did not converge to 0 findings');

// Defect class: uninflected fallback replacement — every matched inflected form must
// produce an inflected grammatical fix (never an infinitive/nominative fallback).
const inflectedChecks = [
  ['Він прийняв участь у конкурсі.', 'Він взяв участь у конкурсі.'],
  ['Вони приймали участь у зустрічі.', 'Вони брали участь у зустрічі.'],
  ['Включила світло в кімнаті.', 'Увімкнула світло в кімнаті.'],
  ['Включає комп’ютер зранку.', 'Вмикає комп’ютер зранку.'],
  ['На міроприємствах було людно.', 'На заходах було людно.'],
  ['Вона відкрила двері гостям.', 'Вона відчинила двері гостям.'],
];
for (const [src, expected] of inflectedChecks) {
  const res = E.analyzeText(src, bundle);
  assert.equal(res.findings.length, 1, `expected 1 finding on: ${src}`);
  assert.equal(res.findings[0].canAutoFix, true, `expected mapped fix on: ${src}`);
  assert.equal(E.applyFix(src, res.findings[0]), expected, `wrong inflected fix for: ${src}`);
}
// And an unmapped form must never fall back to an uninflected lemma
const unmappedRule = { ...rules.calqueRules[0], defaultFixByForm: {} };
const unmappedRes = E.analyzeText('міроприємстві', { ...bundle, rules: { ...rules, calqueRules: [unmappedRule] } });
assert.equal(unmappedRes.findings[0].suggestedFix, null, 'unmapped form must not fall back to uninflected lemma');
assert.equal(unmappedRes.findings[0].canAutoFix, false);
assert.equal(E.applyFix('міроприємстві', unmappedRes.findings[0]), 'міроприємстві');

// Sample 2: Real UA-GEC text triggers the exact same shared calque rule
const s2 = exercises.samples.find((s) => s.id === 'sample-uagec-real');
const a2 = E.analyzeText(s2.text, bundle);
assert.ok(
  a2.findings.some((f) => f.ruleId === 'rule-vidkryvaty-dveri' && f.suggestedFix === 'Відчинити'),
  'real UA-GEC sample did not fire shared відкривати->відчинити rule',
);

// Sample 3: Clean Ukrainian (0 false positives, 5 Heritage Shield words protected)
const s3 = exercises.samples.find((s) => s.id === 'sample-clean-shield');
const a3 = E.analyzeText(s3.text, bundle);
assert.equal(a3.findings.length, 0, `expected 0 false positives on clean text, got ${a3.findings.length}`);
assert.equal(a3.shieldHits.length, 5, `expected 5 Heritage Shield hits, got ${a3.shieldHits.length}`);

// 3. Screen 2: All 6 real UA-GEC exercises grade through the same shared engine
assert.equal(exercises.exercises.length, 6, 'expected 6 UA-GEC exercises');
for (const ex of exercises.exercises) {
  assert.ok(ex.provenance && ex.provenance.docId && ex.provenance.sourceSha256, `missing provenance on ${ex.id}`);
  assert.ok(ex.targets.length >= 2, `too few targets on ${ex.id}`);
  for (let idx = 0; idx < ex.targets.length; idx += 1) {
    const t = ex.targets[idx];
    assert.equal(ex.sourceText.slice(t.start, t.end), t.errorText, `span mismatch on ${ex.id} target ${idx}`);
    // Primary fix passes
    const gOk = E.gradeExerciseAttempt(ex, idx, t.primaryFix, bundle);
    assert.equal(gOk.ok, true, `primary fix rejected on ${ex.id} target ${idx}`);
    // Unchanged error fails
    const gSame = E.gradeExerciseAttempt(ex, idx, t.errorText, bundle);
    assert.equal(gSame.ok, false, `unchanged error accepted on ${ex.id} target ${idx}`);
    assert.equal(gSame.status, 'unchanged');
  }
}

// Verify shared calque rule feedback inside exercise grading
const exOffice = exercises.exercises.find((x) => x.id === 'uagec-b1-office-1026');
const gAlt = E.gradeExerciseAttempt(exOffice, 0, 'у мої обов’язки', bundle);
assert.equal(gAlt.ok, true, 'valid alternative у мої обов’язки should pass');
const gBad = E.gradeExerciseAttempt(exOffice, 1, 'міроприємство', bundle);
assert.equal(gBad.ok, false);
assert.equal(gBad.status, 'calque_in_answer', 'shared calque rule should catch calque typed in exercise');

// 4. Screen 4: Fail-closed #6073 Practice Hub CustomSet + valid vowel indices
const cs = E.buildCustomSetPayload(
  {
    title: 'Тестова колода',
    origin: 'xray',
    atlasSlugs: ['відчиняти', 'ставлення', 'захід', 'неіснуюче-слово-xyz'],
    clozeContexts: [
      { lemma: 'відчиняти', slug: 'відчиняти', sentenceWithBlank: '___ двері.', answer: 'Відчинити' },
    ],
  },
  bundle,
);
assert.deepEqual(cs.lemma_keys, ['відчиняти', 'ставлення', 'захід'], 'unattested word leaked into CustomSet');
assert.ok(cs.heritage_items.length >= 2, 'expected heritage drills in CustomSet');
assert.ok(cs.stress_items.length >= 2, 'expected ULIF stress drills in CustomSet');
const VOWELS = 'аеєиіїоуюяАЕЄИІЇОУЮЯ';
for (const si of cs.stress_items) {
  const vowelCount = [...si.word].filter((c) => VOWELS.includes(c)).length;
  assert.ok(si.stressVowelIndex >= 0 && si.stressVowelIndex < vowelCount, `invalid vowel index for ${si.word}`);
}

console.log(
  `PASS verify_demo.mjs: rules=${rules.calqueRules.length}+${rules.heritageShield.length}shield, ` +
    `exercises=${exercises.exercises.length} (all UA-GEC verified), ` +
    `forms=${forms.formCount}, atlas_cards=${atlas.cardCount}, clean_fp=0, custom_set_ok=true`,
);
