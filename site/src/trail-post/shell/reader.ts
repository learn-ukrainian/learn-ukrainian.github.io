import { initExercises } from './exercises';
import type { Story } from './story';

const byId = (id: string) => document.getElementById(id)!;
const select = <T extends HTMLElement = HTMLElement>(query: string) =>
  document.querySelector<T>(query)!;
const narrow = matchMedia('(max-width: 960px)');

function setMap(open: boolean) {
  select('.maphead').setAttribute('aria-expanded', String(open));
  byId('panel').hidden = !open;
}

export function openDialog(dialog: HTMLDialogElement) {
  dialog.showModal();
  dialog.scrollTop = 0;
  dialog.querySelector('button')!.focus({ preventScroll: true });
}

/** The first button of a dialog closes it, and so does a click beside it. */
export function closeButtons() {
  for (const dialog of document.querySelectorAll('dialog')) {
    dialog.querySelector('button')!.onclick = () => dialog.close();
    dialog.onclick = (event) => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      if (
        event.clientX < rect.left ||
        event.clientX > rect.right ||
        event.clientY < rect.top ||
        event.clientY > rect.bottom
      )
        dialog.close();
    };
  }
}

function initDialogs() {
  closeButtons();
  byId('contents').onclick = () => openDialog(select<HTMLDialogElement>('#index'));
  const dictionary = select<HTMLDialogElement>('#dictionary');
  const glossary: Story['glossary'] = JSON.parse(dictionary.dataset.words!);
  for (const button of document.querySelectorAll<HTMLElement>('.word')) {
    button.onclick = () => {
      const entry = glossary[Number(button.dataset.word)];
      dictionary.querySelector('b')!.textContent = entry.word;
      dictionary.querySelector('p')!.textContent = entry.meaning;
      dictionary.querySelector('small')!.textContent = entry.source;
      openDialog(dictionary);
    };
  }
  for (const link of document.querySelectorAll<HTMLAnchorElement>('.fn')) {
    link.onclick = (event) => {
      event.preventDefault();
      const proof = select<HTMLDialogElement>('#proof');
      const excerpt = select('.excerpt');
      if (link.dataset.e) {
        const notes = link.dataset.e.split(',').map((id) => {
          const clone = byId('e' + id).cloneNode(true) as HTMLElement;
          clone.removeAttribute('id');
          return clone;
        });
        excerpt.replaceChildren(...notes);
        proof.querySelector<HTMLAnchorElement>(':scope > a')!.href = link.hash;
      } else {
        const evidence = byId(link.hash.slice(1)).querySelector('span')!;
        excerpt.replaceChildren(evidence.cloneNode(true));
      }
      openDialog(proof);
    };
  }
}

export function initBookmarks(chapters: HTMLElement[]) {
  const key = 'lu-trail:v1:' + location.pathname;
  const checkbox = select<HTMLInputElement>('#remember');
  const resume = select<HTMLAnchorElement>('#resume');
  const unavailable = () => {
    checkbox.checked = false;
    select('.bookmark [role=status]').hidden = false;
  };
  let saved: string | null = null;
  try {
    saved = localStorage.getItem(key);
    if (chapters.some((c) => c.id === saved)) {
      checkbox.checked = true;
      resume.href = '#' + saved;
      resume.hidden = false;
    }
  } catch {
    unavailable();
  }
  let current = chapters[0].id;
  function save() {
    try {
      if (checkbox.checked) {
        localStorage.setItem(key, current);
        saved = current;
        resume.href = '#' + saved;
      } else {
        localStorage.removeItem(key);
        saved = null;
      }
      resume.hidden = !checkbox.checked;
      select('.bookmark [role=status]').hidden = true;
    } catch {
      unavailable();
    }
  }
  checkbox.onchange = save;
  return (chapter: HTMLElement) => {
    current = chapter.id;
    if (checkbox.checked && saved !== current) save();
  };
}

export function initReader() {
  const practice = document.getElementById('practice');
  if (practice) initExercises(practice);
  initDialogs();
  const chapters = Array.from(document.querySelectorAll<HTMLElement>('.chapter'));
  const remember = initBookmarks(chapters);
  const atlas = byId('atlas');
  const stops: Story['stops'] = JSON.parse(atlas.dataset.stops!);
  const positions = stops.map((stop) => byId('a' + stop.paragraph));
  const article = select('article');
  const maps = document.querySelectorAll<HTMLElement>('[data-map]');
  const prev = select<HTMLButtonElement>('#prev');
  const next = select<HTMLButtonElement>('#nextCh');
  const link = select<HTMLAnchorElement>('#chapterlink');
  let chapter = -1;
  let active = -1;
  let queued = false;
  function track() {
    queued = false;
    // Match fragment navigation, allowing for fractional layout pixels rounded by scrolling.
    const y = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) + 1;
    const rect = article.getBoundingClientRect();
    const progress = (y - rect.top) / Math.max(1, rect.height - innerHeight + y);
    byId('progress').style.width = Math.max(0, Math.min(1, progress)) * 100 + '%';
    const current = Math.max(
      0,
      chapters.findLastIndex((c) => c.getBoundingClientRect().top <= y),
    );
    if (rect.top <= y && rect.bottom >= y) remember(chapters[current]);
    if (current !== chapter) {
      chapter = current;
      link.href = '#' + chapters[chapter].id;
      link.textContent = 'Частина ' + (chapter + 1) + ' / ' + chapters.length;
      prev.disabled = chapter === 0;
      next.disabled = chapter === chapters.length - 1;
    }
    const index = Math.max(
      0,
      positions.findLastIndex((p) => p.getBoundingClientRect().top <= y),
    );
    if (index === active) return;
    active = index;
    const stop = stops[index];
    byId('town').textContent = stop.town;
    byId('era').textContent = stop.date;
    byId('approx').hidden = !stop.approx;
    maps.forEach((map, i) => {
      map.hidden = i !== stop.map;
      for (const place of map.querySelectorAll('[data-place]')) {
        place.classList.toggle('active', place.getAttribute('data-place') === String(stop.pin));
      }
      for (const layer of map.querySelectorAll('[data-layer]')) {
        layer.toggleAttribute('hidden', layer.getAttribute('data-layer') !== stop.layer);
      }
    });
  }
  function draw() {
    if (!queued) requestAnimationFrame(track);
    queued = true;
  }
  function reveal(hash: string) {
    const target = byId(hash.slice(1));
    if (!target) return;
    for (let node: HTMLElement | null = target; node; node = node.parentElement) {
      if (node instanceof HTMLDetailsElement) node.open = true;
    }
    if (narrow.matches) setMap(false);
    requestAnimationFrame(() => {
      target.scrollIntoView();
      if (!target.matches('a,button')) target.tabIndex = -1;
      target.focus({ preventScroll: true });
      draw();
    });
  }
  document.addEventListener('click', (event) => {
    const anchor = (event.target as Element).closest<HTMLAnchorElement>('a[href^="#"]');
    if (!anchor || event.defaultPrevented) return;
    anchor.closest('dialog')?.close();
    reveal(anchor.hash);
  });
  prev.onclick = () => {
    location.hash = chapters[chapter - 1].id;
  };
  next.onclick = () => {
    location.hash = chapters[chapter + 1].id;
  };
  select('.maphead').onclick = () => {
    setMap(Boolean(byId('panel').hidden));
    draw();
  };
  narrow.addEventListener('change', () => {
    setMap(!narrow.matches);
    draw();
  });
  setMap(!narrow.matches);
  addEventListener('scroll', draw, { passive: true });
  addEventListener('resize', draw);
  addEventListener('hashchange', () => reveal(location.hash));
  if (location.hash) reveal(location.hash);
  track();
}
