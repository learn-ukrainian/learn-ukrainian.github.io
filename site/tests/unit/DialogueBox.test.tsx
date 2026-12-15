import React from 'react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { evaluate } from '@mdx-js/mdx';
import * as runtime from 'react/jsx-runtime';
import DialogueBox from '@site/src/components/DialogueBox';

const exchanges = [
  { speaker: 'First', text: 'Dialogue first' },
  { speaker: 'Second', text: 'Dialogue second' },
];

const recordedExchanges = [
  { speaker: 'Оксана', text: 'Привіт!', audioUrl: '/audio/a1/line-1.mp3' },
  { speaker: 'Тарас', text: 'Добрий день!', audioUrl: '/audio/a1/line-2.mp3' },
];

function expectTranslationAfterDialogue(container: HTMLElement) {
  const text = container.textContent!;
  expect(text.indexOf('English first')).toBeGreaterThan(text.indexOf('Dialogue second'));
  expect(text.indexOf('English second')).toBeGreaterThan(text.indexOf('English first'));
  expect(container.querySelectorAll('[class*="dialogueBubble"]')).toHaveLength(2);
}

describe('DialogueBox translations', () => {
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
    playSpy = vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(() => Promise.resolve());
    pauseSpy = vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {});
  });

  afterEach(() => {
    playSpy.mockRestore();
    pauseSpy.mockRestore();
  });

  test('defect class: dialogue without recordings renders no audio controls or audio element (AC-05)', () => {
    const { container } = render(<DialogueBox exchanges={exchanges} isUkrainian={false} />);
    expect(container.querySelector('audio')).toBeNull();
    expect(container.querySelector('button')).toBeNull();
    expect(container.querySelector('[role="status"]')).toBeNull();
  });

  test('defect class: starting a second line fails to stop the first or lacks accessible line labels (AC-01/AC-02)', async () => {
    const user = userEvent.setup();
    const { container } = render(<DialogueBox exchanges={recordedExchanges} isUkrainian={false} />);
    const audio = container.querySelector('audio')!;
    expect(audio).not.toBeNull();

    const line1Btn = screen.getByRole('button', { name: 'Play line 1: Оксана — Привіт!' });
    const line2Btn = screen.getByRole('button', { name: 'Play line 2: Тарас — Добрий день!' });

    // Keyboard activation (Enter) starts line 1 and announces which line is playing.
    line1Btn.focus();
    await user.keyboard('{Enter}');
    expect(playSpy).toHaveBeenCalledTimes(1);
    expect(audio.getAttribute('src')).toBe('/audio/a1/line-1.mp3');
    expect(line1Btn).toHaveAttribute('aria-pressed', 'true');
    expect(line1Btn).toHaveAccessibleName('Stop line 1: Оксана — Привіт!');
    expect(screen.getByRole('status')).toHaveTextContent('Playing line 1: Оксана — Привіт!');

    // Starting line 2 stops line 1 first and switches to line 2.
    await user.click(line2Btn);
    expect(pauseSpy).toHaveBeenCalled();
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
    const { container } = render(<DialogueBox exchanges={mixed} isUkrainian={false} />);
    const audio = container.querySelector('audio')!;

    // Only recorded lines get line play buttons (plus one Play dialogue button).
    expect(screen.getAllByRole('button')).toHaveLength(3);

    const playAllBtn = screen.getByRole('button', { name: 'Play dialogue' });
    await user.click(playAllBtn);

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
  });

  test('defect class: unsafe audioUrl scheme renders an unvalidated player or Ukrainian labels fail', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <DialogueBox
        exchanges={[
          { speaker: 'Оксана', text: 'Привіт!', audioUrl: 'javascript:alert(1)' },
          { speaker: 'Тарас', text: 'Добрий день!', audioUrl: '/audio/a1/../secret.mp3' },
          { speaker: 'Олена', text: 'Як справи?', audioUrl: 'https://cdn.example.test/clip.mp3' },
        ]}
        isUkrainian={true}
      />,
    );

    // Unsafe URLs are rejected; only the valid HTTPS recording gets a line button (+ Play dialogue).
    expect(screen.getAllByRole('button')).toHaveLength(2);
    const playAllUk = screen.getByRole('button', { name: 'Послухати діалог' });
    const line3Uk = screen.getByRole('button', { name: 'Послухати репліку 3: Олена — Як справи?' });
    expect(playAllUk).toBeInTheDocument();

    playSpy.mockImplementationOnce(() => Promise.reject(new Error('network error')));
    await user.click(line3Uk);
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Аудіо недоступне. Спробуйте ще раз.');
    });
    expect(line3Uk).toHaveAttribute('aria-pressed', 'false');
    expect(container.querySelector('audio')).not.toBeNull();
  });
});
