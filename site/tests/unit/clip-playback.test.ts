import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import {
  buildMediaFragmentUrl,
  createClipPlaybackController,
  deriveProgrammeName,
  formatClipTimestamp,
  isPlayableAudioUrl,
  isSafeExternalUrl,
  STOP_EARLY_EPSILON_S,
  validateClipBounds,
  type ClipMediaElement,
} from '@site/src/lib/audio/clip-playback';

class FakeMediaElement implements ClipMediaElement {
  private _src = '';
  preload = 'none';
  currentTime = 0;
  paused = true;
  ended = false;
  seeking = false;
  readyState = 0;
  error: Pick<MediaError, 'code'> | null = null;
  playbackRate = 1;
  playCalls = 0;
  pauseCalls = 0;
  srcAssignments: string[] = [];
  nextPlayRejection: Error | null = null;

  private listeners = new Map<string, Set<EventListener>>();

  get src(): string {
    return this._src;
  }

  set src(value: string) {
    this._src = value;
    this.srcAssignments.push(value);
    this.error = null;
    this.readyState = 0;
    this.currentTime = 0;
  }

  getAttribute(name: string): string | null {
    if (name === 'src') return this._src || null;
    return null;
  }

  play(): Promise<void> {
    this.playCalls += 1;
    if (this.error) return Promise.reject(this.error);
    if (this.nextPlayRejection) {
      const err = this.nextPlayRejection;
      this.nextPlayRejection = null;
      return Promise.reject(err);
    }
    this.paused = false;
    this.ended = false;
    return Promise.resolve();
  }

  pause(): void {
    this.pauseCalls += 1;
    this.paused = true;
  }

  addEventListener(type: string, listener: EventListener): void {
    let set = this.listeners.get(type);
    if (!set) {
      set = new Set();
      this.listeners.set(type, set);
    }
    set.add(listener);
  }

  removeEventListener(type: string, listener: EventListener): void {
    this.listeners.get(type)?.delete(listener);
  }

  emit(type: string): void {
    const set = this.listeners.get(type);
    if (!set) return;
    for (const listener of [...set]) {
      listener(new Event(type));
    }
  }

  /** Simulate metadata arrival at the fragment `#t=` start or 0. */
  loadMetadata(atTime?: number): void {
    this.readyState = 4;
    if (atTime !== undefined) {
      this.currentTime = atTime;
    } else {
      const match = this._src.match(/#t=([0-9.]+)/);
      this.currentTime = match ? Number(match[1]) : 0;
    }
    this.seeking = false;
    this.emit('loadedmetadata');
    this.emit('playing');
  }

  /** Advance media clock in small real-time ticks while unpaused (WITHOUT firing timeupdate). */
  advanceWhilePlaying(durationMs: number, stepMs = 5): void {
    let elapsed = 0;
    while (elapsed < durationMs) {
      const dt = Math.min(stepMs, durationMs - elapsed);
      vi.advanceTimersByTime(dt);
      if (!this.paused) {
        this.currentTime += (dt / 1000) * this.playbackRate;
      }
      elapsed += dt;
    }
  }
}

describe('clip-playback validation and formatting helpers', () => {
  test('defect class: clip_playback_fail_closed_invalid_bounds_or_url rejects unsafe URLs and malformed bounds', () => {
    expect(isPlayableAudioUrl('/audio/a1/line-1.mp3')).toBe(true);
    expect(isPlayableAudioUrl('https://www.buzzsprout.com/1370836/episodes/5566234.mp3')).toBe(true);
    expect(isPlayableAudioUrl('javascript:alert(1)')).toBe(false);
    expect(isPlayableAudioUrl('http://www.buzzsprout.com/a.mp3')).toBe(false);
    expect(isPlayableAudioUrl('/audio/a1/../secret.mp3')).toBe(false);
    expect(isPlayableAudioUrl('https://user@example.invalid/a.mp3')).toBe(false);
    expect(isPlayableAudioUrl('https://www.buzzsprout.com/a.mp3\nfoo')).toBe(false);

    expect(isSafeExternalUrl('https://www.buzzsprout.com/1370836/episodes/5566234.mp3')).toBe(true);
    expect(isSafeExternalUrl('/audio/a1/line-1.mp3')).toBe(false);
    expect(isSafeExternalUrl('javascript:alert(1)')).toBe(false);

    expect(validateClipBounds(undefined, undefined)).toEqual({ ok: true, bounds: null });
    expect(validateClipBounds(10.5, 15.25)).toEqual({ ok: true, bounds: { start: 10.5, end: 15.25 } });
    expect(validateClipBounds(10, undefined)).toEqual({ ok: false, reason: 'both_bounds_required' });
    expect(validateClipBounds(undefined, 15)).toEqual({ ok: false, reason: 'both_bounds_required' });
    expect(validateClipBounds(-1, 5)).toEqual({ ok: false, reason: 'negative_start' });
    expect(validateClipBounds(10, 10)).toEqual({ ok: false, reason: 'end_not_after_start' });
    expect(validateClipBounds(12, 10)).toEqual({ ok: false, reason: 'end_not_after_start' });
    expect(validateClipBounds(Number.NaN, 10)).toEqual({ ok: false, reason: 'non_finite_bounds' });
    expect(validateClipBounds(1, Number.POSITIVE_INFINITY)).toEqual({
      ok: false,
      reason: 'non_finite_bounds',
    });
  });

  test('defect class: clip_playback_timestamp_or_fragment_formatting_drift formats timestamps, media fragment links, and podcast programme names', () => {
    expect(formatClipTimestamp(210.88)).toBe('3:30.88');
    expect(formatClipTimestamp(42.33)).toBe('0:42.33');
    expect(formatClipTimestamp(60.0)).toBe('1:00.00');
    expect(
      buildMediaFragmentUrl(
        'https://www.buzzsprout.com/1370836/episodes/5566234.mp3#t=0,99',
        210.88,
        224.94,
      ),
    ).toBe('https://www.buzzsprout.com/1370836/episodes/5566234.mp3#t=210.88,224.94');
    expect(deriveProgrammeName('ULP 1-36')).toBe('Ukrainian Lessons Podcast');
    expect(deriveProgrammeName('FMU 1-34')).toBe('5 Minute Ukrainian');
    expect(deriveProgrammeName('Other 1')).toBe('');
  });
});

describe('createClipPlaybackController', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  test('defect class: clip_playback_overrun_or_missing_stop stops within 20ms of end without relying on timeupdate (AC-01)', () => {
    const fakeAudio = new FakeMediaElement();
    const controller = createClipPlaybackController({
      createMediaElement: () => fakeAudio,
      requestFrame: (cb) => Number(setTimeout(cb, 16)),
      cancelFrame: (id) => clearTimeout(id),
    });

    const states: string[] = [];
    let endedCount = 0;

    // Nothing created before first press (AC-03).
    expect(controller.getAudioElement()).toBeNull();

    const res = controller.play(
      {
        url: 'https://www.buzzsprout.com/1370836/episodes/5566234-ulp-1-36-interview-1.mp3',
        start: 210.88,
        end: 212.38,
      },
      {
        onStateChange: (s) => states.push(s),
        onEnded: () => {
          endedCount += 1;
        },
      },
    );
    expect(res.ok).toBe(true);
    expect(fakeAudio.src).toBe(
      'https://www.buzzsprout.com/1370836/episodes/5566234-ulp-1-36-interview-1.mp3#t=210.88',
    );

    fakeAudio.loadMetadata(210.88);
    // Advance 2 full seconds WITHOUT any timeupdate event.
    // A timeupdate-only player would overrun indefinitely; precision monitor must stop at 212.38.
    fakeAudio.advanceWhilePlaying(2000, 5);

    expect(fakeAudio.paused).toBe(true);
    expect(endedCount).toBe(1);
    expect(states).toEqual(['playing', 'idle']);
    // Stopped tightly around 212.38s (within [-STOP_EARLY_EPSILON_S, +0.020s]).
    const deltaMs = (fakeAudio.currentTime - 212.38) * 1000;
    expect(deltaMs).toBeGreaterThanOrEqual(-STOP_EARLY_EPSILON_S * 1000 - 1);
    expect(deltaMs).toBeLessThanOrEqual(20);
  });

  test('defect class: clip_playback_buffering_early_stop does not cut off early when audio stalls mid-clip', () => {
    const fakeAudio = new FakeMediaElement();
    const controller = createClipPlaybackController({
      createMediaElement: () => fakeAudio,
      requestFrame: (cb) => Number(setTimeout(cb, 16)),
      cancelFrame: (id) => clearTimeout(id),
    });

    let endedCount = 0;
    controller.play(
      { url: '/audio/a1/sample.mp3', start: 10.0, end: 11.0 },
      {
        onStateChange: () => {},
        onEnded: () => {
          endedCount += 1;
        },
      },
    );
    fakeAudio.loadMetadata(10.0);

    // Play 400ms, then stall for 2000ms (wall clock passes clip duration while media clock freezes).
    fakeAudio.advanceWhilePlaying(400, 5);
    fakeAudio.emit('waiting');
    vi.advanceTimersByTime(2000);

    expect(fakeAudio.paused).toBe(false);
    expect(endedCount).toBe(0);
    expect(fakeAudio.currentTime).toBeCloseTo(10.4, 2);

    // Resume playback; clip should now run the remaining 600ms and stop at 11.0s.
    fakeAudio.emit('playing');
    fakeAudio.advanceWhilePlaying(700, 5);
    expect(fakeAudio.paused).toBe(true);
    expect(endedCount).toBe(1);
    expect(Math.abs(fakeAudio.currentTime - 11.0)).toBeLessThanOrEqual(0.02);
  });

  test('defect class: clip_playback_same_episode_backward_seek_premature_stop reuses loaded episode without premature stop', () => {
    const fakeAudio = new FakeMediaElement();
    const controller = createClipPlaybackController({
      createMediaElement: () => fakeAudio,
      requestFrame: (cb) => Number(setTimeout(cb, 16)),
      cancelFrame: (id) => clearTimeout(id),
    });

    const episodeUrl =
      'https://www.buzzsprout.com/1370836/episodes/5566267-ulp-1-25-colors.mp3';

    // Clip 1 at 331.92..333.0
    controller.play(
      { url: episodeUrl, start: 331.92, end: 333.0 },
      { onStateChange: () => {} },
    );
    fakeAudio.loadMetadata(331.92);
    fakeAudio.advanceWhilePlaying(1200, 5);
    expect(fakeAudio.paused).toBe(true);
    expect(fakeAudio.srcAssignments).toHaveLength(1);

    // Clip 2 earlier in the SAME episode: 87.54..88.54.
    // Simulate async browser seek where seeking=true and currentTime momentarily reads 333.0 (> 88.54).
    const origCurrentTime = Object.getOwnPropertyDescriptor(fakeAudio, 'currentTime');
    let backingTime = fakeAudio.currentTime;
    Object.defineProperty(fakeAudio, 'currentTime', {
      configurable: true,
      get: () => backingTime,
      set: (val: number) => {
        if (Math.abs(val - backingTime) > 1) {
          fakeAudio.seeking = true;
        } else {
          backingTime = val;
        }
      },
    });

    let clip2Ended = 0;
    const states2: string[] = [];
    controller.play(
      { url: episodeUrl, start: 87.54, end: 88.54 },
      {
        onStateChange: (s) => states2.push(s),
        onEnded: () => {
          clip2Ended += 1;
        },
      },
    );

    // Same episode must NOT reassign audio.src.
    expect(fakeAudio.srcAssignments).toHaveLength(1);
    // While still seeking with stale currentTime=333.0, clip 2 must NOT stop prematurely.
    fakeAudio.emit('timeupdate');
    expect(fakeAudio.paused).toBe(false);
    expect(clip2Ended).toBe(0);

    // Restore direct property and complete the seek at 87.54.
    Object.defineProperty(fakeAudio, 'currentTime', origCurrentTime ?? {
      configurable: true,
      writable: true,
      value: 87.54,
    });
    fakeAudio.currentTime = 87.54;
    fakeAudio.seeking = false;
    fakeAudio.emit('seeked');
    fakeAudio.emit('playing');

    fakeAudio.advanceWhilePlaying(1200, 5);
    expect(fakeAudio.paused).toBe(true);
    expect(clip2Ended).toBe(1);
    expect(states2).toEqual(['playing', 'idle']);
    expect(Math.abs(fakeAudio.currentTime - 88.54)).toBeLessThanOrEqual(0.02);
  });

  test('defect class: clip_playback_stop_and_replay stops mid-clip, rewinds to start, and replays cleanly to end (AC-01)', () => {
    const fakeAudio = new FakeMediaElement();
    const controller = createClipPlaybackController({
      createMediaElement: () => fakeAudio,
      requestFrame: (cb) => Number(setTimeout(cb, 16)),
      cancelFrame: (id) => clearTimeout(id),
    });

    const states: string[] = [];
    let endedCount = 0;
    const playRes = controller.play(
      { url: '/audio/a1/clip.mp3', start: 5.0, end: 6.0 },
      {
        onStateChange: (s) => states.push(s),
        onEnded: () => {
          endedCount += 1;
        },
      },
    );
    expect(playRes.ok).toBe(true);
    if (!playRes.ok) return;

    fakeAudio.loadMetadata(5.0);
    fakeAudio.advanceWhilePlaying(300, 5);
    expect(fakeAudio.currentTime).toBeCloseTo(5.3, 2);

    // Stop mid-clip; advancing time while stopped must not trigger ended.
    controller.stop(playRes.token);
    expect(fakeAudio.paused).toBe(true);
    expect(fakeAudio.currentTime).toBe(5.0);
    expect(states).toEqual(['playing', 'idle']);
    vi.advanceTimersByTime(1500);
    expect(endedCount).toBe(0);

    // Replay the same clip from start (5.0s -> 6.0s) and let it stop automatically at 6.0s.
    controller.play(
      { url: '/audio/a1/clip.mp3', start: 5.0, end: 6.0 },
      {
        onStateChange: () => {},
        onEnded: () => {
          endedCount += 1;
        },
      },
    );
    expect(fakeAudio.currentTime).toBe(5.0);
    fakeAudio.emit('playing');
    fakeAudio.advanceWhilePlaying(1100, 5);
    expect(fakeAudio.paused).toBe(true);
    expect(endedCount).toBe(1);
    expect(Math.abs(fakeAudio.currentTime - 6.0)).toBeLessThanOrEqual(0.02);
  });

  test('defect class: clip_playback_async_pause_event_breaks_same_episode_switch_and_stop ignores stale queued pause and clears external pause (AC-01)', () => {
    // Model real HTML5 media event queueing: pause() and play() enqueue events
    // asynchronously rather than dispatching synchronously.
    class AsyncEventFakeMedia extends FakeMediaElement {
      override play(): Promise<void> {
        const res = super.play();
        setTimeout(() => this.emit('play'), 0);
        return res;
      }

      override pause(): void {
        super.pause();
        setTimeout(() => this.emit('pause'), 0);
      }
    }

    const fakeAudio = new AsyncEventFakeMedia();
    const controller = createClipPlaybackController({
      createMediaElement: () => fakeAudio,
      requestFrame: (cb) => Number(setTimeout(cb, 16)),
      cancelFrame: (id) => clearTimeout(id),
    });

    const episodeUrl =
      'https://www.buzzsprout.com/1370695/episodes/7427965-fmu-1-35.mp3';

    const statesA: string[] = [];
    controller.play(
      { url: episodeUrl, start: 10.0, end: 14.0 },
      { onStateChange: (s) => statesA.push(s) },
    );
    fakeAudio.loadMetadata(10.0);
    vi.advanceTimersByTime(0); // flush clip A's queued 'play'
    fakeAudio.advanceWhilePlaying(500, 10);

    // Switch mid-play to clip B on the SAME episode URL.
    // stop() inside play() queues a 'pause' task that runs after clip B is installed.
    const statesB: string[] = [];
    const resB = controller.play(
      { url: episodeUrl, start: 30.0, end: 34.0 },
      { onStateChange: (s) => statesB.push(s) },
    );
    expect(resB.ok).toBe(true);
    if (!resB.ok) return;

    // Flush the stale queued 'pause' from clip A and clip B's queued 'play'.
    vi.advanceTimersByTime(0);
    expect(statesB).toEqual(['playing']);
    expect(controller.getActiveToken()).toBe(resB.token);
    expect(fakeAudio.paused).toBe(false);

    // Stopping clip B must pause the element and clear the active token.
    controller.stop(resB.token);
    expect(fakeAudio.paused).toBe(true);
    expect(controller.getActiveToken()).toBeNull();
    expect(statesB).toEqual(['playing', 'idle']);

    // External OS/browser pause ends the session cleanly so no orphaned handle stays active.
    const statesC: string[] = [];
    controller.play(
      { url: episodeUrl, start: 30.0, end: 34.0 },
      { onStateChange: (s) => statesC.push(s) },
    );
    vi.advanceTimersByTime(0);
    fakeAudio.pause(); // external pause (not via controller.stop)
    vi.advanceTimersByTime(0);
    expect(statesC).toEqual(['playing', 'idle']);
    expect(controller.getActiveToken()).toBeNull();
  });

  test('defect class: clip_playback_whole_file_unchanged keeps whole-file playback untouched without start/end (AC-01)', () => {
    const fakeAudio = new FakeMediaElement();
    const controller = createClipPlaybackController({
      createMediaElement: () => fakeAudio,
    });

    let endedCount = 0;
    controller.play(
      { url: '/audio/a1/line-1.mp3' },
      {
        onStateChange: () => {},
        onEnded: () => {
          endedCount += 1;
        },
      },
    );

    expect(fakeAudio.src).toBe('/audio/a1/line-1.mp3');
    expect(fakeAudio.currentTime).toBe(0);
    vi.advanceTimersByTime(5000);
    expect(fakeAudio.paused).toBe(false);
    expect(endedCount).toBe(0);

    // HTML Standard end-of-media order: paused=true, ended=true, fire 'pause', then fire 'ended'.
    fakeAudio.paused = true;
    fakeAudio.ended = true;
    fakeAudio.emit('pause');
    fakeAudio.emit('ended');
    expect(fakeAudio.paused).toBe(true);
    expect(endedCount).toBe(1);
  });

  test.each([
    { kind: 'whole file before metadata', first: {}, retry: {}, fragment: '' },
    { kind: 'another clip after metadata', first: { start: 1, end: 2 }, retry: { start: 3, end: 4 }, fragment: '#t=3' },
  ])('retries a failed source instead of replaying a stale error ($kind)', async ({ first, retry, fragment }) => {
    const audio = new FakeMediaElement();
    const controller = createClipPlaybackController({ createMediaElement: () => audio });
    const url = '/audio/example.mp3';
    const states: string[] = [];
    const callbacks = { onStateChange: (state: string) => states.push(state) };

    controller.play({ url, ...first }, callbacks);
    if (first.start !== undefined) audio.loadMetadata();
    audio.error = { code: 2 };
    audio.emit('error');

    controller.play({ url, ...retry }, callbacks);
    await Promise.resolve();
    expect(states).toEqual(['playing', 'error', 'playing']);
    expect(audio.srcAssignments).toHaveLength(2);
    expect(audio.src).toBe(url + fragment);

    audio.loadMetadata();
    controller.play({ url, ...retry }, callbacks);
    expect(audio.srcAssignments).toHaveLength(2);
    controller.dispose();
  });

  test('defect class: clip_playback_invalid_input_creates_audio fails closed without touching audio element', () => {
    const createSpy = vi.fn(() => new FakeMediaElement());
    const controller = createClipPlaybackController({ createMediaElement: createSpy });

    const errors: Array<string | undefined> = [];
    const badBounds = controller.play(
      { url: '/audio/a1/line-1.mp3', start: 10 },
      { onStateChange: (_s, err) => errors.push(err) },
    );
    expect(badBounds).toEqual({
      ok: false,
      code: 'invalid_bounds',
      reason: 'both_bounds_required',
    });

    const badUrl = controller.play(
      { url: 'javascript:alert(1)', start: 1, end: 2 },
      { onStateChange: (_s, err) => errors.push(err) },
    );
    expect(badUrl.ok).toBe(false);
    expect(createSpy).not.toHaveBeenCalled();
    expect(errors).toEqual(['invalid_bounds', 'invalid_url']);
  });
});
