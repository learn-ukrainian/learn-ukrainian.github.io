/**
 * Unit tests for the Trail Post A1 lesson reader (preview only).
 *
 * Defect classes covered:
 * 1. A1 interface language boundary drifting from `a1-m35-54` in `pedagogy_config.py`
 *    or failing to reject invalid lesson positions.
 * 2. Trail Post `useChromeLocale` leaking header toggle / stale `isUkrainian={false}`
 *    bakes into A1 lessons, stripping English instructions, or breaking live toggle
 *    behavior on utility routes (`/practice/`, `/lexicon/`).
 * 3. SSR panel enhancement corrupting nested `<section>` tags, dropping stable
 *    addresses, or omitting scripts-off headings, vocab fallback, or exercise notices.
 * 4. Fragment resolution failing on English slugs, Ukrainian tab names (including
 *    `зошит`), `tab-panel-0..3`, hidden headings, pre-stress-removal aliases,
 *    or throwing on malformed percent-encoding.
 * 5. Tab controller breaking WAI-ARIA manual-activation keyboard flow, focus
 *    re-entry restoration, `HashTabSync` suppression, scroll-after-interaction guard,
 *    Back/Forward history, or leaking paired English cues onto lesson 35+.
 */

import React from 'react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { act, cleanup, render, screen } from '@testing-library/react';
import {
  getA1UkOnlyBoundary,
  parseA1ImmersionBandsFromSource,
  parseA1LessonRoute,
  resolveA1UiCue,
  TrailPostBandError,
} from '@site/src/trail-post/reader/a1-band';
import {
  enhancePanelSlotHtml,
  resolveHashTarget,
  resolveTabSpec,
  slugifyTabLabel,
  stripStressMarks,
} from '@site/src/trail-post/reader/tabs-model';
import {
  annotatePairedExerciseControls,
  initTrailPostReader,
} from '@site/src/trail-post/reader/controller';
import {
  CHROME_LOCALE_EVENT,
  chromeFacingBilingual,
  readChromeLocale,
  useActivityIsUkrainian,
  useBakedActivityIsUkrainian,
  useChromeLocale,
} from '@site/src/trail-post/replace/lib/i18n/useChromeLocale';
import { TRAIL_POST_STRINGS } from '@site/src/trail-post/strings';

function mountReaderDom(options: { uiCue?: 'paired' | 'uk'; readerKind?: 'a1' | 'other' } = {}) {
  const uiCue = options.uiCue ?? 'paired';
  const readerKind = options.readerKind ?? 'a1';
  const rawSlot = [
    `<section class="lu-tab-panel" data-tp-tab-panel="true" data-label="Lesson">`,
    `<h2 id="sound-first-letter-second">Sound First, Letter Second</h2>`,
    `<h2 id="слу́хай-зошит-підсумок">Слу́хай, зошит, підсумок</h2>`,
    `<section class="nested-note"><p>Nested section stays inside panel 0.</p></section>`,
    `<astro-island component-url="/_astro/Quiz.AB12cd.js" props="{}"></astro-island>`,
    `</section>`,
    `<section class="lu-tab-panel" data-tp-tab-panel="true" data-label="Vocabulary">`,
    `<astro-island component-url="/_astro/VocabCard.XY99zz.js" props='{"words":[1,[[0,{"word":[0,"звук"],"translation":[0,"sound"],"pos":[0,"noun"],"example":[0,"Це звук [а]."]}]]]}'></astro-island>`,
    `<astro-island component-url="/_astro/FlashcardDeck.QQ11aa.js" props="{}"></astro-island>`,
    `</section>`,
    `<section class="lu-tab-panel" data-tp-tab-panel="true" data-label="Activities">`,
    `<h3 id="meet-склади">Meet склади</h3>`,
    `<details id="hidden-details"><summary>More</summary><h4 id="inside-disclosure">Inside disclosure</h4></details>`,
    `<astro-island component-url="/_astro/FillIn.CD34ef.js" props="{}"></astro-island>`,
    `</section>`,
    `<section class="lu-tab-panel" data-tp-tab-panel="true" data-label="Resources">`,
    `<h3 id="books-list">Books</h3>`,
    `</section>`,
  ].join('');

  const { html, panels } = enhancePanelSlotHtml(rawSlot, { uiCue });
  const tabButtons = panels
    .map(
      (p) =>
        `<button type="button" class="tp-tab-button" role="tab" id="${p.tabId}" aria-controls="${p.id}" aria-selected="${p.index === 0 ? 'true' : 'false'}" tabindex="${p.index === 0 ? '0' : '-1'}" data-tp-tab-index="${p.index}" data-tp-tab="${p.spec.slot}">${p.spec.uk}${uiCue === 'paired' && p.spec.en ? `<small lang="en">${p.spec.en}</small>` : ''}</button>`,
    )
    .join('');

  document.body.innerHTML = `
    <div class="lu-tabs tp-reader" data-tp-reader="${readerKind}" data-tp-ui-cue="${uiCue}">
      <div class="tp-tabs" role="tablist" aria-label="Урок">${tabButtons}</div>
      <div class="lu-tab-panels tp-tab-panels">${html}</div>
    </div>
  `;

  return {
    root: document.querySelector<HTMLElement>('.tp-reader')!,
    tabs: Array.from(document.querySelectorAll<HTMLButtonElement>('[role="tab"]')),
    panels: Array.from(document.querySelectorAll<HTMLElement>('[role="tabpanel"]')),
  };
}

describe('A1 interface language boundary (scripts/curriculum/pedagogy_config.py)', () => {
  test('defect class: boundary mismatch — derives lesson 34 paired vs lesson 35 Ukrainian-only from a1-m35-54', () => {
    expect(getA1UkOnlyBoundary()).toBe(35);

    const lesson1 = resolveA1UiCue(1);
    expect(lesson1.cue).toBe('paired');
    expect(lesson1.bandKey).toBe('a1-m01-03');

    const lesson34 = resolveA1UiCue(34);
    expect(lesson34.cue).toBe('paired');
    expect(lesson34.bandKey).toBe('a1-m25-34');
    expect(lesson34.firstUkOnlyPosition).toBe(35);

    const lesson35 = resolveA1UiCue(35);
    expect(lesson35.cue).toBe('uk');
    expect(lesson35.bandKey).toBe('a1-m35-54');
    expect(lesson35.firstUkOnlyPosition).toBe(35);

    const lesson55 = resolveA1UiCue(55);
    expect(lesson55.cue).toBe('uk');
    expect(lesson55.bandKey).toBe('a1-m55+');
  });

  test('defect class: fail-open on invalid lesson position or corrupt policy config', () => {
    expect(() => resolveA1UiCue(0)).toThrow(TrailPostBandError);
    expect(() => resolveA1UiCue(-3)).toThrow(TrailPostBandError);
    expect(() => resolveA1UiCue(34.5)).toThrow(TrailPostBandError);
    expect(() => resolveA1UiCue(Number.NaN)).toThrow(TrailPostBandError);
    expect(() => parseA1ImmersionBandsFromSource('no policy here')).toThrow(TrailPostBandError);
  });

  test('defect class: misclassifying non-A1 or level-index routes as A1 lessons', () => {
    expect(parseA1LessonRoute('/a1-v1/sounds-letters-and-hello/')).toEqual({
      track: 'a1-v1',
      routeId: 'a1-v1/sounds-letters-and-hello',
    });
    expect(parseA1LessonRoute('/a1/first-conversations/1/')).toEqual({
      track: 'a1',
      routeId: 'a1/first-conversations/1',
    });
    expect(parseA1LessonRoute('/a1-v1/')).toBeNull();
    expect(parseA1LessonRoute('/a2/a2-bridge/')).toBeNull();
    expect(parseA1LessonRoute('/practice/')).toBeNull();
    expect(parseA1LessonRoute('/lexicon/звук/')).toBeNull();
  });
});

describe('Trail Post useChromeLocale replacement', () => {
  afterEach(() => {
    cleanup();
    document.body.innerHTML = '';
    delete document.documentElement.dataset.chromeLocale;
  });

  function LocaleProbe({ bakedProp }: { bakedProp?: boolean }) {
    const locale = useChromeLocale();
    const activityUk = useActivityIsUkrainian(bakedProp);
    const bakedUk = useBakedActivityIsUkrainian(bakedProp, false);
    const bilingual = chromeFacingBilingual('Обери відповідь — Choose the answer', locale);
    return (
      <div>
        <span data-testid="locale">{locale}</span>
        <span data-testid="activity-uk">{String(activityUk)}</span>
        <span data-testid="baked-uk">{String(bakedUk)}</span>
        <span data-testid="bilingual">{bilingual}</span>
      </div>
    );
  }

  test('defect class: header toggle or stale isUkrainian={false} bake overriding A1 lesson language', () => {
    document.documentElement.dataset.chromeLocale = 'en';
    document.body.innerHTML = '<div data-tp-reader="a1" data-tp-ui-cue="paired"></div>';

    render(<LocaleProbe bakedProp={false} />);
    expect(readChromeLocale()).toBe('uk');
    expect(screen.getByTestId('locale').textContent).toBe('uk');
    expect(screen.getByTestId('activity-uk').textContent).toBe('true');
    expect(screen.getByTestId('baked-uk').textContent).toBe('true');
    // English instructions inside the lesson must not be stripped by dash-splitting.
    expect(screen.getByTestId('bilingual').textContent).toBe('Обери відповідь — Choose the answer');

    // Flipping the site language toggle has no effect inside an A1 lesson.
    act(() => {
      document.documentElement.dataset.chromeLocale = 'en';
      document.documentElement.dispatchEvent(new CustomEvent(CHROME_LOCALE_EVENT));
    });
    expect(screen.getByTestId('locale').textContent).toBe('uk');
    expect(screen.getByTestId('activity-uk').textContent).toBe('true');
  });

  test('defect class: breaking live header language toggle on practice and Word Atlas routes', async () => {
    document.documentElement.dataset.chromeLocale = 'en';
    document.body.innerHTML = '<main data-page="practice"></main>';

    render(<LocaleProbe bakedProp={undefined} />);
    expect(readChromeLocale()).toBe('en');
    expect(screen.getByTestId('locale').textContent).toBe('en');
    expect(screen.getByTestId('activity-uk').textContent).toBe('false');
    expect(screen.getByTestId('bilingual').textContent).toBe('Choose the answer');

    await act(async () => {
      document.documentElement.dataset.chromeLocale = 'uk';
      document.documentElement.dispatchEvent(new CustomEvent(CHROME_LOCALE_EVENT));
      await Promise.resolve();
    });
    expect(screen.getByTestId('locale').textContent).toBe('uk');
    expect(screen.getByTestId('activity-uk').textContent).toBe('true');
    expect(screen.getByTestId('bilingual').textContent).toBe('Обери відповідь');
  });
});

describe('SSR panel enhancement, stable addresses, and scripts-off fallbacks', () => {
  test('defect class: Activities relabeling or Зошит overwrite breaking tab spec contract', () => {
    expect(resolveTabSpec('Activities')).toMatchObject({
      slot: 'activities',
      semanticSlug: 'activities',
      uk: TRAIL_POST_STRINGS.practice.uk,
      en: TRAIL_POST_STRINGS.practice.en,
    });
    expect(resolveTabSpec('Зошит')).toMatchObject({
      slot: 'activities',
      semanticSlug: 'activities',
      uk: 'Зошит',
      en: undefined,
    });
    expect(stripStressMarks('Слу́хай, зошит, підсумок')).toBe('Слухай, зошит, підсумок');
    expect(slugifyTabLabel('Activities')).toBe('activities');
  });

  test('defect class: nested section truncation, unstable anchors, or missing scripts-off notice', () => {
    const { root, panels } = mountReaderDom({ uiCue: 'paired' });
    expect(panels).toHaveLength(4);
    expect(panels.map((p) => p.id)).toEqual([
      'tab-panel-0',
      'tab-panel-1',
      'tab-panel-2',
      'tab-panel-3',
    ]);
    expect(panels.map((p) => p.dataset.tpAnchor)).toEqual([
      'tab:lesson',
      'tab:vocabulary',
      'tab:activities',
      'tab:resources',
    ]);

    // Nested section stays intact inside panel 0.
    expect(panels[0].querySelector('.nested-note')?.textContent).toContain('Nested section stays inside panel 0.');

    // Headings carry build-stable data-tp-anchor addresses.
    expect(panels[0].querySelector('#sound-first-letter-second')?.getAttribute('data-tp-anchor')).toBe(
      'heading:sound-first-letter-second',
    );
    expect(panels[2].querySelector('#meet-склади')?.getAttribute('data-tp-anchor')).toBe(
      'heading:meet-склади',
    );

    // Exercises get deterministic slot anchors independent of Vite chunk hashes.
    const lessonEx = panels[0].querySelector<HTMLElement>('[data-tp-anchor="exercise:lesson:1"]');
    expect(lessonEx?.id).toBe('tp-ex-lesson-1');
    expect(lessonEx?.dataset.tpExerciseType).toBe('quiz');

    const activityEx = panels[2].querySelector<HTMLElement>('[data-tp-anchor="exercise:activities:1"]');
    expect(activityEx?.id).toBe('tp-ex-activities-1');
    expect(activityEx?.dataset.tpExerciseType).toBe('fill-in');

    // Scripts-off HTML includes reviewed Ukrainian + English line on paired lessons,
    // plus decoded static vocabulary list inside <noscript>.
    const noscriptHtml = root.innerHTML;
    expect(noscriptHtml).toContain(TRAIL_POST_STRINGS.exerciseNeedsScript.uk);
    expect(noscriptHtml).toContain(TRAIL_POST_STRINGS.exerciseNeedsScript.en);
    expect(noscriptHtml).toContain('tp-noscript-vocab');
    expect(noscriptHtml).toContain('звук');
    expect(noscriptHtml).toContain('class="tp-noscript-vocab-pos" lang="en">(noun)</span>');
    expect(noscriptHtml).toContain('Це звук [а].');

    // From lesson 35 (`uk`), scripts-off exercise notice omits the English partner.
    const ukOnly = mountReaderDom({ uiCue: 'uk' });
    expect(ukOnly.root.innerHTML).toContain(TRAIL_POST_STRINGS.exerciseNeedsScript.uk);
    expect(ukOnly.root.innerHTML).not.toContain(TRAIL_POST_STRINGS.exerciseNeedsScript.en);
  });
});

describe('Fragment resolution and WAI-ARIA tab controller', () => {
  let cleanupController: (() => void) | undefined;

  beforeEach(() => {
    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/');
    delete window.__learnUkrainianHashTabSyncInstalled;
  });

  afterEach(() => {
    cleanupController?.();
    cleanupController = undefined;
    document.body.innerHTML = '';
    vi.restoreAllMocks();
  });

  test('defect class: broken legacy hash links, Ukrainian tab slugs, stress aliases, or malformed hash crash', () => {
    const { panels } = mountReaderDom({ uiCue: 'paired' });

    expect(resolveHashTarget('#lesson', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 0 });
    expect(resolveHashTarget('#vocabulary', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 1 });
    expect(resolveHashTarget('#activities', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 2 });
    expect(resolveHashTarget('#resources', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 3 });

    // Ukrainian tab names including both workbook names (raw and percent-encoded).
    expect(resolveHashTarget('#урок', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 0 });
    expect(resolveHashTarget('#словник', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 1 });
    expect(resolveHashTarget('#вправи', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 2 });
    expect(resolveHashTarget('#зошит', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 2 });
    expect(resolveHashTarget(`#${encodeURIComponent('ресурси')}`, panels, document)).toMatchObject({
      kind: 'tab',
      panelIndex: 3,
    });

    // Legacy panel IDs.
    expect(resolveHashTarget('#tab-panel-0', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 0 });
    expect(resolveHashTarget('#tab-panel-2', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 2 });
    expect(resolveHashTarget('#tab-panel-3', panels, document)).toMatchObject({ kind: 'tab', panelIndex: 3 });

    // Descendant heading inside hidden tab & pre-stress-removal alias.
    const hiddenHeading = resolveHashTarget('#meet-склади', panels, document);
    expect(hiddenHeading.kind).toBe('descendant');
    expect(hiddenHeading.panelIndex).toBe(2);
    expect(hiddenHeading.element?.id).toBe('meet-склади');

    const stressAlias = resolveHashTarget('#слухай-зошит-підсумок', panels, document);
    expect(stressAlias.kind).toBe('descendant');
    expect(stressAlias.panelIndex).toBe(0);
    expect(stressAlias.element?.id).toBe('слу́хай-зошит-підсумок');

    // Stable exercise anchor.
    const exAnchor = resolveHashTarget('#exercise:activities:1', panels, document);
    expect(exAnchor.kind).toBe('descendant');
    expect(exAnchor.panelIndex).toBe(2);

    // Unknown and malformed fragments open tab 0 without throwing.
    expect(resolveHashTarget('#unknown-place', panels, document)).toEqual({ kind: 'unknown', panelIndex: 0 });
    expect(resolveHashTarget('#%E0%A4%A', panels, document)).toEqual({ kind: 'unknown', panelIndex: 0 });
  });

  test('defect class: WAI-ARIA tabs violating manual activation, wrap order, or re-entry focus restoration', () => {
    const { root, tabs, panels } = mountReaderDom({ uiCue: 'paired' });
    cleanupController = initTrailPostReader(root);

    // Legacy HashTabSync must be disarmed.
    expect(window.__learnUkrainianHashTabSyncInstalled).toBe(true);

    // Exactly one tab stop in the tablist.
    expect(tabs.map((t) => t.tabIndex)).toEqual([0, -1, -1, -1]);
    expect(tabs[0].getAttribute('aria-selected')).toBe('true');
    expect(panels[0].hidden).toBe(false);
    expect(panels[1].hidden).toBe(true);

    // ArrowRight moves focus without activating (manual activation).
    tabs[0].focus();
    tabs[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
    expect(document.activeElement).toBe(tabs[1]);
    expect(tabs[1].tabIndex).toBe(0);
    expect(tabs[0].getAttribute('aria-selected')).toBe('true');
    expect(panels[0].hidden).toBe(false);

    // Leaving the tablist restores tabIndex=0 to the selected tab (tab 0).
    tabs[1].dispatchEvent(new FocusEvent('focusout', { bubbles: true, relatedTarget: panels[0] }));
    expect(tabs.map((t) => t.tabIndex)).toEqual([0, -1, -1, -1]);

    // ArrowLeft from tab 0 wraps to tab 3; Home goes to 0; End goes to 3.
    tabs[0].focus();
    tabs[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
    expect(document.activeElement).toBe(tabs[3]);
    tabs[3].dispatchEvent(new KeyboardEvent('keydown', { key: 'Home', bubbles: true }));
    expect(document.activeElement).toBe(tabs[0]);
    tabs[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'End', bubbles: true }));
    expect(document.activeElement).toBe(tabs[3]);

    // Enter activates focused tab 3 and keeps focus on tab 3.
    tabs[3].dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    expect(tabs[3].getAttribute('aria-selected')).toBe('true');
    expect(panels[3].hidden).toBe(false);
    expect(panels[0].hidden).toBe(true);
    expect(document.activeElement).toBe(tabs[3]);
    expect(window.location.hash).toBe('#resources');

    // Space activates focused tab 2.
    tabs[3].dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
    expect(document.activeElement).toBe(tabs[2]);
    tabs[2].dispatchEvent(new KeyboardEvent('keydown', { key: ' ', bubbles: true }));
    expect(tabs[2].getAttribute('aria-selected')).toBe('true');
    expect(panels[2].hidden).toBe(false);
    expect(window.location.hash).toBe('#activities');
  });

  test('defect class: descendant hash overwritten, ancestor disclosure left closed, or scroll hijacked after interaction', () => {
    const rafCallbacks: FrameRequestCallback[] = [];
    vi.spyOn(window, 'requestAnimationFrame').mockImplementation((cb) => {
      rafCallbacks.push(cb);
      return rafCallbacks.length;
    });
    const scrollSpy = vi.fn();
    HTMLElement.prototype.scrollIntoView = scrollSpy;

    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/#inside-disclosure');
    const { root, panels } = mountReaderDom({ uiCue: 'paired' });
    cleanupController = initTrailPostReader(root);

    // Owning panel opened, ancestor <details> opened, descendant hash preserved.
    expect(panels[2].hidden).toBe(false);
    expect((document.getElementById('hidden-details') as HTMLDetailsElement).open).toBe(true);
    expect(window.location.hash).toBe('#inside-disclosure');

    // If the learner interacts before layout frame fires, no scroll hijack occurs.
    window.dispatchEvent(new Event('wheel'));
    rafCallbacks.forEach((cb) => cb(16));
    expect(scrollSpy).not.toHaveBeenCalled();
  });

  test('defect class: hashchange to external fragment like #main-content resetting active tab', () => {
    const { root, tabs, panels } = mountReaderDom({ uiCue: 'paired' });
    const main = document.createElement('main');
    main.id = 'main-content';
    document.body.appendChild(main);
    cleanupController = initTrailPostReader(root);

    // Switch to Vocabulary tab.
    tabs[1].click();
    expect(panels[1].hidden).toBe(false);
    expect(panels[0].hidden).toBe(true);

    // Hashchange to skip-link target outside the reader must leave Vocabulary active.
    window.history.pushState(null, '', '/a1-v1/sounds-letters-and-hello/#main-content');
    window.dispatchEvent(new HashChangeEvent('hashchange'));
    expect(panels[1].hidden).toBe(false);
    expect(panels[0].hidden).toBe(true);

    // Popstate back to an empty hash still restores the default Lesson tab.
    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/');
    window.dispatchEvent(new PopStateEvent('popstate'));
    expect(panels[0].hidden).toBe(false);
    expect(panels[1].hidden).toBe(true);
  });

  test('defect class: paired English cues missing on lesson 34 or leaking onto lesson 35+', () => {
    const { root } = mountReaderDom({ uiCue: 'paired' });
    const slot = root.querySelector('.tp-exercise-slot')!;
    slot.innerHTML = `
      <button type="button" id="b-check">Перевірити</button>
      <button type="button" id="b-retry">Спробувати знову</button>
      <button type="button" id="b-retry-short">Ще раз</button>
      <button type="button" id="b-next">Далі →</button>
      <button type="button" id="b-back">← Назад</button>
      <button type="button" id="b-true">Правда</button>
      <button type="button" id="b-false">Неправда</button>
      <button type="button" id="b-move">Перемістити до групи «Звідки?»</button>
      <button type="button" id="b-return">↩ Повернути до нерозподілених слів</button>
      <button type="button" id="b-no-error">✓ У цьому реченні немає помилок</button>
      <button type="button" id="b-reveal">Показати виправлення</button>
      <button type="button" id="b-result">Результат</button>
      <button type="button" id="b-video">▶ Дивитись відео</button>
      <button type="button" id="b-answer">Київ</button>
      <div id="fb-ok" data-correct="true">✓ Правильно!</div>
      <div id="fb-bad" data-correct="false">✗ Неправильно</div>
    `;

    annotatePairedExerciseControls(root);
    expect(document.getElementById('b-check')?.getAttribute('data-tp-en-cue')).toBe('Check');
    expect(document.getElementById('b-retry')?.getAttribute('data-tp-en-cue')).toBe('Try again');
    expect(document.getElementById('b-retry-short')?.getAttribute('data-tp-en-cue')).toBe('Try again');
    expect(document.getElementById('b-next')?.getAttribute('data-tp-en-cue')).toBe('Next');
    expect(document.getElementById('b-back')?.getAttribute('data-tp-en-cue')).toBe('Back');
    expect(document.getElementById('b-true')?.getAttribute('data-tp-en-cue')).toBe('True');
    expect(document.getElementById('b-false')?.getAttribute('data-tp-en-cue')).toBe('False');
    expect(document.getElementById('b-move')?.getAttribute('data-tp-en-cue')).toBe('Move to group "Звідки?"');
    expect(document.getElementById('b-return')?.getAttribute('data-tp-en-cue')).toBe('Return to unsorted words');
    expect(document.getElementById('b-no-error')?.getAttribute('data-tp-en-cue')).toBe('No error in this sentence');
    expect(document.getElementById('b-reveal')?.getAttribute('data-tp-en-cue')).toBe('Show correction');
    expect(document.getElementById('b-result')?.getAttribute('data-tp-en-cue')).toBe('Result');
    expect(document.getElementById('b-video')?.getAttribute('data-tp-en-cue')).toBe('Play video');
    expect(document.getElementById('b-answer')?.hasAttribute('data-tp-en-cue')).toBe(false);
    expect(document.getElementById('fb-ok')?.getAttribute('data-tp-en-cue')).toBe('Correct');
    expect(document.getElementById('fb-bad')?.getAttribute('data-tp-en-cue')).toBe('Wrong');

    // Changing a button to a non-control content label removes any stale cue.
    document.getElementById('b-next')!.textContent = 'Львів';
    annotatePairedExerciseControls(root);
    expect(document.getElementById('b-next')?.hasAttribute('data-tp-en-cue')).toBe(false);

    // On lesson 35 (`uk`), initializing the controller must NOT add English cues.
    const ukDom = mountReaderDom({ uiCue: 'uk' });
    const ukSlot = ukDom.root.querySelector('.tp-exercise-slot')!;
    ukSlot.innerHTML = `
      <button type="button" id="uk-check">Перевірити</button>
      <button type="button" id="uk-true">Правда</button>
      <button type="button" id="uk-move">Перемістити до групи «Де?»</button>
      <button type="button" id="uk-return">↩ Повернути до нерозподілених слів</button>
      <button type="button" id="uk-no-error">✓ У цьому реченні немає помилок</button>
      <button type="button" id="uk-result">Результат</button>
      <button type="button" id="uk-reveal">Показати виправлення</button>
    `;
    const cleanupUk = initTrailPostReader(ukDom.root);
    expect(document.getElementById('uk-check')?.hasAttribute('data-tp-en-cue')).toBe(false);
    expect(document.getElementById('uk-true')?.hasAttribute('data-tp-en-cue')).toBe(false);
    expect(document.getElementById('uk-move')?.hasAttribute('data-tp-en-cue')).toBe(false);
    expect(document.getElementById('uk-return')?.hasAttribute('data-tp-en-cue')).toBe(false);
    expect(document.getElementById('uk-no-error')?.hasAttribute('data-tp-en-cue')).toBe(false);
    expect(document.getElementById('uk-result')?.hasAttribute('data-tp-en-cue')).toBe(false);
    expect(document.getElementById('uk-reveal')?.hasAttribute('data-tp-en-cue')).toBe(false);
    cleanupUk();
  });
});
