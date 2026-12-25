/**
 * Browser-local place store for the Trail Post A1 private preview.
 *
 * Stores at most one compact record under `lu-trail:v1:a1-v1` containing only:
 * - schema version (`1`)
 * - course (`"a1-v1"`)
 * - whether saving is enabled (`boolean`)
 * - lesson slug, tab slug, optional build-stable heading/exercise/vocab anchor
 * - UTC timestamp (`updatedAt`)
 *
 * Never stores answers, typed text, scores, link history, or anything outside
 * this single key. Never reads, modifies, or deletes any other storage key.
 */

export const TRAIL_POST_PLACE_VERSION = 1 as const;
export const TRAIL_POST_A1_COURSE = 'a1-v1' as const;
export const TRAIL_POST_A1_STORAGE_KEY = 'lu-trail:v1:a1-v1' as const;
export const TRAIL_POST_RESUME_PARAM = 'tp-resume' as const;

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export interface TrailPostPlacePosition {
  readonly lesson: string;
  readonly tab: string;
  readonly anchor: string | null;
}

export interface TrailPostPlaceRecord {
  readonly version: typeof TRAIL_POST_PLACE_VERSION;
  readonly course: typeof TRAIL_POST_A1_COURSE;
  readonly enabled: boolean;
  readonly lesson: string | null;
  readonly tab: string | null;
  readonly anchor: string | null;
  readonly updatedAt: string;
}

export type PlaceReadResult =
  | { readonly status: 'empty'; readonly record: null }
  | { readonly status: 'ok'; readonly record: TrailPostPlaceRecord }
  | { readonly status: 'corrupt'; readonly record: null; readonly reason: string }
  | { readonly status: 'unavailable'; readonly record: null; readonly reason: string };

export type PlaceWriteResult =
  | { readonly ok: true; readonly record: TrailPostPlaceRecord }
  | {
      readonly ok: false;
      readonly reason: 'invalid' | 'disabled' | 'cleared' | 'corrupt' | 'unavailable';
      readonly detail?: string;
    };

export type PlaceClearResult =
  | { readonly ok: true }
  | { readonly ok: false; readonly reason: 'unavailable'; readonly detail: string };

const LESSON_SLUG_RE = /^[a-z0-9][a-z0-9-]{0,120}$/;
const TAB_SLUG_RE = /^[a-z0-9][a-z0-9-]{0,60}$/;
const ANCHOR_PREFIX_RE = /^(?:heading|exercise|vocab):/;
const UNSAFE_ANCHOR_CHARS_RE = /[\u0000-\u001f\u007f\s<>'"`]/;

const ALLOWED_RECORD_KEYS: ReadonlySet<string> = new Set([
  'version',
  'course',
  'enabled',
  'lesson',
  'tab',
  'anchor',
  'updatedAt',
]);

export function isValidLessonSlug(value: unknown): value is string {
  return typeof value === 'string' && LESSON_SLUG_RE.test(value);
}

export function isValidTabSlug(value: unknown): value is string {
  return typeof value === 'string' && TAB_SLUG_RE.test(value);
}

export function isValidAnchor(value: unknown): value is string {
  if (typeof value !== 'string') return false;
  if (value.length < 3 || value.length > 200) return false;
  if (!ANCHOR_PREFIX_RE.test(value)) return false;
  if (UNSAFE_ANCHOR_CHARS_RE.test(value)) return false;
  const suffix = value.slice(value.indexOf(':') + 1);
  return suffix.length > 0;
}

export function extractA1LessonSlug(pathname: string): string | null {
  const clean = pathname.split(/[?#]/)[0].trim();
  const match = clean.match(/^\/a1-v1\/([a-z0-9][a-z0-9-]{0,120})\/?$/);
  if (!match) return null;
  return match[1];
}

/**
 * Safely obtain `window.localStorage` without throwing when browser storage is blocked.
 */
export function resolveBrowserStorage(win?: Window | null): StorageLike | null {
  if (!win) return null;
  try {
    const storage = win.localStorage;
    if (
      !storage ||
      typeof storage.getItem !== 'function' ||
      typeof storage.setItem !== 'function' ||
      typeof storage.removeItem !== 'function'
    ) {
      return null;
    }
    return storage;
  } catch {
    return null;
  }
}

/**
 * Strictly parse and validate a raw JSON string stored under `lu-trail:v1:a1-v1`.
 * Fails closed (`status: 'corrupt'`) on any malformed JSON, unknown field, wrong
 * version/course, invalid timestamp, or inconsistent position fields.
 */
export function parsePlaceRecord(raw: string): PlaceReadResult {
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch (error) {
    return {
      status: 'corrupt',
      record: null,
      reason: `invalid_json: ${error instanceof Error ? error.message : String(error)}`,
    };
  }

  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    return { status: 'corrupt', record: null, reason: 'not_an_object' };
  }

  const obj = parsed as Record<string, unknown>;
  const keys = Object.keys(obj);
  for (const key of keys) {
    if (!ALLOWED_RECORD_KEYS.has(key)) {
      return { status: 'corrupt', record: null, reason: `unexpected_field:${key}` };
    }
  }

  if (obj.version !== TRAIL_POST_PLACE_VERSION) {
    return { status: 'corrupt', record: null, reason: 'unsupported_version' };
  }
  if (obj.course !== TRAIL_POST_A1_COURSE) {
    return { status: 'corrupt', record: null, reason: 'wrong_course' };
  }
  if (typeof obj.enabled !== 'boolean') {
    return { status: 'corrupt', record: null, reason: 'invalid_enabled' };
  }
  if (typeof obj.updatedAt !== 'string' || Number.isNaN(Date.parse(obj.updatedAt))) {
    return { status: 'corrupt', record: null, reason: 'invalid_updated_at' };
  }

  const lesson = obj.lesson === undefined ? null : obj.lesson;
  const tab = obj.tab === undefined ? null : obj.tab;
  const anchor = obj.anchor === undefined ? null : obj.anchor;

  if (lesson === null) {
    if (tab !== null || anchor !== null) {
      return { status: 'corrupt', record: null, reason: 'orphan_tab_or_anchor' };
    }
    return {
      status: 'ok',
      record: {
        version: TRAIL_POST_PLACE_VERSION,
        course: TRAIL_POST_A1_COURSE,
        enabled: obj.enabled,
        lesson: null,
        tab: null,
        anchor: null,
        updatedAt: obj.updatedAt,
      },
    };
  }

  if (!isValidLessonSlug(lesson)) {
    return { status: 'corrupt', record: null, reason: 'invalid_lesson' };
  }
  if (!isValidTabSlug(tab)) {
    return { status: 'corrupt', record: null, reason: 'invalid_tab' };
  }
  if (anchor !== null && !isValidAnchor(anchor)) {
    return { status: 'corrupt', record: null, reason: 'invalid_anchor' };
  }

  return {
    status: 'ok',
    record: {
      version: TRAIL_POST_PLACE_VERSION,
      course: TRAIL_POST_A1_COURSE,
      enabled: obj.enabled,
      lesson,
      tab,
      anchor,
      updatedAt: obj.updatedAt,
    },
  };
}

/**
 * Read the A1 place record without writing or mutating storage.
 */
export function readPlaceRecord(storage: StorageLike | null): PlaceReadResult {
  if (!storage) {
    return { status: 'unavailable', record: null, reason: 'storage_missing' };
  }
  let raw: string | null;
  try {
    raw = storage.getItem(TRAIL_POST_A1_STORAGE_KEY);
  } catch (error) {
    return {
      status: 'unavailable',
      record: null,
      reason: error instanceof Error ? error.message : String(error),
    };
  }
  if (raw === null) {
    return { status: 'empty', record: null };
  }
  return parsePlaceRecord(raw);
}

/**
 * Save a deliberate learner place after re-reading storage to honor off-state,
 * cross-tab clear, and corrupt-record isolation.
 */
export function savePlacePosition(
  storage: StorageLike | null,
  position: TrailPostPlacePosition,
  options: {
    readonly now?: () => Date;
    readonly hadKnownRecord?: boolean;
    readonly forceEnable?: boolean;
  } = {},
): PlaceWriteResult {
  if (!isValidLessonSlug(position.lesson) || !isValidTabSlug(position.tab)) {
    return { ok: false, reason: 'invalid', detail: 'invalid_lesson_or_tab' };
  }
  if (position.anchor !== null && !isValidAnchor(position.anchor)) {
    return { ok: false, reason: 'invalid', detail: 'invalid_anchor' };
  }
  if (!storage) {
    return { ok: false, reason: 'unavailable', detail: 'storage_missing' };
  }

  const current = readPlaceRecord(storage);
  if (current.status === 'unavailable') {
    return { ok: false, reason: 'unavailable', detail: current.reason };
  }
  if (current.status === 'corrupt' && !options.forceEnable) {
    return { ok: false, reason: 'corrupt', detail: current.reason };
  }
  if (current.status === 'empty' && options.hadKnownRecord && !options.forceEnable) {
    return { ok: false, reason: 'cleared' };
  }
  if (current.status === 'ok' && !current.record.enabled && !options.forceEnable) {
    return { ok: false, reason: 'disabled' };
  }

  const now = options.now ?? (() => new Date());
  const next: TrailPostPlaceRecord = {
    version: TRAIL_POST_PLACE_VERSION,
    course: TRAIL_POST_A1_COURSE,
    enabled: true,
    lesson: position.lesson,
    tab: position.tab,
    anchor: position.anchor,
    updatedAt: now().toISOString(),
  };

  try {
    storage.setItem(TRAIL_POST_A1_STORAGE_KEY, JSON.stringify(next));
  } catch (error) {
    return {
      ok: false,
      reason: 'unavailable',
      detail: error instanceof Error ? error.message : String(error),
    };
  }

  return { ok: true, record: next };
}

/**
 * Explicitly switch saving off or on.
 * - Switching off writes `enabled: false` (preserving any existing valid place
 *   only until cleared) and stops all automatic saves immediately.
 * - Switching back on sets `enabled: true` even if there is no position yet.
 */
export function setPlaceSavingEnabled(
  storage: StorageLike | null,
  enabled: boolean,
  options: { readonly now?: () => Date } = {},
): PlaceWriteResult {
  if (!storage) {
    return { ok: false, reason: 'unavailable', detail: 'storage_missing' };
  }

  const current = readPlaceRecord(storage);
  if (current.status === 'unavailable') {
    return { ok: false, reason: 'unavailable', detail: current.reason };
  }

  const now = options.now ?? (() => new Date());
  const existingPos =
    current.status === 'ok' && current.record.lesson !== null
      ? {
          lesson: current.record.lesson,
          tab: current.record.tab,
          anchor: current.record.anchor,
        }
      : { lesson: null, tab: null, anchor: null };

  const next: TrailPostPlaceRecord = {
    version: TRAIL_POST_PLACE_VERSION,
    course: TRAIL_POST_A1_COURSE,
    enabled,
    lesson: existingPos.lesson,
    tab: existingPos.tab,
    anchor: existingPos.anchor,
    updatedAt: now().toISOString(),
  };

  try {
    storage.setItem(TRAIL_POST_A1_STORAGE_KEY, JSON.stringify(next));
  } catch (error) {
    return {
      ok: false,
      reason: 'unavailable',
      detail: error instanceof Error ? error.message : String(error),
    };
  }

  return { ok: true, record: next };
}

/**
 * Forget the position, preserving an explicit opt-out in the same v1 key.
 */
export function clearPlaceRecord(storage: StorageLike | null): PlaceClearResult {
  if (!storage) {
    return { ok: false, reason: 'unavailable', detail: 'storage_missing' };
  }
  const current = readPlaceRecord(storage);
  if (current.status === 'unavailable') {
    return { ok: false, reason: 'unavailable', detail: current.reason };
  }
  try {
    if (current.status === 'ok' && !current.record.enabled) {
      const preference = { ...current.record, lesson: null, tab: null, anchor: null };
      storage.setItem(TRAIL_POST_A1_STORAGE_KEY, JSON.stringify(preference));
    } else {
      storage.removeItem(TRAIL_POST_A1_STORAGE_KEY);
    }
    return { ok: true };
  } catch (error) {
    return {
      ok: false,
      reason: 'unavailable',
      detail: error instanceof Error ? error.message : String(error),
    };
  }
}

/**
 * Convert a build-stable `data-tp-anchor` string into the matching DOM id fragment
 * used by `Tabs.astro` so the pre-hydration boot script opens the target tab
 * immediately on Continue.
 */
export function anchorToHashFragment(anchor: string | null, tab: string): string {
  if (!anchor) return tab;
  if (anchor.startsWith('heading:')) {
    return anchor.slice('heading:'.length);
  }
  const exMatch = anchor.match(/^exercise:([^:]+):(\d+)$/);
  if (exMatch) {
    return `tp-ex-${exMatch[1]}-${exMatch[2]}`;
  }
  const vocabMatch = anchor.match(/^vocab:([^:]+):(\d+)$/);
  if (vocabMatch) {
    return `tp-vocab-${vocabMatch[1]}-${vocabMatch[2]}`;
  }
  return anchor;
}

/**
 * Build the explicit Continue link href from a valid record.
 * Normal lesson links never carry `?tp-resume=1`, so only Continue triggers
 * resume restoration and missing-place feedback.
 */
export function buildContinueHref(record: TrailPostPlaceRecord): string | null {
  if (!record.lesson || !record.tab) return null;
  const fragment = anchorToHashFragment(record.anchor, record.tab);
  return `/a1-v1/${record.lesson}/?${TRAIL_POST_RESUME_PARAM}=1#${encodeURIComponent(fragment)}`;
}
