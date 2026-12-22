import sharp from 'sharp';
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

  test('step links preserve teach-before-read order and keep the practice sheet in view', async ({ page }) => {
    await page.evaluate(() => localStorage.setItem('lu-chrome-locale', 'uk'));
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('lang', 'en');
    await expect(page.locator('html')).toHaveAttribute('data-first-reading', 'a1-m01-03');
    const welcome = page.locator('main header');
    await expect(welcome.locator('p')).toHaveText(/30 minutes.*six letter sounds.*five Ukrainian words.*sentences/);
    await expect(welcome).toContainText('All you need is this screen');
    await expect(welcome).toContainText('Know the words from home?');
    await expect(page.locator('[data-print]')).toHaveText(['Print or save the practice sheet', 'Print lesson card']);
    await welcome.getByRole('link', { name: 'Practice sheet' }).click();
    await expect(page.locator('.sheet')).toBeVisible();
    const viewport = page.viewportSize()!;
    await page.setViewportSize({ width: 390, height: 900 });
    // A fitting outer page can still hide the ends of words inside a scrolling sheet.
    expect(await page.locator('.sheet').evaluate(el => {
      const bounds = el.getBoundingClientRect();
      return el.scrollWidth <= el.clientWidth && [...el.querySelectorAll('svg')].every(row => {
        const rect = row.getBoundingClientRect();
        return rect.left >= bounds.left && rect.right <= bounds.right && rect.right <= innerWidth;
      });
    })).toBe(true);
    for (const card of await page.locator('#first .card, #second .card').all()) {
      // Measure both boxes in the same frame while the sheet anchor may still be scrolling.
      const [cue, buttons] = await card.evaluate(el => ['.silent-cue', '.speeds'].map(selector =>
        el.querySelector(selector)!.getBoundingClientRect().toJSON()));
      expect(buttons.y).toBeGreaterThanOrEqual(cue.y + cue.height);
      expect(buttons.width).toBeGreaterThan(300);
      expect(await card.locator('[data-speed="0.75"]').evaluate(button =>
        button.clientHeight < 2 * parseFloat(getComputedStyle(button).lineHeight))).toBe(true);
    }
    await page.setViewportSize(viewport);
    await expect(page.locator('details')).toHaveCount(1);
    await expect(page.locator('details')).toHaveId('teacher');
    await expect(page.locator('#paper .sheet')).toBeVisible();
    await expect(page.locator('.word-pad [data-trace]')).toBeVisible();
    await expect(page.locator('#first [data-choice]')).toHaveAttribute('data-choice', 'м');
    await expect(page.locator('#second [data-choice="то"]')).toBeVisible();
    await expect(page.locator('#second')).not.toContainText('Short class finish');
    await expect(page.locator('h1')).toHaveText('Your first six Ukrainian letters');
    await expect(page.locator('main')).not.toContainText(/dinner|place cards?|\bseats?\b|partners?|pass the device|youngest readers|everyone|set the table/i);
    await expect(page.locator('#first')).toContainText('ма́ма (mom) shows stress');
    await expect(page.locator('#last-pair')).toContainText('English y');
    await expect(page.locator('#second .card .silent-cue')).toBeVisible();
    await expect(page.locator('#first-try .decoding strong').last()).toHaveText('кут');
    await expect(page.locator('#handwriting .samples strong')).toHaveText(['т','м','а','о','у','к']);
    await welcome.getByRole('link', { name: 'Resume at 4' }).click();
    await expect(page.locator(':target')).toHaveId('reply');
    await expect(page.locator('#strip .finish')).toContainText('Good place to stop');
    const steps = ['first', 'second', 'strip', 'reply', 'final', 'first-try'];
    for (const [i, id] of steps.entries()) {
      await welcome.getByRole('link', { name: 'Step ' + (i + 1) }).click();
      await expect(page.locator(':target')).toHaveId(id);
      const step = page.locator('#' + id);
      await expect(step.locator('h2')).toHaveText(new RegExp('^' + (i + 1) + ' · '));
      if (i + 1 < steps.length) {
        await step.getByRole('link', { name: 'Next step' }).click();
        await expect(page.locator(':target')).toHaveId(steps[i + 1]);
      }
    }
    expect(await welcome.innerText()).not.toMatch(/\p{Script=Cyrillic}/u);
    expect(await page.locator('body').innerText()).not.toMatch(/Unpublished draft|GPT-|Claude Opus/);
    await expect(page.locator('main')).not.toContainText(/GPT-|Claude|Gemini|Astra|Sonnet|Opus/);
    await expect(page.locator('#sources')).toContainText('Anna Ohoiko');
    // Heritage readers can try print while the sound-first route still starts before the letter study.
    for (const [id, word, answer] of [['first', 'мама', 'Mom'], ['second', 'тато', 'Dad']]) {
      const section = page.locator('#' + id);
      await expect(section.locator('strong[lang=uk]').first()).toHaveText(word);
      await expect(section.locator('audio, .pair').first()).toHaveJSProperty('tagName', 'AUDIO');
      await expect(section.locator('[lang=uk], .pair').first()).toHaveText(word);
      const start = section.locator('.card').first();
      await expect(start.locator('.meaning')).toHaveText(answer);
      const lead = await section.locator(':scope > h2, :scope > p:first-of-type').allInnerTexts();
      expect(lead.join(' ')).not.toMatch(/\b(mom|dad|here|there)\b/i);
      await expect(start.locator('.meaning')).toBeVisible();
    }
    await expect(page.locator('#second .pair + .bare')).toHaveText('та · то → та́то');
    await expect(page.locator('#second .letter-note p')).toHaveText([/dotted line/, /“more”/]);
    const third = page.locator('#last-pair');
    await expect(third.locator('.pair + .sound-check + p')).toContainText('Read both words aloud');
    await expect(third.locator('.pair .cases').first()).toHaveText('У у');
    await expect(third.locator('.blend strong')).toHaveText(['там', 'тут']);
    const sounds = third.locator('.sound-check');
    await expect(sounds.locator('audio').first()).toHaveAttribute('src', /\/u\./);
    await expect(sounds.locator('audio').last()).toHaveAttribute('src', /\/k\./);
    await expect(sounds.locator('p').last()).toBeVisible();
    await expect(third.locator('.point')).toBeVisible();
    await expect(third.locator('.point')).toContainText('farther away');
    await expect(page.locator('#strip .new-print')).toHaveText('там → так');
    await expect(page.locator('#reply h2 + h3')).toHaveText('Read all five words');
    await expect(page.locator('.steps .complete')).toHaveCount(5);
    await page.locator('#first-try a[href="#steps"]').click();
    await expect(page.locator(':target')).toHaveId('steps');
    await expect(page.locator('.steps .complete')).toHaveCount(6);
    await page.locator('#reply a[href="#setup"]').click();
    await expect(page.locator('#setup p').first()).toBeVisible();
    await expect(page.locator('.cases')).toHaveText(['М м', 'А а', 'Т т', 'О о', 'У у', 'К к']);
    await expect(page.locator('.copy [data-case=small] .starts:not(.mirror) text')).toHaveText(['1','2','3','1','2','1','2','1','1','2','1','2','3']);
    await expect(page.locator('.pair [data-trace]')).toHaveCount(6);
    for (const model of await page.locator('.pair svg').all()) {
      await expect(model.locator('.starts path')).toHaveCount(await model.locator('.model path').count());
    }
    await expect(page.locator('#second .silent-cue')).toContainText('first');
    await welcome.getByRole('link', { name: 'Dictionary' }).click();
    await expect(page.locator(':target')).toHaveId('cards');
    const entries = page.locator('#cards .entry');
    await expect(entries).toHaveCount(8);
    for (const [i, [key, word, meaning]] of [
      ['mom','ма́ма','mom'], ['dad','та́то','dad'], ['here','тут','here'], ['there','там','there'],
      ['yes','так','yes'], ['poppy','мак','poppy'], ['comma','ко́ма','comma'], ['corner','кут','corner'],
    ].entries()) {
      const row = entries.nth(i);
      await expect(row.locator('strong')).toHaveText(word);
      await expect(row).toContainText('· ' + meaning);
      await expect(row.locator('audio').first()).toHaveAttribute('src', new RegExp('/' + key + '\\.'));
      await expect(row.locator('[data-speed="1"]').first()).toBeVisible();
    }
    await welcome.getByRole('link', { name: 'Extra practice' }).click();
    await expect(page.locator(':target')).toHaveId('extra');
    await expect(page.locator('#extra [data-choice]:visible')).toHaveCount(2);
    await expect(page.locator('#extra')).toContainText('Мама там. Тато тут.');
    await expect(page.locator('iframe')).toHaveCount(0);
    await expect(page.locator('#handwriting .question').first()).toBeVisible();
    await expect(page.locator('.listen a')).toHaveCount(0);
    await expect(page.locator('#strip .blend [data-speed="1"]')).toHaveText(['Play', 'Play']);
    await expect(page.locator('#strip .blend audio').first()).toHaveAttribute('src', /\/there\./);
    await expect(page.locator('#cards small')).toHaveText(Array(5).fill('Another voice'));
    const labels = await page.locator('[data-speed="1"]').evaluateAll(buttons =>
      buttons.map(button => [button.textContent!.trim(), button.getAttribute('aria-label')]));
    for (const [visibleLabel, accessibleLabel] of labels) {
      expect(visibleLabel).toMatch(/^Play( |$)/);
      expect(accessibleLabel).toMatch(/^Play /);
      expect(accessibleLabel).toContain(visibleLabel);
    }
    for (const choice of await page.locator('[data-answer]:lang(uk), [data-answer]:has(b[lang=uk])').all()) {
      await expect(choice).toHaveText(/^[амтоук]+$/u);
    }
    await expect(page.locator('main')).not.toContainText(/Shevchenko|a thousand years ago|unofficial|SUM-20|Oho!|raised the volume/i);
    await expect(page.locator('#sources a', { hasText: /^Ukrainian Lessons$/ })).toHaveAttribute('href', 'https://www.ukrainianlessons.com/');
    await expect(page.locator('#sources a', { hasText: 'Ukrainian Lessons Podcast' })).toHaveAttribute('href', /ukrainianlessons.com\/episode1/);
    await expect(page.locator('#sources a', { hasText: 'corner' })).toHaveAttribute('href', /Uk-%D0%BA%D1%83%D1%82.ogg/);
    await expect(page.locator('#books p').first()).toBeVisible();
    await expect(page.locator('#sources')).toContainText('Nicolas Vion · mom');
    await expect(page.locator('#sources')).toContainText('Burak’s Yabluko Elementary');
    await expect(page.locator('#sources')).toContainText('Marta Jenkala');
    await expect(page.locator('#books')).toContainText('Ukrainian Orthography (2019), section 65');
    const teacher = page.locator('#teacher');
    await expect(teacher).toHaveJSProperty('open', false);
    await expect(teacher.locator('details')).toHaveCount(0);
    await expect(teacher.locator('.answers')).toBeHidden();
    await teacher.locator('summary').click();
    await expect(teacher.locator('.answers')).toBeVisible();
    await expect(teacher.locator('p')).toHaveCount(4);
    await expect(teacher).toContainText('three joined downstrokes');
    for (const answer of ['там, так, тут', 'тато, мама', 'circle Тут', 'underline Там']) {
      await expect(teacher.locator('.answers')).toContainText(answer);
    }
    await expect(teacher.locator('a')).toHaveAttribute('href', '#paper');
    expect(await page.locator('body').textContent()).not.toMatch(/vowel\.ма/u);
    await expect(page.locator('#setup')).not.toContainText(/\.(macOS|Android)/);
    const typefaces = await page.locator('.new-print b').evaluateAll(
      labels => labels.map(label => getComputedStyle(label).fontFamily),
    );
    expect(typefaces.length).toBeGreaterThan(1);
    expect(new Set(typefaces).size).toBe(1);
    // Each player belongs to its letter. The direct link survives a blocked embed.
    const videos = ['Ez95H4ibuJo','hvB3VpcR3ZE','m-jcLR_gK0k','gJFxRIPRZbI','VB1O6PmtYRU','J7sGEI4-xJo'];
    for (const [i, id] of videos.entries()) {
      const study = page.locator('[data-pronounce]').nth(i);
      const watch = study.locator('[data-video]');
      await expect(watch).toBeVisible();
      await expect(watch).toContainText('Anna Ohoiko');
      // Keyboard activation also avoids sending a pointer into a previously
      // blocked cross-origin frame while Chrome is scrolling to the next letter.
      if (i === 0) await watch.click();
      else await watch.press('Enter');
      await expect(study.locator('iframe')).toHaveAttribute('src', 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1');
      await expect(study.locator('iframe')).toHaveAttribute('title', 'Ukrainian Lessons · ' + 'матоук'[i]);
      await expect(study.locator('.video a')).toBeVisible();
      await expect(study.locator('.video a')).toHaveAttribute('href', 'https://www.youtube.com/watch?v=' + id);
    }
  });

  test('expanded cues and answer keys fit both widths without inaccessible controls or untaught print', async ({ page }) => {
    await page.evaluate(() => localStorage.setItem('lu-chrome-locale', 'uk'));
    await page.reload();
    for (const width of [390, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      await page.evaluate(async () => {
        document.querySelectorAll('details').forEach(note => note.open = true);
        document.querySelector<HTMLInputElement>('#silent')!.checked = true;
        await document.fonts.ready;
      });
      for (const play of await page.locator('[data-speed="1"]:visible').all()) {
        await expect(play).toHaveAccessibleName(/^Play /);
      }
      const tokens = (await page.locator('body').innerText()).normalize('NFC').match(/[\p{L}\p{M}]+/gu)!;
      const ukrainian = tokens.filter(word => /\p{Script=Cyrillic}/u.test(word));
      expect(ukrainian.length / tokens.length).toBeLessThanOrEqual(0.15);
      for (const word of ukrainian) {
        expect(word).toMatch(/^(?:[амтоук]|ма|та|то|ма́?ма|та́?то|тут|там|так|мак|ко́ма|кут)$/iu);
      }
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      for (const selector of ['.pair', '.blend']) {
        for (const grid of await page.locator(selector).all()) {
          const columns = await grid.evaluate(el => getComputedStyle(el).gridTemplateColumns.split(' ').length);
          expect(columns).toBe(width === 390 ? 1 : 2);
        }
      }
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations.map(v => v.id)).toEqual([]);
    }
    // The six physical key mappings must wrap even on a narrow phone.
    await page.locator('[data-device]').click();
    await expect(page.locator('.physical')).toBeVisible();
    await page.setViewportSize({ width: 320, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
  });

  test('wrong endings, sentence choices and mixed-script typing get a fresh attempt', async ({ page }) => {
    for (const choice of await page.locator('[data-choice]').all()) {
      await expect(choice).toBeVisible();
      const expected = await choice.getAttribute('data-choice');
      for (const miss of await choice.locator('button[data-answer]:not([data-answer="' + expected + '"])').all()) {
        await miss.click();
        await expect(miss).toHaveClass(/wrong/);
        await expect(choice.locator('.correct')).toHaveCount(0);
        const answer = await miss.getAttribute('data-answer');
        const specific = choice.locator('[data-hint-for="' + answer + '"]');
        const hint = await specific.count() ? specific : choice.locator('[data-hint]');
        await expect(choice.locator('[data-result]')).toHaveText(await hint.textContent() ?? '');
      }
      await choice.locator('[data-answer="' + expected + '"]').click();
      await expect(choice.locator('.wrong')).toHaveCount(0);
      await expect(choice.locator('.correct')).toHaveAttribute('data-answer', expected!);
      await expect(choice.locator('[data-result]')).toHaveText(await choice.locator('[data-right]').textContent() ?? '');
    }
    await expect(page.locator('[data-typing] input')).toBeVisible();
    const handwriting = page.locator('[data-choice="тато"]');
    for (const sample of await page.locator('#handwriting .question').all()) {
      await expect(sample.locator('[data-confirm] [data-speed="1"]')).toBeVisible();
      await expect(sample.locator('.hands svg')).toBeVisible();
      await expect(sample.locator('.hands path').last()).toBeVisible();
      await expect(sample.locator('[aria-expanded]')).toHaveCount(0);
    }
    await handwriting.locator('[data-answer="мама"]').press('Enter');
    await expect(handwriting.locator('[data-confirm]')).toBeVisible();
    await expect(handwriting.locator('[data-result]')).toContainText('last loop');
    await handwriting.locator('[data-answer="тато"]').press('Enter');
    await expect(handwriting.locator('[data-result]')).toContainText('тато — dad');
    await expect(page.locator('[data-choice="мама"] [data-result]')).toContainText('мама — mom');
    const typing = page.locator('.keyboard');
    await expect(typing.locator('input')).toHaveAttribute('inputmode', 'none');
    await typing.getByRole('button', { name: 'Use my own keyboard' }).click();
    await expect(typing.locator('input')).toHaveAttribute('inputmode', 'text');
    await expect(typing.locator('input')).toBeFocused();
    for (const selector of ['.keys', '#key-help', '[data-erase]']) await expect(typing.locator(selector)).toBeHidden();
    await expect(typing.locator('[data-check]')).toBeVisible();
    await expect(typing.locator('[data-key]')).toHaveText(['у', 'к', 'а', 'о', 'м', 'т']);
    await expect(typing.locator('[data-tip=here]')).toBeVisible();
    await expect(typing.locator('.physical')).toContainText('E → у');
    await expect(typing.locator('[data-tip]:visible')).toHaveCount(1);
    await expect(typing.locator('.tips')).not.toContainText(/row|top left|bottom|second key/i);
    await typing.locator('input').fill('тyт');
    await typing.locator('[data-check]').click();
    await expect(typing.locator('[data-result]')).toContainText('English alphabet');
    await typing.getByRole('button', { name: 'Use the six keys' }).click();
    await expect(typing.locator('input')).toHaveAttribute('inputmode', 'none');
    await expect(typing.locator('input')).toHaveValue('тyт');
    await expect(typing.locator('.physical')).toBeHidden();
    for (const selector of ['.keys', '#key-help', '[data-erase]']) await expect(typing.locator(selector)).toBeVisible();
    await typing.locator('input').fill('');
    const keyAudio = page.locator('[data-pronounce="т"] audio');
    await typing.locator('[data-key="т"]').click();
    await expect.poll(() => keyAudio.evaluate((audio: HTMLAudioElement) => audio.currentTime)).toBeGreaterThan(0);
    for (const letter of 'ут') await typing.locator('[data-key="' + letter + '"]').click();
    await typing.locator('[data-check]').click();
    await expect(typing.locator('[data-result]')).toContainText('match');
    await expect(typing.locator('[data-change]')).toHaveText('Now type “there”');
    await typing.locator('[data-change]').click();
    await expect(typing.locator('label[for=practice]')).toBeFocused();
    await expect(typing.locator('label[for=practice]')).toHaveText('Type “there” from memory.');
    await expect(typing.locator('input')).toHaveValue('');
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
    await typing.locator('input').fill('там');
    await typing.locator('input').press('Enter');
    for (const [word, key] of [['так', 'yes'], ['тато', 'dad'], ['мама', 'mom']]) {
      await typing.locator('[data-change]').click();
      await expect(typing.locator('[data-prompt][aria-pressed=true]')).toHaveAttribute('data-prompt', key);
      await expect(typing.locator('[data-count]')).toHaveText(key === 'yes' ? '3 of 4' : key === 'dad' ? '4 of 4' : 'Bonus');
      await expect(typing.locator('[data-tip]:visible')).toHaveAttribute('data-tip', key);
      await expect(typing.locator('[data-dictation]:visible audio')).toHaveAttribute('src', new RegExp('/' + key + '\\.'));
      await typing.locator('[data-check]').click();
      await expect(typing.locator('[data-result]')).toContainText('Type the word first');
      await typing.locator('[data-key="у"]').click();
      await typing.locator('[data-check]').click();
      await expect(typing.locator('[data-result]')).toContainText('Check letter 1');
      await typing.locator('[data-erase]').click();
      for (const letter of word) await typing.locator('[data-key="' + letter + '"]').click();
      await typing.locator('[data-check]').click();
      await expect(typing.locator('[data-result]')).toContainText(word);
    }
    await typing.getByRole('button', { name: 'Start again' }).click();
    await expect(typing.locator('label[for=practice]')).toContainText('“here”');
    const listening = page.locator('#strip [data-choice="там"]');
    await listening.locator('[data-answer="тут"]').press('Enter');
    await expect(listening.locator('.correct')).toHaveCount(0);
    await expect(listening.locator('[data-result]')).toContainText('first sound in мама');
    await listening.locator('[data-answer="там"]').press('Enter');
    await expect(listening.locator('[data-result]')).toContainText('Point to something farther away');
    await expect(listening.locator('small')).toContainText('farther away');
    await expect(page.locator('[data-ear]:visible')).toHaveCount(3);
    for (const answer of ['так', 'тут']) {
      const next = page.locator('[data-ear][data-choice="' + answer + '"]');
      await next.locator('[data-answer="там"]').click();
      await expect(next.locator('.correct')).toHaveCount(0);
      await next.locator('[data-answer="' + answer + '"]').click();
      await expect(next.locator('[data-result]')).toContainText(answer);
      await expect(listening.locator('.correct')).toHaveText('там');
    }
    await typing.locator('[data-prompt=mom]').click();
    await expect(typing.locator('[data-tip=mom]')).toBeVisible();
    await expect(typing.locator('[data-result]')).toBeEmpty();
    await typing.locator('[data-prompt=here]').click();
    await expect(typing.locator('[data-tip=here]')).toBeVisible();
    await expect(typing.locator('#key-help')).toBeVisible();
    await page.setViewportSize({ width: 390, height: 900 });
    await expect(typing.locator('.keys > div > *')).toHaveCount(6);
    const keys = (await typing.locator('.keys').boundingBox())!;
    expect(Math.abs(keys.x + keys.width / 2 - 195)).toBeLessThan(2);
    expect((await typing.locator('[data-device]').boundingBox())!.y).toBeGreaterThan(keys.y + keys.height);
    for (const key of await typing.locator('[data-key]').all()) {
      const box = (await key.boundingBox())!;
      expect(Math.min(box.width, box.height)).toBeGreaterThanOrEqual(52);
    }
    for (const width of [320, 375, 390, 400, 430, 480]) {
      await page.setViewportSize({ width, height: 900 });
      for (const jump of await page.locator('.steps a').all()) {
        const link = (await jump.boundingBox())!;
        expect(Math.min(link.width, link.height)).toBeGreaterThanOrEqual(44);
      }
      const panel = (await typing.boundingBox())!;
      const last = (await typing.locator('[data-key="о"]').boundingBox())!;
      expect(panel.x + panel.width - last.x - last.width).toBeGreaterThan(12);
      expect(last.width).toBeGreaterThanOrEqual(44);
    }
    await expect(page.locator('#first-try .finish')).toContainText('6 of the 33 letters');
    await page.emulateMedia({ media: 'print' });
    await page.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
    await expect(page.locator('#first')).toBeHidden();
    await expect(page.locator('.sheet svg:visible')).toHaveCount(10);
    await expect(page.locator('.sheet svg:visible [stroke-dasharray]')).toHaveCount(10);
    await expect(page.locator('.sheet .keys span:not(:empty)')).toHaveText(['у','к','а','о','м','т']);
    await expect(page.locator('.sheet .starts path')).toHaveCount(27);
    await expect(page.locator('.word-models').first()).toHaveAccessibleName('мама тато');
    await expect(page.locator('.word-models').last()).toHaveAccessibleName('тут там так');
    const strokes = (selector: string) => page.locator(selector).evaluateAll(
      groups => groups.map(group => Array.from(group.querySelectorAll('path'), path => path.getAttribute('d'))),
    );
    const models = await strokes('.sheet .model');
    const onScreen = await strokes('.pair [data-case=small] .model');
    const capitals = await strokes('.pair [data-case=capital] .model');
    expect(models).toEqual(onScreen.flatMap((paths, i) => [capitals[i], paths]));
    expect(await strokes('.word-models > g > g')).toEqual(
      [...'мамататотуттамтак'].map(letter => onScreen['матоук'.indexOf(letter)]),
    );
    await expect(page.locator('.sheet strong')).toHaveText('Там · Так · Тут');
    await expect(page.locator('[data-print]:visible')).toHaveCount(0);
    await expect(page.locator('#teacher')).toBeHidden();
    await page.evaluate(() => window.dispatchEvent(new Event('afterprint')));
    await expect(page.locator('#paper')).toBeVisible();
    await page.emulateMedia({ media: 'screen' });
    await page.locator('#teacher > summary').click();
    await page.evaluate(() => { window.print = () => window.dispatchEvent(new Event('beforeprint')); });
    await page.locator('[data-print=teacher]').click();
    await page.emulateMedia({ media: 'print' });
    await expect(page.locator('#teacher p').first()).toBeVisible();
    await expect(page.locator('#teacher .answers')).toBeVisible();
    await expect(page.locator('#paper')).toBeHidden();
    await page.evaluate(() => window.dispatchEvent(new Event('afterprint')));
    await page.emulateMedia({ media: 'screen' });
    await expect(page.locator('#teacher')).toHaveJSProperty('open', true);
    await expect(page.locator('#teacher')).not.toHaveClass(/print-teacher/);
    await page.locator('#teacher > summary').click();
    await expect(page.locator('#teacher .answers')).toBeHidden();
  });

  test('local audio plays at both speeds and a broken clip leaves its written cue usable', async ({ page }) => {
    const html = standaloneReading(project);
    expect(html).not.toMatch(/(?:src|href)="\/|url\(\/_astro/);
    expect(html.match(/data:audio\/mpeg;base64,/g)).toHaveLength(23);
    expect(html.match(/data:font\/woff2;base64,/g)).toHaveLength(4);
    expect(html).not.toContain('data:font/woff;');
    const offline = await page.context().newPage();
    await offline.context().setOffline(true);
    await offline.setContent(html);
    const worked = offline.locator('[data-ear]').first();
    const clip = worked.locator('audio');
    await expect(offline.locator('#sources a', { hasText: 'here and there' })).toHaveAttribute('href', /ph-needs/);
    await expect(offline.locator('#sources a', { hasText: /^yes$/ })).toHaveAttribute('href', /ph-essential/);
    // Compare the actual media played with the two distinct source recordings.
    const expected = new Map([
      ['о', '2a8565e9a792fdb848e63f0a492868758a7c634279c13e6c0f1586ba4ec31969'],
      ['у', '0cfa475d90481dbd162ba39bcdff5a2032e9ed9cf615a87eed033df0e72a5231'],
    ]);
    await expect(offline.locator('.study audio')).toHaveCount(6);
    await expect(offline.locator('[data-take]')).toHaveCount(0);
    await expect(offline.locator('audio')).toHaveCount(62);
    // Compare with the original Ukrainian Lessons files, including unmodified gain and pauses.
    for (const [key, hash] of [
      ['here', 'cce9598adaeb26e95678a1839a2250ca052cbf9b839edfca21ef2b4d0251cc22'],
      ['there', '030e90513f06ffac6c7cf4e3c96ea1fd31224db7930e7db55ac853ed73243611'],
      ['yes', '678184dce1140fd50d0d7c9c65bb1cf565c6bb3cb84cba6edac12591a6b5d992'],
    ]) {
      const audio = offline.locator('[data-word=' + key + '] audio').first();
      const src = await audio.evaluate((el: HTMLAudioElement) => el.src);
      expect(createHash('sha256').update(Buffer.from(src.split(',')[1], 'base64')).digest('hex')).toBe(hash);
    }
    for (const [letter, hash] of expected) {
      const study = offline.locator('.study').filter({ has: offline.getByRole('img', { name: 'Copy lowercase ' + letter }) });
      await study.getByRole('button', { name: 'Play the sound of ' + letter }).click();
      const model = study.locator('audio');
      await expect.poll(() => model.evaluate((audio: HTMLAudioElement) => audio.currentTime)).toBeGreaterThan(0);
      const src = await model.evaluate((audio: HTMLAudioElement) => audio.currentSrc);
      expect(createHash('sha256').update(Buffer.from(src.split(',')[1], 'base64')).digest('hex')).toBe(hash);
    }
    const checks = offline.locator('#first-try .decoding > div');
    await expect(checks.locator('strong')).toHaveText(['мак', 'ко́ма', 'кут']);
    for (const [i, key] of ['poppy', 'comma', 'corner'].entries()) {
      const check = checks.nth(i);
      await expect(check.locator('button').first()).toBeVisible();
      await expect(check.locator('audio')).toHaveJSProperty('currentTime', 0);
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
      ['both words', ['there','yes']],
      ['sentence 1', ['mom', 'shtooka-there']],
      ['sentence 2', ['dad', 'shtooka-here']],
      ['sentence 3', ['mom', 'shtooka-here']],
      ['sentence 4', ['dad', 'shtooka-there']],
    ] as const) {
      const play = offline.getByRole('button', { name: 'Play ' + label, exact: true });
      const row = offline.locator('[data-listen]').filter({ has: play });
      const completed = await row.evaluateHandle(box => {
        const clips: { src: string, marked: number, pause: number }[] = [];
        let ended = 0;
        let marked = -1;
        let pause = 0;
        box.addEventListener('playing', () => {
          marked = [...box.querySelectorAll('b')].findIndex(word => word.classList.contains('speaking'));
          pause = performance.now() - ended;
        }, true);
        box.addEventListener('ended', event => {
          const audio = event.target as HTMLAudioElement;
          ended = performance.now();
          clips.push({ src: audio.currentSrc.split(',')[1], marked, pause });
        }, true);
        return clips;
      });
      await play.click();
      await expect(row.locator('audio').last()).toHaveJSProperty('ended', true);
      const played = await completed.jsonValue();
      await completed.dispose();
      expect(played.map(clip => clip.marked)).toEqual(order.map((_, i) => i));
      if (label === 'all five' || label === 'both words') expect(played.slice(1).every(clip => clip.pause >= 450)).toBe(true);
      else expect(played[1].pause).toBeLessThan(400);
      await expect(row.locator('.speaking')).toHaveCount(0);
      expect(played.map(({ src }) => createHash('sha256').update(Buffer.from(src, 'base64')).digest('hex')))
        .toEqual(order.map(key => createHash('sha256')
          .update(readFileSync('src/trail-post/reader/first-words/voice/' + key + '.mp3')).digest('hex')));
    }
    // Choral replay needs a longer gap than ordinary word-by-word playback.
    const chorus = offline.locator('#reply .listen:has(.new-print)');
    const gap = chorus.evaluate(box => new Promise<number>(resolve => {
      const [first, second] = box.querySelectorAll('audio');
      first.addEventListener('ended', () => {
        const end = performance.now();
        second.addEventListener('playing', () => resolve(performance.now() - end), { once: true });
      }, { once: true });
    }));
    await chorus.locator('[data-speed="0.75"]').click();
    expect(await gap).toBeGreaterThanOrEqual(1000);
    const line = offline.locator('#reply [data-listen]:has(.new-print)');
    await line.locator('[data-speed="1"]').click();
    await expect(line.locator('.speaking')).toHaveText('Тато');
    await line.getByRole('button', { name: 'Stop playback' }).click();
    await expect(line.locator('.speaking')).toHaveCount(0);
    await expect(line.locator('audio').first()).toHaveJSProperty('paused', true);
    await line.locator('[data-speed="0.75"]').click();
    await expect.poll(() => line.locator('audio').first().evaluate((audio: HTMLAudioElement) =>
      !audio.paused && audio.playbackRate)).toBe(0.75);
    for (const speed of [0.75, 1]) {
      await worked.locator('[data-speed="' + speed + '"]').click();
      await expect(worked.getByRole('button', { name: 'Stop playback' })).toHaveText('Stop');
      await expect.poll(() => clip.evaluate((audio: HTMLAudioElement) =>
        audio.currentTime > 0 && audio.playbackRate)).toBe(speed);
    }
    await worked.getByRole('button', { name: 'Stop playback' }).click();
    await expect(clip).toHaveJSProperty('paused', true);
    await expect(worked.locator('[data-speed]')).toHaveText(['Play', 'Slower']);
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
    expect(audio).toHaveLength(23);
    expect(audio.every(Boolean)).toBe(true);
    await clip.evaluate((node: HTMLAudioElement) => { node.src = 'data:audio/mpeg;base64,AA=='; });
    await worked.locator('[data-speed="0.75"]').click();
    await expect(worked.locator('.audio-status')).toContainText('Audio unavailable');
    await expect(worked.locator('[data-playing]')).toHaveCount(0);
    await expect(offline.locator('#silent')).toHaveJSProperty('checked', false);
    await expect(worked.locator('small')).toBeVisible();
    await expect(worked.locator('small')).toContainText('farther away');
    const dad = offline.locator('#second .card').first();
    await dad.locator('audio').evaluate((node: HTMLAudioElement) => { node.src = 'data:audio/mpeg;base64,AA=='; });
    await dad.locator('[data-speed="1"]').click();
    await expect(dad.locator('.audio-status')).toContainText('Audio unavailable');
    await expect(dad.locator('.silent-cue')).toBeVisible();
    await offline.close();
  });
  test('single-letter tracing paints both ends of a stroke with touch and mouse', async ({ page }) => {
    const study = page.locator('[data-pronounce="т"]');
    const pad = study.locator('[data-trace]');
    const session = await page.context().newCDPSession(page);
    for (const touch of [true, false]) {
      await page.setViewportSize({ width: touch ? 390 : 1440, height: 900 });
      await study.evaluate(el => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
      if (touch) {
        const area = (await pad.boundingBox())!;
        await session.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: area.x + 30, y: area.y + 30 }] });
        await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      } else {
        await study.locator('[data-draw]').click();
      }
      await expect(study.locator('[data-draw]')).toHaveAttribute('aria-pressed', 'true');
      const area = (await pad.boundingBox())!;
      // Trace the horizontal bar of т. SVG length alone misses a clipped stroke.
      const x = area.x + area.width * .25;
      const end = area.x + area.width * .75;
      const y = area.y + area.height * 29 / 88;
      if (touch) {
        await session.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
        await session.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: end, y }] });
        await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
      } else {
        await page.mouse.move(x, y);
        await page.mouse.down();
        await page.mouse.move(end, y, { steps: 5 });
        await page.mouse.up();
      }
      const painted = await pad.screenshot({ scale: 'css' });
      await study.locator('[data-undo]').click();
      const blank = await pad.screenshot({ scale: 'css' });
      for (const fraction of [.32, .68]) {
        const region = { left: Math.round(area.width * fraction) - 5, top: Math.round(y - area.y) - 5, width: 10, height: 10 };
        const pixels = (png: Buffer) => sharp(png).extract(region).greyscale().raw().toBuffer();
        const baseline = await pixels(blank);
        const ink = await pixels(painted);
        expect.soft(ink.filter((value, i) => baseline[i] - value > 30).length,
          (touch ? 'finger' : 'mouse') + ' ink at ' + fraction).toBeGreaterThan(20);
      }
      await study.locator('[data-draw]').click();
    }
    await session.detach();
  });

  test('idle pads scroll without ink, active pads draw, and sentence retries clear stale feedback without sound', async ({ page }) => {
    await page.locator('#silent').check();
    await expect(page.locator('#second .silent-cue')).toBeVisible();
    await expect(page.locator('[data-ear] small:visible')).toHaveCount(3);
    const session = await page.context().newCDPSession(page);
    const swipe = async (x: number, y: number, direction: number, slope = 0) => {
      await session.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
      for (const dy of [16, 32, 54, 80]) {
        await session.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x + slope * dy, y: y + direction * dy }] });
      }
      await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    };
    // A mouse drag cannot detect a right-thumb swipe being swallowed on a phone.
    const viewport = page.viewportSize()!;
    await page.setViewportSize({ width: 390, height: 900 });
    await expect(page.locator('.word-pad')).toBeVisible();
    await expect(page.locator('[data-trace]:visible')).toHaveCount(7);
    for (const target of await page.locator('[data-trace]').all()) {
      await expect(target.getByText('Tap to trace')).toBeVisible();
      // Consume the positioning scroll before listening for the swipe's scrollend.
      // Otherwise a fling can still be moving the next pad under the finger.
      await target.evaluate(async el => {
        const previous = scrollY;
        el.scrollIntoView({ block: 'center', behavior: 'instant' });
        if (scrollY !== previous) await new Promise<void>(resolve =>
          document.addEventListener('scrollend', () => resolve(), { once: true }));
      });
      const rect = (await target.boundingBox())!;
      const before = await page.evaluate(() => window.scrollY);
      const scrolled = page.evaluate(() => new Promise<void>(resolve =>
        document.addEventListener('scrollend', () => resolve(), { once: true })));
      const point = { x: rect.x + rect.width * .7, y: rect.y + rect.height * .8 };
      expect(await target.evaluate((el, { x, y }) => el.contains(document.elementFromPoint(x, y)), point)).toBe(true);
      await swipe(point.x, point.y, -1);
      await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(before);
      await scrolled;
      await expect(page.locator('.ink polyline')).toHaveCount(0);
    }
    const study = page.locator('.study').first();
    const pad = study.locator('[data-trace]');
    await study.evaluate(el => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
    const tap = async (control: typeof pad) => {
      const area = (await control.boundingBox())!;
      await session.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: area.x + area.width / 2, y: area.y + area.height / 2 }] });
      await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    };
    const trace = study.locator('[data-draw]');
    await tap(pad);
    await expect(trace).toHaveText('Done tracing');
    await expect(pad.locator('span')).toBeHidden();
    await tap(trace);
    await expect(trace).toHaveText('Trace');
    await tap(trace);
    await expect(trace).toHaveText('Done tracing');
    const box = (await pad.boundingBox())!;
    const start = await page.evaluate(() => window.scrollY);
    const y = box.y + 35;
    await swipe(box.x + 25, y, 1, .3);
    expect((await pad.boundingBox())!.height).toBe(box.height);
    expect((await pad.boundingBox())!.y).toBe(box.y);
    expect(await page.evaluate(() => window.scrollY)).toBe(start);
    expect(await study.locator('polyline').evaluate(el => (el as SVGPolylineElement).getTotalLength())).toBeGreaterThan(30);
    await expect(study.locator('[data-clear]')).toBeEnabled();
    await swipe(box.x + 45, y, 1);
    await expect(study.locator('polyline')).toHaveCount(2);
    await study.locator('[data-undo]').click();
    await expect(study.locator('polyline')).toHaveCount(1);
    await study.locator('[data-case-switch]').click();
    await expect(study.locator('[data-case=capital]')).toBeVisible();
    await expect(study.locator('[data-clear]')).toBeDisabled();
    await study.locator('[data-case-switch]').click();
    await expect(study.locator('[data-case=small] polyline')).toBeVisible();
    await expect(study.locator('[data-clear]')).toBeEnabled();
    await study.locator('[data-clear]').click();
    await expect(study.locator('[data-clear]')).toBeDisabled();
    // A swipe on the numbered reference must scroll, even when the pad captures ink.
    const left = box.x - box.width / 2;
    await swipe(left, y, -1);
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(start);
    await session.detach();
    await study.locator('[data-draw]').click();
    await expect(study.locator('[data-draw]')).toHaveAttribute('aria-pressed', 'false');
    await expect(pad).toHaveCSS('touch-action', 'auto');
    await page.setViewportSize(viewport);
    await expect(study.locator('polyline')).toHaveCount(0);
    await study.locator('[data-strokes]').click();
    await expect(study.locator('svg:visible')).toHaveClass(/drawing/);
    const word = page.locator('.word-pad');
    await word.scrollIntoViewIfNeeded();
    const wordBox = (await word.locator('[data-trace]').boundingBox())!;
    await page.mouse.move(wordBox.x + 15, wordBox.y + 35);
    await page.mouse.down();
    await page.mouse.move(wordBox.x + 40, wordBox.y + 72);
    await page.mouse.up();
    await expect(word.locator('polyline')).toHaveCount(1);
    await word.locator('[data-undo]').click();
    await expect(word.locator('polyline')).toHaveCount(0);
    for (const [i, match] of ['there', 'here'].entries()) {
      const row = page.locator('#final .question').nth(i);
      await expect(row.locator('.new-print b')).toHaveText(i ? ['Тато', 'тут'] : ['Мама', 'там']);
      await expect(row.locator('audio').first()).toHaveJSProperty('currentTime', 0);
      await expect(row.locator('[data-answer]')).toHaveText(['Here', 'There']);
      await expect(row.locator('[data-result]')).toBeEmpty();
      const wrong = row.locator('[data-answer]:not([data-answer=' + match + '])');
      const right = row.locator('[data-answer=' + match + ']');
      await wrong.click();
      const missColor = await wrong.evaluate(el => getComputedStyle(el).backgroundColor);
      await expect(row.locator('[data-result]')).toContainText('last word');
      await right.click();
      await expect(right).toHaveClass(/correct/);
      await expect(row.locator('.correct')).toHaveAttribute('data-answer', match);
      expect(await right.evaluate(el => getComputedStyle(el).backgroundColor)).not.toBe(missColor);
      await expect(row.locator('[data-result]')).toContainText(i ? 'Dad is here' : 'Mom is there');
      await wrong.click();
      await expect(row.locator('.correct')).toHaveCount(0);
      await expect(row.locator('[data-result]')).toContainText('last word');
    }
    const note = page.locator('#final [data-choice=mom]');
    await expect(note.locator('.new-print')).toHaveText('Мама тут.');
    await note.getByRole('button', { name: 'Mom' }).click();
    await expect(note.locator('[data-result]')).toContainText('Mom is here');
    const fourth = page.locator('#final [data-choice=dad]');
    await expect(fourth.locator('.new-print')).toHaveText('Тато там.');
    await fourth.getByRole('button', { name: 'Dad' }).click();
    await expect(fourth.locator('[data-result]')).toContainText('Dad is there');
    await expect(page.locator('.reply-check p')).toBeVisible();
    await expect(page.locator('.reply-check p')).toContainText('так — yes');
  });
});
