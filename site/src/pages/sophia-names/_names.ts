/** Search and display rules for the Saint Sophia names page. Every inscription comes live from the portal. */

/** One inscription from the portal's search, with the HTML removed from its texts. */
export interface Inscription {
  id: number;
  title: string;
  first: number | null;
  last: number | null;
  panel: string;
  genres: string[];
  authors: string;
  reading: string;
  translation: string;
  /** The portal's own English side. AI made its translations from the Ukrainian ones. */
  english: { translation: string; authors: string };
  language: string;
  photo: string;
  drawing?: { url: string; year: number | null };
}

/** The first word a visitor typed, as the portal writes names: a capital first, a curly apostrophe, no stress mark. */
export function tidy(typed: string): string {
  const name = typed
    .normalize('NFD').replace(/\u0301/g, '').normalize('NFC')
    .replace(/['ʼ`´]/g, '’').replace(/[^\p{L}’ -]/gu, '').trim().split(' ')[0].toLowerCase();
  return name.charAt(0).toUpperCase() + name.slice(1);
}

const LETTERS = '[абвгґдеєжзиіїйклмнопрстуфхцчшщьюя]+';
/** Two letters or more, all from the Ukrainian alphabet. The page asks the portal for nothing else. */
export const isUkrainian = (name: string) => new RegExp(`^(?=..)${LETTERS}(?:[’-]${LETTERS})*$`, 'i').test(name);

/**
 * Forms of one name. Each line follows the entry for the name in the etymological dictionary (ЕСУМ),
 * and Микола the entry for «Миколай» in «Словники України».
 */
const FORMS = [
  ['Іван', 'Йоан', 'Іоанн'], ['Юрій', 'Георгій'], ['Степан', 'Стефан'], ['Семен', 'Симеон'],
  ['Федір', 'Феодор'], ['Микола', 'Миколай'], ['Василь', 'Василій'], ['Михайло', 'Михаїл'],
  ['Ганна', 'Анна'], ['Гнат', 'Ігнат', 'Ігнатій'], ['Опанас', 'Панас', 'Афанасій'],
  ['Йосип', 'Осип', 'Йосиф'], ['Настя', 'Настасія', 'Анастасія'], ['Оксана', 'Ксенія'], ['Тарас', 'Тарасій'],
];
const single = (name: string) => name.replace(/нн$/, 'н');
export function otherForms(name: string): string[] {
  const forms = FORMS.find((line) => line.some((form) => single(form) === single(name))) ?? [];
  return forms.filter((form) => single(form) !== single(name));
}

/** Олена, Марія, but also Микола and Ілля: these names decline alike. */
const endsInA = (name: string) => /[ая]$/.test(name);

/** The part of a name that stays in every case form: «Олен» is in «Олена» and in «Олену». */
function stems(name: string): string[] {
  const stem = name.length > 3 || endsInA(name) ? name.replace(/(?<=..)[аеєиіїоуюяьй]$/, '') : name;
  // The portal writes both Йоанн and Йоан.
  if (/оанн?$/.test(stem)) return [single(stem)];
  // Ольга, Ользі.
  if (/[гкх]а$/.test(name)) return [stem, stem.slice(0, -1) + { г: 'з', к: 'ц', х: 'с' }[stem.slice(-1)]];
  // Федір, Федора: the vowel changes when an ending opens the syllable. Not in Віра, Гліб or Леонід.
  return stem === name ? [...new Set([stem, stem.replace(/і(?=[внпрш]$)/, 'о').replace(/^Лев$/, 'Льв')])] : [stem];
}

/** What to ask the portal. Some of its texts write й and ї as two characters, and its search tells the two apart. */
export const queries = (name: string) => [...new Set(stems(name).flatMap((stem) => [stem, stem.normalize('NFD')]))];

const HOLY_BEFORE = /(?<!\p{L})(?:(?:св\.|свят\S*|апостол\S*|архангел\S*|пророк\S*|мученик\S*)(?:\s+\S+\s+[{(]?(?:та|і|й)[})]?)?|день)\s*[{([]?\s*$/iu;
const HOLY_AFTER = /^\s+свят(?:ий|а|ого|ої|ому|ій)(?!\p{L})/iu;
/** «Йоанн 78.» refers to a text, not to a person. */
const CITED = /^\s+\d{1,3}\s*(?:[.,;]|$)/;

/**
 * Case endings by the last letter of the name, so that Миколай does not find Микола. The address
 * («Стефане», «Маріє») is left out: on these walls it calls a saint. «Федір Стефані» has a surname.
 */
const endings = (name: string) =>
  name.endsWith('а') ? '[аиіу]|[ое]ю'
  : name.endsWith('я') ? '[яіїю]|[еє]ю'
  : name.endsWith('й') ? '[йяюї]|єм|єв[иі]'
  : name.endsWith('ь') ? '[ьяюі]|лю|ем|ев[иі]'
  : '|[аяоую]|(?<!\\p{Lu}\\p{L}{2,} \\p{L}+)і|’ю|[ое]м|[ое]в[иі]';

/**
 * Women's names that are also a man's name in the genitive («Богдана»: Богдан), from the forms in ВЕСУМ.
 * Added by hand: Івана, Мартина, Теодосія, and Йоан, Йоанн and Настасій from the walls.
 */
const ALSO_A_MAN = new RegExp(`^(?:\\p{L}+слав|${(
  'Август Агафоник Адріан Адріян Альбін Альфред Андріан Богдан Валентин Вікторин Влад Густав Владилен Владлен Дан Даниїл Данієл ' +
  'Дарк Домінік Зорян Іван Іванк Іоанн Ізидор Ісидор Йоан Йоанн Йоганн Казимир Каміл Карл Костянтин Леонард Лук’ян Любомир Маркіян ' +
  'Мартин Мартиніан Мартін Мар’ян Мілан Модест Ніл Олександр Орест Осип Павл Парфен Петр Роберт Роман Руслан Сашк Світозар ' +
  'Святолюб Себастіан Севастян Севастіан Северин Серафим Симон Сімон Стефк Теодор Теоктист Теофіл Тодор Устин Фавст Федор ' +
  'Фелікс Феодор Феоктист Феофіл Флорентин Юзеф Юл Юліан Юн Юстин Ян Ярк'
).replaceAll(' ', '|')})а$|^(?:${(
  'Аврелі Агапі Анастасі Анатолі Андре Антоні Аполлінарі Аркаді Арсені Артемі Афанасі Валері Віталі Дарі Дорофе Євгені ' +
  'Євлампі Євсеві Євстафі Євстахі Євтихі Зенові Зинові Зінові Іларі Клавді Корнелі Леонті Лес Лукі Настасі Олес Онисі ' +
  'Парфені Теодозі Теодосі Тодос Тодосі Федосі Феодосі Флаві Юз Юлі Юні Яс'
).replaceAll(' ', '|')})я$`, 'u');
const OF_A_MAN = /(?<!\p{L})(?:[Рр]аба (?:Божого|свого|твого)|[Мм]онахів|[Гг]рішного)(?:[\s,{}()]+\p{Ll}[\p{L}’]*)*[\s,{}()]+$/u;

/** «Богдана» or «Богдану» can be a man; «Богданою» cannot. */
const maybeAMan = (name: string, word: string, before: string) =>
  (ALSO_A_MAN.test(name) && /[ая]$|(?<![оеє])[ую]$/.test(word)) || (endsInA(name) && word === name && OF_A_MAN.test(before));

function find(name: string, text: string, sure: boolean): [number, number] | null {
  // «Луц» stands only in «Луці».
  const soft = /[гкх]а$/.test(name) ? '(?=і)' : '';
  const parts = stems(name).map((stem, at) => stem.replace(/оан$/, 'оанн?') + (at ? soft : ''));
  const word = new RegExp(
    `(?<![\\p{L}’])(?:${parts.join('|')})(?:${endings(name)})(?![\\p{L}’])`, 'gu',
  );
  for (const { index, 0: hit } of text.matchAll(word)) {
    const before = text.slice(0, index);
    const after = text.slice(index + hit.length);
    if (HOLY_BEFORE.test(before) || HOLY_AFTER.test(after) || CITED.test(after)) continue;
    if (!sure || !maybeAMan(name, hit, before)) return [index, index + hit.length];
  }
  return null;
}

/** Where the name stands in a translation, in any case form. A surname made from it or a saint does not count. */
export const place = (name: string, translation: string) => find(name, translation, true);

/**
 * The living dative: the name after "servant his" on the wall and in Ukrainian today.
 * Shown only when nothing but the letter и has changed.
 */
export function dative({ reading, translation }: Inscription, name: string): { wall: string; modern: string } | null {
  const wall = reading.replace(/[[\](){}<>?|/]/g, '').match(/раб\S*\s+(?:с?во[єеѥ]\S*|тво[єеѥ]\S*),?\s+([^\s.,]+)/i)?.[1] ?? '';
  const modern = (translation.match(/рабу\s+(?:с?во|тво)\S+\s+(\p{Lu}\p{L}*[оеє]в[иі])(?!\p{L})/u)?.[1] ?? '').replace(/и$/, 'і');
  if (!modern || wall.toLowerCase().replace(/^и|и$/g, 'і') !== modern.toLowerCase()) return null;
  return place(name, modern) ? { wall, modern } : null;
}

/**
 * The inscriptions that name this person: the living dative first, then the oldest. `unclear` tells
 * that others were left out, because the word may be a man's name there.
 */
export function pick(answer: Inscription[], name: string): { found: Inscription[]; unclear: boolean } {
  const named = [...new Map(answer.map((one) => [one.id, one])).values()]
    // The portal marks captions of painted saints with these two genres.
    .filter((one) => !one.genres.some((genre) => genre === 'Signature' || genre === 'Theonym') && find(name, one.translation, false));
  const found = named.filter((one) => place(name, one.translation))
    .sort((a, b) => Number(!dative(a, name)) - Number(!dative(b, name)) || (a.first ?? 9999) - (b.first ?? 9999));
  return { found, unclear: found.length < named.length };
}

export function dates({ first, last }: Pick<Inscription, 'first' | 'last'>, lang: 'uk' | 'en' = 'uk'): string {
  if (first === null) return lang === 'en' ? 'unknown' : 'невідомо';
  // One record on the portal ends in the year 13015.
  if (last === null || last < first || last > 2100) return `${lang === 'en' ? 'from' : 'від'} ${first}`;
  return first === last ? `${first}` : `${first}–${last}`;
}

export function inscriptions(count: number, lang: 'uk' | 'en' = 'uk'): string {
  if (lang === 'en') return `${count} inscription${count === 1 ? '' : 's'}`;
  const word = { one: 'напис', few: 'написи' }[new Intl.PluralRules('uk').select(count) as 'one' | 'few'];
  return `${count} ${word ?? 'написів'}`;
}

/** The portal's font keeps some old letters in the private-use area. */
export const oldLetters = (value: string) =>
  value.normalize('NFC').replace(/\ue026/g, 'Ѳ').replace(/\ue027/g, 'ѳ').replace(/\ue02f/g, 'ꙗ');

/** The translation offers two readings or marks one with (?). */
export const isUnsure = (translation: string) => /\(\?\)|\p{L}\s?\/\s?\p{L}/u.test(translation);

const LANGUAGES: Record<string, string> = { chu: 'cu', ukr: 'uk', pol: 'pl', lat: 'la', grc: 'grc', deu: 'de' };
/** Language tag for a screen reader, from the ISO 639-3 link that the portal gives; some records have none. */
export const languageTag = (uri?: string | null) => LANGUAGES[uri?.split('/').pop() ?? ''] ?? 'und';
