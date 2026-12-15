/**
 * Lesson-page saved-place controller for the Trail Post A1 private preview.
 *
 * Mounts inside `#tp-lesson-saved-place-slot` and coordinates with `.tp-reader`:
 * - Opening or scrolling a lesson never writes to browser storage.
 * - First deliberate action (choosing a tab, using an exercise, following an
 *   in-lesson anchor link) saves only lesson, tab, optional stable anchor,
 *   timestamp, and enabled flag under `lu-trail:v1:a1-v1`.
 * - Before that, displays the short shared-computer notice and controls to turn
 *   saving off or clear saved data.
 * - On explicit Continue (`?tp-resume=1`), restores the saved tab and heading
 *   or exercise with keyboard focus, retaining focus/scroll across late-loading
 *   `client:only` exercise islands, and degrades cleanly (anchor -> tab -> start
 *   of lesson) with a visible status notice when the saved place no longer exists.
 * - Reacts to cross-tab `storage` events so cleared or disabled data never comes back.
 *
 * Every interface text comes strictly from `site/src/trail-post/strings.ts`.
 */

import { TRAIL_POST_STRINGS, type TrailPostStringKey } from '../strings';
import {
  TRAIL_POST_A1_STORAGE_KEY,
  TRAIL_POST_RESUME_PARAM,
  clearPlaceRecord,
  extractA1LessonSlug,
  isValidAnchor,
  isValidTabSlug,
  parsePlaceRecord,
  readPlaceRecord,
  resolveBrowserStorage,
  savePlacePosition,
  setPlaceSavingEnabled,
  type StorageLike,
  type TrailPostPlacePosition,
  type TrailPostPlaceRecord,
} from './store';

export interface LessonPlaceOptions {
  readonly win?: Window;
  readonly doc?: Document;
  readonly storage?: StorageLike | null;
  readonly now?: () => Date;
  readonly lateHydrationWindowMs?: number;
}

type PlaceUiState =
  | 'default-on'
  | 'disabled'
  | 'paused-cleared'
  | 'corrupt'
  | 'unavailable';

const INTERACTIVE_EXERCISE_SELECTOR =
  'button, input, select, textarea, a, summary, label, [role="button"], [role="option"], [role="radio"], [role="checkbox"], [role="listitem"], [tabindex], [draggable="true"]';

function stripStressMarks(value: string): string {
  return value.normalize('NFD').replace(/[\u0300\u0301]/g, '').normalize('NFC');
}

function createBilingualSpan(
  doc: Document,
  key: TrailPostStringKey,
  paired: boolean,
  className = 'tp-bi',
): HTMLSpanElement {
  const entry = TRAIL_POST_STRINGS[key];
  const wrap = doc.createElement('span');
  wrap.className = className;

  const uk = doc.createElement('span');
  uk.className = 'tp-bi-uk';
  uk.lang = 'uk';
  uk.textContent = entry.uk;
  wrap.appendChild(uk);

  if (paired) {
    const en = doc.createElement('small');
    en.className = 'tp-bi-en';
    en.lang = 'en';
    en.textContent = entry.en;
    wrap.appendChild(en);
  }

  return wrap;
}

function createTextBlock(
  doc: Document,
  key: TrailPostStringKey,
  paired: boolean,
  className: string,
): HTMLDivElement {
  const entry = TRAIL_POST_STRINGS[key];
  const block = doc.createElement('div');
  block.className = className;

  const uk = doc.createElement('p');
  uk.className = `${className}-uk`;
  uk.lang = 'uk';
  uk.textContent = entry.uk;
  block.appendChild(uk);

  if (paired) {
    const en = doc.createElement('p');
    en.className = `${className}-en`;
    en.lang = 'en';
    en.textContent = entry.en;
    block.appendChild(en);
  }

  return block;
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

function getReaderPanels(reader: HTMLElement | null): HTMLElement[] {
  if (!reader) return [];
  const direct = Array.from(
    reader.querySelectorAll<HTMLElement>(':scope > .tp-tab-panels > [role="tabpanel"]'),
  );
  if (direct.length > 0) return direct;
  return Array.from(reader.querySelectorAll<HTMLElement>('[role="tabpanel"]'));
}

function getReaderTabs(reader: HTMLElement | null): HTMLButtonElement[] {
  if (!reader) return [];
  return Array.from(reader.querySelectorAll<HTMLButtonElement>('[role="tablist"] [role="tab"]'));
}

function getPanelSlug(panel: HTMLElement): string | null {
  const candidate = (panel.dataset.tpSlug || panel.dataset.tpTab || '').trim().toLowerCase();
  return isValidTabSlug(candidate) ? candidate : null;
}

function findPanelIndexBySlug(panels: readonly HTMLElement[], tabSlug: string): number {
  const lower = tabSlug.toLowerCase();
  return panels.findIndex((panel) => {
    const slug = (panel.dataset.tpSlug || '').toLowerCase();
    const tab = (panel.dataset.tpTab || '').toLowerCase();
    return slug === lower || tab === lower;
  });
}

function activateReaderPanel(reader: HTMLElement | null, index: number): HTMLElement | null {
  const panels = getReaderPanels(reader);
  if (panels.length === 0) return null;
  const safeIndex = Math.max(0, Math.min(index, panels.length - 1));
  const tabs = getReaderTabs(reader);

  panels.forEach((panel, idx) => {
    const active = idx === safeIndex;
    panel.classList.toggle('is-active', active);
    panel.hidden = !active;
    if (active) {
      panel.tabIndex = 0;
    } else {
      panel.removeAttribute('tabindex');
    }
  });

  tabs.forEach((tab, idx) => {
    const active = idx === safeIndex;
    tab.classList.toggle('is-active', active);
    tab.setAttribute('aria-selected', active ? 'true' : 'false');
    tab.tabIndex = active ? 0 : -1;
  });

  if (reader) {
    reader.dispatchEvent(
      new CustomEvent('tp:panel-sync', { detail: { index: safeIndex } }),
    );
  }

  return panels[safeIndex] ?? null;
}

function findElementForAnchor(
  anchor: string,
  panels: readonly HTMLElement[],
  preferredPanelIndex: number,
  doc: Document,
): { readonly panelIndex: number; readonly element: HTMLElement } | null {
  const searchOrder: number[] = [];
  if (preferredPanelIndex >= 0 && preferredPanelIndex < panels.length) {
    searchOrder.push(preferredPanelIndex);
  }
  for (let i = 0; i < panels.length; i += 1) {
    if (i !== preferredPanelIndex) searchOrder.push(i);
  }

  const lowerAnchor = anchor.toLowerCase();
  for (const idx of searchOrder) {
    const panel = panels[idx];
    const anchored = panel.querySelectorAll<HTMLElement>('[data-tp-anchor]');
    for (const el of anchored) {
      if ((el.dataset.tpAnchor || '').toLowerCase() === lowerAnchor) {
        return { panelIndex: idx, element: el };
      }
    }
  }

  if (anchor.startsWith('heading:')) {
    const rawId = anchor.slice('heading:'.length);
    const direct = doc.getElementById(rawId);
    if (direct) {
      const owner = panels.findIndex((p) => p.contains(direct));
      if (owner >= 0) return { panelIndex: owner, element: direct };
    }
    const stripped = stripStressMarks(rawId).toLowerCase();
    for (const idx of searchOrder) {
      const candidates = panels[idx].querySelectorAll<HTMLElement>('h2[id], h3[id], h4[id], h5[id], h6[id], [id]');
      for (const el of candidates) {
        if (el.id && stripStressMarks(el.id).toLowerCase() === stripped) {
          return { panelIndex: idx, element: el };
        }
      }
    }
  }

  const exMatch = anchor.match(/^exercise:([^:]+):(\d+)$/);
  if (exMatch) {
    const byId = doc.getElementById(`tp-ex-${exMatch[1]}-${exMatch[2]}`);
    if (byId) {
      const owner = panels.findIndex((p) => p.contains(byId));
      if (owner >= 0) return { panelIndex: owner, element: byId };
    }
  }

  const vocabMatch = anchor.match(/^vocab:([^:]+):(\d+)$/);
  if (vocabMatch) {
    const byId = doc.getElementById(`tp-vocab-${vocabMatch[1]}-${vocabMatch[2]}`);
    if (byId) {
      const owner = panels.findIndex((p) => p.contains(byId));
      if (owner >= 0) return { panelIndex: owner, element: byId };
    }
  }

  return null;
}

function hasUnhydratedIslands(container: HTMLElement): boolean {
  const islands = container.querySelectorAll<HTMLElement>('astro-island');
  for (const island of islands) {
    if (island.hasAttribute('ssr') || island.childElementCount === 0) {
      return true;
    }
  }
  return false;
}

function resolveInLessonLinkPosition(
  link: HTMLAnchorElement,
  lessonSlug: string,
  panels: readonly HTMLElement[],
  doc: Document,
): TrailPostPlacePosition | null {
  const rawHref = link.getAttribute('href');
  if (!rawHref || !rawHref.startsWith('#') || rawHref === '#') return null;

  let decoded = '';
  try {
    decoded = decodeURIComponent(rawHref.slice(1)).trim();
  } catch {
    return null;
  }
  if (!decoded) return null;

  const direct = doc.getElementById(decoded);
  if (direct) {
    const directPanelIdx = panels.indexOf(direct);
    if (directPanelIdx >= 0) {
      const slug = getPanelSlug(panels[directPanelIdx]);
      return slug ? { lesson: lessonSlug, tab: slug, anchor: null } : null;
    }
    const ownerIdx = panels.findIndex((p) => p.contains(direct));
    if (ownerIdx >= 0) {
      const slug = getPanelSlug(panels[ownerIdx]);
      if (!slug) return null;
      const existingAnchor = direct.dataset.tpAnchor;
      if (existingAnchor && isValidAnchor(existingAnchor)) {
        return { lesson: lessonSlug, tab: slug, anchor: existingAnchor };
      }
      const headingAnchor = `heading:${direct.id}`;
      return {
        lesson: lessonSlug,
        tab: slug,
        anchor: isValidAnchor(headingAnchor) ? headingAnchor : null,
      };
    }
  }

  const lower = decoded.toLowerCase();
  for (const panel of panels) {
    const slug = getPanelSlug(panel);
    if (!slug) continue;
    const aliases = (panel.dataset.tpAliases || '')
      .split(',')
      .map((item) => item.trim().toLowerCase())
      .filter(Boolean);
    if (
      panel.id.toLowerCase() === lower ||
      slug === lower ||
      (panel.dataset.tpAnchor || '').toLowerCase() === lower ||
      aliases.includes(lower)
    ) {
      return { lesson: lessonSlug, tab: slug, anchor: null };
    }
    const anchored = panel.querySelectorAll<HTMLElement>('[data-tp-anchor]');
    for (const el of anchored) {
      const elAnchor = el.dataset.tpAnchor;
      if (elAnchor && elAnchor.toLowerCase() === lower && isValidAnchor(elAnchor)) {
        return { lesson: lessonSlug, tab: slug, anchor: elAnchor };
      }
    }
  }

  return null;
}

export function initTrailPostLessonPlace(
  slot: HTMLElement,
  options: LessonPlaceOptions = {},
): () => void {
  if (slot.dataset.tpPlaceReady === 'true') {
    return () => {};
  }
  if (slot.dataset.course !== 'a1-v1') {
    return () => {};
  }

  const win = options.win ?? window;
  const doc = options.doc ?? document;
  const lessonPath = slot.dataset.lessonPath ?? win.location.pathname;
  const lessonSlug = extractA1LessonSlug(lessonPath);
  if (!lessonSlug) {
    return () => {};
  }

  slot.dataset.tpPlaceReady = 'true';

  const getStorage = (): StorageLike | null =>
    options.storage !== undefined ? options.storage : resolveBrowserStorage(win);
  const now = options.now ?? (() => new Date());
  const lateHydrationWindowMs = options.lateHydrationWindowMs ?? 4000;

  const reader = doc.querySelector<HTMLElement>('.tp-reader');
  const paired = (reader?.dataset.tpUiCue ?? doc.documentElement.dataset.tpUiCue) !== 'uk';

  let uiState: PlaceUiState = 'default-on';
  let currentRecord: TrailPostPlaceRecord | null = null;
  let hadKnownRecord = false;
  let pausedAfterClear = false;
  let confirmClearOpen = false;
  let pendingMemoryPosition: TrailPostPlacePosition | null = null;
  let writeFailedInSession = false;
  let statusAnnouncement: TrailPostStringKey | null = null;
  let missingPlaceNotice = false;

  // Late-hydration resume guard state.
  let restoreCleanup: (() => void) | null = null;
  const cancelPendingRestore = () => {
    if (restoreCleanup) {
      restoreCleanup();
      restoreCleanup = null;
    }
  };

  const syncFromRead = (readResult: ReturnType<typeof readPlaceRecord>) => {
    if (readResult.status === 'unavailable') {
      uiState = 'unavailable';
      currentRecord = null;
      return;
    }
    if (readResult.status === 'corrupt') {
      uiState = 'corrupt';
      currentRecord = null;
      hadKnownRecord = true;
      return;
    }
    if (readResult.status === 'empty') {
      currentRecord = null;
      if (pausedAfterClear) {
        uiState = 'paused-cleared';
      } else {
        uiState = 'default-on';
      }
      return;
    }

    // status === 'ok'
    currentRecord = readResult.record;
    hadKnownRecord = true;
    pausedAfterClear = false;
    writeFailedInSession = false;
    uiState = readResult.record.enabled ? 'default-on' : 'disabled';
  };

  // Initial read-only inspection (never writes to storage).
  const initialRead = readPlaceRecord(getStorage());
  syncFromRead(initialRead);

  const render = (focusTarget?: 'cancel' | 'clear-trigger' | 'resume-trigger' | 'status') => {
    slot.replaceChildren();

    const section = doc.createElement('section');
    section.className = 'tp-place-bar';
    section.setAttribute('aria-label', TRAIL_POST_STRINGS.trail.uk);
    section.dataset.tpPlaceState = uiState;

    const topRow = doc.createElement('div');
    topRow.className = 'tp-place-top';

    const copyCol = doc.createElement('div');
    copyCol.className = 'tp-place-copy';

    const badge = doc.createElement('p');
    badge.className = 'tp-place-status-line';
    badge.dataset.tpPlaceStatus = uiState === 'default-on' ? 'local' : 'no-save';
    badge.appendChild(
      createBilingualSpan(doc, uiState === 'default-on' ? 'local' : 'noSave', paired),
    );
    copyCol.appendChild(badge);

    if (uiState === 'default-on') {
      copyCol.appendChild(createTextBlock(doc, 'saveNotice', paired, 'tp-place-notice'));
    }

    topRow.appendChild(copyCol);

    const actions = doc.createElement('div');
    actions.className = 'tp-place-actions';

    let clearButton: HTMLButtonElement | null = null;
    let resumeButton: HTMLButtonElement | null = null;

    if (uiState === 'default-on') {
      const stopBtn = doc.createElement('button');
      stopBtn.type = 'button';
      stopBtn.className = 'tp-place-btn';
      stopBtn.dataset.tpPlaceAction = 'stop';
      stopBtn.appendChild(createBilingualSpan(doc, 'stopSavingPlace', paired));
      stopBtn.addEventListener('click', () => {
        cancelPendingRestore();
        confirmClearOpen = false;
        statusAnnouncement = null;
        const result = setPlaceSavingEnabled(getStorage(), false, { now });
        if (result.ok) {
          currentRecord = result.record;
          hadKnownRecord = true;
          pausedAfterClear = false;
          writeFailedInSession = false;
          uiState = 'disabled';
          render('resume-trigger');
        } else {
          uiState = 'unavailable';
          writeFailedInSession = true;
          render('status');
        }
      });
      actions.appendChild(stopBtn);
    } else if (uiState === 'disabled' || uiState === 'paused-cleared' || uiState === 'corrupt') {
      resumeButton = doc.createElement('button');
      resumeButton.type = 'button';
      resumeButton.className = 'tp-place-btn';
      resumeButton.dataset.tpPlaceAction = 'resume-saving';
      resumeButton.appendChild(createBilingualSpan(doc, 'resumeSavingPlace', paired));
      resumeButton.addEventListener('click', () => {
        confirmClearOpen = false;
        statusAnnouncement = null;
        const storage = getStorage();
        if (uiState === 'corrupt') {
          const cleared = clearPlaceRecord(storage);
          if (!cleared.ok) {
            uiState = 'unavailable';
            writeFailedInSession = true;
            render('status');
            return;
          }
          currentRecord = null;
          hadKnownRecord = false;
          pausedAfterClear = false;
          uiState = 'default-on';
          render();
          return;
        }
        if (uiState === 'paused-cleared') {
          // Re-enable in memory; next deliberate action saves cleanly (or save pending position if user triggers one).
          pausedAfterClear = false;
          hadKnownRecord = false;
          uiState = 'default-on';
          render();
          return;
        }
        const res = setPlaceSavingEnabled(storage, true, { now });
        if (res.ok) {
          currentRecord = res.record;
          hadKnownRecord = true;
          pausedAfterClear = false;
          writeFailedInSession = false;
          uiState = 'default-on';
          render();
        } else {
          uiState = 'unavailable';
          writeFailedInSession = true;
          render('status');
        }
      });
      actions.appendChild(resumeButton);
    } else if (uiState === 'unavailable' && writeFailedInSession && pendingMemoryPosition) {
      const retryBtn = doc.createElement('button');
      retryBtn.type = 'button';
      retryBtn.className = 'tp-place-btn';
      retryBtn.dataset.tpPlaceAction = 'retry-save';
      retryBtn.appendChild(createBilingualSpan(doc, 'retrySave', paired));
      retryBtn.addEventListener('click', () => {
        if (!pendingMemoryPosition) return;
        const res = savePlacePosition(getStorage(), pendingMemoryPosition, {
          now,
          hadKnownRecord,
        });
        if (res.ok) {
          currentRecord = res.record;
          hadKnownRecord = true;
          pausedAfterClear = false;
          writeFailedInSession = false;
          uiState = 'default-on';
          render();
        } else {
          uiState = res.reason === 'disabled' ? 'disabled' : res.reason === 'corrupt' ? 'corrupt' : 'unavailable';
          render('status');
        }
      });
      actions.appendChild(retryBtn);
    }

    const canOfferClear =
      uiState === 'corrupt' ||
      (currentRecord !== null && (uiState === 'default-on' || uiState === 'disabled'));

    if (canOfferClear && !confirmClearOpen) {
      clearButton = doc.createElement('button');
      clearButton.type = 'button';
      clearButton.className = 'tp-place-btn tp-place-btn-quiet';
      clearButton.dataset.tpPlaceAction = 'clear-open';
      clearButton.appendChild(createBilingualSpan(doc, 'clearPlace', paired));
      clearButton.addEventListener('click', () => {
        confirmClearOpen = true;
        statusAnnouncement = null;
        render('cancel');
      });
      actions.appendChild(clearButton);
    }

    if (actions.childElementCount > 0) {
      topRow.appendChild(actions);
    }
    section.appendChild(topRow);

    let cancelButton: HTMLButtonElement | null = null;
    if (confirmClearOpen) {
      const confirmBox = doc.createElement('div');
      confirmBox.className = 'tp-place-confirm';
      confirmBox.setAttribute('role', 'group');
      const qId = 'tp-lesson-clear-question';
      confirmBox.setAttribute('aria-labelledby', qId);
      confirmBox.dataset.tpPlaceConfirm = 'open';

      const question = createTextBlock(doc, 'clearPlaceQuestion', paired, 'tp-place-confirm-q');
      question.id = qId;
      confirmBox.appendChild(question);

      const confirmActions = doc.createElement('div');
      confirmActions.className = 'tp-place-confirm-actions';

      cancelButton = doc.createElement('button');
      cancelButton.type = 'button';
      cancelButton.className = 'tp-place-btn';
      cancelButton.dataset.tpPlaceAction = 'clear-cancel';
      cancelButton.appendChild(createBilingualSpan(doc, 'clearPlaceCancel', paired));
      cancelButton.addEventListener('click', () => {
        confirmClearOpen = false;
        render('clear-trigger');
      });

      const confirmBtn = doc.createElement('button');
      confirmBtn.type = 'button';
      confirmBtn.className = 'tp-place-btn tp-place-btn-danger';
      confirmBtn.dataset.tpPlaceAction = 'clear-confirm';
      confirmBtn.appendChild(createBilingualSpan(doc, 'clear', paired));
      confirmBtn.addEventListener('click', () => {
        cancelPendingRestore();
        const cleared = clearPlaceRecord(getStorage());
        confirmClearOpen = false;
        if (cleared.ok) {
          currentRecord = null;
          pendingMemoryPosition = null;
          writeFailedInSession = false;
          hadKnownRecord = true;
          pausedAfterClear = true;
          uiState = 'paused-cleared';
          statusAnnouncement = 'clearPlaceDone';
          render('resume-trigger');
        } else {
          uiState = 'unavailable';
          writeFailedInSession = true;
          render('status');
        }
      });

      confirmBox.addEventListener('keydown', (event: KeyboardEvent) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          confirmClearOpen = false;
          render('clear-trigger');
        }
      });

      // Cancel first (least destructive action).
      confirmActions.appendChild(cancelButton);
      confirmActions.appendChild(confirmBtn);
      confirmBox.appendChild(confirmActions);
      section.appendChild(confirmBox);
    }

    let statusEl: HTMLDivElement | null = null;
    if (missingPlaceNotice || statusAnnouncement) {
      statusEl = doc.createElement('div');
      statusEl.className = 'tp-place-live';
      statusEl.setAttribute('role', 'status');
      statusEl.setAttribute('aria-live', 'polite');

      if (missingPlaceNotice) {
        const missingBlock = createTextBlock(
          doc,
          'savedPlaceMissing',
          paired,
          'tp-place-live-msg',
        );
        missingBlock.dataset.tpPlaceMissingNotice = 'true';
        statusEl.appendChild(missingBlock);
      }

      if (statusAnnouncement) {
        const msgBlock = createTextBlock(
          doc,
          statusAnnouncement,
          paired,
          'tp-place-live-msg',
        );
        msgBlock.dataset.tpPlaceAnnouncement = statusAnnouncement;
        statusEl.appendChild(msgBlock);
      }

      section.appendChild(statusEl);
    }

    slot.appendChild(section);

    if (focusTarget === 'cancel' && cancelButton) {
      cancelButton.focus();
    } else if (focusTarget === 'clear-trigger' && clearButton) {
      clearButton.focus();
    } else if (focusTarget === 'resume-trigger' && resumeButton) {
      resumeButton.focus();
    } else if (focusTarget === 'status' && statusEl) {
      focusElementCleanly(statusEl);
    }
  };

  const commitDeliberatePosition = (position: TrailPostPlacePosition) => {
    pendingMemoryPosition = position;
    missingPlaceNotice = false;
    statusAnnouncement = null;

    if (pausedAfterClear || uiState === 'disabled' || uiState === 'paused-cleared' || uiState === 'corrupt') {
      return;
    }

    if (uiState === 'unavailable') {
      // Do not repeatedly retry in the background; keep position in memory and show explicit Retry once.
      if (!writeFailedInSession) {
        writeFailedInSession = true;
        render();
      }
      return;
    }

    const result = savePlacePosition(getStorage(), position, {
      now,
      hadKnownRecord,
    });

    if (result.ok) {
      currentRecord = result.record;
      hadKnownRecord = true;
      writeFailedInSession = false;
      uiState = 'default-on';
      render();
      return;
    }

    if (result.reason === 'cleared') {
      currentRecord = null;
      pausedAfterClear = true;
      uiState = 'paused-cleared';
      render();
      return;
    }
    if (result.reason === 'disabled') {
      const fresh = readPlaceRecord(getStorage());
      syncFromRead(fresh);
      render();
      return;
    }
    if (result.reason === 'corrupt') {
      currentRecord = null;
      uiState = 'corrupt';
      render();
      return;
    }
    if (result.reason === 'unavailable') {
      currentRecord = null;
      writeFailedInSession = true;
      uiState = 'unavailable';
      render();
    }
  };

  // --- Deliberate action listeners (never triggered on page load or scroll) ---
  const onReaderClick = (event: MouseEvent) => {
    const target = event.target as HTMLElement | null;
    if (!target || !reader) return;

    // 1. Choosing a tab
    const tabBtn = target.closest<HTMLButtonElement>('[role="tablist"] [role="tab"]');
    if (tabBtn && reader.contains(tabBtn)) {
      cancelPendingRestore();
      const panels = getReaderPanels(reader);
      const controlsId = tabBtn.getAttribute('aria-controls');
      const panel = controlsId ? doc.getElementById(controlsId) : null;
      const slug =
        (panel ? getPanelSlug(panel) : null) ||
        (tabBtn.dataset.tpTab && isValidTabSlug(tabBtn.dataset.tpTab) ? tabBtn.dataset.tpTab : null) ||
        (panels[0] ? getPanelSlug(panels[0]) : null);
      if (slug) {
        commitDeliberatePosition({ lesson: lessonSlug, tab: slug, anchor: null });
      }
      return;
    }

    // 2. Following an internal anchor link inside the lesson
    const anchorLink = target.closest<HTMLAnchorElement>('a[href^="#"]');
    if (anchorLink && reader.contains(anchorLink)) {
      cancelPendingRestore();
      const panels = getReaderPanels(reader);
      const pos = resolveInLessonLinkPosition(anchorLink, lessonSlug, panels, doc);
      if (pos) {
        commitDeliberatePosition(pos);
      }
      return;
    }

    // 3. Using an interactive control inside an exercise or vocab slot
    const exerciseSlot = target.closest<HTMLElement>('.tp-exercise-slot[data-tp-anchor]');
    if (exerciseSlot && reader.contains(exerciseSlot)) {
      if (!target.closest(INTERACTIVE_EXERCISE_SELECTOR)) return;
      cancelPendingRestore();
      const anchor = exerciseSlot.dataset.tpAnchor ?? null;
      const ownerPanel = exerciseSlot.closest<HTMLElement>('[role="tabpanel"]');
      const slug = ownerPanel ? getPanelSlug(ownerPanel) : null;
      if (slug && anchor && isValidAnchor(anchor)) {
        commitDeliberatePosition({ lesson: lessonSlug, tab: slug, anchor });
      }
    }
  };

  const onReaderKeyDown = (event: KeyboardEvent) => {
    if (event.key !== 'Enter' && event.key !== ' ') return;
    const target = event.target as HTMLElement | null;
    if (!target || !reader) return;

    // Keyboard tab activation (manual activation pattern: Enter / Space only).
    const tabBtn = target.closest<HTMLButtonElement>('[role="tablist"] [role="tab"]');
    if (tabBtn && reader.contains(tabBtn)) {
      cancelPendingRestore();
      const controlsId = tabBtn.getAttribute('aria-controls');
      const panel = controlsId ? doc.getElementById(controlsId) : null;
      const slug =
        (panel ? getPanelSlug(panel) : null) ||
        (tabBtn.dataset.tpTab && isValidTabSlug(tabBtn.dataset.tpTab) ? tabBtn.dataset.tpTab : null);
      if (slug) {
        commitDeliberatePosition({ lesson: lessonSlug, tab: slug, anchor: null });
      }
      return;
    }

    // Keyboard interaction inside an exercise slot.
    const exerciseSlot = target.closest<HTMLElement>('.tp-exercise-slot[data-tp-anchor]');
    if (exerciseSlot && reader.contains(exerciseSlot) && target.closest(INTERACTIVE_EXERCISE_SELECTOR)) {
      cancelPendingRestore();
      const anchor = exerciseSlot.dataset.tpAnchor ?? null;
      const ownerPanel = exerciseSlot.closest<HTMLElement>('[role="tabpanel"]');
      const slug = ownerPanel ? getPanelSlug(ownerPanel) : null;
      if (slug && anchor && isValidAnchor(anchor)) {
        commitDeliberatePosition({ lesson: lessonSlug, tab: slug, anchor });
      }
    }
  };

  const onReaderInputOrChange = (event: Event) => {
    const target = event.target as HTMLElement | null;
    if (!target || !reader) return;
    const exerciseSlot = target.closest<HTMLElement>('.tp-exercise-slot[data-tp-anchor]');
    if (!exerciseSlot || !reader.contains(exerciseSlot)) return;
    cancelPendingRestore();
    const anchor = exerciseSlot.dataset.tpAnchor ?? null;
    const ownerPanel = exerciseSlot.closest<HTMLElement>('[role="tabpanel"]');
    const slug = ownerPanel ? getPanelSlug(ownerPanel) : null;
    // Never read target.value or any learner answer.
    if (slug && anchor && isValidAnchor(anchor)) {
      commitDeliberatePosition({ lesson: lessonSlug, tab: slug, anchor });
    }
  };

  // --- Cross-tab storage synchronization ---
  const onStorageEvent = (event: StorageEvent) => {
    if (event.key !== null && event.key !== TRAIL_POST_A1_STORAGE_KEY) return;
    cancelPendingRestore();

    if (event.newValue === null) {
      currentRecord = null;
      pendingMemoryPosition = null;
      confirmClearOpen = false;
      hadKnownRecord = true;
      pausedAfterClear = true;
      uiState = 'paused-cleared';
      render();
      return;
    }

    const parsed = parsePlaceRecord(event.newValue);
    syncFromRead(parsed);
    confirmClearOpen = false;
    render();
  };

  if (reader) {
    reader.addEventListener('click', onReaderClick);
    reader.addEventListener('keydown', onReaderKeyDown);
    reader.addEventListener('change', onReaderInputOrChange);
    reader.addEventListener('input', onReaderInputOrChange);
  }
  win.addEventListener('storage', onStorageEvent);

  // --- Explicit Continue restoration (`?tp-resume=1` only) ---
  const restoreSavedPlaceIfRequested = () => {
    const url = new URL(win.location.href);
    if (url.searchParams.get(TRAIL_POST_RESUME_PARAM) !== '1') {
      return;
    }

    // Remove the transient resume query param while keeping any other params & hash.
    url.searchParams.delete(TRAIL_POST_RESUME_PARAM);
    if (win.history && typeof win.history.replaceState === 'function') {
      win.history.replaceState(win.history.state, '', `${url.pathname}${url.search}${url.hash}`);
    }

    if (!reader || initialRead.status !== 'ok') {
      return;
    }
    const record = initialRead.record;
    if (!record.lesson || record.lesson !== lessonSlug || !record.tab) {
      return;
    }

    const panels = getReaderPanels(reader);
    if (panels.length === 0) return;

    const savedPanelIdx = findPanelIndexBySlug(panels, record.tab);

    const alignAndFocusTarget = (targetEl: HTMLElement, panelEl: HTMLElement) => {
      openAncestorDisclosures(targetEl, reader);
      if (typeof targetEl.scrollIntoView === 'function') {
        targetEl.scrollIntoView({ block: 'start', behavior: 'auto' });
      }
      focusElementCleanly(targetEl);

      // Stabilize focus and viewport position while late `client:only` exercise islands hydrate.
      let userMoved = false;
      let rafId: number | null = null;
      let timerId: ReturnType<typeof setTimeout> | null = null;
      let observer: MutationObserver | null = null;

      const stopGuard = () => {
        userMoved = true;
        if (rafId !== null && typeof win.cancelAnimationFrame === 'function') {
          win.cancelAnimationFrame(rafId);
          rafId = null;
        }
        if (timerId !== null) {
          clearTimeout(timerId);
          timerId = null;
        }
        observer?.disconnect();
        observer = null;
        panelEl.removeEventListener('astro:hydrate', scheduleStabilize, true);
        win.removeEventListener('pointerdown', stopGuard, true);
        win.removeEventListener('keydown', stopGuard, true);
        win.removeEventListener('wheel', stopGuard, true);
        win.removeEventListener('touchstart', stopGuard, true);
      };

      const scheduleStabilize = () => {
        if (userMoved) return;
        if (rafId !== null) return;
        const run = () => {
          rafId = null;
          if (userMoved || !targetEl.isConnected) return;
          if (typeof targetEl.scrollIntoView === 'function') {
            targetEl.scrollIntoView({ block: 'start', behavior: 'auto' });
          }
          const active = doc.activeElement;
          if (!active || active === doc.body || active === doc.documentElement || !targetEl.contains(active)) {
            focusElementCleanly(targetEl);
          }
        };
        if (typeof win.requestAnimationFrame === 'function') {
          rafId = win.requestAnimationFrame(run);
        } else {
          run();
        }
      };

      if (typeof MutationObserver !== 'undefined') {
        observer = new MutationObserver(() => {
          scheduleStabilize();
        });
        observer.observe(panelEl, { childList: true, subtree: true });
      }

      panelEl.addEventListener('astro:hydrate', scheduleStabilize, true);
      win.addEventListener('pointerdown', stopGuard, { capture: true, passive: true });
      win.addEventListener('keydown', stopGuard, { capture: true, passive: true });
      win.addEventListener('wheel', stopGuard, { capture: true, passive: true });
      win.addEventListener('touchstart', stopGuard, { capture: true, passive: true });
      timerId = setTimeout(stopGuard, lateHydrationWindowMs);

      restoreCleanup = stopGuard;
    };

    const degradeToNearest = (targetPanelIdx: number) => {
      const idx = targetPanelIdx >= 0 ? targetPanelIdx : 0;
      const activePanel = activateReaderPanel(reader, idx);
      missingPlaceNotice = true;
      if (win.history && typeof win.history.replaceState === 'function') {
        const cleanUrl = new URL(win.location.href);
        const slug = activePanel ? getPanelSlug(activePanel) : null;
        cleanUrl.hash = idx > 0 && slug ? `#${encodeURIComponent(slug)}` : '';
        win.history.replaceState(win.history.state, '', `${cleanUrl.pathname}${cleanUrl.search}${cleanUrl.hash}`);
        win.dispatchEvent(new Event('hashchange'));
      }
      render();
      if (activePanel) {
        const heading = activePanel.querySelector<HTMLElement>('.tp-panel-heading, h2, h3');
        focusElementCleanly(heading ?? activePanel);
      }
    };

    if (record.anchor) {
      const found = findElementForAnchor(record.anchor, panels, savedPanelIdx, doc);
      if (found) {
        const activePanel = activateReaderPanel(reader, found.panelIndex);
        if (activePanel) {
          alignAndFocusTarget(found.element, activePanel);
        }
        return;
      }

      // If the saved tab exists and still has unhydrated islands, wait briefly for late render before degrading.
      if (savedPanelIdx >= 0) {
        const savedPanel = activateReaderPanel(reader, savedPanelIdx);
        if (savedPanel && hasUnhydratedIslands(savedPanel) && typeof MutationObserver !== 'undefined') {
          let settled = false;
          let waitTimer: ReturnType<typeof setTimeout> | null = null;
          let waitObserver: MutationObserver | null = null;

          const stopWait = () => {
            settled = true;
            if (waitTimer !== null) {
              clearTimeout(waitTimer);
              waitTimer = null;
            }
            waitObserver?.disconnect();
            waitObserver = null;
            savedPanel.removeEventListener('astro:hydrate', checkLateAnchor, true);
            win.removeEventListener('pointerdown', stopWait, true);
            win.removeEventListener('keydown', stopWait, true);
          };

          const checkLateAnchor = () => {
            if (settled) return;
            const lateMatch = findElementForAnchor(record.anchor!, panels, savedPanelIdx, doc);
            if (lateMatch) {
              stopWait();
              const activePanel = activateReaderPanel(reader, lateMatch.panelIndex);
              if (activePanel) {
                alignAndFocusTarget(lateMatch.element, activePanel);
              }
            }
          };

          waitObserver = new MutationObserver(checkLateAnchor);
          waitObserver.observe(savedPanel, { childList: true, subtree: true });
          savedPanel.addEventListener('astro:hydrate', checkLateAnchor, true);
          win.addEventListener('pointerdown', stopWait, { capture: true, passive: true });
          win.addEventListener('keydown', stopWait, { capture: true, passive: true });
          waitTimer = setTimeout(() => {
            if (settled) return;
            stopWait();
            degradeToNearest(savedPanelIdx);
          }, Math.min(lateHydrationWindowMs, 1500));
          restoreCleanup = stopWait;
          return;
        }
        degradeToNearest(savedPanelIdx);
        return;
      }

      // Neither anchor nor saved tab exists -> start of lesson (tab 0) + notice.
      degradeToNearest(0);
      return;
    }

    // No anchor: saved place was a tab itself.
    if (savedPanelIdx >= 0) {
      const activePanel = activateReaderPanel(reader, savedPanelIdx);
      if (activePanel) {
        const heading = activePanel.querySelector<HTMLElement>('.tp-panel-heading, h2, h3');
        focusElementCleanly(heading ?? activePanel);
      }
      return;
    }

    // Saved tab no longer exists -> start of lesson (tab 0) + notice.
    degradeToNearest(0);
  };

  render();
  restoreSavedPlaceIfRequested();

  return () => {
    cancelPendingRestore();
    if (reader) {
      reader.removeEventListener('click', onReaderClick);
      reader.removeEventListener('keydown', onReaderKeyDown);
      reader.removeEventListener('change', onReaderInputOrChange);
      reader.removeEventListener('input', onReaderInputOrChange);
    }
    win.removeEventListener('storage', onStorageEvent);
    delete slot.dataset.tpPlaceReady;
  };
}

export function initAllTrailPostLessonPlaces(
  win: Window = window,
  doc: Document = document,
): void {
  doc
    .querySelectorAll<HTMLElement>('[data-trail-post-slot="lesson-saved-place"]')
    .forEach((slot) => {
      initTrailPostLessonPlace(slot, { win, doc });
    });
}
