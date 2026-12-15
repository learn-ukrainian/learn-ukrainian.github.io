import { useEffect, useState } from 'react';
import type { TrailPostUiCue } from '../../../reader/tabs-model';

export type ChromeLocale = 'en' | 'uk';

/** Same storage key as CourseLayout.astro chrome-locale runtime (#3671). */
export const CHROME_LOCALE_STORAGE_KEY = 'lu-chrome-locale';

/** Dispatched on <html> when the УКР/ENG toggle flips (optional; dataset mutation also works). */
export const CHROME_LOCALE_EVENT = 'lu-chrome-locale';

/**
 * Detect whether the current document is a Trail Post A1 lesson reader,
 * returning its lesson-fixed UI cue mode (`paired` through lesson 34,
 * `uk` from lesson 35), or `null` on utility/non-A1 pages (practice, Word Atlas, etc.).
 */
export function readTrailPostA1UiCue(): TrailPostUiCue | null {
  if (typeof document === 'undefined') return null;
  const reader = document.querySelector<HTMLElement>('[data-tp-reader="a1"][data-tp-ui-cue]');
  const cue = reader?.dataset.tpUiCue;
  return cue === 'paired' || cue === 'uk' ? cue : null;
}

export function readChromeLocale(): ChromeLocale {
  if (readTrailPostA1UiCue() !== null) return 'uk';
  if (typeof document === 'undefined') return 'en';
  return document.documentElement.dataset.chromeLocale === 'uk' ? 'uk' : 'en';
}

/**
 * Live site chrome locale from the header language toggle.
 * Inside Trail Post A1 lessons, returns fixed `'uk'` and disables toggle/storage observation.
 * On practice, Word Atlas, and other utility routes, behaves identically to the public site.
 */
export function useChromeLocale(enabled = true): ChromeLocale {
  const fixedInTrailPostA1 = readTrailPostA1UiCue() !== null;
  const [locale, setLocale] = useState<ChromeLocale>(() =>
    fixedInTrailPostA1 ? 'uk' : readChromeLocale(),
  );

  useEffect(() => {
    if (fixedInTrailPostA1 || !enabled) return;
    const el = document.documentElement;
    const sync = () => setLocale(readChromeLocale());
    sync();
    const obs = new MutationObserver(sync);
    obs.observe(el, { attributes: true, attributeFilter: ['data-chrome-locale'] });
    el.addEventListener(CHROME_LOCALE_EVENT, sync);
    window.addEventListener('storage', sync);
    return () => {
      obs.disconnect();
      el.removeEventListener(CHROME_LOCALE_EVENT, sync);
      window.removeEventListener('storage', sync);
    };
  }, [enabled, fixedInTrailPostA1]);

  return fixedInTrailPostA1 ? 'uk' : locale;
}

/**
 * Resolve activity chrome language. Inside Trail Post A1 lessons, fixed Ukrainian wins
 * over the header toggle, browser locale, and stale MDX `isUkrainian={false}` bakes.
 */
export function useActivityIsUkrainian(_bakedProp?: boolean): boolean {
  const fixedInTrailPostA1 = readTrailPostA1UiCue() !== null;
  const locale = useChromeLocale(!fixedInTrailPostA1);
  return fixedInTrailPostA1 || locale === 'uk';
}

export function isA1ActivityPage(): boolean {
  if (readTrailPostA1UiCue() !== null) return true;
  if (typeof window === 'undefined') return false;
  const track = window.location.pathname.split('/')[1];
  return track === 'a1' || track === 'a1-v1';
}

/**
 * Inside Trail Post A1 lessons, fixed Ukrainian overrides stale MDX `isUkrainian={false}`
 * bakes so shared exercise controls follow the lesson's fixed language policy.
 * On non-A1 and utility pages, preserves the existing historical behavior.
 */
export function useBakedActivityIsUkrainian(bakedProp?: boolean, defaultIsUkrainian = false): boolean {
  const fixedInTrailPostA1 = readTrailPostA1UiCue() !== null;
  const followToggle = !fixedInTrailPostA1 && bakedProp === undefined && isA1ActivityPage();
  const locale = useChromeLocale(followToggle);
  if (fixedInTrailPostA1) return true;
  return bakedProp ?? (followToggle ? locale === 'uk' : defaultIsUkrainian);
}

/**
 * Preserve English explanations, instructions, and glosses inside Trail Post A1 lessons
 * without splitting prose on a dash. Legacy/utility callers keep the existing behavior.
 */
export function chromeFacingBilingual(text: string | undefined, locale: ChromeLocale): string | undefined {
  if (!text) return text;
  if (readTrailPostA1UiCue() !== null) return text;
  const parts = text.split(/\s+—\s+/);
  if (parts.length < 2) return text;
  const ua = parts[0]?.trim() ?? '';
  const en = parts.slice(1).join(' — ').trim();
  if (!ua || !en) return text;
  const uaHasCyrillic = /[\u0400-\u04FF]/.test(ua);
  const enHasLatin = /[A-Za-z]/.test(en);
  if (!uaHasCyrillic || !enHasLatin) return text;
  return locale === 'uk' ? ua : en;
}
