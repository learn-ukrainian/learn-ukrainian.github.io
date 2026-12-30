import { isValidAtlasSlug } from "./atlas-data-source.ts";
import { normalizeAtlasText } from "./normalize.ts";

export interface SearchRow {
  l: string;
  s: string;
  g: string | null;
  r?: string;
  k?: string;
  c?: string;
  cls?: string;
  t?: string;
}

/** A public-safe query form that resolves to an approved article record. */
export interface SearchAlias {
  a: string;
  k: string;
  s: string;
  h: string;
}

/** A typeahead result always navigates to an article, never to an alias row. */
export interface SearchResult {
  article: SearchRow;
  matchedAlias?: string;
  aliasKind?: string;
}

export interface SearchShardMeta {
  path: string;
  count: number;
  bytes: number;
  sha256: string;
}

export interface SearchShardManifest {
  schema: "atlas-search-shards";
  schemaVersion: 1;
  total: number;
  fullIndex: SearchShardMeta;
  shardCount: number;
  prefixMap: Record<string, string>;
  shards: Record<string, SearchShardMeta>;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** Runtime guard for one fetched search row (index, shard or alias target). */
export function isSearchRow(value: unknown): value is SearchRow {
  return isRecord(value) && typeof value.l === "string" && typeof value.s === "string" &&
    (value.g === null || typeof value.g === "string") &&
    ["r", "k", "c", "cls", "t"].every((key) => value[key] === undefined || typeof value[key] === "string");
}

export function isSearchAlias(value: unknown): value is SearchAlias {
  return isRecord(value) && ["a", "k", "s", "h"].every((key) => typeof value[key] === "string");
}

function isShardMeta(value: unknown): value is SearchShardMeta {
  return isRecord(value) && typeof value.path === "string" && typeof value.count === "number" &&
    typeof value.bytes === "number" && typeof value.sha256 === "string";
}

/** Runtime guard for the fetched `/lexicon/search-shards.json` manifest. */
export function isShardManifest(value: unknown): value is SearchShardManifest {
  return isRecord(value) && value.schema === "atlas-search-shards" && value.schemaVersion === 1 &&
    typeof value.total === "number" && typeof value.shardCount === "number" &&
    isShardMeta(value.fullIndex) && isRecord(value.prefixMap) && isRecord(value.shards) &&
    Object.values(value.prefixMap).every((key) => typeof key === "string") &&
    Object.values(value.shards).every(isShardMeta);
}

const CYRILLIC_RE = /[\u0400-\u04ff]/;
const LATIN_RE = /[A-Za-z]/;
const TOKEN_RE = /[\p{L}\p{N}_]+/gu;
const ESCAPE_RE = /[&<>"']/g;
const ESCAPE_MAP: Record<string, string> = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};

function escapeHtml(value: string): string {
  return value.replace(ESCAPE_RE, (c) => ESCAPE_MAP[c] ?? c);
}

function compareByLemma(a: SearchRow, b: SearchRow): number {
  const left = normalizeAtlasText(a.l);
  const right = normalizeAtlasText(b.l);
  if (left < right) return -1;
  if (left > right) return 1;
  return a.s < b.s ? -1 : a.s > b.s ? 1 : 0;
}

function firstTokenChars(value: string | null | undefined): string[] {
  const chars = new Set<string>();
  const normalized = normalize(value ?? "");
  for (const token of normalized.match(TOKEN_RE) ?? []) {
    const first = Array.from(token)[0];
    if (first) chars.add(first);
  }
  return [...chars];
}

export function normalize(q: string): string {
  return normalizeAtlasText(q);
}

export function searchShardPrefix(q: string): string | null {
  const normalized = normalize(q);
  return Array.from(normalized)[0] ?? null;
}

export function searchShardForQuery(
  manifest: SearchShardManifest,
  q: string,
): SearchShardMeta | null {
  const prefix = searchShardPrefix(q);
  if (!prefix) return null;
  const key = manifest.prefixMap[prefix];
  return key ? (manifest.shards[key] ?? null) : null;
}

export function searchShardKeysForRow(
  manifest: SearchShardManifest,
  row: SearchRow,
): string[] {
  const keys = new Set<string>();
  for (const value of [row.l, row.r, row.g]) {
    for (const char of firstTokenChars(value)) {
      const key = manifest.prefixMap[char];
      if (key && manifest.shards[key]) keys.add(key);
    }
  }
  return [...keys].sort();
}

export function buildSearchRowsByShard(
  manifest: SearchShardManifest,
  rows: SearchRow[],
): Map<string, SearchRow[]> {
  const rowsByShard = new Map<string, SearchRow[]>(
    Object.keys(manifest.shards).map((key) => [key, []]),
  );
  for (const row of rows) {
    for (const key of searchShardKeysForRow(manifest, row)) {
      rowsByShard.get(key)?.push(row);
    }
  }
  return rowsByShard;
}

function matchTier(row: SearchRow, nq: string): number | null {
  const hasLatin = LATIN_RE.test(nq);
  const hasCyrillic = CYRILLIC_RE.test(nq);
  const useLemma = hasCyrillic || !hasLatin;
  const useLatin = hasLatin;
  const lemma = normalizeAtlasText(row.l);
  const romanized = row.r ? normalize(row.r) : "";
  const gloss = row.g ? normalize(row.g) : "";

  if (useLemma && lemma === nq) return 0;
  if (useLemma && lemma.startsWith(nq)) return 1;
  if (useLatin && romanized.startsWith(nq)) return 2;
  if (useLemma && lemma.includes(nq)) return 3;
  if (useLatin && romanized.includes(nq)) return 4;
  if (useLatin && gloss.includes(nq)) return 5;
  return null;
}

export function rankMatches(rows: SearchRow[], q: string, limit = 12): SearchRow[] {
  const nq = normalize(q);
  if (!nq || limit <= 0) return [];

  return rows
    .map((row, index) => ({ row, index, tier: matchTier(row, nq) }))
    .filter((item): item is { row: SearchRow; index: number; tier: number } => item.tier !== null)
    .sort((a, b) => a.tier - b.tier || compareByLemma(a.row, b.row) || a.index - b.index)
    .slice(0, limit)
    .map((item) => item.row);
}

function aliasMatchTier(alias: SearchAlias, nq: string): number | null {
  const text = normalize(alias.a);
  if (text === nq) return 0;
  if (text.startsWith(nq)) return 1;
  if (text.includes(nq)) return 3;
  return null;
}

function rankAliasMatches(aliases: SearchAlias[], q: string): SearchAlias[] {
  const nq = normalize(q);
  if (!nq) return [];

  return aliases
    .map((alias, index) => ({ alias, index, tier: aliasMatchTier(alias, nq) }))
    .filter((item): item is { alias: SearchAlias; index: number; tier: number } => item.tier !== null)
    .sort(
      (a, b) =>
        a.tier - b.tier ||
        compareByLemma({ l: a.alias.a, s: a.alias.s, g: null }, { l: b.alias.a, s: b.alias.s, g: null }) ||
        a.index - b.index,
    )
    .map((item) => item.alias);
}

/**
 * Merge independently built article and alias artifacts for typeahead.
 *
 * Article matches always rank first. Alias rows can only add a target slug that
 * is not already represented by a direct article match, so one learner query
 * never renders a dead alias route or a duplicate result for the same article.
 */
export function rankSearchResults(
  articles: SearchRow[],
  aliases: SearchAlias[],
  q: string,
  limit = 12,
): SearchResult[] {
  if (!normalize(q) || limit <= 0) return [];

  const results: SearchResult[] = rankMatches(articles, q, limit).map((article) => ({ article }));
  const seenSlugs = new Set(results.map((result) => result.article.s));
  for (const alias of rankAliasMatches(aliases, q)) {
    if (seenSlugs.has(alias.s)) continue;
    seenSlugs.add(alias.s);
    results.push({
      article: { l: alias.h, s: alias.s, g: null },
      matchedAlias: alias.a,
      aliasKind: alias.k,
    });
    if (results.length >= limit) break;
  }
  return results;
}

export function highlight(text: string, q: string): string {
  const source = String(text).normalize("NFC");
  const needle = normalize(q);
  if (!needle) return escapeHtml(source);

  const haystack = normalizeAtlasText(source);
  const index = haystack.indexOf(needle);
  if (index < 0) return escapeHtml(source);

  const before = source.slice(0, index);
  const match = source.slice(index, index + needle.length);
  const after = source.slice(index + needle.length);
  return `${escapeHtml(before)}<mark>${escapeHtml(match)}</mark>${escapeHtml(after)}`;
}

// A missing fourth field means the display headword is already the canonical slug.
export type LandingEntry = [lemma: string, romanization: string, gloss: string | null, slug?: string];

export function isLandingSlug(slug: string): boolean {
  return isValidAtlasSlug(slug) && slug !== "." && slug !== ".." && slug !== "browse";
}

function landingKey(value: string): string {
  // A copied sentence can include a stop, and some Atlas expressions include their own question mark.
  return normalize(value).replace(/[’ʼ]/gu, "'").replace(/[.!?…]+$/u, "").trimEnd();
}

/** Name of the letter file (`/lexicon/landing-search/<name>.json`) for a query or a headword; null for no text. */
export function landingLetter(value: string): string | null {
  return landingKey(value).codePointAt(0)?.toString(16) ?? null;
}

/**
 * Split the landing rows by first letter. A row is in the file of its headword, its romanization and its
 * gloss, so that file holds every exact and starts-with match. The row order must stay: it settles ties.
 */
export function landingEntriesByLetter(entries: LandingEntry[]): Map<string, LandingEntry[]> {
  const files = new Map<string, LandingEntry[]>();
  for (const entry of entries) {
    for (const letter of new Set([entry[0], entry[1], entry[2] ?? ""].map(landingLetter))) {
      if (!letter) continue;
      const file = files.get(letter);
      if (file) file.push(entry);
      else files.set(letter, [entry]);
    }
  }
  return files;
}

/** Normalize the selected population once, outside the per-keystroke scan. */
export function prepareLandingSearch(data: unknown) {
  if (!Array.isArray(data) || !data.length) throw new Error("Missing Atlas search data");
  const entries = data.map((item) => {
    if (!Array.isArray(item) || (item.length !== 3 && item.length !== 4)) {
      throw new Error("Invalid Atlas search tuple");
    }
    const [l, r, g, s = l] = item;
    if (typeof l !== "string" || !l.trim() || typeof r !== "string" || !r.trim() ||
        (g !== null && typeof g !== "string") || typeof s !== "string" || !isLandingSlug(s)) {
      throw new Error("Invalid Atlas search fields");
    }
    const row: SearchRow = { l, r, g, s };
    return { row, lemma: landingKey(l), romanized: landingKey(r), gloss: landingKey(g ?? "") };
  });

  // `startsOnly` leaves out matches inside words, which a letter file cannot answer completely.
  return (query: string, startsOnly = false): SearchRow[] => {
    const key = landingKey(query);
    if (!key) return [];
    const latin = LATIN_RE.test(key);
    const matches = [];
    for (const entry of entries) {
      const { lemma, romanized, gloss } = entry;
      // Exact glosses must survive the result limit even for common substrings.
      const tier = lemma === key || (latin && romanized === key) ? 0
        : latin && gloss === key ? 1
        : lemma.startsWith(key) || (latin && romanized.startsWith(key)) ? 2
        : startsOnly ? null
        : lemma.includes(key) || (latin && romanized.includes(key)) ? 3
        : latin && gloss.includes(key) ? 4 : null;
      if (tier !== null) matches.push({ tier, entry });
    }
    return matches.sort((a, b) => a.tier - b.tier || a.entry.lemma.length - b.entry.lemma.length)
      .slice(0, 12).map(({ entry }) => entry.row);
  };
}
