import { closeButtons, initBookmarks, openDialog } from '../shell/reader';
import type { MapBlock } from './lesson';

const GO = 'До розповіді';

const byId = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const all = <T extends Element = HTMLElement>(query: string, root: ParentNode = document) =>
  Array.from(root.querySelectorAll<T>(query));
const calm = matchMedia('(prefers-reduced-motion: reduce)');

function goTo(target: Element, block: ScrollLogicalPosition = 'start') {
  target.scrollIntoView({ block });
  if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
  (target as HTMLElement).focus({ preventScroll: true });
}

/** A map answers from both sides: the drawing and the list light up together. */
function initMap(map: HTMLElement) {
  const drawings = map.querySelector<HTMLElement>('.l-drawings')!;
  const card = map.querySelector<HTMLElement>('.l-card')!;
  const views: NonNullable<MapBlock['views']> = JSON.parse(drawings.dataset.views ?? '[]');
  const svg = drawings.querySelector('svg')!;
  const layers = all<SVGElement>('[data-view]', svg);
  let frame = 0;

  // Names and marks keep their size on the screen while the map comes closer.
  function setBox(box: number[]) {
    svg.setAttribute('viewBox', box.join(' '));
    const scale = box[2] / views[0].box[2];
    for (const mark of all<SVGElement>('.fx', svg)) {
      const { x, y } = mark.dataset;
      mark.setAttribute('transform', `translate(${x} ${y}) scale(${scale})`);
    }
  }
  function show(name: string) {
    const view = views.find((v) => v.name === name);
    if (!view) return;
    for (const layer of layers) layer.toggleAttribute('hidden', layer.dataset.view !== name);
    for (const button of all('[data-view]', map.querySelector('.l-views')!))
      button.setAttribute('aria-pressed', String(button.dataset.view === name));
    cancelAnimationFrame(frame);
    if (calm.matches) return setBox(view.box);
    const from = svg.getAttribute('viewBox')!.split(' ').map(Number);
    let start = 0;
    const step = (time: number) => {
      start ||= time;
      const part = Math.min(1, (time - start) / 500);
      const eased = part * (2 - part);
      setBox(from.map((value, i) => value + (view.box[i] - value) * eased));
      if (part < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
  }
  function pick(mark: string) {
    const item = all('li[data-stop]', map).find((li) => li.dataset.stop === mark)!;
    const stops = all<SVGElement>('.stop', drawings);
    for (const stop of stops) stop.classList.toggle('on', stop.dataset.stop === mark);
    for (const li of all('li[data-stop]', map)) li.classList.toggle('on', li === item);
    const layer = layers.findLast((l) => l.querySelector('[data-stop="' + CSS.escape(mark) + '"]'));
    if (layer) show(layer.dataset.view!);
    const link = item.querySelector<HTMLAnchorElement>('strong a');
    const title = document.createElement('strong');
    const number = item.querySelector('.l-mark')!.textContent;
    title.textContent = (number && number + '. ') + item.querySelector('strong')!.textContent;
    const parts = all(':scope > small, :scope > .l-about', item).map((el) => el.cloneNode(true));
    const go = document.createElement('a');
    if (link) go.href = link.hash;
    go.textContent = item.querySelector('.l-own')?.textContent ?? GO;
    go.className = 'l-go';
    card.replaceChildren(title, ...parts, ...(link ? [go] : []));
  }
  map.addEventListener('click', (event) => {
    const target = event.target as Element;
    const stop = target.closest<HTMLElement>('[data-stop]');
    const region = target.closest<HTMLElement>('[data-go], button[data-view]');
    if (region) show(region.dataset.go ?? region.dataset.view!);
    else if (stop && !target.closest('a')) pick(stop.dataset.stop!);
  });
  drawings.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter' && event.key !== ' ') return;
    const control = (event.target as Element).closest('[tabindex]');
    if (!control) return;
    event.preventDefault();
    control.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  });
  return pick;
}

function initWords() {
  const dictionary = byId<HTMLDialogElement>('dictionary');
  for (const link of all<HTMLAnchorElement>('.lesson a.word')) {
    link.setAttribute('role', 'button');
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('keydown', (event) => {
      if (event.key === ' ') {
        event.preventDefault();
        link.click();
      }
    });
    link.addEventListener('click', (event) => {
      event.preventDefault();
      const entry = byId(link.hash.slice(1));
      const copy = (tag: string) =>
        Array.from(entry.querySelector(tag)!.childNodes, (node) => node.cloneNode(true));
      dictionary.querySelector('b')!.replaceChildren(...copy('dt'));
      dictionary.querySelector('p')!.replaceChildren(...copy('dd'));
      openDialog(dictionary);
    });
  }
}

function initPictures() {
  const zoom = byId<HTMLDialogElement>('zoom');
  const large = zoom.querySelector('img')!;
  const closer = zoom.querySelector<HTMLElement>('.l-closer')!;
  const enlarge = (on: boolean) =>
    closer.setAttribute('aria-pressed', String(zoom.classList.toggle('l-big', on)));
  for (const link of all<HTMLAnchorElement>('.l-photo')) {
    link.addEventListener('click', (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      const image = link.querySelector('img')!;
      large.src = link.href;
      large.alt = image.alt;
      large.width = image.width;
      zoom.classList.toggle('l-up', image.naturalHeight > image.naturalWidth);
      enlarge(false);
      openDialog(zoom);
    });
  }
  for (const control of [large, closer])
    control.addEventListener('click', () => enlarge(!zoom.classList.contains('l-big')));
}

export function initLesson() {
  closeButtons();
  byId('contents').onclick = () => openDialog(byId<HTMLDialogElement>('index'));
  initWords();
  initPictures();
  const maps = all('.l-map').map((map) => ({ map, pick: initMap(map) }));
  const back = byId('back');
  const here = byId('here');
  let origin: HTMLElement | undefined;

  document.addEventListener('click', (event) => {
    const link = (event.target as Element).closest<HTMLAnchorElement>('a[href^="#"]');
    if (!link || event.defaultPrevented) return;
    const target = byId(link.hash.slice(1));
    if (!target) return;
    event.preventDefault();
    link.closest('dialog')?.close();
    history.pushState(null, '', link.hash);
    origin = link.closest<HTMLElement>('.l-map') ?? undefined;
    back.hidden = !origin;
    goTo(target);
  });
  back.onclick = () => {
    back.hidden = true;
    if (origin) goTo(origin);
  };

  const article = document.querySelector('.lesson')!;
  const parts = all('.l-part');
  const remember = initBookmarks(parts);
  const steps = all('[data-at]');
  let queued = false;
  function track() {
    queued = false;
    const y = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) + 1;
    const above = (element: Element) => element.getBoundingClientRect().top <= y;
    const { top, height, bottom } = article.getBoundingClientRect();
    const progress = (y - top) / Math.max(1, height - innerHeight + y);
    byId('progress').style.width = Math.max(0, Math.min(1, progress)) * 100 + '%';
    if (top <= y && bottom >= y) remember(parts.findLast(above) ?? parts[0]);

    // While the story moves from place to place, a small button says where it is now.
    const step = steps.findLast(above);
    const place =
      step && maps.find(({ map }) => map.querySelector(`li[data-stop="${step.dataset.at}"]`));
    here.hidden = !place || place.map.getBoundingClientRect().top < innerHeight;
    if (!place || here.hidden) return;
    const name = place.map.querySelector(`li[data-stop="${step.dataset.at}"] strong`)!.textContent;
    const label = 'На карті: ' + (step.dataset.label ?? name);
    here.textContent = label;
    here.setAttribute('aria-label', label);
    // The bar has room for two rows. A longer label shows only its place, and a screen reader
    // still gets the whole label.
    const text = document.createRange();
    text.selectNodeContents(here);
    const rows = new Set(Array.from(text.getClientRects(), ({ top }) => Math.round(top)));
    if (rows.size > 2) here.textContent = label.split(' · ')[0];
    here.onclick = () => {
      place.pick(step.dataset.at!);
      goTo(place.map);
    };
  }
  const draw = () => {
    if (!queued) requestAnimationFrame(track);
    queued = true;
  };
  addEventListener('scroll', draw, { passive: true });
  addEventListener('resize', draw);
  track();
}
