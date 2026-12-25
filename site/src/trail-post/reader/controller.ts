import { TRAIL_POST_STRINGS } from '../strings';
import { resolveHashTarget, safeDecodeFragment } from './tabs-model';

declare global {
  interface Window {
    __learnUkrainianHashTabSyncInstalled?: boolean;
  }
}

/**
 * Shared Ukrainian exercise control labels mapped to their paired English cue
 * for A1 lessons 1–34 (`data-tp-ui-cue="paired"`). Never applied from lesson 35+.
 */
const PAIRED_BUTTON_CUES: Readonly<Record<string, string>> = Object.freeze({
  'перевірити': 'Check',
  'спробувати знову': 'Try again',
  'спробувати ще раз': 'Try again',
  'ще раз': 'Try again',
  'далі': TRAIL_POST_STRINGS.next.en,
  'далі →': TRAIL_POST_STRINGS.next.en,
  'назад': TRAIL_POST_STRINGS.back.en,
  '← назад': TRAIL_POST_STRINGS.back.en,
  'правда': 'True',
  'неправда': 'False',
  '↩ повернути до нерозподілених слів': 'Return to unsorted words',
  'повернути до нерозподілених слів': 'Return to unsorted words',
  '✓ у цьому реченні немає помилок': 'No error in this sentence',
  'у цьому реченні немає помилок': 'No error in this sentence',
  'показати виправлення': 'Show correction',
  'результат': 'Result',
});

const MOVE_TO_GROUP_RE = /^Перемістити до групи «(.+)»$/i;

function normalizeButtonLabel(raw: string | null | undefined): string {
  return (raw ?? '').replace(/\s+/g, ' ').trim();
}

function resolvePairedButtonCue(raw: string | null | undefined): string | undefined {
  const compact = normalizeButtonLabel(raw);
  if (!compact) return undefined;
  const direct = PAIRED_BUTTON_CUES[compact.toLowerCase()];
  if (direct) return direct;
  const moveMatch = compact.match(MOVE_TO_GROUP_RE);
  if (moveMatch) return `Move to group "${moveMatch[1]}"`;
  return undefined;
}

/**
 * Annotate shared exercise controls inside a paired A1 lesson with a
 * `data-tp-en-cue` attribute (rendered below the Ukrainian label via CSS `::after`).
 * Never mutates React's child nodes so reconciliation stays intact.
 */
export function annotatePairedExerciseControls(root: HTMLElement): void {
  const buttons = root.querySelectorAll<HTMLButtonElement>('.tp-exercise-slot button');
  for (const button of buttons) {
    const cue = resolvePairedButtonCue(button.textContent);
    const current = button.getAttribute('data-tp-en-cue');
    if (cue) {
      if (current !== cue) button.setAttribute('data-tp-en-cue', cue);
    } else if (current !== null) {
      button.removeAttribute('data-tp-en-cue');
    }
  }

  const feedbacks = root.querySelectorAll<HTMLElement>('.tp-exercise-slot [data-correct]');
  for (const fb of feedbacks) {
    const state = fb.getAttribute('data-correct');
    const cue = state === 'true' ? 'Correct' : state === 'false' ? 'Wrong' : null;
    const current = fb.getAttribute('data-tp-en-cue');
    if (cue) {
      if (current !== cue) fb.setAttribute('data-tp-en-cue', cue);
    } else if (current !== null) {
      fb.removeAttribute('data-tp-en-cue');
    }
  }
}

function openAncestorDisclosures(element: HTMLElement, stopAt: HTMLElement): void {
  let cursor: HTMLElement | null = element.parentElement;
  while (cursor && cursor !== stopAt) {
    if (cursor.tagName === 'DETAILS') {
      (cursor as HTMLDetailsElement).open = true;
    }
    cursor = cursor.parentElement;
  }
}

function focusElementCleanly(element: HTMLElement): void {
  if (!element.hasAttribute('tabindex')) {
    element.setAttribute('tabindex', '-1');
  }
  element.focus({ preventScroll: true });
}

export function initTrailPostReader(
  root: HTMLElement,
  win: Window = window,
  doc: Document = document,
): () => void {
  if (root.dataset.tpControllerReady === 'true') {
    return () => {};
  }
  root.dataset.tpControllerReady = 'true';

  // Disarm the legacy HashTabSync inline script so only one controller owns tabs & scroll.
  win.__learnUkrainianHashTabSyncInstalled = true;

  const tablist = root.querySelector<HTMLElement>('[role="tablist"]');
  const tabs = Array.from(root.querySelectorAll<HTMLButtonElement>('[role="tablist"] [role="tab"]'));
  const panels = Array.from(root.querySelectorAll<HTMLElement>(':scope > .tp-tab-panels > [role="tabpanel"]'));

  if (!tablist || tabs.length === 0 || panels.length === 0) {
    return () => {};
  }

  let userInteracted = false;
  let pendingRafId: number | null = null;

  const markInteracted = () => {
    userInteracted = true;
    if (pendingRafId !== null) {
      win.cancelAnimationFrame(pendingRafId);
      pendingRafId = null;
    }
  };

  const setRovingFocus = (focusedIndex: number) => {
    tabs.forEach((tab, idx) => {
      tab.tabIndex = idx === focusedIndex ? 0 : -1;
    });
  };

  const activatePanel = (
    index: number,
    options: { focusTab?: boolean; historyMode?: 'none' | 'push' | 'replace' } = {},
  ) => {
    const safeIndex = Math.max(0, Math.min(index, panels.length - 1));

    panels.forEach((panel, idx) => {
      const isActive = idx === safeIndex;
      panel.classList.toggle('is-active', isActive);
      panel.hidden = !isActive;
      if (isActive) {
        panel.tabIndex = 0;
      } else {
        panel.removeAttribute('tabindex');
      }
    });

    tabs.forEach((tab, idx) => {
      const isActive = idx === safeIndex;
      tab.classList.toggle('is-active', isActive);
      tab.setAttribute('aria-selected', isActive ? 'true' : 'false');
      tab.tabIndex = isActive ? 0 : -1;
    });

    if (options.focusTab) {
      tabs[safeIndex]?.focus({ preventScroll: true });
    }

    const slug = panels[safeIndex]?.dataset.tpSlug;
    if (slug && options.historyMode && options.historyMode !== 'none' && win.history) {
      const targetHash = `#${encodeURIComponent(slug)}`;
      if (win.location.hash !== targetHash) {
        if (options.historyMode === 'push' && typeof win.history.pushState === 'function') {
          win.history.pushState({ tpTab: slug }, '', targetHash);
        } else if (typeof win.history.replaceState === 'function') {
          win.history.replaceState({ tpTab: slug }, '', targetHash);
        }
      }
    }
  };

  const applyHash = (rawHash: string, isInitial: boolean) => {
    const resolved = resolveHashTarget(rawHash, panels, doc);
    // On live hashchange/popstate, if the fragment targets an existing element outside the reader
    // (e.g. the frame's #main-content skip link), leave the active tab unchanged.
    if (!isInitial && resolved.kind === 'unknown') {
      const decoded = safeDecodeFragment(rawHash);
      if (decoded && doc.getElementById(decoded)) return;
    }
    activatePanel(resolved.panelIndex, { focusTab: false, historyMode: 'none' });

    if (resolved.kind === 'descendant' && resolved.element) {
      const targetEl = resolved.element;
      openAncestorDisclosures(targetEl, root);

      if (pendingRafId !== null) {
        win.cancelAnimationFrame(pendingRafId);
        pendingRafId = null;
      }

      pendingRafId = win.requestAnimationFrame(() => {
        pendingRafId = null;
        // Never scroll the page after the learner has started interacting on initial load.
        if (isInitial && userInteracted) return;
        targetEl.scrollIntoView({ block: 'start', behavior: 'auto' });
        focusElementCleanly(targetEl);
      });
    }
  };

  // Keyboard navigation: manual activation (WAI-ARIA tabs pattern).
  const onTablistKeyDown = (event: KeyboardEvent) => {
    const target = event.target as HTMLElement | null;
    const tab = target?.closest<HTMLButtonElement>('[role="tab"]');
    if (!tab || !tablist.contains(tab)) return;
    const currentIdx = tabs.indexOf(tab);
    if (currentIdx < 0) return;

    let nextIdx: number | null = null;
    if (event.key === 'ArrowRight') {
      nextIdx = (currentIdx + 1) % tabs.length;
    } else if (event.key === 'ArrowLeft') {
      nextIdx = (currentIdx - 1 + tabs.length) % tabs.length;
    } else if (event.key === 'Home') {
      nextIdx = 0;
    } else if (event.key === 'End') {
      nextIdx = tabs.length - 1;
    } else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      markInteracted();
      activatePanel(currentIdx, { focusTab: true, historyMode: 'push' });
      return;
    }

    if (nextIdx !== null) {
      event.preventDefault();
      markInteracted();
      setRovingFocus(nextIdx);
      tabs[nextIdx]?.focus();
    }
  };

  // Restore the selected tab's tab stop when focus leaves the tablist.
  const onTablistFocusOut = (event: FocusEvent) => {
    const related = event.relatedTarget as Node | null;
    if (!related || !tablist.contains(related)) {
      // Continue can select a different panel without a hashchange.
      setRovingFocus(tabs.findIndex((tab) => tab.getAttribute('aria-selected') === 'true'));
    }
  };

  // Click activates the chosen tab and keeps focus on it.
  const onTablistClick = (event: MouseEvent) => {
    const target = event.target as HTMLElement | null;
    const tab = target?.closest<HTMLButtonElement>('[role="tab"]');
    if (!tab || !tablist.contains(tab)) return;
    const idx = tabs.indexOf(tab);
    if (idx < 0) return;
    markInteracted();
    activatePanel(idx, { focusTab: true, historyMode: 'push' });
  };

  // In-page hash links targeting another tab or hidden heading.
  const onRootClick = (event: MouseEvent) => {
    const target = event.target as HTMLElement | null;
    const link = target?.closest<HTMLAnchorElement>('a[href^="#"]');
    if (!link) return;
    const href = link.getAttribute('href');
    if (!href || href === '#') return;
    const resolved = resolveHashTarget(href, panels, doc);
    if (resolved.kind === 'unknown' || resolved.kind === 'default') return;
    event.preventDefault();
    markInteracted();
    if (win.location.hash !== href && win.history?.pushState) {
      win.history.pushState({ tpHash: href }, '', href);
    }
    applyHash(href, false);
  };

  const onHashOrPopState = () => {
    applyHash(win.location.hash, false);
  };

  tablist.addEventListener('keydown', onTablistKeyDown);
  tablist.addEventListener('focusout', onTablistFocusOut);
  tablist.addEventListener('click', onTablistClick);
  root.addEventListener('click', onRootClick);
  win.addEventListener('hashchange', onHashOrPopState);
  win.addEventListener('popstate', onHashOrPopState);
  win.addEventListener('pointerdown', markInteracted, { passive: true });
  win.addEventListener('keydown', markInteracted, { passive: true });
  win.addEventListener('wheel', markInteracted, { passive: true });
  win.addEventListener('touchstart', markInteracted, { passive: true });

  // Apply initial fragment captured before hydration.
  const initialHash = root.dataset.tpInitialHash ?? win.location.hash;
  root.classList.add('is-ready');
  applyHash(initialHash, true);

  // Paired exercise control cues (A1 lessons 1-34 only).
  let cueObserver: MutationObserver | null = null;
  if (root.dataset.tpReader === 'a1' && root.dataset.tpUiCue === 'paired') {
    annotatePairedExerciseControls(root);
    if (typeof MutationObserver !== 'undefined') {
      cueObserver = new MutationObserver(() => {
        annotatePairedExerciseControls(root);
      });
      cueObserver.observe(root, {
        childList: true,
        subtree: true,
        characterData: true,
        attributes: true,
        attributeFilter: ['data-correct'],
      });
    }
  }

  return () => {
    if (pendingRafId !== null) win.cancelAnimationFrame(pendingRafId);
    tablist.removeEventListener('keydown', onTablistKeyDown);
    tablist.removeEventListener('focusout', onTablistFocusOut);
    tablist.removeEventListener('click', onTablistClick);
    root.removeEventListener('click', onRootClick);
    win.removeEventListener('hashchange', onHashOrPopState);
    win.removeEventListener('popstate', onHashOrPopState);
    win.removeEventListener('pointerdown', markInteracted);
    win.removeEventListener('keydown', markInteracted);
    win.removeEventListener('wheel', markInteracted);
    win.removeEventListener('touchstart', markInteracted);
    cueObserver?.disconnect();
    delete root.dataset.tpControllerReady;
  };
}

export function initAllTrailPostReaders(win: Window = window, doc: Document = document): void {
  doc.querySelectorAll<HTMLElement>('.tp-reader').forEach((root) => {
    initTrailPostReader(root, win, doc);
  });
}
