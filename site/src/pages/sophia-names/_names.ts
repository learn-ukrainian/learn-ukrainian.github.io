/** Search and display rules for the Saint Sophia names page. The index comes from scripts/sophia_names. */

export interface NameEntry {
  ids: number[];
  aliases: string[];
  woman?: boolean;
  /** Modern dative in -ові/-еві, with the records where the wall shows the same ending. */
  dative?: string;
  ending?: number[];
}
/** First year, last year or null, wall panel, 1 when the portal has a drawing. */
export type RecordFacts = [number, number | null, string, number];
export type Names = Record<string, NameEntry>;
export type Records = Record<string, RecordFacts>;

export const normalize = (value: string) =>
  value.normalize('NFD').replace(/\u0301/g, '').normalize('NFC').trim().toLowerCase().replace(/[’ʼ`´]/g, "'");

/** Every spelling a visitor may type, mapped to the name in the index. */
export function spellings(names: Names): Map<string, string> {
  const map = new Map<string, string>();
  for (const [name, entry] of Object.entries(names)) for (const alias of entry.aliases) map.set(alias, name);
  // «Анна (Ганна)» answers to both; a name itself always wins over another name's alias.
  for (const name of Object.keys(names)) for (const part of name.split(/[ ()]+/)) if (part) map.set(normalize(part), name);
  for (const name of Object.keys(names)) map.set(normalize(name), name);
  return map;
}

/** Names with a spelling that starts with the same letter, for a visitor whose name is missing. */
export function nearby(typed: string, known: Map<string, string>): string[] {
  const letter = normalize(typed)[0];
  return [...new Set([...known].filter(([spelling]) => spelling[0] === letter).map(([, name]) => name))].slice(0, 8);
}

/** Records with the living dative first, then those with a drawing, then the oldest. */
export function order(entry: NameEntry, records: Records): number[] {
  const living = new Set(entry.ending);
  return [...entry.ids].sort(
    (a, b) =>
      Number(living.has(b)) - Number(living.has(a)) ||
      records[b][3] - records[a][3] ||
      records[a][0] - records[b][0],
  );
}

export function dates([first, last]: RecordFacts): string {
  if (last === null) return `від ${first}`;
  return first === last ? `${first}` : `${first}–${last}`;
}

export function inscriptions(count: number): string {
  const word = { one: 'напис', few: 'написи' }[new Intl.PluralRules('uk').select(count) as 'one' | 'few'];
  return `${count} ${word ?? 'написів'}`;
}

/** The portal's font keeps some old letters in the private-use area. */
export const oldLetters = (value: string) =>
  value.normalize('NFC').replace(/\ue026/g, 'Ѳ').replace(/\ue027/g, 'ѳ').replace(/\ue02f/g, 'ꙗ');

/** The name after "servant his" in the scholarly reading, without the editors' brackets. */
export function wallWord(reading: string): string {
  const plain = reading.replace(/[[\](){}<>?|/]/g, '');
  return plain.match(/раб\S*\s+(?:с?во[єеѥ]\S*|тво[єеѥ]\S*),?\s+([^\s.,]+)/i)?.[1] ?? '';
}

/** The translation offers two readings or marks one with (?). */
export const isUnsure = (translation: string) => /\(\?\)|\p{L}\s?\/\s?\p{L}/u.test(translation);

const LANGUAGES: Record<string, string> = { chu: 'cu', ukr: 'uk', pol: 'pl', lat: 'la', grc: 'grc', deu: 'de' };
/** Language tag for a screen reader, from the ISO 639-3 link that the portal gives; some records have none. */
export const languageTag = (uri?: string | null) => LANGUAGES[uri?.split('/').pop() ?? ''] ?? 'und';
