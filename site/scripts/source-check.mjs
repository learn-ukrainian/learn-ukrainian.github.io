// Every statement of a public page is compared with its source before readers see it.
// This file prepares that work, records its result, and tells CI what is still open.
// The rules for the checker and the steps: docs/bio-epic/source-check.md.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const repo = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const RECORDS = join(repo, 'site/src/data/source-checks');
const LINK_REPAIRS_SCHEMA = 'link-repairs.v1';
const TEXT_REPAIRS_SCHEMA = 'text-repairs.v1';
const OUTSIDE_URL = /^https?:\/\/[^\s"<>]+$/;
const UTF8 = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });
const RULES = 'docs/bio-epic/source-check.md';
const KINDS = {
  bio: { folder: 'site/src/data/bio/entries', file: 'entry.json' },
  hist: { folder: 'site/src/data/history/lessons', file: 'lesson.json' },
};
const FAULTS = ['wrong', 'stronger', 'reference', 'uncheckable'];
// Pages that were public by this time were read whole by one model, later ones by two.
const ONE_CHECKER_UNTIL = '2026-12-24T16:00:00Z';
const VERDICTS = ['ok', 'none', ...FAULTS];
// The whole readings from before a check kept its sentences (26 December 2026): for each page, the
// fingerprint of the text that was read. Later readings prove themselves, so nothing is added here.
const READ_BEFORE = {
  'bio/anna-yaroslavna': '1d790b17',
  'bio/bohdan-khmelnytskyi': '1ba77c84',
  'bio/demian-mnohohrishnyi': 'ad40569b',
  'bio/dmytro-vyshnevetskyi': '0854660e',
  'bio/hryhorii-kvitka-osnovianenko': '0c5ebc7b',
  'bio/iov-boretskyi': 'baafee9e',
  'bio/ivan-bohun': 'afd1359d',
  'bio/ivan-kotliarevskyi': 'd6aa69fc',
  'bio/ivan-mazepa': '39e19884',
  'bio/ivan-samoilovych': '57def3e6',
  'bio/ivan-skoropadskyi': '6fd05934',
  'bio/ivan-vyhovskyi': '184917c5',
  'bio/kostiantyn-ostrozkyi': 'f47fd8d4',
  'bio/kostiantyn-vasyl-ostrozkyi': 'cda8fb08',
  'bio/lev-danylovych': '9cec9973',
  'bio/meletii-smotrytskyi': 'e03abd3f',
  'bio/mykhailo-chernihivskyi': '59f9bfc3',
  'bio/nestor': 'c20101df',
  'bio/oleksa-dovbush': 'df66af41',
  'bio/olena-stepaniv': '15c3e419',
  'bio/olha-kyivska': 'e2374c9c',
  'bio/ostafii-dashkevych': 'a07dda41',
  'bio/petro-doroshenko': '906e2883',
  'bio/petro-kalnyshevskyi': '82507e87',
  'bio/petro-mohyla': 'f4ab2c0c',
  'bio/petro-sahaidachnyi': '1152e442',
  'bio/pylyp-orlyk': '7dde2aa3',
  'bio/roman-mstyslavych': '7269fec5',
  'bio/semen-palii': 'ec0d454d',
  'bio/severyn-nalyvaiko': '73664c74',
  'bio/sviatoslav': 'd96f7529',
  'bio/volodymyr': '8fa7f531',
  'bio/yaroslav': '385a36e7',
  'bio/yurii-khmelnytskyi': '8a79224f',
  'bio/yurii-lvovych': '2f70b34e',
  'bio/yurii-nemyrych': 'b57ed109',
  'hist/baturyn-1708': 'da3b899c',
  'hist/budynok-slovo': 'c987b265',
  'hist/chornobyl-1986': '04b6f46e',
  'hist/granite-1990': '0edd1d18',
  'hist/holodomor-testimony': '3584dee9',
  'hist/khreshchennia-988': '030365f3',
  'hist/konotop-1659': '2e5dccd6',
  'hist/kruty-1918': '904faaa1',
  'hist/orsha-1514': 'ba832bb7',
  'hist/pereiaslav-1654': 'f132e3b8',
  'hist/rusalka-dnistrova-1837': '2f23db89',
  'hist/sich-1775': '48b4fb47',
  'hist/surgunlik-1944': '1c94c124',
  'hist/trypillia': 'dd3ab59a',
  'hist/vistula-1947': 'f2bd73fe 164fd8dc',
};

// ---------------------------------------------------------------- what a reader reads

// Layout, addresses inside the page, the reading time and the number of a note. Any other text
// counts, so a field that is added to the pages later is checked until someone lists it here.
const NOT_READ = new Set(
  (
    'file width height id to era approved published updated type kind layer mark stop box ' +
    'swatch duration n'
  ).split(' '),
);
// These name the row they stand in: a year, a place, a relative, a word of the dictionary. They
// are read together with every sentence of the row, so another date asks for the whole row.
const ROW = ['date', 'town', 'name', 'word'];
// These say something only beside their passage, and a caption only beside its picture. They are
// remembered together with it: who gets another passage or picture is compared again.
const BESIDE = /^(?:evidence|(?:notes|at|link|label|title|source)$)/;
const OWNER = ['file', 'swatch'];
const OUTSIDE_LINK = /^<a\b[^>]*?\bhref="(https?:[^"]*)"[^>]*>$/;
const BLOCK_END =
  /^<(?:\/(?:p|li|ul|ol|h\d|div|summary|details|blockquote|tr|figcaption)|br\s*\/?)>$/;
const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };

/**
 * The text between the tags of a piece of HTML, read once from start to end. A block ends its line,
 * the address of an outside link stays, and two elements that touch get a space between them.
 */
function plain(html, revert) {
  const pieces = html.match(/<[^>]*>|[^<]+|</g) ?? [];
  let text = '';
  let address = '';
  pieces.forEach((piece, i) => {
    const next = pieces[i + 1] ?? '';
    if (!/^<[^>]*>$/.test(piece)) text += piece;
    else if (OUTSIDE_LINK.test(piece)) {
      const raw = piece.match(OUTSIDE_LINK)[1];
      address = revert?.get(raw) ?? raw;
    } else if (piece === '</a>' && address) {
      text += ` ⟨${address}⟩`;
      address = '';
    } else if (BLOCK_END.test(piece)) text += '\n';
    else if (/^<\/\w+>$/.test(piece) && /^<\w/.test(next) && !OUTSIDE_LINK.test(next)) text += ' ';
  });
  return text;
}

const decoded = (text) =>
  text.replace(/&(?:#(\d+)|(\w+));/g, (all, code, name) =>
    code ? String.fromCodePoint(Number(code)) : (ENTITIES[name] ?? all),
  );
const tidy = (line) =>
  line
    .normalize('NFC')
    .replace(/[\u0301\u00ad\u200b↗↑]/g, '')
    .replace(/\s+/g, ' ')
    .trim();

/** The words of a piece of HTML, one block to a line. */
function words(html, revert) {
  return decoded(plain(html, revert))
    .split('\n')
    .map(tidy)
    .filter((line) => /[\p{L}\p{N}]/u.test(line));
}

/** Cut before a capital letter, but not after «с.», «1528 р.», an initial or a year that opens the line. */
function sentences(line) {
  const found = [];
  for (const piece of line.split(/(?<=[.!?…][»”")⟩]*)\s+(?=[«„“"(–—\s]*\p{Lu})/u)) {
    const last = found.at(-1);
    if (last !== undefined && /(?:^|[^\p{L}])\p{L}{1,3}\.$|^[\d–]+\.$/u.test(last))
      found[found.length - 1] = last + ' ' + piece;
    else found.push(piece);
  }
  return found;
}

const lettering = (svg, revert) =>
  [...svg.matchAll(/<(text|title|desc)\b[^>]*>([\s\S]*?)<\/\1>/g)]
    .map(([, , inner]) => words(inner, revert).join(' '))
    .filter(Boolean)
    .sort();

// The number of a note, and the numbers of the paragraphs it goes back to, are not part of its
// words: a new paragraph moves all of them. Elsewhere such a number is a year and stays.
const unnumbered = (html) =>
  html
    .replace(/<span class="back">[\s\S]*?<\/span>/g, '')
    .replace(/(\bid="e[^"]+"[^>]*>(?:<[^>]+>)*)(?:Абзаци?\s)?\d[\d,–\s]*\p{L}?\.\s*/gu, '$1');
const unnumberedNote = (html) =>
  html.replace(/^((?:<[^>]+>)*)\d+\p{L}?\.((?:<\/\w+>)*)\s/u, '$1$2');
const first = (html, revert) => sentences(words(html, revert)[0] ?? '')[0] ?? '';

const joined = (parts) => parts.map((part) => part.label ?? part).join('');

const fingerprint = (text) => createHash('sha256').update(text).digest('hex').slice(0, 8);

/**
 * Every sentence of a page in reading order: `{ id, words, place, text }`. `words` is a fingerprint
 * of the sentence alone. `id` is one of the sentence as it stands: after the sentence before it, and
 * for a note, label, title or caption beside its passage, picture or view. Nothing is guessed: with
 * another neighbour it is another statement.
 */
export function readerText(page, revert) {
  const map = revert instanceof Map ? revert : undefined;
  const found = [];
  let group = 0;
  const toWords = (html) => words(html, map);
  // The notes that paragraphs name by number. The number itself is layout.
  const texts = new Map(
    (page.sources ?? [])
      .flatMap(({ body }) => body ?? [])
      .flatMap((html) => [
        ...unnumbered(html).matchAll(/<(\w+)[^>]*\bid="e([^"]+)"[^>]*>([\s\S]*?)<\/\1>/g),
      ])
      .map(([, , id, note]) => [id, note]),
  );
  // A note is named by its first sentence, or by all its words when another note begins alike.
  const openings = [...texts.values()].map((note) => first(note, map));
  const named = (id) => {
    const note = texts.get(id);
    if (note === undefined) return id;
    const start = first(note, map);
    return openings.filter((one) => one === start).length > 1 ? toWords(note).join(' ') : start;
  };
  // A stop of the journey names its paragraph by number.
  const numbered = new Map();
  const paragraph = (n) => numbered.get(n) ?? numbered.set(n, []).get(n);
  // `at` says where a text stands: its place, the kind of field, what it is beside, and the lists
  // that collect the texts of the passages it is part of. Beside is the first of the lists in
  // `owner` that is not empty: a note in a row without words belongs to the box or section around,
  // but never to the whole page.
  const add = ({ place, kind, owner = [], within }, ...texts) => {
    group += 1;
    let before = '';
    for (const text of texts) {
      found.push({ kind, owner, before, place, text, group });
      for (const passage of within) passage.push(text);
      before = text;
    }
  };
  // `row` stands before every sentence.
  const say = (at, html, row = '') => {
    if (html.startsWith('<svg')) {
      const names = lettering(html, map);
      if (names.length) add(at, 'Написи на карті: ' + [...new Set(names)].join(', '));
    } else
      add(
        at,
        ...toWords(unnumbered(html))
          .flatMap(sentences)
          .map((sentence) => row + sentence),
      );
  };
  const walk = (value, at, key) => {
    if (typeof value === 'string') say(at, value);
    else if (Array.isArray(value)) {
      if ((key === 'text' || key === 'sentence') && value.length) say(at, joined(value));
      else if (key === 'evidenceRefs') add(at, 'примітки: ' + value.map(named).join(' | '));
      else if (key === 'views' || key === 'nav')
        // A view without a label has no button.
        for (const { label, name, to } of value.filter((one) => one.label))
          add({ ...at, owner: [[name ?? to]] }, `Напис на кнопці: ${label}`);
      else if (/^(?:cells|heads?)$/.test(key)) add(at, value.flatMap(toWords).join(' | '));
      else
        value.forEach((item, i) =>
          walk(
            item,
            { ...at, place: at.place + ' ' + (item?.n ?? i + 1) },
            key === 'rows' && Array.isArray(item) ? 'cells' : '',
          ),
        );
    } else if (value && typeof value === 'object') {
      const head = ROW.filter((name) => typeof value[name] === 'string');
      const row =
        head.map((name) => toWords(value[name]).join(' ')).join(' · ') +
        (value.approx ? ' · Місце приблизне' : '');
      const rest = Object.entries(value).filter(
        ([name, item]) => !NOT_READ.has(name) && !head.includes(name) && item !== null,
      );
      if (typeof value.word === 'string' && rest.length) {
        // A word of the dictionary with its meaning and source is one statement.
        add(at, row + ': ' + rest.flatMap(([, item]) => toWords(item)).join(' '));
        return;
      }
      const before = found.length;
      const passage = typeof value.n === 'number' ? paragraph(value.n) : [];
      const thing = OWNER.map((name) => value[name]).find((name) => typeof name === 'string');
      // Another picture says something else, so the notes and the title around it are asked too.
      if (thing) for (const around of at.within) around.push(thing);
      for (const [name, item] of rest) {
        const inside =
          Array.isArray(value.paragraphs) || name === 'text' || name.startsWith('evidence');
        const beside = at.place && BESIDE.test(name);
        const next = {
          place: !at.place ? name : inside ? at.place : at.place + ' ' + name,
          kind: at.kind + ' ' + name,
          owner: thing
            ? [[thing]]
            : (at.owner ?? (beside ? [passage, ...at.within.slice(1).toReversed()] : undefined)),
          within: beside ? [] : [...at.within, passage],
        };
        if (typeof item === 'string')
          say(
            next,
            name.startsWith('evidence') ? unnumberedNote(item) : item,
            row && name !== 'link' ? row + ': ' : '',
          );
        else walk(item, next, name);
      }
      if (row && found.length === before)
        add(value.paragraph ? { ...at, owner: [paragraph(value.paragraph)] } : at, row);
    }
  };
  walk(page, { place: '', kind: '', within: [] }, '');
  return found.map(({ kind, owner, before, place, text, group }) => ({
    group, // The passage that the sentence is part of.
    id: fingerprint([kind, text, before, ...(owner.find((list) => list.length) ?? [])].join('\n')),
    words: fingerprint(kind + ' ' + text),
    place,
    text,
  }));
}

// ---------------------------------------------------------------- what is still open

// Who may write or check. A model has one name here, however it was typed: "Gemini 4 Neon" and
// the fleet's names for its effort and account, gemini-4-neon-high-b, are all gemini-4-neon.
const MODELS = new Map([
  ['claude-opus-5-6', 'Anthropic'],
  ['gemini-4-hydrogen', 'Google'],
  ['gemini-4-neon', 'Google'],
  ['gpt-6-2-sol', 'OpenAI'],
  ['gpt-6-3-astra', 'OpenAI'],
  ['person', 'person'],
]);
/** The one name of a model, or an error for a name that is not in the list. */
export function modelName(typed) {
  const model = typed
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .replace(/-(?:low|medium|high|xhigh|max)(?:-[a-z])?$/, '');
  if (!MODELS.has(model))
    throw new Error(
      `Unknown model "${typed}". Known: ${[...MODELS.keys()].join(', ')}. ` +
        'A new one goes into MODELS in site/scripts/source-check.mjs',
    );
  return model;
}
const short = (text) => (text.length > 160 ? text.slice(0, 157) + '…' : text);
const kept = (fault) => /^kept: \S/.test(fault.settled ?? '');
const idsOf = (lines) => lines.map(({ id }) => id);
const partOf = ({ place }) => place.match(/^(?:chapters|sections) \d+|^\w+/)[0];
const count = (ids) => ids.reduce((n, id) => n.set(id, (n.get(id) ?? 0) + 1), new Map());
const readBefore = (record, text) => READ_BEFORE[record?.page]?.split(' ').includes(text) ?? false;
/** The sentences that these checks of the record's own page answered. */
const held = (record, checks) =>
  new Set(
    checks.filter(({ page }) => page === record.page).flatMap(({ ids = '' }) => ids.split(' ')),
  );
/** The sentences of the record that one of its checks really holds. Old checks did not keep theirs. */
function compared(record) {
  const listed = Object.values(record?.sentences ?? {}).flatMap((part) => part.split(' '));
  const checks = record?.checks ?? [];
  if (checks.some(({ text }) => readBefore(record, text))) return count(listed);
  const answered = held(record, checks);
  return count(listed.filter((id) => answered.has(id)));
}

const oneLine = (text) => String(text).replace(/\s+/g, ' ').trim();
const isObj = (v) => Boolean(v) && typeof v === 'object' && !Array.isArray(v);
const isUrl = (v) => typeof v === 'string' && OUTSIDE_URL.test(v) && !/\p{Cc}/u.test(v);

/** One reverse map (new -> old) when the receipt's net pairs are 1-to-1 and disjoint. */
function parseRepairs(name, receipt) {
  const bad = (why) => ({ ok: false, error: `${name}: link-repair receipt ${why}`, map: null });
  if (receipt === undefined) return { ok: true, map: null };
  if (receipt instanceof Error) return bad(`is unreadable (${oneLine(receipt.message)})`);
  if (!isObj(receipt)) return bad('is unreadable');
  if (receipt.schema !== LINK_REPAIRS_SCHEMA)
    return bad(`has schema ${oneLine(JSON.stringify(receipt.schema))}, expected "${LINK_REPAIRS_SCHEMA}"`);
  if (receipt.page !== name)
    return bad(`is for ${typeof receipt.page === 'string' && receipt.page.trim() ? oneLine(receipt.page) : '(missing page)'}`);
  const okLink = (l) => isObj(l) && isUrl(l.old) && isUrl(l.new) && l.old !== l.new;
  const okEntry = (e) => isObj(e) && Array.isArray(e.links) && e.links.every(okLink);
  if (!Array.isArray(receipt.repairs) || !receipt.repairs.every(okEntry)) return bad('is unreadable');
  let pairs = new Map();
  for (const { links } of receipt.repairs) {
    const [next, used] = [new Map(), new Set()];
    const put = (old, to) => old !== to && next.set(`${old}\0${to}`, [old, to]);
    for (const [orig, cur] of pairs.values()) {
      const after = links.filter(({ old }) => old === cur);
      if (!after.length) put(orig, cur);
      for (const { new: to } of after) used.add(`${cur}\0${to}`) && put(orig, to);
    }
    for (const { old, new: to } of links) if (!used.has(`${old}\0${to}`)) put(old, to);
    pairs = next;
  }
  const [olds, map] = [new Set(), new Map()];
  for (const [old, next] of pairs.values()) {
    if (olds.has(old) || map.has(next))
      return bad('is not one-to-one; these sentences need a new comparison');
    olds.add(old);
    map.set(next, old);
  }
  if ([...olds].some((old) => map.has(old)))
    return bad('uses an address as both old and new; these sentences need a new comparison');
  return { ok: true, map: map.size ? map : null };
}

// ---- text repairs: the rules of lu_machinery.ops.page_proof, which this check may never be wider than

// A full stop after one of these does not end a sentence. tests/review/test_page_versions.py holds these lists
// and the parser below to the publisher's.
const ABBREVIATIONS = new Set(
  (
    'рр ст стст див пор ім вул просп пл буд кв обл смт св проф акад доц ред упоряд уклад вид зб кн гл розд арк спр ' +
    'оп стор тис млн млрд грн крб напр англ нім лат грец пол фр укр нар бл мал табл іл'
  ).split(' '),
);
const REPAIRED_FIELDS = new Set(
  (
    'chapters maps stops glossary years family world witness unknown sourceIntro sources pictures visit reading ' +
    'sentence attribution sentenceNote exercises afterword'
  ).split(' '),
);
// Headings, menus, references and pictures wait for the new edition.
const FIXED = new Set(
  'h1 h2 h3 h4 h5 h6 summary title th number heading nav dialog evidenceRefs id file alt'.split(' '),
);
const INLINE = new Set(
  'a abbr b bdi button cite code em i mark q s span strong sub sup time u'.split(' '),
);

/** Where each sentence of a text starts and ends for the publisher, whose sentences a receipt lists. */
function listable(text) {
  const found = [];
  let start = 0;
  const ends = /([.!?…]+[»”")\]]*)\s+(?=[«„“"([–—\s]*([\p{L}\p{N}_]))/gu;
  for (const { 0: all, 1: mark, 2: next, index } of text.matchAll(ends)) {
    if (!/[\p{Uppercase}\p{Nd}]/u.test(next)) continue;
    const stop = index + mark.length;
    const word = text.slice(start, stop).match(/([\p{L}\p{N}_]+)\.$/u);
    // The number of a list item, a single letter or an abbreviation.
    if (word && /^\p{Nd}+$/u.test(word[1])) {
      if (word.index === 0) continue;
    } else if (word && (word[1].length === 1 || ABBREVIATIONS.has(word[1].toLowerCase()))) continue;
    found.push([start, stop]);
    start = index + all.length;
  }
  return start < text.length ? [...found, [start, text.length]] : found;
}

const isText = (value, form = /\S/) => typeof value === 'string' && form.test(value);
const hasOnly = (value, names) =>
  isObj(value) && Object.keys(value).length === names.length && names.every((name) => Object.hasOwn(value, name));
const isDigest = (value) => isText(value, /^[a-f0-9]{64}$/);
const isRun = (value) =>
  hasOnly(value, ['task', 'sha256']) && isText(value.task, /^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$/) && isDigest(value.sha256);
const isDay = (value) => {
  const day = isText(value, /^\d{4}-\d\d-\d\d$/) ? new Date(value) : new Date(NaN);
  return !Number.isNaN(+day) && day <= new Date() && day.toISOString().startsWith(value);
};
const isVisible = (value) =>
  typeof value === 'string' && !/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]|^ | $| {2}/u.test(value);
const isPoint = (value) => isText(value) || (isObj(value) && isText(value.place) && isText(value.issue));

function isListed(item) {
  if (!isObj(item) || !isVisible(item.old) || !item.old || !isVisible(item.new) || item.old === item.new) return false;
  const runs = item.new ? ['comparison', 'reading'] : ['reading'];
  const authority = item.new || Object.hasOwn(item, 'authority') ? ['authority'] : [];
  return (
    hasOnly(item, ['old', 'new', 'point', ...authority, ...runs]) &&
    isPoint(item.point) &&
    authority.every((name) => isText(item[name])) &&
    runs.every((name) => isRun(item[name])) &&
    (!item.new || (listable(item.old).length === 1 && listable(item.new).length <= 3))
  );
}

/** Whether the link repairs of the page lead from one digest to the other. A page may have both kinds in turn. */
function bridged(after, before, links) {
  const rows = Array.isArray(links?.repairs) ? links.repairs.filter(isObj) : [];
  const steps = new Map(rows.map((row) => [row.before_sha256, row.after_sha256]));
  while (after !== before && steps.has(after)) {
    const next = steps.get(after);
    steps.delete(after);
    after = next;
  }
  return after === before;
}

/** The entries of a text-repair receipt when all of it has the form that the publisher's parse_text_repairs wants. */
function parseTexts(name, receipt, links) {
  const bad = (why) => ({ ok: false, error: `${name}: text-repair receipt ${why}` });
  if (receipt === undefined) return { ok: true };
  if (receipt instanceof Error) return bad(`is unreadable (${oneLine(receipt.message)})`);
  if (receipt?.schema !== TEXT_REPAIRS_SCHEMA) return bad(`needs the schema "${TEXT_REPAIRS_SCHEMA}"`);
  if (receipt.page !== name) return bad(`is for ${oneLine(receipt.page ?? '(missing page)')}`);
  if (!name.startsWith('bio/')) return bad('is only for a life');
  const { repairs } = receipt;
  if (!hasOnly(receipt, ['schema', 'page', 'repairs']) || !Array.isArray(repairs) || !repairs.length)
    return bad('has unknown fields or no entry');
  const wrong = repairs.findIndex((entry, i) => {
    const last = repairs[i - 1];
    return !(
      hasOnly(entry, ['date', 'before_sha256', 'after_sha256', 'sentences']) &&
      isDay(entry.date) &&
      isDigest(entry.before_sha256) &&
      isDigest(entry.after_sha256) &&
      entry.before_sha256 !== entry.after_sha256 &&
      (!last || (last.date <= entry.date && bridged(last.after_sha256, entry.before_sha256, links))) &&
      Array.isArray(entry.sentences) &&
      entry.sentences.length >= 1 &&
      entry.sentences.length <= 10 &&
      entry.sentences.every(isListed) &&
      new Set(entry.sentences.map(({ old }) => old)).size === entry.sentences.length
    );
  });
  return wrong < 0 ? { ok: true, repairs } : bad(`is not valid at entry ${wrong + 1}`);
}

/**
 * The texts between the block elements of a string of the page, with the sentences of each. Every character knows its
 * place in the string, so that a sentence can be replaced without touching a tag.
 */
function runs(html) {
  const found = [];
  let [chars, fixed, inLink] = [[], 0, false];
  const say = (char, from, to) => {
    if (/[ \t\r\n\f]/.test(char)) char = chars.length && chars.at(-1).char !== ' ' ? ' ' : '';
    if (char) chars.push({ char, from, to });
  };
  const end = () => {
    if (chars.at(-1)?.char === ' ') chars.pop();
    const text = chars.map(({ char }) => char).join('');
    if (text) found.push({ chars, text, parts: listable(text), fixed: fixed > 0 });
    chars = [];
  };
  for (const { 0: piece, index } of html.matchAll(/<[^>]*>|&(?:#\d+|\w+);|[^]/g)) {
    const after = index + piece.length;
    if (!/^<[^]*>$/.test(piece)) {
      const char = decoded(piece);
      say(char.length === 1 ? char : '\ufffc', index, after);
      continue;
    }
    const [, close, name] = piece.match(/^<(\/?)(\w*)/);
    if (name === 'a') inLink = !close;
    // A link in a list shows its bold name on a line of its own.
    if (INLINE.has(name) && !(name === 'b' && inLink)) {
      // The lines of a verse.
      if (piece === '</span>' && /^<span\b/.test(html.slice(after, after + 6))) say(' ', after, after);
      continue;
    }
    end();
    if (FIXED.has(name)) fixed += close ? -1 : 1;
  }
  end();
  return found;
}

/** Every text of the page data. `put` writes it back. */
function textsOf(page) {
  const found = [];
  const add = (kind, fixed, html, put) => found.push({ kind, fixed, html, put, runs: runs(html) });
  const walk = (holder, name, kind, fixed) => {
    const value = holder[name];
    if (typeof value === 'string') add(kind, fixed, value, (html) => (holder[name] = html));
    else if (Array.isArray(value)) {
      if ((name === 'text' || name === 'sentence') && value.length)
        add(kind, fixed, joined(value), (html) => (holder[name] = [html]));
      else value.forEach((_, i) => walk(value, i, kind, fixed));
    } else if (isObj(value)) {
      // A stop of the journey is one label on the page.
      const label = typeof value.town === 'string' ? ['date', 'town'] : [];
      if (label.length) {
        const cut = String(value.date).split(' · ').length;
        const more = value.approx ? ' · Місце приблизне' : '';
        add(kind, fixed, `${value.date} · ${value.town}${more}`, (html) => {
          const parts = html.slice(0, html.length - more.length).split(' · ');
          [value.date, value.town] = [parts.slice(0, cut).join(' · '), parts.slice(cut).join(' · ')];
        });
      }
      for (const key of Object.keys(value))
        if (!label.includes(key)) walk(value, key, `${kind} ${key}`, fixed || FIXED.has(key));
    }
  };
  for (const key of Object.keys(page)) walk(page, key, ` ${key}`, !REPAIRED_FIELDS.has(key));
  return found;
}

const escaped = (text) => text.replace(/[&<>]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[char]);

/** The string with a sentence as it was. Its tags stay beside the words that did not change. */
function reworded(html, { run, from, to }, was) {
  const chars = run.chars.slice(from, to);
  const [now, old] = [run.text.slice(from, to), was].map((text) => text.match(/[\p{L}\p{N}]+|[^]/gu));
  const common = now.concat('').map(() => old.concat('').map(() => 0));
  for (let i = now.length - 1; i >= 0; i -= 1)
    for (let j = old.length - 1; j >= 0; j -= 1)
      common[i][j] =
        now[i] === old[j] ? common[i + 1][j + 1] + 1 : Math.max(common[i + 1][j], common[i][j + 1]);
  const places = new Map();
  for (let i = 0, j = 0, x = 0, y = 0; i < now.length && j < old.length; ) {
    const same = now[i] === old[j];
    if (same) places.set(x, y);
    const [right, down] = [common[i][j + 1], common[i + 1][j]];
    if (same || down >= right) x += now[i++].length;
    if (same || down < right) y += old[j++].length;
    if (same) places.set(x, y);
  }
  let [text, last] = ['', 0];
  for (let i = 1; i < chars.length; i += 1) {
    const tags = html.slice(chars[i - 1].to, chars[i].from).match(/<[^>]*>/g);
    if (!tags) continue;
    // A tag between new words stays where it is unknown, and then the record does not hold the sentence.
    const place = places.get(i) ?? last;
    text += escaped(was.slice(last, place)) + tags.join('');
    last = place;
  }
  return html.slice(0, chars[0].from) + text + escaped(was.slice(last)) + html.slice(chars.at(-1).to);
}

/**
 * The page as it stood before its text repairs, or undefined when one of them cannot be taken back for certain. Then
 * no sentence gets credit. The new text must stand as whole sentences, and the receipt does not say in which place: of
 * several, only one may be nearer to the record with the old text. That one may then stand nowhere else.
 */
function unrepaired(page, repairs, known) {
  const copy = structuredClone(page);
  const texts = textsOf(copy);
  const listed = repairs.toReversed().flatMap(({ sentences: items }) => items);
  const spots = (text) =>
    texts.flatMap((field) =>
      field.runs
        .filter((run) => run.text.includes(text))
        .flatMap((run) =>
          run.parts.flatMap(([from]) =>
            run.parts
              .filter(([, to]) => run.text.slice(from, to) === text)
              .map(([, to]) => ({ field, run, from, to })),
          ),
        ),
    );
  const write = (field, html) => Object.assign(field, { html, runs: runs(html), changed: true });
  // How many sentences of a passage the record holds as they stand. Notes and labels hang on their passage: none.
  const held = (kind, html) =>
    words(unnumbered(html))
      .flatMap(sentences)
      .filter((text, i, all) => known.has(fingerprint([kind, text, all[i - 1] ?? ''].join('\n')))).length;
  const nearer = (field, html) => held(field.kind, html) > held(field.kind, field.html);

  for (const { old, new: now } of listed.filter((item) => item.new)) {
    let places = spots(now).map((spot) => ({ ...spot, html: reworded(spot.field.html, spot, old) }));
    // The new words may have stood elsewhere before.
    if (places.length > 1) places = places.filter(({ field, html }) => nearer(field, html));
    const [{ field, run, html } = {}] = places;
    if (places.length !== 1 || field.fixed || run.fixed) return undefined;
    write(field, html);
    if (spots(old).length !== 1) return undefined;
  }

  // The page does not show where a deleted sentence stood. The record does: after the sentence before it.
  const withOne = (html, text) =>
    runs(html)
      .filter((run) => !run.fixed)
      .flatMap(({ chars, parts }) => {
        const end = chars.at(-1).to;
        const last = end + html.slice(end).match(/^(?:<\/(?:a|em|span|strong)>)*/)[0].length;
        return [...parts.map(([from]) => [chars[from].from, `${escaped(text)} `]), [last, ` ${escaped(text)}`]];
      })
      .map(([at, more]) => html.slice(0, at) + more + html.slice(at));
  const fields = texts.filter(({ fixed, html }) => !fixed && !html.startsWith('<svg'));
  for (const { old } of listed.filter((item) => !item.new)) {
    if (spots(old).length) return undefined;
    const back = fields
      .values()
      .map((field) => ({ field, html: withOne(field.html, old).find((html) => nearer(field, html)) }))
      .find(({ html }) => html);
    if (!back) return undefined;
    write(back.field, back.html);
  }
  for (const { put, html } of texts.filter(({ changed }) => changed)) put(html);
  return copy;
}

const pageOrigin = new WeakMap();

/** `raw` is the page's link-repair receipt, or both receipts: `[links, texts]`. */
function reverted(record, page, raw, load = false, name = record?.page) {
  const origin = load && isObj(page) ? pageOrigin.get(page) : undefined;
  if (origin && origin.name === name) raw = loadReceipts(name, origin.commit);
  const [rawLinks, rawTexts] = Array.isArray(raw) ? raw : [raw];
  const links = name ? parseRepairs(name, rawLinks) : { ok: true, map: null };
  const texts = name ? parseTexts(name, rawTexts, rawLinks) : { ok: true };
  const before = texts.repairs && unrepaired(page, texts.repairs, compared(record));
  return {
    ok: links.ok && texts.ok,
    error: [links.error, texts.error].filter(Boolean).join('\n'),
    copy: links.map || before ? passages(readerText(before ?? page, links.map)) : undefined,
  };
}

const passages = (lines) => Map.groupBy(lines, ({ group }) => group);
const ADDRESS = / ⟨[^⟩]*⟩/g;
const spoken = (lines) => lines.map(({ text }) => text.replace(ADDRESS, '')).join('\n');

/**
 * Divide sentences into those that `known` covers and the rest. A second copy needs a second count. `copy` holds
 * the passages before their repairs. A repair can split a sentence or take one out, so a passage whose words were
 * repaired counts only when every sentence that stood there was compared.
 */
function divide(lines, known, copy) {
  const left = new Map(known);
  const [done, open] = [[], []];
  const has = (id, n = 1) => (left.get(id) ?? 0) >= n;
  const take = (id) => left.set(id, left.get(id) - 1);
  for (const [group, now] of passages(lines)) {
    let was = copy?.get(group);
    if (was && spoken(was) !== spoken(now)) {
      if ([...count(idsOf(was))].every(([id, n]) => has(id, n))) {
        idsOf(was).forEach(take);
        done.push(...was);
        continue;
      }
      was = undefined;
    }
    now.forEach((line, i) => {
      const hit = [line.id, was?.[i].id].find((id) => has(id));
      if (hit === undefined) return open.push(line);
      take(hit);
      done.push({ ...line, id: hit });
    });
  }
  return { done, open };
}

/** The sentences that nobody has compared as they stand on the page now. */
export function uncompared(page, record, repairs) {
  const lines = readerText(page);
  const { copy } = reverted(record, page, repairs, arguments.length < 3);
  return divide(lines, compared(record), copy).open;
}

/**
 * Whether a check read all of this page. It must name the page, its sentences must give the
 * fingerprint of the text it names, and most of the page must still stand as it was read.
 */
function whole(page, record, check, copy, lines = readerText(page)) {
  const { read, of, text, ids = '' } = check;
  if (!(of > 0) || read !== of) return false;
  const altOf = new Map(
    [...passages(lines)].flatMap(([group, now]) => now.map(({ id }, i) => [id, copy?.get(group)?.[i]?.id])),
  );
  const now = [...new Set(idsOf(lines))];
  const most = (stands) => now.filter(stands).length * 2 > now.length;
  if (readBefore(record, text)) {
    // Which sentences it read was not kept. Those that a later correction compared were not among them.
    const corrected = held(
      record,
      record.checks.filter((one) => one.read < one.of),
    );
    return most((id) => !corrected.has(id) && !corrected.has(altOf.get(id)));
  }
  const known = new Set(ids.split(' '));
  return (
    check.page === record.page &&
    known.size === of &&
    fingerprint(ids) === text &&
    most((id) => known.has(id) || known.has(altOf.get(id)))
  );
}

/** How many companies read the whole page. Two count together only when both read the same text. */
function readings(page, record, copy, lines = readerText(page)) {
  const readers = new Map();
  for (const check of record?.checks ?? [])
    if (whole(page, record, check, copy, lines))
      readers.set(check.text, new Set(readers.get(check.text)).add(MODELS.get(check.checker)));
  return Math.max(0, ...[...readers.values()].map(({ size }) => size));
}
const wanted = (page) =>
  Date.parse(page.whats_new?.published) <= Date.parse(ONE_CHECKER_UNTIL) ? 1 : 2;
/**
 * A page from before the check whose record is still to come. The records follow in one change.
 * Three of them came to main in the form of an earlier script, with `;` between the passages.
 */
export const waits = (name, page, record) =>
  wanted(page) === 1 &&
  !(
    record &&
    (record.page !== name || Object.values(record.sentences).every((ids) => !ids.includes(';')))
  );

/** Why this page may not be public. Empty means it may. */
export function problems(name, page, record, repairs) {
  if (!record)
    return [
      `${name}: nobody has compared this page with its sources. ` +
        `Run: npm run --silent source:order -- ${name} > order.md (steps: ${RULES})`,
    ];
  const out = [];
  if (record.page !== name) out.push(`${name}: this is the record of ${record.page}`);
  const lines = readerText(page);
  const { ok, error, copy: matched } = reverted(record, page, repairs, arguments.length < 4, name);
  if (!ok) out.push(error);
  const copy = record.page === name ? matched : undefined;
  const open = divide(lines, compared(record), copy).open;
  if (open.length)
    out.push(
      [
        `${name}: ${open.length} sentence(s) are new, changed or moved since the page was compared with its sources:`,
        ...open.slice(0, 20).map(({ id, place, text }) => `  [${id}] ${place}: ${short(text)}`),
        ...(open.length > 20 ? [`  … and ${open.length - 20} more`] : []),
        `Only these need comparing. Run: npm run --silent source:order -- ${name} > order.md (steps: ${RULES})`,
      ].join('\n'),
    );
  const present = new Set(lines.map(({ words }) => words));
  record.checks.forEach(({ checker, wrote, date, faults }, at) => {
    if (
      ![checker, ...wrote].every((model) => MODELS.has(model)) ||
      !wrote.length ||
      !/^\d{4}-\d\d-\d\d$/.test(date)
    )
      out.push(`${name}: check ${at + 1} needs its date and the names that source:record writes`);
    if (wrote.includes(checker)) out.push(`${name}: ${checker} checked its own text`);
    for (const [i, fault] of faults.entries()) {
      if (fault.settled === 'corrected' ? present.has(fault.words) : !kept(fault))
        out.push(
          `${name}: fault ${at + 1}.${i + 1} is not settled: ${fault.kind}: ` +
            `${short(fault.said)} — ${fault.why}. Correct it, or say why these words stay where they ` +
            `still stand: --keep ${at + 1}.${i + 1}="…"`,
        );
    }
  });
  if (readings(page, record, copy, lines) < wanted(page))
    out.push(
      wanted(page) === 1
        ? `${name}: a model must read the whole page`
        : `${name}: two models from different companies must read the whole of the same text of this page`,
    );
  return out;
}

// ---------------------------------------------------------------- files

const pageFile = (name) => {
  const [kind, slug, more] = name.split('/');
  if (!KINDS[kind] || !/^[a-z0-9-]+$/.test(slug ?? '') || more !== undefined)
    throw new Error(`Name a page like bio/ostafii-dashkevych or hist/orsha-1514, not ${name}`);
  return `${KINDS[kind].folder}/${slug}/${KINDS[kind].file}`;
};
export const loadPage = (name, commit) => {
  const page = JSON.parse(
    commit
      ? execFileSync('git', ['show', `${commit}:${pageFile(name)}`], { cwd: repo, maxBuffer: 1e8 })
      : readFileSync(join(repo, pageFile(name)), 'utf8'),
  );
  if (isObj(page)) pageOrigin.set(page, { name, commit: commit || undefined });
  return page;
};
const recordFile = (name) => join(RECORDS, name + '.json');
export const loadRecord = (name) =>
  existsSync(recordFile(name)) ? JSON.parse(readFileSync(recordFile(name), 'utf8')) : undefined;
/** A JSON file of the checkout or of a commit. An object that names a field twice is refused, as the publisher does. */
function loadJson(rel, commit) {
  const parse = (bytes) => {
    const text = UTF8.decode(bytes);
    const data = JSON.parse(text);
    const strings = (json) => json.match(/"(?:[^"\\]|\\.)*"/g)?.length;
    return strings(text) === strings(JSON.stringify(data)) ? data : new Error('a field stands twice');
  };
  try {
    if (commit) {
      try {
        execFileSync('git', ['cat-file', '-e', `${commit}:${rel}`], { cwd: repo, stdio: 'ignore' });
      } catch {
        return undefined;
      }
      return parse(execFileSync('git', ['cat-file', 'blob', `${commit}:${rel}`], { cwd: repo, maxBuffer: 1e7 }));
    }
    if (!lstatSync(join(repo, rel)).isFile()) return new Error('not a regular file');
    return parse(readFileSync(join(repo, rel)));
  } catch (error) {
    if (!commit && error?.code === 'ENOENT') return undefined;
    return error instanceof Error ? error : new Error(String(error));
  }
}
export function loadRepairs(name, commit) {
  pageFile(name);
  return loadJson(`plans/link-repairs/${name}.json`, commit);
}
/** Both receipts of a page. A text repair counts only for a life that is still in the list of the old pages. */
function loadReceipts(name, commit) {
  const links = loadRepairs(name, commit);
  const waiting = loadJson('plans/teacher-reads/before-check.json', commit);
  const old = isObj(waiting) && Object.hasOwn(waiting, name);
  return [links, old ? loadJson(`plans/text-repairs/${name}.json`, commit) : undefined];
}
export const publicPages = () =>
  Object.entries(KINDS).flatMap(([kind, { folder }]) =>
    readdirSync(join(repo, folder))
      .sort()
      .map((slug) => kind + '/' + slug)
      .filter((name) => loadPage(name).published === true),
  );

// ---------------------------------------------------------------- the two commands

/** The text to give to the checker: the rules, then the sentences that need an answer. */
export function order(name, page, record, rules, answers = [], repairs) {
  const text = readerText(page);
  const copy =
    record?.page === name ? reverted(record, page, repairs, arguments.length < 6).copy : undefined;
  const done = new Set(answers.flatMap(({ id = '' }) => id.split(/[\s,]+/)));
  const open = new Set(divide(text, compared(record), copy).open.filter(({ id }) => !done.has(id)));
  const places = new Set([...open].map(({ place }) => place));
  const listed = text.filter(({ place }) => places.has(place));
  return [
    rules.trim(),
    `\n## The page: ${name}\n`,
    `The whole text and its source lists: \`${pageFile(name)}\`. ${new Set(idsOf([...open])).size} sentences to compare.`,
    'A number that stands here twice is the same statement in the same setting: one line answers both.',
    'A line without a number in brackets is there only so that you understand the others.\n',
    ...listed.map(
      (sentence) =>
        `- ${open.has(sentence) ? `[${sentence.id}] ` : ''}(${sentence.place}) ${sentence.text}`,
    ),
    '',
  ].join('\n');
}

/** Add one checker's answer to the record. */
export function addCheck(record, options) {
  const { page, checkedPage = page, answers, checker, wrote, date, keep = {} } = options;
  const present = readerText(page);
  const { copy } = reverted(record, page, options.repairs, !('repairs' in options));
  const read = readerText(checkedPage);
  const text = new Map(read.map((line) => [line.id, line]));
  const complaints = [];
  const ids = new Set();
  // One line may answer for several sentences that rest on the same passage. A sentence may have
  // two answers; every fault in them counts.
  const each = answers.flatMap(({ id = '', ...answer }) =>
    id.split(/[\s,]+/).map((one) => ({ ...answer, id: one })),
  );
  const single = [...new Map(each.map((one) => [JSON.stringify(one), one])).values()];
  for (const { id, verdict, source, words: quoted, why } of single) {
    if (!text.has(id))
      complaints.push(`${id}: no such sentence. Was the page changed after the order? Use --at`);
    if (!VERDICTS.includes(verdict))
      complaints.push(`${id}: verdict must be one of ${VERDICTS.join(', ')}`);
    else if (!['none', 'uncheckable'].includes(verdict) && !(source?.trim() && quoted?.trim()))
      complaints.push(`${id}: "${verdict}" needs the source and its exact words`);
    if (FAULTS.includes(verdict) && !why?.trim())
      complaints.push(`${id}: "${verdict}" needs a why`);
    ids.add(id);
  }
  if (answers.length && !MODELS.has(checker)) complaints.push('Name who compared with --checker');
  if (answers.length && !wrote.length) complaints.push('Name who wrote the sentences with --wrote');
  if (answers.length && wrote.includes(checker))
    complaints.push(`${checker} wrote this text and cannot check it`);
  const left = [...text.keys()].filter((id) => !ids.has(id));
  if (answers.length && left.length && readings(page, record, copy, present) < wanted(page))
    complaints.push(
      `This page still needs a whole reading, and ${left.length} sentences have no answer: ` +
        `${left.slice(0, 5).join(', ')} … Let the same checker answer the rest, then record all ` +
        'its answers at once: --answer one.jsonl --answer two.jsonl',
    );
  if (complaints.length) throw new Error(complaints.join('\n'));

  const faults = single
    .filter(({ verdict }) => FAULTS.includes(verdict))
    .map(({ id, verdict, why }) => {
      const { words, text: said } = text.get(id);
      return { words, kind: verdict, said: short(said), why };
    });
  const next = { ...record, checks: [...(record?.checks ?? [])] };
  if (answers.length)
    next.checks.push({
      page: record?.page,
      date,
      checker,
      wrote,
      read: ids.size,
      of: text.size,
      text: fingerprint(idsOf(read).join(' ')),
      ids: idsOf(read)
        .filter((id) => ids.has(id))
        .join(' '),
      faults,
    });

  const known = compared(record);
  for (const [id, n] of count(idsOf(read)))
    if (ids.has(id)) known.set(id, Math.max(n, known.get(id) ?? 0));
  // One line for each chapter, so that two changes of a page seldom meet in one line.
  next.sentences = {};
  for (const line of divide(present, known, copy).done) {
    const part = partOf(line);
    next.sentences[part] = next.sentences[part] ? next.sentences[part] + ' ' + line.id : line.id;
  }
  const there = new Set(present.map(({ words }) => words));
  const reasons = { ...keep };
  next.checks = next.checks.map((check, at) => ({
    ...check,
    faults: check.faults.map(({ settled, ...fault }, i) => {
      if (!there.has(fault.words)) return { ...fault, settled: 'corrected' };
      const reason = reasons[`${at + 1}.${i + 1}`];
      delete reasons[`${at + 1}.${i + 1}`];
      if (reason) return { ...fault, settled: 'kept: ' + reason };
      return kept({ settled }) ? { ...fault, settled } : fault;
    }),
  }));
  const unused = Object.keys(reasons);
  if (unused.length)
    throw new Error(
      `No open fault ${unused.join(', ')}. Name it by its number as it is printed, like 2.5, with a reason`,
    );
  return next;
}

const HELP = `Compare every statement of a page with its source. Steps: ${RULES}

  npm run source:order -- <page>                    print the order for the checker
  npm run source:record -- <page> [options]         write the checker's answer into the record
  npm run source:status                             what is still open on the public pages

  <page>              bio/<slug> or hist/<slug>
  --answer <file>     the checker's answer, one JSON object on a line; repeat for each file.
                      order: leave out what these files answer (for a checker who stopped early)
  --checker <model>   who compared, "Gemini 4 Neon" or gemini-4-neon-high
  --wrote <model>     who wrote the sentences that were compared; repeat for each
  --at <commit>       the checker read the page as it was in this commit
  --all               order: every sentence, also those compared before (for a second checker)
  --keep <fault>=<why>  a named fault that stays, by its number like 2.5, with the reason; repeat for each
`;

function main([command, name, ...rest]) {
  const options = { wrote: [], keep: {}, answer: [] };
  for (let i = 0; i < rest.length; i += 1) {
    const flag = rest[i];
    if (flag === '--all') options.all = true;
    else if (!/^--(?:answer|checker|wrote|at|keep)$/.test(flag) || rest[i + 1] === undefined)
      throw new Error(`Unknown or empty option: ${flag}\n\n${HELP}`);
    else {
      const value = rest[(i += 1)];
      if (flag === '--wrote') options.wrote.push(modelName(value));
      else if (flag === '--answer') options.answer.push(value);
      else if (flag === '--keep') {
        const [id, ...why] = value.split('=');
        options.keep[id] = why.join('=').trim();
      } else options[flag.slice(2)] = flag === '--checker' ? modelName(value) : value;
    }
  }
  const answers = options.answer.flatMap((file) =>
    readFileSync(file, 'utf8')
      .split('\n')
      .filter((line) => line.trim().startsWith('{'))
      .map((line) => JSON.parse(line)),
  );
  if (command === 'order' && name) {
    const guide = readFileSync(join(repo, RULES), 'utf8');
    const rules = guide.split('<!-- order -->')[1];
    if (!rules) throw new Error(`${RULES} has lost its <!-- order --> marks`);
    const record = options.all ? undefined : loadRecord(name);
    const repairs = options.all ? [] : loadReceipts(name, options.at);
    for (const { ok, error } of [parseRepairs(name, repairs[0]), parseTexts(name, repairs[1], repairs[0])])
      if (!ok) console.error(error);
    process.stdout.write(order(name, loadPage(name, options.at), record, rules, answers, repairs));
  } else if (command === 'record' && name) {
    if (!answers.length && !loadRecord(name)) throw new Error('No answer to record');
    const page = loadPage(name);
    const record = addCheck(loadRecord(name) ?? { page: name }, {
      page,
      checkedPage: loadPage(name, options.at),
      answers,
      checker: options.checker ?? '',
      wrote: options.wrote,
      keep: options.keep,
      date: new Date().toISOString().slice(0, 10),
    });
    mkdirSync(dirname(recordFile(name)), { recursive: true });
    writeFileSync(recordFile(name), JSON.stringify(record, null, 2) + '\n');
    console.log(problems(name, page, record).join('\n') || `${name}: may be public`);
  } else if (command === 'status') {
    const open = publicPages().flatMap((name) => {
      const [page, record] = [loadPage(name), loadRecord(name)];
      return waits(name, page, record)
        ? [`${name}: public before this check existed, record still to come`]
        : problems(name, page, record);
    });
    console.log(open.join('\n') || 'Every public page was compared with its sources');
    process.exitCode = open.length ? 1 : 0;
  } else {
    console.log(HELP);
    process.exitCode = command === 'help' || command === '--help' ? 0 : 1;
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  try {
    main(process.argv.slice(2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
