import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { URL } from 'node:url';

const read = (file) => readFile(new URL(file, import.meta.url), 'utf8');
const json = async (file) => JSON.parse(await read(file));

test('a take reads the supported sentences in order, leaving each screen caption silent', async () => {
  const lines = await json('voice/lines.json');
  const jobs = await json('voice/sophia-voices.json');
  const film = await json('scenes/sofia.json');
  const facts = await read('voice/facts.md');
  const voices = Object.keys(lines[0].ends);
  for (const voice of voices) assert.ok(jobs.some((job) => job.name === 'sophia-' + voice));
  for (const job of jobs) {
    const lang = job.name.split('-').at(-1);
    assert.deepEqual(
      job.lines.map((l) => l.text),
      [lines.map((l) => l[lang]).join('\n\n')],
    );
  }
  for (const [i, row] of lines.entries()) {
    assert.ok(row.page && row.mark && row.source);
    assert.ok(facts.includes([row.uk, row.en, row.page, row.source, row.mark].join(' | ')));
    assert.deepEqual(Object.keys(row.ends).sort(), [...voices].sort());
    assert.equal(row.end, Math.max(...Object.values(row.ends)));
    assert.ok(Object.values(row.ends).every((end) => end > row.start));
    assert.ok(
      row.start >= (lines[i - 1]?.end ?? 0) && row.end > row.start && row.end <= film.duration,
    );
    for (const cue of film.cues)
      assert.ok(row.end <= cue.start || row.start >= cue.end, row.en + ' / ' + cue.text);
  }
});

test('both subtitle tracks follow the same cut and translate speech and silent captions', async () => {
  const lines = await json('voice/lines.json');
  const uk = await json('scenes/sofia.json');
  const en = await json('scenes/sofia-en.json');
  assert.notEqual(uk.name, en.name);
  const spans = (film) => film.cues.map(({ start, end }) => [start, end]);
  assert.deepEqual(spans(uk), spans(en));
  const stamp = (t) => new Date(Math.round(t * 1000)).toISOString().slice(11, 23).replace('.', ',');
  for (const [lang, other, film] of [
    ['uk', 'en', uk],
    ['en', 'uk', en],
  ]) {
    const track = await read('voice/sophia-' + other + '-film.' + lang + '.srt');
    const events = [...lines, ...film.cues].sort((a, b) => a.start - b.start);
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
