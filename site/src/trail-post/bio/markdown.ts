import { familyHeading, storySources, type Story } from '../shell/story';
import type { loadPublished } from './catalog';
import { CHROME_STRINGS } from '../../lib/i18n/chrome';

export const SITE_ORIGIN = 'https://learn-ukrainian.github.io';

export type PublishedStory = ReturnType<typeof loadPublished>[number];
export type BiographyMarkdownInput = Story & { slug?: string };

type HtmlNode = TextNode | ElementNode;

interface TextNode {
  type: 'text';
  value: string;
}

interface ElementNode {
  type: 'element';
  tag: string;
  attrs: Record<string, string>;
  children: HtmlNode[];
}

const VOID_TAGS = new Set([
  'area',
  'base',
  'br',
  'col',
  'embed',
  'hr',
  'img',
  'input',
  'link',
  'meta',
  'param',
  'source',
  'track',
  'wbr',
  'path',
  'use',
  'circle',
  'rect',
  'line',
  'polygon',
  'polyline',
]);

const SKIPPED_SUBTREES = new Set(['svg', 'script', 'style']);
const NOTE_CODE = '[А-ЯІЇЄҐ][а-яіїєґ]?\\d+';
const NOTE_CODES_RE = new RegExp(`^${NOTE_CODE}(?:\\s*[·,;]\\s*${NOTE_CODE})*$`, 'u');
const NUMBERED_NOTE_HREF_RE = /^#ref-note(\d+)$/;

export function isFragmentNavigationLabel(label: string): boolean {
  const text = label.trim();
  if (/^абзац(?:и)?\s+\d/iu.test(text) || NOTE_CODES_RE.test(text.replace(/\s*↗$/, ''))) {
    return false;
  }
  return /[↗↑←→]$|^[↗↑←→]|^(?:перейти (?:до|на)|повернутися (?:до|на|назад)|назад до|jump to|skip to|back to|return to)\s/iu.test(
    text,
  );
}

const BLOCK_TAGS = new Set([
  'article',
  'aside',
  'blockquote',
  'details',
  'div',
  'figcaption',
  'figure',
  'footer',
  'h1',
  'h2',
  'h3',
  'h4',
  'h5',
  'h6',
  'header',
  'hr',
  'li',
  'main',
  'nav',
  'ol',
  'p',
  'pre',
  'section',
  'summary',
  'table',
  'ul',
]);

const NAMED_ENTITIES: Record<string, string> = {
  amp: '&',
  lt: '<',
  gt: '>',
  quot: '"',
  apos: "'",
  nbsp: ' ',
  mdash: '—',
  ndash: '–',
  laquo: '«',
  raquo: '»',
  hellip: '…',
  lsquo: '‘',
  rsquo: '’',
  ldquo: '“',
  rdquo: '”',
  middot: '·',
  bull: '•',
  copy: '©',
  reg: '®',
  trade: '™',
  times: '×',
  divide: '÷',
  plusmn: '±',
  deg: '°',
  sect: '§',
  para: '¶',
  dagger: '†',
  Dagger: '‡',
  rarr: '→',
  larr: '←',
  uarr: '↑',
  darr: '↓',
  nearr: '↗',
  thinsp: ' ',
  ensp: ' ',
  emsp: ' ',
  shy: '',
};

export function decodeHtmlEntities(input: string): string {
  return input
    .replace(/&(#x[0-9a-fA-F]+|#[0-9]+|[a-zA-Z][a-zA-Z0-9]+);/g, (match, entity: string) => {
      if (entity.startsWith('#x') || entity.startsWith('#X')) {
        const code = Number.parseInt(entity.slice(2), 16);
        if (
          Number.isFinite(code) &&
          code >= 0 &&
          code <= 0x10ffff &&
          (code < 0xd800 || code > 0xdfff)
        ) {
          return String.fromCodePoint(code);
        }
        return match;
      }
      if (entity.startsWith('#')) {
        const code = Number.parseInt(entity.slice(1), 10);
        if (
          Number.isFinite(code) &&
          code >= 0 &&
          code <= 0x10ffff &&
          (code < 0xd800 || code > 0xdfff)
        ) {
          return String.fromCodePoint(code);
        }
        return match;
      }
      return Object.prototype.hasOwnProperty.call(NAMED_ENTITIES, entity)
        ? NAMED_ENTITIES[entity]
        : match;
    })
    .replace(/\u00AD/g, '');
}

function parseAttributes(raw: string): Record<string, string> {
  const attrs: Record<string, string> = {};
  let i = 0;
  const len = raw.length;
  while (i < len) {
    while (i < len && /\s/.test(raw[i])) i += 1;
    if (i >= len || raw[i] === '/') break;
    const nameStart = i;
    while (i < len && !/[\s=/>]/.test(raw[i])) i += 1;
    const name = raw.slice(nameStart, i).toLowerCase();
    if (!name) {
      i += 1;
      continue;
    }
    while (i < len && /\s/.test(raw[i])) i += 1;
    let value = '';
    if (i < len && raw[i] === '=') {
      i += 1;
      while (i < len && /\s/.test(raw[i])) i += 1;
      if (i < len && (raw[i] === '"' || raw[i] === "'")) {
        const quote = raw[i];
        i += 1;
        const valStart = i;
        while (i < len && raw[i] !== quote) i += 1;
        value = decodeHtmlEntities(raw.slice(valStart, i));
        if (i < len && raw[i] === quote) i += 1;
      } else {
        const valStart = i;
        while (i < len && !/[\s>]/.test(raw[i])) i += 1;
        value = decodeHtmlEntities(raw.slice(valStart, i));
      }
    }
    attrs[name] = value;
  }
  return attrs;
}

function findTagEnd(html: string, start: number): number {
  let quote: string | null = null;
  for (let i = start; i < html.length; i += 1) {
    const ch = html[i];
    if (quote) {
      if (ch === quote) quote = null;
    } else if (ch === '"' || ch === "'") {
      quote = ch;
    } else if (ch === '>') {
      return i;
    }
  }
  return -1;
}

function parseHtmlFragment(html: string, exerciseControls?: Map<string, ElementNode>): HtmlNode[] {
  const root: ElementNode = { type: 'element', tag: '#root', attrs: {}, children: [] };
  const stack: ElementNode[] = [root];
  let skippedDepth = 0;
  let i = 0;
  const len = html.length;

  const pushText = (raw: string) => {
    if (!raw || skippedDepth > 0) return;
    stack[stack.length - 1].children.push({ type: 'text', value: decodeHtmlEntities(raw) });
  };

  while (i < len) {
    const lt = html.indexOf('<', i);
    if (lt === -1) {
      pushText(html.slice(i));
      break;
    }
    if (lt > i) {
      pushText(html.slice(i, lt));
    }

    if (html.startsWith('<!--', lt)) {
      const end = html.indexOf('-->', lt + 4);
      i = end === -1 ? len : end + 3;
      continue;
    }

    const nextChar = html[lt + 1] ?? '';
    if (!/[a-zA-Z/]/.test(nextChar)) {
      pushText('<');
      i = lt + 1;
      continue;
    }

    const gt = findTagEnd(html, lt + 1);
    if (gt === -1) {
      pushText(html.slice(lt));
      break;
    }

    const inside = html.slice(lt + 1, gt).trim();
    i = gt + 1;

    if (inside.startsWith('/')) {
      const closingTag = inside.slice(1).trim().split(/\s+/)[0]?.toLowerCase() ?? '';
      if (!closingTag) continue;
      if (SKIPPED_SUBTREES.has(closingTag)) {
        if (skippedDepth > 0) skippedDepth -= 1;
        continue;
      }
      if (skippedDepth > 0) continue;
      for (let s = stack.length - 1; s >= 1; s -= 1) {
        if (stack[s].tag === closingTag) {
          stack.length = s;
          break;
        }
      }
      continue;
    }

    const selfClosing = inside.endsWith('/');
    const body = selfClosing ? inside.slice(0, -1).trim() : inside;
    const tagMatch = body.match(/^([a-zA-Z][a-zA-Z0-9-]*)/);
    if (!tagMatch) continue;
    const tag = tagMatch[1].toLowerCase();

    if (SKIPPED_SUBTREES.has(tag)) {
      if (!selfClosing) skippedDepth += 1;
      continue;
    }
    if (skippedDepth > 0) continue;

    const attrs = parseAttributes(body.slice(tag.length));
    const node: ElementNode = { type: 'element', tag, attrs, children: [] };
    const parent = stack[stack.length - 1];
    // Keep references to exercise buttons even when their strip is detached from the output tree.
    if (exerciseControls && tag === 'button') {
      const ariaControls = attrs['aria-controls']?.trim();
      // Older biographies use data-for without a data-choices wrapper.
      if (attrs['data-for']) {
        exerciseControls.set(attrs['data-for'], node);
      } else if (
        attrs.role === 'tab' &&
        ariaControls &&
        stack.some((el) => 'data-tabs' in el.attrs)
      ) {
        exerciseControls.set(ariaControls, node);
      } else if ('data-reveal' in attrs && ariaControls) {
        exerciseControls.set(ariaControls, node);
      }
    }
    const navigationLink = isFragmentLink(node) && stack.some((el) => el.tag === 'nav');
    if (
      !navigationLink &&
      !isHtmlOnlyControl(node) &&
      (tag !== 'summary' || parent.tag === 'details')
    ) {
      parent.children.push(node);
    }
    if (!selfClosing && !VOID_TAGS.has(tag)) {
      stack.push(node);
    }
  }

  return root.children;
}

function classList(node: ElementNode): Set<string> {
  return new Set((node.attrs.class ?? '').split(/\s+/).filter(Boolean));
}

function isHtmlOnlyControl(node: ElementNode): boolean {
  const classes = classList(node);
  return (
    classes.has('only-js') ||
    (node.tag === 'span' && classes.has('back')) ||
    (node.tag === 'p' && classes.has('noteLink')) ||
    (node.tag === 'div' && node.attrs.role === 'tablist') ||
    (node.tag === 'button' &&
      ('data-reveal' in node.attrs || (!classes.has('card') && !classes.has('word'))))
  );
}

function isBlockNode(node: HtmlNode): boolean {
  if (node.type !== 'element') return false;
  if (BLOCK_TAGS.has(node.tag)) return true;
  if (node.tag === 'a' && classList(node).has('record')) return true;
  return node.tag === 'button' && classList(node).has('card');
}

function normalizeInlineWhitespace(value: string): string {
  return value.replace(/[\t\r\n ]+/g, ' ');
}

function wrapInlineMarker(inner: string, marker: string): string {
  const lead = inner.match(/^\s*/)?.[0] ?? '';
  const trail = inner.match(/\s*$/)?.[0] ?? '';
  const core = inner.trim();
  if (!core) return '';
  return `${lead}${marker}${core}${marker}${trail}`;
}

function formatCodeSpan(raw: string): string {
  const text = raw.replace(/\r?\n/g, ' ');
  const runs = [...text.matchAll(/`+/g)].map((m) => m[0].length);
  const fence = '`'.repeat((runs.length ? Math.max(...runs) : 0) + 1);
  const needsPad =
    text.startsWith('`') ||
    text.endsWith('`') ||
    (text.startsWith(' ') && text.endsWith(' ') && text.trim().length > 0);
  return needsPad ? `${fence} ${text} ${fence}` : `${fence}${text}${fence}`;
}

function encodeMarkdownUrl(url: string): string {
  return url
    .trim()
    .replace(/ /g, '%20')
    .replace(/\(/g, '%28')
    .replace(/\)/g, '%29')
    .replace(/\|/g, '%7C');
}

function escapeLinkLabel(label: string, escapePipes = false): string {
  return escapePipes ? label.replace(/([\\[\]|])/g, '\\$1') : label.replace(/([\\[\]])/g, '\\$1');
}

function escapeTableCellText(text: string): string {
  return text.replace(/([\\|])/g, '\\$1');
}

function resolveHref(rawHref: string | undefined): string | null {
  if (!rawHref) return null;
  const href = rawHref.trim();
  if (!href || href.startsWith('#')) return null;
  if (/^https?:\/\//i.test(href)) return encodeMarkdownUrl(href);
  if (href.startsWith('/')) return encodeMarkdownUrl(`${SITE_ORIGIN}${href}`);
  return null;
}

function isFragmentLink(node: ElementNode): boolean {
  return node.tag === 'a' && (node.attrs.href ?? '').trim().startsWith('#');
}

function extractRawText(nodes: HtmlNode[]): string {
  let out = '';
  for (const node of nodes) {
    if (node.type === 'text') {
      out += node.value;
    } else if (node.tag === 'br') {
      out += '\n';
    } else {
      out += extractRawText(node.children);
    }
  }
  return out;
}

function fragmentLabel(link: ElementNode): string {
  return extractRawText(link.children).replace(/\s+/g, ' ').trim().replace(/\s*↗$/, '');
}

function numberedNote(node: ElementNode): string | undefined {
  if (node.tag !== 'sup') return;
  const link = node.children.find((child) => child.type === 'element' && child.tag === 'a');
  return link?.type === 'element'
    ? link.attrs.href?.trim().match(NUMBERED_NOTE_HREF_RE)?.[1]
    : undefined;
}

function containsHeading(nodes: HtmlNode[]): boolean {
  return nodes.some(
    (node) =>
      node.type === 'element' &&
      (/^h[1-6]$/.test(node.tag) ||
        node.attrs.role === 'heading' ||
        containsHeading(node.children)),
  );
}

function exerciseLabel(panel: ElementNode, controls: ReadonlyMap<string, ElementNode>): string {
  const control = controls.get(panel.attrs.id);
  if (!control) return '';
  if (
    control.attrs.role === 'tab' &&
    (panel.attrs.role !== 'tabpanel' || containsHeading(panel.children))
  ) {
    return '';
  }
  return extractRawText(control.children)
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/[\\`*_[\]<>~&#]/g, '\\$&');
}

function renderInlineNodes(
  nodes: HtmlNode[],
  inTableCell = false,
  inFigcaption = false,
  escapeTablePipes = false,
): string {
  let out = '';
  for (let i = 0; i < nodes.length; i += 1) {
    const node = nodes[i];
    if (node.type === 'text') {
      const normalized = normalizeInlineWhitespace(node.value);
      out += escapeTablePipes ? escapeTableCellText(normalized) : normalized;
      continue;
    }

    const note = numberedNote(node);
    const isJump = isFragmentLink(node) && isFragmentNavigationLabel(extractRawText(node.children));
    if (note || isJump) {
      const next = nodes[i + 1];
      let following = next?.type === 'text' ? normalizeInlineWhitespace(next.value) : '';
      const closing = note ? /^\s*\]/ : /^\s*\)/;
      const opening = note ? /\[\s*$/ : /\(\s*$/;
      if (opening.test(out) && closing.test(following)) {
        out = out.replace(opening, '');
        following = following.replace(closing, '');
      }
      if (isJump && /^[\s]*[,.;:!?)]/.test(following)) {
        out = out.trimEnd();
        following = following.trimStart();
      }
      if (note) out += `[прим. ${note}]`;
      if (next?.type === 'text') {
        out += escapeTablePipes ? escapeTableCellText(following) : following;
        i += 1;
      }
      continue;
    }

    const classes = classList(node);
    switch (node.tag) {
      case 'br': {
        out += inTableCell ? ' ' : '\n';
        break;
      }
      case 'strong':
      case 'b':
      case 'mark': {
        const inner = renderInlineNodes(node.children, inTableCell, inFigcaption, escapeTablePipes);
        out += wrapInlineMarker(inner, '**');
        break;
      }
      case 'em':
      case 'i': {
        const inner = renderInlineNodes(node.children, inTableCell, inFigcaption, escapeTablePipes);
        out += wrapInlineMarker(inner, '*');
        break;
      }
      case 'code': {
        const raw = extractRawText(node.children).trim();
        if (raw) {
          out += formatCodeSpan(escapeTablePipes ? escapeTableCellText(raw) : raw);
        }
        break;
      }
      case 'q': {
        const inner = renderInlineNodes(
          node.children,
          inTableCell,
          inFigcaption,
          escapeTablePipes,
        ).trim();
        if (!inner) break;
        const quoted = /^[«“"]/.test(inner) ? inner : `«${inner}»`;
        out += quoted;
        break;
      }
      case 'small': {
        const inner = renderInlineNodes(
          node.children,
          inTableCell,
          inFigcaption,
          escapeTablePipes,
        ).trim();
        if (!inner) break;
        if (out.length > 0 && !/[\s(—–·]$/.test(out)) {
          out += ' — ';
        } else if (out.length > 0 && /\s$/.test(out) && !/[—–·]\s$/.test(out)) {
          out = out.trimEnd() + ' — ';
        }
        out += inner;
        break;
      }
      case 'span': {
        const inner = renderInlineNodes(
          node.children,
          inTableCell,
          inFigcaption,
          escapeTablePipes,
        ).trim();
        if (!inner) break;
        if (classes.has('when')) {
          out = out.trimEnd() + (out.trimEnd() ? ` (${inner})` : inner);
        } else if (classes.has('say')) {
          out = out.trimEnd() + (out.trimEnd() ? ` — ${inner}` : inner);
        } else if (classes.has('cap')) {
          out += `**${inner}**: `;
        } else if (inFigcaption && out.trimEnd().length > 0) {
          out = /^\d{4}(?:[–-]\d{4})?$/.test(inner)
            ? `${out.trimEnd()} (${inner})`
            : `${out.trimEnd()} — ${inner}`;
        } else {
          if (out.length > 0 && !/[\s(\[«—–]$/.test(out) && !/^[,.;:!?)\]»]/.test(inner)) {
            let prevIndex = i - 1;
            while (prevIndex >= 0) {
              const candidate = nodes[prevIndex];
              if (candidate.type !== 'text' || candidate.value.trim()) break;
              prevIndex -= 1;
            }
            const prev = prevIndex >= 0 ? nodes[prevIndex] : undefined;
            if (
              prev?.type === 'element' &&
              (prev.tag === 'span' || prev.tag === 'b' || prev.tag === 'strong' || prev.tag === 'q')
            ) {
              out += ' — ';
            }
          }
          out += inner;
        }
        break;
      }
      case 'a': {
        const url = resolveHref(node.attrs.href);
        let label = renderInlineNodes(node.children, true).replace(/\s+/g, ' ').trim();
        if (classes.has('record')) {
          label = label.replace(/^▷\s*/, '').replace(/\s*↗$/, '').trim();
        }
        if (url) {
          const fallback = (node.attrs.title || node.attrs['aria-label'] || url).trim();
          const finalLabel = escapeLinkLabel(label || fallback, escapeTablePipes);
          out += `[${finalLabel}](${url})`;
        } else {
          const code = isFragmentLink(node) ? fragmentLabel(node) : '';
          const plain = NOTE_CODES_RE.test(code) ? `[${code}]` : label.replace(/\s*↗$/, '').trim();
          out += escapeTablePipes ? escapeTableCellText(plain) : plain;
        }
        break;
      }
      case 'div':
      case 'p': {
        const inner = renderInlineNodes(node.children, inTableCell, false, escapeTablePipes).trim();
        if (!inner) break;
        if (out.length > 0 && !/\s$/.test(out)) out += ' ';
        out += inner;
        break;
      }
      case 'button': {
        const inner = renderInlineNodes(node.children, inTableCell, false, escapeTablePipes).trim();
        if (!inner) break;
        let prevIndex = i - 1;
        while (prevIndex >= 0) {
          const candidate = nodes[prevIndex];
          if (candidate.type !== 'text' || candidate.value.trim()) break;
          prevIndex -= 1;
        }
        const prev = prevIndex >= 0 ? nodes[prevIndex] : undefined;
        if (out.trimEnd().length > 0 && prev?.type === 'element' && prev.tag === 'button') {
          out = `${out.trimEnd()} · ${inner}`;
        } else {
          if (out.length > 0 && !/[\s(\[«—–]$/.test(out)) out += ' ';
          out += inner;
        }
        break;
      }
      default: {
        out += renderInlineNodes(node.children, inTableCell, false, escapeTablePipes);
        break;
      }
    }
  }
  return out;
}

function cleanInlineParagraph(text: string): string {
  return text
    .split('\n')
    .map((line) => line.replace(/[ \t]+/g, ' ').trim())
    .filter((line) => line.length > 0)
    .join('\n');
}

function renderInlineBlock(nodes: HtmlNode[], keepStandaloneFragments: boolean): string {
  if (!keepStandaloneFragments) {
    const content = nodes.filter((node) => node.type !== 'text' || node.value.trim());
    const [link] = content;
    if (content.length === 1 && link.type === 'element' && isFragmentLink(link)) {
      const label = fragmentLabel(link);
      // These short labels are citations even when they have no surrounding prose.
      if (!NOTE_CODES_RE.test(label) && !/^(?:\d+|[А-ЯІЇЄҐ])$/u.test(label)) return '';
    }
  }
  return cleanInlineParagraph(renderInlineNodes(nodes));
}

function renderTable(table: ElementNode): string {
  const rows: { cells: string[]; isHeader: boolean }[] = [];

  const collectRows = (nodes: HtmlNode[], inThead: boolean) => {
    for (const node of nodes) {
      if (node.type !== 'element') continue;
      if (node.tag === 'thead') {
        collectRows(node.children, true);
      } else if (node.tag === 'tbody' || node.tag === 'tfoot') {
        collectRows(node.children, false);
      } else if (node.tag === 'tr') {
        const cellNodes = node.children.filter(
          (c): c is ElementNode => c.type === 'element' && (c.tag === 'th' || c.tag === 'td'),
        );
        if (cellNodes.length === 0) continue;
        const isHeader = inThead || cellNodes.every((c) => c.tag === 'th');
        const cells = cellNodes.map((cell) =>
          renderInlineNodes(cell.children, true, false, true).replace(/\s+/g, ' ').trim(),
        );
        rows.push({ cells, isHeader });
      }
    }
  };

  collectRows(table.children, false);
  if (rows.length === 0) return '';

  const colCount = Math.max(...rows.map((r) => r.cells.length));
  const padRow = (cells: string[]) => {
    const padded = [...cells];
    while (padded.length < colCount) padded.push('');
    return `| ${padded.join(' | ')} |`;
  };

  const headerIndex = rows.findIndex((r) => r.isHeader);
  const header = headerIndex >= 0 ? rows[headerIndex].cells : rows[0].cells;
  const bodyRows = rows.filter((_, idx) => idx !== (headerIndex >= 0 ? headerIndex : 0));

  const lines = [
    padRow(header),
    `| ${Array.from({ length: colCount }, () => '---').join(' | ')} |`,
    ...bodyRows.map((r) => padRow(r.cells)),
  ];
  return lines.join('\n');
}

function renderList(
  list: ElementNode,
  ordered: boolean,
  baseHeadingLevel: number,
  controls: ReadonlyMap<string, ElementNode>,
): string {
  const items = list.children.filter(
    (c): c is ElementNode => c.type === 'element' && c.tag === 'li',
  );
  const renderedItems: string[] = [];
  items.forEach((item, idx) => {
    const marker = ordered ? `${idx + 1}. ` : '- ';
    const indent = ' '.repeat(marker.length);
    // A list item can use a fragment label as its description, such as a source list.
    const content = renderBlockNodes(item.children, baseHeadingLevel, true, controls);
    if (!content) return;
    const lines = content.split('\n');
    const first = `${marker}${lines[0]}`;
    const rest = lines.slice(1).map((line) => (line.length > 0 ? `${indent}${line}` : ''));
    renderedItems.push([first, ...rest].join('\n'));
  });
  return renderedItems.join('\n');
}

function renderBlockNodes(
  nodes: HtmlNode[],
  baseHeadingLevel: number,
  keepStandaloneFragments: boolean,
  controls: ReadonlyMap<string, ElementNode>,
): string {
  const blocks: string[] = [];
  let inlineBuffer: HtmlNode[] = [];

  const flushInline = () => {
    if (inlineBuffer.length === 0) return;
    const text = renderInlineBlock(inlineBuffer, keepStandaloneFragments);
    inlineBuffer = [];
    if (text) blocks.push(text);
  };

  for (const node of nodes) {
    if (!isBlockNode(node)) {
      inlineBuffer.push(node);
      continue;
    }

    flushInline();
    const el = node as ElementNode;
    const label = exerciseLabel(el, controls);
    if (label) blocks.push(`${'#'.repeat(Math.min(6, baseHeadingLevel + 1))} ${label}`);

    switch (el.tag) {
      case 'h1':
      case 'h2':
      case 'h3':
      case 'h4':
      case 'h5':
      case 'h6': {
        const tagLevel = Number(el.tag[1]);
        const level = Math.min(6, Math.max(baseHeadingLevel, baseHeadingLevel + (tagLevel - 2)));
        const title = renderInlineNodes(el.children, true).replace(/\s+/g, ' ').trim();
        if (title) blocks.push(`${'#'.repeat(level)} ${title}`);
        break;
      }
      case 'p': {
        const content = renderInlineBlock(el.children, keepStandaloneFragments);
        if (content) blocks.push(content);
        break;
      }
      case 'figcaption': {
        const content = cleanInlineParagraph(renderInlineNodes(el.children, false, true));
        if (content) blocks.push(`**${content}**`);
        break;
      }
      case 'blockquote': {
        const inner = renderBlockNodes(
          el.children,
          baseHeadingLevel,
          keepStandaloneFragments,
          controls,
        );
        if (inner) {
          blocks.push(
            inner
              .split('\n')
              .map((line) => (line.length > 0 ? `> ${line}` : '>'))
              .join('\n'),
          );
        }
        break;
      }
      case 'ul': {
        const rendered = renderList(el, false, baseHeadingLevel, controls);
        if (rendered) blocks.push(rendered);
        break;
      }
      case 'ol': {
        const rendered = renderList(el, true, baseHeadingLevel, controls);
        if (rendered) blocks.push(rendered);
        break;
      }
      case 'table': {
        const rendered = renderTable(el);
        if (rendered) blocks.push(rendered);
        break;
      }
      case 'details': {
        const summary = el.children.find(
          (c): c is ElementNode => c.type === 'element' && c.tag === 'summary',
        );
        const rest = el.children.filter((c) => c !== summary);
        const body = renderBlockNodes(rest, baseHeadingLevel, keepStandaloneFragments, controls);
        if (!body) break;
        const title = summary ? cleanInlineParagraph(renderInlineNodes(summary.children)) : '';
        blocks.push(title ? `**${title}**\n\n${body}` : body);
        break;
      }
      case 'hr': {
        blocks.push('---');
        break;
      }
      case 'a': {
        const text = renderInlineBlock([el], keepStandaloneFragments);
        if (text) blocks.push(text);
        break;
      }
      case 'button': {
        const text = cleanInlineParagraph(renderInlineNodes(el.children));
        if (text) blocks.push(text);
        break;
      }
      default: {
        const inner = renderBlockNodes(
          el.children,
          baseHeadingLevel,
          keepStandaloneFragments,
          controls,
        );
        if (inner) blocks.push(inner);
        break;
      }
    }
  }

  flushInline();
  return blocks.join('\n\n');
}

export function htmlToMarkdown(
  html: string,
  baseHeadingLevel = 3,
  keepStandaloneFragments = false,
): string {
  const controls = new Map<string, ElementNode>();
  const nodes = parseHtmlFragment(html, controls);
  return renderBlockNodes(nodes, baseHeadingLevel, keepStandaloneFragments, controls).trim();
}

export function htmlInlineToMarkdown(html: string): string {
  return cleanInlineParagraph(renderInlineNodes(parseHtmlFragment(html)));
}

function joinPassages(parts: Story['sentence']): string {
  return parts.map((part) => (typeof part === 'string' ? part : part.label)).join('');
}

function formatParagraphMarker(paragraph: Story['chapters'][number]['paragraphs'][number]): string {
  if (paragraph.evidenceRefs?.length) {
    if (paragraph.evidenceRefs.length === 1 && paragraph.evidenceRefs[0] === String(paragraph.n)) {
      return `[${paragraph.n}]`;
    }
    return `[${paragraph.n}; джерела: ${paragraph.evidenceRefs.join(', ')}]`;
  }
  return `[${paragraph.n}]`;
}

function formatVerse(text: string, marker: string): string {
  const lines = text.split('\n');
  const rendered = lines.map((line) => {
    const trimmed = line.trimEnd();
    return trimmed ? `> ${trimmed}  ` : '>';
  });
  rendered.push(`> ${marker}`);
  return rendered.join('\n');
}

function renderHtmlBlocks(
  blocks: string[],
  baseHeadingLevel = 3,
  keepStandaloneFragments = false,
): string {
  return htmlToMarkdown(blocks.join('\n'), baseHeadingLevel, keepStandaloneFragments);
}

export function renderBiographyMarkdown(
  story: BiographyMarkdownInput,
  explicitSlug?: string,
): string {
  const slug = explicitSlug ?? story.slug;
  const sections: string[] = [];

  const headerLines = [
    `# ${story.title}`,
    '',
    `${story.role} · ${story.period} · ${story.duration}`,
  ];
  if (slug) {
    headerLines.push(`Вебверсія: ${SITE_ORIGIN}/bio/${slug}/`);
  }
  const openingCaption = htmlInlineToMarkdown(story.opening.caption);
  if (openingCaption) {
    headerLines.push(`Ілюстрація: ${openingCaption}`);
  }
  sections.push(headerLines.join('\n'));

  for (const chapter of story.chapters) {
    const chapterBlocks = [`## Частина ${chapter.number}. ${chapter.title}`];
    for (const p of chapter.paragraphs) {
      const text = joinPassages(p.text);
      const marker = formatParagraphMarker(p);
      chapterBlocks.push(p.verse ? formatVerse(text, marker) : `${text} ${marker}`);
    }
    sections.push(chapterBlocks.join('\n\n'));
  }

  if (story.afterword) {
    const body = renderHtmlBlocks(story.afterword.body, 3);
    sections.push([`## ${story.afterword.title}`, body].filter(Boolean).join('\n\n'));
  }

  const yearLines = story.years.map((event) => `- **${event.date}** — ${event.event}`);
  const stopLines = story.stops.map(
    (stop) => `- ${stop.date} · ${stop.town}${stop.approx ? ' · Місце приблизне' : ''}`,
  );
  sections.push(['## Роки', yearLines.join('\n'), '### Карта', stopLines.join('\n')].join('\n\n'));

  const familyTitle = `## ${familyHeading(story.family)}`;
  if (story.family.list) {
    const familyHtml = `<ul>${story.family.list.map((item) => `<li>${item}</li>`).join('')}</ul>`;
    sections.push([familyTitle, htmlToMarkdown(familyHtml, 3)].join('\n\n'));
  } else {
    const members = [...story.family.before, ...story.family.beside, ...story.family.after];
    const familyItems = members.map((member) => {
      const note = member.note.trim() ? htmlToMarkdown(member.note, 3) : '';
      if (!note) return `- **${member.name}**`;
      const lines = note.split('\n');
      return [`- ${lines[0]}`, ...lines.slice(1).map((line) => (line ? `  ${line}` : ''))].join(
        '\n',
      );
    });
    sections.push([familyTitle, familyItems.join('\n')].join('\n\n'));
  }

  if (story.world?.length) {
    const worldHtml = `<ul>${story.world.map((item) => `<li>${item}</li>`).join('')}</ul>`;
    sections.push(['## Тим часом у світі', htmlToMarkdown(worldHtml, 3)].join('\n\n'));
  }

  sections.push(['## Звідки ми це знаємо', renderHtmlBlocks(story.witness, 3)].join('\n\n'));

  sections.push(['## Що залишилося невідомим', htmlToMarkdown(story.unknown, 3)].join('\n\n'));

  const nowParts = ['## Що залишилося сьогодні'];
  if (story.pictures.length > 0) {
    nowParts.push(story.pictures.map((pic) => `- ${htmlInlineToMarkdown(pic.caption)}`).join('\n'));
  }
  const visitText = renderHtmlBlocks(story.visit, 3);
  if (visitText) nowParts.push(visitText);
  sections.push(nowParts.join('\n\n'));

  if (story.media?.length) {
    sections.push(['## Записи', renderHtmlBlocks(story.media, 3)].join('\n\n'));
  }

  if (story.reading?.length) {
    sections.push(['## Читати далі', renderHtmlBlocks(story.reading, 3)].join('\n\n'));
  }

  const sentenceParts = [
    '## Одне речення',
    `> ${joinPassages(story.sentence)}`,
    `— ${story.attribution}`,
  ];
  if (story.sentenceNote?.length) {
    const note = renderHtmlBlocks(story.sentenceNote, 3);
    if (note) sentenceParts.push(note);
  }
  sections.push(sentenceParts.join('\n\n'));

  if (story.exercises?.length) {
    const exercisesText = renderHtmlBlocks(story.exercises, 3);
    if (exercisesText) {
      sections.push(['## Після розповіді', exercisesText].join('\n\n'));
    }
  }

  if (story.next) {
    const nextHtmlUrl = `${SITE_ORIGIN}${story.next.href}`;
    const nextMdUrl = `${SITE_ORIGIN}${story.next.href.replace(/\/$/, '')}.md`;
    const nextParts = [
      `## Далі — ${story.next.title}`,
      `[${story.next.title}](${nextMdUrl}) ([HTML](${nextHtmlUrl}))`,
    ];
    if (story.next.body?.length) {
      const body = renderHtmlBlocks(story.next.body, 3);
      if (body) nextParts.push(body);
    }
    sections.push(nextParts.join('\n\n'));
  }

  const glossaryLines = story.glossary.map(
    (entry) => `- **${entry.word}** — ${entry.meaning} (${entry.source})`,
  );
  sections.push(['## Словник', glossaryLines.join('\n')].join('\n\n'));

  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const sourceParts = ['## Джерела', htmlToMarkdown(story.sourceIntro, 3, true)];
  for (const source of storySources(story)) {
    const blockParts = [`### ${source.title}`];
    if (source.id === 'ev1') {
      for (const p of paragraphs) {
        if (!p.evidence) continue;
        const rendered = htmlToMarkdown(p.evidence, 4, true);
        if (!rendered) continue;
        const hasNumberPrefix = new RegExp(`^(?:\\*\\*)?${p.n}\\.`).test(rendered);
        blockParts.push(hasNumberPrefix ? rendered : `**Абзац ${p.n}.** ${rendered}`);
      }
    }
    if (source.id === 'credit') {
      const credits = [story.opening, ...story.pictures].map(
        (pic) => `- ${htmlInlineToMarkdown(pic.credit)}`,
      );
      if (credits.length > 0) blockParts.push(credits.join('\n'));
    }
    if (source.body.length > 0) {
      const body = renderHtmlBlocks(source.body, 4, true);
      if (body) blockParts.push(body);
    }
    sourceParts.push(blockParts.join('\n\n'));
  }
  sections.push(sourceParts.join('\n\n'));

  return `${sections.filter(Boolean).join('\n\n')}\n`;
}

export function renderLlmsTxt(
  stories: Pick<PublishedStory, 'slug' | 'title' | 'role' | 'period' | 'duration'>[],
): string {
  const lines = [
    '# Learn Ukrainian',
    '',
    '> Free, open-source Ukrainian language and cultural curriculum. Plain-text Markdown editions of published biographies include complete stories, glossaries, and primary sources.',
    '',
    '## Updates',
    '',
    `- [${CHROME_STRINGS.uk['nav.whatsNew']} / ${CHROME_STRINGS.en['nav.whatsNew']}](${SITE_ORIGIN}/whats-new/) — Bilingual reading updates ([Atom](${SITE_ORIGIN}/whats-new/atom.xml))`,
    '',
    '## Biographies',
  ];

  if (stories.length > 0) {
    lines.push('');
    for (const story of stories) {
      const mdUrl = `${SITE_ORIGIN}/bio/${story.slug}.md`;
      const htmlUrl = `${SITE_ORIGIN}/bio/${story.slug}/`;
      lines.push(
        `- [${story.title}](${mdUrl}): ${story.role} · ${story.period} · ${story.duration} ([HTML](${htmlUrl}))`,
      );
    }
  }

  return `${lines.join('\n')}\n`;
}
