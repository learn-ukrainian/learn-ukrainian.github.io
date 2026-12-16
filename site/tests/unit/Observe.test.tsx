import React from 'react';
import { describe, test, expect } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { evaluate } from '@mdx-js/mdx';
import * as runtime from 'react/jsx-runtime';
import { readFileSync } from 'node:fs';
import Observe, { ObserveActivity } from '@site/src/components/Observe';
import Classify from '@site/src/components/Classify';
import LetterGrid from '@site/src/components/LetterGrid';
import PhraseTable from '@site/src/components/PhraseTable';

const instruction = 'Compare the examples.';
const examples = ['first', 'second'];

function expectInstruction(container: HTMLElement) {
  const text = screen.getByText(instruction, { selector: 'strong' });
  expect(text.tagName).toBe('STRONG');
  expect(text.parentElement?.tagName).toBe('P');
  expect(text.parentElement?.className).toContain('instruction');
  expect(container.querySelectorAll('p[class*="instruction"]')).toHaveLength(1);
}

describe('Observe instructions', () => {
  test('named activity displays its instruction above the examples', () => {
    const { container } = render(<ObserveActivity examples={examples} instruction={instruction} />);
    expectInstruction(container);
    expect(container.textContent?.indexOf(instruction)).toBeLessThan(container.textContent!.indexOf('first'));
  });

  test('default wrapper forwards the instruction with examples and prompt', () => {
    const { container } = render(<Observe examples={examples} instruction={instruction} prompt="Notice the pattern." />);
    expectInstruction(container);
    expect(screen.getByText('Notice the pattern.')).toBeInTheDocument();
    expect(screen.getByText('first')).toBeInTheDocument();
  });

  test('children wrapper displays the instruction once', () => {
    const { container } = render(<Observe instruction={instruction}><div>Child content</div></Observe>);
    expectInstruction(container);
    expect(screen.getByText('Child content')).toBeInTheDocument();
  });

  test.each([undefined, ''])('omits the instruction paragraph for %s', (value) => {
    const { container } = render(<Observe examples={examples} instruction={value} />);
    expect(container.querySelector('p[class*="instruction"]')).toBeNull();
    expect(screen.getByText('first')).toBeInTheDocument();
  });

  test('renders instruction text without interpreting HTML', () => {
    const text = '<img src=x onerror=alert("instruction")>';
    const { container } = render(<Observe examples={examples} instruction={text} />);
    expect(screen.getByText(text)).toBeInTheDocument();
    expect(container.querySelector('img')).toBeNull();
  });

  test('compiles and renders the Observe MDX fixture page with a visible instruction', async () => {
    const source = readFileSync('tests/fixtures/observe-instruction.mdx', 'utf8');
    const { default: Page } = await evaluate(source, { ...runtime });
    const { container } = render(<Page components={{ Observe }} />);
    expectInstruction(container);
    expect(screen.getByText('Observe instruction fixture')).toBeInTheDocument();
    expect(screen.getByText('first')).toBeInTheDocument();
    expect(screen.getByText('Notice the pattern.')).toBeInTheDocument();
  });
});

describe('Observe practice', () => {
  test('closing reading never exposes a model, cue or bounded player before the single Check', () => {
    const credit = { text: 'Audio: Speaker, Publisher', url: 'https://example.test/credit' };
    const audio = { src: 'https://example.test/word.mp3', credit, audioStart: 0, audioEnd: 0.65 };
    const row = { closingRead: true, afterCheck: true, audio };
    const { container } = render(
      <Observe examples={['Word (meaning)', 'Sound cue']} prompt="Retry."
        practice={[row, { ...row, guided: true, audio: { ...audio, audioStart: 2, audioEnd: 3 } }]}
        isUkrainian={false} />,
    );
    expect(container.querySelector('audio, a, [data-activity="practice-model"]')).toBeNull();
    expect(screen.queryByRole('button', { name: /Play clip/ })).toBeNull();
    expect(screen.queryByText('Retry.')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    expect(screen.getByText('Word (meaning)')).toBeInTheDocument();
    expect(screen.getByText('Sound cue')).toBeInTheDocument();
    expect(screen.getByText('Retry.')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /Play clip/ })).toHaveLength(2);
    expect(screen.getAllByRole('link').map(a => a.getAttribute('href'))).toEqual([
      credit.url + '#t=0,0.65', credit.url + '#t=2,3',
    ]);
  });

  // Defect class: a practice model (the printed answer) renders before the learner's check action,
  // or a task loses its in-place credited clip.
  test('practice items keep each model hidden until checked', () => {
    const practice = [
      { guided: true, audio: { src: '/audio/a1/letter-a.mp3', credit: { text: 'Audio: Speaker, Publisher', url: 'https://example.test/credit' } } },
      {},
    ];
    const { container } = render(
      <Observe examples={['А а', 'ма']} practice={practice} instruction={instruction} prompt="Compare." isUkrainian={false} />,
    );
    expect(screen.getByText('Practice')).toBeInTheDocument();
    expect(screen.queryByText('А а')).toBeNull();
    expect(screen.queryByText('ма')).toBeNull();
    expect(container.querySelectorAll('[data-activity="practice-model"]')).toHaveLength(0);
    const audio = container.querySelectorAll('[data-activity="practice-clip"] audio');
    expect(audio).toHaveLength(1);
    expect(audio[0].getAttribute('src')).toBe('/audio/a1/letter-a.mp3');
    expect(screen.getByRole('link', { name: 'Audio: Speaker, Publisher' }).getAttribute('href')).toBe('https://example.test/credit');

    fireEvent.click(screen.getAllByRole('button', { name: 'Check' })[0]);
    expect(screen.getByText('А а')).toBeInTheDocument();
    expect(screen.queryByText('ма')).toBeNull();
    expect(screen.getAllByRole('button', { name: 'Check' })).toHaveLength(1);
  });

  test('test_blind_practice_credit_hidden_until_check', () => {
    const credit = { text: 'Audio: Speaker, Publisher', url: 'https://example.test/credit' };
    const audio = { src: '/audio/a1/letter-a.mp3', credit };
    render(
      <Observe
        examples={['first', 'second', 'third']}
        practice={[{ audio }, { audio, guided: false }, { audio, guided: true, afterCheck: true }]}
        isUkrainian={false}
      />,
    );
    const [first, second, third] = screen.getAllByRole('listitem').map(row => within(row));
    const name = credit.text;
    expect(first.queryByRole('link', { name })).toBeNull();
    expect(second.queryByRole('link', { name })).toBeNull();
    expect(first.getByLabelText('Clip 1')).toHaveAttribute('src', audio.src);

    fireEvent.click(first.getByRole('button', { name: 'Check' }));
    expect(first.getByText('first')).toBeInTheDocument();
    expect(first.getByRole('link', { name })).toHaveAttribute('href', credit.url);
    expect(second.queryByRole('link', { name })).toBeNull();

    fireEvent.click(second.getByRole('button', { name: 'Check' }));
    expect(second.getByText('second')).toBeInTheDocument();
    expect(second.getByRole('link', { name })).toHaveAttribute('href', credit.url);

    // An after-Check comparison clip: no player, credit or model until the learner checks, then all three.
    expect(third.queryByLabelText('Clip 3')).toBeNull();
    expect(third.queryByRole('link', { name })).toBeNull();
    expect(third.queryByText('third')).toBeNull();
    fireEvent.click(third.getByRole('button', { name: 'Check' }));
    expect(third.getByText('third')).toBeInTheDocument();
    expect(third.getByLabelText('Clip 3')).toHaveAttribute('src', audio.src);
    expect(third.getByRole('link', { name })).toHaveAttribute('href', credit.url);
  });
});

describe('sibling instruction contracts', () => {
  test('classify displays its instruction', () => {
    const { container } = render(<Classify categories={[{ label: 'First', items: ['A'] }]} instruction={instruction} />);
    expectInstruction(container);
  });

  test('letter-grid displays its instruction', () => {
    const { container } = render(<LetterGrid letters={[{ upper: 'A', lower: 'a' }]} instruction={instruction} />);
    expectInstruction(container);
  });

  test('phrase-table displays its instruction', () => {
    const { container } = render(<PhraseTable groups={[{ label: 'First', phrases: [{ phrase: 'Hello' }] }]} instruction={instruction} />);
    expectInstruction(container);
  });
});
