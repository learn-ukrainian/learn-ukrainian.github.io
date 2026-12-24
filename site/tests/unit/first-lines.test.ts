// @vitest-environment node
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { afterAll, expect, test } from 'vitest';
import FirstLine from '../../src/components/readings/FirstLine.astro';
import FirstLineShelf from '../../src/components/readings/FirstLineShelf.astro';
import { lineOf, lines, plainText, publicLines } from '../../src/components/readings/first-lines';
import TestPage from '../../src/pages/preview/first-lines.astro';
import { getStaticPaths } from '../../src/pages/readings/[shelf].astro';

const window = new Window();
afterAll(() => window.happyDOM.abort());

async function card(lesson: number) {
  const container = await AstroContainer.create();
  window.document.body.innerHTML = await container.renderToString(FirstLine, { props: { lesson } });
  return window.document.body;
}
const words = (element: { textContent: string | null } | null) =>
  element?.textContent?.replace(/\s+/g, ' ').trim();

test('a lesson shows its own line, and a lesson without one shows nothing (defect class: line_of_another_lesson)', async () => {
  const four = await card(4);
  expect(words(four.querySelector('blockquote'))).toBe('Я тут.');
  expect([...four.querySelectorAll('figcaption > *')].map(words)).toEqual([
    'Ліна Костенко',
    '«Сніг у Флоренції», 1987',
  ]);
  expect(four.querySelector('input')).toBeNull();
  expect((await card(5)).children).toHaveLength(0);
});

test('every line keeps its words, its cut, its note and its translator (defect class: card_drops_or_changes_a_field)', async () => {
  for (const line of lines) {
    const body = await card(line.lesson);
    const plain = words(body.querySelector('.plain'))!;
    const bare = plain.replaceAll('\u0301', '');
    const cut = { start: `[…] ${line.text}`, end: `${line.text} […]` };
    expect(bare).toBe(line.cut ? cut[line.cut] : line.text);
    // The switch is there exactly when it would change something.
    const changes = plainText(line) !== line.stressed;
    expect(Boolean(body.querySelector('input'))).toBe(changes);
    if (changes) expect(words(body.querySelector('.marked'))).toContain(line.stressed);
    expect(body.querySelector('.sense b')?.textContent).toBe(
      line.sense ? `«${line.sense.word}»` : undefined,
    );
    expect(words(body.querySelector('details p'))).toBe(line.scene);
    if (line.translator)
      expect(words(body.querySelector('figcaption'))).toContain(
        `Modern Ukrainian by ${line.translator}`,
      );
    // Ukrainian words inside an English note are read out in Ukrainian.
    for (const part of body.querySelectorAll('.sense [lang=uk]'))
      expect(part.textContent).toMatch(/^«[^»]+»$/);
  }
});

test('without stress marks only a word with a double keeps its mark (defect class: ambiguous_word_unmarked)', () => {
  expect(plainText(lineOf(98)!)).toBe('Дніпро — доро́га срібна.');
  expect(plainText(lineOf(36)!)).toBe("Разом всі їдять і п'ють.");
});

test('a play button appears only for a real recording (defect class: button_without_a_sound)', async () => {
  const line = lineOf(4)!;
  const before = line.recording;
  try {
    line.recording = null;
    expect((await card(4)).querySelector('audio')).toBeNull();
    line.recording = { src: '/audio/readings/test.mp3', reader: 'Test Reader' };
    const body = await card(4);
    expect(body.querySelector('audio[controls]')?.getAttribute('src')).toBe(line.recording.src);
    expect(words(body.querySelector('.recording'))).toBe('Read by Test Reader');
  } finally {
    line.recording = before;
  }
});

test('the shelf holds the lines of public lessons only and stays away while there are none (defect class: hidden_line_published)', async () => {
  expect(publicLines([]).length).toBe(0);
  expect(getStaticPaths()).toHaveLength(publicLines().length ? 1 : 0);
  // Lesson 5 has no line. The order is that of the course, not that of the list.
  const shown = publicLines([25, 5, 4]);
  const container = await AstroContainer.create();
  const html = await container.renderToString(FirstLineShelf, { props: { lines: shown } });
  const cards = [...html.matchAll(/data-first-line="([^"]+)"/g)].map(([, id]) => id);
  expect(cards).toEqual(['ya-tut', 'babusiu']);
});

test('the test page shows every line and stays out of search engines (defect class: hidden_page_indexed)', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(TestPage);
  expect(html.match(/data-first-line=/g)).toHaveLength(lines.length);
  expect(html).toContain('<meta name="robots" content="noindex, nofollow"');
});
