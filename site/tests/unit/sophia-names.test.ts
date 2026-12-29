// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { expect, test } from 'vitest';
import EnglishPage from '../../src/pages/sophia-names/en.astro';
import Page from '../../src/pages/sophia-names/index.astro';
import TrailPostShell from '../../src/trail-post/shell/TrailPostShell.astro';
import { loadNews } from '../../src/trail-post/news';
import {
  dates, dative, inscriptions, isUkrainian, isUnsure, languageTag, otherForms, pick, place, queries, tidy, type Inscription,
} from '../../src/pages/sophia-names/_names';
import { fromLatin, names, romanise } from '../../src/pages/sophia-names/_latin';
import { TEXT } from '../../src/pages/sophia-names/_text';

// Made-up records: the portal's texts must not be stored in this repository.
let id = 0;
const made = (translation: string, more: Partial<Inscription> = {}): Inscription => ({
  id: ++id, title: '0', first: 1100, last: 1200, panel: '0', genres: [], authors: '', reading: '', translation,
  english: { translation: '', authors: '' },
  language: 'und', photo: '', ...more,
});
const finds = (name: string, translation: string) => pick([made(translation)], tidy(name)).found.length === 1;

// The policy every Trail Post page had before this page could add origins.
const SHARED_POLICY =
  "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' https://learn-ukrainian.goatcounter.com; font-src 'self'; connect-src 'self' https://learn-ukrainian.goatcounter.com; object-src 'none'; base-uri 'self';";
const policyTag = (policy: string) => `<meta http-equiv="Content-Security-Policy" content="${policy}">`;

test('defect class: case, stress mark, apostrophe, surname or stray symbols in a typed name lose the inscription', () => {
  expect([' оЛЕНА ', 'Іва́н', "Дем'ян", 'Марко.*(', 'Марко Приклад', '!'].map(tidy)).toEqual([
    'Олена', 'Іван', 'Дем’ян', 'Марко', 'Марко', '',
  ]);
});

test('defect class: the portal is asked for a name that is not in Ukrainian letters', () => {
  expect(['Марко', 'Дем’ян', 'Єва', 'Ґава'].every(isUkrainian)).toBe(true);
  expect(['Mark', 'Мaрко', 'Элла', 'Крым', 'О', '', '--', 'О-', '’’'].some(isUkrainian)).toBe(false);
});

test('defect class: an English name leads to another name, or a name without a Ukrainian form gets a guess', () => {
  // The 20 most common names of men and of women in the USA, 1917–2016 (Social Security Administration).
  const pairs = {
    James: 'Яків', John: 'Іван', Robert: 'Роберт', Michael: 'Михайло', William: 'Вільгельм', David: 'Давид', Richard: null,
    Joseph: 'Йосип', Thomas: 'Хома', Charles: 'Карл', Christopher: 'Христофор', Daniel: 'Данило', Matthew: 'Матвій',
    Anthony: 'Антон', Donald: null, Mark: 'Марко', Paul: 'Павло', Steven: 'Степан', Andrew: 'Андрій', Kenneth: null,
    Mary: 'Марія', Patricia: 'Патриція', Jennifer: null, Elizabeth: 'Єлизавета', Linda: null, Barbara: 'Варвара',
    Susan: 'Сусанна', Jessica: null, Margaret: 'Маргарита', Sarah: 'Сара', Karen: 'Катерина', Nancy: 'Анна',
    Betty: 'Єлизавета', Lisa: 'Єлизавета', Dorothy: null, Sandra: 'Олександра', Ashley: null, Kimberly: null, Donna: null,
    Carol: null,
  };
  expect(Object.keys(pairs)).toHaveLength(40);
  expect(Object.fromEntries(Object.keys(pairs).map((typed) => [typed, fromLatin(tidy(typed))?.name ?? null]))).toEqual(pairs);
  // Valentine is a man's or a woman's name, and Joan is a woman's name that only looks like Йоан.
  expect(['Valentine', 'Joan', 'Joann'].map(fromLatin)).toEqual([null, null, null]);
  expect(['Julia', 'Julian'].map((typed) => fromLatin(typed)?.name)).toEqual(['Юлія', 'Юліан']);
  // A letter outside a–z, a name in Ukrainian letters or a word of the language itself is no name in Latin letters.
  expect(['Jörg', 'Іван', 'Constructor', '', '-'].map(fromLatin)).toEqual([null, null, null, null, null]);
});

test('defect class: a Ukrainian name in Latin letters is not understood in a usual spelling', () => {
  const pairs = {
    Olena: 'Олена', Mykola: 'Микола', Ivan: 'Іван', Oksana: 'Оксана', Taras: 'Тарас', Andriy: 'Андрій', Serhiy: 'Сергій',
    Yuriy: 'Юрій', Volodymyr: 'Володимир', Bohdan: 'Богдан', Oleksandr: 'Олександр', Dmytro: 'Дмитро', Igor: 'Ігор',
    Iryna: 'Ірина', Nataliya: 'Наталія', Tetyana: 'Тетяна', Kateryna: 'Катерина', Yevhen: 'Євген', Olga: 'Ольга', Yaroslav: 'Ярослав',
  };
  expect(Object.keys(pairs)).toHaveLength(20);
  expect(Object.fromEntries(Object.keys(pairs).map((typed) => [typed, fromLatin(tidy(typed))?.name]))).toEqual(pairs);
  // Two names with one key would send a visitor to the wrong one.
  expect(names.filter((name) => fromLatin(romanise(name))?.name !== name)).toEqual([]);
  expect(names.every(isUkrainian)).toBe(true);
  expect(['Євген', 'Юлія', 'Згурський', 'Дем’ян', 'Марія-Юлія'].map(romanise)).toEqual([
    'Yevhen', 'Yuliia', 'Zghurskyi', 'Demian', 'Mariia-Yuliia',
  ]);
});

test('defect class: the page hides that it looks for another name than the one typed', () => {
  expect(['John', 'Betty', 'Olena'].map((typed) => TEXT.en.pair(fromLatin(typed)!))).toEqual([
    'John is Іван (Ivan) in Ukrainian.',
    'Betty comes from Elizabeth, and Elizabeth is Єлизавета (Yelyzaveta) in Ukrainian.',
    'Olena is Олена in Ukrainian letters.',
  ]);
  expect(['John', 'Betty'].map((typed) => TEXT.uk.pair(fromLatin(typed)!))).toEqual([
    '«John» українською: Іван', '«Betty» (від Elizabeth) українською: Єлизавета',
  ]);
});

test('defect class: a name in another case form is not found', () => {
  expect(queries('Марко')).toEqual(['Марк']);
  expect(queries('Федір')).toEqual(['Федір', 'Федор']);
  expect(queries('Гліб')).toEqual(['Гліб']);
  expect(queries('Віра')).toEqual(['Вір']);
  expect(queries('Ольга')).toEqual(['Ольг', 'Ольз']);
  expect(queries('Єва')).toEqual(['Єв']);
  expect(queries('Йона')).toEqual(['Йон', 'Йон'.normalize('NFD')]);
  for (const [name, text] of [
    ['Марко', 'Приклад для Марка'], ['Олена', 'Приклад про Олену'], ['Федір', 'Приклад Федора'],
    ['Андрій', 'Приклад Андрієві'], ['Ілля', 'Приклад Іллі'], ['Марія', 'Приклад Марії'], ['Іван', 'Іван-Приклад'], ['Іван', 'Прикладові-Івану'],
    ['Василь', 'Приклад Василеві'], ['Микола', 'Приклад Миколі'], ['Йоан', 'Приклад Йоанна'], ['Єва', 'Приклад Єви'],
    ['Ольга', 'Приклад Ользі'], ['Лука', 'Приклад Луці'], ['Володимир', 'Приклад на Володимирі'], ['Данило', 'Приклад на Данилі'],
    ['Любов', 'приклад Любові'], ['Любов', 'Приклад з Любов’ю'], ['Тиміш', 'Приклад Тимошеві'], ['Лев', 'Приклад Льва'],
    ['Данило', 'На Данилі'], ['Гриша', 'Приклад із Гришею'],
  ]) {
    expect(finds(name, text), `${name}: ${text}`).toBe(true);
  }
});

test('defect class: a surname, a longer name or another name is shown as the visitor’s name', () => {
  expect(finds('Тимофій', 'Приклад Тимофійович')).toBe(false);
  for (const text of ['Приклад Маркович', 'Приклад Марків', 'Приклад Маркіян', 'маркований приклад', '']) {
    expect(finds('Марко', text), text).toBe(false);
  }
  expect(finds('Віра', 'Приклад Вори')).toBe(false);
  expect([finds('Марко', 'Марк 12.'), finds('Марко', 'Марко 12 травня')]).toEqual([false, true]);
  expect([finds('Марія', 'Приклад Маріа'), finds('Стефан', 'Федір Стефані'), finds('Лука', 'Федір Луца')]).toEqual([false, false, false]);
  expect(finds('Миколай', 'Приклад Микола')).toBe(false);
  expect(finds('Микола', 'Приклад Миколай')).toBe(false);
});

test('defect class: a man in the genitive case is shown to a visitor with a woman’s name', () => {
  expect(pick([made('Приклад для Богдана')], 'Богдана')).toEqual({ found: [], unclear: true });
  expect(pick([made('Приклад раба Божого {приклад} Зеника')], 'Зеника')).toEqual({ found: [], unclear: true });
  expect(pick([made('Приклад рабу Іванку')], 'Іванка')).toEqual({ found: [], unclear: true });
  expect(finds('Іванка', 'Приклад про Іванку й Іванкою')).toBe(true);
  expect(finds('Олена', 'Приклад раба свого Богдана, Олена')).toBe(true);
  // A form that only a woman's name has stays, beside one that may be a man's.
  const both = pick([made('Приклад для Богдана'), made('Приклад із Богданою')], 'Богдана');
  expect([both.found.map(({ translation }) => translation), both.unclear]).toEqual([['Приклад із Богданою'], true]);
  expect(place('Богдана', 'Для Богдана й Богдани')).toEqual([14, 21]);
  expect(finds('Лука', 'Приклад раба Божого Луки')).toBe(true);
});

test('defect class: a saint is shown as a visitor', () => {
  for (const text of [
    'Святий Микола, приклад', 'на день Миколи', 'святих Прикладу та Миколи', 'апостола {Миколи}', 'Микола святий',
  ]) {
    expect(finds('Микола', text), text).toBe(false);
  }
  expect(finds('Стефан', 'Стефане, угоднику')).toBe(false);
  expect(finds('Микола', 'Писав Микола, святого просячи')).toBe(true);
  expect(pick([made('Микола', { genres: ['Signature'] }), made('Микола', { genres: ['Theonym'] })], 'Микола').found).toEqual([]);
  // A record that names both a saint and a person stays, and the person is the one marked.
  const both = 'Святий Микола, пом’яни Миколу';
  expect(both.slice(...place('Микола', both)!)).toBe('Миколу');
});

test('defect class: another form of a name is hidden, or the form a visitor asked for is offered again', () => {
  expect(otherForms('Іван')).toEqual(['Йоан', 'Іоанн']);
  expect(otherForms('Йоанн')).toEqual(['Іван', 'Іоанн']);
  expect(otherForms('Зенон')).toEqual([]);
  expect(finds('Іван', 'Приклад Йоанна')).toBe(false);
});

test('defect class: the dative box shows a word that is not this name’s dative', () => {
  const mark = made('Поможи рабу своєму Маркови', { reading: 'прикладъ раб(оу) своемоу Ма[рк]ови, далѣ' });
  expect(dative(mark, 'Марко')).toEqual({ wall: 'Маркови', modern: 'Маркові' });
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
  expect(pick([unknown, old, living, { ...old }], 'Марко').found.map((one) => one.id)).toEqual([living.id, old.id, unknown.id]);
});

test('defect class: counts, dates and doubtful readings are misreported', () => {
  expect([1, 2, 5, 11, 21, 138].map((count) => inscriptions(count))).toEqual([
    '1 напис', '2 написи', '5 написів', '11 написів', '21 напис', '138 написів',
  ]);
  expect([[1019, 1019], [1175, 1315], [1025, null], [1300, 13015], [1600, 1597], [null, null]].map(([first, last]) =>
    dates({ first, last }))).toEqual(['1019', '1175–1315', 'від 1025', 'від 1300', 'від 1600', 'невідомо']);
  expect([1, 2].map((count) => inscriptions(count, 'en'))).toEqual(['1 inscription', '2 inscriptions']);
  expect([dates({ first: 1025, last: null }, 'en'), dates({ first: null, last: null }, 'en')]).toEqual(['from 1025', 'unknown']);
  expect(['Валентин (?)', 'Станіслав/Стефан', 'Марко'].map(isUnsure)).toEqual([true, true, false]);
  expect([languageTag('https://iso639-3.sil.org/code/chu'), languageTag(null)]).toEqual(['cu', 'und']);
});

test('defect class: portal origins widen the policy of other pages, or this page cannot reach the portal', async () => {
  const container = await AstroContainer.create();
  const other = await container.renderToString(TrailPostShell, {
    props: { title: 'Життєписи', section: { name: 'Життєписи', href: '/bio/' } },
  });
  expect(other).toContain(policyTag(SHARED_POLICY));
  expect(await container.renderToString(Page)).toContain(
    policyTag(
      SHARED_POLICY.replace(/(img-src [^;]+)/, '$1 https://img.dh.gu.se https://data.dh.gu.se').replace(
        /(connect-src [^;]+)/, '$1 https://saintsophia.dh.gu.se',
      ),
    ),
  );
});

test('defect class: a copy of the portal’s data comes into the repository or the page, or a credit is lost', async () => {
  expect(existsSync('src/data/sophia-names')).toBe(false);
  const page = await (await AstroContainer.create()).renderToString(Page);
  // No record number, wall panel or inscription is in the page before the portal answers.
  expect(page).not.toMatch(/inscriptions\/\w+\/\d|\d{3}-\d{2}|Господи|раб[уа] /);
  for (const credit of [
    'В’ячеслав Корнієнко', 'CC BY-NC', 'Національного заповідника «Софія Київська»', 'Національного музею історії України',
    'Gothenburg Research Infrastructure in Digital Humanities',
  ]) {
    expect(page).toContain(credit);
  }
});

test('defect class: a visitor who reads only English meets a Ukrainian sentence, or no credit', async () => {
  const page = await (await AstroContainer.create()).renderToString(EnglishPage);
  const parser = new Window();
  try {
    const doc = new parser.DOMParser().parseFromString(page, 'text/html');
    const mainEl = doc.querySelector('main');
    expect(mainEl).not.toBeNull();
    for (const el of mainEl!.querySelectorAll('script, style')) el.remove();
    const main = mainEl!.innerHTML;
    expect(doc.documentElement.getAttribute('lang')).toBe('en');
    expect(main).not.toMatch(/[\u0400-\u04ff]/);
    for (const credit of ['Viacheslav Korniienko', 'CC BY-NC', 'University of Gothenburg', 'AI']) expect(main).toContain(credit);
  } finally {
    await parser.happyDOM.abort();
  }
});

test('defect class: the lesson about Saint Sophia does not lead to the page', () => {
  expect(readFileSync('src/data/history/lessons/sofia-walls/lesson.json', 'utf8').includes('/sophia-names/')).toBe(true);
});

test('defect class: the news does not lead to the page, or may now lead to any address', () => {
  expect(loadNews().find((item) => item.id === 'page-sophia-names')?.href).toBe('/sophia-names/');
  const [notice] = JSON.parse(readFileSync('src/data/whats-new.json', 'utf8')) as object[];
  expect(() => loadNews([], [{ ...notice, href: '/no-such-page/' }])).toThrow(/public track entrance or page/);
});
