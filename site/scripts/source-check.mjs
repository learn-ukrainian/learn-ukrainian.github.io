// Every statement of a public page is compared with its source before readers see it.
// This file prepares that work, records its result, and tells CI what is still open.
// The rules for the checker and the steps: docs/bio-epic/source-check.md.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const repo = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const RECORDS = join(repo, 'site/src/data/source-checks');
const RULES = 'docs/bio-epic/source-check.md';
const KINDS = {
  bio: { folder: 'site/src/data/bio/entries', file: 'entry.json' },
  hist: { folder: 'site/src/data/history/lessons', file: 'lesson.json' },
};
const FAULTS = ['wrong', 'stronger', 'reference', 'uncheckable'];
// Pages that were public by this time were read whole by one model. Their record says what is still
// `due`. A later page needs two whole readings and can have nothing due.
const ONE_CHECKER_UNTIL = '2026-12-24T07:00:00Z';
const VERDICTS = ['ok', 'none', ...FAULTS];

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
const BLOCK_END = /<\/(?:p|li|ul|ol|h\d|div|summary|details|blockquote|tr|figcaption)>|<br\s*\/?>/g;
const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };

/** The words of a piece of HTML, one block to a line. The address of an outside link stays. */
function words(html) {
  return html
    .replace(/<a\b[^>]*?\bhref="(https?:[^"]*)"[^>]*>([\s\S]*?)<\/a>/g, '$2 ⟨$1⟩')
    .replace(BLOCK_END, '\n')
    .replace(/(<\/\w+>)(?=<\w)/g, '$1 ')
    .replace(/<[^>]*>/g, '')
    .replace(/&(?:#(\d+)|(\w+));/g, (all, code, name) =>
      code ? String.fromCodePoint(Number(code)) : (ENTITIES[name] ?? all),
    )
    .normalize('NFC')
    .replace(/[\u0301\u00ad\u200b↗↑]/g, '')
    .split('\n')
    .map((line) => line.replace(/\s+/g, ' ').trim())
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

const lettering = (svg) =>
  [...svg.matchAll(/<(text|title|desc)\b[^>]*>([\s\S]*?)<\/\1>/g)]
    .map(([, , inner]) => words(inner).join(' '))
    .filter(Boolean)
    .sort();

// The number of a note, and the numbers of the paragraphs it goes back to, are not part of its
// words: a new paragraph moves all of them. Elsewhere such a number is a year and stays.
const unnumbered = (html) =>
  html
    .replace(/<span class="back">[\s\S]*?<\/span>/g, '')
    .replace(/(\bid="e[^"]+"[^>]*>(?:<[^>]+>)*)(?:Абзаци?\s)?\d[\d,–\s]*\p{L}?\.\s*/gu, '$1');
const unnumberedNote = (html) => html.replace(/^((?:<[^>]+>)*)\d+\p{L}?\.\s/u, '$1');
const first = (html) => sentences(words(html)[0] ?? '')[0] ?? '';

const idsOf = (lines) => lines.map(({ id }) => id);
const fingerprint = (text) => createHash('sha256').update(text).digest('hex').slice(0, 8);

/**
 * The texts of a page in reading order. Each is `{ owner, lines }`: the sentences of one paragraph,
 * note, label or caption, and the fingerprints of what it stands beside.
 */
function passages(page) {
  const found = [];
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
  const openings = [...texts.values()].map(first);
  const named = (id) => {
    const note = texts.get(id);
    if (note === undefined) return id;
    const start = first(note);
    return openings.filter((one) => one === start).length > 1 ? words(note).join(' ') : start;
  };
  // A stop of the journey names its paragraph by number.
  const numbered = new Map();
  const paragraph = (n) => numbered.get(n) ?? numbered.set(n, []).get(n);
  // `at` says where a text stands: its place, the kind of field, what it is beside, and the lists
  // that collect the fingerprints of the passages it is part of.
  const add = ({ place, kind, owner = [], within }, ...texts) => {
    if (!texts.length) return;
    const lines = texts.map((text) => ({ id: fingerprint(kind + ' ' + text), place, text }));
    found.push({ kind, owner, lines });
    for (const passage of within) passage.push(...idsOf(lines));
  };
  // `row` stands before every sentence.
  const say = (at, html, row = '') => {
    if (html.startsWith('<svg')) {
      const names = lettering(html);
      if (names.length) add(at, 'Написи на карті: ' + [...new Set(names)].join(', '));
    } else
      add(
        at,
        ...words(unnumbered(html))
          .flatMap(sentences)
          .map((sentence) => row + sentence),
      );
  };
  const joined = (parts) => parts.map((part) => part.label ?? part).join('');
  const walk = (value, at, key) => {
    if (typeof value === 'string') say(at, value);
    else if (Array.isArray(value)) {
      if ((key === 'text' || key === 'sentence') && value.length) say(at, joined(value));
      else if (key === 'evidenceRefs') add(at, 'примітки: ' + value.map(named).join(' | '));
      else if (key === 'views' || key === 'nav')
        // A view without a label has no button.
        for (const { label, name, to } of value.filter((one) => one.label))
          add({ ...at, owner: [fingerprint(name ?? to)] }, `Напис на кнопці: ${label}`);
      else if (/^(?:cells|heads?)$/.test(key)) add(at, value.flatMap(words).join(' | '));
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
        head.map((name) => words(value[name]).join(' ')).join(' · ') +
        (value.approx ? ' · Місце приблизне' : '');
      const rest = Object.entries(value).filter(
        ([name, item]) => !NOT_READ.has(name) && !head.includes(name) && item !== null,
      );
      if (typeof value.word === 'string' && rest.length) {
        // A word of the dictionary with its meaning and source is one statement.
        add(at, row + ': ' + rest.flatMap(([, item]) => words(item)).join(' '));
        return;
      }
      const before = found.length;
      const passage = typeof value.n === 'number' ? paragraph(value.n) : [];
      const thing = OWNER.map((name) => value[name]).find((name) => typeof name === 'string');
      for (const [name, item] of rest) {
        const inside =
          Array.isArray(value.paragraphs) || name === 'text' || name.startsWith('evidence');
        const beside = at.place && BESIDE.test(name);
        const next = {
          place: !at.place ? name : inside ? at.place : at.place + ' ' + name,
          kind: at.kind + ' ' + name,
          owner: thing ? [fingerprint(thing)] : (at.owner ?? (beside ? passage : undefined)),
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
        add(value.paragraph ? { ...at, owner: paragraph(value.paragraph) } : at, row);
    }
  };
  walk(page, { place: '', kind: '', within: [] }, '');
  // The same words in a second place get a number of their own, so that no answer counts for both.
  const seen = new Map();
  for (const line of found.flatMap(({ lines }) => lines)) {
    const n = (seen.get(line.id) ?? 0) + 1;
    seen.set(line.id, n);
    line.name = n === 1 ? line.id : `${line.id}/${n}`;
  }
  // Three sentences are enough to know a passage again. A note is known by what it stands beside as
  // a note, and a title as a title.
  return found.map(({ kind, owner, lines }) => ({
    owner: [...new Set(owner)].slice(0, 3).map((id) => fingerprint(kind + ' ' + id)),
    lines,
  }));
}

/** Every sentence of a page in reading order: `{ id, name, place, text }`. The checker answers by name. */
export const readerText = (page) => passages(page).flatMap(({ lines }) => lines);

// ---------------------------------------------------------------- what is still open

// Who may write or check. A model has one name here, however it was typed: "Gemini 4 Neon" and
// the fleet's names for its effort and account, gemini-4-neon-high-b, are all gemini-4-neon.
const MODELS = new Map([
  ['claude-opus-5-6', 'Anthropic'],
  ['gemini-4-hydrogen', 'Google'],
  ['gemini-4-neon', 'Google'],
  ['gpt-6-2-sol', 'OpenAI'],
  ['gpt-6-3-astra', 'OpenAI'],
  // Wrote the first texts of the ten oldest lessons; which version it was is not known.
  ['gpt-unnamed', 'OpenAI'],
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
const wordsOf = (fault) => fault.id.split('/')[0];
const kept = (fault) => /^kept: \S/.test(fault.settled ?? '');
// In a record a passage is `owner|sentences`, or only its sentences, with a semicolon after each.
const written = ({ owner, lines }) =>
  (owner.length ? owner.join(' ') + '|' : '') + idsOf(lines).join(' ');
const partOf = ({ lines: [{ place }] }) => place.match(/^(?:chapters|sections) \d+|^\w+/)[0];
const compared = (record) =>
  Object.values(record?.sentences ?? {})
    .flatMap((part) => part.split('; '))
    .map((passage) => {
      const [ids, owner] = passage.split('|').reverse();
      return { owner: owner?.split(' ') ?? [], lines: ids.split(' ').map((id) => ({ id })) };
    });

/** Which sentence of `known` each sentence of `now` is: the same words, passage and order. */
function match(now, known) {
  // A passage is known again by its sentences, and a note or label by what it stands beside.
  const near = new Map();
  for (const passage of known)
    for (const id of passage.owner.length ? passage.owner : idsOf(passage.lines))
      near.set(id, (near.get(id) ?? new Set()).add(passage));
  const pairs = now.flatMap(({ owner, lines }) => {
    const ids = idsOf(lines);
    const candidates = new Set(
      (owner.length ? owner : ids).flatMap((id) => [...(near.get(id) ?? [])]),
    );
    return [...candidates].flatMap((passage) => {
      const beside = passage.owner.filter((id) => owner.includes(id)).length;
      // One shared sentence of three does not make it the same place.
      if (beside * 2 < Math.max(owner.length, passage.owner.length)) return [];
      const before = idsOf(passage.lines);
      const common = lines.filter(({ id }) => before.includes(id));
      // Sentences that changed places say something else together. One that was taken out does not
      // matter.
      const same = [];
      let at = -1;
      for (const line of common) {
        at = before.indexOf(line.id, at + 1);
        if (at < 0) break;
        same.push([line, passage.lines[at]]);
      }
      const inOrder = same.length === common.length;
      const score = beside * 1000 + common.length + (inOrder ? 0.5 : 0);
      return { lines, passage, beside, score, same: inOrder ? same : [] };
    });
  });
  // Best pairs first. A compared passage answers for one passage of the page, not for its copies.
  // Who loses the passage it fits best does not fall back to one that it fits less.
  const found = new Map();
  const used = new Set();
  const lost = new Map();
  for (const { lines, passage, beside, same } of pairs.sort((one, two) => two.score - one.score)) {
    if (used.has(lines) || beside < lost.get(lines)) continue;
    if (used.has(passage)) {
      lost.set(lines, beside);
      continue;
    }
    used.add(lines).add(passage);
    for (const [line, before] of same) found.set(line, before);
  }
  return found;
}

/** The sentences of `now` that do not stand like that in `known`. */
function unknown(now, known) {
  const found = match(now, known);
  return new Set(now.flatMap(({ lines }) => lines).filter((line) => !found.has(line)));
}

/** The sentences that nobody has compared as they stand on the page now. */
export const uncompared = (page, record) => [...unknown(passages(page), compared(record))];

/** Why this page may not be public. Empty means it may. */
export function problems(name, page, record) {
  if (!record)
    return [
      `${name}: nobody has compared this page with its sources. ` +
        `Run: npm run --silent source:order -- ${name} > order.md (steps: ${RULES})`,
    ];
  const out = [];
  const open = uncompared(page, record);
  if (open.length)
    out.push(
      [
        `${name}: ${open.length} sentence(s) are new, changed or moved since the page was compared with its sources:`,
        ...open.slice(0, 20).map(({ id, place, text }) => `  [${id}] ${place}: ${short(text)}`),
        ...(open.length > 20 ? [`  … and ${open.length - 20} more`] : []),
        `Only these need comparing. Run: npm run --silent source:order -- ${name} > order.md (steps: ${RULES})`,
      ].join('\n'),
    );
  const present = new Set(readerText(page).map(({ id }) => id));
  const old = Date.parse(page.whats_new?.published) <= Date.parse(ONE_CHECKER_UNTIL);
  if (record.due && !old)
    out.push(`${name}: only a page from before the check may have something due`);
  record.checks.forEach(({ checker, wrote, date, faults }, at) => {
    if (
      ![checker, ...wrote].every((model) => MODELS.has(model)) ||
      !wrote.length ||
      !/^\d{4}-\d\d-\d\d$/.test(date)
    )
      out.push(`${name}: check ${at + 1} needs its date and the names that source:record writes`);
    if (wrote.includes(checker) && !(old && record.due))
      out.push(`${name}: ${checker} checked its own text`);
    for (const [i, fault] of faults.entries()) {
      if (fault.settled === 'corrected' ? present.has(wordsOf(fault)) : !kept(fault))
        out.push(
          `${name}: fault ${at + 1}.${i + 1} is not settled: [${fault.id}] ${fault.kind}: ` +
            `${short(fault.said)} — ${fault.why}. Correct it, or say why these words stay where they ` +
            `still stand: --keep ${at + 1}.${i + 1}="…"`,
        );
    }
  });
  // Two whole readings count together only when both models read the same text.
  const readers = new Map();
  for (const { checker, read, of, text } of record.checks)
    if (read === of) readers.set(text, new Set(readers.get(text)).add(MODELS.get(checker)));
  const most = Math.max(0, ...[...readers.values()].map(({ size }) => size));
  if (most < (old ? 1 : 2))
    out.push(
      old
        ? `${name}: a model must read the whole page`
        : `${name}: two models from different companies must read the whole of the same text`,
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
export const loadPage = (name, commit) =>
  JSON.parse(
    commit
      ? execFileSync('git', ['show', `${commit}:${pageFile(name)}`], { cwd: repo, maxBuffer: 1e8 })
      : readFileSync(join(repo, pageFile(name)), 'utf8'),
  );
const recordFile = (name) => join(RECORDS, name + '.json');
export const loadRecord = (name) =>
  existsSync(recordFile(name)) ? JSON.parse(readFileSync(recordFile(name), 'utf8')) : undefined;
export const publicPages = () =>
  Object.entries(KINDS).flatMap(([kind, { folder }]) =>
    readdirSync(join(repo, folder))
      .sort()
      .map((slug) => kind + '/' + slug)
      .filter((name) => loadPage(name).published === true),
  );

// ---------------------------------------------------------------- the two commands

/** The text to give to the checker: the rules, then the sentences that need comparing. */
export function order(name, page, record, rules) {
  const text = passages(page);
  const open = unknown(text, compared(record));
  const places = new Set([...open].map(({ place }) => place));
  const listed = text.flatMap(({ lines }) => lines).filter(({ place }) => places.has(place));
  return [
    rules.trim(),
    `\n## The page: ${name}\n`,
    `The whole text and its source lists: \`${pageFile(name)}\`. ${open.size} sentences to compare.`,
    'The same words in a second place have a number of their own, like 1a2b3c4d/2.',
    'A line without a number in brackets is there only so that you understand the others.\n',
    ...listed.map(
      (sentence) =>
        `- ${open.has(sentence) ? `[${sentence.name}] ` : ''}(${sentence.place}) ${sentence.text}`,
    ),
    '',
  ].join('\n');
}

/** Add one checker's answer to the record. */
export function addCheck(
  record,
  { page, checkedPage = page, answers, checker, wrote, date, keep = {} },
) {
  const read = passages(checkedPage);
  const text = new Map(readerText(checkedPage).map(({ name, text }) => [name, text]));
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
  if (complaints.length) throw new Error(complaints.join('\n'));

  const faults = single
    .filter(({ verdict }) => FAULTS.includes(verdict))
    .map(({ id, verdict, why }) => ({ id, kind: verdict, said: short(text.get(id)), why }));
  const next = { ...record, checks: [...(record?.checks ?? [])] };
  if (answers.length)
    next.checks.push({
      date,
      checker,
      wrote,
      read: ids.size,
      of: text.size,
      text: fingerprint(read.map(written).join('; ')),
      faults,
    });

  const present = passages(page);
  const before = unknown(present, compared(record));
  const now = match(present, read);
  const done = (line) => !before.has(line) || ids.has(now.get(line)?.name);
  next.sentences = {};
  for (const { owner, lines } of present) {
    const passage = { owner, lines: lines.filter(done) };
    if (!passage.lines.length) continue;
    // One line for each chapter, so that two changes of a page seldom meet in one line.
    const part = partOf(passage);
    next.sentences[part] = [...(next.sentences[part]?.split('; ') ?? []), written(passage)].join(
      '; ',
    );
  }
  const there = new Set(idsOf(readerText(page)));
  const reasons = { ...keep };
  next.checks = next.checks.map((check, at) => ({
    ...check,
    faults: check.faults.map(({ settled, ...fault }, i) => {
      if (!there.has(wordsOf(fault))) return { ...fault, settled: 'corrected' };
      const reason = reasons[`${at + 1}.${i + 1}`];
      delete reasons[`${at + 1}.${i + 1}`];
      if (reason) return { ...fault, settled: 'kept: ' + reason };
      return kept({ settled }) ? { ...fault, settled } : fault;
    }),
  }));
  const left = Object.keys(reasons);
  if (left.length)
    throw new Error(
      `No open fault ${left.join(', ')}. Name it by its number as it is printed, like 2.5, with a reason`,
    );
  return next;
}

const HELP = `Compare every statement of a page with its source. Steps: ${RULES}

  npm run source:order -- <page>                    print the order for the checker
  npm run source:record -- <page> [options]         write the checker's answer into the record
  npm run source:status                             what is still open on the public pages

  <page>              bio/<slug> or hist/<slug>
  --answer <file>     the checker's answer, one JSON object on a line
  --checker <model>   who compared, "Gemini 4 Neon" or gemini-4-neon-high
  --wrote <model>     who wrote the sentences that were compared; repeat for each
  --at <commit>       the checker read the page as it was in this commit
  --all               order: every sentence, also those compared before (for a second checker)
  --keep <fault>=<why>  a named fault that stays, by its number like 2.5, with the reason; repeat for each
`;

function main([command, name, ...rest]) {
  const options = { wrote: [], keep: {} };
  for (let i = 0; i < rest.length; i += 1) {
    const flag = rest[i];
    if (flag === '--all') options.all = true;
    else if (!/^--(?:answer|checker|wrote|at|keep)$/.test(flag) || rest[i + 1] === undefined)
      throw new Error(`Unknown or empty option: ${flag}\n\n${HELP}`);
    else {
      const value = rest[(i += 1)];
      if (flag === '--wrote') options.wrote.push(modelName(value));
      else if (flag === '--keep') {
        const [id, ...why] = value.split('=');
        options.keep[id] = why.join('=').trim();
      } else options[flag.slice(2)] = flag === '--checker' ? modelName(value) : value;
    }
  }
  if (command === 'order' && name) {
    const guide = readFileSync(join(repo, RULES), 'utf8');
    const rules = guide.split('<!-- order -->')[1];
    if (!rules) throw new Error(`${RULES} has lost its <!-- order --> marks`);
    process.stdout.write(
      order(name, loadPage(name, options.at), options.all ? undefined : loadRecord(name), rules),
    );
  } else if (command === 'record' && name) {
    const answers = options.answer
      ? readFileSync(options.answer, 'utf8')
          .split('\n')
          .filter((line) => line.trim().startsWith('{'))
          .map((line) => JSON.parse(line))
      : [];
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
    const waiting = JSON.parse(readFileSync(join(RECORDS, 'waiting.json'), 'utf8'));
    const open = publicPages().flatMap((page) =>
      waiting.includes(page)
        ? [`${page}: public before this check existed, record still missing`]
        : problems(page, loadPage(page), loadRecord(page)),
    );
    console.log(open.join('\n') || 'Every public page was compared with its sources');
    for (const page of publicPages()) {
      const due = loadRecord(page)?.due;
      if (due) console.log(`${page}: still due: ${due}`);
    }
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
