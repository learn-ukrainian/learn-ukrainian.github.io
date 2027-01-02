import assert from 'node:assert/strict';
import { test } from 'node:test';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';
import { makePlayer } from './player.mjs';

test('catch a caption pushed outside the safe area only at the middle of a camera move', async () => {
  const browser = await launchHardenedChromium();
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
  const browser = await launchHardenedChromium();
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

test('dots follow the path from where it starts, also when it runs uphill', async () => {
  const browser = await launchHardenedChromium();
  try {
    const page = await browser.newPage();
    const svg =
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080"><path d="M960 1000V80" stroke="#ff0000" stroke-width="40"/></svg>';
    const layer = {
      art: 'flight.svg',
      pos: [0, 0, 1920],
      trace: 'path',
      draw: [0, 2],
      dots: [4, 60],
    };
    const film = { duration: 3, shots: [{ at: 0, layers: [layer] }], cues: [] };
    await page.evaluate(makePlayer, {
      film,
      format: 'wide',
      art: { 'flight.svg': svg },
      fonts: {},
    });
    // Rows of the picture with a red dot on the line, halfway through the drawing.
    const rows = await page.evaluate(async () => {
      const img = new globalThis.Image();
      img.src = 'data:image/png;base64,' + globalThis.frame(1, 'png');
      await img.decode();
      const c = globalThis.document.createElement('canvas').getContext('2d');
      c.canvas.width = 1920;
      c.canvas.height = 1080;
      c.drawImage(img, 0, 0);
      const { data } = c.getImageData(960, 0, 1, 1080);
      return Array.from({ length: 1080 }, (_, y) => y).filter((y) => data[y * 4] > 150);
    });
    assert.ok(rows.at(-1) > 990 && rows[0] > 520 && rows[0] < 620, rows[0] + '-' + rows.at(-1));
    assert.ok(rows.length < 440, 'dots, not a line');
  } finally {
    await browser.close();
  }
});
