/**
 * Small marks of the Trail Post art register, and helpers that put them in a page.
 *
 * Each small ornament is defined once per document inside a
 * hidden `<svg>` defs block and reused via `<use href="#tp-m-<id>">`.
 * Decorative ornament SVGs must stay free of HTML comments, `<title>`, and
 * `<desc>` (the source of every drawing is in `register.json`); any forbidden
 * token stops the build so assistive technology never announces decorative marks.
 */

import register from './register.json';

/** Every small mark of the register. The page gets only the marks that it asks for. */
export type MarkId = keyof typeof register.marks;
export type A1OrnamentId = MarkId;

const MARK_FILES = import.meta.glob<string>(['./*.svg', '!./bend-*.svg', '../bio/rose.svg'], {
  query: '?raw',
  import: 'default',
  eager: true,
});

export type A1GroupCode =
  | 'A1.1'
  | 'A1.2'
  | 'A1.3'
  | 'A1.4'
  | 'A1.5'
  | 'A1.6'
  | 'A1.7'
  | 'A1.8';

/**
 * Primary-band ornament assignments for A1.1 through A1.8 (approved design).
 */
export const A1_GROUP_ORNAMENTS: Readonly<Record<A1GroupCode, A1OrnamentId>> = Object.freeze({
  'A1.1': 'lozenge',
  'A1.2': 'ram',
  'A1.3': 'grid',
  'A1.4': 'wind',
  'A1.5': 'paper',
  'A1.6': 'tulips',
  'A1.7': 'ridge',
  'A1.8': 'oak',
});

export const A1_BRAND_ORNAMENT: A1OrnamentId = 'lozenge';

export const A1_ORNAMENT_IDS: readonly A1OrnamentId[] = Object.freeze([
  'lozenge',
  'ram',
  'grid',
  'wind',
  'paper',
  'tulips',
  'ridge',
  'oak',
]);

export class TrailPostMotifError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'TrailPostMotifError';
  }
}

const FORBIDDEN_DECORATIVE_SVG_TOKENS = [
  '<!--',
  '-->',
  '--!>',
  '<title',
  '</title',
  '<desc',
  '</desc',
] as const;

/**
 * Extract the inner drawing markup from a motif SVG for decorative symbol
 * reuse, stopping the build if the source SVG contains comments, `<title>`,
 * or `<desc>`.
 */
export function extractDecorativeSvgInner(rawSvg: string): string {
  const trimmed = rawSvg.trim();
  const lower = trimmed.toLowerCase();
  const afterSvg = lower[4];
  const hasSvgOpen =
    lower.startsWith('<svg') &&
    (afterSvg === '>' ||
      afterSvg === ' ' ||
      afterSvg === '\t' ||
      afterSvg === '\n' ||
      afterSvg === '\r');
  if (!hasSvgOpen || !lower.endsWith('</svg>')) {
    throw new TrailPostMotifError('Decorative motif SVG must wrap its drawing in <svg>...</svg>.');
  }

  const openTagEnd = trimmed.indexOf('>');
  const closeTagStart = trimmed.length - '</svg>'.length;
  if (openTagEnd === -1 || closeTagStart <= openTagEnd) {
    throw new TrailPostMotifError('Decorative motif SVG must wrap its drawing in <svg>...</svg>.');
  }

  const inner = trimmed.slice(openTagEnd + 1, closeTagStart).trim();
  const innerLower = inner.toLowerCase();
  for (const token of FORBIDDEN_DECORATIVE_SVG_TOKENS) {
    if (innerLower.includes(token)) {
      throw new TrailPostMotifError(
        `Decorative motif SVG contains forbidden token "${token}"; remove comments, <title>, and <desc> from the source SVG.`,
      );
    }
  }

  return inner;
}

export function getOrnamentSymbolId(id: A1OrnamentId): string {
  return `tp-m-${id}`;
}

function markFile(id: MarkId): string {
  const { file } = register.marks[id];
  const raw = MARK_FILES[file.startsWith('.') ? file : `./${file}`];
  if (!raw) throw new TrailPostMotifError(`The register names a mark that has no file: ${file}`);
  // bio/rose.svg is also a page image and opens with its source; the register holds that source too.
  return raw.replace(/^(<svg[^>]*>\s*)<!--[\s\S]*?-->/, '$1');
}

export function getOrnamentInnerMarkup(id: MarkId): string {
  return extractDecorativeSvgInner(markFile(id));
}

/**
 * Build a hidden `<svg>` defs sprite containing only the requested ornament IDs,
 * each emitted once.
 */
export function buildOrnamentSpriteMarkup(ids: readonly A1OrnamentId[]): string {
  const unique = [...new Set(ids)];
  const symbols = unique
    .map((id) => {
      const viewBox = /viewBox="([^"]+)"/.exec(markFile(id))?.[1];
      if (!viewBox) throw new TrailPostMotifError(`The drawing of the mark ${id} has no viewBox.`);
      return `<symbol id="${getOrnamentSymbolId(id)}" viewBox="${viewBox}">${getOrnamentInnerMarkup(id)}</symbol>`;
    })
    .join('');
  return `<svg class="tp-svgdef" aria-hidden="true" focusable="false" width="0" height="0">${symbols}</svg>`;
}
