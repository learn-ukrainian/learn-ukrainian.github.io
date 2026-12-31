import { AxeBuilder } from '@axe-core/playwright';
import type { Locator, Page } from '@playwright/test';
import { axeViolations } from './axe';

/**
 * What a browser can see wrong with a lesson of the A1 course (#14360). Every function returns the faults
 * it finds as sentences; ../a1-lessons.spec.ts plants one of each to show that they are found.
 */
type Data = Record<string, any>;

/** Astro writes each property of an island as [type, value]; 1 is a list. */
const decode = ([kind, value]: [number, any]): any =>
  kind === 1 ? value.map(decode)
    : value && typeof value === 'object' ? Object.fromEntries(Object.entries(value).map(([key, item]) => [key, decode(item as any)]))
      : value;
/** Compares what is on a button with the data: marks for bold print and beats are not letters. */
const letters = (text: string) => text.replace(/[*●○\s]/g, '');
/** The exercises grade without stress marks and without capitals (components/graphemes.ts). */
const plain = (text: string) => letters(text).normalize('NFD').replaceAll('\u0301', '').normalize('NFC').toLowerCase();

/** Opens a lesson and brings every island to life. The returned list fills with errors for as long as the page is open. */
export async function openLesson(page: Page, path: string, storage: Record<string, string> = {}): Promise<string[]> {
  const errors: string[] = [];
  page.setDefaultTimeout(4000);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  page.on('pageerror', (error) => errors.push(`the page throws “${error.message}”`));
  page.on('console', (message) => {
    // Requests that leave the site are blocked in this browser (hardened-browser.mjs) and say so in the console.
    if (message.type() === 'error' && !message.text().includes('net::ERR_')) errors.push(`the console says “${message.text()}”`);
  });
  page.on('response', (answer) => { if (answer.status() >= 400) errors.push(`${new URL(answer.url()).pathname} gives ${answer.status()}`); });
  await page.addInitScript((items) => {
    for (const [key, value] of Object.entries(items)) localStorage.setItem(key, value);
    const heard: { url: string; ok: boolean }[] = ((window as any).heard = []);
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      const entry = { url: new URL(this.src, location.href).pathname, ok: false };
      heard.push(entry);
      const result = play.call(this);
      result.then(() => { entry.ok = true; }, () => {});
      return result;
    };
  }, storage);
  await page.goto(path, { timeout: 20_000 });
  // Astro observes the children of its display: contents wrapper. Bring the next
  // pending exercise into view and let hydration, rather than a stable box, advance the scroll.
  await page.waitForFunction(() => {
    const island = document.querySelector('main astro-island[ssr]');
    if (!island) return true;
    const exercise = island.firstElementChild;
    if (!exercise) return false;
    const { top, bottom } = exercise.getBoundingClientRect();
    if (bottom <= 0 || top >= innerHeight) exercise.scrollIntoView({ block: 'center', behavior: 'instant' });
    return false;
  }, undefined, { timeout: 15_000 });
  await page.evaluate(() => document.fonts.ready);
  return errors;
}

/** Design, search engines, pictures and the place of everything on the screen. */
export async function lookAt(page: Page): Promise<string[]> {
  return page.evaluate(async () => {
    const faults: string[] = [];
    const main = document.querySelector('main')!;
    const name = (item: Element) => `“${(item.textContent || item.getAttribute('aria-label') || item.tagName).trim().slice(0, 40)}”`;
    if (!document.documentElement.hasAttribute('data-trail-post')) faults.push('the page is not in the Trail Post design');
    const cover = main.querySelector('svg[role=img], img');
    if (!cover || cover.compareDocumentPosition(main.querySelector('h2')!) & Node.DOCUMENT_POSITION_PRECEDING) faults.push('the cover has no picture');
    if (location.pathname.startsWith('/preview/') && !document.querySelector('meta[name=robots][content*=noindex]')) faults.push('search engines may list this preview');
    for (const image of main.querySelectorAll('img')) {
      if (new URL(image.src, location.href).origin !== location.origin) continue; // blocked in this browser
      image.loading = 'eager';
      await image.decode().catch(() => faults.push(`the picture ${image.getAttribute('src')!.slice(0, 60)} does not load`));
    }
    for (const use of document.querySelectorAll('main svg use')) {
      if (!document.querySelector(use.getAttribute('href')!)) faults.push(`the drawing ${use.getAttribute('href')} is missing`);
    }
    const bare = (text: string) => text.normalize('NFD').replaceAll('\u0301', '').normalize('NFC').toLowerCase();
    for (const island of main.querySelectorAll('astro-island')) {
      const data = bare(island.getAttribute('props')!);
      const labels = [...island.querySelectorAll('*')].filter((item) => item.checkVisibility()).flatMap((item) => [
        ...[...item.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE).map((node) => node.textContent!),
        ...['aria-label', 'placeholder', 'title', 'alt'].map((key) => item.getAttribute(key) ?? '')]);
      const foreign = labels.find((label) => (bare(label).match(/[а-яєіїґ'’ʼ]{2,}/g) ?? []).some((word) => !data.includes(word)));
      if (foreign) faults.push(`“${foreign.trim().slice(0, 40)}” is not in the data of the exercise: a label that is not English`);
    }
    if (document.documentElement.scrollWidth > innerWidth) faults.push(`the page scrolls sideways: ${document.documentElement.scrollWidth} px on a screen of ${innerWidth}`);
    for (const item of main.querySelectorAll<HTMLElement>('*')) {
      const own = [...item.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE && node.textContent!.trim());
      const seen = item.checkVisibility({ opacityProperty: true, visibilityProperty: true });
      if (!seen || item.closest('[aria-hidden=true]') || !(own.length || item.matches('button, a, input, img'))) continue;
      const style = getComputedStyle(item);
      if (style.position === 'absolute' && item.offsetWidth <= 1) continue; // text for screen readers
      if (item.scrollWidth > item.clientWidth + 1 && style.overflowX !== 'visible' && style.display !== 'inline') faults.push(`${name(item)} is cut`);
      const place = () => {
        const range = document.createRange();
        if (own.length) range.selectNode(own[0]);
        return (own.length && !item.matches('button, a') && range.getClientRects()[0]) || item.getBoundingClientRect();
      };
      const box = place();
      if (box.left < -1 || box.right > innerWidth + 1) { faults.push(`${name(item)} stands outside the screen`); continue; }
      scrollBy({ top: box.top - innerHeight / 2, behavior: 'instant' });
      const now = place();
      const top = document.elementFromPoint(now.left + now.width / 2, now.top + now.height / 2);
      if (top && !item.contains(top) && !top.contains(item)) faults.push(`${name(item)} is covered by ${name(top)}`);
    }
    return faults;
  });
}

/** The same policy as ui-policy-axe.spec.ts: nothing serious or critical. */
export async function accessibility(page: Page): Promise<string[]> {
  return (await axeViolations(page, new AxeBuilder({ page }).include('main'))).filter(({ impact }) => impact === 'serious' || impact === 'critical')
    .map(({ id, help, nodes }) => `accessibility: ${id}, ${help}: ${nodes.map(({ target }) => target.join(' ')).slice(0, 3).join('; ')}`);
}

/**
 * Every word of the lesson, in one order, so that two visits can be compared although answers are shuffled. Without the
 * button that names the part on the screen: it changes as the reader scrolls.
 */
export const wordsOf = (page: Page) => page.locator('main').evaluate((main: HTMLElement) => {
  const place = main.querySelector<HTMLElement>('[data-trail] button');
  if (place) place.style.display = 'none';
  const words = main.innerText.split(/\s+/).sort().join(' ');
  place?.style.removeProperty('display');
  return words;
});

/** Presses every word button outside the exercises and waits for its recording. In the page, because there are many. */
export async function listen(page: Page): Promise<string[]> {
  return page.evaluate(async () => {
    const faults: string[] = [];
    const heard: { url: string; ok: boolean }[] = (window as any).heard;
    for (const button of document.querySelectorAll<HTMLElement>('main button[data-say]')) {
      if (button.closest('astro-island') || !button.checkVisibility()) continue;
      button.scrollIntoView({ block: 'center', behavior: 'instant' });
      const { left, top, width, height } = button.getBoundingClientRect();
      const name = (button.textContent || button.getAttribute('aria-label') || '').trim();
      if (!button.contains(document.elementFromPoint(left + width / 2, top + height / 2))) faults.push(`“${name}” cannot be pressed`);
      heard.length = 0;
      button.click();
      const until = performance.now() + 3000;
      const plays = () => heard.some((item) => item.url === button.dataset.say && item.ok);
      while (!plays() && performance.now() < until) await new Promise((next) => setTimeout(next, 5));
      if (!plays()) faults.push(`the recording ${button.dataset.say} does not play`);
    }
    heard.length = 0;
    return faults;
  });
}

/** One exercise in the hands of a learner who always answers right, or who first answers wrong. */
class Task {
  faults: string[] = [];
  constructor(readonly at: Locator, readonly data: Data, readonly wrong: boolean) {}

  hook = (name: string, inside = this.at) => inside.locator(`[data-activity="${name}"]`);
  button = (name: RegExp) => this.at.getByRole('button', { name }).click();

  /** Holds the button itself, not its place: a wrong answer may shuffle the choices a moment later. */
  async pick(inside: Locator, text: string) {
    const buttons = await inside.locator('button:enabled').elementHandles();
    const labels = await Promise.all(buttons.map((button) => button.innerText()));
    const exact = labels.findIndex((label) => letters(label) === letters(text));
    const button = buttons[exact < 0 ? labels.findIndex((label) => plain(label) === plain(text)) : exact];
    if (!button) throw new Error(`there is no “${text}” to press`);
    await button.click();
  }

  /** The answer must be called right or wrong as it is, and say why. */
  async told(answer: Locator, right: boolean, why: (string | undefined | false)[] = []) {
    await this.says(answer, why);
    const said = await answer.getAttribute('data-correct');
    if (said === null) this.faults.push('the answer is not marked as right or wrong (data-correct)');
    else if (said !== String(right)) this.faults.push(`a ${right ? 'right' : 'wrong'} answer is called ${right ? 'wrong' : 'right'}`);
  }

  /** The same for an answer whose words, not a mark, say whether it is right. */
  async says(answer: Locator, why: (string | undefined | false)[] = []) {
    await answer.waitFor().catch(() => { throw new Error('nothing answers the learner'); });
    const text = letters((await answer.allInnerTexts()).join(' '));
    for (const reason of why) if (reason && !text.includes(letters(reason))) this.faults.push(`the answer does not say “${reason}”`);
  }

  /** The recording must start; then the list is empty for the next one. */
  async heard(url?: string) {
    if (!url) return;
    const played = await this.at.page()
      .waitForFunction((want) => (window as any).heard.some((item: Data) => item.url === want && item.ok), url, { timeout: 3000 })
      .then(() => true, () => false);
    if (!played) this.faults.push(`the recording ${url} does not play`);
    await this.at.page().evaluate(() => { (window as any).heard.length = 0; });
  }

  /** Presses “Play the conversation”: its own recording must start, once, and no other one with it. */
  async conversation(sound?: Data) {
    if (!sound) return;
    const page = this.at.page();
    await page.evaluate(() => { (window as any).heard.length = 0; });
    await this.pick(this.at, 'Play the conversation');
    const plays = await page.waitForFunction(() => (window as any).heard.some((item: Data) => item.ok), undefined, { timeout: 3000 })
      .then(() => true, () => false);
    // Two frames later the page has done everything that the press started.
    await page.evaluate(() => new Promise((next) => requestAnimationFrame(() => requestAnimationFrame(next))));
    const urls: string[] = await page.evaluate(() => (window as any).heard.splice(0).map((item: Data) => item.url));
    if (urls.join() !== sound.url) this.faults.push(`“Play the conversation” plays ${urls.join(' and ') || 'nothing'}, not just ${sound.url}`);
    else if (!plays) this.faults.push(`the recording ${sound.url} does not play`);
  }
}

const firstSound = (sound: any): string | undefined => [sound].flat()[0]?.url;

/** How a learner answers each type of exercise. The key is the name of the component. */
const LEARNER: Record<string, (task: Task) => Promise<void>> = {
  async Quiz(task) {
    for (const [index, { options, optionWhy, explanation, sounds }] of task.data.questions.entries()) {
      const question = task.hook('quiz-question').nth(index);
      const key = options.findIndex((option: Data) => option.correct);
      const choice = task.wrong ? options.findIndex((option: Data) => !option.correct) : key;
      await task.pick(task.hook('quiz-options', question), options[choice].text);
      await task.told(task.hook('quiz-feedback', question), !task.wrong, optionWhy ? [optionWhy[choice], optionWhy[key]] : [explanation]);
      await task.heard(firstSound(sounds));
    }
  },
  async FillIn(task) {
    for (const [index, { options, answer, optionWhy, explanation, sound }] of task.data.items.entries()) {
      const question = task.hook('fillin-question').nth(index);
      const choice = task.wrong ? options.find((option: string) => option !== answer) : answer;
      await task.pick(task.hook('fillin-chips', question), choice);
      await task.told(task.hook('fillin-feedback', question), !task.wrong,
        optionWhy ? [optionWhy[options.indexOf(choice)], optionWhy[options.indexOf(answer)]] : [explanation]);
      await task.heard(firstSound(sound));
    }
  },
  async MarkTheWordsActivity(task) {
    const right = new Set(task.data.correctWords.map(plain));
    const words = task.at.locator('[role=button]');
    for (const [index, word] of (await words.allInnerTexts()).entries()) {
      if (right.has(plain(word)) !== task.wrong) await words.nth(index).click();
    }
    await task.button(/^Check/);
    await task.says(task.at.getByText(task.wrong ? /incorrect\./ : /^✓ You found/));
    await task.heard(firstSound(task.data.sound));
  },
  async ImageToLetter(task) {
    for (const { answer, distractors, optionWhy, sound } of task.data.items) {
      const panel = task.hook('itl-option-why-panel');
      if (task.wrong) {
        await task.pick(task.hook('itl-options'), distractors[0]);
        await task.says(panel, [optionWhy?.[1], optionWhy?.[0]]);
        await task.heard(firstSound(sound));
      }
      await task.pick(task.hook('itl-options'), answer);
      await task.says(panel, [optionWhy?.[0]]);
      await task.heard(firstSound(sound));
      await task.button(/^(Next|Finish)/);
    }
  },
  async CountSyllables(task) {
    for (const { correct, explanation, sound } of task.data.items) {
      await task.pick(task.at, String(task.wrong ? correct - 1 || 2 : correct));
      await task.says(task.at.getByText(`${task.wrong ? '❌' : '✅'} ${correct}`));
      if (explanation) await task.says(task.at.getByText(explanation));
      await task.heard(firstSound(sound));
      await task.button(/^(Next|Result)/);
    }
  },
  async DivideWords(task) {
    for (const { answer, explanation, sound } of task.data.items) {
      const parts: string[] = answer.normalize('NFD').replaceAll('\u0301', '').normalize('NFC').split(/[-\s·]/);
      const places = parts.slice(0, -1).map((_, index) => parts.slice(0, index + 1).join('').length);
      for (const place of task.wrong ? places.slice(1) : places) await task.at.locator(`button[data-split-index="${place}"]`).click();
      await task.button(/^Check/);
      await task.says(task.at.getByText(task.wrong ? /^❌ Correct answer:/ : '✅ Correct!'), [task.wrong && answer]);
      await task.says(task.at.getByText(explanation));
      await task.heard(firstSound(sound));
      await task.button(/^(Next|Result)/);
    }
  },
  async StressWords(task) {
    for (const [index, { url, text }] of task.data.sounds.entries()) {
      const stress = String(text.indexOf('\u0301') - 1);
      const places = await task.at.locator('button[data-position]').evaluateAll((all) => all.map((item) => item.getAttribute('data-position')!));
      const choice = task.wrong ? places.find((place) => place !== stress) ?? stress : stress;
      await task.at.locator(`button[data-position="${choice}"]`).click();
      await task.told(task.hook('stress-feedback'), choice === stress);
      await task.heard(url);
      if (index < task.data.sounds.length - 1) await task.button(/^Next/);
    }
  },
  async Anagram(task) {
    for (const [index, { answer, explanation, sound }] of task.data.items.entries()) {
      const question = task.hook('anagram-question').nth(index);
      const word = [...answer.normalize('NFD').replaceAll('\u0301', '').normalize('NFC')];
      // “тут” backwards is “тут”, so the first letter goes to the end; “її” has no wrong order.
      const order = task.wrong ? [...word.slice(1), word[0]] : word;
      for (const letter of order) await task.pick(task.hook('letter-bank', question), letter);
      await question.getByRole('button', { name: /^Check/ }).click();
      await task.told(task.hook('feedback', question), plain(order.join('')) === plain(answer), [explanation]);
      await task.heard(firstSound(sound));
    }
  },
  async Order(task) {
    const { items, correct_order: key, explanation, sounds, conversation } = task.data;
    for (const index of task.wrong ? [...key].reverse() : key) await task.pick(task.hook('order-available'), items[index]);
    await task.button(/^Check/);
    await task.told(task.hook('order-feedback'), !task.wrong, [explanation]);
    await task.heard(sounds?.[items[key[0]]]);
    if (!task.wrong) await task.conversation(conversation); // the button comes with the right order
  },
  /** The button above a table. */
  WholeConversation: (task) => task.conversation(task.data),
  /** A `talk` has nothing to answer, but it may have the button. */
  DialogueBox: (task) => task.conversation(task.data.conversation),
  async MatchUpAloud(task) {
    const { pairs, sounds } = task.data;
    const right = (index: number) => task.at.locator(`[data-activity="match-right-tile"][data-original-index="${index}"]`);
    for (const [index, pair] of pairs.entries()) {
      const tile = task.hook('match-left-tile').nth(index);
      // A pair before this one is taken, and two pairs may have the same right side.
      const other = pairs.findIndex(({ right }: Data, place: number) => place > index && right !== pair.right);
      if (task.wrong && other > 0) {
        await tile.click();
        await task.heard(sounds?.[pair.left]);
        await right(other).click();
        await task.says(task.hook('match-wrong-why'), [pair.why]);
        await tile.and(task.at.locator('[data-selected="false"]')).waitFor(); // the tiles have stopped shaking
      }
      await tile.click();
      await task.heard(sounds?.[pair.left]);
      await right(index).click();
    }
    await task.told(task.hook('match-feedback'), true);
  },
  async GroupSort(task) {
    const { groups, sounds } = task.data;
    const names = Object.keys(groups);
    for (const [index, name] of names.entries()) {
      const target = task.wrong ? names[(index + 1) % names.length] : name;
      for (const item of groups[name]) {
        const text = item.text ?? item;
        await task.pick(task.hook('group-sort-pool'), text);
        await task.heard(sounds?.[text]);
        await task.at.locator(`[data-activity="group-sort-choice"][data-target="${target}"]`).click();
      }
    }
    await task.at.locator('[data-focus-id="group-sort-check"]').click();
    await task.told(task.hook('group-sort-feedback'), !task.wrong);
    if (task.wrong) await task.says(task.hook('group-sort-buckets'), Object.values<Data[]>(groups).flat().map(({ why }) => why));
  },
  async TypeWords(task) {
    const press = (key: string) => task.at.getByRole('button', { name: key, exact: true }).click();
    for (const [index, { answers, sound }] of task.data.items.entries()) {
      const answer = answers[0].replaceAll('\u0301', '').toLowerCase().replace(/[.!…]+$/, '');
      if (task.wrong) {
        await press(task.data.rows.flat().find((key: string) => !answer.startsWith(key)));
        await press('Check');
        await task.told(task.at.locator('[role=status]'), false);
        await task.heard(firstSound(sound));
        await press('Delete');
      }
      for (const letter of answer) await press(letter === ' ' ? 'Space' : letter);
      await press('Check');
      await task.told(task.at.locator('[role=status]'), true);
      await task.heard(firstSound(sound));
      if (index < task.data.items.length - 1) await press('Next');
    }
  },
  async TrueFalseQuestion(task) {
    const { isTrue, explanation, sound } = task.data;
    await task.hook('tf-buttons').getByRole('button', { name: isTrue === task.wrong ? /False/ : /True/ }).click();
    await task.told(task.hook('tf-feedback'), !task.wrong, [explanation]);
    await task.heard(firstSound(sound));
  },
  async UnjumbleQuestion(task) {
    const { words, answer, explanation, sound } = task.data;
    const bare = (text: string) => plain(text).replace(/[.,?!]/g, '');
    const right = answer.split(' ').map((word: string) => words.split(' / ').find((tile: string) => bare(tile) === bare(word)) ?? word);
    for (const tile of task.wrong ? [...right.slice(1), right[0]] : right) await task.pick(task.hook('word-bank'), tile);
    await task.button(/^Check/);
    await task.told(task.hook('feedback'), !task.wrong, [explanation, task.wrong && answer]);
    await task.heard(firstSound(sound));
  },
};
/** Nothing to answer here; the other checks see that they are on the page. */
const WITHOUT_ANSWER = new Set(['LetterGrid', 'WatchAndRepeat', 'Handwriting', 'HandwritingGuide']);

/** Does every exercise of the lesson, all right or all wrong. */
export async function solve(page: Page, wrong: boolean): Promise<string[]> {
  const faults: string[] = [];
  for (const [index, island] of (await page.locator('main astro-island').all()).entries()) {
    const [name, props] = await island.evaluate((item) => [JSON.parse(item.getAttribute('opts')!).name, item.getAttribute('props')!]);
    if (WITHOUT_ANSWER.has(name)) continue;
    const task = new Task(island, decode([0, JSON.parse(props)]), wrong);
    await page.evaluate(() => { (window as any).heard.length = 0; });
    if (!LEARNER[name]) task.faults.push('this check does not know how to answer it');
    else await LEARNER[name](task).catch((error: Error) => task.faults.push(error.message.split('\n')[0]));
    faults.push(...task.faults.map((fault) => `${name}, part ${index + 1} of the page, answered ${wrong ? 'wrong' : 'right'}: ${fault}`));
  }
  return faults;
}
