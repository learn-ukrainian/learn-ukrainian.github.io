/** Search and display rules for the Saint Sophia names page. Every inscription comes live from the portal. */

/** One inscription from the portal's search, with the HTML removed from its texts. */
export interface Inscription {
  id: number;
  title: string;
  first: number | null;
  last: number | null;
  panel: string;
  genres: string[];
  reading: string;
  translation: string;
  english: string;
  language: string;
  photo: string;
  drawing?: string;
}

/** The typed name as the portal writes names: a capital first, a curly apostrophe, no stress mark. */
export function tidy(typed: string): string {
  const name = typed
    .normalize('NFD').replace(/\u0301/g, '').normalize('NFC')
    .replace(/['ʼ`´]/g, '’').replace(/[^\p{L}’ -]/gu, '').trim().toLowerCase();
  return name.charAt(0).toUpperCase() + name.slice(1);
}

const isLatin = (name: string) => /\p{Script=Latin}/u.test(name);

/** The part of a name that stays in every case form: «Олен» is in «Олена» and in «Олену». */
function stems(name: string): string[] {
  if (isLatin(name)) return [name];
  const stem = name.length > 3 ? name.replace(/[аеєиіїоуюяьй]$/, '') : name;
  // Федір, Федора: the vowel changes when an ending opens the syllable.
  return [...new Set([stem, stem.replace(/і(?=[^аеєиіїоуюяьй]$)/, 'о')])];
}

const HOLY = /(?<!\p{L})(?:(?:св\.|свят\S*|апостол\S*|архангел\S*|пророк\S*|мученик\S*|saints?|st\.?|holy|martyrs?|apostles?|archangels?|prophets?)(?:\s+\S+\s+[{(]?(?:та|і|й|and)[})]?)?|день)\s*[{([]?\s*$/iu;

/** What to ask the portal. Some of its texts write й and ї as two characters, and its search tells the two apart. */
export const queries = (name: string) => [...new Set(stems(name).flatMap((stem) => [stem, stem.normalize('NFD')]))];

/** Finds a name in any case form, but not a surname made from it and not a saint. */
function names(name: string, written: string): boolean {
  const text = written.normalize('NFC');
  const ending = isLatin(name) ? '' : '(?:[аяойьуюиії]|[оеє]м|[оеє]ю|[оеє]в[иі])?';
  const word = new RegExp(`(?<![\\p{L}’-])(?:${stems(name).join('|')})${ending}(?![\\p{L}’])`, 'gu');
  return [...text.matchAll(word)].some(({ index }) => !HOLY.test(text.slice(0, index)));
}

/**
 * The living dative: the name after "servant his" on the wall and in Ukrainian today.
 * Shown only when nothing but the letter и has changed.
 */
export function dative({ reading, translation }: Inscription, name: string): { wall: string; modern: string } | null {
  const wall = reading.replace(/[[\](){}<>?|/]/g, '').match(/раб\S*\s+(?:с?во[єеѥ]\S*|тво[єеѥ]\S*),?\s+([^\s.,]+)/i)?.[1] ?? '';
  const modern = (translation.match(/рабу\s+(?:с?во|тво)\S+\s+(\p{Lu}\p{L}*[оеє]в[иі])(?!\p{L})/u)?.[1] ?? '').replace(/и$/, 'і');
  if (!modern || wall.toLowerCase().replace(/^и|и$/g, 'і') !== modern.toLowerCase()) return null;
  return isLatin(name) || names(name, modern) ? { wall, modern } : null;
}

/** The inscriptions that name this person: the living dative first, then the oldest. */
export function pick(found: Inscription[], name: string): Inscription[] {
  const text = (one: Inscription) => (isLatin(name) ? one.english : one.translation);
  return [...new Map(found.map((one) => [one.id, one])).values()]
    // The portal marks captions of painted saints with these two genres.
    .filter((one) => !one.genres.some((genre) => genre === 'Signature' || genre === 'Theonym') && names(name, text(one)))
    .sort((a, b) => Number(!dative(a, name)) - Number(!dative(b, name)) || (a.first ?? 9999) - (b.first ?? 9999));
}

export function dates({ first, last }: Pick<Inscription, 'first' | 'last'>): string {
  if (first === null) return 'невідомо';
  // One record on the portal ends in the year 13015.
  if (last === null || last < first || last > 2100) return `від ${first}`;
  return first === last ? `${first}` : `${first}–${last}`;
}

export function inscriptions(count: number): string {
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
