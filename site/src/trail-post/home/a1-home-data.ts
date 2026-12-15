/**
 * Data builder and fail-closed validator for the Trail Post A1 course home.
 *
 * Derives every group, count, lesson order, Ukrainian title, English title,
 * and route href from `site/src/data/a1-v1-modules.ts` and the published pages
 * in `site/src/content/docs/a1-v1/`. Never hand-types counts or titles, and
 * throws `TrailPostA1HomeError` if any listed lesson lacks a published page.
 */

import {
  A1_NON_MODULE_SLUGS,
  A1_UNITS,
  type A1UnitGroup,
} from '../../data/a1-v1-modules';
import {
  A1_GROUP_ORNAMENTS,
  type A1GroupCode,
  type A1OrnamentId,
} from '../art/motifs';

export const A1_COURSE_BASE_PATH = '/a1-v1/';

export class TrailPostA1HomeError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'TrailPostA1HomeError';
  }
}

export interface A1HomeLesson {
  readonly num: number;
  readonly numPadded: string;
  readonly slug: string;
  readonly href: string;
  readonly titleUk: string;
  readonly titleEn: string;
}

export interface A1HomeGroup {
  readonly code: A1GroupCode;
  readonly ornament: A1OrnamentId;
  readonly titleUk: string;
  readonly titleEn: string;
  readonly startNum: number;
  readonly endNum: number;
  readonly rangeLabel: string;
  readonly lessons: readonly A1HomeLesson[];
}

export interface A1HomeModel {
  readonly levelCode: string;
  readonly titleUk: string;
  readonly titleEn: string;
  readonly totalLessons: number;
  readonly firstLesson: A1HomeLesson;
  readonly groups: readonly A1HomeGroup[];
  readonly ornamentIds: readonly A1OrnamentId[];
}

/** Approved English subtitle for the A1 home heading (matches the Trail Post mockup). */
export const A1_HOME_TITLE_EN = 'First steps';

const UNIT_HEADER_RE = /^(A1\.\d+)\s*\[([^\]]+)\]$/;

export function padLessonNum(num: number): string {
  return String(num).padStart(2, '0');
}

/**
 * Strip Unicode combining acute/grave stress marks from display headings
 * while preserving letters, apostrophes, soft signs, and NFC composition.
 */
export function stripDisplayStress(text: string): string {
  return text.normalize('NFD').replace(/[\u0300\u0301]/g, '').normalize('NFC');
}

export function parseA1UnitHeader(rawUnit: string): {
  code: A1GroupCode;
  titleUk: string;
  titleEn: string;
} {
  const match = rawUnit.trim().match(UNIT_HEADER_RE);
  if (!match) {
    throw new TrailPostA1HomeError(
      `Invalid A1 unit header format: ${JSON.stringify(rawUnit)}`,
    );
  }
  const code = match[1] as A1GroupCode;
  if (!Object.prototype.hasOwnProperty.call(A1_GROUP_ORNAMENTS, code)) {
    throw new TrailPostA1HomeError(
      `No Trail Post ornament assignment exists for A1 group "${code}".`,
    );
  }
  const parts = match[2].split('·').map((part) => part.trim()).filter(Boolean);
  if (parts.length !== 2) {
    throw new TrailPostA1HomeError(
      `Expected bilingual "Ukrainian · English" label inside unit header: ${JSON.stringify(rawUnit)}`,
    );
  }
  return {
    code,
    titleUk: stripDisplayStress(parts[0]),
    titleEn: parts[1],
  };
}

/**
 * Extract the A1 home Ukrainian display title from the page frontmatter title
 * (e.g. "A1 · Перші кроки" -> { levelCode: "A1", titleUk: "Перші кроки" }).
 */
export function parseA1HomeTitle(rawPageTitle: string): {
  levelCode: string;
  titleUk: string;
} {
  const trimmed = stripDisplayStress(rawPageTitle.trim());
  if (!trimmed) {
    throw new TrailPostA1HomeError('A1 home page title must not be empty.');
  }
  const prefixMatch = trimmed.match(/^(A1(?:-v1)?)\s*·\s*(.+)$/);
  if (prefixMatch) {
    return {
      levelCode: 'A1',
      titleUk: prefixMatch[2].trim(),
    };
  }
  return {
    levelCode: 'A1',
    titleUk: trimmed,
  };
}

/**
 * Extract published `a1-v1` lesson slugs from Astro `docs` collection entries.
 */
export function extractPublishedA1V1Slugs(
  entries: readonly { readonly id: string; readonly data?: { readonly draft?: boolean } }[],
  isProd = true,
): Set<string> {
  const slugs = new Set<string>();
  for (const entry of entries) {
    const normalized = entry.id.replace(/\.mdx?$/, '').replace(/\/index$/, '');
    const segments = normalized.split('/');
    if (segments.length !== 2 || segments[0] !== 'a1-v1') continue;
    const slug = segments[1];
    if (!slug || A1_NON_MODULE_SLUGS.has(slug)) continue;
    if (entry.data?.draft && isProd) continue;
    slugs.add(slug);
  }
  return slugs;
}

/**
 * Build and validate the A1 home model from curriculum data and published pages.
 * Fails closed if any listed lesson has no published page.
 */
export function buildA1HomeModel(options: {
  readonly units?: readonly A1UnitGroup[];
  readonly publishedSlugs: ReadonlySet<string>;
  readonly pageTitle: string;
}): A1HomeModel {
  const units = options.units ?? A1_UNITS;
  if (units.length === 0) {
    throw new TrailPostA1HomeError('A1 course data contains zero groups.');
  }

  const { levelCode, titleUk } = parseA1HomeTitle(options.pageTitle);
  const seenSlugs = new Set<string>();
  const missingPages: string[] = [];
  const groups: A1HomeGroup[] = [];
  const ornamentIds: A1OrnamentId[] = [];
  let expectedNum = 1;

  for (const rawGroup of units) {
    const parsed = parseA1UnitHeader(rawGroup.unit);
    const ornament = A1_GROUP_ORNAMENTS[parsed.code];
    if (rawGroup.items.length === 0) {
      throw new TrailPostA1HomeError(`A1 group "${parsed.code}" has no lessons.`);
    }

    const lessons: A1HomeLesson[] = [];
    for (const item of rawGroup.items) {
      const slug = item.slug.trim();
      if (!slug) {
        throw new TrailPostA1HomeError(
          `A1 lesson #${item.num} in group "${parsed.code}" has an empty slug.`,
        );
      }
      if (seenSlugs.has(slug)) {
        throw new TrailPostA1HomeError(`Duplicate A1 lesson slug "${slug}".`);
      }
      seenSlugs.add(slug);

      if (item.num !== expectedNum) {
        throw new TrailPostA1HomeError(
          `A1 lesson "${slug}" has num=${item.num}, expected contiguous course order ${expectedNum}.`,
        );
      }
      expectedNum += 1;

      const lessonTitleUk = stripDisplayStress(item.title.trim());
      const lessonTitleEn = item.titleEn.trim();
      if (!lessonTitleUk || !lessonTitleEn) {
        throw new TrailPostA1HomeError(
          `A1 lesson "${slug}" (#${item.num}) must provide both Ukrainian and English titles.`,
        );
      }

      if (!options.publishedSlugs.has(slug)) {
        missingPages.push(`${padLessonNum(item.num)}:${slug}`);
      }

      lessons.push({
        num: item.num,
        numPadded: padLessonNum(item.num),
        slug,
        href: `${A1_COURSE_BASE_PATH}${slug}/`,
        titleUk: lessonTitleUk,
        titleEn: lessonTitleEn,
      });
    }

    const startNum = lessons[0].num;
    const endNum = lessons[lessons.length - 1].num;
    groups.push({
      code: parsed.code,
      ornament,
      titleUk: parsed.titleUk,
      titleEn: parsed.titleEn,
      startNum,
      endNum,
      rangeLabel: `№ ${padLessonNum(startNum)}–${padLessonNum(endNum)}`,
      lessons,
    });
    ornamentIds.push(ornament);
  }

  if (missingPages.length > 0) {
    throw new TrailPostA1HomeError(
      `Trail Post A1 home build stopped: ${missingPages.length} listed lesson(s) have no published page under ${A1_COURSE_BASE_PATH}: ${missingPages.join(', ')}`,
    );
  }

  const totalLessons = expectedNum - 1;
  const firstLesson = groups[0].lessons[0];

  return {
    levelCode,
    titleUk,
    titleEn: A1_HOME_TITLE_EN,
    totalLessons,
    firstLesson,
    groups,
    ornamentIds: [...new Set(ornamentIds)],
  };
}
