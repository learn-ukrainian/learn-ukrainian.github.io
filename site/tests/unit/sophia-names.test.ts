// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { expect, test } from 'vitest';
import Page from '../../src/pages/sophia-names/index.astro';
import TrailPostShell from '../../src/trail-post/shell/TrailPostShell.astro';
import {
  dates, dative, inscriptions, isUnsure, languageTag, pick, queries, tidy, type Inscription,
} from '../../src/pages/sophia-names/_names';

// Made-up records: the portal's texts must not be stored in this repository.
let id = 0;
const made = (translation: string, more: Partial<Inscription> = {}): Inscription => ({
  id: ++id, title: '0', first: 1100, last: 1200, panel: '0', genres: [], reading: '', translation, english: '',
  language: 'und', photo: '', ...more,
});
const finds = (name: string, translation: string) => pick([made(translation)], tidy(name)).length === 1;

// The policy every Trail Post page had before this page could add origins.
const SHARED_POLICY =
  "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' https://learn-ukrainian.goatcounter.com; font-src 'self'; connect-src 'self' https://learn-ukrainian.goatcounter.com; object-src 'none'; base-uri 'self';";
const policyTag = (policy: string) => `<meta http-equiv="Content-Security-Policy" content="${policy}">`;

test('defect class: case, stress mark, apostrophe or stray symbols in a typed name lose the inscription', () => {
  expect([' оЛЕНА ', 'Іва́н', "Дем'ян", 'Марко.*(', 'JOHN', '!'].map(tidy)).toEqual([
    'Олена', 'Іван', 'Дем’ян', 'Марко', 'John', '',
  ]);
});

test('defect class: a name in another case form is not found', () => {
  expect(queries('Марко')).toEqual(['Марк']);
  expect(queries('Федір')).toEqual(['Федір', 'Федор']);
  expect(queries('Mark')).toEqual(['Mark']);
  expect(queries('Йона')).toEqual(['Йон', 'Йон'.normalize('NFD')]);
  for (const [name, text] of [
    ['Марко', 'Приклад для Марка'], ['Олена', 'Приклад про Олену'], ['Федір', 'Приклад Федора'],
    ['Андрій', 'Приклад Андрієві'], ['Ілля', 'Приклад Іллі'], ['Марія', 'Приклад Марії'], ['Іван', 'Іван-Приклад'],
  ]) {
    expect(finds(name, text), `${name}: ${text}`).toBe(true);
  }
  expect(pick([made('', { english: 'An example for Mark.' })], 'Mark')).toHaveLength(1);
});

test('defect class: a surname, a longer name or a hit in a comment is shown as the visitor’s name', () => {
  expect(finds('Тимофій', 'Приклад Тимофійович'.normalize('NFD'))).toBe(false);
  expect(finds('Тимофій', 'Приклад Тимофій'.normalize('NFD'))).toBe(true);
  for (const text of ['Приклад Маркович', 'Приклад Марків', 'Приклад Маркіян', 'маркований приклад', '']) {
    expect(finds('Марко', text), text).toBe(false);
  }
});

test('defect class: a saint is shown as a visitor', () => {
  for (const text of [
    'Святий Миколо, приклад', 'на день Миколи', 'святих Прикладу та Миколи', 'апостола {Миколи}',
  ]) {
    expect(finds('Микола', text), text).toBe(false);
  }
  expect(pick([made('Микола', { genres: ['Signature'] }), made('Микола', { genres: ['Theonym'] })], 'Микола')).toEqual([]);
  expect(pick([made('', { english: 'of the martyrs Example and John' })], 'John')).toEqual([]);
  // A record that names both a saint and a person stays, for the person.
  expect(finds('Микола', 'Святий Миколо, пом’яни Миколу')).toBe(true);
});

test('defect class: the dative box shows a word that is not this name’s dative', () => {
  const mark = made('Поможи рабу своєму Маркови', { reading: 'прикладъ раб(оу) своемоу Ма[рк]ови, далѣ' });
  expect(dative(mark, 'Марко')).toEqual({ wall: 'Маркови', modern: 'Маркові' });
  expect(dative(mark, 'Mark')).toEqual({ wall: 'Маркови', modern: 'Маркові' });
  expect(dative(mark, 'Петро')).toBeNull();
  // The scholars corrected more than the ending, so "this is how we write it now" would be false.
  expect(dative({ ...mark, reading: 'рабоу своємоу Мраькови' }, 'Марко')).toBeNull();
  expect(dative({ ...mark, translation: 'Поможи рабу своєму Марку' }, 'Марко')).toBeNull();
  expect(dative(made('рабу своєму Іванові', { reading: 'рабоу своемоу Иванови' }), 'Іван')?.modern).toBe('Іванові');
});

test('defect class: a double answer, a wrong order or a missing year breaks the list', () => {
  const old = made('Марко', { first: 1050 });
  const unknown = made('Марко', { first: null });
  const living = made('рабу своєму Маркові', { first: 1300, reading: 'рабу своему Маркови' });
  expect(pick([unknown, old, living, { ...old }], 'Марко').map((one) => one.id)).toEqual([living.id, old.id, unknown.id]);
});

test('defect class: counts, dates and doubtful readings are misreported', () => {
  expect([1, 2, 5, 11, 21, 138].map(inscriptions)).toEqual([
    '1 напис', '2 написи', '5 написів', '11 написів', '21 напис', '138 написів',
  ]);
  expect([[1019, 1019], [1175, 1315], [1025, null], [1300, 13015], [1600, 1597], [null, null]].map(([first, last]) =>
    dates({ first, last }))).toEqual(['1019', '1175–1315', 'від 1025', 'від 1300', 'від 1600', 'невідомо']);
  expect(['Валентин (?)', 'Станіслав/Стефан', 'Марко'].map(isUnsure)).toEqual([true, true, false]);
  expect([languageTag('https://iso639-3.sil.org/code/chu'), languageTag(null)]).toEqual(['cu', 'und']);
});

test('defect class: portal origins widen the policy of other pages, or this page cannot reach the portal', async () => {
  const container = await AstroContainer.create();
  const other = await container.renderToString(TrailPostShell, {
    props: { title: 'Життєписи', section: { name: 'Життєписи', href: '/bio/' } },
  });
  expect(other).toContain(policyTag(SHARED_POLICY));
  const page = await container.renderToString(Page);
  expect(page).toContain(
    policyTag(
      SHARED_POLICY.replace(/(img-src [^;]+)/, '$1 https://img.dh.gu.se https://data.dh.gu.se').replace(
        /(connect-src [^;]+)/, '$1 https://saintsophia.dh.gu.se',
      ),
    ),
  );
  expect(page).toContain('<meta name="robots" content="noindex">');
});

test('defect class: a copy of the portal’s data comes back into the repository or the page', async () => {
  expect(existsSync('src/data/sophia-names')).toBe(false);
  const page = await (await AstroContainer.create()).renderToString(Page);
  // No record number, wall panel or inscription is in the page before the portal answers.
  expect(page).not.toMatch(/inscriptions\/id\/\d|\d{3}-\d{2}|Господи|раб[уа] /);
});

test('defect class: the hidden page is listed in the sitemap', () => {
  expect(readFileSync('astro.config.mjs', 'utf8')).toContain("pathname !== '/sophia-names/'");
});
