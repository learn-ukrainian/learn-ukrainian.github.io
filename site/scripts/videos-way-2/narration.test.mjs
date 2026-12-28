import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { URL } from 'node:url';
import { timeEdition } from './timing.mjs';

const read = (file) => readFile(new URL(file, import.meta.url), 'utf8');
const json = async (file) => JSON.parse(await read(file));

async function edition(lang) {
  const film = await json('scenes/sofia.json');
  if (lang === 'en') Object.assign(film, await json('scenes/sofia-en.json'));
  const timing = await json(film.timing);
  const lines = timeEdition(film, await json(film.script), timing);
  return { film, lines, take: timing[lang] };
}

test('each take follows the supported sentences in order and leaves the captions silent', async () => {
  const jobs = await json('voice/sophia-voices.json');
  const facts = await read('voice/facts.md');
  for (const lang of ['uk', 'en']) {
    const { film, lines, take } = await edition(lang);
    const requests = jobs.filter((job) => job.name.endsWith('-' + lang));
    assert.ok(requests.some((job) => job.voices.narrator === take.voice));
    const text = lines.map((l) => l[lang]).join('\n\n');
    // Keep the original phonetic cue and the one documented difference in Charon's reading.
    const expected =
      lang === 'en' ? text.replace('Kyiv.', 'Keev.').replace('as he fled', 'while fleeing') : text;
    for (const job of requests) {
      assert.equal(job.name, 'sophia3-' + job.voices.narrator.toLowerCase() + '-' + lang);
      assert.deepEqual(
        job.lines.map((l) => l.text),
        [expected],
      );
    }
    for (const [i, row] of lines.entries()) {
      assert.ok(row.page && row.mark && row.source);
      assert.ok(facts.includes([row.uk, row.en, row.page, row.source, row.mark].join(' | ')));
      const [from, to, start] = take.speech[i];
      assert.equal(row.start, start);
      assert.ok(Math.abs(row.end - row.start - (to - from)) < 0.0001);
      assert.ok(
        row.start >= (lines[i - 1]?.end ?? 0) && row.end > row.start && row.end <= film.duration,
      );
      for (const cue of film.cues)
        assert.ok(row.end <= cue.start || row.start >= cue.end, row.en + ' / ' + cue.text);
    }
  }
  assert.ok(jobs.every((job) => /-(en|uk)$/.test(job.name)));
});

test('each translation follows the spoken language’s cut through speech and silent captions', async () => {
  const uk = await json('scenes/sofia.json');
  const en = await json('scenes/sofia-en.json');
  assert.notEqual(uk.name, en.name);
  const spans = (film) => film.cues.map(({ start, end }) => [start, end]);
  assert.deepEqual(spans(uk), spans(en));
  const stamp = (t) => new Date(Math.round(t * 1000)).toISOString().slice(11, 23).replace('.', ',');
  for (const [lang, other, translation] of [
    ['uk', 'en', uk],
    ['en', 'uk', en],
  ]) {
    const { film, lines } = await edition(other);
    const track = await read('voice/sophia-' + other + '-film.' + lang + '.srt');
    const captions = film.cues.map((cue, i) => ({ ...cue, text: translation.cues[i].text }));
    const events = [...lines, ...captions].sort((a, b) => a.start - b.start);
    const blocks = track.trim().split('\n\n');
    assert.equal(blocks.length, events.length);
    for (const [i, event] of events.entries()) {
      const [, time, ...text] = blocks[i].split('\n');
      assert.equal(time, stamp(event.start) + ' --> ' + stamp(event.end));
      assert.equal(
        text.join(' '),
        (event[lang] ?? event.text).replaceAll('́', '').replace('your ім’я', 'your name'),
      );
    }
  }
});

test('moving an edit moves the picture, highlights, captions, score and effects together without stretching speech', async () => {
  const film = await json('scenes/sofia.json');
  const script = await json(film.script);
  const timing = await json(film.timing);
  const base = timeEdition(globalThis.structuredClone(film), script, timing);
  for (const anchor of timing.picture.slice(1)) anchor[1] += 1;
  for (const row of timing.uk.speech) row[2] += 1;
  const before = globalThis.structuredClone(film);
  timeEdition(before, script, await json(film.timing));
  const moved = timeEdition(film, script, timing);
  const ends = (f) => [
    f.duration,
    f.shots.at(-1).at,
    f.shots.at(-2).layers[0].pos[0][0],
    f.lights.name[0][0],
    f.labels.at(-1).start,
    f.cues.at(-1).start,
    f.score.at(-1)[0],
    f.sound.at(-1).at,
    f.changes.at(-1),
  ];
  assert.deepEqual(
    ends(film),
    ends(before).map((v) => v + 1),
  );
  assert.equal(moved.at(-1).end, base.at(-1).end + 1);
});

test('reject reversed picture times, overlapping speech and speech over a silent caption', async () => {
  const film = await json('scenes/sofia.json');
  const script = await json(film.script);
  const timing = await json(film.timing);
  const check = (edit) => {
    const data = globalThis.structuredClone(timing);
    edit(data);
    timeEdition(globalThis.structuredClone(film), script, data);
  };
  assert.throws(() => check((t) => (t.picture[2][1] = t.picture[1][1])), /timeline/);
  assert.throws(() => check((t) => (t.uk.speech[1][2] = t.uk.speech[0][2])), /speech/);
  assert.throws(() => check((t) => (t.uk.speech[2][2] = film.cues[0].start)), /speech/);
  assert.throws(
    () =>
      check(() => {
        film.changes.push(film.duration + 1);
      }),
    /outside/,
  );
});
