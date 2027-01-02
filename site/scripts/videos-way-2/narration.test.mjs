import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { URL } from 'node:url';
import { pickLanguage, timeEdition } from './timing.mjs';

const read = (file) => readFile(new URL(file, import.meta.url), 'utf8');
const json = async (file) => JSON.parse(await read(file));

async function load(language) {
  const film = await json('scenes/sofia.json');
  pickLanguage(film, language);
  return { film, script: await json(film.script), timing: await json(film.timing) };
}

test('the marks give every recorded line its place in both films, in order and with room to spare', async () => {
  const jobs = await json('voice/sophia-voices.json');
  const facts = await read('voice/facts.md');
  for (const lang of ['uk', 'en']) {
    const { film, script, timing } = await load(lang);
    const lines = timeEdition(film, script, timing);
    const job = jobs.find((j) => j.name.endsWith('-' + lang));
    assert.equal(job.voices.narrator, timing[lang].voice);
    // The program that lays the voice under the film pairs paragraphs and marks by number.
    // Kyiv is spelled for the ear in the English request only.
    const spoken = job.lines[0].text.replace('Keev.', 'Kyiv.').split('\n\n');
    assert.deepEqual(
      lines.map((l) => l[lang]),
      spoken,
    );
    for (const [i, row] of lines.entries()) {
      assert.ok(facts.includes([row.uk, row.en, row.page, row.source, row.mark].join(' | ')));
      const room = (lines[i + 1]?.start ?? film.duration) - row.end;
      assert.ok(room >= 0.8, lang + ' line ' + (i + 1) + ' leaves ' + room);
    }
    // Two silent seconds after the quotation, five with the search field after the question.
    const peak = lines.findIndex((l) => l.highPoint);
    assert.ok(lines[peak + 1].start - lines[peak].end >= 2);
    assert.ok(film.duration - lines.at(-1).end >= 5);
  }
});

test('one scene file speaks one language at a time and refuses an unknown one', async () => {
  const { film: uk } = await load('uk');
  const { film: en } = await load('en');
  assert.notEqual(uk.name, en.name);
  assert.deepEqual(uk.shots, en.shots);
  assert.equal(uk.labels.length, en.labels.length);
  for (const { text } of en.labels) assert.doesNotMatch(text, /[а-яіїєґ]/iu);
  for (const label of uk.labels) assert.ok(label.text && !('uk' in label) && !('en' in label));
  await assert.rejects(load('de'), /Unknown language/);
});

test('every drawing in the film has its row with a licence in SOURCES.md, and none is left over', async () => {
  const { film } = await load('uk');
  const used = new Set();
  const visit = (o) => {
    if (o.art) used.add(o.art);
    if (o.tool) visit(o.tool);
    o.layers?.forEach(visit);
  };
  film.shots.forEach(visit);
  const listed = [
    ...(await read('SOURCES.md')).matchAll(/^\| `([\w-]+\.svg)` \|.*\| ([^|]+) \|$/gm),
  ];
  assert.deepEqual(listed.map(([, file]) => file).sort(), [...used].sort());
  for (const [, file, licence] of listed) assert.match(licence, /CC BY|ODbL/, file);
  assert.deepEqual((await readdir(new URL('art/', import.meta.url))).sort(), [...used].sort());
});

test('moving an edit moves the picture, highlights, labels and score together without stretching speech', async () => {
  const { film, script, timing } = await load('uk');
  const before = globalThis.structuredClone(film);
  const base = timeEdition(before, script, globalThis.structuredClone(timing));
  for (const anchor of timing.picture.slice(1)) anchor[1] += 1;
  timing.uk.speech = timing.uk.speech.map(([a, b]) => [a + 1, b + 1]);
  const moved = timeEdition(film, script, timing);
  const ends = (f) => [
    f.duration,
    f.shots.at(-1).at,
    f.shots.at(-2).layers[0].pos[0][0],
    f.lights.ivan[0][0],
    f.labels.at(-1).start,
    f.score.at(-1)[0],
    f.changes.at(-1),
  ];
  const round = (row) => row.map((v) => v.toFixed(3));
  assert.deepEqual(round(ends(film)), round(ends(before).map((v) => v + 1)));
  const length = (l) => (l.end - l.start).toFixed(3);
  assert.deepEqual(moved.map(length), base.map(length));
});

test('reject reversed picture times, overlapping speech and pictures beyond the end', async () => {
  const check = async (edit) => {
    const { film, script, timing } = await load('uk');
    edit(timing, film);
    timeEdition(film, script, timing);
  };
  await check(() => {});
  await assert.rejects(
    check((t) => (t.picture[2][1] = t.picture[1][1])),
    /timeline/,
  );
  await assert.rejects(
    check((t) => t.uk.speech.pop()),
    /timeline/,
  );
  await assert.rejects(
    check((t) => (t.uk.speech[0][1] = t.uk.speech[1][0] + 0.1)),
    /speech/,
  );
  await assert.rejects(
    check((t) => (t.uk.speech[2][1] = t.uk.speech[2][0])),
    /speech/,
  );
  await assert.rejects(
    check((t, f) => (t.uk.speech.at(-1)[1] = f.duration + 1)),
    /speech/,
  );
  await assert.rejects(
    check((t, f) => f.changes.push(f.duration + 1)),
    /outside/,
  );
});
