import { AxeBuilder } from '@axe-core/playwright';
import { existsSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from './support/hardened-browser.mjs';
import { buildFirstReading, standaloneReading } from './support/first-reading.mjs';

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
    for (const id of ['first', 'second', 'last-pair']) {
      const section = page.locator('#' + id);
      await expect(section.locator('audio, [lang=uk]').first()).toHaveJSProperty('tagName', 'AUDIO');
    }
    await expect(page.locator('[data-activity="letter-card"]')).toHaveCount(6);
    await expect(page.locator('#cards details')).toHaveCount(5);
    await expect(page.locator('iframe')).toHaveCount(0);
    await page.locator('a[href="#books"]').first().click();
    await expect(page.locator('#books p').first()).toBeVisible();
    await expect(page.locator('#sources')).toContainText('Nicolas Vion · mom');
    await expect(page.locator('#sources')).toContainText('Burak’s Yabluko Elementary');
    await expect(page.locator('#books')).toContainText('§ 65 specifies');
    await expect(page.locator('#books')).toContainText('new readers. Ukrainian Orthography');
    const prompts = page.locator('.listen:has(button[aria-label^="Voice"])');
    expect(await prompts.count()).toBeGreaterThan(5);
    await expect(prompts.locator('a:not([href="#voices"])')).toHaveCount(0);
    await expect(page.locator('[data-confirm] .listen a')).toHaveAttribute('href', /ph-essential/);
    await page.getByText('In class · before you start').click();
    await page.locator('a[href="#cues"]').click();
    await expect(page.locator('#cues p').nth(1)).toBeVisible();
    await expect(page.locator('#cues')).toContainText('Part 2b · тут · так · vowel check · та́то');
    await expect(page.locator('#cues')).toContainText('Extra listening · так');
    await expect(page.locator('#cues')).toContainText('vowel alone · о');
    await expect(page.locator('#cues')).toContainText('Мама · Там');
    await expect(page.locator('#cues')).toContainText('Тато · Тут');
    await expect(page.locator('#cues + details ol')).toContainText('The final answer is так (yes)');
    await expect(page.locator('#cues + details ol')).toBeHidden();
    await page.getByText('Written words · find the two new letters').click();
    await expect(page.locator('#last-pair details[open] > p')).toContainText('тут (here)');
    await expect(page.locator('#last-pair details[open] > p')).toContainText('так (yes)');
    await expect(page.getByText('The two matching letters surround', { exact: false })).toBeHidden();
    const typefaces = await page.locator('p.new-print [lang=uk]').evaluateAll(
      labels => labels.map(label => getComputedStyle(label).fontFamily),
    );
    expect(typefaces.length).toBeGreaterThan(1);
    expect(new Set(typefaces).size).toBe(1);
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
    // The two follow-up choices are locked until the preceding answers are right.
    for (const choice of await page.locator('[data-choice]:not([data-new-cue] *, [data-follow] *)').all()) {
      await choice.evaluate(el => { const note = el.closest('details'); if (note) note.open = true; });
      const expected = await choice.getAttribute('data-choice');
      for (const miss of await choice.locator('button[data-answer]:not([data-answer="' + expected + '"])').all()) {
        await miss.click();
        const answer = await miss.getAttribute('data-answer');
        const specific = choice.locator('[data-hint-for="' + answer + '"]');
        const hint = await specific.count() ? specific : choice.locator('[data-hint]');
        await expect(choice.locator('[data-result]')).toHaveText(await hint.textContent() ?? '');
      }
      await choice.locator('[data-answer="' + expected + '"]').click();
      await expect(choice.locator('.correct')).toHaveAttribute('data-answer', expected!);
      await expect(choice.locator('[data-result]')).toHaveText(await choice.locator('[data-right]').textContent() ?? '');
    }
    await expect(page.locator('[data-typing] input')).toBeVisible();
    const handwriting = page.locator('[data-choice="тато"]');
    await handwriting.locator('[data-answer="мама"]').press('Enter');
    await expect(handwriting.locator('[data-result]')).toContainText('last loop');
    await handwriting.locator('[data-answer="тато"]').press('Enter');
    await expect(handwriting.locator('[data-result]')).toContainText('тато — dad');
    await expect(page.locator('[data-choice="мама"] [data-result]')).toContainText('мама — mom');
    const typing = page.locator('.keyboard');
    const grid = page.locator('details:has(.paper-keys)');
    await grid.locator('summary').click();
    await expect(grid.locator('pre')).toBeVisible();
    await expect(page.getByText(/You’ll need that key twice/)).toBeHidden();
    await typing.locator('input').fill('тyт');
    await typing.locator('[data-check]').click();
    await expect(typing.locator('[data-result]')).toContainText('English alphabet');
    await typing.locator('input').fill('');
    for (const letter of 'тут') await typing.locator('[data-key="' + letter + '"]').click();
    await typing.locator('[data-check]').click();
    await expect(typing.locator('[data-result]')).toContainText('match');
    await expect(typing.locator('[data-change]')).toHaveText('Now type “there”');
    await typing.locator('[data-change]').click();
    await expect(typing.locator('label')).toBeFocused();
    await expect(typing.locator('label')).toHaveText('Type “there” from memory.');
    await expect(typing.locator('input')).toHaveValue('');
    await page.getByText('Stuck? A hint for “there”').click();
    await expect(page.getByText('Keep the first key from “here”')).toBeVisible();
    await expect(typing.locator('details p').first()).toBeHidden();
    for (const [attempt, clue] of [['ма', 'first letter'], ['тут', 'middle vowel'], ['так', 'Finish with м'], ['тама', 'extra']]) {
      await typing.locator('input').fill(attempt);
      await typing.locator('[data-check]').click();
      await expect(typing.locator('[data-result]')).toContainText(clue);
      await expect(typing.locator('[data-change]')).toBeHidden();
    }
    await typing.locator('input').fill('там');
    await typing.locator('[data-check]').click();
    await expect(typing.locator('[data-result]')).toContainText('The last letter is м');
    await typing.locator('[data-erase]').click();
    await expect(typing.locator('input')).toHaveValue('та');
    await expect(typing.locator('[data-change]')).toBeHidden();
    const worked = page.locator('[data-worked]');
    await expect(worked.locator('.correct')).toHaveCount(0);
    await worked.locator('[data-answer=there]').click();
    await expect(worked.locator('[data-result]')).toContainText('ends in м');
    await worked.locator('[data-answer=here]').click();
    await expect(worked.locator('.correct')).toHaveCount(1);
    await worked.getByText('Clue without audio').click();
    await worked.getByText('Transcript').click();
    await worked.locator('[data-speed="0.75"]').click();
    await worked.locator('[data-swap]').click();
    await expect(worked.locator('details[open]')).toHaveCount(0);
    await expect(worked.locator('audio')).toHaveJSProperty('playbackRate', 0.75);
    await expect(worked.locator('[data-speed="0.75"]')).toBeFocused();
    await expect(worked.locator('.correct')).toHaveCount(0);
    await expect(worked.locator('[data-answer]').first()).toHaveAttribute('data-answer', 'there');
    const newCue = page.locator('[data-new-cue]');
    await expect(newCue).toBeHidden();
    await worked.locator('[data-answer=here]').press('Enter');
    await expect(newCue.locator('h3')).toBeFocused();
    await newCue.locator('[data-answer=here]').click();
    await expect(newCue.locator('[data-result]')).toContainText('different ending');
    await newCue.locator('[data-answer=there]').click();
    await expect(newCue.locator('[data-result]')).toContainText('там — there');
    await expect(page.locator('[data-follow]')).toBeHidden();
    await page.locator('[data-cue] summary').click();
    await page.locator('[data-retry]').press('Enter');
    await expect(page.locator('[data-cue-hint]')).toContainText('ending in м');
    await expect(page.locator('[data-follow]')).toBeHidden();
    await page.locator('[data-attempt]').press('Enter');
    await expect(page.locator('[data-follow] h3')).toBeFocused();
    await expect(page.locator('[data-follow] details[open]')).toHaveCount(0);
    const reply = page.locator('[data-follow]');
    await reply.getByText('Without sound').click();
    await expect(reply.locator('details[open]')).not.toContainText(/\p{Script=Cyrillic}/u);
    const answer = reply.locator('[data-confirm]');
    await expect(answer).toBeHidden();
    for (const ending of ['к', 'т']) {
      await reply.locator('[data-answer="' + ending + '"]').click();
      await expect(reply.locator('[data-result]')).toContainText('Listen again');
      await expect(answer).toBeHidden();
    }
    await reply.locator('[data-answer="м"]').press('Enter');
    await answer.locator('summary').click();
    await expect(answer).toContainText('так — yes');
    await reply.getByText('Extra turn · do you still agree?').click();
    await reply.getByText('Silent clue for the extra turn').click();
    await expect(reply.getByText('No. You heard', { exact: false })).toBeHidden();
    await reply.getByText('Check the change').click();
    await expect(reply.getByText('No. You heard', { exact: false })).toContainText('тут — here');
    await page.locator('[data-again]').click();
    await expect(page.locator('[data-cue] summary')).toBeFocused();
    await page.locator('[data-cue] summary').click();
    await page.locator('[data-attempt]').press('Enter');
    await expect(answer).toBeHidden();
    await expect(reply.locator('details[open]')).toHaveCount(0);
    await expect(reply.locator('.correct')).toHaveCount(0);
    await expect(reply.locator('[data-result]')).toBeEmpty();
  });

  test('local audio plays at both speeds and a broken clip leaves its written cue usable', async ({ page }) => {
    const html = standaloneReading(project);
    expect(html).not.toMatch(/(?:src|href)="\/|url\(\/_astro/);
    const offline = await page.context().newPage();
    await offline.context().setOffline(true);
    await offline.setContent(html);
    const worked = offline.locator('[data-worked]');
    const clip = worked.locator('audio');
    await expect(worked.getByRole('link', { name: /Anna Ohoiko/ })).toHaveAttribute('href', '#voices');
    await expect(offline.locator('#sources a', { hasText: 'here and there' })).toHaveAttribute('href', /ph-needs/);
    await expect(offline.locator('#sources a', { hasText: /^yes$/ })).toHaveAttribute('href', /ph-essential/);
    await expect(offline.locator('.glyph audio')).toHaveCount(1);
    await expect(offline.locator('.glyph:has(audio) > span')).toHaveText('о');
    for (const speed of [0.75, 1]) {
      await worked.locator('[data-speed="' + speed + '"]').click();
      await expect.poll(() => clip.evaluate((audio: HTMLAudioElement) =>
        audio.currentTime > 0 && audio.playbackRate)).toBe(speed);
    }
    await expect(worked.locator('.correct')).toHaveCount(0);
    const audio = await offline.locator('audio').evaluateAll(async nodes => {
      const sources = [...new Set(nodes.map(node => (node as HTMLAudioElement).src))];
      return Promise.all(sources.map(async src => {
        const recording = new Audio(src);
        await recording.play();
        return src.startsWith('data:audio/mpeg;base64,') && recording.duration > 0;
      }));
    });
    expect(audio.length).toBeGreaterThanOrEqual(6);
    expect(audio.every(Boolean)).toBe(true);
    await clip.evaluate((node: HTMLAudioElement) => { node.src = 'data:audio/mpeg;base64,AA=='; });
    await worked.locator('[data-speed="0.75"]').click();
    await expect(worked.locator('.audio-status')).toContainText('Audio unavailable');
    await worked.getByText('Clue without audio').click();
    await expect(worked.getByText(/word means “here”/)).toBeVisible();
    await offline.close();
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
      await expect(round.locator('[data-result]')).toContainText('The circles have moved');
      await expect(round.locator('[data-result]')).toContainText('try again');
      await expect(round.locator('[data-solution]')).toBeHidden();
      await round.getByText('Written cue instead').click();
      await expect(round.locator('.new-print')).toBeVisible();
      await round.locator('[data-place=' + match + ']').click();
      await expect(round.locator('.correct')).toHaveAttribute('data-place', match);
      await expect(round.locator('.new-print')).toBeHidden();
      await expect(round.locator('[data-solution]')).toBeVisible();
      await round.locator('[data-solution] summary').click();
      await expect(round.locator('[data-solution] details b').first()).toHaveText(match === 'there' ? 'там' : 'тут');
      await round.locator('[data-match=no]').click();
      await expect(round.locator('[data-solution]')).toBeHidden();
      await expect(round.locator('.correct')).toHaveCount(0);
      await round.locator('[data-match=yes]').click();
      await expect(round.locator('[data-solution] details b').first()).toBeHidden();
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
