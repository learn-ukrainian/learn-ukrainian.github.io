// @vitest-environment node
/** The card and the shelf of the first real lines, rendered from the production data file. */
import React from 'react';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { getContainerRenderer } from '@astrojs/react/container-renderer';
import { loadRenderers } from 'astro:container';
import { renderToStaticMarkup } from 'react-dom/server';
import { Window } from 'happy-dom';
import { beforeAll, describe, expect, it } from 'vitest';
import FirstLine from '../../src/components/readings/FirstLine';
import { firstLines, plainText, shelfPaths, type FirstLineRecord } from '../../src/components/readings/first-lines';
import Shelf from '../../src/pages/readings/[shelf].astro';

const parse = (html: string) => {
  const { document } = new Window();
  document.write(html);
  return document;
};
const card = (id: string) => parse(renderToStaticMarkup(<FirstLine id={id} />));

describe('the card of one line', () => {
  it('a homograph shown without its stress would leave two meanings open', () => {
    const line = { stressed: 'Дніпро́ — доро́га срі́бна.', homographs: ['дорога'] };
    expect(plainText(line)).toBe('Дніпро — доро́га срібна.');
    for (const item of firstLines) {
      const shown = plainText(item).normalize('NFC').toLowerCase();
      expect(shown.replaceAll('\u0301', '')).toBe(item.text.toLowerCase());
      const marked = shown.split(/[^\p{L}\u0301'’]+/u).filter((word) => word.includes('\u0301'));
      expect(new Set(marked.map((word) => word.replaceAll('\u0301', ''))), item.id).toEqual(new Set(item.homographs));
    }
  });

  it('a cut line without its mark would pass for a whole sentence', () => {
    for (const { id, cut } of firstLines) {
      const text = card(id).querySelector('p')!.textContent.trim();
      expect([text.startsWith('[…]'), text.endsWith('[…]')], id).toEqual([cut === 'start', cut === 'end']);
    }
  });

  it('names the author, the work and the translator, and leaves out an unknown year', () => {
    const translated = card('shchastia').querySelector('figcaption')!.textContent;
    expect(translated).toContain('Григорій Сковорода · «Сад божественних пісень (пісня 21)» · XVIII століття');
    expect(translated).toContain('Валерій Шевчук');
    const line = firstLines.find(({ id }) => id === 'ridna-mova') as FirstLineRecord;
    const { year } = line;
    expect(card('ridna-mova').querySelector('figcaption')!.textContent).toMatch(/» · 1911$/);
    line.year = null;
    try {
      expect(card('ridna-mova').querySelector('figcaption')!.textContent).toMatch(/»$/);
    } finally {
      line.year = year;
    }
  });

  it('a beginner would not know who speaks, or where the line is from, if either had to be opened', () => {
    for (const { id, scene, author, work } of firstLines) {
      const figure = card(id).querySelector('figure')!;
      figure.querySelector('details')?.remove();
      expect(figure.textContent, id).toContain(scene);
      expect(figure.lastElementChild!.tagName, id).toBe('FIGCAPTION');
      expect(figure.lastElementChild!.textContent, id).toContain(`${author} · «${work}»`);
    }
  });

  it('a familiar word with another meaning would mislead without its note', () => {
    for (const { id, sense } of firstLines) {
      const note = card(id).querySelector('details');
      expect(note !== null, id).toBe(sense !== null);
      if (!note || !sense) continue;
      expect(note.hasAttribute('open'), id).toBe(false);
      expect(note.querySelector('summary')!.textContent, id).toContain(`«${sense.word}»`);
      expect(note.querySelector('p')!.textContent, id).toBe(`Here «${sense.word}»: ${sense.here}.`);
    }
  });

  it('shows a play button only for a real recording', () => {
    const line = firstLines.find(({ id }) => id === 'ya-tut') as FirstLineRecord;
    expect(card('ya-tut').querySelector('audio')).toBeNull();
    line.recording = '/audio/test.mp3';
    try {
      expect(card('ya-tut').querySelector('audio')!.getAttribute('src')).toBe('/audio/test.mp3');
    } finally {
      line.recording = null;
    }
  });

  it('fails the build on an unknown line', () => {
    expect(() => card('no-such-line')).toThrow('no-such-line');
  });
});

describe('the shelf page', () => {
  let page: ReturnType<typeof parse>;

  beforeAll(async () => {
    const container = await AstroContainer.create({ renderers: await loadRenderers([getContainerRenderer()]) });
    const route = Shelf as Parameters<typeof container.renderToString>[0];
    page = parse(await container.renderToString(route, { params: { shelf: 'first-lines' }, partial: false }));
  });

  it('is readable without JavaScript: every line is in the HTML, in lesson order, and no filter shows', () => {
    const items = [...page.querySelectorAll('[data-lesson]')];
    expect(items.map((item) => item.querySelector('figure')!.getAttribute('data-first-line'))).toEqual(
      firstLines.map(({ id }) => id),
    );
    const lessons = items.map((item) => Number(item.getAttribute('data-lesson')));
    expect(lessons).toEqual([...lessons].sort((a, b) => a - b));
    expect(items.some((item) => item.hasAttribute('hidden'))).toBe(false);
    expect(page.querySelector('[data-filter]')!.hasAttribute('hidden')).toBe(true);
  });

  it('stays unpublished before approval: no route in a normal build, and no index', () => {
    expect(shelfPaths(false, undefined)).toEqual([]);
    expect(shelfPaths(false, '0')).toEqual([]);
    expect(shelfPaths(false, '1')).toHaveLength(1);
    expect(shelfPaths(true, undefined)).toHaveLength(1);
    expect(page.querySelector('meta[name="robots"]')!.getAttribute('content')).toContain('noindex');
  });
});
