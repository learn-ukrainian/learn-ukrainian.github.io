import { TRAIL_POST_STRINGS } from '../strings';

export type TrailPostUiCue = 'paired' | 'uk';
export type TabSlot = 'lesson' | 'vocabulary' | 'activities' | 'resources' | 'custom';

export interface TabSpec {
  readonly rawLabel: string;
  readonly slot: TabSlot;
  readonly semanticSlug: string;
  readonly uk: string;
  readonly en?: string;
  readonly aliases: readonly string[];
}

export interface PanelDescriptor {
  readonly index: number;
  readonly id: string;
  readonly tabId: string;
  readonly spec: TabSpec;
}

export interface ResolvedHashTarget {
  readonly kind: 'default' | 'tab' | 'descendant' | 'unknown';
  readonly panelIndex: number;
  readonly element?: HTMLElement;
}

/**
 * Normalize a label into a URL-safe slug matching `site/src/starlight-compat/Tabs.astro`
 * (lower-case NFKD with non-letter/number runs replaced by hyphens).
 */
export function slugifyTabLabel(value: string): string {
  return (
    String(value || 'tab')
      .toLowerCase()
      .normalize('NFKD')
      .replace(/[^\p{Letter}\p{Number}]+/gu, '-')
      .replace(/^-+|-+$/g, '') || 'tab'
  );
}

/**
 * Strip only combining acute (U+0301) and grave (U+0300) stress marks while
 * preserving all letters, soft signs, apostrophes, and meaningful combining marks.
 */
export function stripStressMarks(value: string): string {
  return value.normalize('NFD').replace(/[\u0300\u0301]/g, '').normalize('NFC');
}

function normalizeAliasKey(value: string): string {
  return slugifyTabLabel(stripStressMarks(value));
}

const LESSON_ALIASES = Object.freeze(['lesson', 'урок']);
const VOCAB_ALIASES = Object.freeze(['vocabulary', 'словник', 'vocab']);
const ACTIVITIES_ALIASES = Object.freeze(['activities', 'вправи', 'зошит', 'work']);
const RESOURCES_ALIASES = Object.freeze(['resources', 'ресурси', 'refs']);

/**
 * Resolve a raw `<TabItem label="...">` into its canonical slot, semantic slug,
 * Trail Post display labels (`uk` + `en`), and accepted hash aliases.
 *
 * Per design.md ("Third panel"):
 * - Raw `Activities` and authored `Вправи` display `TRAIL_POST_STRINGS.practice` (`Вправи` / `Exercises`).
 * - Authored `Зошит` preserves `Зошит` verbatim while sharing the `activities` slot and aliases.
 * - Semantic slugs stay stable (`lesson`, `vocabulary`, `activities`, `resources`) for existing links.
 */
export function resolveTabSpec(rawLabel: string): TabSpec {
  const trimmed = rawLabel.trim();
  const key = normalizeAliasKey(trimmed);

  if (key === 'lesson' || key === 'урок') {
    return {
      rawLabel: trimmed,
      slot: 'lesson',
      semanticSlug: 'lesson',
      uk: TRAIL_POST_STRINGS.lesson.uk,
      en: TRAIL_POST_STRINGS.lesson.en,
      aliases: LESSON_ALIASES,
    };
  }
  if (key === 'vocabulary' || key === 'словник' || key === 'vocab') {
    return {
      rawLabel: trimmed,
      slot: 'vocabulary',
      semanticSlug: 'vocabulary',
      uk: TRAIL_POST_STRINGS.vocab.uk,
      en: TRAIL_POST_STRINGS.vocab.en,
      aliases: VOCAB_ALIASES,
    };
  }
  if (key === 'activities' || key === 'вправи' || key === 'work') {
    return {
      rawLabel: trimmed,
      slot: 'activities',
      semanticSlug: 'activities',
      uk: TRAIL_POST_STRINGS.practice.uk,
      en: TRAIL_POST_STRINGS.practice.en,
      aliases: ACTIVITIES_ALIASES,
    };
  }
  if (key === 'зошит') {
    return {
      rawLabel: trimmed,
      slot: 'activities',
      semanticSlug: 'activities',
      uk: 'Зошит',
      en: undefined,
      aliases: ACTIVITIES_ALIASES,
    };
  }
  if (key === 'resources' || key === 'ресурси' || key === 'refs') {
    return {
      rawLabel: trimmed,
      slot: 'resources',
      semanticSlug: 'resources',
      uk: TRAIL_POST_STRINGS.resources.uk,
      en: TRAIL_POST_STRINGS.resources.en,
      aliases: RESOURCES_ALIASES,
    };
  }

  const slug = slugifyTabLabel(trimmed);
  return {
    rawLabel: trimmed,
    slot: 'custom',
    semanticSlug: slug,
    uk: trimmed || 'Tab',
    en: undefined,
    aliases: Object.freeze([slug]),
  };
}

export function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function unescapeHtmlAttr(value: string): string {
  return value
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&#x27;/gi, "'")
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&');
}

/**
 * Decode Astro's serialized island prop tuples (`[0, val]` scalar/object, `[1, arr]` array).
 */
function decodeAstroProp(node: unknown): unknown {
  if (!Array.isArray(node) || node.length < 2) return node;
  const [tag, payload] = node;
  if (tag === 0) {
    if (payload && typeof payload === 'object' && !Array.isArray(payload)) {
      const out: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(payload as Record<string, unknown>)) {
        out[k] = decodeAstroProp(v);
      }
      return out;
    }
    return payload;
  }
  if (tag === 1 && Array.isArray(payload)) {
    return payload.map((item) => decodeAstroProp(item));
  }
  return payload;
}

interface NoscriptVocabRow {
  word: string;
  translation?: string;
  pos?: string;
  example?: string;
}

function extractVocabRowsFromIslandTag(openTag: string): NoscriptVocabRow[] | null {
  const propsMatch = openTag.match(/\bprops=(?:"([^"]*)"|'([^']*)')/);
  if (!propsMatch) return null;
  const rawProps = unescapeHtmlAttr(propsMatch[1] ?? propsMatch[2] ?? '');
  if (!rawProps) return null;
  try {
    const parsed = JSON.parse(rawProps) as Record<string, unknown>;
    const words = decodeAstroProp(parsed.words);
    if (!Array.isArray(words) || words.length === 0) return null;
    const rows: NoscriptVocabRow[] = [];
    for (const item of words) {
      if (!item || typeof item !== 'object') continue;
      const rec = item as Record<string, unknown>;
      const word = typeof rec.word === 'string' ? rec.word.trim() : '';
      if (!word) continue;
      rows.push({
        word,
        translation: typeof rec.translation === 'string' ? rec.translation.trim() : undefined,
        pos: typeof rec.pos === 'string' ? rec.pos.trim() : undefined,
        example: typeof rec.example === 'string' ? rec.example.trim() : undefined,
      });
    }
    return rows.length > 0 ? rows : null;
  } catch {
    return null;
  }
}

function componentNameFromIslandTag(openTag: string): string {
  const urlMatch = openTag.match(/\bcomponent-url=(?:"([^"]*)"|'([^']*)')/);
  const url = urlMatch ? (urlMatch[1] ?? urlMatch[2] ?? '') : '';
  const base = url.split('/').pop() ?? '';
  const stem = base.split('.')[0] ?? '';
  if (!stem) return 'exercise';
  return stem
    .replace(/([a-z0-9])([A-Z])/g, '$1-$2')
    .toLowerCase()
    .replace(/[^a-z0-9-]+/g, '-')
    .replace(/^-+|-+$/g, '') || 'exercise';
}

function renderExerciseNeedsScriptHtml(uiCue: TrailPostUiCue): string {
  const entry = TRAIL_POST_STRINGS.exerciseNeedsScript;
  const enHtml =
    uiCue === 'paired' ? ` <small class="tp-en-cue" lang="en">${escapeHtml(entry.en)}</small>` : '';
  return `<noscript><p class="tp-noscript-exercise" data-tp-noscript-exercise="true"><span lang="uk">${escapeHtml(entry.uk)}</span>${enHtml}</p></noscript>`;
}

function renderVocabNoscriptHtml(rows: readonly NoscriptVocabRow[]): string {
  const items = rows
    .map((row) => {
      const posLang = row.pos && !/[а-яіїєґ]/i.test(row.pos) ? ' lang="en"' : '';
      const posHtml = row.pos
        ? ` <span class="tp-noscript-vocab-pos"${posLang}>(${escapeHtml(row.pos)})</span>`
        : '';
      const transHtml = row.translation
        ? `<dd class="tp-noscript-vocab-trans" lang="en">${escapeHtml(row.translation)}</dd>`
        : '';
      const exHtml = row.example
        ? `<dd class="tp-noscript-vocab-example" lang="uk">${escapeHtml(row.example)}</dd>`
        : '';
      return `<div class="tp-noscript-vocab-item"><dt lang="uk">${escapeHtml(row.word)}${posHtml}</dt>${transHtml}${exHtml}</div>`;
    })
    .join('');
  return `<noscript><dl class="tp-noscript-vocab" data-tp-noscript-vocab="true">${items}</dl></noscript>`;
}

function renderPanelHeadingHtml(spec: TabSpec, uiCue: TrailPostUiCue): string {
  const enHtml =
    uiCue === 'paired' && spec.en
      ? ` <small class="tp-en-cue" lang="en">${escapeHtml(spec.en)}</small>`
      : '';
  return `<h2 class="tp-panel-heading"><span lang="uk">${escapeHtml(spec.uk)}</span>${enHtml}</h2>`;
}

function tagPanelHeadings(innerHtml: string): string {
  return innerHtml.replace(/<(h[2-6])\b([^>]*)>/gi, (full, tag: string, attrs: string) => {
    if (/\bdata-tp-anchor\s*=/.test(attrs) || /\btp-panel-heading\b/.test(attrs)) {
      return full;
    }
    const idMatch = attrs.match(/\bid=(?:"([^"]+)"|'([^']+)')/i);
    if (!idMatch) return full;
    const id = idMatch[1] ?? idMatch[2] ?? '';
    if (!id) return full;
    return `<${tag}${attrs} data-tp-anchor="heading:${escapeHtml(id)}">`;
  });
}

function enhancePanelIslands(
  innerHtml: string,
  slotKey: string,
  uiCue: TrailPostUiCue,
): string {
  let exerciseOrdinal = 0;
  let vocabOrdinal = 0;
  const islandRe = /(<astro-island\b[^>]*>)([\s\S]*?<\/astro-island>)/gi;

  return innerHtml.replace(islandRe, (full, openTag: string) => {
    const exerciseType = componentNameFromIslandTag(openTag);
    if (exerciseType === 'vocab-card') {
      const vocabRows = extractVocabRowsFromIslandTag(openTag);
      if (vocabRows) {
        vocabOrdinal += 1;
        const anchor = `vocab:${slotKey}:${vocabOrdinal}`;
        const domId = `tp-vocab-${slotKey}-${vocabOrdinal}`;
        return `<div class="tp-exercise-slot tp-vocab-slot" id="${domId}" data-tp-anchor="${anchor}" data-tp-exercise-type="${exerciseType}">${full}${renderVocabNoscriptHtml(vocabRows)}</div>`;
      }
    }

    exerciseOrdinal += 1;
    const anchor = `exercise:${slotKey}:${exerciseOrdinal}`;
    const domId = `tp-ex-${slotKey}-${exerciseOrdinal}`;
    return `<div class="tp-exercise-slot" id="${domId}" data-tp-anchor="${anchor}" data-tp-exercise-type="${exerciseType}">${full}${renderExerciseNeedsScriptHtml(uiCue)}</div>`;
  });
}

interface ExtractedSection {
  readonly start: number;
  readonly end: number;
  readonly openTag: string;
  readonly innerHtml: string;
}

/**
 * Extract top-level `<section ... data-tp-tab-panel="true" ...>...</section>`
 * elements while safely respecting nested `<section>` tags inside panel content.
 */
function extractTopLevelTabPanels(slotHtml: string): ExtractedSection[] {
  const results: ExtractedSection[] = [];
  const openMarkerRe = /<section\b[^>]*\bdata-tp-tab-panel=(?:"true"|'true')[^>]*>/gi;
  const sectionTagRe = /<\/?section\b[^>]*>/gi;

  let searchFrom = 0;
  while (searchFrom < slotHtml.length) {
    openMarkerRe.lastIndex = searchFrom;
    const match = openMarkerRe.exec(slotHtml);
    if (!match) break;

    const start = match.index;
    const openTag = match[0];
    const contentStart = start + openTag.length;

    let depth = 1;
    sectionTagRe.lastIndex = contentStart;
    let end = -1;
    let innerEnd = -1;

    while (depth > 0) {
      const tagMatch = sectionTagRe.exec(slotHtml);
      if (!tagMatch) break;
      const token = tagMatch[0];
      if (token.startsWith('</')) {
        depth -= 1;
        if (depth === 0) {
          innerEnd = tagMatch.index;
          end = tagMatch.index + token.length;
        }
      } else {
        depth += 1;
      }
    }

    if (end === -1 || innerEnd === -1) break;

    results.push({
      start,
      end,
      openTag,
      innerHtml: slotHtml.slice(contentStart, innerEnd),
    });
    searchFrom = end;
  }

  return results;
}

function readAttr(openTag: string, attrName: string): string {
  const re = new RegExp(`\\b${attrName}=(?:"([^"]*)"|'([^']*)')`, 'i');
  const m = openTag.match(re);
  if (!m) return '';
  return unescapeHtmlAttr(m[1] ?? m[2] ?? '');
}

/**
 * Transform SSR slot HTML from `<TabItem>` children into deterministic,
 * scripts-off-readable panels with stable `tab-panel-N`, heading, and exercise
 * addresses.
 */
export function enhancePanelSlotHtml(
  slotHtml: string,
  options: { uiCue: TrailPostUiCue },
): { html: string; panels: PanelDescriptor[] } {
  const sections = extractTopLevelTabPanels(slotHtml);
  const panels: PanelDescriptor[] = [];
  const parts: string[] = [];
  let cursor = 0;

  for (let index = 0; index < sections.length; index += 1) {
    const sec = sections[index];
    parts.push(slotHtml.slice(cursor, sec.start));

    const rawLabel = readAttr(sec.openTag, 'data-label') || `Tab ${index + 1}`;
    const spec = resolveTabSpec(rawLabel);
    const id = `tab-panel-${index}`;
    const tabId = `${id}-tab`;
    const slotKey = spec.slot === 'custom' ? spec.semanticSlug : spec.slot;

    panels.push({ index, id, tabId, spec });

    const enhancedInner =
      renderPanelHeadingHtml(spec, options.uiCue) +
      enhancePanelIslands(tagPanelHeadings(sec.innerHtml), slotKey, options.uiCue);

    const openAttrs = [
      'class="lu-tab-panel tp-tab-panel"',
      `id="${id}"`,
      'role="tabpanel"',
      `aria-labelledby="${tabId}"`,
      `data-label="${escapeHtml(spec.rawLabel)}"`,
      `data-display="${escapeHtml(spec.uk)}"`,
      `data-tp-tab="${escapeHtml(slotKey)}"`,
      `data-tp-slug="${escapeHtml(spec.semanticSlug)}"`,
      `data-tp-anchor="tab:${escapeHtml(slotKey)}"`,
      `data-tp-aliases="${escapeHtml(spec.aliases.join(','))}"`,
    ].join(' ');

    parts.push(`<section ${openAttrs}>${enhancedInner}</section>`);
    cursor = sec.end;
  }

  parts.push(slotHtml.slice(cursor));
  return { html: parts.join(''), panels };
}

/**
 * Safely decode a URL hash fragment once. Returns `null` on malformed
 * percent-encoding so callers fall back cleanly to readable content.
 */
export function safeDecodeFragment(rawHash: string): string | null {
  const stripped = rawHash.startsWith('#') ? rawHash.slice(1) : rawHash;
  if (!stripped) return '';
  try {
    return decodeURIComponent(stripped).trim();
  } catch {
    return null;
  }
}

/**
 * Resolve a URL hash fragment against a Trail Post reader's panels.
 *
 * Resolution priority (matching design.md "Fragment algorithm"):
 * 1. Exact authored descendant element ID inside a panel.
 * 2. Pre-stress-removal heading alias (matching after removing U+0300/U+0301).
 * 3. Legacy panel ID (`tab-panel-0`..`tab-panel-3`), `tab:<slot>`, semantic slug,
 *    Ukrainian tab name (including both `вправи` and `зошит`), or raw label.
 * 4. Stable `data-tp-anchor` address (e.g. `exercise:lesson:1`, `heading:...`).
 * 5. Unknown or malformed fragment -> opens panel 0 normally (`kind: 'unknown'`).
 */
export function resolveHashTarget(
  rawHash: string,
  panels: readonly HTMLElement[],
  doc: Document,
): ResolvedHashTarget {
  if (panels.length === 0) {
    return { kind: 'default', panelIndex: 0 };
  }

  const decoded = safeDecodeFragment(rawHash);
  if (decoded === null) {
    return { kind: 'unknown', panelIndex: 0 };
  }
  if (decoded === '') {
    return { kind: 'default', panelIndex: 0 };
  }

  // 1. Exact authored descendant inside a panel (not the panel itself).
  const direct = doc.getElementById(decoded);
  if (direct) {
    const exactPanelIndex = panels.indexOf(direct);
    if (exactPanelIndex >= 0) {
      return { kind: 'tab', panelIndex: exactPanelIndex };
    }
    const ownerIndex = panels.findIndex((panel) => panel.contains(direct));
    if (ownerIndex >= 0) {
      return { kind: 'descendant', panelIndex: ownerIndex, element: direct };
    }
  }

  // 2. Heading alias from before stress removal (compare stress-stripped IDs).
  const strippedLower = stripStressMarks(decoded).toLowerCase();
  const strippedSlug = normalizeAliasKey(decoded);
  for (let i = 0; i < panels.length; i += 1) {
    const headings = panels[i].querySelectorAll<HTMLElement>('h1[id], h2[id], h3[id], h4[id], h5[id], h6[id], [id]');
    for (const el of headings) {
      if (!el.id) continue;
      const elStripped = stripStressMarks(el.id).toLowerCase();
      if (elStripped === strippedLower || normalizeAliasKey(el.id) === strippedSlug) {
        return { kind: 'descendant', panelIndex: i, element: el };
      }
    }
  }

  // 3. Panel ID (`tab-panel-N`), `tab:<slot>`, semantic slug, Ukrainian tab name, or raw label.
  const lower = decoded.toLowerCase();
  for (let i = 0; i < panels.length; i += 1) {
    const panel = panels[i];
    if (panel.id.toLowerCase() === lower) {
      return { kind: 'tab', panelIndex: i };
    }
    if ((panel.dataset.tpAnchor ?? '').toLowerCase() === lower) {
      return { kind: 'tab', panelIndex: i };
    }
    const aliases = (panel.dataset.tpAliases ?? '')
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean);
    const labelSlug = slugifyTabLabel(panel.dataset.label ?? '');
    const slug = (panel.dataset.tpSlug ?? '').toLowerCase();
    if (
      strippedSlug === slug ||
      strippedSlug === labelSlug ||
      aliases.some((alias) => normalizeAliasKey(alias) === strippedSlug)
    ) {
      return { kind: 'tab', panelIndex: i };
    }
  }

  // 4. Stable `data-tp-anchor` descendant match (e.g. `exercise:lesson:1`, `heading:...`).
  for (let i = 0; i < panels.length; i += 1) {
    const anchored = panels[i].querySelectorAll<HTMLElement>('[data-tp-anchor]');
    for (const el of anchored) {
      if ((el.dataset.tpAnchor ?? '').toLowerCase() === lower) {
        return { kind: 'descendant', panelIndex: i, element: el };
      }
    }
  }

  // 5. Unknown fragment: open the lesson tab normally.
  return { kind: 'unknown', panelIndex: 0 };
}
