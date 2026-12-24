// Guards the import of history lessons: a lost word, stress mark, link or picture,
// and a link or map stop that leads nowhere, must stop the import.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import sharp from 'sharp';
import { describe, expect, it } from 'vitest';
import { blocksOf, validateLesson } from '../../src/trail-post/history/lesson';
import { compareWithApproved, differs } from '../../src/trail-post/history/proof';
import { lessonFrom, page } from '../helpers/history-lesson';

const OPENING =
  '<figure><img src="a.jpg" width="9" height="9" alt="А"><figcaption><a href="#gone">А</a></figcaption></figure><section id="s1">';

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

  it('says the words on a mark of the drawing, its number included', () => {
    const map = (label: string) =>
      page.replace(
        '<text>Вівтар</text>',
        '<g aria-label="' + label + '"><text>10</text><text>Вівтар</text></g>',
      );
    const spoken = (label: string) =>
      JSON.stringify(lessonFrom(map(label))).match(/aria-label=\\"([^"]*)\\"/)?.[1];
    expect(spoken('Вівтар')).toBe('10 Вівтар');
    expect(JSON.stringify(lessonFrom(map('Вівтар')))).toContain('10</text> <text');
    expect(spoken('10. Вівтар')).toBe('10 Вівтар');
    expect(spoken('Наблизити: Вівтар')).toBe('Наблизити: 10 Вівтар');
  });

  it('keeps the words that only the script of the page shows', () => {
    const moving = page
      .replace('data-at="1" data-lab="Стіна"', 'data-at="1" data-home="h7"')
      .replace('</svg>', '<g class="town h7"><text>Канів</text></g></svg>')
      .replace("var a='x';", "var home={h7:['Канів','Звідси родом майстер.']};");
    const lesson = lessonFrom(moving);
    expect(blocksOf(lesson).find((b) => b.type === 'row')).toMatchObject({ at: { stop: 'h7' } });
    expect(JSON.stringify(lesson)).toContain('Звідси родом майстер.');
    expect(differs(compareWithApproved(moving, lesson))).toBe(false);
    const unknown = page.replace("var a='x';", "var a='Ще одне речення';");
    expect(compareWithApproved(unknown, lesson).script.lost).toEqual(['Ще одне речення']);
  });

  it.each([
    ['a stress mark', 'на́пис</dt>', 'напис</dt>', 'words'],
    ['a no-break space', '&nbsp;', ' ', 'words'],
    ['a source link', 'b=2', 'b=3', 'links'],
    ['a picture description', 'Стіна з літерами', 'Стіна', 'pictures'],
    ['the target of a stop', 'href="#p1"', 'href="#s1"', 'links'],
    ['the words of a link on the map', 'До розповіді', 'До місць', 'links'],
    ['the list of contents', '<a href="#map">', '<a href="#words">', 'contents'],
  ] as const)('sees a change of %s', (_, from, to, field) => {
    expect(page).toContain(from);
    const comparison = compareWithApproved(page, lessonFrom(page.replace(from, to)));
    expect(comparison[field].lost).not.toEqual([]);
    expect(comparison[field].added).not.toEqual([]);
  });

  it.each([
    ['an unknown part', '<dl>', '<video></video><dl>', /Unknown part/],
    ['a film in a picture frame', '<figcaption>', '<video></video><figcaption>', /Unknown part/],
    [
      'a film in a paragraph of a frame',
      '<figcaption>',
      '<p><video></video></p><figcaption>',
      /Unknown/,
    ],
    ['a dead link under the opening picture', '<section id="s1">', OPENING, /target: gone/],
    ['a loaded image in a drawing', '<circle class="dot" r="2"/>', '<image/>', /one plain SVG/],
    ['a dead link', 'href="#w1"', 'href="#w9"', /Missing link target: w9/],
    ['an undrawn stop', 'class="stop" data-stop="1"', 'class="stop" data-stop="2"', /Stop not/],
    ['a repeated id', 'id="p1"', 'id="s1"', /Duplicate id: s1/],
    ['a script link', 'https://example.org/', 'javascript:x', /Markup not allowed/],
  ])('stops at %s', (_, from, to, message) => {
    expect(page).toContain(from);
    expect(() => validateLesson(lessonFrom(page.replace(from, to)))).toThrow(message);
  });
});

describe('a second import of the same lesson', () => {
  it('keeps what was set by hand and changes nothing when a picture is not the approved one', async () => {
    const folder = mkdtempSync(join(tmpdir(), 'history-import-'));
    try {
      const render = join(folder, 'draft/render');
      const saved = join(folder, 'out/wall/lesson.json');
      mkdirSync(render, { recursive: true });
      const wall = await sharp({
        create: { width: 90, height: 60, channels: 3, background: '#888' },
      })
        .jpeg()
        .toBuffer();
      const sum = (data: Buffer) => createHash('sha256').update(data).digest('hex');
      const approve = (html: string) => {
        const files = { 'draft.html': Buffer.from(html), 'wall.jpg': wall, 'a.jpg': wall };
        const sums = Object.entries(files).map(([name, data]) => sum(data) + '  ' + name);
        writeFileSync(join(render, 'SHA256SUMS'), sums.join('\n') + '\n');
        for (const [name, data] of Object.entries(files)) writeFileSync(join(render, name), data);
      };
      approve(page);
      const run = (...options: string[]) =>
        execFileSync(
          process.execPath,
          [
            'src/trail-post/history/import.ts',
            join(folder, 'draft'),
            '--slug=wall',
            '--out=' + join(folder, 'out'),
            ...options,
          ],
          { stdio: 'pipe', timeout: 30_000 },
        );

      run('--year=-3900', '--era=pine', '--cover=wall');
      const lesson = JSON.parse(readFileSync(saved, 'utf8'));
      expect(lesson).toMatchObject({
        year: -3900,
        published: false,
        cover: { file: 'wall', borrowed: true },
      });
      Object.assign(lesson, { when: 'IV тисячоліття до н. е.', until: -3001, place: ['Київ'] });
      lesson.cover.caption = 'Стіна';
      writeFileSync(saved, JSON.stringify(lesson));
      run();
      expect(JSON.parse(readFileSync(saved, 'utf8'))).toEqual(lesson);

      writeFileSync(join(render, 'wall.jpg'), 'another picture');
      const before = readFileSync(saved, 'utf8');
      expect(() => run('--year=-3950')).toThrow(/Not the approved file: wall.jpg/);
      expect(readFileSync(saved, 'utf8')).toBe(before);

      // An opening picture that the author adds or replaces is approved text. It wins.
      const opened = page.replace('<section id="s1">', OPENING.replace('#gone', '#s1'));
      approve(opened);
      run();
      expect(JSON.parse(readFileSync(saved, 'utf8')).cover).toMatchObject({ file: 'a', alt: 'А' });
      expect(() => run('--cover=wall')).toThrow(/its own opening picture/);
      approve(opened.replace('src="a.jpg"', 'src="wall.jpg"').replace('alt="А"', 'alt="Б"'));
      run();
      expect(JSON.parse(readFileSync(saved, 'utf8')).cover).toMatchObject({
        file: 'wall',
        alt: 'Б',
      });

      // It goes when the page drops it, even if the same picture stays in the lesson.
      approve(page);
      run();
      expect(JSON.parse(readFileSync(saved, 'utf8')).cover).toBeUndefined();
      run('--cover=wall');
      approve(page.replaceAll('wall.jpg', 'a.jpg'));
      expect(() => run()).toThrow(/No such picture in the lesson: wall/);
    } finally {
      rmSync(folder, { recursive: true });
    }
  }, 60_000);
});
