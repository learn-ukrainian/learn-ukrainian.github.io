import React from 'react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { evaluate } from '@mdx-js/mdx';
import * as runtime from 'react/jsx-runtime';
import DialogueBox from '@site/src/components/DialogueBox';
import directStyles from '@site/src/components/Direct.module.css';
import {
  createClipPlaybackController,
  resetPageClipPlayerForTest,
  type ClipMediaElement,
} from '@site/src/lib/audio/clip-playback';

const exchanges = [
  { speaker: 'First', text: 'Dialogue first' },
  { speaker: 'Second', text: 'Dialogue second' },
];

const recordedExchanges = [
  { speaker: 'Оксана', text: 'Привіт!', audioUrl: '/audio/a1/line-1.mp3' },
  { speaker: 'Тарас', text: 'Добрий день!', audioUrl: '/audio/a1/line-2.mp3' },
];

const clippedExchanges = [
  {
    speaker: 'Оксана',
    text: 'Добрий день! Вам допомогти?',
    audioUrl: 'https://www.buzzsprout.com/1370836/episodes/5566246-ulp-1-32.mp3',
    audioStart: 102.43,
    audioEnd: 104.35,
    audioProgramme: 'Ukrainian Lessons Podcast',
    audioEpisode: 'ULP 1-32',
    audioSourceUrl: 'https://www.buzzsprout.com/1370836/episodes/5566246-ulp-1-32.mp3',
  },
  {
    speaker: 'Тарас',
    text: 'А у вас є такі джинси, але сірі?',
    audioUrl: 'https://www.buzzsprout.com/1370836/episodes/5566246-ulp-1-32.mp3',
    audioStart: 112.29,
    audioEnd: 117.75,
    audioProgramme: 'Ukrainian Lessons Podcast',
    audioEpisode: 'ULP 1-32',
    audioSourceUrl: 'https://www.buzzsprout.com/1370836/episodes/5566246-ulp-1-32.mp3',
  },
];

function expectTranslationAfterDialogue(container: HTMLElement) {
  const text = container.textContent!;
  expect(text.indexOf('English first')).toBeGreaterThan(text.indexOf('Dialogue second'));
  expect(text.indexOf('English second')).toBeGreaterThan(text.indexOf('English first'));
  expect(container.querySelectorAll('[class*="dialogueBubble"]')).toHaveLength(2);
}

describe('DialogueBox translations', () => {
  test('defect class: a speaker changes side and color on consecutive lines', () => {
    const turns = [
      exchanges[0],
      { ...exchanges[0], text: 'First continues' },
      exchanges[1],
      { ...exchanges[1], text: 'Second continues' },
      { ...exchanges[0], text: 'First returns' },
    ];
    const { container } = render(<DialogueBox exchanges={turns} />);
    const bubbles = Array.from(container.getElementsByClassName(directStyles.dialogueBubble));
    expect(bubbles.map((bubble) => bubble.lastElementChild?.textContent)).toEqual(turns.map((turn) => turn.text));
    expect(bubbles.map((bubble) => bubble.classList.contains(directStyles.dialogueBubbleLeft))).toEqual([
      true, true, false, false, true,
    ]);
  });

  test('shows the complete English translation after all dialogue exchanges', () => {
    const { container } = render(<DialogueBox exchanges={exchanges} en={'English first\nEnglish second'} />);
    expectTranslationAfterDialogue(container);
    expect(screen.getByText(/English first/).style.whiteSpace).toBe('pre-line');
  });

  test('compiles the generated JSON-string payload and renders both translations', async () => {
    const source = `<DialogueBox\n  exchanges={JSON.parse('${JSON.stringify(exchanges)}')}\n  en={JSON.parse('"English first\\\\nEnglish second"')}\n/>`;
    const { default: Page } = await evaluate(source, { ...runtime });
    const { container } = render(<Page components={{ DialogueBox }} />);
    expectTranslationAfterDialogue(container);
  });

  test('keeps paired English inside its own turn, with or without a playback button', async () => {
    const paired = [
      { ...clippedExchanges[0], translationEn: 'Good afternoon! Can I help you?' },
      { ...exchanges[1], translationEn: 'English second' },
    ];
    const source = `<DialogueBox exchanges={JSON.parse('${JSON.stringify(paired)}')} />`;
    const { default: Page } = await evaluate(source, { ...runtime });
    render(<Page components={{ DialogueBox }} />);

    for (const turn of paired) {
      const english = screen.getByText(turn.translationEn);
      expect(english).toHaveAttribute('lang', 'en');
      expect(english.previousElementSibling).toHaveTextContent(turn.text);
    }
    expect(screen.getAllByRole('button')).toHaveLength(2);
    expect(screen.getByText(/ULP 1-32/)).toBeInTheDocument();
  });

  test('omits the translation block when English support is absent', () => {
    const { container } = render(<DialogueBox exchanges={exchanges} />);
    expect(container.querySelector('[class*="dialogueTranslation"]')).toBeNull();
  });

  test('keeps existing one-line uk/en lessons working', () => {
    render(<DialogueBox uk="First: Dialogue first" en="English first" />);
    expect(screen.getByText('Dialogue first')).toBeInTheDocument();
    expect(screen.getByText('English first')).toBeInTheDocument();
  });

  test('renders English as text, including punctuation and HTML-looking content', () => {
    const en = '<img src=x onerror=alert(1)> "quoted" & safe';
    const { container } = render(<DialogueBox exchanges={exchanges} en={en} />);
    expect(screen.getByText(en)).toBeInTheDocument();
    expect(container.querySelector('img')).toBeNull();
  });
});

describe('DialogueBox line and sequential audio playback', () => {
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

  test('defect class: dialogue without recordings renders no audio controls or audio element (AC-05)', () => {
    const { container } = render(<DialogueBox exchanges={exchanges} isUkrainian={false} />);
    expect(container.querySelector('audio')).toBeNull();
    expect(document.querySelector('audio')).toBeNull();
    expect(container.querySelector('button')).toBeNull();
    expect(container.querySelector('[role="status"]')).toBeNull();
  });

  test('defect class: starting a second line fails to stop the first or preloads audio before press (AC-01/AC-02/AC-03)', async () => {
    const user = userEvent.setup();
    render(<DialogueBox exchanges={recordedExchanges} isUkrainian={false} />);

    // AC-03: no audio element exists before the first press.
    expect(document.querySelectorAll('audio')).toHaveLength(0);

    const line1Btn = screen.getByRole('button', { name: 'Play line 1: Оксана — Привіт!' });
    const line2Btn = screen.getByRole('button', { name: 'Play line 2: Тарас — Добрий день!' });

    // Keyboard activation (Enter) starts line 1 and lazily creates one shared audio element.
    line1Btn.focus();
    await user.keyboard('{Enter}');
    const audio = document.querySelector('audio')!;
    expect(audio).not.toBeNull();
    expect(document.querySelectorAll('audio')).toHaveLength(1);
    expect(playSpy).toHaveBeenCalledTimes(1);
    expect(audio.getAttribute('src')).toBe('/audio/a1/line-1.mp3');
    expect(line1Btn).toHaveAttribute('aria-pressed', 'true');
    expect(line1Btn).toHaveAccessibleName('Stop line 1: Оксана — Привіт!');
    expect(screen.getByRole('status')).toHaveTextContent('Playing line 1: Оксана — Привіт!');

    // Starting line 2 stops line 1 first and switches to line 2 on the same audio element.
    await user.click(line2Btn);
    expect(pauseSpy).toHaveBeenCalled();
    expect(document.querySelectorAll('audio')).toHaveLength(1);
    expect(audio.getAttribute('src')).toBe('/audio/a1/line-2.mp3');
    expect(line1Btn).toHaveAttribute('aria-pressed', 'false');
    expect(line2Btn).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('status')).toHaveTextContent('Playing line 2: Тарас — Добрий день!');

    // Pressing Space on the active button stops playback.
    line2Btn.focus();
    await user.keyboard(' ');
    expect(line2Btn).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByRole('status')).toHaveTextContent('');
  });

  test('defect class: Play dialogue skips sequential ordering or fails to skip unrecorded lines (AC-02)', async () => {
    const user = userEvent.setup();
    const mixed = [
      recordedExchanges[0],
      { speaker: 'Наратор', text: 'Тиша.' },
      recordedExchanges[1],
    ];
    render(<DialogueBox exchanges={mixed} isUkrainian={false} />);

    // Only recorded lines get line play buttons (plus one Play dialogue button).
    expect(screen.getAllByRole('button')).toHaveLength(3);

    const playAllBtn = screen.getByRole('button', { name: 'Play dialogue' });
    await user.click(playAllBtn);

    const audio = document.querySelector('audio')!;
    expect(playAllBtn).toHaveAttribute('aria-pressed', 'true');
    expect(playAllBtn).toHaveAccessibleName('Stop dialogue');
    expect(audio.getAttribute('src')).toBe('/audio/a1/line-1.mp3');

    // When line 1 finishes, Play dialogue advances past unrecorded line 2 to line 3.
    fireEvent.ended(audio);
    expect(audio.getAttribute('src')).toBe('/audio/a1/line-2.mp3');
    expect(screen.getByRole('button', { name: 'Stop line 3: Тарас — Добрий день!' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect(screen.getByRole('status')).toHaveTextContent('Playing line 3: Тарас — Добрий день!');

    // When the last recorded line finishes, playback stops cleanly.
    fireEvent.ended(audio);
    expect(playAllBtn).toHaveAttribute('aria-pressed', 'false');
    expect(playAllBtn).toHaveAccessibleName('Play dialogue');
  });

  test('defect class: starting audio in a second DialogueBox leaves the first DialogueBox playing (AC-02)', async () => {
    const user = userEvent.setup();
    render(
      <>
        <DialogueBox title="Dialogue A" exchanges={[recordedExchanges[0]]} isUkrainian={false} />
        <DialogueBox title="Dialogue B" exchanges={[recordedExchanges[1]]} isUkrainian={false} />
      </>,
    );

    const firstBtn = screen.getByRole('button', { name: 'Play line 1: Оксана — Привіт!' });
    const secondBtn = screen.getByRole('button', { name: 'Play line 1: Тарас — Добрий день!' });

    await user.click(firstBtn);
    expect(firstBtn).toHaveAttribute('aria-pressed', 'true');

    await user.click(secondBtn);
    expect(firstBtn).toHaveAttribute('aria-pressed', 'false');
    expect(secondBtn).toHaveAttribute('aria-pressed', 'true');
    expect(document.querySelectorAll('audio')).toHaveLength(1);
  });

  test('defect class: unsafe audioUrl scheme or malformed clip bounds renders an unvalidated player', async () => {
    const user = userEvent.setup();
    render(
      <DialogueBox
        exchanges={[
          { speaker: 'Оксана', text: 'Привіт!', audioUrl: 'javascript:alert(1)' },
          { speaker: 'Тарас', text: 'Добрий день!', audioUrl: '/audio/a1/../secret.mp3' },
          { speaker: 'Іван', text: 'Без кінця', audioUrl: '/audio/a1/clip.mp3', audioStart: 10 },
          { speaker: 'Олена', text: 'Як справи?', audioUrl: 'https://cdn.example.test/clip.mp3' },
        ]}
        isUkrainian={true}
      />,
    );

    // Only the valid HTTPS recording gets a line button (+ Play dialogue).
    expect(screen.getAllByRole('button')).toHaveLength(2);
    const playAllUk = screen.getByRole('button', { name: 'Послухати діалог' });
    const line4Uk = screen.getByRole('button', { name: 'Послухати репліку 4: Олена — Як справи?' });
    expect(playAllUk).toBeInTheDocument();

    playSpy.mockImplementationOnce(() => Promise.reject(new Error('network error')));
    await user.click(line4Uk);
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Аудіо недоступне. Спробуйте ще раз.');
    });
    expect(screen.getByRole('link', { name: 'Відкрити епізод' })).toHaveAttribute(
      'href',
      'https://cdn.example.test/clip.mp3',
    );
    expect(line4Uk).toHaveAttribute('aria-pressed', 'false');
  });

  test('defect class: a single dialogue source repeats its credit or loses each clip end bound', async () => {
    const user = userEvent.setup();
    const { container } = render(<DialogueBox exchanges={clippedExchanges} isUkrainian={false} />);

    expect(screen.getAllByText('Ukrainian Lessons Podcast')).toHaveLength(1);
    const episodeLink = screen.getByRole('link', { name: 'ULP 1-32' });
    expect(episodeLink).toHaveAttribute('href', clippedExchanges[0].audioSourceUrl);
    expect(container.firstElementChild?.lastElementChild).toContainElement(episodeLink);

    const playAllBtn = screen.getByRole('button', { name: 'Play dialogue' });
    await user.click(playAllBtn);

    const audio = document.querySelector('audio')!;
    expect(audio.getAttribute('src')).toBe(
      'https://www.buzzsprout.com/1370836/episodes/5566246-ulp-1-32.mp3#t=102.43',
    );

    // Simulate metadata load at line 1 start, then progress to line 1 end (104.35).
    Object.defineProperty(audio, 'readyState', { configurable: true, value: 4 });
    audio.currentTime = 102.43;
    fireEvent(audio, new Event('loadedmetadata'));
    fireEvent(audio, new Event('playing'));

    // Reaching 104.35 must stop clip 1 and advance Play dialogue to clip 2 at 112.29!
    audio.currentTime = 104.35;
    fireEvent.timeUpdate(audio);

    expect(
      screen.getByRole('button', { name: 'Stop line 2: Тарас — А у вас є такі джинси, але сірі?' }),
    ).toHaveAttribute('aria-pressed', 'true');
    expect(audio.currentTime).toBeCloseTo(112.29, 2);

    // Reaching clip 2 end (117.75) stops playback cleanly.
    audio.currentTime = 117.75;
    fireEvent.timeUpdate(audio);
    expect(playAllBtn).toHaveAttribute('aria-pressed', 'false');
  });

  test('defect class: dialogue_same_episode_async_pause_breaks_stop keeps Play dialogue and line Stop working across same-episode switches (AC-01)', async () => {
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

    render(<DialogueBox exchanges={clippedExchanges} isUkrainian={false} />);

    // 1. Mid-play line 1 -> line 2 switch within one episode, then Stop on line 2.
    const line1Btn = screen.getByRole('button', {
      name: 'Play line 1: Оксана — Добрий день! Вам допомогти?',
    });
    const line2Btn = screen.getByRole('button', {
      name: 'Play line 2: Тарас — А у вас є такі джинси, але сірі?',
    });
    await user.click(line1Btn);
    await user.click(line2Btn);
    expect(line2Btn).toHaveAttribute('aria-pressed', 'true');
    const playsBeforeLineStop = playCount;
    await user.click(line2Btn);
    expect(fakeMedia.paused).toBe(true);
    expect(line2Btn).toHaveAttribute('aria-pressed', 'false');
    expect(playCount).toBe(playsBeforeLineStop);

    // 2. Play dialogue auto-advances from line 1 to line 2 on the same episode;
    //    the header Stop dialogue button stays pressed and stops playback on click.
    const playAllBtn = screen.getByRole('button', { name: 'Play dialogue' });
    await user.click(playAllBtn);
    act(() => {
      fakeMedia.currentTime = 102.43;
      emit('loadedmetadata');
      emit('playing');
      fakeMedia.currentTime = 104.35;
      emit('timeupdate');
    });

    await waitFor(() => {
      expect(playAllBtn).toHaveAttribute('aria-pressed', 'true');
      expect(playAllBtn).toHaveAccessibleName('Stop dialogue');
      expect(line2Btn).toHaveAttribute('aria-pressed', 'true');
    });

    const playsBeforeDialogueStop = playCount;
    await user.click(playAllBtn);
    expect(fakeMedia.paused).toBe(true);
    expect(playAllBtn).toHaveAttribute('aria-pressed', 'false');
    expect(playCount).toBe(playsBeforeDialogueStop);
  });

  test('defect class: dialogue_whole_file_natural_end_pause_drops_onEnded advances Play dialogue when browser emits pause before ended (AC-01)', async () => {
    const user = userEvent.setup();
    const listeners = new Map<string, Set<EventListener>>();
    const emit = (type: string) => {
      for (const fn of [...(listeners.get(type) ?? [])]) fn(new Event(type));
    };
    const fakeMedia: ClipMediaElement & { paused: boolean; ended: boolean } = {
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
        this.paused = false;
        this.ended = false;
        return Promise.resolve();
      },
      pause() {
        this.paused = true;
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

    render(<DialogueBox exchanges={recordedExchanges} isUkrainian={false} />);

    const playAllBtn = screen.getByRole('button', { name: 'Play dialogue' });
    await user.click(playAllBtn);
    expect(fakeMedia.src).toBe('/audio/a1/line-1.mp3');
    expect(playAllBtn).toHaveAttribute('aria-pressed', 'true');

    // HTML Standard end-of-media steps: set paused=true, ended=true, fire 'pause', then fire 'ended'.
    act(() => {
      fakeMedia.paused = true;
      fakeMedia.ended = true;
      emit('pause');
      emit('ended');
    });

    // Play dialogue must advance to line 2 rather than stopping after line 1.
    expect(fakeMedia.src).toBe('/audio/a1/line-2.mp3');
    expect(playAllBtn).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'Stop line 2: Тарас — Добрий день!' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );

    // Natural end of line 2 finishes Play dialogue cleanly.
    act(() => {
      fakeMedia.paused = true;
      fakeMedia.ended = true;
      emit('pause');
      emit('ended');
    });
    expect(playAllBtn).toHaveAttribute('aria-pressed', 'false');
    expect(playAllBtn).toHaveAccessibleName('Play dialogue');
  });
});
