// @vitest-environment node
import { getContainerRenderer } from '@astrojs/react';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { loadRenderers } from 'astro:container';
import { expect, test } from 'vitest';
import type { Lesson } from '@site/src/trail-post/lesson/lesson';
import LessonPage from '@site/src/trail-post/lesson/LessonPage.astro';

const sound = (text: string, name: string) => ({ text, url: `/audio/${name}.mp3` });
const row = (key: string) => ['Nina', `{${key}}`, 'English'];
const lesson: Lesson = {
  number: 4,
  title: 'Juice',
  description: 'A lesson for a test',
  cover: { scene: { svg: '', width: 4, height: 3, alt: 'nothing' }, lead: 'Juice', text: [] },
  parts: [{ id: 'shop', title: 'Shop', blocks: [
    { table: [row('ask')] },
    { p: 'She points.' },
    { table: [row('answer')], conversation: sound('Де сік? Сік там.', 'whole') },
    { p: 'They leave.' },
  ] }],
  credits: { title: 'Voices', text: [] },
  sounds: { ask: sound('Де сік?', 'ask'), answer: sound('Сік там.', 'answer') },
};

/** What a learner meets in the part, in the order of the page: the buttons by their recordings, and the text between them. */
async function order(change: Partial<Lesson>): Promise<string[]> {
  const container = await AstroContainer.create({ renderers: await loadRenderers([getContainerRenderer()]) });
  const page = await container.renderToString(LessonPage, { props: { lesson: { ...lesson, ...change }, path: '/a1/lesson-04/' } });
  const part = page.slice(page.indexOf('<section id="shop"'), page.indexOf('</section>', page.indexOf('<section id="shop"')));
  return [...part.matchAll(/data-say="\/audio\/(\w+)\.mp3"|(She points|They leave)/g)].map(([, name, text]) => name ?? text);
}

test('defect class: with linesFirst the whole conversation stands before one of its lines, or not directly below its last table', async () => {
  expect(await order({ linesFirst: true })).toEqual(['ask', 'She points', 'answer', 'whole', 'They leave']);
}, 30_000);

test('defect class: a lesson that is not reworked yet changes its order', async () => {
  expect(await order({})).toEqual(['ask', 'She points', 'whole', 'answer', 'They leave']);
}, 30_000);
