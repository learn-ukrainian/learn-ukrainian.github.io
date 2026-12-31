import { existsSync, readdirSync, readFileSync } from 'node:fs';
import type { Page } from '@playwright/test';
import { accessibility, listen, lookAt, openLesson, solve, wordsOf } from './support/a1-lesson';
import { expect, test } from './support/hardened-browser.mjs';

const isRedirectStub = (filePath: string) =>
  existsSync(filePath) && /http-equiv\s*=\s*["']?refresh/i.test(readFileSync(filePath, 'utf8').slice(0, 1024));

/** Every lesson of the A1 course in a browser (#14360). A lesson is found by its page, so a new one needs no entry here. */
const LESSONS = ['', 'preview/', 'a1/'].flatMap((folder) =>
  (existsSync(`dist/${folder}`) ? readdirSync(`dist/${folder}`) : [])
    .filter((name) => (folder === 'a1/' ? /^(?:a1-)?lesson-\d+$/.test(name) : /^a1-lesson-\d+$/.test(name)))
    .filter((name) => !isRedirectStub(`dist/${folder}${name}/index.html`))
    .map((name) => `/${folder}${name}/`),
);


/** Place, pictures and both themes at one width. */
async function lookAround(page: Page, width: number): Promise<string[]> {
  await page.setViewportSize({ width, height: 900 });
  const faults = await lookAt(page);
  for (const theme of ['dark', 'light']) {
    await page.evaluate((value) => { document.documentElement.dataset.theme = value; }, theme);
    faults.push(...(await accessibility(page)));
  }
  return faults.map((fault) => `${width} px: ${fault}`);
}

for (const lesson of LESSONS) {
  // Two visits, because opening a lesson is the slow part. Defect classes: a cut, covered, unreadable or lost part of
  // the page, a cover without a picture, a label that is not English or follows the language of the site, an error; an
  // exercise that nobody can finish, that calls a right answer wrong or a wrong one right, that gives no reason, or
  // whose recording does not play; a button “Play the conversation” that is silent, plays another recording or plays more
  // than its own; and a page that breaks once the answers are shown.
  test(`${lesson} looks right, stays in English and answers every learner`, async ({ page, context }) => {
    test.setTimeout(180_000);
    await page.setViewportSize({ width: 1440, height: 900 });
    const errors = await openLesson(page, lesson);
    if (!lesson.startsWith('/preview/')) await expect(page.locator('meta[name="robots"]')).toHaveCount(0);
    const faults = [...(await lookAround(page, 1440)), ...(await lookAround(page, 320)), ...(await lookAround(page, 390))];
    const english = await wordsOf(page);
    await page.setViewportSize({ width: 1440, height: 900 });
    faults.push(...(await listen(page)), ...(await solve(page, false)), ...(await lookAt(page)), ...errors);
    await page.close();

    const phone = await context.newPage();
    await phone.setViewportSize({ width: 390, height: 900 });
    const phoneErrors = await openLesson(phone, lesson, { 'lu-chrome-locale': 'uk' });
    if ((await wordsOf(phone)) !== english) faults.push('the lesson speaks another language when the site is in Ukrainian');
    faults.push(...(await solve(phone, true)), ...(await lookAt(phone)), ...phoneErrors);
    expect(faults).toEqual([]);
  });
}

if (existsSync('dist/a1/index.html') && existsSync('dist/a1/lesson-01/index.html')) {
  test('/a1/ public entrance renders cleanly at 390/1440 px day and night and links to lesson 1 and /a1-v1/ (defect class: a1_entrance_broken_layout_or_missing_links)', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('console', (message) => {
      if (message.type() === 'error' && !message.text().includes('net::ERR_')) errors.push(message.text());
    });
    await page.goto('/a1/', { timeout: 20_000 });
    await page.evaluate(() => document.fonts.ready);
    const faults = [...(await lookAround(page, 1440)), ...(await lookAround(page, 390)), ...errors];
    expect(faults).toEqual([]);
    await expect(page.locator('meta[name="robots"]')).toHaveCount(0);
    await expect(page.locator('[data-for="new"] a.start')).toHaveAttribute('href', '/a1/lesson-01/');
    await expect(page.locator('main a[href="/a1-v1/"]')).toHaveCount(1);
    // The first unit without a public lesson: which one that is changes with every new lesson.
    const closed = page.locator('details.coming').first();
    await closed.locator('summary').click();
    await expect(closed).toHaveAttribute('open', '');
  });
}

/** A silent recording, one tenth of a second long. */
const WAV = Buffer.concat([Buffer.from('524946466403000057415645666d74201000000001000100401f0000401f00000100080064617461200300', 'hex'), Buffer.from([0]), Buffer.alloc(800, 128)]);
const SOUND = '/audio/a1-check.wav';
/** The recordings of three whole conversations: above a table, in a `talk` and in an `order` exercise. */
const [TABLE, TALK, ORDER] = ['table', 'talk', 'order'].map((name) => `/audio/a1-${name}.wav`);
/** Writes data the way Astro does. */
const encode = (value: unknown): unknown => Array.isArray(value) ? [1, value.map(encode)]
  : [0, value && typeof value === 'object' ? Object.fromEntries(Object.entries(value).map(([key, item]) => [key, encode(item)])) : value];
const props = (data: object) => JSON.stringify((encode(data) as [number, object])[1]);
const QUIZ = props({ questions: [{
  question: 'Which word means “cat”?', options: [{ text: 'кіт', correct: true }, { text: 'кит', correct: false }],
  optionWhy: ['It has і.', 'It is a whale.'], sounds: [{ url: SOUND, text: 'кіт' }],
}] });
/** A small lesson: a question that works like Quiz.tsx, and three conversations that work like SayWord.tsx and Order.tsx. */
const PAGE = `<!doctype html><html lang="en" data-trail-post><head><meta charset="utf-8"><title>Hello</title><meta name="robots" content="noindex"></head>
<body><main><nav data-trail><button id="place"></button></nav><h1>Hello!</h1><svg role="img" aria-label="A house" width="40" height="40"><rect id="wall" width="40" height="40"/></svg><h2>One</h2>
<p id="text">The word <button data-say="${SOUND}">кіт</button> is short.</p>
<astro-island opts='{"name":"Quiz"}' props='${QUIZ}'><div data-activity="quiz-question">
<div data-activity="quiz-options"><button>кит</button> <button>кіт</button></div></div></astro-island>
<astro-island opts='{"name":"WholeConversation"}' props='${props({ url: TABLE, text: 'Hi! Bye!' })}'><button data-whole="${TABLE}">Play the conversation</button></astro-island>
<astro-island opts='{"name":"DialogueBox"}' props='${props({ conversation: { url: TALK, text: 'Hi! Bye!' } })}'><button data-whole="${TALK}">Play the conversation</button></astro-island>
<astro-island opts='{"name":"Order"}' props='${props({ items: ['Bye!', 'Hi!'], correct_order: [1, 0], conversation: { url: ORDER, text: 'Hi! Bye!' } })}'>
<div data-activity="order-available"><button>Bye!</button> <button>Hi!</button></div><button id="check">Check</button></astro-island></main>
<script>const say = (url) => new Audio(url).play().catch(() => {});</script>
<script>
  place.textContent = 'Part ' + performance.now();
  document.querySelector('[data-say]').onclick = () => say('${SOUND}');
  for (const button of document.querySelectorAll('[data-activity=quiz-options] button')) button.onclick = () => {
    const right = button.textContent === 'кіт';
    button.closest('[data-activity=quiz-question]').insertAdjacentHTML('beforeend',
      '<p data-activity="quiz-feedback" data-correct="' + right + '">' + (right ? '' : 'It is a whale. ') + 'It has і.</p>');
    say('${SOUND}');
  };
</script>
<script>
  document.addEventListener('click', ({ target }) => { if (target.dataset.whole) say(target.dataset.whole); });
  const lines = [];
  for (const line of document.querySelectorAll('[data-activity=order-available] button')) line.onclick = () => { lines.push(line.textContent); };
  check.onclick = () => {
    const right = lines[0] === 'Hi!';
    check.insertAdjacentHTML('afterend', '<div data-activity="order-feedback" data-correct="' + right + '">'
      + (right ? 'Yes! <button data-whole="${ORDER}">Play the conversation</button>' : 'No.') + '</div>');
  };
</script></body></html>`;
const add = (html: string) => (page: string) => page.replace('<h2>', `${html}<h2>`);
const swap = (old: string, fresh: string) => (page: string) => page.replace(old, fresh);

type Plant = [name: string, plant: (page: string) => string, fault: string];
/** Faults that do not disturb each other share a page: opening it is the slow part. */
const PLANTED: Record<string, Plant[]> = {
  'nothing in a good lesson': [],
  'what a reader sees': [
    ['the old design', swap(' data-trail-post', ''), 'not in the Trail Post design'],
    ['a preview that search engines list', swap('noindex', 'all'), 'search engines may list'],
    ['a lost picture', add('<img src="/lost.webp" alt="A cat">'), 'the picture /lost.webp does not load'],
    ['a lost drawing', add('<svg aria-hidden="true"><use href="#lost"/></svg>'), 'the drawing #lost is missing'],
    ['a line that is too wide', add('<p style="width:2000px">Wide</p>'), 'the page scrolls sideways'],
    ['a word outside the screen', add('<p style="position:relative;left:-300px;width:200px">Gone</p>'), '“Gone” stands outside the screen'],
    ['a cut word', add('<p style="width:20px;overflow:hidden;white-space:nowrap">A long line</p>'), '“A long line” is cut'],
    ['a covered line', add('<p>Under</p><p style="position:relative;top:-34px;background:#fff">Over</p>'), '“Under” is covered by “Over”'],
    ['pale letters', add('<p style="color:#ccc;background:#fff">Pale</p>'), 'accessibility: color-contrast'],
    ['a night picture without words', add('<style>#night{display:none}[data-theme=dark] #night{display:block}</style><img id="night" src="data:,">'), 'accessibility: image-alt'],
    ['a script that breaks', add('<script>throw new Error("broken")</script>'), 'the page throws “broken”'],
    ['an error in the console', add('<script>console.error("no key")</script>'), 'the console says “no key”'],
    ['labels in Ukrainian', add('<p id="label">Quiz</p><script>if (localStorage["lu-chrome-locale"] === "uk") label.textContent = "Тест"</script>'), 'another language'],
    ['a label that is always in Ukrainian', swap('<div data-activity="quiz-question">', '<p>Оберіть</p><div data-activity="quiz-question">'), '“Оберіть” is not in the data of the exercise'],
    ['a right answer called wrong', swap("=== 'кіт'", "!== 'кіт'"), 'a right answer is called wrong'],
  ],
  'what an answer lacks': [
    ['a word that nobody can press', swap('<button data-say', '<button style="pointer-events:none" data-say'), 'Listen: “кіт” cannot be pressed'],
    ['a cover without a picture', swap(' role="img"', ''), 'the cover has no picture'],
    ['a word that does not play', swap(`onclick = () => say('${SOUND}')`, 'onclick = null'), `Listen: the recording ${SOUND} does not play`],
    ['an answer without a sound', swap(`    say('${SOUND}');\n`, ''), `right: the recording ${SOUND} does not play`],
    ['an answer without a mark', swap("data-correct=", "data-other="), 'not marked as right or wrong'],
    ['an answer without a reason', swap("'It is a whale. '", "''"), 'the answer does not say “It is a whale.”'],
  ],
  'what a conversation lacks': [
    ['a conversation that stays silent', swap(`data-whole="${TABLE}"`, 'data-whole=""'),
      `WholeConversation, part 2 of the page, answered right: “Play the conversation” plays nothing, not just ${TABLE}`],
    ['a conversation of another part', swap(`data-whole="${TALK}"`, `data-whole="${TABLE}"`),
      `DialogueBox, part 3 of the page, answered right: “Play the conversation” plays ${TABLE}, not just ${TALK}`],
    ['a line that plays with the conversation', swap('Yes! <button', `Yes! <button onclick="say(this.dataset.line)" data-line="${SOUND}"`),
      `Order, part 4 of the page, answered right: “Play the conversation” plays ${SOUND} and ${ORDER}, not just ${ORDER}`],
  ],
  'an answer that says nothing': [
    ['an answer that says nothing', swap("'beforeend'", "'beforebegin', '') || ('"), 'nothing answers the learner'],
  ],
  'a choice that is not there': [
    ['a choice that is not there', swap('<button>кіт</button></div>', '</div>'), 'there is no “кіт” to press'],
    ['a conversation without its button', swap(`<button data-whole="${TABLE}">Play the conversation</button>`, ''), 'there is no “Play the conversation” to press'],
  ],
  'an exercise nobody can answer': [
    ['an exercise nobody can answer', swap('"Quiz"', '"Crossword"'), 'does not know how to answer it'],
  ],
};

/** Everything the lessons go through above, on the small lesson. */
async function allFaults(open: () => Promise<Page>): Promise<string[]> {
  const faults: string[] = [];
  const texts: string[] = [];
  for (const wrong of [false, true]) {
    const page = await open();
    const errors = await openLesson(page, '/preview/a1-lesson-00/', wrong ? { 'lu-chrome-locale': 'uk' } : {});
    texts.push(await wordsOf(page));
    faults.push(...(await listen(page)).map((fault) => `Listen: ${fault}`), ...(await solve(page, wrong)), ...(await lookAround(page, wrong ? 390 : 1440)), ...errors);
  }
  return texts[0] === texts[1] ? faults : [...faults, 'the lesson speaks another language'];
}

for (const [group, plants] of Object.entries(PLANTED)) {
  test(`the check finds ${group}`, async ({ context }) => {
    const planted = plants.reduce((html, [name, plant]) => {
      const changed = plant(html);
      expect(changed, `${name} is planted`).not.toBe(html);
      return changed;
    }, PAGE);
    await context.route('**/preview/a1-lesson-00/', (route) => route.fulfill({ contentType: 'text/html', body: planted }));
    await context.route('**/audio/a1-*.wav', (route) => route.fulfill({ contentType: 'audio/wav', body: WAV }));
    const faults = (await allFaults(() => context.newPage())).join('\n');
    if (!plants.length) expect(faults).toBe('');
    for (const [name, , fault] of plants) expect.soft(faults, name).toContain(fault);
  });
}
