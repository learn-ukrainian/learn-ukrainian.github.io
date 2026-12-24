// Checks of reader-visible text that the biographies and the history lessons share.
import { decodeHtmlEntities } from '../../src/trail-post/bio/markdown';

const UKRAINIAN_VOWEL_RE = /[аеєиіїоуюя]/giu;
const CYRILLIC_TOKEN_RE = /[\p{Script=Cyrillic}\u0301’'-]+/gu;

const STRAIGHT_APOS_WORD_RE =
  /[\p{Script=Cyrillic}\u0301’'-]*\p{Script=Cyrillic}'\p{Script=Cyrillic}[\p{Script=Cyrillic}\u0301’'-]*/gu;
const PAIRED_STRAIGHT_QUOTE_UK_RE = /"[^"\n]*\p{Script=Cyrillic}[^"\n]*"/gu;
const STRAY_STRAIGHT_QUOTE_UK_RE =
  /(?:^|[\s(«—–:,])"\p{Script=Cyrillic}[\p{Script=Cyrillic}\u0301’'-]*|[\p{Script=Cyrillic}\u0301’'-]*"(?=$|[\s.,;:!?)»—–])/gu;

const WIKI_HOST_RE = /(?:^|\.)wikipedia\.org$/i;

export const PARAGRAPHS_PER_MINUTE = 6.5;

export function storyStrings(value: unknown, location = ''): { location: string; text: string }[] {
  if (typeof value === 'string') return [{ location, text: value }];
  if (!value || typeof value !== 'object') return [];
  return Object.entries(value).flatMap(([key, child]) =>
    storyStrings(child, location ? `${location}.${key}` : key),
  );
}

export function variantMissingStress(variant: string): boolean {
  const tokens = variant.match(CYRILLIC_TOKEN_RE) ?? [];
  return tokens.some((token, idx) => {
    const syllables = (token.match(UKRAINIAN_VOWEL_RE) ?? []).length;
    if (syllables <= 1) return false;
    // Non-initial capitalized tokens in multi-word headwords (e.g. «На́кладом Ольги Франко»)
    // are proper names rather than the glossed headword; every other polysyllabic token must
    // carry its own U+0301 stress mark.
    if (idx > 0 && /^\p{Lu}/u.test(token)) return false;
    return !token.includes('\u0301');
  });
}

export function straightTypography(text: string): string[] {
  const found: string[] = [];
  const cleaned = text
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/`[^`]*`/g, ' ')
    .replace(/https?:\/\/\S+/g, ' ');

  for (const m of cleaned.matchAll(STRAIGHT_APOS_WORD_RE)) {
    found.push(`apostrophe | ${m[0]}`);
  }

  const withoutPairedQuotes = cleaned.replace(PAIRED_STRAIGHT_QUOTE_UK_RE, (match) => {
    found.push(`quote | ${match}`);
    return ' '.repeat(match.length);
  });

  for (const m of withoutPairedQuotes.matchAll(STRAY_STRAIGHT_QUOTE_UK_RE)) {
    found.push(`quote | ${m[0].trim()}`);
  }
  return found;
}

export function wikipediaUrls(text: string): string[] {
  const decoded = decodeHtmlEntities(text);
  const links = [...decoded.matchAll(/\bhref\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))/gi)].map(
    (match) => (match[1] ?? match[2] ?? match[3]).trim(),
  );
  const bare = decoded
    .replace(/<[^>]+>/g, ' ')
    .match(/(?<![\w./-])(?:(?:https?:)?\/\/)?(?:[\w-]+\.)*wikipedia\.org\b[^\s<>"'«»]*/gi);
  for (const url of bare ?? []) links.push(url.replace(/[.,;:!?)\]]+$/, ''));
  return [...new Set(links)].filter((url) => {
    const absolute = url.startsWith('//')
      ? `https:${url}`
      : url.includes('://')
        ? url
        : `https://${url}`;
    const parsed = URL.parse(absolute);
    return (
      parsed !== null && /^https?:$/.test(parsed.protocol) && WIKI_HOST_RE.test(parsed.hostname)
    );
  });
}

export function proseWithoutUrlsOrCode(text: string): string {
  return text
    .replace(/(?<!`)(`+)(?!`)[\s\S]*?(?<!`)\1(?!`)/g, ' ')
    .replace(/(?:https?:\/\/|www\.)[^\s<>"«»]+/gi, ' ');
}

export function mixedScriptWords(text: string): string[] {
  const words = proseWithoutUrlsOrCode(text).match(
    /[\p{L}\p{M}\p{N}]+(?:[’'][\p{L}\p{M}\p{N}]+)*/gu,
  );
  return [...new Set(words)].filter(
    (word) => /\p{Script=Latin}/u.test(word) && /\p{Script=Cyrillic}/u.test(word),
  );
}
