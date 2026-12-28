/**
 * A1 preview route classification and navigation shared with TrailPostShell.
 */

import { a1PrimaryEdition, a1PrimaryHref, a1SecondaryEdition } from '../../lib/a1-entry';
import { CHROME_STRINGS, chromeBoth } from '../../lib/i18n/chrome';
import { PUBLIC_CORE_TRACK_IDS, isPublicTrack } from '../../lib/public-tracks';
import { TRAIL_POST_STRINGS } from '../strings';

export interface TrailPostNavDestination {
  readonly href: string;
  readonly uk: string;
  readonly en?: string;
  readonly active: boolean;
  readonly external?: boolean;
}

export function normalizeTrailPostPath(currentPath = '/'): string {
  const trimmed = currentPath.trim() || '/';
  const withLeading = trimmed.startsWith('/') ? trimmed : `/${trimmed}`;
  return withLeading.endsWith('/') ? withLeading : `${withLeading}/`;
}

export function isTrailPostA1HomePath(currentPath = '/'): boolean {
  return normalizeTrailPostPath(currentPath) === '/a1-v1/';
}

export function isTrailPostA1LessonPath(currentPath = '/'): boolean {
  const canonical = normalizeTrailPostPath(currentPath);
  return canonical.startsWith('/a1-v1/') && canonical !== '/a1-v1/';
}

export function isTrailPostA1Path(currentPath = '/'): boolean {
  const canonical = normalizeTrailPostPath(currentPath);
  return canonical === '/a1-v1/' || canonical.startsWith('/a1-v1/');
}

export const newsPath = '/whats-new/';
export const feedPath = newsPath + 'atom.xml';

function newsLinks(path: string): TrailPostNavDestination[] {
  const active = path === newsPath;
  const links = [{ href: newsPath, ...chromeBoth('nav.whatsNew'), active }];
  if (active) links.push({ href: feedPath, ...chromeBoth('nav.atom'), active: false });
  return links;
}

function isDestinationActive(href: string, canonicalPath: string): boolean {
  if (href === '/') return canonicalPath === '/';
  if (href.startsWith('http://') || href.startsWith('https://')) return false;
  return canonicalPath === href || canonicalPath.startsWith(href);
}

/**
 * Primary inline links visible in the Trail Post A1 header bar.
 * Every label comes strictly from `site/src/trail-post/strings.ts`.
 */
export function buildTrailPostHeaderLinks(currentPath = '/'): TrailPostNavDestination[] {
  const canonical = normalizeTrailPostPath(currentPath);
  const courseMapHref = isTrailPostA1Path(canonical) ? '/a1-v1/' : a1PrimaryHref;
  return [
    {
      href: courseMapHref,
      uk: TRAIL_POST_STRINGS.map.uk,
      en: TRAIL_POST_STRINGS.map.en,
      active: canonical === courseMapHref,
    },
    {
      href: '/practice/',
      uk: TRAIL_POST_STRINGS.navPractice.uk,
      en: TRAIL_POST_STRINGS.navPractice.en,
      active: isDestinationActive('/practice/', canonical),
    },
    {
      href: '/search/',
      uk: TRAIL_POST_STRINGS.search.uk,
      en: TRAIL_POST_STRINGS.search.en,
      active: isDestinationActive('/search/', canonical),
    },
  ];
}

/**
 * Single disclosure menu holding the Trail Post site destinations.
 * Uses `site/src/trail-post/strings.ts` for every Trail Post key, Latin CEFR codes
 * for levels, and existing reviewed `CHROME_STRINGS` pairs for destinations
 * not yet present in `strings.ts`. Omits `/readings/` while it is being replaced
 * by the Trail Post anthology (#14078).
 */
export function buildTrailPostMenuDestinations(currentPath = '/'): TrailPostNavDestination[] {
  const canonical = normalizeTrailPostPath(currentPath);

  const a1Editions = [a1PrimaryEdition, a1SecondaryEdition].filter((edition) =>
    isPublicTrack(edition.id),
  );
  const a1Items: TrailPostNavDestination[] = a1Editions.map((edition, index) => {
    if (index === 0) {
      return {
        href: edition.href,
        uk: 'A1',
        active: isDestinationActive(edition.href, canonical),
      };
    }
    return {
      href: edition.href,
      uk: CHROME_STRINGS.uk[edition.navKey],
      en: CHROME_STRINGS.en[edition.navKey],
      active: isDestinationActive(edition.href, canonical),
    };
  });

  const otherCoreItems: TrailPostNavDestination[] = PUBLIC_CORE_TRACK_IDS
    .filter((id) => id !== 'a1' && id !== 'a1-v1')
    .map((id) => ({
      href: `/${id}/`,
      uk: id.toUpperCase(),
      active: isDestinationActive(`/${id}/`, canonical),
    }));

  return [
    {
      href: '/',
      uk: TRAIL_POST_STRINGS.courses.uk,
      en: TRAIL_POST_STRINGS.courses.en,
      active: canonical === '/',
    },
    ...newsLinks(canonical),
    ...a1Items,
    ...otherCoreItems,
    {
      href: '/words-of-the-day/',
      uk: CHROME_STRINGS.uk['nav.dailyWords'],
      en: CHROME_STRINGS.en['nav.dailyWords'],
      active: isDestinationActive('/words-of-the-day/', canonical),
    },
    {
      href: '/practice/',
      uk: TRAIL_POST_STRINGS.navPractice.uk,
      en: TRAIL_POST_STRINGS.navPractice.en,
      active: isDestinationActive('/practice/', canonical),
    },
    {
      href: '/lexicon/',
      uk: TRAIL_POST_STRINGS.atlas.uk,
      en: TRAIL_POST_STRINGS.atlas.en,
      active: isDestinationActive('/lexicon/', canonical),
    },
    ...(isPublicTrack('hist')
      ? [
          {
            href: '/hist/',
            uk: CHROME_STRINGS.uk['level.hist.name'],
            en: CHROME_STRINGS.en['level.hist.name'],
            active: isDestinationActive('/hist/', canonical),
          },
        ]
      : []),
    ...(isPublicTrack('bio')
      ? [
          {
            href: '/bio/',
            uk: CHROME_STRINGS.uk['level.bio.name'],
            en: CHROME_STRINGS.en['level.bio.name'],
            active: isDestinationActive('/bio/', canonical),
          },
        ]
      : []),
    {
      href: '/search/',
      uk: TRAIL_POST_STRINGS.search.uk,
      en: TRAIL_POST_STRINGS.search.en,
      active: isDestinationActive('/search/', canonical),
    },
    {
      href: 'https://github.com/learn-ukrainian/learn-ukrainian.github.io',
      uk: 'GitHub',
      active: false,
      external: true,
    },
  ];
}

export function buildTrailPostFooterLinks(currentPath = '/'): TrailPostNavDestination[] {
  const canonical = normalizeTrailPostPath(currentPath);
  const courseMapHref = isTrailPostA1Path(canonical) ? '/a1-v1/' : a1PrimaryHref;
  return [
    ...newsLinks(canonical),
    ...(canonical === newsPath && isPublicTrack('bio')
      ? [{ href: '/bio/', ...chromeBoth('level.bio.name'), active: false }]
      : []),
    {
      href: '/',
      uk: TRAIL_POST_STRINGS.courses.uk,
      en: TRAIL_POST_STRINGS.courses.en,
      active: canonical === '/',
    },
    {
      href: courseMapHref,
      uk: TRAIL_POST_STRINGS.map.uk,
      en: TRAIL_POST_STRINGS.map.en,
      active: canonical === courseMapHref,
    },
    {
      href: '/practice/',
      uk: TRAIL_POST_STRINGS.navPractice.uk,
      en: TRAIL_POST_STRINGS.navPractice.en,
      active: isDestinationActive('/practice/', canonical),
    },
    {
      href: '/lexicon/',
      uk: TRAIL_POST_STRINGS.atlas.uk,
      en: TRAIL_POST_STRINGS.atlas.en,
      active: isDestinationActive('/lexicon/', canonical),
    },
    {
      href: '/search/',
      uk: TRAIL_POST_STRINGS.search.uk,
      en: TRAIL_POST_STRINGS.search.en,
      active: isDestinationActive('/search/', canonical),
    },
    {
      href: 'https://github.com/learn-ukrainian/learn-ukrainian.github.io',
      uk: 'GitHub',
      active: false,
      external: true,
    },
  ];
}
