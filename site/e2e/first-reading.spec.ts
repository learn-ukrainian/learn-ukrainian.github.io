import { createHash } from 'node:crypto';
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
    const welcome = page.locator('main header');
    await expect(welcome.locator('p')).toHaveText(/five Ukrainian words.*choose your seat.*30 minutes/);
    await expect(welcome).toContainText('a pencil, scrap paper and two cards');
    await expect(welcome.getByRole('button', { name: 'Print a practice sheet' })).toBeVisible();
    await expect(page.locator('#second small')).toContainText('Short class finish');
    await expect(page.locator('#strip .finish')).toContainText('Good place to stop');
    const steps = ['first', 'second', 'strip', 'reply', 'final', 'first-try'];
    for (const [i, id] of steps.entries()) {
      const step = page.locator('#' + id);
      await expect(step.locator('h2')).toHaveText(new RegExp('^' + (i + 1) + ' · '));
      if (i + 1 < steps.length) {
        await step.getByRole('link', { name: 'Next step' }).click();
        await expect(page.locator(':target')).toHaveId(steps[i + 1]);
      }
    }
    expect(await welcome.innerText()).not.toMatch(/\p{Script=Cyrillic}/u);
    await expect(page.locator('body')).not.toContainText(/Unpublished draft|GPT-|Claude Opus/);
    for (const id of ['first', 'second', 'last-pair']) {
      const section = page.locator('#' + id);
      await expect(section.locator('audio, [lang=uk]').first()).toHaveJSProperty('tagName', 'AUDIO');
    }
    await expect(page.locator('[data-activity="letter-card"]')).toHaveCount(6);
    await expect(page.locator('#cards .strip > div')).toHaveCount(5);
    await expect(page.locator('iframe')).toHaveCount(0);
    await expect(page.locator('#handwriting .question').first()).toBeHidden();
    await expect(page.locator('.listen a')).toHaveCount(0);
    await expect(page.locator('#strip .tabletop [data-speed="1"]')).toHaveText(['Play тут', 'Play там']);
    await expect(page.locator('#cards small')).toHaveText(['Another voice', 'Another voice']);
    for (const play of await page.locator('[data-speed="1"]').all()) {
      const visibleLabel = (await play.textContent())!.trim();
      expect(visibleLabel).toMatch(/^Play( |$)/);
      expect(await play.getAttribute('aria-label')).toMatch(/^Play /);
      expect(await play.getAttribute('aria-label')).toContain(visibleLabel);
    }
    for (const choice of await page.locator('[data-answer]').all()) {
      await expect(choice).toHaveText(/^[амтоук]+$/u);
    }
    await page.getByText('Ukrainian today and a thousand years ago').click();
    await page.locator('a[href="#books"]').click();
    await expect(page.locator('#books p').first()).toBeVisible();
    await expect(page.locator('#sources')).toContainText('Nicolas Vion · mom');
    await expect(page.locator('#sources')).toContainText('Burak’s Yabluko Elementary');
    await expect(page.locator('#sources')).toContainText('Marta Jenkala');
    await expect(page.locator('#books')).toContainText('§ 65 specifies');
    await expect(page.locator('#books')).toContainText('new readers. Ukrainian Orthography');
    await page.locator('#cues summary').click();
    await expect(page.locator('#cues')).toContainText('Тато · Тут · Мама · Там · Так');
    await expect(page.locator('#cues')).toContainText('Мама · Там');
    await expect(page.locator('#cues')).toContainText('Тато · Тут');
    await expect(page.locator('#cues a')).toHaveText(await page.locator('#reply h2').innerText());
    await expect(page.locator('#cues + details ol')).toContainText('The final answer is так (yes)');
    await expect(page.locator('#cues + details ol')).toBeHidden();
    expect(await page.locator('body').textContent()).not.toMatch(/vowel\.ма/u);
    await expect(page.locator('#reply')).not.toContainText(/\.(macOS|Android)/);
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
      for (const play of await page.locator('[data-speed="1"]:visible').all()) {
        await expect(play).toHaveAccessibleName(/^Play /);
      }
      const tokens = (await page.locator('body').innerText()).normalize('NFC').match(/[\p{L}\p{M}]+/gu)!;
      const ukrainian = tokens.filter(word => /\p{Script=Cyrillic}/u.test(word));
      expect(ukrainian.length / tokens.length).toBeLessThanOrEqual(0.15);
      for (const word of ukrainian) {
        expect(word).toMatch(/^(?:[амтоук]|ма|та|то|ма́?ма|та́?то|тут|там|так|мак|ко́ма)$/iu);
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations.map(v => v.id)).toEqual([]);
    }
    // The six physical key mappings must wrap even on a narrow phone.
    await page.setViewportSize({ width: 320, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
  });

  test('wrong endings, fixed seat choices and mixed-script typing get a fresh attempt', async ({ page }) => {
    for (const choice of await page.locator('[data-choice]').all()) {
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
    await expect(typing.locator('input')).toHaveAttribute('inputmode', 'none');
    await expect(typing.locator('[data-key]')).toHaveText(['у', 'к', 'а', 'о', 'м', 'т']);
    await expect(typing.locator('details p').first()).toBeHidden();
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
    await typing.locator('summary').click();
    await expect(typing.getByText(/keep the first letter/)).toBeVisible();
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
    const seat = page.locator('#strip [data-choice="там"]');
    await seat.locator('[data-answer="тут"]').press('Enter');
    await expect(seat.locator('.correct')).toHaveCount(0);
    await expect(seat.locator('[data-result]')).toContainText('first sound in мама');
    await seat.locator('[data-answer="там"]').press('Enter');
    await expect(seat.locator('[data-result]')).toContainText('Point across the table');
    await expect(seat.locator('details')).toHaveCount(0);
    await expect(page.locator('#reply [data-choice]:not(details *)')).toHaveCount(0);
    await expect(typing.locator('#key-gaps')).toBeVisible();
    await page.setViewportSize({ width: 390, height: 900 });
    for (const key of await typing.locator('[data-key]').all()) {
      const box = (await key.boundingBox())!;
      expect(Math.min(box.width, box.height)).toBeGreaterThanOrEqual(52);
    }
    await expect(page.locator('#first-try .finish')).toContainText('6 of the 33 letters');
    await page.emulateMedia({ media: 'print' });
    await expect(page.locator('#first')).toBeHidden();
    await expect(page.locator('.sheet svg:visible')).toHaveCount(8);
    await expect(page.locator('.sheet svg:visible [stroke-dasharray]')).toHaveCount(8);
    await expect(page.locator('.sheet text')).toHaveText(['А', 'М', 'Т', 'О', 'У', 'К']);
    await expect(page.locator('.sheet strong')).toHaveText('Там · Так · Тут');
    await expect(page.locator('[data-print]')).toBeHidden();
  });

  test('local audio plays at both speeds and a broken clip leaves its written cue usable', async ({ page }) => {
    const html = standaloneReading(project);
    expect(html).not.toMatch(/(?:src|href)="\/|url\(\/_astro/);
    const offline = await page.context().newPage();
    await offline.context().setOffline(true);
    await offline.setContent(html);
    const worked = offline.locator('#strip .question');
    const clip = worked.locator('audio');
    await expect(offline.locator('#sources a', { hasText: 'here and there' })).toHaveAttribute('href', /ph-needs/);
    await expect(offline.locator('#sources a', { hasText: /^yes$/ })).toHaveAttribute('href', /ph-essential/);
    // Compare the actual media played with the two distinct source recordings.
    const expected = new Map([
      ['о', '2a8565e9a792fdb848e63f0a492868758a7c634279c13e6c0f1586ba4ec31969'],
      ['у', '0cfa475d90481dbd162ba39bcdff5a2032e9ed9cf615a87eed033df0e72a5231'],
    ]);
    await expect(offline.locator('.study audio')).toHaveCount(6);
    for (const [letter, hash] of expected) {
      const study = offline.locator('.study').filter({ has: offline.getByRole('img', { name: 'Copy lowercase ' + letter }) });
      await study.getByRole('button', { name: 'Play the sound of ' + letter }).click();
      const model = study.locator('audio');
      await expect.poll(() => model.evaluate((audio: HTMLAudioElement) => audio.currentTime)).toBeGreaterThan(0);
      const src = await model.evaluate((audio: HTMLAudioElement) => audio.currentSrc);
      expect(createHash('sha256').update(Buffer.from(src.split(',')[1], 'base64')).digest('hex')).toBe(hash);
    }
    const checks = offline.locator('#first-try .blend > div');
    await expect(checks.locator('strong')).toHaveText(['мак', 'ко́ма']);
    expect(await offline.locator('#first-try').innerText()).not.toMatch(/poppy|comma/);
    for (const [i, key] of ['poppy', 'comma'].entries()) {
      const check = checks.nth(i);
      await expect(check.locator('button').first()).toBeHidden();
      await expect(check.locator('audio')).toHaveJSProperty('currentTime', 0);
      await check.locator('summary').click();
      await expect(check.locator('p')).toContainText(key);
      await check.getByRole('button', { name: 'Play word ' + (i + 1) }).click();
      const model = check.locator('audio');
      await expect.poll(() => model.evaluate((audio: HTMLAudioElement) => audio.currentTime)).toBeGreaterThan(0);
      const src = await model.evaluate((audio: HTMLAudioElement) => audio.currentSrc);
      expect(Buffer.from(src.split(',')[1], 'base64')).toEqual(readFileSync('src/trail-post/reader/first-words/voice/' + key + '.mp3'));
    }
    // A row can look correct while the player skips, reorders or leaks a word from another row.
    for (const [label, order] of [
      ['all five', ['dad', 'here', 'mom', 'there', 'yes']],
      ['row 1', ['mom', 'there']],
      ['row 2', ['dad', 'here']],
    ] as const) {
      const play = offline.getByRole('button', { name: 'Play ' + label, exact: true });
      const row = offline.locator('[data-listen]').filter({ has: play });
      const completed = await row.evaluateHandle(box => {
        const clips: string[] = [];
        box.addEventListener('ended', event => {
          const audio = event.target as HTMLAudioElement;
          clips.push(audio.currentSrc.split(',')[1]);
        }, true);
        return clips;
      });
      await play.click();
      await expect(row.locator('audio').last()).toHaveJSProperty('ended', true);
      const played = await completed.jsonValue();
      await completed.dispose();
      expect(played.map(src => createHash('sha256').update(Buffer.from(src, 'base64')).digest('hex')))
        .toEqual(order.map(key => createHash('sha256')
          .update(readFileSync('src/trail-post/reader/first-words/voice/' + key + '.mp3')).digest('hex')));
    }
    const line = offline.locator('[data-listen]').filter({ hasText: 'Play all five' });
    await line.locator('[data-speed="0.75"]').click();
    await expect.poll(() => line.locator('audio').first().evaluate((audio: HTMLAudioElement) =>
      !audio.paused && audio.playbackRate)).toBe(0.75);
    for (const speed of [0.75, 1]) {
      await worked.locator('[data-speed="' + speed + '"]').click();
      await expect.poll(() => clip.evaluate((audio: HTMLAudioElement) =>
        audio.currentTime > 0 && audio.playbackRate)).toBe(speed);
    }
    await expect(line.locator('audio').first()).toHaveJSProperty('paused', true);
    await expect(worked.locator('.correct')).toHaveCount(0);
    const audio = await offline.locator('audio').evaluateAll(async nodes => {
      const sources = [...new Set(nodes.map(node => (node as HTMLAudioElement).src))];
      return Promise.all(sources.map(async src => {
        const recording = new Audio(src);
        await recording.play();
        return src.startsWith('data:audio/mpeg;base64,') && recording.duration > 0;
      }));
    });
    expect(audio).toHaveLength(15);
    expect(audio.every(Boolean)).toBe(true);
    await clip.evaluate((node: HTMLAudioElement) => { node.src = 'data:audio/mpeg;base64,AA=='; });
    await worked.locator('[data-speed="0.75"]').click();
    await expect(worked.locator('.audio-status')).toContainText('Audio unavailable');
    await expect(offline.locator('#silent')).toHaveJSProperty('open', true);
    await expect(worked.locator('.silent-cue')).toBeVisible();
    await expect(worked.locator('.silent-cue')).toContainText('across the table');
    await offline.close();
  });

  test('fixed seat cues close on recall and both dictation answers wait for a reveal', async ({ page }) => {
    await page.getByText('No sound?', { exact: true }).click();
    const places = page.locator('[data-transfer]').first();
    for (const match of ['there', 'here']) {
      const round = places.locator('[data-round]:visible');
      await expect(round.locator('[data-solution]')).toBeHidden();
      await round.locator('[data-speed="0.75"]').click();
      await expect.poll(() => round.locator('audio').evaluate((audio: HTMLAudioElement) =>
        audio.currentTime > 0 && audio.playbackRate === 0.75)).toBe(true);
      await round.locator('[data-match=no]').click();
      await expect(round.locator('[data-place=here] .striped')).toHaveCount(1);
      await expect(round.locator('[data-place=there] .striped')).toHaveCount(0);
      await expect(round.locator('[data-result]')).toContainText('try again');
      await expect(round.locator('[data-solution]')).toBeHidden();
      await expect(round.locator('.silent-cue')).toBeVisible();
      await expect(round.locator('.silent-cue')).toHaveText(match === 'there' ? 'там' : 'тут');
      await round.locator('[data-place=' + match + ']').click();
      await expect(round.locator('.correct')).toHaveAttribute('data-place', match);
      await expect(round.locator('.silent-cue')).toBeHidden();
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
