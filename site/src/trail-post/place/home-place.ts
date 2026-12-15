/**
 * A1 home-page Continue controller for the Trail Post private preview.
 *
 * Mounts inside `#tp-home-resume-slot` (`data-trail-post-slot="home-resume"`):
 * - Reads `lu-trail:v1:a1-v1` without writing anything on load.
 * - When a valid saved lesson exists among the published A1 lessons rendered on
 *   the home page, renders "Continue" naming that lesson and linking directly
 *   to the saved place (`?tp-resume=1#<fragment>`), alongside switch-off and
 *   confirmed Clear controls.
 * - When the saved lesson no longer exists among published A1 lessons, keeps
 *   the learner on the A1 home with "Start", explains that the saved place is
 *   gone (`savedPlaceMissing`), and offers Clear.
 * - When cleared, removes only `lu-trail:v1:a1-v1` and returns the home page
 *   to "Start".
 * - When storage is refused or the record is damaged, never breaks the page or
 *   claims data is saved, and keeps "Start" working.
 * - Updates live when another tab saves, disables, or clears the record.
 *
 * Every interface text comes strictly from `site/src/trail-post/strings.ts`.
 */

import { TRAIL_POST_STRINGS, type TrailPostStringKey } from '../strings';
import {
  TRAIL_POST_A1_STORAGE_KEY,
  buildContinueHref,
  clearPlaceRecord,
  extractA1LessonSlug,
  readPlaceRecord,
  resolveBrowserStorage,
  setPlaceSavingEnabled,
  type StorageLike,
  type TrailPostPlaceRecord,
} from './store';

export interface HomeLessonEntry {
  readonly slug: string;
  readonly num: number;
  readonly numPadded: string;
  readonly href: string;
  readonly titleUk: string;
  readonly titleEn: string;
}

export interface HomePlaceOptions {
  readonly win?: Window;
  readonly doc?: Document;
  readonly storage?: StorageLike | null;
  readonly now?: () => Date;
}

function createBilingualSpan(
  doc: Document,
  key: TrailPostStringKey,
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

  const en = doc.createElement('small');
  en.className = 'tp-bi-en';
  en.lang = 'en';
  en.textContent = entry.en;
  wrap.appendChild(en);

  return wrap;
}

function createTextBlock(
  doc: Document,
  key: TrailPostStringKey,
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

  const en = doc.createElement('p');
  en.className = `${className}-en`;
  en.lang = 'en';
  en.textContent = entry.en;
  block.appendChild(en);

  return block;
}

/**
 * Derive the published A1 lesson catalog directly from the home page DOM so
 * there is one source of truth and zero duplicated curriculum tables.
 */
export function collectPublishedA1Lessons(doc: Document): Map<string, HomeLessonEntry> {
  const map = new Map<string, HomeLessonEntry>();
  const links = doc.querySelectorAll<HTMLAnchorElement>('#a1-course-map a.tp-lesson-link[href]');
  for (const link of links) {
    const href = link.getAttribute('href') ?? '';
    const slug = extractA1LessonSlug(href);
    if (!slug) continue;

    const numAttr = Number.parseInt(link.dataset.tpLessonNum ?? '', 10);
    const numText = link.querySelector('.tp-lesson-num')?.textContent?.trim() ?? '';
    const num = Number.isInteger(numAttr) && numAttr > 0 ? numAttr : Number.parseInt(numText, 10) || 0;
    const numPadded = numText || String(num).padStart(2, '0');
    const titleUk = link.querySelector('.tp-lesson-uk')?.textContent?.trim() ?? slug;
    const titleEn = link.querySelector('.tp-lesson-en')?.textContent?.trim() ?? '';

    map.set(slug, { slug, num, numPadded, href, titleUk, titleEn });
  }
  return map;
}

export function initTrailPostHomePlace(
  slot: HTMLElement,
  options: HomePlaceOptions = {},
): () => void {
  if (slot.dataset.tpPlaceReady === 'true') {
    return () => {};
  }
  if (slot.dataset.course !== 'a1-v1') {
    return () => {};
  }

  const win = options.win ?? window;
  const doc = options.doc ?? document;
  slot.dataset.tpPlaceReady = 'true';

  const getStorage = (): StorageLike | null =>
    options.storage !== undefined ? options.storage : resolveBrowserStorage(win);
  const now = options.now ?? (() => new Date());
  const publishedLessons = collectPublishedA1Lessons(doc);
  const startAction = doc.querySelector<HTMLAnchorElement>('[data-tp-start-action]');

  let confirmClearOpen = false;
  let clearedAnnouncement = false;

  const setStartProminence = (hasActiveContinue: boolean) => {
    if (!startAction) return;
    startAction.classList.toggle('tp-button-primary', !hasActiveContinue);
    startAction.classList.toggle('tp-button-secondary', hasActiveContinue);
  };

  const render = (focusTarget?: 'cancel' | 'clear-trigger' | 'start' | 'resume-saving') => {
    const readResult = readPlaceRecord(getStorage());
    slot.replaceChildren();

    if (readResult.status === 'empty') {
      setStartProminence(false);
      if (!clearedAnnouncement) {
        return;
      }
      const live = doc.createElement('div');
      live.className = 'tp-home-place-card tp-home-place-card--status';
      live.setAttribute('role', 'status');
      live.setAttribute('aria-live', 'polite');
      live.dataset.tpHomePlaceState = 'cleared';
      live.appendChild(createTextBlock(doc, 'clearPlaceDone', 'tp-place-live-msg'));
      slot.appendChild(live);
      if (focusTarget === 'start' && startAction) {
        startAction.focus();
      }
      return;
    }

    const card = doc.createElement('section');
    card.className = 'tp-home-place-card';
    card.setAttribute('aria-label', TRAIL_POST_STRINGS.trail.uk);

    const refs: {
      clearTrigger: HTMLButtonElement | null;
      resumeSaving: HTMLButtonElement | null;
      cancel: HTMLButtonElement | null;
    } = {
      clearTrigger: null,
      resumeSaving: null,
      cancel: null,
    };

    const appendClearControl = (container: HTMLElement) => {
      if (confirmClearOpen) return;
      const btn = doc.createElement('button');
      btn.type = 'button';
      btn.className = 'tp-place-btn tp-place-btn-quiet';
      btn.dataset.tpPlaceAction = 'clear-open';
      btn.appendChild(createBilingualSpan(doc, 'clearPlace'));
      btn.addEventListener('click', () => {
        confirmClearOpen = true;
        clearedAnnouncement = false;
        render('cancel');
      });
      container.appendChild(btn);
      refs.clearTrigger = btn;
    };

    const appendConfirmBoxIfOpen = () => {
      if (!confirmClearOpen) return;
      const confirmBox = doc.createElement('div');
      confirmBox.className = 'tp-place-confirm';
      confirmBox.setAttribute('role', 'group');
      const qId = 'tp-home-clear-question';
      confirmBox.setAttribute('aria-labelledby', qId);
      confirmBox.dataset.tpPlaceConfirm = 'open';

      const question = createTextBlock(doc, 'clearPlaceQuestion', 'tp-place-confirm-q');
      question.id = qId;
      confirmBox.appendChild(question);

      const confirmActions = doc.createElement('div');
      confirmActions.className = 'tp-place-confirm-actions';

      const cancel = doc.createElement('button');
      cancel.type = 'button';
      cancel.className = 'tp-place-btn';
      cancel.dataset.tpPlaceAction = 'clear-cancel';
      cancel.appendChild(createBilingualSpan(doc, 'clearPlaceCancel'));
      cancel.addEventListener('click', () => {
        confirmClearOpen = false;
        render('clear-trigger');
      });
      refs.cancel = cancel;

      const confirmBtn = doc.createElement('button');
      confirmBtn.type = 'button';
      confirmBtn.className = 'tp-place-btn tp-place-btn-danger';
      confirmBtn.dataset.tpPlaceAction = 'clear-confirm';
      confirmBtn.appendChild(createBilingualSpan(doc, 'clear'));
      confirmBtn.addEventListener('click', () => {
        const cleared = clearPlaceRecord(getStorage());
        confirmClearOpen = false;
        if (cleared.ok) {
          clearedAnnouncement = true;
          render('start');
        } else {
          render();
        }
      });

      confirmBox.addEventListener('keydown', (event: KeyboardEvent) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          confirmClearOpen = false;
          render('clear-trigger');
        }
      });

      confirmActions.appendChild(cancel);
      confirmActions.appendChild(confirmBtn);
      confirmBox.appendChild(confirmActions);
      card.appendChild(confirmBox);
    };

    const applyFocus = () => {
      if (focusTarget === 'cancel' && refs.cancel) refs.cancel.focus();
      else if (focusTarget === 'clear-trigger' && refs.clearTrigger) refs.clearTrigger.focus();
      else if (focusTarget === 'resume-saving' && refs.resumeSaving) refs.resumeSaving.focus();
    };

    if (readResult.status === 'unavailable') {
      setStartProminence(false);
      card.dataset.tpHomePlaceState = 'unavailable';
      const status = doc.createElement('p');
      status.className = 'tp-place-status-line';
      status.setAttribute('role', 'status');
      status.appendChild(createBilingualSpan(doc, 'noSave'));
      card.appendChild(status);
      slot.appendChild(card);
      return;
    }

    if (readResult.status === 'corrupt') {
      setStartProminence(false);
      card.dataset.tpHomePlaceState = 'corrupt';
      const status = doc.createElement('p');
      status.className = 'tp-place-status-line';
      status.setAttribute('role', 'status');
      status.appendChild(createBilingualSpan(doc, 'noSave'));
      card.appendChild(status);

      const controls = doc.createElement('div');
      controls.className = 'tp-place-actions';
      appendClearControl(controls);
      if (controls.childElementCount > 0) card.appendChild(controls);
      appendConfirmBoxIfOpen();
      slot.appendChild(card);
      applyFocus();
      return;
    }

    // readResult.status === 'ok'
    const record: TrailPostPlaceRecord = readResult.record;
    const matchedLesson = record.lesson ? publishedLessons.get(record.lesson) : undefined;
    const continueHref = matchedLesson ? buildContinueHref(record) : null;

    if (matchedLesson && continueHref) {
      setStartProminence(true);
      card.dataset.tpHomePlaceState = record.enabled ? 'resume' : 'resume-disabled';

      const heading = doc.createElement('p');
      heading.className = 'tp-home-place-kicker';
      heading.appendChild(createBilingualSpan(doc, 'continueFromStopped'));
      card.appendChild(heading);

      const lessonLine = doc.createElement('p');
      lessonLine.className = 'tp-home-place-lesson';
      lessonLine.dataset.tpContinueLessonSlug = matchedLesson.slug;

      const labelWrap = doc.createElement('span');
      labelWrap.className = 'tp-home-place-lesson-num';
      labelWrap.textContent = `${TRAIL_POST_STRINGS.lesson.uk} ${matchedLesson.numPadded}`;
      lessonLine.appendChild(labelWrap);

      const titleUk = doc.createElement('span');
      titleUk.className = 'tp-home-place-lesson-uk';
      titleUk.lang = 'uk';
      titleUk.textContent = matchedLesson.titleUk;
      lessonLine.appendChild(titleUk);

      if (matchedLesson.titleEn) {
        const titleEn = doc.createElement('small');
        titleEn.className = 'tp-home-place-lesson-en';
        titleEn.lang = 'en';
        titleEn.textContent = matchedLesson.titleEn;
        lessonLine.appendChild(titleEn);
      }
      card.appendChild(lessonLine);

      const statusLine = doc.createElement('p');
      statusLine.className = 'tp-place-status-line';
      statusLine.appendChild(createBilingualSpan(doc, record.enabled ? 'local' : 'noSave'));
      card.appendChild(statusLine);

      const actions = doc.createElement('div');
      actions.className = 'tp-place-actions';

      const continueLink = doc.createElement('a');
      continueLink.className = 'tp-button tp-button-primary tp-home-continue-link';
      continueLink.href = continueHref;
      continueLink.dataset.tpContinueAction = 'true';
      continueLink.appendChild(createBilingualSpan(doc, 'resume'));
      const arrow = doc.createElement('span');
      arrow.setAttribute('aria-hidden', 'true');
      arrow.textContent = '→';
      continueLink.appendChild(arrow);
      actions.appendChild(continueLink);

      if (record.enabled) {
        const stopBtn = doc.createElement('button');
        stopBtn.type = 'button';
        stopBtn.className = 'tp-place-btn';
        stopBtn.dataset.tpPlaceAction = 'stop';
        stopBtn.appendChild(createBilingualSpan(doc, 'stopSavingPlace'));
        stopBtn.addEventListener('click', () => {
          confirmClearOpen = false;
      const result = setPlaceSavingEnabled(getStorage(), false, { now });
      if (!result.ok) {
        render();
        return;
      }
      render('resume-saving');
        });
        actions.appendChild(stopBtn);
      } else {
        const btn = doc.createElement('button');
        btn.type = 'button';
        btn.className = 'tp-place-btn';
        btn.dataset.tpPlaceAction = 'resume-saving';
        btn.appendChild(createBilingualSpan(doc, 'resumeSavingPlace'));
        btn.addEventListener('click', () => {
          confirmClearOpen = false;
          const result = setPlaceSavingEnabled(getStorage(), true, { now });
          if (!result.ok) {
            render();
            return;
          }
          render();
        });
        actions.appendChild(btn);
        refs.resumeSaving = btn;
      }

      appendClearControl(actions);
      card.appendChild(actions);
      appendConfirmBoxIfOpen();
      slot.appendChild(card);
      applyFocus();
      return;
    }

    // Saved lesson no longer exists in A1 published lessons -> stay on A1 home with Start and explain.
    if (record.lesson && !matchedLesson) {
      setStartProminence(false);
      card.dataset.tpHomePlaceState = 'missing-lesson';

      const live = doc.createElement('div');
      live.setAttribute('role', 'status');
      live.setAttribute('aria-live', 'polite');
      live.appendChild(createTextBlock(doc, 'savedPlaceMissing', 'tp-place-live-msg'));
      card.appendChild(live);

      const controls = doc.createElement('div');
      controls.className = 'tp-place-actions';
      appendClearControl(controls);
      if (controls.childElementCount > 0) card.appendChild(controls);
      appendConfirmBoxIfOpen();
      slot.appendChild(card);
      applyFocus();
      return;
    }

    // Record exists with no lesson yet (e.g., user switched saving off before saving any lesson).
    setStartProminence(false);
    if (!record.enabled) {
      card.dataset.tpHomePlaceState = 'disabled-empty';
      const status = doc.createElement('p');
      status.className = 'tp-place-status-line';
      status.appendChild(createBilingualSpan(doc, 'noSave'));
      card.appendChild(status);

      const controls = doc.createElement('div');
      controls.className = 'tp-place-actions';
      const btn = doc.createElement('button');
      btn.type = 'button';
      btn.className = 'tp-place-btn';
      btn.dataset.tpPlaceAction = 'resume-saving';
      btn.appendChild(createBilingualSpan(doc, 'resumeSavingPlace'));
      btn.addEventListener('click', () => {
        confirmClearOpen = false;
        clearPlaceRecord(getStorage());
        render();
      });
      controls.appendChild(btn);
      refs.resumeSaving = btn;
      appendClearControl(controls);
      card.appendChild(controls);
      appendConfirmBoxIfOpen();
      slot.appendChild(card);
      applyFocus();
    }
  };

  const onStorageEvent = (event: StorageEvent) => {
    if (event.key !== null && event.key !== TRAIL_POST_A1_STORAGE_KEY) return;
    confirmClearOpen = false;
    clearedAnnouncement = false;
    render();
  };

  win.addEventListener('storage', onStorageEvent);
  render();

  return () => {
    win.removeEventListener('storage', onStorageEvent);
    delete slot.dataset.tpPlaceReady;
  };
}

export function initAllTrailPostHomePlaces(
  win: Window = window,
  doc: Document = document,
): void {
  doc
    .querySelectorAll<HTMLElement>('[data-trail-post-slot="home-resume"]')
    .forEach((slot) => {
      initTrailPostHomePlace(slot, { win, doc });
    });
}
