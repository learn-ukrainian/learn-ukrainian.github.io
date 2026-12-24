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
// Pages that were public by this time were read whole by one model, later ones by two.
const ONE_CHECKER_UNTIL = '2026-12-24T07:00:00Z';
const VERDICTS = ['ok', 'none', ...FAULTS];

// ---------------------------------------------------------------- what a reader reads

// Layout, addresses inside the page, and the reading time. Any other text counts, so a field
// that is added to the pages later is checked until someone lists it here.
const NOT_READ = new Set(
  (
    'file width height id to go link era approved published updated type kind layer mark stop ' +
    'views swatch duration n'
  ).split(' '),
);
// These name the row they stand in: a year, a place, a relative, a word of the dictionary. They
// are read together with every sentence of the row, so another date asks for the whole row.
const ROW = ['date', 'town', 'name', 'word'];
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
    .replace(/[\u0301\u00ad\u200b]/g, '')
    .split('\n')
    .map((line) => line.replace(/\s+/g, ' ').trim())
    .filter((line) => /[\p{L}\p{N}]/u.test(line));
}

/** Cut before a capital letter, but not after «с.», «1528 р.» or an initial. */
function sentences(line) {
  const found = [];
  for (const piece of line.split(/(?<=[.!?…][»”")⟩]*)\s+(?=[«„“"(–—\s]*\p{Lu})/u)) {
    const last = found.at(-1);
    if (last !== undefined && /(?:^|[^\p{L}])\p{L}{1,3}\.$/u.test(last))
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

const fingerprint = (text) => createHash('sha256').update(text).digest('hex').slice(0, 8);

/** Every sentence of a page in reading order: `{ id, place, text }`. */
export function readerText(page) {
  const found = [];
  const add = (place, text) => found.push({ id: fingerprint(text), place, text });
  const lines = (place, html, row = '') => {
    if (html.startsWith('<svg')) {
      const names = lettering(html);
      if (names.length) add(place, 'Написи на карті: ' + [...new Set(names)].join(', '));
      return;
    }
    for (const line of words(html))
      for (const sentence of sentences(line)) add(place, row + sentence);
  };
  const walk = (value, place, key) => {
    if (typeof value === 'string') lines(place, value);
    else if (Array.isArray(value)) {
      if ((key === 'text' || key === 'sentence') && value.length)
        lines(place, value.map((part) => part.label ?? part).join(''));
      else if (key === 'evidenceRefs') add(place, place + ' — примітки ' + value.join(', '));
      else if (key === 'cells') add(place, value.flatMap(words).join(' | '));
      else
        value.forEach((item, i) =>
          walk(
            item,
            place + ' ' + (item?.n ?? i + 1),
            key === 'rows' && Array.isArray(item) ? 'cells' : '',
          ),
        );
    } else if (value && typeof value === 'object') {
      const head = ROW.filter((name) => typeof value[name] === 'string');
      const row = head.map((name) => words(value[name]).join(' ')).join(' · ');
      const rest = Object.entries(value).filter(
        ([name, item]) => !NOT_READ.has(name) && !head.includes(name) && item !== null,
      );
      const before = found.length;
      if (typeof value.word === 'string' && rest.length) {
        // A word of the dictionary with its meaning and source is one statement.
        add(place, row + ': ' + rest.flatMap(([, item]) => words(item)).join(' '));
        return;
      }
      for (const [name, item] of rest) {
        const inside =
          Array.isArray(value.paragraphs) || name === 'text' || name.startsWith('evidence');
        const next = !place ? name : inside ? place : place + ' ' + name;
        // The number of a note is not part of its words: a new paragraph moves all of them.
        if (typeof item === 'string')
          lines(
            next,
            name === 'evidence' ? item.replace(/^(<strong>)?\d+\.\s/, '$1') : item,
            row && row + ': ',
          );
        else walk(item, next, name);
      }
      if (row && found.length === before) add(place, row);
    }
  };
  walk(page, '', '');
  return found;
}

// ---------------------------------------------------------------- what is still open

const company = (name) => name.match(/ \(([^()]+)\)$/)?.[1];
const short = (text) => (text.length > 160 ? text.slice(0, 157) + '…' : text);
const covered = (record) =>
  new Set(Object.values(record?.sentences ?? {}).flatMap((ids) => ids.split(' ')));

export function uncompared(page, record) {
  const known = covered(record);
  const seen = new Set();
  return readerText(page).filter(({ id }) => !known.has(id) && !seen.has(id) && seen.add(id));
}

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
        `${name}: ${open.length} sentence(s) are new or changed since the page was compared with its sources:`,
        ...open.slice(0, 20).map(({ id, place, text }) => `  [${id}] ${place}: ${short(text)}`),
        ...(open.length > 20 ? [`  … and ${open.length - 20} more`] : []),
        `Only these need comparing. Run: npm run --silent source:order -- ${name} > order.md (steps: ${RULES})`,
      ].join('\n'),
    );
  const present = new Set(readerText(page).map(({ id }) => id));
  for (const check of record.checks) {
    const { checker, wrote, date, faults } = check;
    if (
      !company(checker) ||
      !wrote.length ||
      !wrote.every(company) ||
      !/^\d{4}-\d\d-\d\d$/.test(date)
    )
      out.push(`${name}: a check needs its date, its checker and the writers as "Model (Company)"`);
    if (wrote.includes(checker)) out.push(`${name}: ${checker} checked its own text`);
    for (const fault of faults) {
      if (
        fault.settled === 'corrected'
          ? present.has(fault.id)
          : !/^kept: \S/.test(fault.settled ?? '')
      )
        out.push(
          `${name}: a fault is not settled: [${fault.id}] ${fault.kind}: ${short(fault.said)}`,
        );
    }
  }
  const whole = record.checks.filter(({ read, of }) => read === of).map((c) => company(c.checker));
  const needed = page.whats_new?.published <= ONE_CHECKER_UNTIL ? 1 : 2;
  if (new Set(whole).size < needed)
    out.push(
      needed === 1
        ? `${name}: a model must read the whole page`
        : `${name}: two models from different companies must read the whole page`,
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
  const open = new Set(uncompared(page, record).map(({ id }) => id));
  const text = readerText(page);
  const places = new Set(text.filter(({ id }) => open.has(id)).map(({ place }) => place));
  const listed = text.filter(({ place }) => places.has(place));
  const seen = new Set();
  return [
    rules.trim(),
    `\n## The page: ${name}\n`,
    `The whole text and its source lists: \`${pageFile(name)}\`. ${open.size} sentences to compare.`,
    'A line without a number in brackets is there only so that you understand the others.\n',
    ...listed.map(({ id, place, text: line }) => {
      const first = open.has(id) && !seen.has(id) && seen.add(id);
      return `- ${first ? `[${id}] ` : ''}(${place}) ${line}`;
    }),
    '',
  ].join('\n');
}

/** Add one checker's answer to the record. */
export function addCheck(
  record,
  { page, checkedPage = page, answers, checker, wrote, date, keep = {} },
) {
  const text = new Map(readerText(checkedPage).map((sentence) => [sentence.id, sentence.text]));
  const complaints = [];
  const ids = new Set();
  // One line may answer for several sentences that rest on the same passage.
  const single = answers.flatMap(({ id = '', ...answer }) =>
    id.split(/[\s,]+/).map((one) => ({ ...answer, id: one })),
  );
  for (const { id, verdict, source, words: quoted, why } of single) {
    if (!text.has(id))
      complaints.push(`${id}: no such sentence. Was the page changed after the order? Use --at`);
    else if (ids.has(id)) complaints.push(`${id}: answered twice`);
    if (!VERDICTS.includes(verdict))
      complaints.push(`${id}: verdict must be one of ${VERDICTS.join(', ')}`);
    else if (!['none', 'uncheckable'].includes(verdict) && !(source?.trim() && quoted?.trim()))
      complaints.push(`${id}: "${verdict}" needs the source and its exact words`);
    if (FAULTS.includes(verdict) && !why?.trim())
      complaints.push(`${id}: "${verdict}" needs a why`);
    ids.add(id);
  }
  if (answers.length && (!company(checker) || !wrote.length || !wrote.every(company)))
    complaints.push('Name the checker and the writers as "Model (Company)"');
  if (wrote.includes(checker)) complaints.push(`${checker} wrote this text and cannot check it`);
  if (complaints.length) throw new Error(complaints.join('\n'));

  const faults = single
    .filter(({ verdict }) => FAULTS.includes(verdict))
    .map(({ id, verdict, why }) => ({ id, kind: verdict, said: short(text.get(id)), why }));
  const next = { ...record, checks: [...(record?.checks ?? [])] };
  if (answers.length)
    next.checks.push({ date, checker, wrote, read: ids.size, of: text.size, faults });

  const known = new Set([...covered(record), ...ids]);
  const present = readerText(page);
  next.sentences = {};
  for (const { id, place } of present) {
    if (!known.delete(id)) continue;
    // One line for each chapter, so that two changes of a page seldom meet in one line.
    const [part] = place.match(/^(?:chapters|sections) \d+|^\w+/);
    next.sentences[part] = [...(next.sentences[part]?.split(' ') ?? []), id].join(' ');
  }
  const there = new Set(present.map(({ id }) => id));
  next.checks = next.checks.map((check) => ({
    ...check,
    faults: check.faults.map((fault) => {
      if (!there.has(fault.id)) return { ...fault, settled: 'corrected' };
      if (keep[fault.id]) return { ...fault, settled: 'kept: ' + keep[fault.id] };
      return fault.settled === 'corrected' ? { ...fault, settled: undefined } : fault;
    }),
  }));
  return next;
}

const HELP = `Compare every statement of a page with its source. Steps: ${RULES}

  npm run source:order -- <page>                    print the order for the checker
  npm run source:record -- <page> [options]         write the checker's answer into the record
  npm run source:status                             what is still open on the public pages

  <page>              bio/<slug> or hist/<slug>
  --answer <file>     the checker's answer, one JSON object on a line
  --checker <name>    who compared, "Gemini 4 Neon (Google)"
  --wrote <name>      who wrote the sentences that were compared; repeat for each
  --at <commit>       the checker read the page as it was in this commit
  --all               order: every sentence, also those compared before (for a second checker)
  --keep <id>=<why>   a named fault that stays, with the reason; repeat for each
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
      if (flag === '--wrote') options.wrote.push(value);
      else if (flag === '--keep') {
        const [id, ...why] = value.split('=');
        options.keep[id] = why.join('=').trim();
      } else options[flag.slice(2)] = value;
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
