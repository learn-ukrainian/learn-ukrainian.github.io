import { existsSync, readdirSync } from 'node:fs';
import type { Page } from '@playwright/test';
import { accessibility, listen, lookAt, openLesson, solve, wordsOf } from './support/a1-lesson';
import { expect, test } from './support/hardened-browser.mjs';

/** Every lesson of the A1 course in a browser (#14360). A lesson is found by its page, so a new one needs no entry here. */
const LESSONS = ['', 'preview/', 'a1/'].flatMap((folder) =>
  (existsSync(`dist/${folder}`) ? readdirSync(`dist/${folder}`) : []).filter((name) => /^a1-lesson-\d+$/.test(name)).map((name) => `/${folder}${name}/`));

for (const lesson of LESSONS) {
  // Defect class: a cut, covered, unreadable or lost part of the page, a cover without a picture, a label that is not
  // English, or an error, on a phone or on a wide screen, by day or by night.
  for (const width of [390, 1440]) {
    test(`${lesson} at ${width} px looks right by day and by night`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      const faults = await openLesson(page, lesson);
      faults.push(...(await lookAt(page)));
      for (const theme of ['light', 'dark']) {
        await page.evaluate((value) => { document.documentElement.dataset.theme = value; }, theme);
        faults.push(...(await accessibility(page)));
      }
      expect(faults).toEqual([]);
    });
  }
  // Defect class: an exercise that nobody can finish, that calls a right answer wrong or a wrong one right, that gives
  // no reason, or whose recording does not play; and a page that breaks once the answers are shown.
  for (const [answers, width] of [['right', 1440], ['wrong', 390]] as const) {
    test(`${lesson} answers a learner who is ${answers}`, async ({ page }) => {
      test.setTimeout(120_000);
      await page.setViewportSize({ width, height: 900 });
      const faults = await openLesson(page, lesson);
      if (answers === 'right') faults.push(...(await listen(page)));
      faults.push(...(await solve(page, answers === 'wrong')), ...(await lookAt(page)));
      expect(faults).toEqual([]);
    });
  }
  // Defect class: a label that follows the language of the site, although the lesson is written for English speakers.
  test(`${lesson} stays in English when the site is in Ukrainian`, async ({ page, context }) => {
    await openLesson(page, lesson);
    const english = await wordsOf(page);
    const other = await context.newPage();
    await openLesson(other, lesson, { 'lu-chrome-locale': 'uk' });
    expect(await wordsOf(other)).toBe(english);
  });
}

/** A silent recording, one tenth of a second long. */
const WAV = Buffer.concat([Buffer.from('524946466403000057415645666d74201000000001000100401f0000401f00000100080064617461200300', 'hex'), Buffer.from([0]), Buffer.alloc(800, 128)]);
const SOUND = '/audio/a1-check.wav';
/** Writes data the way Astro does. */
const encode = (value: unknown): unknown => Array.isArray(value) ? [1, value.map(encode)]
  : [0, value && typeof value === 'object' ? Object.fromEntries(Object.entries(value).map(([key, item]) => [key, encode(item)])) : value];
const QUIZ = (encode({ questions: [{
  question: 'Which word means “cat”?', options: [{ text: 'кіт', correct: true }, { text: 'кит', correct: false }],
  optionWhy: ['It has і.', 'It is a whale.'], sounds: [{ url: SOUND, text: 'кіт' }],
}] }) as [number, object])[1];
/** A small lesson with one question that works like Quiz.tsx. */
const PAGE = `<!doctype html><html lang="en" data-trail-post><head><meta charset="utf-8"><title>Hello</title><meta name="robots" content="noindex"></head>
<body><main><h1>Hello!</h1><svg role="img" aria-label="A house" width="40" height="40"><rect id="wall" width="40" height="40"/></svg><h2>One</h2>
<p id="text">The word <button data-say="${SOUND}">кіт</button> is short.</p>
<astro-island opts='{"name":"Quiz"}' props='${JSON.stringify(QUIZ)}'><div data-activity="quiz-question">
<div data-activity="quiz-options"><button>кит</button> <button>кіт</button></div></div></astro-island></main>
<script>
  const say = (url) => new Audio(url).play().catch(() => {});
  document.querySelector('[data-say]').onclick = () => say('${SOUND}');
  for (const button of document.querySelectorAll('[data-activity=quiz-options] button')) button.onclick = () => {
    const right = button.textContent === 'кіт';
    button.closest('[data-activity=quiz-question]').insertAdjacentHTML('beforeend',
      '<p data-activity="quiz-feedback" data-correct="' + right + '">' + (right ? '' : 'It is a whale. ') + 'It has і.</p>');
    say('${SOUND}');
  };
</script></body></html>`;
const add = (html: string) => (page: string) => page.replace('<h2>', `${html}<h2>`);
const swap = (old: string, fresh: string) => (page: string) => page.replace(old, fresh);

const PLANTED: [name: string, plant: (page: string) => string, fault: string | null][] = [
  ['nothing', (page) => page, null],
  ['the old design', swap(' data-trail-post', ''), 'not in the Trail Post design'],
  ['a cover without a picture', swap(' role="img"', ''), 'the cover has no picture'],
  ['a preview that search engines list', swap('noindex', 'all'), 'search engines may list'],
  ['a lost picture', add('<img src="/lost.webp" alt="A cat">'), 'the picture /lost.webp does not load'],
  ['a lost drawing', add('<svg aria-hidden="true"><use href="#lost"/></svg>'), 'the drawing #lost is missing'],
  ['a line that is too wide', add('<p style="width:2000px">Wide</p>'), 'the page scrolls sideways'],
  ['a word outside the screen', add('<p style="position:relative;left:-300px;width:200px">Gone</p>'), '“Gone” stands outside the screen'],
  ['a cut word', add('<p style="width:20px;overflow:hidden;white-space:nowrap">A long line</p>'), '“A long line” is cut'],
  ['a covered line', add('<p>Under</p><p style="position:relative;top:-34px;background:#fff">Over</p>'), '“Under” is covered by “Over”'],
  ['pale letters', add('<p style="color:#ccc;background:#fff">Pale</p>'), 'accessibility: color-contrast'],
  ['a script that breaks', add('<script>throw new Error("broken")</script>'), 'the page throws “broken”'],
  ['an error in the console', add('<script>console.error("no key")</script>'), 'the console says “no key”'],
  ['labels in Ukrainian', add('<p id="label">Quiz</p><script>if (localStorage["lu-chrome-locale"] === "uk") label.textContent = "Тест"</script>'), 'another language'],
  ['a label that is always in Ukrainian', swap('<div data-activity="quiz-question">', '<p>Оберіть</p><div data-activity="quiz-question">'), '“Оберіть” is not in the data of the exercise'],
  ['an answer without a mark', swap("data-correct=", "data-other="), 'not marked as right or wrong'],
  ['a word that does not play', swap(`onclick = () => say('${SOUND}')`, 'onclick = null'), `Listen: the recording ${SOUND} does not play`],
  ['an answer without a sound', swap(`    say('${SOUND}');\n`, ''), `right: the recording ${SOUND} does not play`],
  ['a right answer called wrong', swap("=== 'кіт'", "!== 'кіт'"), 'a right answer is called wrong'],
  ['an answer without a reason', swap("'It is a whale. '", "''"), 'the answer does not say “It is a whale.”'],
  ['an answer that says nothing', swap("'beforeend'", "'beforebegin', '') || ('"), 'nothing answers the learner'],
  ['a choice that is not there', swap('<button>кіт</button></div>', '</div>'), 'there is no “кіт” to press'],
  ['an exercise nobody can answer', swap('"Quiz"', '"Crossword"'), 'does not know how to answer it'],
];

/** Everything the lessons go through above, on the small lesson. */
async function allFaults(open: () => Promise<Page>): Promise<string[]> {
  const faults: string[] = [];
  const texts: string[] = [];
  for (const wrong of [false, true]) {
    const page = await open();
    const errors = await openLesson(page, '/preview/a1-lesson-00/', wrong ? { 'lu-chrome-locale': 'uk' } : {});
    texts.push(await wordsOf(page));
    faults.push(...(await listen(page)).map((fault) => `Listen: ${fault}`), ...(await solve(page, wrong)), ...(await lookAt(page)), ...(await accessibility(page)), ...errors);
  }
  return texts[0] === texts[1] ? faults : [...faults, 'the lesson speaks another language'];
}

for (const [name, plant, fault] of PLANTED) {
  test(`the check finds ${name}`, async ({ context }) => {
    await context.route('**/preview/a1-lesson-00/', (route) => route.fulfill({ contentType: 'text/html', body: plant(PAGE) }));
    await context.route(`**${SOUND}`, (route) => route.fulfill({ contentType: 'audio/wav', body: WAV }));
    const faults = (await allFaults(() => context.newPage())).join('\n');
    if (fault) expect(faults).toContain(fault);
    else expect(faults).toBe('');
  });
}
