/**
 * Shared single-player audio engine for whole files and bounded podcast clips.
 *
 * One lazily created `<audio>` element serves the entire page:
 * - Nothing loads before the first user press (AC-03).
 * - Starting any clip stops whatever was playing before.
 * - Bounded clips (`start`, `end`) stop via a hybrid `setTimeout` + `requestAnimationFrame`
 *   + `timeupdate` monitor (typical precision <= 20ms, avoiding ~250ms `timeupdate` overrun).
 * - Invalid URLs or malformed bounds fail closed without starting playback.
 */

export const LOCAL_AUDIO_RE =
  /^\/(?:[A-Za-z0-9_.-]+\/)*[A-Za-z0-9_.-]+\.(?:mp3|ogg|oga|opus|wav|m4a)$/i;
export const UNSAFE_URL_CHARS_RE = /[\s\\\x00-\x1f\x7f]/;

/** Stop within half a 60 Hz frame of `end` so the next word does not bleed in. */
export const STOP_EARLY_EPSILON_S = 0.008;
/** Switch from coarse timeout to per-frame checks when <= 120 ms remain. */
const RAF_APPROACH_WINDOW_MS = 120;
/** Wake coarse timeout 60 ms ahead of `end` to enter the fine approach window. */
const TIMER_WAKE_LEAD_MS = 60;
/** Tolerance for confirming an initial seek landed at `start`. */
const SEEK_TOLERANCE_S = 0.25;

export interface ClipBounds {
  start: number;
  end: number;
}

export interface ClipSource {
  programme: string;
  episode: string;
  url: string;
}

export interface ClipPlaybackRequest {
  url: string;
  start?: number;
  end?: number;
}

export type ClipPlaybackState = 'idle' | 'playing' | 'error';

export type ClipPlaybackErrorCode =
  | 'invalid_url'
  | 'invalid_bounds'
  | 'playback_failed'
  | 'media_error';

export type ClipBoundsValidation =
  | { ok: true; bounds: ClipBounds | null }
  | {
      ok: false;
      reason: 'both_bounds_required' | 'non_finite_bounds' | 'negative_start' | 'end_not_after_start';
    };

export interface ClipPlaybackCallbacks {
  onStateChange: (state: ClipPlaybackState, error?: ClipPlaybackErrorCode) => void;
  onEnded?: () => void;
}

export type ClipPlayResult =
  | { ok: true; token: number }
  | { ok: false; code: 'invalid_url' | 'invalid_bounds'; reason: string };

/** Minimal structural contract for HTMLAudioElement and unit-test stand-ins. */
export interface ClipMediaElement {
  src: string;
  preload: string;
  currentTime: number;
  readonly paused: boolean;
  readonly seeking: boolean;
  readonly readyState: number;
  playbackRate: number;
  getAttribute(name: string): string | null;
  play(): Promise<void> | void;
  pause(): void;
  addEventListener(type: string, listener: EventListener): void;
  removeEventListener(type: string, listener: EventListener): void;
}

export interface ClipPlaybackControllerOptions {
  createMediaElement?: () => ClipMediaElement;
  setTimer?: (callback: () => void, ms: number) => ReturnType<typeof setTimeout>;
  clearTimer?: (id: ReturnType<typeof setTimeout>) => void;
  requestFrame?: (callback: () => void) => number;
  cancelFrame?: (id: number) => void;
}

export interface ClipPlaybackController {
  play(request: ClipPlaybackRequest, callbacks: ClipPlaybackCallbacks): ClipPlayResult;
  pause(token?: number): void;
  resume(token: number): boolean;
  stop(token?: number): void;
  getActiveToken(): number | null;
  getAudioElement(): ClipMediaElement | null;
  dispose(): void;
}

export function stripUrlFragment(url: string): string {
  const hashIndex = url.indexOf('#');
  return hashIndex >= 0 ? url.slice(0, hashIndex) : url;
}

export function isPlayableAudioUrl(url: string | undefined): url is string {
  if (typeof url !== 'string' || !url || UNSAFE_URL_CHARS_RE.test(url)) return false;
  const base = stripUrlFragment(url);
  if (!base) return false;
  if (LOCAL_AUDIO_RE.test(base)) {
    return !base.split('/').some((segment) => segment === '.' || segment === '..');
  }
  try {
    const parsed = new URL(base);
    return (
      parsed.protocol === 'https:' &&
      Boolean(parsed.hostname) &&
      !parsed.username &&
      !parsed.password
    );
  } catch {
    return false;
  }
}

export function isSafeExternalUrl(url: string | undefined): url is string {
  if (typeof url !== 'string' || !url || UNSAFE_URL_CHARS_RE.test(url)) return false;
  try {
    const parsed = new URL(url);
    return (
      parsed.protocol === 'https:' &&
      Boolean(parsed.hostname) &&
      !parsed.username &&
      !parsed.password
    );
  } catch {
    return false;
  }
}

export function validateClipBounds(
  start: number | undefined,
  end: number | undefined,
): ClipBoundsValidation {
  if (start === undefined && end === undefined) {
    return { ok: true, bounds: null };
  }
  if (start === undefined || end === undefined) {
    return { ok: false, reason: 'both_bounds_required' };
  }
  if (!Number.isFinite(start) || !Number.isFinite(end)) {
    return { ok: false, reason: 'non_finite_bounds' };
  }
  if (start < 0) {
    return { ok: false, reason: 'negative_start' };
  }
  if (end <= start) {
    return { ok: false, reason: 'end_not_after_start' };
  }
  return { ok: true, bounds: { start, end } };
}

export function formatMediaTimeParam(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '0';
  return Number(seconds.toFixed(2)).toString();
}

export function buildMediaFragmentUrl(
  url: string,
  start?: number,
  end?: number,
): string {
  const base = stripUrlFragment(url);
  if (start === undefined && end === undefined) return base;
  const check = validateClipBounds(start, end);
  if (check.ok && check.bounds) {
    return `${base}#t=${formatMediaTimeParam(check.bounds.start)},${formatMediaTimeParam(check.bounds.end)}`;
  }
  if (start !== undefined && Number.isFinite(start) && start >= 0 && end === undefined) {
    return `${base}#t=${formatMediaTimeParam(start)}`;
  }
  return base;
}

export function formatClipTimestamp(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '0:00.00';
  const totalHundredths = Math.round(seconds * 100);
  const mins = Math.floor(totalHundredths / 6000);
  const remHundredths = totalHundredths % 6000;
  const secs = Math.floor(remHundredths / 100);
  const hundredths = remHundredths % 100;
  return `${mins}:${String(secs).padStart(2, '0')}.${String(hundredths).padStart(2, '0')}`;
}

export function deriveProgrammeName(episode: string): string {
  const trimmed = episode.trim();
  if (trimmed.startsWith('ULP ')) return 'Ukrainian Lessons Podcast';
  if (trimmed.startsWith('FMU ')) return '5 Minute Ukrainian';
  return '';
}

interface ActiveSession {
  token: number;
  baseUrl: string;
  bounds: ClipBounds | null;
  callbacks: ClipPlaybackCallbacks;
  awaitingInitialSeek: boolean;
  reseekAttempts: number;
  paused: boolean;
}

function createDefaultAudioElement(): ClipMediaElement {
  const audio = document.createElement('audio');
  audio.preload = 'none';
  audio.hidden = true;
  audio.setAttribute('data-lu-clip-player', '');
  if (document.body) {
    document.body.appendChild(audio);
  }
  return audio;
}

export function createClipPlaybackController(
  options: ClipPlaybackControllerOptions = {},
): ClipPlaybackController {
  const createElement = options.createMediaElement ?? createDefaultAudioElement;
  const setTimer = options.setTimer ?? ((cb, ms) => globalThis.setTimeout(cb, ms));
  const clearTimer = options.clearTimer ?? ((id) => globalThis.clearTimeout(id));
  const requestFrame =
    options.requestFrame ??
    (typeof globalThis.requestAnimationFrame === 'function'
      ? (cb: () => void) => globalThis.requestAnimationFrame(() => cb())
      : undefined);
  const cancelFrame =
    options.cancelFrame ??
    (typeof globalThis.cancelAnimationFrame === 'function'
      ? (id: number) => globalThis.cancelAnimationFrame(id)
      : undefined);

  let audio: ClipMediaElement | null = null;
  let loadedBaseUrl: string | null = null;
  let nextToken = 0;
  let active: ActiveSession | null = null;
  let stopTimerId: ReturnType<typeof setTimeout> | null = null;
  let rafId: number | null = null;
  let internalPause = false;

  const clearMonitors = () => {
    if (stopTimerId !== null) {
      clearTimer(stopTimerId);
      stopTimerId = null;
    }
    if (rafId !== null && cancelFrame) {
      cancelFrame(rafId);
      rafId = null;
    }
  };

  const pauseMediaSilently = () => {
    if (!audio) return;
    internalPause = true;
    try {
      audio.pause();
    } finally {
      internalPause = false;
    }
  };

  const trySeek = (targetTime: number) => {
    if (!audio) return;
    try {
      audio.currentTime = targetTime;
    } catch {
      // Ignore currentTime assignment before media metadata is available.
    }
  };

  const finishClip = (session: ActiveSession) => {
    if (active !== session) return;
    clearMonitors();
    pauseMediaSilently();
    active = null;
    session.callbacks.onStateChange('idle');
    session.callbacks.onEnded?.();
  };

  const failSession = (session: ActiveSession, code: ClipPlaybackErrorCode) => {
    if (active !== session) return;
    clearMonitors();
    pauseMediaSilently();
    active = null;
    session.callbacks.onStateChange('error', code);
  };

  const checkStopNow = (session: ActiveSession): boolean => {
    if (active !== session || !audio || !session.bounds || session.awaitingInitialSeek) {
      return false;
    }
    if (session.bounds.end - audio.currentTime <= STOP_EARLY_EPSILON_S) {
      finishClip(session);
      return true;
    }
    return false;
  };

  const scheduleStopMonitor = (session: ActiveSession) => {
    clearMonitors();
    if (
      active !== session ||
      !audio ||
      !session.bounds ||
      session.paused ||
      session.awaitingInitialSeek
    ) {
      return;
    }
    if (checkStopNow(session)) return;

    const rate =
      Number.isFinite(audio.playbackRate) && audio.playbackRate > 0 ? audio.playbackRate : 1;
    const remainingMs = ((session.bounds.end - audio.currentTime) / rate) * 1000;

    if (remainingMs <= RAF_APPROACH_WINDOW_MS) {
      stopTimerId = setTimer(() => {
        stopTimerId = null;
        if (active !== session) return;
        if (!checkStopNow(session)) {
          scheduleStopMonitor(session);
        }
      }, Math.max(1, Math.ceil(remainingMs)));

      if (requestFrame) {
        const tick = () => {
          rafId = null;
          if (active !== session || !audio || session.paused) return;
          if (checkStopNow(session)) return;
          const nowRemainingMs =
            ((session.bounds!.end - audio.currentTime) / rate) * 1000;
          if (nowRemainingMs <= RAF_APPROACH_WINDOW_MS) {
            rafId = requestFrame(tick);
          } else {
            scheduleStopMonitor(session);
          }
        };
        rafId = requestFrame(tick);
      }
      return;
    }

    const wakeMs = Math.max(10, Math.floor(remainingMs - TIMER_WAKE_LEAD_MS));
    stopTimerId = setTimer(() => {
      stopTimerId = null;
      if (active !== session) return;
      if (!checkStopNow(session)) {
        scheduleStopMonitor(session);
      }
    }, wakeMs);
  };

  const settleInitialSeekIfReady = (session: ActiveSession, allowReseek: boolean) => {
    if (active !== session || !audio || !session.bounds || !session.awaitingInitialSeek) return;
    if (audio.readyState < 1) return;

    const { start, end } = session.bounds;
    const pos = audio.currentTime;
    const inClipWindow = pos >= start - SEEK_TOLERANCE_S && pos < end;

    if (!inClipWindow && allowReseek && session.reseekAttempts < 2) {
      session.reseekAttempts += 1;
      trySeek(start);
      if (audio.seeking) return;
      if (audio.currentTime >= start - SEEK_TOLERANCE_S && audio.currentTime < end) {
        session.awaitingInitialSeek = false;
        scheduleStopMonitor(session);
      }
      return;
    }

    if (!audio.seeking && inClipWindow) {
      session.awaitingInitialSeek = false;
      scheduleStopMonitor(session);
    }
  };

  const handleLoadedMetadata = () => {
    if (!active) return;
    settleInitialSeekIfReady(active, true);
  };

  const handleSeeked = () => {
    if (!active) return;
    if (active.awaitingInitialSeek) {
      settleInitialSeekIfReady(active, false);
    } else {
      scheduleStopMonitor(active);
    }
  };

  const handlePlaying = () => {
    if (!active) return;
    active.paused = false;
    if (active.awaitingInitialSeek) {
      settleInitialSeekIfReady(active, true);
    } else {
      scheduleStopMonitor(active);
    }
  };

  const handlePlay = () => {
    if (!active) return;
    if (active.paused) {
      active.paused = false;
      active.callbacks.onStateChange('playing');
      scheduleStopMonitor(active);
    }
  };

  const handleTimeUpdate = () => {
    if (!active || !audio) return;
    if (active.awaitingInitialSeek) {
      settleInitialSeekIfReady(active, false);
      return;
    }
    if (!checkStopNow(active)) {
      scheduleStopMonitor(active);
    }
  };

  const handleWaiting = () => {
    clearMonitors();
  };

  const handleRateChange = () => {
    if (!active) return;
    scheduleStopMonitor(active);
  };

  const handlePause = () => {
    if (internalPause || !active || !audio) return;
    clearMonitors();
    const session = active;
    if (
      session.bounds &&
      !session.awaitingInitialSeek &&
      audio.currentTime >= session.bounds.end - SEEK_TOLERANCE_S
    ) {
      finishClip(session);
      return;
    }
    session.paused = true;
    session.callbacks.onStateChange('idle');
  };

  const handleEnded = () => {
    if (!active) return;
    finishClip(active);
  };

  const handleError = () => {
    if (!active) return;
    failSession(active, 'media_error');
  };

  const ensureAudio = (): ClipMediaElement => {
    if (audio) return audio;
    const el = createElement();
    el.addEventListener('loadedmetadata', handleLoadedMetadata);
    el.addEventListener('seeked', handleSeeked);
    el.addEventListener('playing', handlePlaying);
    el.addEventListener('play', handlePlay);
    el.addEventListener('timeupdate', handleTimeUpdate);
    el.addEventListener('waiting', handleWaiting);
    el.addEventListener('stalled', handleWaiting);
    el.addEventListener('ratechange', handleRateChange);
    el.addEventListener('pause', handlePause);
    el.addEventListener('ended', handleEnded);
    el.addEventListener('error', handleError);
    audio = el;
    return el;
  };

  const stop = (token?: number) => {
    if (!active) return;
    if (token !== undefined && active.token !== token) return;
    const prev = active;
    clearMonitors();
    pauseMediaSilently();
    if (audio) {
      trySeek(prev.bounds ? prev.bounds.start : 0);
    }
    active = null;
    prev.callbacks.onStateChange('idle');
  };

  const pause = (token?: number) => {
    if (!active) return;
    if (token !== undefined && active.token !== token) return;
    if (active.paused) return;
    clearMonitors();
    pauseMediaSilently();
    active.paused = true;
    active.callbacks.onStateChange('idle');
  };

  const resume = (token: number): boolean => {
    if (!active || active.token !== token || !audio) return false;
    const session = active;
    if (!session.paused) return true;
    session.paused = false;
    session.callbacks.onStateChange('playing');

    let playResult: Promise<void> | void;
    try {
      playResult = audio.play();
    } catch {
      failSession(session, 'playback_failed');
      return false;
    }

    if (playResult && typeof playResult.catch === 'function') {
      playResult.catch(() => {
        if (active === session) {
          failSession(session, 'playback_failed');
        }
      });
    }
    scheduleStopMonitor(session);
    return true;
  };

  const play = (
    request: ClipPlaybackRequest,
    callbacks: ClipPlaybackCallbacks,
  ): ClipPlayResult => {
    if (!isPlayableAudioUrl(request.url)) {
      callbacks.onStateChange('error', 'invalid_url');
      return { ok: false, code: 'invalid_url', reason: 'Audio URL is missing or unsafe.' };
    }
    const boundsCheck = validateClipBounds(request.start, request.end);
    if (!boundsCheck.ok) {
      callbacks.onStateChange('error', 'invalid_bounds');
      return { ok: false, code: 'invalid_bounds', reason: boundsCheck.reason };
    }

    // Stop any previous clip across the whole page before starting the new one.
    if (active) {
      stop();
    }

    const baseUrl = stripUrlFragment(request.url);
    const bounds = boundsCheck.bounds;
    const token = ++nextToken;
    const session: ActiveSession = {
      token,
      baseUrl,
      bounds,
      callbacks,
      awaitingInitialSeek: false,
      reseekAttempts: 0,
      paused: false,
    };
    active = session;
    callbacks.onStateChange('playing');

    const el = ensureAudio();
    const sameLoadedSource = loadedBaseUrl === baseUrl && el.readyState >= 1;

    if (bounds) {
      if (sameLoadedSource) {
        trySeek(bounds.start);
        session.awaitingInitialSeek =
          el.seeking ||
          el.currentTime < bounds.start - SEEK_TOLERANCE_S ||
          el.currentTime >= bounds.end;
      } else {
        // Use a start-only media fragment so the browser range-fetches from `start`
        // (no 0:00 intro bleed) without leaving a stale fragment end on later clips
        // from the same episode.
        el.src = `${baseUrl}#t=${formatMediaTimeParam(bounds.start)}`;
        loadedBaseUrl = baseUrl;
        session.awaitingInitialSeek = true;
        if (el.readyState >= 1) {
          trySeek(bounds.start);
          if (!el.seeking && Math.abs(el.currentTime - bounds.start) <= SEEK_TOLERANCE_S) {
            session.awaitingInitialSeek = false;
          }
        }
      }
    } else {
      if (loadedBaseUrl !== baseUrl || el.getAttribute('src') !== baseUrl) {
        el.src = baseUrl;
        loadedBaseUrl = baseUrl;
      }
      trySeek(0);
    }

    let playResult: Promise<void> | void;
    try {
      playResult = el.play();
    } catch {
      failSession(session, 'playback_failed');
      return { ok: true, token };
    }

    if (playResult && typeof playResult.catch === 'function') {
      playResult.catch(() => {
        if (active === session) {
          failSession(session, 'playback_failed');
        }
      });
    }

    if (bounds && !session.awaitingInitialSeek && !el.paused) {
      scheduleStopMonitor(session);
    }

    return { ok: true, token };
  };

  const dispose = () => {
    stop();
    if (!audio) return;
    audio.removeEventListener('loadedmetadata', handleLoadedMetadata);
    audio.removeEventListener('seeked', handleSeeked);
    audio.removeEventListener('playing', handlePlaying);
    audio.removeEventListener('play', handlePlay);
    audio.removeEventListener('timeupdate', handleTimeUpdate);
    audio.removeEventListener('waiting', handleWaiting);
    audio.removeEventListener('stalled', handleWaiting);
    audio.removeEventListener('ratechange', handleRateChange);
    audio.removeEventListener('pause', handlePause);
    audio.removeEventListener('ended', handleEnded);
    audio.removeEventListener('error', handleError);
    if (typeof HTMLElement !== 'undefined' && audio instanceof HTMLElement && audio.parentNode) {
      audio.parentNode.removeChild(audio);
    }
    audio = null;
    loadedBaseUrl = null;
  };

  return {
    play,
    pause,
    resume,
    stop,
    getActiveToken: () => active?.token ?? null,
    getAudioElement: () => audio,
    dispose,
  };
}

let pageClipPlayer: ClipPlaybackController | null = null;

export function getPageClipPlayer(): ClipPlaybackController {
  if (!pageClipPlayer) {
    pageClipPlayer = createClipPlaybackController();
  }
  return pageClipPlayer;
}

export function resetPageClipPlayerForTest(replacement?: ClipPlaybackController): void {
  if (pageClipPlayer) {
    pageClipPlayer.dispose();
  }
  pageClipPlayer = replacement ?? null;
}
