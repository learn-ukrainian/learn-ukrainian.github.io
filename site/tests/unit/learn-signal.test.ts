// The reading signals must not call a skimmed, hidden or idle page "read", must never send
// what a learner typed, and must not break a page whose counter is blocked.
import { readFileSync } from 'node:fs';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { initLearnSignal, WORDS_PER_SECOND } from '../../src/trail-post/learn-signal';

const SCREEN = 600;
const WORDS = 55; // Ten seconds of reading.
const sent: string[] = [];
let scroll = 0;
let shown = 'visible';
let listeners: AbortController;

/** Four paragraphs of one screen each, two in each part. */
function open(html = '') {
  const text = 'слово '.repeat(WORDS);
  const part = `<section class="chapter"><div class="par"><p>${text}</p></div><div class="par"><p>${text}</p></div></section>`;
  document.body.innerHTML = part + part + html;
  document.querySelectorAll('.par p').forEach((p, i) => {
    p.getBoundingClientRect = () => new DOMRect(0, i * SCREEN - scroll, 300, SCREEN);
  });
  initLearnSignal();
}
const read = (seconds: number) => vi.advanceTimersByTime(seconds * 1000);
const click = (selector: string) => document.querySelector<HTMLElement>(selector)!.click();

beforeEach(() => {
  vi.useFakeTimers();
  sent.length = 0;
  scroll = 0;
  shown = 'visible';
  // Each test gets its own page; the listeners of the last one go with it.
  listeners = new AbortController();
  const add = document.addEventListener.bind(document);
  vi.spyOn(document, 'addEventListener').mockImplementation((type: string, listener: never) =>
    add(type, listener, { signal: listeners.signal }),
  );
  vi.spyOn(document, 'visibilityState', 'get').mockImplementation(() => shown as 'visible');
  vi.stubGlobal('innerHeight', SCREEN);
  history.replaceState(null, '', '/bio/test/?theme=dark');
  document.addEventListener('click', (event) => event.preventDefault());
  window.goatcounter = { count: (vars) => sent.push(vars!.path!) };
});
afterEach(() => {
  listeners.abort();
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

test('half and end are sent once each, when that much text had time to be read', () => {
  expect(WORDS / WORDS_PER_SECOND).toBe(10);
  open();
  read(10);
  scroll = SCREEN;
  read(9);
  expect(sent).toEqual([]);
  read(2);
  expect(sent).toEqual(['half:/bio/test']);
  scroll = 2 * SCREEN;
  read(11);
  scroll = 3 * SCREEN;
  read(11);
  read(60);
  expect(sent).toEqual(['half:/bio/test', 'end:/bio/test']);
});

test('scrolling through, waiting on one screen and jumping to the end are not reading', () => {
  open();
  for (scroll = 0; scroll < 4 * SCREEN; scroll += SCREEN) read(1);
  scroll = 3 * SCREEN;
  read(600);
  expect(sent).toEqual([]);
});

test('only the lines on the screen count, not the ones above it', () => {
  open();
  // Only the last line of each paragraph shows, for as long as the whole paragraph needs.
  vi.stubGlobal('innerHeight', SCREEN / 6);
  for (let i = 1; i <= 4; i++) {
    scroll = i * SCREEN - SCREEN / 6;
    read(11);
  }
  expect(sent).toEqual([]);
});

test('a page zoomed with two fingers counts only what the glass shows', () => {
  open();
  const glass = { offsetTop: (SCREEN * 5) / 6, offsetLeft: 0, height: SCREEN / 6, width: 300 };
  vi.stubGlobal('visualViewport', glass);
  for (let i = 0; i < 4; i++) {
    scroll = i * SCREEN;
    read(11);
  }
  expect(sent).toEqual([]);
});

test('text moved off the side of a zoomed page is not being read, half a line is', () => {
  open();
  const glass = { offsetTop: 0, offsetLeft: 290, height: SCREEN, width: 150 };
  vi.stubGlobal('visualViewport', glass);
  for (scroll = 0; scroll < 4 * SCREEN; scroll += SCREEN) read(11);
  expect(sent).toEqual([]);
  glass.offsetLeft = 150;
  for (scroll = 0; scroll < 4 * SCREEN; scroll += SCREEN) read(11);
  expect(sent).toEqual(['half:/bio/test', 'end:/bio/test']);
});

test('the last quarter is a quarter of the words, also when the last paragraphs are short', () => {
  const words = [60, ...Array(20).fill(1)];
  document.body.innerHTML = `<section class="chapter"><div class="par">${words
    .map((count) => `<p>${'слово '.repeat(count)}</p>`)
    .join('')}</div></section>`;
  document.querySelectorAll('.par p').forEach((p, i) => {
    const top = i ? SCREEN + (i - 1) * 30 : 0;
    p.getBoundingClientRect = () => new DOMRect(0, top - scroll, 300, i ? 30 : SCREEN);
  });
  initLearnSignal();
  read(11);
  // The last seven of 80 words: a quarter of the lines, but not of the words.
  scroll = SCREEN + 13 * 30;
  read(30);
  expect(sent).toEqual(['half:/bio/test']);
  scroll = SCREEN;
  read(5);
  expect(sent).toEqual(['half:/bio/test', 'end:/bio/test']);
});

test('the first half and a jump to the last line are not the whole story', () => {
  open();
  read(11);
  scroll = SCREEN;
  read(11);
  scroll = 4 * SCREEN - SCREEN / 6;
  vi.stubGlobal('innerHeight', SCREEN / 6);
  read(60);
  expect(sent).toEqual(['half:/bio/test']);
});

test('a page in the background and a page behind an open dialog are not being read', () => {
  open('<dialog></dialog>');
  shown = 'hidden';
  read(30);
  shown = 'visible';
  document.querySelector('dialog')!.setAttribute('open', '');
  read(30);
  document.querySelector('dialog')!.removeAttribute('open');
  scroll = SCREEN;
  read(10);
  expect(sent).toEqual([]);
});

test('the second half counts for a reader who comes back to a saved place', () => {
  open();
  scroll = 2 * SCREEN;
  read(11);
  scroll = 3 * SCREEN;
  read(11);
  expect(sent).toEqual(['half:/bio/test', 'end:/bio/test']);
});

test('the story of a history lesson ends before its map, dates and words', () => {
  const row = (text: string) => `<div class="l-text"><p>${text}</p><ul><li>${text}</li></ul></div>`;
  document.body.innerHTML =
    `<section class="l-part">${row('слово '.repeat(5))}</section>` +
    `<section class="l-part"><ol class="l-dates"></ol></section>` +
    `<section class="l-part">${row('слово '.repeat(500))}</section>`;
  for (const element of document.querySelectorAll('p, li'))
    element.getBoundingClientRect = () => new DOMRect(0, 0, 300, 20);
  initLearnSignal();
  read(2);
  expect(sent).toEqual(['half:/bio/test', 'end:/bio/test']);
});

test('exercises count when every one was tried, and other clicks do not', () => {
  open(`<details id="practice">
    <div data-pick="a"><button class="card" id="one"></button><button class="card" id="two"></button><p id="text"></p></div>
    <div data-choices="b"><button data-for="x" id="three"></button></div>
    <button data-reveal id="four"></button></details>`);
  for (const id of ['#one', '#two', '#text', '#three']) click(id);
  expect(sent).toEqual([]);
  click('#four');
  click('#four');
  expect(sent).toEqual(['exercises:/bio/test']);
});

test('only a link to another page of ours is going on', () => {
  open(`<a id="here" href="#ch2"></a><a id="picture" href="/bio/test/map.webp"></a>
    <a id="out" href="https://example.org/page/"></a><a href="/hist/"><b id="on"></b></a>`);
  for (const id of ['#here', '#picture', '#out']) click(id);
  expect(sent).toEqual([]);
  const middle = (button: number) =>
    document
      .querySelector('#on')!
      .dispatchEvent(new MouseEvent('auxclick', { button, bubbles: true, cancelable: true }));
  middle(2);
  expect(sent).toEqual([]);
  middle(1);
  click('#on');
  expect(sent).toEqual(['next:/bio/test']);
});

test('a missing or failing counter leaves the page alone, and other pages send nothing', () => {
  const link = '<a id="on" href="/hist/"></a>';
  open(link);
  window.goatcounter = undefined;
  expect(() => read(40)).not.toThrow();
  window.goatcounter = {
    count: () => {
      throw new Error('blocked');
    },
  };
  expect(() => click('#on')).not.toThrow();

  listeners.abort();
  window.goatcounter = { count: (vars) => sent.push(vars!.path!) };
  document.body.innerHTML = link;
  initLearnSignal();
  click('#on');
  expect(sent).toEqual([]);
});

test('an old bookmark that switched the counter off never switches it on again', () => {
  vi.stubGlobal('alert', () => {});
  history.replaceState(null, '', '/#toggle-goatcounter');
  window.goatcounter = { no_onload: true };
  for (let opened = 0; opened < 2; opened++) {
    new Function(readFileSync('public/count.js', 'utf8'))();
    expect(localStorage.getItem('skipgc')).toBe('t');
  }
  localStorage.removeItem('skipgc');
});

test('the counter never sends a typed word and leaves out our own machines', () => {
  history.replaceState(null, '', '/search/?q=secret');
  vi.spyOn(document, 'referrer', 'get').mockReturnValue('https://example.org/search/?q=secret');
  window.goatcounter = { no_onload: true };
  new Function(readFileSync('public/count.js', 'utf8'))();
  const { get_data, filter } = window.goatcounter as unknown as {
    get_data: () => Record<string, unknown>;
    filter: () => string | false;
  };
  const data = get_data();
  expect(data).toMatchObject({ p: '/search/', r: 'https://example.org/search/' });
  expect(JSON.stringify(data)).not.toContain('secret');
  for (const hostname of ['localhost', '127.0.0.1', '[::1]']) {
    vi.stubGlobal('location', { hostname, protocol: 'http:' });
    expect(filter(), hostname).toBeTruthy();
  }
});
