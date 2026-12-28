import process from 'node:process';
import { URL } from 'node:url';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { copyFile, mkdtemp, rm, writeFile } from 'node:fs/promises';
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
