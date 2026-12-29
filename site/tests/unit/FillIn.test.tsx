import { describe, test, expect, beforeEach, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import FillIn, { FillInQuestion } from '@site/src/components/FillIn';
import KitFillIn, { FillInQuestion as KitFillInQuestion } from '../../../packages/activity-kit/src/components/FillIn';

// Components are instrumented with data-activity attributes; tests
// use them for stable element selection rather than CSS class
// substring matching. Drag-drop paths are NOT tested here because
// happy-dom doesn't implement drag events — E2E Playwright coverage
// is a follow-up (#1082 non-blocker).

// ── helpers ──────────────────────────────────────────────────────────────────

function chipsIn(container: HTMLElement) {
  const box = container.querySelector('[data-activity="fillin-chips"]');
  if (!box) return []; // chips unmount after submission
  return within(box as HTMLElement).getAllByRole('button');
}

function chipByText(container: HTMLElement, text: string) {
  const btn = chipsIn(container).find((b) => b.textContent?.trim() === text);
  if (!btn) throw new Error(`chip "${text}" not found`);
  return btn;
}

function blankZone(container: HTMLElement) {
  return container.querySelector('[data-activity="fillin-blank"]') as HTMLElement | null;
}

function feedback(container: HTMLElement) {
  return container.querySelector('[data-activity="fillin-feedback"]') as HTMLElement | null;
}

function tryAgainBtn(container: HTMLElement) {
  return [...container.querySelectorAll<HTMLButtonElement>('button')].find(
    (b) => b.textContent?.trim() === 'Try Again' || b.textContent?.trim() === 'Спробувати знову',
  );
}

function checkButton(container: HTMLElement) {
  return [...container.querySelectorAll<HTMLButtonElement>('button')].find(
    (b) => b.textContent?.trim() === 'Check Answers' || b.textContent?.trim() === 'Перевірити',
  );
}

// ── FillInQuestion (single-blank, chip-style) ────────────────────────────────

describe('FillInQuestion', () => {
  beforeEach(() => {
    document.documentElement.dataset.chromeLocale = 'en';
  });

  const baseProps = {
    sentence: 'The capital of Ukraine is ___.',
    answer: 'Kyiv',
    options: ['Kyiv', 'Moscow', 'Warsaw'],
  };

  test('renders the sentence text', () => {
    const { container } = render(<FillInQuestion {...baseProps} />);
    expect(container.textContent).toContain('The capital of Ukraine is');
  });

  test('renders one chip per option', () => {
    const { container } = render(<FillInQuestion {...baseProps} />);
    expect(chipsIn(container)).toHaveLength(3);
  });

  test('renders all option texts regardless of shuffle order', () => {
    const { container } = render(<FillInQuestion {...baseProps} />);
    const texts = chipsIn(container).map((b) => b.textContent?.trim());
    expect(new Set(texts)).toEqual(new Set(['Kyiv', 'Moscow', 'Warsaw']));
  });

  test('blank zone shows placeholder text before an answer is chosen', () => {
    const { container } = render(<FillInQuestion {...baseProps} />);
    expect(blankZone(container)?.textContent).toBe('drag here');
  });

  test('no feedback is shown before an answer is chosen', () => {
    const { container } = render(<FillInQuestion {...baseProps} />);
    expect(feedback(container)).toBeNull();
  });

  test('clicking a chip fills the blank with its text', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion {...baseProps} />);

    await user.click(chipByText(container, 'Kyiv'));

    expect(blankZone(container)?.textContent).toBe('Kyiv');
  });

  test('clicking the correct chip reveals correct feedback', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion {...baseProps} />);

    await user.click(chipByText(container, 'Kyiv'));

    const fb = feedback(container);
    expect(fb).toBeInTheDocument();
    expect(fb!.getAttribute('data-correct')).toBe('true');
    expect(fb!.textContent).toContain('Correct');
  });

  test('clicking a wrong chip reveals incorrect feedback with the right answer', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion {...baseProps} />);

    await user.click(chipByText(container, 'Moscow'));

    const fb = feedback(container);
    expect(fb).toBeInTheDocument();
    expect(fb!.getAttribute('data-correct')).toBe('false');
    expect(fb!.textContent).toContain('Kyiv'); // reveals the correct answer
  });

  test('chips disappear once an answer has been submitted', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion {...baseProps} />);

    expect(chipsIn(container).length).toBeGreaterThan(0);
    await user.click(chipByText(container, 'Kyiv'));

    // After submission the chip bank unmounts — `!showResult` guard
    expect(chipsIn(container)).toHaveLength(0);
  });

  test('Try Again restores initial state', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion {...baseProps} />);

    await user.click(chipByText(container, 'Moscow'));
    expect(feedback(container)).toBeInTheDocument();

    await user.click(tryAgainBtn(container)!);

    expect(feedback(container)).toBeNull();
    expect(blankZone(container)?.textContent).toBe('drag here');
    expect(chipsIn(container).length).toBe(3);
  });

  test('handles sentences with an underscore-style blank marker', () => {
    const { container } = render(
      <FillInQuestion sentence="I ___ pizza." answer="love" options={['love']} />,
    );
    expect(container.textContent).toContain('I');
    expect(container.textContent).toContain('pizza');
  });

  test('renders without options (no chip bank)', () => {
    const { container } = render(<FillInQuestion sentence="The answer is ___." answer="42" />);
    expect(chipsIn(container)).toHaveLength(0);
    // Sentence + blank zone still present
    expect(blankZone(container)).toBeInTheDocument();
  });

  test('accepts a typed answer when no reviewed choice bank is supplied', async () => {
    const user = userEvent.setup();
    const onComplete = vi.fn();
    render(<FillInQuestion sentence="The answer is ___." answer="42" onComplete={onComplete} />);

    await user.type(screen.getByRole('textbox', { name: 'Your answer' }), '42{Enter}');

    expect(onComplete).toHaveBeenCalledTimes(1);
    expect(onComplete).toHaveBeenCalledWith(true);
    expect(feedback(document.body)).toHaveAttribute('data-correct', 'true');
  });

  test('reports chip correctness once and obeys a host answer lock', async () => {
    const user = userEvent.setup();
    const onComplete = vi.fn();
    const { container, rerender } = render(
      <FillInQuestion {...baseProps} onComplete={onComplete} />,
    );

    await user.click(chipByText(container, 'Moscow'));
    expect(onComplete).toHaveBeenCalledWith(false);

    rerender(<FillInQuestion {...baseProps} onComplete={onComplete} disabled />);
    expect(tryAgainBtn(container)).toBeDisabled();
    await user.click(tryAgainBtn(container)!);
    expect(onComplete).toHaveBeenCalledTimes(1);
  });
});

// ── FillIn wrapper (select-dropdown, multi-item) ─────────────────────────────

describe('FillIn wrapper', () => {
  beforeEach(() => {
    document.documentElement.dataset.chromeLocale = 'en';
  });

  const items = [
    { sentence: 'The sun is ___.', answer: 'yellow', options: ['yellow', 'blue'] },
    { sentence: 'Water is ___.', answer: 'wet', options: ['wet', 'dry'] },
  ];

  test('renders one row per item', () => {
    const { container } = render(<FillIn items={items} />);
    expect(container.querySelectorAll('[data-activity="fillin-row"]')).toHaveLength(2);
  });

  test('wraps everything in a fill-in activity container', () => {
    const { container } = render(<FillIn items={items} />);
    expect(container.querySelector('[data-activity="fill-in"]')).toBeInTheDocument();
  });

  test('renders one select dropdown per item', () => {
    const { container } = render(<FillIn items={items} />);
    expect(container.querySelectorAll('select')).toHaveLength(2);
  });

  test('every select has an accessible name that tells the blanks apart', () => {
    render(<FillIn items={items} />);
    expect(screen.getByRole('combobox', { name: 'Blank 1 of 2' })).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: 'Blank 2 of 2' })).toBeInTheDocument();
  });

  test('select names follow the activity language', () => {
    document.documentElement.dataset.chromeLocale = 'uk';
    render(<FillIn items={items} isUkrainian />);
    expect(screen.getByRole('combobox', { name: 'Пропуск 2 з 2' })).toBeInTheDocument();
  });

  test('renders instruction text when provided', () => {
    render(<FillIn items={items} instruction="Pick the best word" />);
    expect(screen.getByText('Pick the best word')).toBeInTheDocument();
  });

  test('renders English header label by default', () => {
    render(<FillIn items={items} />);
    expect(screen.getAllByText('Fill in the Blank').length).toBeGreaterThan(0);
  });

  test('renders Ukrainian header label when isUkrainian=true', () => {
    document.documentElement.dataset.chromeLocale = 'uk';
    render(<FillIn items={items} isUkrainian />);
    expect(screen.getAllByText('Заповніть пропуски').length).toBeGreaterThan(0);
  });

  test('Check Answers button is disabled until every item has a selection', () => {
    const { container } = render(<FillIn items={items} />);
    expect(checkButton(container)).toBeDisabled();
  });

  test('Check Answers button becomes enabled after every item is answered', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillIn items={items} />);

    const selects = [...container.querySelectorAll<HTMLSelectElement>('select')];
    await user.selectOptions(selects[0], 'yellow');
    // still disabled — only one answered
    expect(checkButton(container)).toBeDisabled();
    await user.selectOptions(selects[1], 'wet');

    expect(checkButton(container)).toBeEnabled();
  });

  test.each([
    ['en', false, 'Correct!'],
    ['uk', false, 'Правильно!'],
    ['uk', true, 'Correct!'],
  ] as const)('announces success in %s (englishOnly=%s) instead of only offering retry', async (locale, englishOnly, message) => {
    document.documentElement.dataset.chromeLocale = locale;
    const user = userEvent.setup();
    const { container } = render(<FillIn items={items} englishOnly={englishOnly} />);
    const status = screen.getByRole('status');
    expect(status).toBeEmptyDOMElement();
    const selects = screen.getAllByRole('combobox');
    await user.selectOptions(selects[0], 'yellow');
    await user.selectOptions(selects[1], 'wet');
    await user.click(checkButton(container)!);

    expect(status).toHaveTextContent(message);
    expect(status).toBeVisible();
    await user.click(tryAgainBtn(container)!);
    expect(status).toBeEmptyDOMElement();
  });

  test('identifies only wrong blanks and keeps correct answers through the next attempt', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillIn items={items} />);

    const selects = [...container.querySelectorAll<HTMLSelectElement>('select')];
    await user.selectOptions(selects[0], 'yellow'); // correct
    await user.selectOptions(selects[1], 'dry'); // wrong
    await user.click(checkButton(container)!);

    expect(screen.getByRole('status')).toHaveTextContent(/Incorrect.*2/);
    expect(selects[0]).not.toBeInvalid();
    expect(selects[1]).toBeInvalid();
    expect(screen.getByText(/The answer is: wet/)).toBeVisible();
    expect(screen.queryByText(/The answer is: yellow/)).toBeNull();

    await user.click(tryAgainBtn(container)!);
    expect(selects[0]).toHaveValue('yellow');
    expect(selects[1]).toHaveValue('');
    expect(selects[1]).not.toBeInvalid();
    expect(screen.queryByText(/The answer is: wet/)).toBeNull();
    expect(checkButton(container)).toBeDisabled();
    await user.selectOptions(selects[1], 'wet');
    await user.click(checkButton(container)!);
    expect(screen.getByRole('status')).toHaveTextContent('Correct!');
  });

  test('Try Again resets selections and hides feedback', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillIn items={items} />);

    const selects = () => [...container.querySelectorAll<HTMLSelectElement>('select')];
    await user.selectOptions(selects()[0], 'yellow');
    await user.selectOptions(selects()[1], 'wet');
    await user.click(checkButton(container)!);

    await user.click(tryAgainBtn(container)!);

    // Back to Check Answers, disabled, selections cleared
    expect(checkButton(container)).toBeDisabled();
    for (const sel of selects()) {
      expect(sel.value).toBe('');
    }
  });

  test('selects are disabled after Check Answers is pressed', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillIn items={items} />);

    const selects = [...container.querySelectorAll<HTMLSelectElement>('select')];
    await user.selectOptions(selects[0], 'yellow');
    await user.selectOptions(selects[1], 'wet');
    await user.click(checkButton(container)!);

    for (const sel of container.querySelectorAll<HTMLSelectElement>('select')) {
      expect(sel).toBeDisabled();
    }
  });
});

// ── empty-string choice (#8237) ──────────────────────────────────────────────

describe('empty-string fill-in choice', () => {
  beforeEach(() => {
    document.documentElement.dataset.chromeLocale = 'en';
  });

  test('chip: an empty option renders as a blank clickable slot with no text', () => {
    const { container } = render(
      <FillInQuestion sentence="бур___ян" answer="'" options={["'", '']} />,
    );
    const chips = chipsIn(container);
    expect(chips).toHaveLength(2);
    const blank = chips.find((c) => c.textContent?.replace(/\u00a0/g, '') === '');
    expect(blank).toBeDefined();
    expect(blank!.textContent).not.toMatch(/[A-Za-zА-Яа-яІіЇїЄєҐґ—]/);
  });

  test('chip: choosing the empty option is correct when answer is the empty string', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <FillInQuestion sentence="ден___ь" answer="" options={['ь', '']} />,
    );
    const blank = chipsIn(container).find((c) => c.textContent?.replace(/\u00a0/g, '') === '')!;
    await user.click(blank);

    expect(feedback(container)!.getAttribute('data-correct')).toBe('true');
    expect(blankZone(container)!.textContent?.replace(/\u00a0/g, '')).toBe('');
  });

  test('chip: choosing a letter is wrong when answer is the empty string', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <FillInQuestion sentence="ден___ь" answer="" options={['ь', '']} />,
    );
    await user.click(chipByText(container, 'ь'));

    expect(feedback(container)!.getAttribute('data-correct')).toBe('false');
  });

  test('list: an unanswered row is not graded as the empty answer', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <FillIn
        items={[
          { sentence: 'ден___ь', answer: '', options: ['ь', ''] },
          { sentence: "бур___ян", answer: "'", options: ["'", ''] },
        ]}
      />,
    );
    const selects = [...container.querySelectorAll<HTMLSelectElement>('select')];
    expect(checkButton(container)).toBeDisabled();
    await user.selectOptions(selects[0], selects[0].options[selects[0].options.length - 1]);
    // second row still unanswered: Check stays disabled
    expect(checkButton(container)).toBeDisabled();
  });

  test('list: an empty answer is visible, named and retained separately from an unanswered blank', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <FillIn items={[
        { sentence: 'ден___ь', answer: '', options: ['ь', ''] },
        { sentence: '___', answer: 'x', options: ['x', ''] },
      ]} />,
    );
    expect(screen.getByText(/empty.*nothing goes here/i)).toBeVisible();
    const [first, second] = screen.getAllByRole('combobox');
    for (const select of [first, second]) {
      const empty = within(select).getByRole('option', { name: /empty/i });
      expect(empty).toHaveTextContent(/empty/i);
      await user.selectOptions(select, empty);
    }
    await user.click(checkButton(container)!);
    expect(first).not.toBeInvalid();
    expect(second).toBeInvalid();
    await user.click(tryAgainBtn(container)!);
    expect(first).toHaveDisplayValue(/empty/i);
    expect(second).toHaveValue('');
    await user.selectOptions(second, 'x');
    await user.click(checkButton(container)!);
    expect(screen.getByRole('status')).toHaveTextContent('Correct!');
    expect(screen.queryByText(/The answer is:/)).toBeNull();
  });
});

describe('FillIn mode', () => {
  beforeEach(() => {
    document.documentElement.dataset.chromeLocale = 'en';
  });

  test('an item without mode still renders a select, not pressed chips', () => {
    const { container } = render(
      <FillIn items={[{ sentence: 'The sun is ___.', answer: 'yellow', options: ['yellow', 'blue'] }]} />,
    );
    expect(container.querySelectorAll('select')).toHaveLength(1);
    expect(chipsIn(container)).toHaveLength(0);
    expect(container.querySelector('input')).toBeNull();
  });

  test('a question without mode keeps coloured draggable chips', () => {
    const { container } = render(
      <FillInQuestion sentence="The capital is ___." answer="Kyiv" options={['Kyiv', 'Lviv']} />,
    );
    const chip = chipsIn(container)[0];
    expect(chip).toHaveAttribute('draggable', 'true');
    expect(chip.style.backgroundColor).not.toBe('');
    expect(chip).not.toHaveAttribute('aria-pressed');
  });

  test('form-choice chips are uniform tap buttons and show the explanation', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <FillIn
        items={[
          {
            sentence: 'Pick ___ one.',
            answer: 'the',
            options: ['the', 'a'],
            mode: 'form-choice',
            explanation: 'The sentence names it.',
          },
        ]}
      />,
    );
    expect(container.querySelector('select')).toBeNull();
    expect(container.querySelector('input')).toBeNull();
    expect(checkButton(container)).toBeUndefined();
    const chips = chipsIn(container);
    expect(chips).toHaveLength(2);
    for (const chip of chips) {
      expect(chip).toHaveAttribute('aria-pressed', 'false');
      expect(chip).not.toHaveAttribute('draggable');
      expect(chip.getAttribute('style') ?? '').not.toMatch(/background/i);
    }
    await user.click(chipByText(container, 'the'));
    expect(chipByText(container, 'the')).toHaveAttribute('aria-pressed', 'true');
    const note = container.querySelector('[data-activity="fillin-explanation"]');
    expect(note).toHaveTextContent('The sentence names it.');
    expect(note?.className).toMatch(/explanation/);
  });

  test('orthography keeps the blank inside the word and has no input', () => {
    const { container } = render(
      <FillInQuestion
        mode="orthography"
        sentence="pre___post"
        answer="x"
        options={['x', 'y']}
        explanation="After the choice."
      />,
    );
    const slot = container.querySelector('[data-orthography-slot]');
    expect(slot).toBeInTheDocument();
    expect(slot?.parentElement?.textContent).toContain('pre');
    expect(slot?.parentElement?.textContent).toContain('post');
    expect(container.querySelector('input')).toBeNull();
    expect(chipsIn(container)[0]).not.toHaveAttribute('draggable');
  });
});

// ── per-option feedback (optionWhy, #8889 A1-P3) ────────────────────────────

describe('FillInQuestion optionWhy (form-choice / orthography)', () => {
  beforeEach(() => {
    document.documentElement.dataset.chromeLocale = 'en';
  });

  const baseProps = {
    sentence: 'Pick ___ one.',
    answer: 'the',
    options: ['the', 'a', 'an'],
    mode: 'form-choice' as const,
    optionWhy: ['the is definite.', 'a is indefinite (wrong here).', 'an is for vowels.'],
  };

  test('feedback region is announced (role=status, aria-live=polite)', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion {...baseProps} />);
    await user.click(chipByText(container, 'the'));

    const fb = feedback(container);
    expect(fb).toHaveAttribute('role', 'status');
    expect(fb).toHaveAttribute('aria-live', 'polite');
  });

  test('a correct pick shows only that option\'s why', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion {...baseProps} />);
    await user.click(chipByText(container, 'the'));

    expect(container.querySelector('[data-activity="fillin-option-why"]')?.textContent).toBe('the is definite.');
    expect(container.querySelector('[data-activity="fillin-correct-why"]')).not.toBeInTheDocument();
  });

  test('a wrong pick shows the chosen option why, then the correct option why', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion {...baseProps} />);
    await user.click(chipByText(container, 'a'));

    expect(container.querySelector('[data-activity="fillin-option-why"]')?.textContent).toBe(
      'a is indefinite (wrong here).',
    );
    expect(container.querySelector('[data-activity="fillin-correct-why"]')?.textContent).toBe('the is definite.');
  });

  test('works the same in orthography mode', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <FillInQuestion
        mode="orthography"
        sentence="пре___пони"
        answer="ʼ"
        options={['ʼ', '']}
        optionWhy={['Apostrophe after a labial before я/ю/є/ї.', 'No apostrophe here.']}
      />,
    );
    await user.click(chipByText(container, ''));

    expect(container.querySelector('[data-activity="fillin-option-why"]')?.textContent).toBe('No apostrophe here.');
    expect(container.querySelector('[data-activity="fillin-correct-why"]')?.textContent).toBe(
      'Apostrophe after a labial before я/ю/є/ї.',
    );
  });

  test('without optionWhy, falls back to the single explanation (V7 content)', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <FillInQuestion
        sentence="Pick ___ one."
        answer="the"
        options={['the', 'a']}
        mode="form-choice"
        explanation="The sentence names it."
      />,
    );
    await user.click(chipByText(container, 'the'));

    const note = container.querySelector('[data-activity="fillin-explanation"]');
    expect(note).toHaveTextContent('The sentence names it.');
    expect(container.querySelector('[data-activity="fillin-option-why"]')).not.toBeInTheDocument();
    // #8889 A1-P3 finding 5: matches main exactly — no live region without optionWhy.
    const fb = container.querySelector('[data-activity="fillin-feedback"]');
    expect(fb).not.toHaveAttribute('role');
    expect(fb).not.toHaveAttribute('aria-live');
  });

  test('legacy free-typed mode (no mode prop) never gains a live region (matches main)', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <FillInQuestion sentence="Я ___ книгу." answer="читаю" explanation="1st person." />,
    );
    const input = container.querySelector('input')!;
    await user.type(input, 'читаю{Enter}');

    const fb = container.querySelector('[data-activity="fillin-feedback"]');
    expect(fb).toHaveTextContent('1st person.');
    expect(fb).not.toHaveAttribute('role');
    expect(fb).not.toHaveAttribute('aria-live');
  });
});

// ── several gaps in one sentence (#15022) ────────────────────────────────────
// Sentences and answers are copied from public B1 and B2 lessons.

describe('a sentence with two gaps', () => {
  const dates = {
    sentence: 'Реєстрація триває з ____ до ____ липня.',
    answer: "першого; п'ятнадцятого",
    options: ["першого; п'ятнадцятого", "перше; п'ятнадцяте"],
  };
  const gapsIn = (container: HTMLElement) => [...container.querySelectorAll('[data-activity="fillin-blank"]')];
  /** The sentence as it is read: plain spaces, and no menu, which is no part of it. */
  const read = (element: Element) => {
    const copy = element.cloneNode(true) as Element;
    copy.querySelectorAll('select').forEach((menu) => menu.remove());
    return copy.textContent!.replace(/\s+/g, ' ').trim();
  };
  const sentenceIn = (container: HTMLElement) => read(gapsIn(container)[0].parentElement!);

  beforeEach(() => {
    document.documentElement.dataset.chromeLocale = 'en';
  });

  test.each([['site', FillInQuestion], ['activity kit', KitFillInQuestion]] as const)(
    'plain question (%s): the text after the second gap is shown and each gap gets its part of the answer',
    async (_, Question) => {
      const user = userEvent.setup();
      const { container } = render(<Question {...dates} />);
      expect(gapsIn(container)).toHaveLength(2);
      expect(sentenceIn(container)).toBe('Реєстрація триває з drag here до drag here липня.');

      await user.click(chipByText(container, dates.answer));
      expect(sentenceIn(container)).toBe("Реєстрація триває з першого до п'ятнадцятого липня.");
      expect(feedback(container)).toHaveAttribute('data-correct', 'true');
    },
  );

  test.each(['form-choice', 'orthography'] as const)(
    'mode %s: the text after the second gap is shown and each gap gets its part of the answer',
    async (mode) => {
      const user = userEvent.setup();
      const { container } = render(<FillInQuestion {...dates} mode={mode} />);
      expect(gapsIn(container)).toHaveLength(2);
      expect(sentenceIn(container)).toBe('Реєстрація триває з до липня.');

      await user.click(chipByText(container, dates.answer));
      expect(sentenceIn(container)).toBe("Реєстрація триває з першого до п'ятнадцятого липня.");
    },
  );

  test.each([['site', FillIn], ['activity kit', KitFillIn]] as const)(
    'list (%s): the text after the second gap is shown and one menu fills both gaps',
    async (_, List) => {
      const user = userEvent.setup();
      const { container } = render(<List items={[dates]} />);
      const row = container.querySelector('[data-activity="fillin-row"]')!;
      expect(read(row)).toBe('Реєстрація триває з до липня.');
      expect(gapsIn(container)).toHaveLength(2);

      await user.selectOptions(screen.getByRole('combobox'), dates.answer);
      expect(read(row)).toBe("Реєстрація триває з першого до п'ятнадцятого липня.");
      await user.click(checkButton(container)!);
      expect(read(row)).toBe("Реєстрація триває з першого до п'ятнадцятого липня.");
    },
  );

  test.each([
    ['Я ____ машину, але ти її не ____.', 'воджу / водиш', 'Я воджу машину, але ти її не водиш.'],
    ['Команда ____ зібрала дані, ____ пояснила ризики.', 'не тільки... а й', 'Команда не тільки зібрала дані, а й пояснила ризики.'],
    ['____ чіткіше сформульовано правило, ____ менше помилок у заявках.', 'Чим, тим', 'Чим чіткіше сформульовано правило, тим менше помилок у заявках.'],
    ['Він ____ ____ листа, але не надіслав його.', 'написав був', 'Він написав був листа, але не надіслав його.'],
    // One word for both gaps, which no lesson has yet.
    ['a ____ b ____ c', 'x', 'a x b x c'],
  ])('%s is finished by “%s”', async (sentence, answer, finished) => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion sentence={sentence} answer={answer} options={[answer]} />);
    await user.click(chipByText(container, answer));
    expect(sentenceIn(container)).toBe(finished);
  });

  test('one gap keeps an answer with a comma whole', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillIn items={[{ sentence: 'Сонце вийшло____ туман розвіявся.', answer: ', і', options: [', і', 'і'], mode: 'form-choice' }]} />);
    await user.click(chipByText(container, ', і'));
    expect(gapsIn(container).map((gap) => gap.textContent)).toEqual([', і']);
  });

  test('the covered letter is counted across both gaps', () => {
    const { container } = render(
      <FillInQuestion mode="orthography" maskLetter={5} sentence="a___c___e" answer="b / d" options={['b / d', 'd / b']} />,
    );
    expect(sentenceIn(container)).toMatch(/^a\s*c\s*•$/);
  });

  test('a question without choices has one field, for the whole answer', async () => {
    const user = userEvent.setup();
    const { container } = render(<FillInQuestion sentence="Архів працює щодня ____ дев'ятої ____ сімнадцятої." answer="з; до" />);
    await user.type(screen.getByRole('textbox'), 'з; до{Enter}');
    expect(sentenceIn(container)).toBe("Архів працює щодня з дев'ятої до сімнадцятої.");
    expect(feedback(container)).toHaveAttribute('data-correct', 'true');
  });
});

test.each([['site', FillInQuestion], ['activity kit', KitFillInQuestion]] as const)(
  'plain question (%s): a long gap leaves no stray underscore, and [blank] is a gap',
  (_, Question) => {
    const { container } = render(<><Question sentence="a ____ b" answer="x" options={['x']} /><Question sentence="c [blank] d" answer="x" options={['x']} /></>);
    const [long, named] = container.querySelectorAll('[data-activity="fillin-blank"]');
    expect(long.parentElement).toHaveTextContent(/^a drag here b$/);
    expect(named.parentElement).toHaveTextContent(/^c drag here d$/);
  },
);
