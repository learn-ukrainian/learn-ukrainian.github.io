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

  const way = root.querySelector<HTMLAnchorElement>('[data-way-back]');
  const greet = () => {
    const number = lastLesson();
    const last =
      way && links.find((link) => link.dataset.title && link.dataset.lesson === `${number}`);
    if (last) {
      way.href = last.href;
      way.querySelector('b')!.textContent = `Lesson ${number}. ${last.dataset.title}`;
      root.querySelector<HTMLElement>('[data-first]')?.toggleAttribute('hidden', number === 1);
    }
    for (const link of links) link.toggleAttribute('data-here', link === last);
    for (const part of root.querySelectorAll<HTMLElement>('[data-for]'))
      part.hidden = part.dataset.for !== (last ? 'back' : 'new');
  };
  greet();
  // The Back button can bring the page back as it was left, without running this script again.
  window.addEventListener('pageshow', greet);
  root.querySelector('[data-forget]')?.addEventListener('click', () => {
    forgetLesson();
    greet();
    root.querySelector<HTMLElement>('[data-for="new"] a')?.focus();
  });
}
