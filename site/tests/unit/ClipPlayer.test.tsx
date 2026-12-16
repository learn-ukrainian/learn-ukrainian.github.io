import React from 'react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ClipPlayer, { ClipPreviewList, type PreviewClipRecord } from '@site/src/components/ClipPlayer';
import DialogueBox from '@site/src/components/DialogueBox';
import {
  createClipPlaybackController,
  resetPageClipPlayerForTest,
  type ClipMediaElement,
} from '@site/src/lib/audio/clip-playback';
import previewClips from '@site/src/data/a1-clips-preview.json';

describe('ClipPlayer component', () => {
  let playSpy: ReturnType<typeof vi.spyOn>;
  let pauseSpy: ReturnType<typeof vi.spyOn>;

  beforeEach(() => {
    resetPageClipPlayerForTest();
    playSpy = vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(() => Promise.resolve());
    pauseSpy = vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {});
  });

  afterEach(() => {
    cleanup();
    resetPageClipPlayerForTest();
    playSpy.mockRestore();
    pauseSpy.mockRestore();
  });

  test('defect class: clip_player_preloads_before_press_or_misses_credit renders zero audio elements before press and shows full source credit (AC-03/AC-04)', () => {
    render(
      <ClipPlayer
        audioUrl="https://www.buzzsprout.com/1370695/episodes/7427965-fmu-1-35-vocabulary-booster-jobs-and-professions-in-ukrainian-5-minute-ukrainian.mp3"
        audioStart={42.33}
        audioEnd={45.07}
        text="вчитель, вчителька"
        sourceProgramme="5 Minute Ukrainian"
        sourceEpisode="FMU 1-35"
        sourceUrl="https://www.buzzsprout.com/1370695/episodes/7427965-fmu-1-35-vocabulary-booster-jobs-and-professions-in-ukrainian-5-minute-ukrainian.mp3"
        showRange
        isUkrainian={false}
      />,
    );

    // AC-03: nothing created or loaded before the learner presses play.
    expect(document.querySelectorAll('audio')).toHaveLength(0);
    expect(screen.getByText('вчитель, вчителька')).toBeInTheDocument();
    expect(screen.getByText('5 Minute Ukrainian')).toBeInTheDocument();
    const link = screen.getByRole('link', { name: 'FMU 1-35' });
    expect(link).toHaveAttribute(
      'href',
      'https://www.buzzsprout.com/1370695/episodes/7427965-fmu-1-35-vocabulary-booster-jobs-and-professions-in-ukrainian-5-minute-ukrainian.mp3#t=42.33,45.07',
    );
    expect(screen.getByText(/0:42\.33–0:45\.07/)).toBeInTheDocument();
  });

  test('defect class: clip_player_keyboard_and_single_player_switch shares one audio element across ClipPlayer and DialogueBox (AC-01/AC-05)', async () => {
    const user = userEvent.setup();
    render(
      <>
        <ClipPlayer
          audioUrl="https://www.buzzsprout.com/1370695/episodes/7427965.mp3"
          audioStart={42.33}
          audioEnd={45.07}
          text="вчитель, вчителька"
          sourceEpisode="FMU 1-35"
          isUkrainian={false}
        />
        <DialogueBox
          exchanges={[
            {
              speaker: 'Оксана',
              text: 'Привіт!',
              audioUrl: '/audio/a1/line-1.mp3',
            },
          ]}
          isUkrainian={false}
        />
      </>,
    );

    expect(document.querySelectorAll('audio')).toHaveLength(0);

    const clipBtn = screen.getByRole('button', { name: 'Play clip: вчитель, вчителька' });
    const dialogueBtn = screen.getByRole('button', { name: 'Play line 1: Оксана — Привіт!' });

    // Keyboard Enter starts the clip and lazily creates exactly one shared <audio>.
    clipBtn.focus();
    await user.keyboard('{Enter}');
    expect(document.querySelectorAll('audio')).toHaveLength(1);
    expect(clipBtn).toHaveAttribute('aria-pressed', 'true');

    // Starting DialogueBox stops ClipPlayer and reuses the same single <audio>.
    await user.click(dialogueBtn);
    expect(document.querySelectorAll('audio')).toHaveLength(1);
    expect(clipBtn).toHaveAttribute('aria-pressed', 'false');
    expect(dialogueBtn).toHaveAttribute('aria-pressed', 'true');

    // Keyboard Space stops active playback.
    dialogueBtn.focus();
    await user.keyboard(' ');
    expect(dialogueBtn).toHaveAttribute('aria-pressed', 'false');
  });

  test('defect class: clip_player_error_hides_text_or_omits_episode_link keeps text readable and shows episode fallback link on error (AC-03)', async () => {
    const user = userEvent.setup();
    const episodeUrl =
      'https://www.buzzsprout.com/1370836/episodes/5566234-ulp-1-36-interview-1.mp3';

    render(
      <ClipPlayer
        audioUrl={episodeUrl}
        audioStart={210.88}
        audioEnd={224.94}
        text="А яка твоя улюблена країна?"
        sourceProgramme="Ukrainian Lessons Podcast"
        sourceEpisode="ULP 1-36"
        sourceUrl={episodeUrl}
        isUkrainian={false}
      />,
    );

    playSpy.mockImplementationOnce(() => Promise.reject(new Error('403 Forbidden')));
    await user.click(screen.getByRole('button', { name: 'Play clip: А яка твоя улюблена країна?' }));

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Audio could not play here.');
    });
    expect(screen.getByText('А яка твоя улюблена країна?')).toBeInTheDocument();
    const fallback = screen.getByRole('link', { name: 'Open episode' });
    expect(fallback).toHaveAttribute('href', `${episodeUrl}#t=210.88,224.94`);
  });

  test('defect class: clip_player_media_error_event_handled recovers cleanly when audio element fires error event (AC-03)', async () => {
    const user = userEvent.setup();
    render(
      <ClipPlayer
        audioUrl="https://www.buzzsprout.com/1370836/episodes/5566234.mp3"
        audioStart={10}
        audioEnd={15}
        text="Привіт"
        sourceEpisode="ULP 1-36"
        isUkrainian={true}
      />,
    );

    const btn = screen.getByRole('button', { name: 'Послухати фрагмент: Привіт' });
    await user.click(btn);
    const audio = document.querySelector('audio')!;
    fireEvent.error(audio);

    expect(btn).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByRole('status')).toHaveTextContent('Аудіо не вдалося відтворити тут.');
    expect(screen.getByRole('link', { name: 'Відкрити епізод' })).toHaveAttribute(
      'href',
      'https://www.buzzsprout.com/1370836/episodes/5566234.mp3#t=10,15',
    );
  });

  test('defect class: clip_player_invalid_bounds_plays_whole_episode fails closed on malformed bounds', () => {
    render(
      <ClipPlayer
        audioUrl="https://www.buzzsprout.com/1370836/episodes/5566234.mp3"
        audioStart={20}
        audioEnd={10}
        text="Некоректні межі"
        sourceEpisode="ULP 1-36"
        isUkrainian={false}
      />,
    );

    expect(screen.queryByRole('button')).toBeNull();
    expect(screen.getByText('Некоректні межі')).toBeInTheDocument();
  });

  test('defect class: clip_player_same_episode_switch_stop_restarts_clip stops cleanly after switching mid-play within one episode (AC-01)', async () => {
    const user = userEvent.setup();
    const listeners = new Map<string, Set<EventListener>>();
    const emit = (type: string) => {
      for (const fn of [...(listeners.get(type) ?? [])]) fn(new Event(type));
    };
    let playCount = 0;
    const fakeMedia: ClipMediaElement = {
      src: '',
      preload: 'none',
      currentTime: 0,
      paused: true,
      ended: false,
      seeking: false,
      readyState: 4,
      playbackRate: 1,
      getAttribute(name: string) {
        return name === 'src' ? this.src || null : null;
      },
      play() {
        playCount += 1;
        this.paused = false;
        queueMicrotask(() => emit('play'));
        return Promise.resolve();
      },
      pause() {
        this.paused = true;
        queueMicrotask(() => emit('pause'));
      },
      addEventListener(type, fn) {
        if (!listeners.has(type)) listeners.set(type, new Set());
        listeners.get(type)!.add(fn);
      },
      removeEventListener(type, fn) {
        listeners.get(type)?.delete(fn);
      },
    };
    resetPageClipPlayerForTest(
      createClipPlaybackController({ createMediaElement: () => fakeMedia }),
    );

    const episodeUrl = 'https://www.buzzsprout.com/1370695/episodes/7427965-fmu-1-35.mp3';
    render(
      <>
        <ClipPlayer
          audioUrl={episodeUrl}
          audioStart={42.33}
          audioEnd={45.07}
          text="вчитель, вчителька"
          sourceEpisode="FMU 1-35"
          isUkrainian={false}
        />
        <ClipPlayer
          audioUrl={episodeUrl}
          audioStart={62.87}
          audioEnd={65.37}
          text="лікар, лікарка"
          sourceEpisode="FMU 1-35"
          isUkrainian={false}
        />
      </>,
    );

    const btnA = screen.getByRole('button', { name: 'Play clip: вчитель, вчителька' });
    const btnB = screen.getByRole('button', { name: 'Play clip: лікар, лікарка' });

    await user.click(btnA);
    expect(btnA).toHaveAttribute('aria-pressed', 'true');

    // Switch mid-play to clip B on the same episode; queued 'pause' from A must not break B.
    await user.click(btnB);
    expect(btnA).toHaveAttribute('aria-pressed', 'false');
    expect(btnB).toHaveAttribute('aria-pressed', 'true');
    const playsBeforeStop = playCount;

    // Pressing Stop on clip B must actually pause and NOT restart playback.
    await user.click(btnB);
    expect(fakeMedia.paused).toBe(true);
    expect(btnB).toHaveAttribute('aria-pressed', 'false');
    expect(playCount).toBe(playsBeforeStop);
  });
});

describe('A1 clips preview data and page hygiene (AC-05)', () => {
  test('defect class: clip_preview_data_integrity_and_grouping renders all 65 clips grouped across lessons 15-22', () => {
    const clips = previewClips as PreviewClipRecord[];
    expect(clips).toHaveLength(65);

    const lessons = new Set<number>();
    for (const clip of clips) {
      lessons.add(clip.lesson);
      expect(clip.start).toBeGreaterThanOrEqual(0);
      expect(clip.end).toBeGreaterThan(clip.start);
      expect(clip.url).toMatch(/^https:\/\/www\.buzzsprout\.com\/\d+\/episodes\/.+\.mp3$/);
      expect(clip.line.trim().length).toBeGreaterThan(0);
      expect(clip.programme?.trim().length).toBeGreaterThan(0);
      expect(clip.episode.trim().length).toBeGreaterThan(0);
    }
    expect(Array.from(lessons).sort((a, b) => a - b)).toEqual([15, 16, 17, 18, 19, 20, 21, 22]);

    render(<ClipPreviewList clips={clips} />);
    expect(screen.getAllByRole('button')).toHaveLength(65);
    expect(document.querySelectorAll('audio')).toHaveLength(0);
    expect(screen.getByRole('heading', { name: 'Lesson 15' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Lesson 22' })).toBeInTheDocument();
  });

  test('defect class: clip_preview_slow_version_missing_base_reference_text keeps slow labels verbatim and shows base clip reference text (AC-05)', () => {
    const clips = previewClips as PreviewClipRecord[];
    const { container } = render(<ClipPreviewList clips={clips} />);

    for (const [slowId, baseId] of [
      ['16-A slow', '16-A'],
      ['17-A slow', '17-A'],
    ] as const) {
      const slowCard = container.querySelector(`[data-clip-id="${slowId}"]`);
      const baseRecord = clips.find((c) => c.clip === baseId)!;
      const slowRecord = clips.find((c) => c.clip === slowId)!;
      expect(slowCard, slowId).not.toBeNull();
      expect(slowCard!.textContent).toContain(slowRecord.line);
      expect(slowCard!.textContent).toContain(`Reference text from ${baseId} (unconfirmed):`);
      expect(slowCard!.textContent).toContain(baseRecord.line);
    }
  });

  test('defect class: clip_preview_unlisted_and_noindex_drift keeps preview page noindex, unlinked, and honest', () => {
    const previewPageSource = readFileSync(
      resolve(__dirname, '../../src/pages/preview/a1-clips.astro'),
      'utf8',
    );
    expect(previewPageSource).toContain('<meta slot="head" name="robots" content="noindex, nofollow" />');
    expect(previewPageSource).not.toMatch(/human-verified|sound checked|verified audio/i);

    const layoutSource = readFileSync(
      resolve(__dirname, '../../src/layouts/CourseLayout.astro'),
      'utf8',
    );
    const slugSource = readFileSync(
      resolve(__dirname, '../../src/pages/[...slug].astro'),
      'utf8',
    );
    expect(layoutSource).not.toContain('/preview/a1-clips');
    expect(slugSource).not.toContain('/preview/a1-clips');
  });
});
