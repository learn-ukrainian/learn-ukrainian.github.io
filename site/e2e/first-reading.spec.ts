import { AxeBuilder } from '@axe-core/playwright';
import { existsSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from './support/hardened-browser.mjs';
import { buildFirstReading } from './support/first-reading.mjs';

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

  test('the draft cannot appear in the public route tree or an existing lesson', async ({ page }) => {
    await expect(page.locator('meta[name=robots]')).toHaveAttribute('content', 'noindex, nofollow');
    const title = await page.locator('h1').innerText();
    expect(existsSync('src/pages/first-reading.astro')).toBe(false);
    for (const file of readdirSync('dist', { recursive: true, encoding: 'utf8' })) {
      if (/\.(?:html|json|xml|md)$/.test(file)) {
        expect(readFileSync(join('dist', file), 'utf8').includes(title), file).toBe(false);
      }
    }
  });

  test('only introduced print appears, even on a Ukrainian browser with all notes open', async ({ page }) => {
    await page.evaluate(() => localStorage.setItem('lu-chrome-locale', 'uk'));
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('lang', 'en');
    await expect(page.locator('html')).toHaveAttribute('data-first-reading', 'a1-m01-03');
    const welcome = await page.locator('main header, section[aria-labelledby=song]').allTextContents();
    expect(welcome).toHaveLength(2);
    expect(welcome.join('')).not.toMatch(/\p{Script=Cyrillic}/u);
    await expect(page.locator('[data-activity="letter-card"]')).toHaveCount(6);
    await expect(page.locator('#cards details')).toHaveCount(5);
    await expect(page.locator('iframe')).toHaveCount(0);
    for (const width of [390, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      await page.evaluate(async () => {
        document.querySelectorAll('details').forEach(note => note.open = true);
        await document.fonts.ready;
      });
      const tokens = (await page.locator('body').innerText()).normalize('NFC').match(/[\p{L}\p{M}]+/gu)!;
      const ukrainian = tokens.filter(word => /\p{Script=Cyrillic}/u.test(word));
      expect(ukrainian.length / tokens.length).toBeLessThanOrEqual(0.15);
      for (const word of ukrainian) {
        expect(word).toMatch(/^(?:[амтоук]|ма|та|то|ма́?ма|та́?то|тут|там|так)$/iu);
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations.map(v => v.id)).toEqual([]);
    }
  });

  test('wrong endings, exchanged tiles and mixed-script typing get a fresh attempt', async ({ page }) => {
    for (const choice of await page.locator('[data-choice]').all()) {
      await choice.evaluate(el => { const note = el.closest('details'); if (note) note.open = true; });
      const expected = await choice.getAttribute('data-choice');
      for (const miss of await choice.locator('button[data-answer]:not([data-answer="' + expected + '"])').all()) {
        await miss.click();
        await expect(choice.locator('[data-result]')).toHaveText(await choice.locator('[data-hint]').textContent() ?? '');
      }
      await choice.locator('[data-answer="' + expected + '"]').click();
      await expect(choice.locator('[data-result]')).toHaveText(await choice.locator('[data-right]').textContent() ?? '');
    }
    await expect(page.locator('[data-typing] input')).toBeVisible();
    const handwriting = page.locator('[data-choice="тато"]');
    await handwriting.locator('[data-answer="мама"]').press('Enter');
    await expect(handwriting.locator('[data-result]')).toContainText('last loop');
    await handwriting.locator('[data-answer="тато"]').press('Enter');
    await expect(handwriting.locator('[data-result]')).toContainText('тато — dad');
    const typing = page.locator('.keyboard');
    await typing.locator('input').fill('тyт');
    await typing.locator('[data-check]').click();
    await expect(typing.locator('[data-result]')).toContainText('Latin');
    await typing.locator('input').fill('');
    for (const letter of 'тут') await typing.locator('[data-key="' + letter + '"]').click();
    await typing.locator('[data-check]').click();
    await expect(typing.locator('[data-result]')).toContainText('match');
    await typing.locator('[data-change]').click();
    await expect(typing.locator('input')).toHaveValue('');
    for (const [attempt, clue] of [['ма', 'first letter'], ['тут', 'middle vowel'], ['так', 'hum'], ['тама', 'extra']]) {
      await typing.locator('input').fill(attempt);
      await typing.locator('[data-check]').click();
      await expect(typing.locator('[data-result]')).toContainText(clue);
      await expect(typing.locator('[data-change]')).toBeHidden();
    }
    await typing.locator('input').fill('там');
    await typing.locator('[data-check]').click();
    await expect(typing.locator('[data-result]')).toContainText('hum');
    await typing.locator('[data-erase]').click();
    await expect(typing.locator('input')).toHaveValue('та');
    await expect(typing.locator('[data-change]')).toBeHidden();
    const worked = page.locator('[data-worked]');
    await expect(worked.locator('.correct')).toHaveCount(0);
    await worked.locator('[data-answer=there]').click();
    await expect(worked.locator('[data-result]')).toContainText('hum');
    await worked.locator('[data-answer=here]').click();
    await expect(worked.locator('.correct')).toHaveCount(1);
    await worked.locator('[data-swap]').click();
    await expect(worked.locator('.correct')).toHaveCount(0);
    await expect(worked.locator('[data-answer]').first()).toHaveAttribute('data-answer', 'there');
    await expect(page.locator('[data-follow]')).toBeHidden();
    await page.locator('[data-cue] summary').click();
    await page.locator('[data-retry]').press('Enter');
    await expect(page.locator('[data-cue-hint]')).toContainText('hum');
    await expect(page.locator('[data-follow]')).toBeHidden();
    await page.locator('[data-attempt]').press('Enter');
    await expect(page.locator('[data-follow] h3')).toBeFocused();
    await expect(page.locator('[data-follow] details[open]')).toHaveCount(0);
    await page.locator('[data-again]').click();
    await expect(page.locator('[data-cue] summary')).toBeFocused();
  });

  test('unavailable publisher audio still plays the requested cue slowly on the first tap', async ({ page }) => {
    const worked = page.locator('[data-worked]');
    const clip = worked.locator('audio');
    const backup = await clip.getAttribute('data-alternate');
    expect(backup).toMatch(/here\..*\.mp3$/);
    await clip.evaluate((node: HTMLAudioElement) => { node.src = 'data:audio/mpeg;base64,AA=='; });
    await worked.locator('[data-speed="0.75"]').click();
    await expect(worked.locator('.audio-status')).toContainText('Halia Raptova');
    await expect(clip).toHaveAttribute('src', backup!);
    await expect.poll(() => clip.evaluate((audio: HTMLAudioElement) =>
      audio.currentTime > 0 && audio.playbackRate === 0.75)).toBe(true);
    await expect(worked.locator('.correct')).toHaveCount(0);
  });

  test('both changed cues stay hidden until a response and replay sounds locally', async ({ page }) => {
    const places = page.locator('[data-transfer]').first();
    for (const match of ['there', 'here']) {
      const round = places.locator('[data-round]:visible');
      await expect(round.locator('[data-solution]')).toBeHidden();
      await round.locator('[data-speed="0.75"]').click();
      await expect.poll(() => round.locator('audio').evaluate((audio: HTMLAudioElement) =>
        audio.currentTime > 0 && audio.playbackRate === 0.75)).toBe(true);
      await round.locator('[data-match=no]').click();
      await expect(round.locator('[data-solution]')).toBeHidden();
      await round.locator('[data-place=' + match + ']').click();
      await expect(round.locator('[data-solution]')).toBeVisible();
      await round.locator('[data-solution] summary').click();
      await expect(round.locator('[data-solution] details b').first()).toHaveText(match === 'there' ? 'там' : 'тут');
      await round.locator('[data-next]').click();
    }
    const family = page.locator('[data-transfer]').last();
    for (const word of ['тато', 'мама']) {
      const round = family.locator('[data-round]:visible');
      await expect(round.locator('.new-print')).toBeHidden();
      await round.locator('summary').last().click();
      await expect(round.locator('.new-print')).toContainText(word);
      await round.locator('[data-next]').click();
    }
  });
});
