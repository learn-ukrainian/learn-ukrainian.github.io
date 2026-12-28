// Run separately from rendering so a film can always be made offline.
import { readFile } from 'node:fs/promises';
import { URL } from 'node:url';
import console from 'node:console';
import process from 'node:process';
import { parseArgs } from 'node:util';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';

const { values } = parseArgs({ options: { help: { type: 'boolean' } } });
if (values.help) {
  console.log(`Compare the Saint Sophia captions with the published lesson and name search.
Run online before sharing a cut. Rendering works offline.

node verify-public.mjs          check scenes/sofia.json and art/voices.svg
node verify-public.mjs --help   show this guide

Exit 0 for a match, 1 for a mismatch or failed lookup. See SOURCES.md.`);
  process.exit(0);
}

const film = JSON.parse(await readFile(new URL('scenes/sofia.json', import.meta.url), 'utf8'));
const address = 'learn-ukrainian.github.io/sophia-names/';
const browser = await launchHardenedChromium();
try {
  const page = await browser.newPage({ javaScriptEnabled: false });
  const sources = ['https://learn-ukrainian.github.io/hist/sofia-walls/', 'https://' + address];
  const pages = [];
  for (const url of sources) {
    const response = await page.goto(url, { waitUntil: 'domcontentloaded' });
    if (!response.ok() || page.url() !== url) throw Error('Cannot verify ' + url);
    pages.push(
      await page.evaluate(() => {
        const body = globalThis.document.querySelector('main').cloneNode(true);
        body.querySelectorAll('script,style,svg').forEach((el) => el.remove());
        return body.textContent.replace(/\s+/gu, ' ');
      }),
    );
  }
  const missed = [];
  const signs = await page.evaluate(
    (svg) =>
      [
        ...new globalThis.DOMParser()
          .parseFromString(svg, 'image/svg+xml')
          .querySelectorAll('text'),
      ].map((el) => el.textContent),
    await readFile(new URL('art/voices.svg', import.meta.url), 'utf8'),
  );
  for (const sign of signs) if (!pages[0].includes(sign)) missed.push(sign);
  if (!pages[1].includes('Анна')) missed.push('Анна');
  for (const c of [...film.cues, ...film.labels]) {
    const source = c === film.cues.at(-1) ? pages[1] : pages[0];
    const label = film.labels.includes(c);
    if (label && [address, '© OpenStreetMap contributors'].includes(c.text)) continue;
    const text = label ? c.text.replace(/^© (.+) · CC BY-NC$/, '$1') : c.text;
    if (!source.includes(text)) missed.push(c.start + 's ' + c.text);
  }
  if (!film.labels.some((l) => l.text === address)) missed.push(address);
  if (missed.length) throw Error('Missing from public pages:\n' + missed.join('\n'));
  console.log(
    film.cues.length +
      ' captions, ' +
      signs.length +
      ' wall signs, labels and destination verified against ' +
      sources.join(' and '),
  );
} finally {
  await browser.close();
}
