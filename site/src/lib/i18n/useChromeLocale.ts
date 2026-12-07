import { useEffect, useState } from 'react';

export type ChromeLocale = 'en' | 'uk';

/** Same storage key as CourseLayout.astro chrome-locale runtime (#3671). */
export const CHROME_LOCALE_STORAGE_KEY = 'lu-chrome-locale';

/** Dispatched on <html> when the УКР/ENG toggle flips (optional; dataset mutation also works). */
export const CHROME_LOCALE_EVENT = 'lu-chrome-locale';

export function readChromeLocale(): ChromeLocale {
  if (typeof document === 'undefined') return 'en';
  return document.documentElement.dataset.chromeLocale === 'uk' ? 'uk' : 'en';
}

/**
 * Live site chrome locale from the header language toggle.
 */
export function useChromeLocale(enabled = true): ChromeLocale {
  const [locale, setLocale] = useState<ChromeLocale>(() => readChromeLocale());

  useEffect(() => {
    if (!enabled) return;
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
  }, [enabled]);

  return locale;
}

/**
 * Resolve activity chrome language. Live chrome locale wins over the legacy
 * MDX `isUkrainian` bake so the toggle actually switches button/step labels.
 */
export function useActivityIsUkrainian(_bakedProp?: boolean): boolean {
  return useChromeLocale() === 'uk';
}

export function isA1ActivityPage(): boolean {
  if (typeof window === 'undefined') return false;
  const track = window.location.pathname.split('/')[1];
  return track === 'a1' || track === 'a1-v1';
}

/**
 * An omitted A1 bake opts into live chrome. Other pages can omit the same
 * prop in existing MDX, so keep each component's historical default there.
 */
export function useBakedActivityIsUkrainian(bakedProp?: boolean, defaultIsUkrainian = false): boolean {
  const followToggle = bakedProp === undefined && isA1ActivityPage();
  const locale = useChromeLocale(followToggle);
  return bakedProp ?? (followToggle ? locale === 'uk' : defaultIsUkrainian);
}

/**
 * For A1 bilingual instruction strings authored as `UA — EN`, show the side
 * matching chrome locale. Plain single-language instructions pass through.
 */
export function chromeFacingBilingual(text: string | undefined, locale: ChromeLocale): string | undefined {
  if (!text) return text;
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
