// Guards the import of history lessons: a lost word, stress mark, link or picture,
// and a link or map stop that leads nowhere, must stop the import.
import { describe, expect, it } from 'vitest';
import { convertPage } from '../../src/trail-post/history/convert';
import { lessonSchema, validateLesson } from '../../src/trail-post/history/lesson';
import { compareWithApproved, differs } from '../../src/trail-post/history/proof';

const page = `<!doctype html><html lang="uk"><head><style>
:root{--red:#a00} .geo .dot{fill:var(--red)} .geo .on{fill:#000} @media(max-width:9px){.geo .dot{fill:#fff}}
</style></head><body><header><nav><a href="#s1">Початок</a><a href="#map">План</a></nav></header><main>
<div class="cover"><h1>Стіна<br>з написом</h1><p class="label">Урок</p><p class="period">Київ · 1018</p></div>
<section id="s1"><h2>Напис</h2>
<div class="row" id="p1" data-at="1" data-lab="Стіна"><p>На стіні є <a class="word" href="#w1">на́пис</a> і&nbsp;дата.</p>
<aside class="note" id="n1"><span class="ref">1</span> <a href="https://example.org/?a=1&amp;b=2">Джерело</a></aside></div>
<figure class="fig"><button type="button" class="photo"><img src="wall.jpg" width="900" height="600" alt="Стіна з літерами"></button><figcaption>Світлина</figcaption></figure>
</section>
<section id="map"><h2>План</h2><div><svg class="geo" viewBox="0 0 9 9"><g class="stop" data-stop="1"><circle class="dot" r="2"/><text>Вівтар</text></g></svg>
<ol class="key"><li data-stop="1"><span class="n">1</span><strong class="nm">Стіна</strong><span class="tx">Тут напис.</span><a class="jump" href="#p1">До розповіді</a></li></ol></div></section>
<section id="words"><h2>Слова</h2><dl><dt id="w1">на́пис</dt><dd>слова на стіні</dd></dl></section>
</main><script>var a='x';</script></body></html>`;

const lessonFrom = (html: string) =>
  lessonSchema.parse({
    published: false,
    approved: { page: 'draft.html', sha256: '0'.repeat(64) },
    year: 1018,
    era: 'pine',
    ...convertPage(html),
  });

describe('import of a history lesson', () => {
  it('keeps words, stress marks, no-break spaces, notes, links and pictures', () => {
    const lesson = lessonFrom(page);
    validateLesson(lesson);
    expect(differs(compareWithApproved(page, lesson))).toBe(false);
    expect(lesson.title).toBe('Стіна з написом');
    const [text, figure] = lesson.sections[0].blocks;
    expect(text).toMatchObject({
      id: 'p1',
      at: { stop: '1', label: 'Стіна' },
      notes: [{ id: 'n1', n: '1' }],
    });
    expect(JSON.stringify(text)).toContain('на́пис</a> і\u00a0дата.');
    expect(figure).toMatchObject({
      body: [{ items: [{ file: 'wall', alt: 'Стіна з літерами', caption: 'Світлина' }] }],
    });
  });

  it('gives the drawing its own colours, from the rules that always hold', () => {
    const map = lessonFrom(page).sections[1].blocks[0];
    if (map.type !== 'map') throw new Error('Expected a map');
    expect(map.drawings[0]).toContain('fill="#a00"');
    expect(map.stops).toEqual([{ mark: '1', name: 'Стіна', html: 'Тут напис.', to: 'p1' }]);
  });

  it.each([
    ['a stress mark', 'на́пис</dt>', 'напис</dt>', 'words'],
    ['a no-break space', '&nbsp;', ' ', 'words'],
    ['a source link', 'b=2', 'b=3', 'links'],
    ['a picture description', 'Стіна з літерами', 'Стіна', 'pictures'],
    ['the target of a stop', 'href="#p1"', 'href="#s1"', 'links'],
  ] as const)('sees a change of %s', (_, from, to, field) => {
    expect(page).toContain(from);
    const comparison = compareWithApproved(page, lessonFrom(page.replace(from, to)));
    expect(comparison[field].lost).not.toEqual([]);
    expect(comparison[field].added).not.toEqual([]);
  });

  it.each([
    ['an unknown part', '<dl>', '<video></video><dl>', /Unknown part/],
    ['a dead link', 'href="#w1"', 'href="#w9"', /Missing link target: w9/],
    ['an undrawn stop', 'class="stop" data-stop="1"', 'class="stop" data-stop="2"', /Stop not/],
    ['a repeated id', 'id="p1"', 'id="s1"', /Duplicate id: s1/],
    ['a script link', 'https://example.org/', 'javascript:x', /Markup not allowed/],
  ])('stops at %s', (_, from, to, message) => {
    expect(page).toContain(from);
    expect(() => validateLesson(lessonFrom(page.replace(from, to)))).toThrow(message);
  });
});
