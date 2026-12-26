// @vitest-environment happy-dom

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, describe, expect, test, vi } from 'vitest';
import {
  TRAIL_POST_A1_STORAGE_KEY,
  anchorToHashFragment,
  buildContinueHref,
  clearPlaceRecord,
  extractA1LessonSlug,
  parsePlaceRecord,
  readPlaceRecord,
  savePlacePosition,
  setPlaceSavingEnabled,
  type StorageLike,
} from '../../src/trail-post/place/store';
import { initTrailPostLessonPlace } from '../../src/trail-post/place/lesson-place';
import { initTrailPostHomePlace } from '../../src/trail-post/place/home-place';
import { initTrailPostReader } from '../../src/trail-post/reader/controller';
import { TRAIL_POST_STRINGS } from '../../src/trail-post/strings';

class MemoryStorage implements StorageLike {
  readonly data = new Map<string, string>();
  readThrows: Error | null = null;
  writeThrows: Error | null = null;
  removeThrows: Error | null = null;
  setItemCalls = 0;

  getItem(key: string): string | null {
    if (this.readThrows) throw this.readThrows;
    return this.data.has(key) ? (this.data.get(key) ?? null) : null;
  }

  setItem(key: string, value: string): void {
    this.setItemCalls += 1;
    if (this.writeThrows) throw this.writeThrows;
    this.data.set(key, value);
  }

  removeItem(key: string): void {
    if (this.removeThrows) throw this.removeThrows;
    this.data.delete(key);
  }
}

const cleanups: Array<() => void> = [];

afterEach(() => {
  while (cleanups.length > 0) {
    cleanups.pop()?.();
  }
  document.body.innerHTML = '';
  window.history.replaceState(null, '', '/');
});

function buildLessonFixtureDom(options: { uiCue?: 'paired' | 'uk'; withUnhydratedIsland?: boolean } = {}) {
  const uiCue = options.uiCue ?? 'paired';
  document.body.innerHTML = `
    <div data-trail-post="a1">
      <article class="tp-lesson-page">
        <div
          id="tp-lesson-saved-place-slot"
          class="tp-slot-lesson-saved-place"
          data-trail-post-slot="lesson-saved-place"
          data-course="a1-v1"
          data-lesson-path="/a1-v1/sounds-letters-and-hello/"
        ></div>
        <div class="lu-tabs tp-reader" data-tp-reader="a1" data-tp-ui-cue="${uiCue}">
          <div class="tp-tabs" role="tablist">
            <button type="button" role="tab" id="tab-panel-0-tab" aria-controls="tab-panel-0" aria-selected="true" tabindex="0" data-tp-tab="lesson">Урок</button>
            <button type="button" role="tab" id="tab-panel-1-tab" aria-controls="tab-panel-1" aria-selected="false" tabindex="-1" data-tp-tab="vocabulary">Словник</button>
            <button type="button" role="tab" id="tab-panel-2-tab" aria-controls="tab-panel-2" aria-selected="false" tabindex="-1" data-tp-tab="activities">Вправи</button>
            <button type="button" role="tab" id="tab-panel-3-tab" aria-controls="tab-panel-3" aria-selected="false" tabindex="-1" data-tp-tab="resources">Ресурси</button>
          </div>
          <div class="tp-tab-panels">
            <section class="tp-tab-panel is-active" id="tab-panel-0" role="tabpanel" data-tp-tab="lesson" data-tp-slug="lesson" data-tp-anchor="tab:lesson" data-tp-aliases="lesson,урок">
              <h2 class="tp-panel-heading">Урок</h2>
              <p><a id="jump-to-greetings" href="#greetings">Jump to greetings</a></p>
              <h3 id="greetings" data-tp-anchor="heading:greetings">Greetings</h3>
            </section>
            <section class="tp-tab-panel" id="tab-panel-1" role="tabpanel" hidden data-tp-tab="vocabulary" data-tp-slug="vocabulary" data-tp-anchor="tab:vocabulary" data-tp-aliases="vocabulary,словник">
              <h2 class="tp-panel-heading">Словник</h2>
              <div class="tp-exercise-slot tp-vocab-slot" id="tp-vocab-vocabulary-1" data-tp-anchor="vocab:vocabulary:1">
                <button type="button" id="vocab-btn">Listen</button>
              </div>
            </section>
            <section class="tp-tab-panel" id="tab-panel-2" role="tabpanel" hidden data-tp-tab="activities" data-tp-slug="activities" data-tp-anchor="tab:activities" data-tp-aliases="activities,вправи">
              <h2 class="tp-panel-heading">Вправи</h2>
              <div class="tp-exercise-slot" id="tp-ex-activities-1" data-tp-anchor="exercise:activities:1">
                ${
                  options.withUnhydratedIsland
                    ? '<astro-island ssr></astro-island>'
                    : '<astro-island><input id="ex-input" type="text" /><button type="button" id="ex-check">Перевірити</button></astro-island>'
                }
              </div>
            </section>
            <section class="tp-tab-panel" id="tab-panel-3" role="tabpanel" hidden data-tp-tab="resources" data-tp-slug="resources" data-tp-anchor="tab:resources" data-tp-aliases="resources,ресурси">
              <h2 class="tp-panel-heading">Ресурси</h2>
            </section>
          </div>
        </div>
      </article>
    </div>
  `;
  return document.getElementById('tp-lesson-saved-place-slot')!;
}

function buildHomeFixtureDom() {
  document.body.innerHTML = `
    <div data-trail-post="a1">
      <div class="tp-hero-actions">
        <a class="tp-button tp-button-primary" href="/a1-v1/sounds-letters-and-hello/" data-tp-start-action>Почати</a>
        <div id="tp-home-resume-slot" class="tp-slot-home-resume" data-trail-post-slot="home-resume" data-course="a1-v1"></div>
      </div>
      <section id="a1-course-map">
        <ol class="tp-lesson-list">
          <li>
            <a class="tp-lesson-link" href="/a1-v1/sounds-letters-and-hello/" data-tp-lesson-num="1">
              <span class="tp-lesson-num">01</span>
              <span class="tp-lesson-titles">
                <span class="tp-lesson-uk">Звуки, літери і привіт</span>
                <small class="tp-lesson-en" lang="en">Sounds, Letters, and Hello</small>
              </span>
            </a>
          </li>
          <li>
            <a class="tp-lesson-link" href="/a1-v1/my-world/" data-tp-lesson-num="2">
              <span class="tp-lesson-num">02</span>
              <span class="tp-lesson-titles">
                <span class="tp-lesson-uk">Мій світ</span>
                <small class="tp-lesson-en" lang="en">My World</small>
              </span>
            </a>
          </li>
        </ol>
      </section>
    </div>
  `;
  return document.getElementById('tp-home-resume-slot')!;
}

describe('Trail Post A1 local place store', () => {
  test('saves only version, course, enabled, lesson, tab, anchor, and updatedAt under lu-trail:v1:a1-v1 and rejects damaged or extra-field payloads (defect class: place_store_schema_leak_or_corrupt_accepted)', () => {
    const storage = new MemoryStorage();
    const fixedNow = () => new Date('2026-12-15T16:30:00.000Z');

    const saved = savePlacePosition(
      storage,
      { lesson: 'sounds-letters-and-hello', tab: 'activities', anchor: 'exercise:activities:1' },
      { now: fixedNow },
    );
    expect(saved.ok).toBe(true);
    expect([...storage.data.keys()]).toEqual([TRAIL_POST_A1_STORAGE_KEY]);

    const raw = JSON.parse(storage.data.get(TRAIL_POST_A1_STORAGE_KEY)!);
    expect(Object.keys(raw).sort()).toEqual([
      'anchor',
      'course',
      'enabled',
      'lesson',
      'tab',
      'updatedAt',
      'version',
    ]);
    expect(raw).toEqual({
      version: 1,
      course: 'a1-v1',
      enabled: true,
      lesson: 'sounds-letters-and-hello',
      tab: 'activities',
      anchor: 'exercise:activities:1',
      updatedAt: '2026-12-15T16:30:00.000Z',
    });

    expect(buildContinueHref(raw)).toBe(
      '/a1-v1/sounds-letters-and-hello/?tp-resume=1#tp-ex-activities-1',
    );
    expect(anchorToHashFragment('heading:greetings', 'lesson')).toBe('greetings');
    expect(anchorToHashFragment('vocab:vocabulary:2', 'vocabulary')).toBe('tp-vocab-vocabulary-2');
    expect(anchorToHashFragment(null, 'resources')).toBe('resources');
    expect(extractA1LessonSlug('/a1-v1/sounds-letters-and-hello/?foo=1#bar')).toBe(
      'sounds-letters-and-hello',
    );
    expect(extractA1LessonSlug('/a1-v1/')).toBeNull();

    // Damaged / unexpected payloads must fail closed as corrupt.
    const badPayloads = [
      '{not-json',
      '[]',
      JSON.stringify({ ...raw, version: 2 }),
      JSON.stringify({ ...raw, course: 'a2' }),
      JSON.stringify({ ...raw, answers: ['secret'] }),
      JSON.stringify({ ...raw, enabled: 'yes' }),
      JSON.stringify({ ...raw, updatedAt: 'not-a-date' }),
      JSON.stringify({ ...raw, lesson: '../etc/passwd' }),
      JSON.stringify({ ...raw, anchor: 'javascript:alert(1)' }),
      JSON.stringify({ ...raw, lesson: null, tab: 'lesson', anchor: null }),
    ];
    for (const payload of badPayloads) {
      const parsed = parsePlaceRecord(payload);
      expect(parsed.status, `expected corrupt for ${payload}`).toBe('corrupt');
    }
  });

  test('clear removes only lu-trail:v1:a1-v1 and leaves all other browser keys untouched byte for byte (defect class: clear_place_mutates_unrelated_storage_keys)', () => {
    const storage = new MemoryStorage();
    const unrelated: Record<string, string> = {
      'lu-theme': 'dark',
      'lu-chrome-locale': 'en',
      'lu-lexicon-srs': '{"cards":{"1":{"due":1700000000}}}',
      'lu-lexicon-practice-streak': '{"count":7,"lastDate":"2026-12-15"}',
      'lu-practice-session': '{"deck":"a1","index":4}',
      skipgc: 't',
    };
    for (const [k, v] of Object.entries(unrelated)) {
      storage.data.set(k, v);
    }

    savePlacePosition(storage, {
      lesson: 'sounds-letters-and-hello',
      tab: 'activities',
      anchor: 'exercise:activities:1',
    });

    const cleared = clearPlaceRecord(storage);
    expect(cleared).toEqual({ ok: true });
    expect(storage.data.has(TRAIL_POST_A1_STORAGE_KEY)).toBe(false);
    for (const [k, v] of Object.entries(unrelated)) {
      expect(storage.data.get(k)).toBe(v);
    }
  });

  test('Clear cannot discard an opt-out when reading or replacing the record fails', () => {
    const storage = new MemoryStorage();
    savePlacePosition(storage, { lesson: 'sounds-letters-and-hello', tab: 'activities', anchor: null });
    setPlaceSavingEnabled(storage, false);
    const original = storage.getItem(TRAIL_POST_A1_STORAGE_KEY);
    storage.readThrows = new Error('read denied');
    expect(clearPlaceRecord(storage)).toMatchObject({ ok: false, reason: 'unavailable' });
    storage.readThrows = null;
    storage.writeThrows = new Error('write denied');
    expect(clearPlaceRecord(storage)).toMatchObject({ ok: false, reason: 'unavailable' });
    expect(storage.getItem(TRAIL_POST_A1_STORAGE_KEY)).toBe(original);
  });

  test('re-reading before save prevents resurrecting cleared or disabled records and handles blocked storage (defect class: concurrent_clear_or_disable_resurrected)', () => {
    const storage = new MemoryStorage();
    savePlacePosition(storage, {
      lesson: 'sounds-letters-and-hello',
      tab: 'activities',
      anchor: null,
    });

    // Simulate another tab clearing storage.
    storage.removeItem(TRAIL_POST_A1_STORAGE_KEY);
    const afterClear = savePlacePosition(
      storage,
      { lesson: 'sounds-letters-and-hello', tab: 'resources', anchor: null },
      { hadKnownRecord: true },
    );
    expect(afterClear).toEqual({ ok: false, reason: 'cleared' });
    expect(storage.data.has(TRAIL_POST_A1_STORAGE_KEY)).toBe(false);

    // Simulate switching off: further saves refuse to overwrite.
    const disabled = setPlaceSavingEnabled(storage, false);
    expect(disabled.ok).toBe(true);
    const afterDisable = savePlacePosition(storage, {
      lesson: 'sounds-letters-and-hello',
      tab: 'vocabulary',
      anchor: null,
    });
    expect(afterDisable).toEqual({ ok: false, reason: 'disabled' });
    const reread = readPlaceRecord(storage);
    expect(reread.status).toBe('ok');
    if (reread.status === 'ok') {
      expect(reread.record.enabled).toBe(false);
      expect(reread.record.lesson).toBeNull();
    }

    // Blocked storage never throws.
    storage.writeThrows = new DOMException('Quota exceeded', 'QuotaExceededError');
    const quotaFail = setPlaceSavingEnabled(storage, true);
    expect(quotaFail.ok).toBe(false);
    if (!quotaFail.ok) expect(quotaFail.reason).toBe('unavailable');
  });
});

describe('Trail Post A1 lesson place controller', () => {
  test('opening or scrolling saves nothing, shows shared-computer notice before first action, and saves only place metadata on deliberate tab, exercise, or link actions (defect class: passive_open_writes_storage_or_leaks_answers)', () => {
    const storage = new MemoryStorage();
    const slot = buildLessonFixtureDom({ uiCue: 'paired' });
    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/');

    cleanups.push(initTrailPostLessonPlace(slot, { storage }));

    // Zero writes on open or scroll.
    window.dispatchEvent(new Event('scroll'));
    expect(storage.setItemCalls).toBe(0);
    expect(storage.data.has(TRAIL_POST_A1_STORAGE_KEY)).toBe(false);

    // Notice and switch-off button are visible before the first action.
    expect(slot.textContent).toContain(TRAIL_POST_STRINGS.local.uk);
    expect(slot.textContent).toContain(TRAIL_POST_STRINGS.saveNotice.uk);
    expect(slot.textContent).toContain(TRAIL_POST_STRINGS.saveNotice.en);
    expect(slot.querySelector('[data-tp-place-action="stop"]')).not.toBeNull();

    // 1. Deliberate tab click saves tab with anchor=null.
    document.getElementById('tab-panel-2-tab')!.click();
    let rec = JSON.parse(storage.data.get(TRAIL_POST_A1_STORAGE_KEY)!);
    expect(rec.lesson).toBe('sounds-letters-and-hello');
    expect(rec.tab).toBe('activities');
    expect(rec.anchor).toBeNull();

    // 2. Typing into an exercise saves the exercise anchor, NEVER the typed text.
    const input = document.getElementById('ex-input') as HTMLInputElement;
    input.value = 'private learner answer';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    const rawAfterInput = storage.data.get(TRAIL_POST_A1_STORAGE_KEY)!;
    expect(rawAfterInput).not.toContain('private learner answer');
    rec = JSON.parse(rawAfterInput);
    expect(rec.tab).toBe('activities');
    expect(rec.anchor).toBe('exercise:activities:1');

    // 3. Clicking an internal lesson heading link saves heading anchor.
    document.getElementById('jump-to-greetings')!.click();
    rec = JSON.parse(storage.data.get(TRAIL_POST_A1_STORAGE_KEY)!);
    expect(rec.tab).toBe('lesson');
    expect(rec.anchor).toBe('heading:greetings');
  });

  test('lessons 35+ (uk-only cue band) omit English cues in saved-place bar (defect class: place_bar_leaks_english_cues_past_lesson_34)', () => {
    const storage = new MemoryStorage();
    const slot = buildLessonFixtureDom({ uiCue: 'uk' });
    window.history.replaceState(null, '', '/a1-v1/checkpoint-places/');
    slot.dataset.lessonPath = '/a1-v1/checkpoint-places/';

    cleanups.push(initTrailPostLessonPlace(slot, { storage }));

    expect(slot.textContent).toContain(TRAIL_POST_STRINGS.saveNotice.uk);
    expect(slot.textContent).not.toContain(TRAIL_POST_STRINGS.saveNotice.en);
    expect(slot.querySelector('[lang="en"]')).toBeNull();
  });

  test('switching off stops saving at once; clearing asks once with Cancel focused first and keeps data cleared across interactions and cross-tab events (defect class: stop_or_clear_fails_to_halt_writes)', () => {
    const storage = new MemoryStorage();
    storage.data.set('lu-theme', 'dark');
    const slot = buildLessonFixtureDom();
    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/');

    cleanups.push(initTrailPostLessonPlace(slot, { storage }));

    // Save once.
    document.getElementById('tab-panel-2-tab')!.click();
    expect(storage.data.has(TRAIL_POST_A1_STORAGE_KEY)).toBe(true);

    // Switch off: persists enabled=false and stops saving immediately.
    slot.querySelector<HTMLButtonElement>('[data-tp-place-action="stop"]')!.click();
    const afterStop = JSON.parse(storage.data.get(TRAIL_POST_A1_STORAGE_KEY)!);
    expect(afterStop.enabled).toBe(false);
    expect(slot.textContent).toContain(TRAIL_POST_STRINGS.noSave.uk);

    const writesBeforeClick = storage.setItemCalls;
    document.getElementById('tab-panel-3-tab')!.click();
    expect(storage.setItemCalls).toBe(writesBeforeClick);
    expect(JSON.parse(storage.data.get(TRAIL_POST_A1_STORAGE_KEY)!).tab).toBe('activities');

    // Clear asks once; Cancel is focused first and preserves data.
    slot.querySelector<HTMLButtonElement>('[data-tp-place-action="clear-open"]')!.click();
    const cancelBtn = slot.querySelector<HTMLButtonElement>('[data-tp-place-action="clear-cancel"]')!;
    expect(document.activeElement).toBe(cancelBtn);
    cancelBtn.click();
    expect(storage.data.has(TRAIL_POST_A1_STORAGE_KEY)).toBe(true);

    // Clear forgets the position, but the explicit opt-out must survive a new visit.
    slot.querySelector<HTMLButtonElement>('[data-tp-place-action="clear-open"]')!.click();
    slot.querySelector<HTMLButtonElement>('[data-tp-place-action="clear-confirm"]')!.click();
    const cleared = storage.getItem(TRAIL_POST_A1_STORAGE_KEY);
    expect(readPlaceRecord(storage)).toMatchObject({
      status: 'ok', record: { enabled: false, lesson: null, tab: null, anchor: null },
    });
    expect(storage.data.get('lu-theme')).toBe('dark');
    expect(slot.textContent).toContain(TRAIL_POST_STRINGS.clearPlaceDone.uk);

    document.getElementById('ex-check')!.click();
    expect(storage.getItem(TRAIL_POST_A1_STORAGE_KEY)).toBe(cleared);
    slot.querySelector<HTMLButtonElement>('[data-tp-place-action="resume-saving"]')!.click();
    document.getElementById('tab-panel-3-tab')!.click();
    expect(readPlaceRecord(storage)).toMatchObject({ record: { enabled: true, tab: 'resources' } });
  });

  test('Continue with a stale fragment must not return the keyboard tab stop to the old panel', () => {
    const storage = new MemoryStorage();
    savePlacePosition(storage, { lesson: 'sounds-letters-and-hello', tab: 'activities', anchor: null });
    const slot = buildLessonFixtureDom();
    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/?tp-resume=1#lesson');
    const reader = document.querySelector<HTMLElement>('.tp-reader')!;
    cleanups.push(initTrailPostReader(reader), initTrailPostLessonPlace(slot, { storage }));

    const selected = document.getElementById('tab-panel-2-tab')!;
    expect(selected.getAttribute('aria-selected')).toBe('true');
    selected.focus();
    selected.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
    expect(document.activeElement).toBe(document.getElementById('tab-panel-3-tab'));
    document.getElementById('ex-check')!.focus();
    expect([...reader.querySelectorAll('[role="tab"][tabindex="0"]')]).toEqual([selected]);
  });

  test('a refused Stop write keeps keyboard focus on the no-save status without a live message', () => {
    const storage = new MemoryStorage();
    storage.writeThrows = new Error('storage denied');
    const slot = buildLessonFixtureDom();
    cleanups.push(initTrailPostLessonPlace(slot, { storage }));
    const stop = slot.querySelector<HTMLButtonElement>('[data-tp-place-action="stop"]')!;
    stop.focus();
    stop.click();
    expect(document.activeElement?.matches('[data-tp-place-status="no-save"]')).toBe(true);
    expect(slot.contains(document.activeElement)).toBe(true);
  });

  test('cross-tab storage clear halts writes in an already open tab without resurrecting cleared data (defect class: second_tab_resurrects_cleared_place)', () => {
    const storage = new MemoryStorage();
    const slot = buildLessonFixtureDom();
    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/');

    cleanups.push(initTrailPostLessonPlace(slot, { storage }));
    document.getElementById('tab-panel-2-tab')!.click();
    expect(storage.data.has(TRAIL_POST_A1_STORAGE_KEY)).toBe(true);

    // Another tab clears storage and fires the storage event.
    storage.data.delete(TRAIL_POST_A1_STORAGE_KEY);
    window.dispatchEvent(
      new StorageEvent('storage', {
        key: TRAIL_POST_A1_STORAGE_KEY,
        newValue: null,
      }),
    );

    expect(slot.textContent).toContain(TRAIL_POST_STRINGS.noSave.uk);

    // Interacting in this tab must NOT bring back the cleared record.
    document.getElementById('ex-check')!.click();
    expect(storage.data.has(TRAIL_POST_A1_STORAGE_KEY)).toBe(false);
  });

  test('Continue (?tp-resume=1) opens and focuses the saved exercise (including after late island hydration), while a normal link never warps (defect class: resume_focus_lost_or_normal_link_warped)', async () => {
    const storage = new MemoryStorage();
    savePlacePosition(storage, {
      lesson: 'sounds-letters-and-hello',
      tab: 'activities',
      anchor: 'exercise:activities:1',
    });

    // 1. Normal link without ?tp-resume=1 stays on tab 0.
    const normalSlot = buildLessonFixtureDom();
    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/');
    const stopNormal = initTrailPostLessonPlace(normalSlot, { storage });
    expect(document.getElementById('tab-panel-0')!.hidden).toBe(false);
    expect(document.getElementById('tab-panel-2')!.hidden).toBe(true);
    stopNormal();

    // 2. Continue link (?tp-resume=1) opens tab 2, focuses exercise, strips param, and retains focus across late hydration.
    const resumeSlot = buildLessonFixtureDom({ withUnhydratedIsland: true });
    window.history.replaceState(
      null,
      '',
      '/a1-v1/sounds-letters-and-hello/?tp-resume=1#tp-ex-activities-1',
    );
    cleanups.push(initTrailPostLessonPlace(resumeSlot, { storage, lateHydrationWindowMs: 500 }));

    expect(window.location.search).toBe('');
    const panel2 = document.getElementById('tab-panel-2')!;
    const exerciseSlot = document.getElementById('tp-ex-activities-1')!;
    expect(panel2.hidden).toBe(false);
    expect(document.activeElement).toBe(exerciseSlot);

    // Simulate late React hydration dropping focus to body inside astro-island.
    const island = exerciseSlot.querySelector('astro-island')!;
    island.removeAttribute('ssr');
    island.innerHTML = '<button type="button" id="late-btn">Перевірити</button>';
    (document.activeElement as HTMLElement)?.blur();
    island.dispatchEvent(new CustomEvent('astro:hydrate', { bubbles: true }));

    // Focus is restored back to the saved exercise slot after late hydration.
    await vi.waitFor(() => {
      expect(document.activeElement).toBe(exerciseSlot);
    });
  });

  test('missing saved anchor falls back to its tab with notice; missing saved tab falls back to start of lesson with notice (defect class: missing_saved_place_broken_or_silent)', () => {
    const storage = new MemoryStorage();

    // Case A: anchor removed, tab still exists -> opens saved tab and announces savedPlaceMissing.
    savePlacePosition(storage, {
      lesson: 'sounds-letters-and-hello',
      tab: 'activities',
      anchor: 'exercise:activities:99',
    });
    const slotA = buildLessonFixtureDom();
    window.history.replaceState(
      null,
      '',
      '/a1-v1/sounds-letters-and-hello/?tp-resume=1#tp-ex-activities-99',
    );
    const stopA = initTrailPostLessonPlace(slotA, { storage });
    expect(document.getElementById('tab-panel-2')!.hidden).toBe(false);
    expect(slotA.textContent).toContain(TRAIL_POST_STRINGS.savedPlaceMissing.uk);
    stopA();

    // Case B: tab removed -> opens tab 0 (start of lesson) and announces savedPlaceMissing.
    savePlacePosition(storage, {
      lesson: 'sounds-letters-and-hello',
      tab: 'removed-tab',
      anchor: null,
    });
    const slotB = buildLessonFixtureDom();
    window.history.replaceState(
      null,
      '',
      '/a1-v1/sounds-letters-and-hello/?tp-resume=1#removed-tab',
    );
    cleanups.push(initTrailPostLessonPlace(slotB, { storage }));
    expect(document.getElementById('tab-panel-0')!.hidden).toBe(false);
    expect(slotB.textContent).toContain(TRAIL_POST_STRINGS.savedPlaceMissing.uk);
  });

  test('refused storage and damaged records never break the lesson or falsely claim saved (defect class: storage_failure_crashes_or_claims_saved)', () => {
    // 1. Refused storage on write -> shows noSave + explicit retrySave without background loop.
    const blockedStorage = new MemoryStorage();
    blockedStorage.writeThrows = new DOMException('Blocked', 'SecurityError');
    const slotBlocked = buildLessonFixtureDom();
    window.history.replaceState(null, '', '/a1-v1/sounds-letters-and-hello/');
    const stopBlocked = initTrailPostLessonPlace(slotBlocked, { storage: blockedStorage });
    document.getElementById('tab-panel-2-tab')!.click();
    expect(slotBlocked.textContent).toContain(TRAIL_POST_STRINGS.noSave.uk);
    expect(slotBlocked.querySelector('[data-tp-place-action="retry-save"]')).not.toBeNull();
    const callsAfterFirstFail = blockedStorage.setItemCalls;
    document.getElementById('tab-panel-3-tab')!.click();
    expect(blockedStorage.setItemCalls).toBe(callsAfterFirstFail);
    stopBlocked();

    // 2. Damaged record -> shows noSave + Clear, does not throw.
    const corruptStorage = new MemoryStorage();
    corruptStorage.data.set(TRAIL_POST_A1_STORAGE_KEY, '{broken');
    const slotCorrupt = buildLessonFixtureDom();
    cleanups.push(initTrailPostLessonPlace(slotCorrupt, { storage: corruptStorage }));
    expect(slotCorrupt.textContent).toContain(TRAIL_POST_STRINGS.noSave.uk);
    expect(slotCorrupt.querySelector('[data-tp-place-action="clear-open"]')).not.toBeNull();
  });
});

describe('Trail Post A1 home place controller', () => {
  test('renders Continue naming the saved lesson, degrades missing lessons to home with notice, and Clear returns home to Start (defect class: home_continue_missing_or_clear_broken)', () => {
    const storage = new MemoryStorage();
    storage.data.set('lu-theme', 'light');
    storage.data.set('lu-lexicon-srs', '{"keep":true}');

    // 1. Empty storage -> slot stays empty, Start stays primary, zero writes.
    const emptySlot = buildHomeFixtureDom();
    const stopEmpty = initTrailPostHomePlace(emptySlot, { storage });
    expect(emptySlot.childElementCount).toBe(0);
    expect(storage.setItemCalls).toBe(0);
    stopEmpty();

    // 2. Saved lesson exists -> renders Continue naming lesson 1 with ?tp-resume=1 href.
    savePlacePosition(storage, {
      lesson: 'sounds-letters-and-hello',
      tab: 'activities',
      anchor: 'exercise:activities:1',
    });
    const resumeSlot = buildHomeFixtureDom();
    const stopResume = initTrailPostHomePlace(resumeSlot, { storage });
    const continueLink = resumeSlot.querySelector<HTMLAnchorElement>('[data-tp-continue-action]')!;
    expect(continueLink).not.toBeNull();
    expect(continueLink.getAttribute('href')).toBe(
      '/a1-v1/sounds-letters-and-hello/?tp-resume=1#tp-ex-activities-1',
    );
    expect(resumeSlot.textContent).toContain('Звуки, літери і привіт');
    expect(resumeSlot.textContent).toContain('Sounds, Letters, and Hello');

    // Clear on home asks once, removes only lu-trail:v1:a1-v1, keeps unrelated keys, returns Start to primary.
    resumeSlot.querySelector<HTMLButtonElement>('[data-tp-place-action="clear-open"]')!.click();
    resumeSlot.querySelector<HTMLButtonElement>('[data-tp-place-action="clear-confirm"]')!.click();
    expect(storage.data.has(TRAIL_POST_A1_STORAGE_KEY)).toBe(false);
    expect(storage.data.get('lu-theme')).toBe('light');
    expect(storage.data.get('lu-lexicon-srs')).toBe('{"keep":true}');
    expect(resumeSlot.querySelector('[data-tp-continue-action]')).toBeNull();
    expect(
      document.querySelector('[data-tp-start-action]')!.classList.contains('tp-button-primary'),
    ).toBe(true);
    stopResume();

    // 3. Saved lesson no longer exists in A1 -> stays on home with Start and says so.
    savePlacePosition(storage, {
      lesson: 'retired-lesson-slug',
      tab: 'lesson',
      anchor: null,
    });
    const missingSlot = buildHomeFixtureDom();
    cleanups.push(initTrailPostHomePlace(missingSlot, { storage }));
    expect(missingSlot.querySelector('[data-tp-continue-action]')).toBeNull();
    expect(missingSlot.textContent).toContain(TRAIL_POST_STRINGS.savedPlaceMissing.uk);
  });

  test('clearing on home must not silently resume saving or leave Continue pointing at deleted data', () => {
    const storage = new MemoryStorage();
    const position = { lesson: 'sounds-letters-and-hello', tab: 'activities', anchor: 'exercise:activities:1' };
    savePlacePosition(storage, position);
    const slot = buildHomeFixtureDom();
    cleanups.push(initTrailPostHomePlace(slot, { storage }));
    const click = (action: string) => slot.querySelector<HTMLButtonElement>(`[data-tp-place-action="${action}"]`)!.click();
    click('stop');
    click('clear-open');
    click('clear-confirm');
    expect(slot.querySelector('[data-tp-continue-action]')).toBeNull();
    expect(document.activeElement).toBe(document.querySelector('[data-tp-start-action]'));
    expect(savePlacePosition(storage, position)).toEqual({ ok: false, reason: 'disabled' });
    click('resume-saving');
    expect(savePlacePosition(storage, position).ok).toBe(true);
  });

  test('home stays functional on refused storage and damaged records and syncs on cross-tab storage clear (defect class: home_broken_on_storage_error_or_stale_tab)', () => {
    const blocked = new MemoryStorage();
    blocked.readThrows = new DOMException('Denied', 'SecurityError');
    const slotBlocked = buildHomeFixtureDom();
    const stopBlocked = initTrailPostHomePlace(slotBlocked, { storage: blocked });
    expect(slotBlocked.querySelector('[data-tp-continue-action]')).toBeNull();
    expect(slotBlocked.textContent).toContain(TRAIL_POST_STRINGS.noSave.uk);
    stopBlocked();

    const liveStorage = new MemoryStorage();
    savePlacePosition(liveStorage, {
      lesson: 'my-world',
      tab: 'vocabulary',
      anchor: null,
    });
    const slotLive = buildHomeFixtureDom();
    cleanups.push(initTrailPostHomePlace(slotLive, { storage: liveStorage }));
    expect(slotLive.querySelector('[data-tp-continue-action]')).not.toBeNull();

    // Cross-tab clear removes Continue immediately on home.
    liveStorage.data.delete(TRAIL_POST_A1_STORAGE_KEY);
    window.dispatchEvent(
      new StorageEvent('storage', {
        key: TRAIL_POST_A1_STORAGE_KEY,
        newValue: null,
      }),
    );
    expect(slotLive.querySelector('[data-tp-continue-action]')).toBeNull();
    expect(slotLive.childElementCount).toBe(0);
  });

  test('place modules source all visible interface texts from strings.ts with zero hardcoded Cyrillic literals (defect class: hardcoded_ui_strings_bypass_strings_table)', () => {
    const placeDir = resolve(__dirname, '../../src/trail-post/place');
    for (const file of ['store.ts', 'lesson-place.ts', 'home-place.ts']) {
      const src = readFileSync(resolve(placeDir, file), 'utf8');
      expect(src, `${file} must not hardcode Ukrainian text outside strings.ts`).not.toMatch(/[\u0400-\u04FF]/);
    }
  });
});
