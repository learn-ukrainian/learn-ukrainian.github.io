import sharp from 'sharp';
import { createHash } from 'node:crypto';
import { AxeBuilder } from '@axe-core/playwright';
import { existsSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import type { Locator, Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';
import { buildFirstReading, standaloneReading } from './support/first-reading.mjs';

const voices = 'src/trail-post/reader/first-words/voice/';
const sha = (data: Buffer) => createHash('sha256').update(data).digest('hex');
const recording = (name: string) => sha(readFileSync(voices + name + '.mp3'));
const dictionary = {
  'ма́ма': 'mom', 'та́то': 'dad', 'тут': 'here', 'там': 'there', 'так': 'yes',
  'ко́ма': 'comma', 'а́том': 'atom', 'мак': 'poppy', 'кут': 'corner',
};
const plain = (word: string) => word.replace(/\u0301/g, '').toLowerCase();

test.describe('A1 first reading in isolation', () => {
  test.describe.configure({ mode: 'default' });
  let project: string;
  const files = new Map<string, string>();
  test.beforeAll(() => {
    test.setTimeout(120_000);
    project = buildFirstReading();
    const dist = join(project, 'site/dist');
    for (const file of readdirSync(dist, { recursive: true, encoding: 'utf8' })) {
      if (/\.(?:html|css|js|mp3|svg|woff2?)$/.test(file)) {
        files.set('/' + file.replace(/index\.html$/, ''), join(dist, file));
      }
    }
  });
  test.afterAll(() => {
    if (project) rmSync(project, { recursive: true });
  });
  test.beforeEach(async ({ page, baseURL }) => {
    await page.route(
      (url) => url.origin === baseURL && files.has(url.pathname),
      route => route.fulfill({ path: files.get(new URL(route.request().url()).pathname)! }),
    );
    await page.goto('/');
  });

  test('the draft leaks into no public route or existing lesson', async ({ page }) => {
    await expect(page.locator('meta[name=robots]')).toHaveAttribute('content', 'noindex, nofollow');
    const title = await page.locator('h1').innerText();
    expect(existsSync('src/pages/first-reading.astro')).toBe(false);
    for (const file of readdirSync('dist', { recursive: true, encoding: 'utf8' })) {
      if (/\.(?:html|json|xml|md)$/.test(file)) {
        expect(readFileSync(join('dist', file), 'utf8').includes(title), file).toBe(false);
      }
    }
  });

  test('learner content is never folded, and teacher notes stay outside the lesson flow', async ({ page }) => {
    await expect(page.locator('main details')).toHaveCount(1);
    await expect(page.locator('main details')).toHaveId('teacher');
    await expect(page.locator('.tp-reader > :last-child')).toHaveId('teacher');
    // The only text a learner cannot see yet is the reply to an answer they have not given.
    const hidden = await page.locator('.tp-reader > section *').evaluateAll(nodes => nodes
      .filter(node => node instanceof HTMLElement && !node.checkVisibility() && node.textContent!.trim())
      .filter(node => !node.closest('[data-choice] > [hidden], [data-tiles] > [hidden], [data-restart], [data-typing] > [hidden], :disabled'))
      .map(node => node.outerHTML.slice(0, 120)));
    expect(hidden).toEqual([]);
    // Every in-page link must land on a heading the learner can see.
    for (const link of await page.locator('main a[href^="#"]').all()) {
      await expect(page.locator((await link.getAttribute('href'))!)).toBeVisible();
    }
    // Source jargon and tool names belong in neither the lesson nor its credits.
    expect(await page.locator('body').textContent()).not.toMatch(/SUM-?\d|slovnyk|VESUM|ULIF|GPT|Claude|Gemini|unofficial/i);
  });

  test('the dictionary misses no word used on the page and gives each stress, meaning and sound', async ({ page }) => {
    const entries = page.locator('#dictionary [data-entry]');
    await expect(entries.locator('strong')).toHaveText(Object.keys(dictionary));
    await expect(entries.locator('strong + span')).toHaveText(Object.values(dictionary));
    for (const entry of await entries.all()) await expect(entry.getByRole('button', { name: /^Play / }).first()).toBeVisible();
    // Feedback appears later, so read the whole document and not only what is visible now.
    const runs = (await page.locator('body').evaluate(body => {
      body.querySelectorAll('script, style').forEach(node => node.remove());
      return [...body.querySelectorAll('*')].flatMap(node => [...node.childNodes].filter(child => child.nodeType === 3).map(child => child.textContent)).join(' ');
    })).normalize('NFC').match(/[\u0400-\u04FF\u0301]+/g)!;
    const known = new Set(Object.keys(dictionary).map(plain));
    const parts = /^(?:[амтоук]|[мтк][аоу]|ато)$/; // letters, syllables, and the gap in “_ато”
    expect([...new Set(runs.map(plain))].filter(run => !known.has(run) && !parts.test(run))).toEqual([]);
  });

  test('print uses no letter before the step that teaches it', async ({ page }) => {
    let taught = '';
    for (const [id, letters] of [['first', 'ма'], ['second', 'то'], ['third', 'ук']]) {
      taught += letters;
      const section = page.locator('#' + id);
      await expect(section.locator('.letter')).toHaveCount(2);
      const seen = (await section.textContent())!.toLowerCase().match(/[\u0400-\u04FF]/g)!;
      // A step opens with a whole word that its own two letters explain.
      expect([...new Set(seen)].filter(char => !taught.includes(char)), id).toEqual([]);
    }
    expect((await page.locator('.tp-lesson-header').textContent())!).not.toMatch(/\p{Script=Cyrillic}/u);
  });

  test('the page overflows no phone, passes axe and stays inside the first immersion band', async ({ page }) => {
    for (const width of [320, 390, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      expect(await page.locator('.steps a, [data-key], [data-speed]').evaluateAll(controls => controls
        .filter(control => control.checkVisibility() && control.getBoundingClientRect().height < 44).length)).toBe(0);
    }
    await page.locator('#teacher summary').click();
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations.map(v => v.id)).toEqual([]);
    const tokens = (await page.locator('body').innerText()).normalize('NFC').match(/[\p{L}\p{M}]+/gu)!;
    const share = tokens.filter(word => /\p{Script=Cyrillic}/u.test(word)).length / tokens.length;
    expect(share).toBeLessThanOrEqual(0.15);
  });

  test('a wrong choice gives a written clue without the answer sticking, and a right one confirms it', async ({ page }) => {
    const faults = await page.locator('[data-choice]').evaluateAll(questions => {
      const found: string[] = questions.length > 25 ? [] : ['too few questions'];
      for (const question of questions as HTMLElement[]) {
        const options = [...question.querySelectorAll<HTMLButtonElement>('[data-answer]')];
        const right = options.find(option => option.dataset.answer === question.dataset.choice)!;
        const says = () => question.querySelector<HTMLElement>('[data-result]')!.innerText;
        const marked = (name: string) => options.filter(option => option.classList.contains(name));
        for (const option of options.filter(other => other !== right)) {
          option.click();
          if (marked('wrong').join() !== [option].join() || marked('correct').length || says().length < 15) found.push(question.innerText);
        }
        const clue = says();
        right.click();
        if (marked('wrong').length || marked('correct')[0] !== right || !says() || says() === clue) found.push(question.innerText);
      }
      return found;
    });
    expect(faults).toEqual([]);
    // One real pointer click proves the options are reachable.
    const first = page.locator('#third [data-choice]').first();
    await first.getByRole('button', { name: 'тут' }).click();
    await expect(first.locator('[data-result]')).toContainText('means “yes”');
  });

  test('tiles refuse a wrong order, ignore a used tile and can be built again', async ({ page }) => {
    for (const question of await page.locator('[data-tiles]').all()) {
      const target = (await question.getAttribute('data-tiles'))!.split('|');
      const tile = (text: string) => question.locator('[data-tile]:not([aria-disabled])').getByText(text, { exact: true }).first();
      const output = question.locator('output');
      const result = question.locator('[data-result]');
      await tile(target.at(-1)! === target[0] ? target[1] : target.at(-1)!).click();
      await expect(result).toContainText('Not that one yet');
      await expect(question.locator('[aria-disabled]')).toHaveCount(0);
      for (const round of [1, 2]) {
        for (const part of target) await tile(part).click();
        await expect(output, 'round ' + round).toHaveText(target.join((await question.getAttribute('data-join'))!));
        await expect(output).toHaveClass(/correct/);
        await expect(result).not.toContainText('Not that one');
        await question.getByRole('button', { name: 'Again' }).click();
        await expect(output).not.toHaveClass(/correct/);
        await expect(question.locator('[aria-disabled]')).toHaveCount(0);
      }
    }
    const hunt = page.locator('[data-hunt]');
    await hunt.getByText('М', { exact: true }).first().click();
    await expect(page.locator('#first .exercise [data-result]')).toContainText('different sound');
    for (const letter of await hunt.locator('button').filter({ hasText: /^а$/i }).all()) await letter.click();
    await expect(page.locator('#first .exercise [data-result]')).toHaveText('You found all four.');
  });

  test('typing names the first wrong letter, catches English letters and moves to the next word', async ({ page }) => {
    const typing = page.locator('[data-typing]');
    const field = (word: string) => typing.locator('[data-word="' + word + '"]');
    const result = (word: string) => typing.locator('li').filter({ has: page.locator('[data-word="' + word + '"]') }).locator('[data-result]');
    const press = async (text: string) => { for (const key of text) await typing.locator('[data-key="' + key + '"]').click(); };
    await expect(typing.locator('[data-key]')).toHaveText(['у', 'к', 'а', 'о', 'м', 'т']);
    await press('мо');
    await expect(result('мама')).toHaveText('Letter 2 should sound like a in “father”.');
    await typing.locator('[data-erase]').click();
    await expect(result('мама')).toBeEmpty();
    await press('ама');
    await expect(field('мама')).toHaveClass(/correct/);
    await press('тато');
    await expect(field('тато')).toHaveValue('тато');
    await expect(result('тато')).toHaveText('Correct.');
    await field('там').click();
    await press('так');
    await expect(result('там')).toHaveText('Letter 3 should sound like m in “map”.');
    await field('тут').fill('тyт'); // The middle letter is an English y.
    await expect(result('тут')).toContainText('English alphabet');
    await field('тут').fill('Тут');
    await expect(result('тут')).toHaveText('Correct.');
    await field('так').fill('таки');
    await expect(result('так')).toContainText('extra letter');
    await typing.locator('[data-device]').click();
    for (const input of await typing.locator('input').all()) await expect(input).toHaveAttribute('inputmode', 'text');
    await typing.locator('[data-device]').click();
    await expect(field('так')).toHaveAttribute('inputmode', 'none');
  });

  test('a video opens beside its own letter and keeps its credit', async ({ page }) => {
    const videos = { м: 'Ez95H4ibuJo', а: 'hvB3VpcR3ZE', т: 'm-jcLR_gK0k', о: 'gJFxRIPRZbI', у: 'VB1O6PmtYRU', к: 'J7sGEI4-xJo' };
    for (const [letter, id] of Object.entries(videos)) {
      const card = page.locator('[data-letter="' + letter + '"]');
      await card.locator('[data-video]').press('Enter');
      await expect(card.locator('iframe')).toHaveAttribute('src', 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1');
      await expect(card.locator('.video')).toContainText('Anna Ohoiko, Ukrainian Lessons');
      await expect(card.locator('.video a').last()).toHaveAttribute('href', 'https://www.youtube.com/watch?v=' + id);
    }
  });

  test('the practice sheet prints alone on one page', async ({ page }) => {
    for (const format of ['A4', 'Letter']) {
      const pdf = (await page.pdf({ format })).toString('latin1');
      expect(pdf.match(/\/Type\s*\/Page\b/g), format).toHaveLength(1);
    }
    await page.emulateMedia({ media: 'print' });
    await expect(page.locator('.sheet')).toBeVisible();
    for (const other of ['#first', '#credits', '#teacher', '[data-print]']) await expect(page.locator(other)).toBeHidden();
  });

  test('the offline copy plays every recording, in sentence order, and reports a broken one', async ({ page }) => {
    const html = standaloneReading(project);
    expect(html).not.toMatch(/(?:src|href)="\/|url\(\/_astro/);
    const offline = await page.context().newPage();
    await offline.context().setOffline(true);
    await offline.setContent(html);
    // Ohoiko’s two recordings must stay byte for byte as she published them.
    expect(recording('here-2')).toBe('cce9598adaeb26e95678a1839a2250ca052cbf9b839edfca21ef2b4d0251cc22');
    expect(recording('there-2')).toBe('030e90513f06ffac6c7cf4e3c96ea1fd31224db7930e7db55ac853ed73243611');
    const durations = await offline.locator('audio').evaluateAll(nodes => Promise.all(
      [...new Set(nodes.map(node => (node as HTMLAudioElement).src))].map(async src => {
        const clip = new Audio(src);
        await clip.play();
        return clip.duration;
      })));
    expect(durations).toHaveLength(readdirSync(voices).length);
    expect(durations.every(seconds => seconds > 0.3)).toBe(true);
    const played = (box: Locator) => box.locator('audio').evaluateAll(nodes =>
      nodes.map(node => (node as HTMLAudioElement).currentSrc.split(',')[1]));
    const hashes = async (box: Locator) => (await played(box)).map(data => sha(Buffer.from(data, 'base64')));
    const word = (name: string) => offline.getByRole('button', { name, exact: true });
    const box = (button: Locator) => offline.locator('[data-listen]').filter({ has: button });
    for (const [label, names] of [
      ['Play Мама тут.', ['mom', 'here']], ['Play Тато там.', ['dad', 'there']], ['Play Так, тато тут.', ['yes', 'dad', 'here']],
    ] as const) {
      const line = box(word(label));
      const order = line.evaluate(node => new Promise<string[]>(resolve => {
        const lit: string[] = [];
        const clips = [...node.querySelectorAll('audio')];
        node.addEventListener('playing', () => lit.push(node.querySelector('.speaking')!.textContent!), true);
        clips.at(-1)!.addEventListener('ended', () => resolve(lit));
      }));
      await word(label).click();
      expect((await order).join(' ')).toBe(label.slice(5));
      expect(await hashes(line)).toEqual(names.map(recording));
      await expect(line.locator('.speaking')).toHaveCount(0);
    }
    const slow = offline.locator('#first .word');
    await slow.getByRole('button', { name: 'Slower мама' }).click();
    await expect.poll(() => slow.locator('audio').evaluate((clip: HTMLAudioElement) => clip.playbackRate)).toBe(0.75);
    const question = offline.locator('#third [data-choice]').first();
    await question.locator('audio').evaluate((clip: HTMLAudioElement) => { clip.src = 'data:audio/mpeg;base64,AA=='; });
    await question.locator('[data-speed]').click();
    await expect(slow.locator('audio')).toHaveJSProperty('paused', true);
    await expect(question.locator('.audio-status')).toContainText('Choose any answer for a written clue');
    await offline.close();
  });

  const touch = async (page: Page) => {
    const session = await page.context().newCDPSession(page);
    const send = (type: string, points: { x: number; y: number }[]) => session.send('Input.dispatchTouchEvent', { type: type as 'touchStart', touchPoints: points });
    return async (from: { x: number; y: number }, to = from) => {
      await send('touchStart', [from]);
      if (to !== from) for (const part of [.2, .4, .7, 1]) await send('touchMove', [{ x: from.x + (to.x - from.x) * part, y: from.y + (to.y - from.y) * part }]);
      await send('touchEnd', []);
    };
  };

  test('a finger scrolls past an idle pad without ink and draws only after a tap', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 900 });
    await expect(page.locator('.pad')).toHaveCount(15);
    const swipe = await touch(page);
    for (const index of [0, 5, 14]) {
      const pad = page.locator('.pad').nth(index);
      const area = pad.locator('[data-trace]');
      await area.evaluate(el => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
      let box = (await area.boundingBox())!;
      const start = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
      const before = await page.evaluate(() => scrollY);
      const settled = page.evaluate(() => new Promise<void>(resolve => document.addEventListener('scrollend', () => resolve(), { once: true })));
      await swipe(start, { x: start.x, y: start.y - 90 });
      await settled;
      expect(await page.evaluate(() => scrollY)).toBeGreaterThan(before);
      await expect(page.locator('.ink polyline')).toHaveCount(0);
      await area.evaluate(el => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
      box = (await area.boundingBox())!;
      const middle = { x: box.x + box.width / 2, y: box.y + box.height / 3 };
      await swipe(middle);
      await expect(pad.locator('[data-draw]')).toHaveText('Done tracing');
      const still = await page.evaluate(() => scrollY);
      await swipe(middle, { x: middle.x + 10, y: middle.y + 50 });
      expect(await page.evaluate(() => scrollY)).toBe(still);
      await expect(pad.locator('polyline')).toHaveCount(1);
      await pad.locator('[data-undo]').click();
      await expect(pad.locator('polyline')).toHaveCount(0);
      await pad.locator('[data-draw]').click();
      await expect(area).toHaveCSS('touch-action', 'auto');
    }
  });

  test('ink lands under the pointer along the whole stroke, for finger and mouse', async ({ page }) => {
    const pad = page.locator('[data-letter="т"] .pad').first();
    const area = pad.locator('[data-trace]');
    for (const finger of [true, false]) {
      await page.setViewportSize({ width: finger ? 390 : 1440, height: 900 });
      await area.evaluate(el => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
      await pad.locator('[data-draw]').click();
      const box = (await area.boundingBox())!;
      // The bar of т. A clipped stroke keeps its length but loses its paint.
      const y = box.y + box.height * 29 / 88;
      const from = { x: box.x + box.width * .25, y };
      const to = { x: box.x + box.width * .75, y };
      if (finger) await (await touch(page))(from, to);
      else {
        await page.mouse.move(from.x, y);
        await page.mouse.down();
        await page.mouse.move(to.x, y, { steps: 5 });
        await page.mouse.up();
      }
      const painted = await area.screenshot({ scale: 'css' });
      await pad.locator('[data-clear]').click();
      const blank = await area.screenshot({ scale: 'css' });
      for (const fraction of [.32, .68]) {
        const region = { left: Math.round(box.width * fraction) - 5, top: Math.round(y - box.y) - 5, width: 10, height: 10 };
        const pixels = (png: Buffer) => sharp(png).extract(region).greyscale().raw().toBuffer();
        const baseline = await pixels(blank);
        const ink = await pixels(painted);
        expect.soft(ink.filter((value, i) => baseline[i] - value > 30).length, (finger ? 'finger' : 'mouse') + ' ink at ' + fraction).toBeGreaterThan(20);
      }
      await pad.locator('[data-draw]').click();
    }
  });
});
