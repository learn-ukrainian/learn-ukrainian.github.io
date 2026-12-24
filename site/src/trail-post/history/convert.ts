// Turns an approved lesson page (render/draft.html) into lesson data. It stops at
// anything it does not know. It never drops a word silently.
import { Window, type Document, type Element, type HTMLElement } from 'happy-dom';
import { GO, type Block, type LessonData, type Picture, type Row } from './lesson.ts';

export function parsePage(html: string) {
  const window = new Window({
    settings: { disableJavaScriptEvaluation: true, disableCSSFileLoading: true },
  });
  window.document.write(html);
  writeOut(window.document);
  return window.document;
}

/** Some words of an old page appear only while its script runs. Write them into the page. */
function writeOut(page: Document) {
  const key = page.querySelector('ol.key');
  if (!key) return;
  // The name of the map that moves along with the story.
  const name = page.querySelector('.follow #now')?.textContent;
  if (name) {
    const title = page.createElement('p');
    title.className = 'map-title';
    title.textContent = name;
    key.parentElement!.prepend(title);
  }
  // Home towns: the story leads to them, but they have no number in the list.
  for (const row of Array.from(page.querySelectorAll('[data-home]')) as HTMLElement[]) {
    const mark = row.dataset.home!;
    const [, town, text] = scriptOf(page).match(mark + ":\\['([^']+)','([^']+)'\\]")!;
    row.dataset.at = mark;
    key.insertAdjacentHTML(
      'beforeend',
      `<li data-stop="${mark}"><strong class="nm">${town}</strong><span class="tx">${text}</span>` +
        `<a class="jump" href="#${row.id}">${GO}</a></li>`,
    );
  }
}
export const scriptOf = (page: Document) =>
  Array.from(page.querySelectorAll('script'), (el) => el.textContent).join('\n');
const squash = (text: string) => text.replace(/[ \t\r\n]+/g, ' ').trim();
const textOf = (el: Element | null) => squash(el?.textContent ?? '');
const has = (el: Element, ...names: string[]) => names.some((n) => el.classList.contains(n));
const kids = (el: Element) => Array.from(el.children) as HTMLElement[];
const unknown = (el: Element) =>
  new Error('Unknown part of the page: ' + el.outerHTML.slice(0, 160));
const escape = (text: string) =>
  text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

/** Links, emphasis and historic letters. Other attributes of the old page fall away. */
function fragment(el: Element, skip: string): string {
  let out = '';
  for (const node of Array.from(el.childNodes)) {
    if (node.nodeType === 3) out += escape(node.textContent ?? '');
    if (node.nodeType !== 1) continue;
    const child = node as unknown as Element;
    if (skip && child.matches(skip)) continue;
    const tag = child.tagName.toLowerCase();
    if (tag === 'br') {
      out += '<br>';
      continue;
    }
    const href = child.getAttribute('href');
    const kind = child.getAttribute('class');
    out +=
      '<' +
      tag +
      (kind ? ' class="' + kind + '"' : '') +
      (href ? ' href="' + escape(href).replaceAll('"', '%22') + '"' : '') +
      '>' +
      fragment(child, skip) +
      '</' +
      tag +
      '>';
  }
  return out;
}
const inline = (el: Element, skip = '') => squash(fragment(el, skip));

function picture(el: Element): Picture {
  const img = el.matches('img') ? el : el.querySelector('img')!;
  const frame = el.closest('figure, .shot') ?? el;
  const caption = frame.querySelector('figcaption');
  const label = frame.querySelector('.cap');
  const fold = el.closest('details')?.querySelector('summary');
  return {
    file: img.getAttribute('src')!.replace(/\.[a-z]+$/, ''),
    width: Number(img.getAttribute('width')),
    height: Number(img.getAttribute('height')),
    alt: squash(img.getAttribute('alt')!),
    ...(label ? { label: inline(label) } : {}),
    ...(caption ? { caption: inline(caption) } : {}),
    ...(fold ? { fold: inline(fold) } : {}),
  };
}

// A picture stands in its frame with its caption. Anything else in there is unknown.
const FRAME = 'figure, .shot, details, button.photo, img, figcaption, .cap, summary';
function checkFrame(frame: Element) {
  for (const el of [frame, ...Array.from(frame.querySelectorAll('*'))]) {
    if (!el.matches(FRAME) && !el.parentElement!.closest('figcaption, .cap, summary'))
      throw unknown(el);
  }
}

const isNote = (el: Element) => el.matches('aside, details.note, p.src');
function note(el: Element): Row['notes'][number] {
  const ref = el.querySelector('.ref') ?? el.querySelector(':scope > summary');
  const n = textOf(ref).match(/\d+/)?.[0];
  const holders = el.matches('details') ? kids(el).filter((c) => c.tagName === 'P') : [el];
  return {
    id: el.id || ref?.id || 'n' + n,
    ...(n ? { n } : {}),
    html: holders.map((p) => inline(p, '.ref')).join('<br>'),
  };
}

type Step = Pick<Row, 'body' | 'notes'>;

/** Text that follows a source note starts the next step, so each note stays with its text. */
function read(el: HTMLElement, steps: Step[]) {
  if (steps.at(-1)!.notes.length && !isNote(el) && !el.matches('div:not(.shot)'))
    steps.push({ body: [], notes: [] });
  const { body, notes } = steps.at(-1)!;
  const last = body.at(-1);
  if (isNote(el)) notes.push(note(el));
  else if (el.matches('div:not(.shot)')) for (const child of kids(el)) read(child, steps);
  else if (el.querySelector('img')) {
    checkFrame(el);
    const items = Array.from(el.querySelectorAll('img')).map(picture);
    if (last?.type === 'pictures') last.items.push(...items);
    else body.push({ type: 'pictures', items: items as [Picture] });
  } else if (el.matches('h3')) {
    const label = el.previousElementSibling;
    body.push({
      type: 'heading',
      ...(label?.matches('p.label') ? { label: inline(label) } : {}),
      html: inline(el),
    });
  } else if (el.matches('p')) {
    if (textOf(el) && !el.matches('.label')) body.push({ type: 'text', html: inline(el) });
  } else if (el.matches('ul, ol')) {
    body.push({ type: 'list', items: kids(el).map((li) => inline(li)) as [string] });
  } else if (el.matches('table')) {
    const cells = (tr: Element) => kids(tr).map((c) => inline(c)) as [string];
    body.push({
      type: 'table',
      head: cells(el.querySelector('thead tr')!),
      rows: Array.from(el.querySelectorAll('tbody tr')).map(cells) as [[string]],
    });
  } else throw unknown(el);
}

function row(el: HTMLElement): Row[] {
  const steps: Step[] = [{ body: [], notes: [] }];
  read(el, steps);
  const [{ body }] = steps;
  if (has(el, 'trio', 'duo') && body[0]?.type === 'pictures') body[0].across = true;
  const stop = el.dataset.at ?? el.dataset.stop;
  const lead = has(el, 'lead') || has(el.parentElement!, 'lead');
  return steps.map((step, i) => ({
    type: 'row',
    ...(i === 0 && el.id && !isNote(el) ? { id: el.id } : {}),
    ...(lead ? { kind: 'lead' as const } : has(el, 'myth') ? { kind: 'myth' as const } : {}),
    ...(stop ? { at: { stop, ...(el.dataset.lab ? { label: el.dataset.lab } : {}) } } : {}),
    ...step,
  }));
}
const rows = (els: HTMLElement[]) =>
  els.flatMap(row).filter((r) => r.body.length || r.notes.length) as [Row];

// ---- Drawings ----
type Rule = { selector: string; style: [string, string][]; weight: number };
const KEPT = new Set(['stop', 'region', 'lay', 'fx']);
const PRESENTATION =
  /^(?:fill|stroke|opacity|font|letter-spacing|text-anchor|paint-order|vector-effect)/;

function withoutAtRules(css: string) {
  let out = '';
  for (let i = 0; i < css.length; i++) {
    if (css[i] !== '@') {
      out += css[i];
      continue;
    }
    let depth = 0;
    do {
      i++;
      if (css[i] === '{') depth++;
      if (css[i] === '}') depth--;
    } while (i < css.length && (depth || css[i] !== '}'));
  }
  return out;
}

/** Style rules of the page that hold in every state and at every width. */
function rules(css: string): Rule[] {
  const flat = withoutAtRules(css.replace(/\/\*[\s\S]*?\*\//g, ''));
  const variables = new Map(
    [...flat.matchAll(/(--[\w-]+):([^;}]+)/g)].map(([, k, v]) => [k, v.trim()]),
  );
  const count = (text: string, mark: RegExp) => text.match(mark)?.length ?? 0;
  return [...flat.matchAll(/([^{}]+)\{([^{}]*)\}/g)]
    .flatMap(([, selectors, declarations]) => {
      const style = [...declarations.matchAll(/([\w-]+):([^;]+)/g)].map(
        ([, k, v]): [string, string] => [
          k,
          v.trim().replace(/var\((--[\w-]+)\)/g, (_, name: string) => variables.get(name) ?? ''),
        ],
      );
      return selectors.split(',').map((text) => {
        const selector = text.trim();
        const weight =
          100 * count(selector, /#/g) +
          10 * count(selector, /[.[]/g) +
          count(selector, /(?:^|[\s>+])[a-z]/g);
        return { selector, style, weight };
      });
    })
    .filter(({ selector }) => !/:|\.on\b|\*/.test(selector))
    .sort((a, b) => a.weight - b.weight);
}

/** A drawing carries its own colours and lettering, so no page needs its style sheet. */
function drawing(svg: Element, css: Rule[]) {
  for (const use of Array.from(svg.querySelectorAll('use'))) {
    const source = svg.ownerDocument.getElementById(use.getAttribute('href')!.slice(1));
    if (!source) throw unknown(use);
    const copy = source.cloneNode(true) as unknown as Element;
    copy.removeAttribute('id');
    use.replaceWith(copy);
  }
  // A place on a second map carries its number in a class: c2 is stop 2. A home town is h24.
  for (const place of Array.from(svg.querySelectorAll('g.town'))) {
    const mark = place.getAttribute('class')!.match(/\b(?:c(?=\d))?(h?\d+)\b/)?.[1];
    if (!mark) continue;
    place.setAttribute('data-stop', mark);
  }
  // The spoken name of a mark holds the words that stand on it, its number included.
  for (const mark of Array.from(svg.querySelectorAll('g[aria-label]'))) {
    const label = mark.getAttribute('aria-label')!;
    const texts = Array.from(mark.querySelectorAll('text'));
    for (const text of texts.slice(1)) text.before(' ');
    const words = texts.map(textOf).filter(Boolean);
    if (!words.length || label.includes(words.join(' '))) continue;
    const rest = label.replace(/^\d+\. /, '');
    const name = words[words.length - 1];
    const spoken = rest.includes(name) ? rest : name + '. ' + rest;
    mark.setAttribute('aria-label', spoken.replace(name, words.join(' ')));
  }
  const all = Array.from(svg.querySelectorAll('*'));
  const styles = new Map(all.map((el) => [el, new Map<string, string>()]));
  for (const { selector, style } of css) {
    for (const el of Array.from(svg.ownerDocument.querySelectorAll(selector))) {
      const own = styles.get(el);
      if (!own) continue;
      for (const [key, value] of style) {
        const short = key === 'font' && value.match(/^(.*?)([\d.]+px)(?:\/\S+)? (.+)$/);
        if (short) {
          if (/bold|\d{3}/.test(short[1])) own.set('font-weight', 'bold');
          if (short[1].includes('italic')) own.set('font-style', 'italic');
          own.set('font-size', short[2]);
          own.set('font-family', short[3]);
        } else if (PRESENTATION.test(key)) own.set(key, value);
      }
    }
  }
  for (const el of all) {
    for (const [key, value] of styles.get(el)!) el.setAttribute(key, value);
    // The town answers like a stop, but keeps the look of a town.
    if (el.matches('.town[data-stop]')) el.classList.add('stop');
    const kept = [...el.classList].filter((name) => KEPT.has(name));
    if (has(el, 'stop')) {
      el.setAttribute('role', 'button');
      el.setAttribute('tabindex', '0');
    }
    if (kept.length) el.setAttribute('class', kept.join(' '));
    else el.removeAttribute('class');
  }
  for (const name of ['class', 'id', 'data-full']) svg.removeAttribute(name);
  // The parser prints shapes with a closing tag. Shorten them again.
  return svg.outerHTML
    .replace(/<(path|circle|rect|line|polygon|polyline|ellipse)\b([^>]*)><\/\1>/g, '<$1$2/>')
    .replaceAll('&nbsp;', '\u00a0')
    .trim();
}

/** Each line of the legend with its small sample of the line or colour. */
function legend(el: Element, style: string) {
  const spans = Array.from(el.querySelectorAll(':scope > span'));
  if (spans.length) {
    const colour = (selector: string) =>
      style.match(new RegExp('\\.legend ' + selector + ':before\\{[^}]*background:(#\\w+)'))?.[1];
    return spans.map((span) => ({
      swatch:
        '<svg viewBox="0 0 26 5" width="26" height="5" aria-hidden="true"><rect width="26" height="5" fill="' +
        (colour('\\.' + span.className) ?? colour('span')) +
        '"/></svg>',
      html: inline(span),
    }));
  }
  return el.innerHTML.split('<br>').map((line) => {
    const holder = el.ownerDocument.createElement('p');
    holder.innerHTML = line;
    const svg = holder.querySelector('svg');
    return { ...(svg ? { swatch: drawing(svg, []) } : {}), html: inline(holder, 'svg') };
  });
}

function map(
  key: Element,
  drawings: string[],
  main: Element,
  script: string,
  style: string,
): Block {
  const lines = main.querySelector('.legend');
  const title = textOf(main.querySelector('.map-title'));
  const found = script.match(/\bVIEWS=(\{.*?\})[,;]/)?.[1];
  const views = Object.entries((found ? JSON.parse(found) : {}) as Record<string, number[]>);
  return {
    type: 'map',
    ...(title ? { title } : {}),
    drawings: drawings as [string],
    ...(lines ? { legend: legend(lines, style) as [never] } : {}),
    ...(views.length
      ? {
          views: views.map(([name, box]) => {
            const label = textOf(main.querySelector('.tabs [data-go="' + name + '"]'));
            return {
              name,
              ...(label ? { label } : {}),
              box: box as [number, number, number, number],
            };
          }),
        }
      : {}),
    stops: kids(key).map((li) => {
      const [name, text, small, mark, jump] = ['.nm', '.tx', 'small', '.n', '.jump'].map((s) =>
        li.querySelector(s),
      );
      // Some pages put the sources, not the place, into the small line.
      const after = Boolean(small && small.previousElementSibling === text);
      const to = jump?.getAttribute('href')?.slice(1);
      const go = jump && !jump.closest('.nm') ? textOf(jump) : GO;
      return {
        mark: li.dataset.stop!,
        ...(mark && has(mark, 'sq') ? { square: true as const } : {}),
        name: textOf(name),
        ...(small && !after ? { place: inline(small) } : {}),
        ...(text
          ? { html: inline(text) + (after ? '<br><small>' + inline(small!) + '</small>' : '') }
          : {}),
        ...(to ? { to } : {}),
        ...(go !== GO ? { go } : {}),
      };
    }) as [never],
  };
}

function dates(el: Element): Block {
  const heads = Array.from(
    el.parentElement!.querySelectorAll('.tlh > span, .tl-head > span, .yr.top > span'),
  ).map(textOf);
  const lines = Array.from(
    el.querySelectorAll(':scope > li, :scope > .tlr, :scope > .yr:not(.top)'),
  );
  return {
    type: 'dates',
    ...(heads.length ? { heads: heads.slice(-2) as [string, string] } : {}),
    rows: lines.map((line) => {
      const [date, here, world] = kids(line);
      const h = here && inline(here, '.who, .tag, .wh');
      const w = world && inline(world, '.who, .tag, .wh');
      return { date: textOf(date), ...(h ? { here: h } : {}), ...(w ? { world: w } : {}) };
    }) as [never],
  };
}

/** The short list of contents in the head of the page. */
export function navOf(page: Document): LessonData['nav'] {
  return Array.from(page.querySelectorAll('header nav a')).map((a) => {
    const target = page.getElementById(a.getAttribute('href')!.slice(1));
    if (!target) throw unknown(a);
    // A link to the whole story opens its first section.
    const first = target.matches('div') ? target.querySelector('section') : null;
    return { to: (first ?? target).id, label: textOf(a) };
  });
}

/** The font for historic letters that the page carries inside itself. */
export function fontOf(source: string) {
  const found = source.match(/font-family:Davnia;src:url\(data:font\/woff2;base64,([^)]+)\)/)?.[1];
  return found && Buffer.from(found, 'base64');
}

export function convertPage(source: string) {
  const page = parsePage(source);
  const main = page.querySelector('main') as HTMLElement;
  const gather = (selector: string) =>
    Array.from(page.querySelectorAll(selector))
      .map((el) => el.textContent)
      .join('\n');
  const style = gather('style');
  const css = rules(style);
  const script = scriptOf(page);
  const sections: LessonData['sections'][number][] = [];
  let cover: Picture | undefined;

  const side = (el: HTMLElement): Block => ({
    type: 'aside',
    ...(el.id ? { id: el.id } : {}),
    title: inline(el.querySelector('h3')!),
    rows: rows(kids(el).filter((c) => c.tagName !== 'H3')),
  });
  function blocks(el: HTMLElement): Block[] {
    const out: Block[] = [];
    for (const child of kids(el)) {
      if (child.matches('h2, .tl-head')) continue;
      const key = child.matches('ol.key') ? child : child.querySelector('ol.key');
      const last = out.at(-1);
      if (key) {
        const near = Array.from(child.querySelectorAll('svg.geo'));
        const drawn = near.length ? near : Array.from(main.querySelectorAll('.rail svg.geo'));
        out.push(
          map(
            key,
            drawn.map((svg) => drawing(svg, css)),
            main,
            script,
            style,
          ),
          ...rows(Array.from(child.querySelectorAll('aside')) as HTMLElement[]),
        );
      } else if (child.matches('.side')) {
        out.push(side(child));
      } else if (child.matches('.beside') && child.querySelector(':scope > .fig')) {
        const [figure, text] = kids(child);
        const [first, ...more] = row(figure);
        if (more.length) throw unknown(figure);
        out.push({
          type: 'beside',
          picture: { ...first, ...(child.id ? { id: child.id } : {}) },
          rows: rows(kids(text)),
        });
      } else if (child.matches('.tl, .line') || (el.id === 'dates' && child.matches('ol'))) {
        out.push(dates(child));
      } else if (child.matches('dl')) {
        out.push({
          type: 'words',
          items: Array.from(child.querySelectorAll('dt')).map((dt) => ({
            id: dt.id,
            word: inline(dt),
            meaning: inline(dt.nextElementSibling!),
          })) as [never],
        });
      } else if (child.matches('.prompt, ol.ask')) {
        const items = (child.matches('ol') ? kids(child) : [child]).map((ask) => {
          const [question, from] = ask.matches('li') ? [ask] : kids(ask);
          return { html: inline(question), ...(from ? { source: inline(from) } : {}) };
        });
        if (last?.type === 'questions') last.items.push(...items);
        else out.push({ type: 'questions', items: items as [never] });
      } else if (child.matches('.three')) out.push(...blocks(child));
      else {
        // A side story at the end of a row follows that row.
        const sides = kids(child).filter((c) => c.matches('.side'));
        for (const story of sides) story.remove();
        const kept = rows([child]);
        const only = !kept.length && child.id && sides.length ? { id: child.id } : {};
        out.push(...kept, ...sides.map((story) => ({ ...side(story), ...only })));
      }
    }
    return out;
  }
  function walk(el: HTMLElement) {
    for (const child of kids(el)) {
      if (child.matches('.cover')) {
        const figure = child.querySelector('figure');
        if (figure) {
          checkFrame(figure);
          cover = picture(figure);
        }
      } else if (child.matches('figure') && !sections.length) {
        checkFrame(child);
        cover = picture(child);
      } else if (child.matches('.story, .tour, .tale, .text, .two')) walk(child);
      else if (child.matches('section')) {
        const title = textOf(child.querySelector(':scope > h2'));
        sections.push({
          id: child.id || 'opening',
          ...(title ? { title } : {}),
          blocks: blocks(child) as [Block],
        });
      } else if (!child.matches('.here, .rail, .follow')) throw unknown(child);
    }
  }
  walk(main);
  const heading = main.querySelector('.cover h1')!;
  for (const br of Array.from(heading.querySelectorAll('br'))) br.replaceWith(' ');
  const label = textOf(main.querySelector('.cover .label'));
  const font = fontOf(source);
  return {
    title: textOf(heading),
    ...(label ? { label } : {}),
    period: textOf(main.querySelector('.cover .period')),
    ...(font ? { letters: true as const } : {}),
    ...(cover ? { cover } : {}),
    nav: navOf(page),
    sections: sections as LessonData['sections'],
  };
}
