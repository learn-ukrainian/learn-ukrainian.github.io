import type { ChromeKey } from './i18n/chrome';

type Edition = {
  id: string;
  href: string;
  titleKey: ChromeKey;
  actionKey: ChromeKey;
  navKey: ChromeKey;
  descriptionKey: ChromeKey;
  statusKey: ChromeKey;
};

/** The new A1 course opened at `/a1/` with Lesson 1; the earlier 55-module course stays at `/a1-v1/`. */
export const a1PrimaryHref: '/a1/' | '/a1-v1/' = '/a1/';
export const a1NewIsPrimary = a1PrimaryHref === '/a1/';
const current = {
  id: 'a1', href: '/a1/',
  titleKey: a1NewIsPrimary ? 'home.track.a1New' : 'home.track.a1Preparing',
  actionKey: a1NewIsPrimary ? 'home.actionStartA1' : 'home.actionPreviewA1',
  navKey: a1NewIsPrimary ? 'nav.a1' : 'home.track.a1Preparing',
  descriptionKey: a1NewIsPrimary ? 'home.cardA1PublishedDesc' : 'home.cardA1Desc',
  statusKey: a1NewIsPrimary ? 'status.available' : 'status.planned',
} satisfies Edition;
export const a1PreviousEdition = {
  id: 'a1-v1', href: '/a1-v1/',
  // Plain-English labels for pages that carry no chrome keys (the course landing and its metadata).
  courseLabel: a1NewIsPrimary ? 'Previous A1 edition' : 'Available A1 course',
  courseStatus: a1NewIsPrimary ? 'Previous beginner course' : 'Available beginner course',
  titleKey: a1NewIsPrimary ? 'home.track.a1Previous' : 'home.track.a1Available',
  actionKey: 'home.actionOpenA1Previous',
  navKey: a1NewIsPrimary ? 'nav.a1Previous' : 'nav.a1',
  descriptionKey: 'home.cardA1PreviousDesc', statusKey: 'status.released',
} satisfies Edition & { courseLabel: string; courseStatus: string };

export const a1PrimaryEdition = a1NewIsPrimary ? current : a1PreviousEdition;
export const a1SecondaryEdition = a1NewIsPrimary ? a1PreviousEdition : current;

export function levelEntryHref(level: string): string {
  return level.toLowerCase() === 'a1' ? a1PrimaryHref : `/${level.toLowerCase()}/`;
}
