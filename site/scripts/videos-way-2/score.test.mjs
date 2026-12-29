import process from 'node:process';
import { URL } from 'node:url';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { copyFile, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

test('scoring refuses excerpts and preserves both picture streams while adding audio', async (t) => {
  const out = await mkdtemp(join(tmpdir(), 'sophia-'));
  t.after(async () => {
    await rm(out, { recursive: true });
  });
  const scene = join(out, 'fixture.json');
  await writeFile(scene, JSON.stringify({ duration: 1, cues: [], music: 'test.ogg' }));
  const score = () =>
    spawnSync(
      process.execPath,
      [join(import.meta.dirname, 'render.mjs'), '--score', '--scene', scene, '--out', out],
      { encoding: 'utf8' },
    );
  assert.match(score().stderr, /Missing music/);
  await copyFile(new URL('sound/scratch.ogg', import.meta.url), join(out, 'test.ogg'));
  const wide = join(out, 'fixture-wide');
  const upright = join(out, 'fixture-upright');
  function picture(stem, size, duration) {
    execFileSync('ffmpeg', [
      '-v',
      'error',
      '-y',
      '-f',
      'lavfi',
      '-i',
      'color=s=' + size + ':r=2:d=' + duration,
      '-threads',
      '1',
      '-c:v',
      'libx264',
      '-preset',
      'ultrafast',
      stem + '.mp4',
    ]);
  }
  picture(wide, '1920x1080', 1);
  picture(upright, '1080x1920', 0.5);
  assert.match(score().stderr, /Expected a full upright/);
  picture(upright, '1080x1920', 1);
  const result = score();
  assert.equal(result.status, 0, result.stderr);
  const video = (file) =>
    execFileSync('ffmpeg', [
      '-v',
      'error',
      '-i',
      file,
      '-map',
      '0:v',
      '-c',
      'copy',
      '-f',
      'hash',
      '-',
    ]);
  for (const stem of [wide, upright]) {
    const scored = stem + '-scored.mp4';
    assert.deepEqual(video(scored), video(stem + '.mp4'));
    const pcm = execFileSync('ffmpeg', [
      '-v',
      'error',
      '-i',
      scored,
      '-ac',
      '1',
      '-ar',
      '48000',
      '-f',
      's16le',
      '-',
    ]);
    assert.ok(pcm.some(Boolean));
    // AAC may pad the last packet to 1024 samples.
    assert.ok(pcm.length / 2 >= 48000 && pcm.length / 2 < 49024);
  }
});

test('a scored film keeps the aligned voice, rejects a short track and lowers the effects', async (t) => {
  const out = await mkdtemp(join(tmpdir(), 'sophia-'));
  t.after(() => rm(out, { recursive: true }));
  const scene = join(out, 'fixture.json');
  const voice = join(out, 'voice.wav');
  const music = join(out, 'quiet.wav');
  await writeFile(
    scene,
    JSON.stringify({
      duration: 1,
      cues: [],
      music: 'quiet.wav',
      sound: [{ file: 'scratch.ogg', offset: 1.28, at: 0, duration: 0.45, db: -12 }],
    }),
  );
  function generate(source, file) {
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', source, file]);
  }
  generate('anullsrc=d=1', music);
  generate('sine=duration=0.25', voice);
  const score = (...args) =>
    spawnSync(
      process.execPath,
      [join(import.meta.dirname, 'render.mjs'), '--score', '--scene', scene, '--out', out, ...args],
      { encoding: 'utf8' },
    );
  assert.match(score('--voice', voice).stderr, /Expected narration aligned/);
  for (const [format, size] of [
    ['wide', '1920x1080'],
    ['upright', '1080x1920'],
  ]) {
    generate('color=s=' + size + ':r=2:d=1', join(out, 'fixture-' + format + '.mp4'));
  }
  const energy = (start) => {
    const pcm = execFileSync('ffmpeg', [
      '-v',
      'error',
      '-ss',
      String(start),
      '-i',
      join(out, 'fixture-wide-scored.mp4'),
      '-t',
      '0.3',
      '-ac',
      '1',
      '-ar',
      '48000',
      '-f',
      's16le',
      '-',
    ]);
    let sum = 0;
    for (let i = 0; i < pcm.length; i += 2) sum += pcm.readInt16LE(i) ** 2;
    return sum;
  };
  const plain = score();
  assert.equal(plain.status, 0, plain.stderr);
  const effect = energy(0.05);
  assert.equal(energy(0.6), 0);
  generate('aevalsrc=sin(440*2*PI*t)*0.1*gte(t\\,0.5):d=1', voice);
  const voiced = score('--voice', voice);
  assert.equal(voiced.status, 0, voiced.stderr);
  const db = 10 * Math.log10(energy(0.05) / effect);
  assert.ok(db < -3 && db > -5);
  assert.ok(energy(0.6) > 0);
});

test('a silent film has a picture and no audio track, and refuses a voice', async (t) => {
  const out = await mkdtemp(join(tmpdir(), 'sophia-'));
  t.after(() => rm(out, { recursive: true }));
  const scene = join(out, 'fixture.json');
  const film = {
    duration: 0.2,
    score: [[0, 'Writing', 'Strings']],
    music: 'strings.wav',
    cues: [],
    changes: [0],
    sound: [{ file: 'scratch.ogg', offset: 1.28, at: 0, duration: 0.1 }],
    shots: [{ at: 0, layers: [{ fill: '#fff1cf', pos: [0, 0, 500, 500] }] }],
  };
  await writeFile(scene, JSON.stringify(film));
  const render = (...args) =>
    spawnSync(
      process.execPath,
      [
        join(import.meta.dirname, 'render.mjs'),
        '--scene',
        scene,
        '--out',
        out,
        '--pages',
        '1',
        ...args,
      ],
      { encoding: 'utf8' },
    );
  const streams = () =>
    JSON.parse(
      execFileSync('ffprobe', [
        '-v',
        'error',
        '-show_entries',
        'stream=codec_type',
        '-of',
        'json',
        join(out, 'fixture-wide.mp4'),
      ]),
    ).streams.map((stream) => stream.codec_type);
  const loud = render();
  assert.equal(loud.status, 0, loud.stderr);
  assert.deepEqual(streams(), ['video', 'audio']);
  const guide = () => readFile(join(out, 'cues.md'), 'utf8');
  assert.match(await guide(), /scratch\.ogg/);
  const silent = render('--silent');
  assert.equal(silent.status, 0, silent.stderr);
  assert.deepEqual(streams(), ['video']);
  assert.doesNotMatch(await guide(), /scratch\.ogg/);
  const voice = join(out, 'voice.wav');
  execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=d=0.2', voice]);
  const refused = render('--silent', '--voice', voice);
  assert.notEqual(refused.status, 0);
  assert.match(refused.stderr, /Invalid options/);
});

test('scoring a silent English cut writes both subtitle tracks on the English clock', async (t) => {
  const out = await mkdtemp(join(tmpdir(), 'sophia-'));
  t.after(() => rm(out, { recursive: true }));
  const read = async (file) => JSON.parse(await readFile(new URL(file, import.meta.url), 'utf8'));
  const { picture, en } = await read('voice/timing.json');
  const duration = picture.at(-1)[2];
  const lines = await read('voice/lines.json');
  const stem = join(out, 'sophia-en');
  const voice = join(out, 'guide.wav');
  function generate(source, path) {
    execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', source, '-threads', '1', path]);
  }
  // One black frame held for the whole cut keeps the real stream-copy check cheap.
  for (const [format, size] of [
    ['wide', '1920x1080'],
    ['upright', '1080x1920'],
  ])
    generate(
      'color=s=' + size + ':r=1/' + duration + ':d=' + duration,
      stem + '-' + format + '.mp4',
    );
  generate('anullsrc=d=' + duration, voice);
  await copyFile(voice, join(out, 'sophia.wav'));
  await writeFile(stem + '.en.vtt', 'WEBVTT\n\n');
  execFileSync(process.execPath, [
    join(import.meta.dirname, 'render.mjs'),
    '--score',
    '--language',
    'en',
    '--voice',
    voice,
    '--out',
    out,
  ]);
  for (const lang of ['en', 'uk']) {
    const track = await readFile(stem + '.' + lang + '.vtt', 'utf8');
    const cues = track.trim().split('\n\n').slice(1);
    assert.equal(cues.length, lines.length);
    for (const [i, cue] of cues.entries()) {
      const [range, text] = cue.split('\n');
      assert.deepEqual(
        range.split(' --> ').map((s) => Date.parse('1970-01-01T' + s + 'Z') / 1000),
        en.speech[i],
      );
      assert.equal(text, lines[i][lang].replaceAll('́', ''));
    }
  }
});
