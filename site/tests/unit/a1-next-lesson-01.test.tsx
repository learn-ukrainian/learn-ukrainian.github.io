import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render } from '@testing-library/react';
import { Lesson } from '../../src/trail-post/next/Lesson';
import { differences, snapshot, type Row } from '../../src/trail-post/next/compare';
import manuscript from '../../src/data/a1/next/lesson-01/page/lesson.md?raw';
import { cues } from '../../src/trail-post/next/source';

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function open(files: Record<string, string> = {}) {
  const view = render(<Lesson files={files} />);
  const select = view.getByRole('combobox');
  const visit = (n: number) => fireEvent.change(select, { target: { value: String(n) } });
  return { view, visit };
}
const find = (selector: string) => document.querySelector<HTMLElement>(selector)!;
const all = (selector: string) => Array.from(document.querySelectorAll<HTMLElement>(selector));

it('reports missing, reordered or altered manuscript lines, including feedback after each choice', () => {
  const { visit } = open();
  const states: Row[][] = [];
  const source = ['', ...manuscript.split(/\r?\n/)];
  for (const option of all('option')) {
    const page = Number(option.getAttribute('value'));
    visit(page);
    for (const button of all('button.action,button.scene')) fireEvent.click(button);
    if (page === 359 || page === 372) {
      for (let i = 1; i < (page === 372 ? 5 : 3); i++)
        fireEvent.click(all('button.action').at(-1)!);
    }
    for (const details of all('details')) details.setAttribute('open', '');
    states.push(snapshot(find('article')));
    for (const question of all('[data-question]')) {
      const n = Number(question.dataset.question);
      const buttons = [...question.querySelectorAll('button[aria-pressed]')];
      const choices = source[n + 1];
      if (choices.startsWith('Choices:')) {
        const actual = buttons.map((b) => b.textContent!.replace('▶ ', ''));
        expect(actual.sort(), 'Choices at ' + (n + 1)).toEqual(
          choices.slice(9).replaceAll('▶ ', '').split(' / ').sort(),
        );
      }
      const paths = new Set<boolean>();
      for (const button of buttons) {
        fireEvent.click(button);
        const correct = !!question.querySelector('.yes');
        paths.add(correct);
        expect(question.querySelector('[role=status]')?.textContent).toContain(
          correct ? 'Correct' : 'Try again',
        );
        states.push(snapshot(question));
      }
      expect(paths, 'Answer paths at ' + n).toEqual(new Set(n === 147 ? [true] : [false, true]));
    }
  }
  expect(differences(manuscript, states)).toEqual([]);
});

it('keeps prompts out of speech labels, image descriptions and visible text until reveal', () => {
  const { visit } = open();
  visit(372);
  expect(find('article').textContent).not.toContain(cues[379][0].spoken);
  for (let i = 0; i < 5; i++) {
    expect(document.querySelector('[data-line="391"]')).toBeNull();
    fireEvent.click(find('button.action'));
  }
  expect(find('[data-line="391"]').textContent).toContain(cues[391][0].spoken);
  visit(915);
  for (const n of [946, 947, 948, 949, 950]) {
    const prompt = find('[data-line="' + n + '"]');
    expect(prompt.textContent).not.toMatch(/[а-яіїєґ]/i);
    for (const attr of prompt.querySelectorAll('[aria-label],[title],[alt]')) {
      for (const name of ['aria-label', 'title', 'alt'])
        expect(attr.getAttribute(name) ?? '').not.toMatch(/[а-яіїєґ]/i);
    }
  }
  expect(find('article').textContent).not.toContain('The last one you');
  fireEvent.click(find('.reveal button'));
  expect(find('article').textContent).toContain('The last one you');
});

it('stops the prior clip, uses the single eye recording and never substitutes another speaker', () => {
  const playing = new Set<string>();
  vi.stubGlobal(
    'Audio',
    class {
      constructor(readonly src: string) {}
      async play() {
        playing.add(this.src);
      }
      pause() {
        playing.delete(this.src);
      }
    },
  );
  const { visit } = open({ oko: 'single-eye', kakao: 'cocoa', pryvit: 'greeting' });
  visit(1060);
  fireEvent.click(find('#line-1088 button'));
  expect([...playing]).toEqual(['cocoa']);
  fireEvent.click(find('#line-1109 button'));
  expect([...playing]).toEqual(['single-eye']);
  visit(47);
  fireEvent.click(find('#line-49 button'));
  expect([...playing]).toEqual(['greeting']);
  fireEvent.click(find('.reveal button'));
  fireEvent.click(find('#line-74 button'));
  expect([...playing]).toEqual([]);
  expect(find('.notice').textContent).toContain('still being made');
});

it('updates the video, description and writing together when changing letter', () => {
  const { visit } = open();
  visit(440);
  const alphabet = all('.alphabet button');
  fireEvent.click(alphabet[0]);
  const first = find('.card a').getAttribute('href');
  fireEvent.click(alphabet[1]);
  expect(find('.card a').getAttribute('href')).not.toBe(first);
  expect(find('.card img').getAttribute('alt')).toContain(alphabet[1].textContent);
  expect(find('.card p').textContent).toContain(alphabet[1].textContent);
  expect(all('.card')).toHaveLength(1);
});

it('restores a partially answered section and scroll offset after reference use and reopening', () => {
  const { view, visit } = open();
  visit(104);
  fireEvent.click(find('.question .choices button'));
  find('main').scrollTop = 123;
  fireEvent.scroll(find('main'));
  fireEvent.click(find('.lookup'));
  expect(find('h1').textContent).toContain('To look things up');
  view.unmount();
  open();
  fireEvent.click(find('.lookup'));
  expect(find('.question [aria-pressed=true]')).toBeTruthy();
  expect(find('main').scrollTop).toBe(123);
});

it('withholds the play cue from all picture and sign choices until a correct answer', () => {
  const { visit } = open();
  for (const page of [440, 552]) {
    visit(page);
    for (const question of all('[data-question]')) {
      const options = [...question.querySelectorAll('.choices button')];
      expect(options.length).toBeGreaterThan(1);
      expect(question.querySelector('.choices')!.textContent).not.toContain('▶');
      for (const button of options) {
        fireEvent.click(button);
        if (question.querySelector('.yes')) break;
        expect(question.querySelector('.listen')).toBeNull();
      }
      expect(question.querySelector('.response .listen')).toBeTruthy();
    }
  }
});

it('opens a private letter video only on request, and stops it on another sound or second touch', () => {
  vi.spyOn(window.navigator, 'onLine', 'get').mockReturnValue(true);
  const { visit } = open();
  visit(467);
  expect(document.querySelector('iframe')).toBeNull();
  const letter = find('#line-477 button');
  fireEvent.click(letter);
  const frame = document.querySelector('iframe');
  expect(frame?.src).toMatch(/^https:\/\/www\.youtube-nocookie\.com\/embed\/Ez95H4ibuJo\?/);
  fireEvent.click(letter);
  expect(document.querySelector('iframe')).toBeNull();
  fireEvent.click(letter);
  fireEvent.click(find('#line-471 button'));
  expect(document.querySelector('iframe')).toBeNull();
});

it('explains an offline video without requesting a remote frame', () => {
  vi.spyOn(window.navigator, 'onLine', 'get').mockReturnValue(false);
  const { visit } = open();
  visit(587);
  const letter = all('#line-591 button').at(-1)!;
  fireEvent.click(letter);
  expect(find('#line-591').textContent).toContain('internet');
  expect(document.querySelector('iframe')).toBeNull();
  fireEvent.click(letter);
  expect(find('#line-591').textContent).not.toContain('internet');
});

it('uses the same two vowel models for comparison, question, help and dictionary', () => {
  expect([cues[597][0].id, cues[598][0].id]).toEqual(['kit', 'kyt']);
  expect(cues[636][0].id).toBe(cues[1111][0].id);
  expect(cues[639].slice(0, 2).map((c) => c.id)).toEqual([cues[1110][0].id, cues[1111][0].id]);
});

it('keeps Saturday silent until the whole scene is requested, then remembers the six individual voices', () => {
  const calls: string[] = [];
  vi.stubGlobal(
    'Audio',
    class {
      constructor(readonly src: string) {}
      async play() {
        calls.push(this.src);
      }
      pause() {}
    },
  );
  const files = Object.fromEntries(
    [
      'conversation-l1-saturday',
      ...Array.from({ length: 6 }, (_, i) => 'l1-saturday-0' + (i + 1)),
    ].map((id) => [id, id]),
  );
  const { visit } = open(files);
  visit(800);
  expect(find('#line-808 button')).toBeNull();
  fireEvent.click(find('#line-837 button'));
  expect(calls).toEqual(['conversation-l1-saturday']);
  visit(839);
  visit(800);
  for (let n = 808; n <= 813; n++) fireEvent.click(find('#line-' + n + ' button'));
  expect(calls).toEqual(Object.keys(files));
});

it('offers help reading both signs before either recording gives the answer', () => {
  const { visit } = open();
  visit(839);
  for (const n of [845, 849]) {
    expect(find('[data-line="' + (n + 1) + '"]')).toBeTruthy();
    expect(find('[data-line="' + (n + 2) + '"]')).toBeNull();
  }
  for (const n of [845, 849]) {
    fireEvent.click(find('[data-line="' + n + '"]').closest('button')!);
    expect(find('[data-line="' + (n + 2) + '"]')).toBeTruthy();
  }
});

it('reads the handwritten note without naming the drink in the picture description', () => {
  const { visit, view } = open();
  visit(956);
  expect(view.queryByRole('img', { name: /cocoa/i })).toBeNull();
  expect(view.getByRole('img', { name: /Какао тут.*Тато/ })).toBeTruthy();
});

it('offers the original video link without a broken embedded player when opened from disk', () => {
  vi.spyOn(window.navigator, 'onLine', 'get').mockReturnValue(true);
  vi.stubGlobal('location', { protocol: 'file:' });
  const { visit } = open();
  visit(467);
  const letter = find('#line-477 button');
  expect(find('#line-477 a')).toBeNull();
  fireEvent.click(letter);
  expect(find('iframe')).toBeNull();
  expect(find('#line-477 a').getAttribute('href')).toBe(
    'https://www.youtube.com/watch?v=Ez95H4ibuJo',
  );
  fireEvent.click(letter);
  expect(find('#line-477 a')).toBeNull();
});

it('credits the friend greeting to the same speaker as its model and links to her page', () => {
  const friend = cues[74][0];
  expect(friend.voice).toBe(cues[49][0].voice);
  const { visit } = open();
  visit(1118);
  const credit = all('details li').find(
    (row) =>
      row.textContent?.includes(friend.spoken) &&
      row.textContent?.includes(friend.voice) &&
      row.querySelector('a')?.href === friend.source,
  );
  expect(credit).toBeTruthy();
});
