/**
 * The trail: the parts of a lesson beside the text, with a mark at the part on the screen.
 * On a narrow screen it is one line at the top that opens to the list. Without this script the list stays open.
 */
export function initTrail(root: ParentNode = document): void {
  const trail = root.querySelector<HTMLElement>('[data-trail]');
  if (!trail) return;
  const button = trail.querySelector('button')!;
  const links = [...trail.querySelectorAll<HTMLAnchorElement>('ol a')];
  const parts = links.map((link) => document.getElementById(link.hash.slice(1))!);
  const open = (value: boolean) => button.setAttribute('aria-expanded', String(value));
  trail.dataset.ready = '';

  let current = -1;
  const mark = () => {
    const line = innerHeight * 0.3;
    const last = scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
    const next = last ? parts.length - 1 : Math.max(0, parts.findLastIndex((part) => part.getBoundingClientRect().top <= line));
    if (next === current) return;
    current = next;
    links.forEach((link, index) => {
      link.parentElement!.dataset.walked = String(index <= current);
      if (index === current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    button.querySelector('b')!.textContent = links[current].textContent;
    button.querySelector('span')!.textContent = `${current + 1} / ${parts.length}`;
  };

  // Exercises above the part change height while they load, so the part is held in place until they have settled.
  const hold = (part: HTMLElement) => {
    const settle = new ResizeObserver(() => part.scrollIntoView({ behavior: 'instant' }));
    settle.observe(part.parentElement!);
    const stop = () => settle.disconnect();
    setTimeout(stop, 2500);
    for (const type of ['wheel', 'touchstart', 'keydown', 'pointerdown']) addEventListener(type, stop, { once: true, passive: true });
  };

  button.addEventListener('click', () => open(button.getAttribute('aria-expanded') !== 'true'));
  links.forEach((link, index) => link.addEventListener('click', () => {
    open(false);
    hold(parts[index]);
  }));
  document.addEventListener('click', (event) => { if (!trail.contains(event.target as Node)) open(false); });
  trail.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape' || button.getAttribute('aria-expanded') !== 'true') return;
    open(false);
    button.focus();
  });
  addEventListener('scroll', mark, { passive: true });
  addEventListener('resize', mark);
  mark();
}
