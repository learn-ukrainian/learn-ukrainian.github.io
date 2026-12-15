/**
 * Trail Post A1 motif registry and decorative SVG symbol helpers.
 *
 * Each small ornament (64x64 viewBox) is defined once per document inside a
 * hidden `<svg>` defs block and reused via `<use href="#tp-m-<id>">`.
 * Any `<title>` or `<desc>` inside source SVGs is stripped for decorative
 * symbol defs so assistive technology never announces decorative marks.
 */

import gridRaw from './grid.svg?raw';
import lozengeRaw from './lozenge.svg?raw';
import oakRaw from './oak.svg?raw';
import paperRaw from './paper.svg?raw';
import ramRaw from './ram.svg?raw';
import ridgeRaw from './ridge.svg?raw';
import tulipsRaw from './tulips.svg?raw';
import windRaw from './wind.svg?raw';

export type A1OrnamentId =
  | 'lozenge'
  | 'ram'
  | 'grid'
  | 'wind'
  | 'paper'
  | 'tulips'
  | 'ridge'
  | 'oak';

export type A1GroupCode =
  | 'A1.1'
  | 'A1.2'
  | 'A1.3'
  | 'A1.4'
  | 'A1.5'
  | 'A1.6'
  | 'A1.7'
  | 'A1.8';

export interface TrailPostArtProvenance {
  readonly subject: string;
  readonly source: string;
  readonly recordId?: string;
  readonly url: string;
  readonly note: string;
}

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

export const A1_SCENE_PROVENANCE: Readonly<{
  readonly day: TrailPostArtProvenance;
  readonly night: TrailPostArtProvenance;
}> = Object.freeze({
  day: Object.freeze({
    subject: 'Kosmach Hutsul horse in river-bend scene (day)',
    source: 'Ivan Honchar Museum, record 1584',
    recordId: '1584',
    url: 'https://honchar.org.ua/collections/detail/1584',
    note: 'Kosmach wax-resist horse; original digital interpretation with imagined Carpathian foothills.',
  }),
  night: Object.freeze({
    subject: 'Kosmach bird in river-bend scene (night)',
    source: 'Ivan Honchar Museum, record 1695',
    recordId: '1695',
    url: 'https://honchar.org.ua/collections/detail/1695',
    note: 'Kosmach wax-resist bird; original digital interpretation with imagined Carpathian foothills.',
  }),
});

export const A1_ORNAMENT_PROVENANCE: Readonly<Record<A1OrnamentId, TrailPostArtProvenance>> =
  Object.freeze({
    lozenge: Object.freeze({
      subject: 'Kosmach Hutsul pysanka divided lozenge',
      source: 'Ivan Honchar Museum, record 1584 (Konyky, NDF-4447)',
      recordId: '1584',
      url: 'https://honchar.org.ua/collections/detail/1584',
      note: 'Original digital interpretation. Colours and arrangement adapted.',
    }),
    ram: Object.freeze({
      subject: 'Opishnia ceramics ram-shaped vessel motif',
      source: 'Poshyvailo family museum, Opishnia',
      url: 'https://opishne-museum.gov.ua/excursion/marshrut-4/',
      note: 'Original digital adaptation, including colour and composition.',
    }),
    grid: Object.freeze({
      subject: 'Polissia counted embroidery grid',
      source: 'Academy survey pp. 20–21',
      url: 'https://www.etnolog.org.ua/pdf/stories/monografiji/2009/ist.dek.myst.pdf#page=20',
      note: 'Original digital interpretation. Colours and arrangement adapted.',
    }),
    wind: Object.freeze({
      subject: 'Middle Polissia wax-resist pysanka (Novyi Dorohyn)',
      source: 'Ivan Honchar Museum, record 1083',
      recordId: '1083',
      url: 'https://honchar.org.ua/collections/detail/1083',
      note: 'Original digital interpretation. Colours and arrangement adapted.',
    }),
    paper: Object.freeze({
      subject: 'Podillia vytynanka folded tree',
      source: 'Encyclopedia of Modern Ukraine (ESU)',
      url: 'https://esu.com.ua/article-34221',
      note: 'Original digital adaptation, including colour and composition.',
    }),
    tulips: Object.freeze({
      subject: 'Kherson pysanky tulip motif',
      source: 'Ivashkiv p. 1281',
      url: 'https://nz.lviv.ua/archiv/2024-5/24.pdf',
      note: 'Original digital interpretation. Colours and arrangement adapted.',
    }),
    ridge: Object.freeze({
      subject: 'Kosmach embroidery warm zigzags',
      source: 'Kolomyia museum study',
      url: 'https://www.kolomyya.org/museum/publications/03.htm',
      note: 'Original digital adaptation, including colour and composition.',
    }),
    oak: Object.freeze({
      subject: 'Sea of Azov oak-leaf pysanka (Zaporizhzhia oblast)',
      source: 'Ivan Honchar Museum, record 1354',
      recordId: '1354',
      url: 'https://honchar.org.ua/collections/detail/1354',
      note: 'Original digital interpretation. Colours and arrangement adapted.',
    }),
  });

const RAW_ORNAMENTS: Readonly<Record<A1OrnamentId, string>> = Object.freeze({
  lozenge: lozengeRaw,
  ram: ramRaw,
  grid: gridRaw,
  wind: windRaw,
  paper: paperRaw,
  tulips: tulipsRaw,
  ridge: ridgeRaw,
  oak: oakRaw,
});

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

/**
 * Extract the inner drawing markup from a 64x64 motif SVG for decorative symbol
 * reuse, stripping `<title>`, `<desc>`, and HTML comments so decorative icons
 * expose no accessible text.
 */
export function extractDecorativeSvgInner(rawSvg: string): string {
  const withoutOpen = rawSvg.replace(/^[\s\S]*?<svg\b[^>]*>/i, '');
  const withoutClose = withoutOpen.replace(/<\/svg>\s*$/i, '');
  return withoutClose
    .replace(/<!--[\s\S]*?-->/g, '')
    .replace(/<title\b[^>]*>[\s\S]*?<\/title>/gi, '')
    .replace(/<desc\b[^>]*>[\s\S]*?<\/desc>/gi, '')
    .trim();
}

export function getOrnamentSymbolId(id: A1OrnamentId): string {
  return `tp-m-${id}`;
}

export function getOrnamentInnerMarkup(id: A1OrnamentId): string {
  return extractDecorativeSvgInner(RAW_ORNAMENTS[id]);
}

/**
 * Build a hidden `<svg>` defs sprite containing only the requested ornament IDs,
 * each emitted once.
 */
export function buildOrnamentSpriteMarkup(ids: readonly A1OrnamentId[]): string {
  const unique = [...new Set(ids)];
  const symbols = unique
    .map(
      (id) =>
        `<symbol id="${getOrnamentSymbolId(id)}" viewBox="0 0 64 64">${getOrnamentInnerMarkup(id)}</symbol>`,
    )
    .join('');
  return `<svg class="tp-svgdef" aria-hidden="true" focusable="false" width="0" height="0">${symbols}</svg>`;
}
