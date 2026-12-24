/**
 * The last lesson opened in this browser: one number in localStorage, no account, nothing is sent.
 * The entrance reads it; a lesson page calls `rememberLesson` with its own number.
 */
export const LAST_LESSON_KEY = 'lu-a1-course:last-lesson';

/** Storage can be blocked. Then the page simply greets everybody as new. */
function use<T>(action: (storage: Storage) => T): T | null {
  try {
    return action(window.localStorage);
  } catch {
    return null;
  }
}

export const rememberLesson = (number: number) =>
  use((storage) => storage.setItem(LAST_LESSON_KEY, String(number)));
export const forgetLesson = () => use((storage) => storage.removeItem(LAST_LESSON_KEY));
export function lastLesson(): number | null {
  const saved = use((storage) => storage.getItem(LAST_LESSON_KEY));
  return saved && /^[1-9]\d{0,2}$/.test(saved) ? Number(saved) : null;
}

/**
 * Greet somebody who comes back, if the remembered lesson is open on this page.
 *
 * An open lesson is a link with `data-lesson`, and in the list of lessons also `data-title`. What only a new
 * reader or only a returning one should see has `data-for="new"` or `data-for="back"`.
 */
export function initReturn(root: ParentNode = document): void {
  const links = [...root.querySelectorAll<HTMLAnchorElement>('a[data-lesson]')];
  // A lesson page remembers itself; the click also counts, so nothing is lost if that page does not.
  for (const link of links)
    link.addEventListener('click', () => rememberLesson(Number(link.dataset.lesson)));

  const number = lastLesson();
  const link = links.find((item) => item.dataset.title && Number(item.dataset.lesson) === number);
  const way = root.querySelector<HTMLAnchorElement>('[data-way-back]');
  if (!link || !way) return;

  way.href = link.href;
  way.querySelector('b')!.textContent = `Lesson ${number}. ${link.dataset.title}`;
  root.querySelector<HTMLElement>('[data-first]')!.hidden = number === 1;
  const greet = (reader: 'new' | 'back') => {
    for (const part of root.querySelectorAll<HTMLElement>('[data-for]'))
      part.hidden = part.dataset.for !== reader;
    link.toggleAttribute('data-here', reader === 'back');
  };
  greet('back');
  root.querySelector('[data-forget]')!.addEventListener('click', () => {
    forgetLesson();
    greet('new');
    root.querySelector<HTMLElement>('[data-for="new"] a')?.focus();
  });
}
