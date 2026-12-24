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
  // About a line each, so that only what was really on the screen can count.
  const lines = (after > 0 ? sections.slice(0, after) : sections)
    .flatMap((section) =>
      Array.from(section.querySelectorAll('.par p, .l-text > p, .l-text > ul > li')),
    )
    .flatMap((element) => {
      const words = element.textContent!.trim().split(/\s+/).length;
      const count = Math.ceil(words / 10);
      return Array.from({ length: count }, (_, i) => ({
        element,
        from: i / count,
        to: (i + 1) / count,
        left: words / count,
      }));
    });
  if (!lines.length) return;
  const unread = () => Math.round(lines.reduce((sum, { left }) => sum + left, 0));
  const total = unread();
  const last = lines[lines.length - 1];

  // Each second gives the reader a few words of the text on the screen, from the top down.
  // An open page that nobody scrolls therefore never gets past its first screen.
  const timer = setInterval(() => {
    if (document.visibilityState !== 'visible' || document.querySelector('dialog[open]')) return;
    const mast = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
    let budget = WORDS_PER_SECOND;
    for (const line of lines) {
      if (!line.left) continue;
      const { top, height } = line.element.getBoundingClientRect();
      if (!height || top + height * line.from < mast || top + height * line.to > innerHeight + 1)
        continue;
      const read = Math.min(budget, line.left);
      line.left -= read;
      budget -= read;
      if (!budget) break;
    }
    if (unread() > total / 2) return;
    send('half');
    if (last.left) return;
    send('end');
    clearInterval(timer);
  }, 1000);

  const exercises = document.querySelectorAll(`#practice :is(${EXERCISE})`).length;
  const done = new Set<Element>();
  function follow(event: MouseEvent) {
    const link = (event.target as Element).closest<HTMLAnchorElement>('a[href]');
    if (link?.origin === origin && link.pathname !== pathname && link.pathname.endsWith('/'))
      send('next');
  }
  document.addEventListener('click', (event) => {
    const exercise = (event.target as Element)
      .closest('.card, [data-for], [data-reveal]')
      ?.closest(EXERCISE);
    if (exercise?.closest('#practice')) done.add(exercise);
    if (exercises && done.size === exercises) send('exercises');
    follow(event);
  });
  // The middle button opens a link in a new tab; the right one only shows a menu.
  document.addEventListener('auxclick', (event) => {
    if (event.button === 1) follow(event);
  });
}
