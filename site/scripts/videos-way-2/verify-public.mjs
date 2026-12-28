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

node verify-public.mjs          check the Ukrainian screen, wall signs and chronicle quotation
node verify-public.mjs --help   show this guide

Exit 0 for a match, 1 for a mismatch or failed lookup. See SOURCES.md.`);
  process.exit(0);
}

const film = JSON.parse(await readFile(new URL('scenes/sofia.json', import.meta.url), 'utf8'));
const script = JSON.parse(await readFile(new URL('voice/lines.json', import.meta.url), 'utf8'));
const address = 'learn-ukrainian.github.io/sophia-names/';
const browser = await launchHardenedChromium();
try {
  const page = await browser.newPage({ javaScriptEnabled: false });
  const sources = ['https://learn-ukrainian.github.io/hist/sofia-walls/', 'https://' + address];
  const pages = [];
  let passage;
  for (const url of sources) {
    const response = await page.goto(url, { waitUntil: 'domcontentloaded' });
    if (!response.ok() || page.url() !== url) throw Error('Cannot verify ' + url);
    if (url === sources[0]) {
      passage = await page.evaluate(() => {
        const get = (id) => globalThis.document.querySelector(id).textContent.replace(/\s+/gu, ' ');
        return { story: get('#p16 .l-text'), note: get('#n16') };
      });
    }
    pages.push(
      await page.evaluate(() => {
        const body = globalThis.document.querySelector('main').cloneNode(true);
        body.querySelectorAll('script,style,svg').forEach((el) => el.remove());
        return body.textContent.replace(/\s+/gu, ' ');
      }),
    );
  }
  const missed = [];
  const quote = script.find((row) => row.page.startsWith('p16:'))?.uk;
  const words = quote?.replaceAll('́', '').replace(/\.$/u, '');
  if (!words || !passage.story.includes('«' + words + '», — пише літописець.'))
    missed.push('p16 quotation');
  if (!passage.note.includes('Ім’я Анни в цьому місці теж додав перекладач.'))
    missed.push('note 16');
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
    // The short label combines the relationship in p16 and the name in its note.
    if (label && c.text === 'син Анни') {
      if (!passage.story.includes('Ростислав, син княгині')) missed.push(c.text);
      continue;
    }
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
