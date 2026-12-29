// Run separately from rendering so a film can always be made offline.
import { readFile } from 'node:fs/promises';
import { URL } from 'node:url';
import console from 'node:console';
import process from 'node:process';
import { parseArgs } from 'node:util';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';
import { pickLanguage } from './timing.mjs';

const { values } = parseArgs({ options: { help: { type: 'boolean' } } });
if (values.help) {
  console.log(`Compare the words on screen with the published lesson, the name search and the inscriptions portal.
Run online before sharing a cut. Rendering works offline.

node verify-public.mjs          check the Ukrainian labels and the chronicle quotation
node verify-public.mjs --help   show this guide

Exit 0 for a match, 1 for a mismatch or failed lookup. See SOURCES.md.`);
  process.exit(0);
}

const film = JSON.parse(await readFile(new URL('scenes/sofia.json', import.meta.url), 'utf8'));
pickLanguage(film, 'uk');
const script = JSON.parse(await readFile(new URL('voice/lines.json', import.meta.url), 'utf8'));
const address = 'learn-ukrainian.github.io/sophia-names/';
const portal = 'https://saintsophia.dh.gu.se/api/inscriptions/inscription/';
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
  const quote = script
    .find((row) => row.highPoint)
    ?.uk.replaceAll('́', '')
    .match(/«(.+)»/u)?.[1];
  if (!quote || !passage.story.includes('«' + quote + '», — пише літописець.'))
    missed.push('p16 quotation');
  if (!passage.note.includes('Ім’я Анни в цьому місці теж додав перекладач.'))
    missed.push('note 16');
  // The film says that the name is looked up and not kept. The page has to say how.
  for (const promise of [
    'Ім’я отримає портал, бо саме він шукає написи.',
    'Відповідь пам’ятає лише ваш браузер, доки відкрита ця вкладка.',
  ])
    if (!pages[1].includes(promise)) missed.push(promise);
  // Names traced from other inscriptions: the portal's own translation has to name them.
  const inscriptions = { Войнята: 96, Дмитро: 328, Іван: 91, Петро: 3211 };
  const ours = [
    'Собор: за фото Paweł ’pbm’ Szubert · CC BY-SA 3.0',
    '© OpenStreetMap contributors',
  ];
  for (const { start, text } of film.labels) {
    if (text === address || ours.includes(text) || text.startsWith('Ми пошукаємо його')) continue;
    const id = inscriptions[text];
    if (id) {
      const response = await globalThis.fetch(portal + id + '/?depth=1');
      if (!response.ok) throw Error('Cannot verify inscription ' + id);
      // Compare without the case ending: Дмитро, Дмитру.
      if (
        !(await response.json()).translation_ukr
          .normalize('NFC')
          .includes(text.replace(/[оа]$/u, ''))
      )
        missed.push(text + ' in inscription ' + id);
      continue;
    }
    const plain = text.replace(/^© (.+) · CC BY-NC$/u, '$1').replace(/[«»]/gu, '');
    if (!pages.some((body) => body.includes(plain))) missed.push(start + 's ' + text);
  }
  if (!film.labels.some((l) => l.text === address)) missed.push(address);
  if (missed.length) throw Error('Missing from public pages:\n' + missed.join('\n'));
  console.log(
    film.labels.length +
      ' labels and the quotation verified against ' +
      sources.join(', ') +
      ' and the inscriptions portal',
  );
} finally {
  await browser.close();
}
