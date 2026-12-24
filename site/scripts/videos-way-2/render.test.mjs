import assert from 'node:assert/strict';
import { test } from 'node:test';
import { chromium } from 'playwright';
import { makePlayer } from './player.mjs';

test('catch a caption pushed outside the safe area only at the middle of a camera move', async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_BIN || '/usr/bin/google-chrome',
  });
  try {
    const page = await browser.newPage();
    const camera = {
      camera: 'page',
      layers: [],
      pos: [
        [0, 960, 540, 1920],
        [2, 960, 540, 960],
        [4, 960, 540, 1920],
      ],
    };
    const label = { start: 0, end: 4, text: '123', pos: [420, 420, 48], follow: 'page' };
    const film = { duration: 4, shots: [camera], cues: [], labels: [label] };
    const prepare = () => page.evaluate(makePlayer, { film, format: 'wide', art: {}, fonts: {} });
    await assert.rejects(prepare(), /outside safe area/);
    label.pos[0] = 540;
    await prepare();
  } finally {
    await browser.close();
  }
});

test('refuse short, fast or unsafe text before capture, including fade time and the 8px rise', async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_BIN || '/usr/bin/google-chrome',
  });
  try {
    const page = await browser.newPage();
    const cue = {
      start: 0,
      end: 2.4,
      voice: null,
      text: '1234567890, 12345678',
      pos: [115, 120, 40],
      up: [82, 300, 40],
    };
    function check(change, format = 'wide') {
      const film = { duration: 5, shots: [], cues: [{ ...cue, ...change }] };
      return page.evaluate(makePlayer, { film, format, art: {}, fonts: {} });
    }
    await check({});
    await assert.rejects(check({ end: 2.39, text: 'OK' }), /under 2s/);
    await assert.rejects(check({ text: cue.text + '?' }), /over 10 chars/);
    await assert.rejects(check({ start: 2.6, end: 5, text: cue.text + '?' }), /over 10 chars/);
    await assert.rejects(check({ end: 3, write: 0.9, text: 'OK' }), /under 2s/);
    await assert.rejects(check({ pos: [95, 100, 40] }), /outside safe area/);
    await assert.rejects(check({ pos: [130, 63, 40] }), /outside safe area/);
    await assert.rejects(check({ pos: [1800, 800, 40] }), /outside safe area/);
    await assert.rejects(check({ up: [80, 1532, 40] }, 'upright'), /outside safe area/);
    await assert.rejects(check({ up: [71, 260, 40] }, 'upright'), /outside safe area/);
    await assert.rejects(check({ up: [90, 219, 40] }, 'upright'), /outside safe area/);
  } finally {
    await browser.close();
  }
});
