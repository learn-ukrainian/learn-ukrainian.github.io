// How far a story is read, as four events of the visit counter: docs/runbooks/learner-signals.md.
// An event says only "half:/bio/roksolana". Nothing is kept on the reader's device.

/** Twice the 165 words a minute that the pages promise: faster than this is not reading. */
export const WORDS_PER_SECOND = 5.5;

const EXERCISE = '[data-pick], [data-choices], [data-reveal]';

export function initLearnSignal() {
  const { origin, pathname } = location;
  const sent = new Set<string>();
  function send(signal: 'half' | 'end' | 'exercises' | 'next') {
    if (sent.has(signal)) return;
    sent.add(signal);
    // Empty on purpose: the counter would fill in the page title and the previous page.
    const event = {
      // The counter keeps page addresses without the last slash.
      path: signal + ':' + pathname.replace(/\/$/, ''),
      title: '',
      referrer: '',
      event: true,
    };
    try {
      window.goatcounter?.count?.(event);
    } catch {
      /* The counter is blocked. The page goes on. */
    }
  }

  // A history lesson goes on after its story with a map, dates and a word list.
  const sections = Array.from(document.querySelectorAll('.chapter, .l-part'));
  const after = sections.findIndex((section) => section.querySelector('.l-map, .l-dates'));
  const texts = (after > 0 ? sections.slice(0, after) : sections)
    .flatMap((section) =>
      Array.from(section.querySelectorAll('.par p, .l-text > p, .l-text > ul > li')),
    )
    .map((element) => {
      const words = element.textContent!.trim().split(/\s+/).length;
      return { element, words, left: words };
    });
  if (!texts.length) return;
  const total = texts.reduce((sum, { words }) => sum + words, 0);
  const last = texts[texts.length - 1];

  // Each second gives the reader a few words of the text on the screen, from the top down.
  // An open page that nobody scrolls therefore never gets past its first screen.
  const timer = setInterval(() => {
    if (document.visibilityState !== 'visible' || document.querySelector('dialog[open]')) return;
    const mast = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
    let budget = WORDS_PER_SECOND;
    for (const text of texts) {
      if (!text.left) continue;
      const { top, bottom, height } = text.element.getBoundingClientRect();
      if (!height || bottom <= mast || top >= innerHeight) continue;
      const below = Math.max(0, (bottom - innerHeight) / height) * text.words;
      const read = Math.min(budget, Math.max(0, text.left - below));
      text.left -= read;
      budget -= read;
      if (!budget) break;
    }
    if (texts.reduce((sum, { left }) => sum + left, 0) > total / 2) return;
    send('half');
    if (last.left) return;
    send('end');
    clearInterval(timer);
  }, 1000);

  const exercises = document.querySelectorAll(`#practice :is(${EXERCISE})`).length;
  const done = new Set<Element>();
  document.addEventListener('click', (event) => {
    const target = event.target as Element;
    const exercise = target.closest('.card, [data-for], [data-reveal]')?.closest(EXERCISE);
    if (exercise?.closest('#practice')) done.add(exercise);
    if (exercises && done.size === exercises) send('exercises');

    const link = target.closest<HTMLAnchorElement>('a[href]');
    if (link?.origin === origin && link.pathname !== pathname && link.pathname.endsWith('/'))
      send('next');
  });
}
