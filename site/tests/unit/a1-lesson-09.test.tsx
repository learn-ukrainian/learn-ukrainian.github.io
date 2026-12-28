import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import Quiz from '@site/src/components/Quiz';
import { exercises, lesson, recordings } from '@site/src/data/a1/lessons/lesson-09/lesson';
import { misplaced, pointing, prints, street, wall } from '@site/src/data/a1/lessons/lesson-09/pictures';

afterEach(cleanup);

type Row = [who: string, text: string, en: string];
type Talk = { table: Row[]; conversation?: { url: string; text: string } };
const tables = lesson.parts.flatMap(part => part.blocks).filter(block => 'table' in block) as unknown as Talk[];
const key = (cell: string) => /^\{([^}]+)\}$/.exec(cell)?.[1] as keyof typeof recordings | undefined;
const stem = (url: string) => url.split('/').at(-1)!.replace('.mp3', '') as keyof typeof recordings;

const bare = (text: string) => text.replaceAll('́', '');
const right = (question: { options: { text: string; correct: boolean }[] }) => question.options.filter(option => option.correct).map(option => option.text);

test('a sign in the street picture cannot say the opposite of the sorting key', () => {
  const drawn = Object.fromEntries([...street.alt.matchAll(/([А-ЯІЇ]+), (ВІДЧИНЕНО|ЗАЧИНЕНО)/g)].map(([, name, state]) => [name.toLowerCase(), state.toLowerCase()]));
  const keyed = Object.fromEntries(Object.entries(exercises.signs).flatMap(([state, places]) => places.map(({ text }) => [bare(text), bare(state)])));
  expect(Object.keys(keyed)).toHaveLength(7);
  expect(keyed).toEqual(drawn);
});

test('a door key cannot point at the wrong sign after the two signs change places', () => {
  const wanted = ['ВХІД', 'ТУАЛЕТ', 'УВАГА!', 'ВИХІД'];
  exercises.route.forEach((question, i) => {
    const [, a, b] = /left reads (.+?)\. Door B on the right reads (.+?)\.$/.exec(question.image!.alt)!;
    expect({ 'Door A': a, 'Door B': b }[right(question)[0]]).toBe(wanted[i]);
  });
  expect(new Set(exercises.route.map(question => right(question)[0])).size).toBe(2);
});

test('a caption or a question cannot get the number of another print', () => {
  const clue: Record<string, string> = {
    мак: 'red flower', чоловік: 'man', сік: 'orange drink', море: 'sailing boat', кіт: 'whiskers', жінка: 'woman', кіно: 'screen', хліб: 'loaf',
  };
  const shown = [...wall.alt.matchAll(/(\d)(?: is)? ([^,.]+?)(?=, \d|\.)/g)].map(([, n, what]) => [Number(n), what] as const);
  expect(exercises.captions).toHaveLength(8);
  for (const { left, right: print } of exercises.captions) {
    const what = shown.find(([n]) => print === `Print ${n}`)?.[1] ?? '';
    expect(what.split(' ')).toEqual(expect.arrayContaining(clue[bare(left)].split(' ')));
  }
  const things = [...pointing.alt.matchAll(/\d(?: is)? ([^,.]+)/g)].map(([, what]) => /man$/.test(what) ? 'Хто' : 'Що');
  expect(exercises.pointed.map(question => right(question)[0])).toEqual(things);
});

test('no button can say Хто or Що before the learner has chosen', () => {
  render(<Quiz questions={exercises.pointed} englishOnly />);
  const buttons = () => screen.getAllByRole('button').map(button => button.textContent!.trim()).filter(text => text !== '?');
  expect(buttons().sort()).toEqual([...Array(4).fill('Хто'), ...Array(4).fill('Що')]);
  for (const button of screen.getAllByRole('button', { name: 'Хто' })) fireEvent.click(button);
  expect(buttons().filter(text => /^[▶\s]*(Хто|Що) це\?$/.test(text))).toHaveLength(4);
});

test('the listening questions cannot print the number that the learner has to hear', () => {
  const heard = exercises.postcards.map(question => question.sounds[0].text);
  expect([...heard].sort()).toEqual(['оди́н', 'одна́', 'одне́', 'два', 'дві', 'три'].sort());
  for (const question of exercises.postcards) {
    expect(question.host!.url).toBe(question.sounds[0].url);
    expect(right(question)).toEqual([question.sounds[0].text]);
    expect(question.question + question.host!.label).not.toMatch(/[а-яіїєґ]/i);
  }
});

test('the picture of the boy’s mistake cannot hang the caption under the cat, or change the numbers of the long wall', () => {
  expect(misplaced.alt).toBe('Two prints on the wall. The card under print 3, an orange drink, reads кіт. Print 5, a ginger animal with whiskers, has no card.');
  for (const name of ['orange drink', 'whiskers']) {
    const number = (alt: string) => new RegExp(`(\\d)(?:,| is)? [^,.\\d]*${name}`).exec(alt)![1];
    expect(number(misplaced.alt)).toBe(number(wall.alt));
  }
  expect(misplaced.svg.match(/>кіт</g)).toHaveLength(1);
  expect(prints.soup.alt).not.toMatch(/beetroot|borshch/i);
});

test('a Ukrainian sentence or phrase that an exercise prints cannot stay without a recording', () => {
  const played = new Set(Object.values(recordings).map(({ uk }) => uk));
  const options = [...exercises.visit, ...exercises.part, ...exercises.interruption, ...exercises.sample].flatMap(question => question.options);
  const whole = options.map(({ text }) => text).filter(text => /[а-яіїєґ]/i.test(text) && !text.includes('…'));
  expect(whole.length).toBeGreaterThan(20);
  expect(whole.filter(text => !played.has(text))).toEqual([]);
});

test('the check after Nina’s part cannot ask for a line that the conversation does not have', () => {
  const nina = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block => 'table' in block ? block.table as Row[] : [])
    .filter(([who]) => who === 'Nina').map(([, cell]) => key(cell)!);
  expect(nina).toEqual(['nina-dobryi-den', 'nina-repeat', 'mene-zvaty-nina', 'is-this-kyiv', 'a-khto-tse', 'nina-thanks', 'nina-goodbye']);
  for (const question of exercises.part) {
    expect(nina).toContain(stem(question.sounds[0].url));
    expect(question.sounds[0].text).toContain(right(question)[0].replace(' …', ''));
  }
});

test('“Play the conversation” cannot leave out a line, add one or play the lines in another order', () => {
  const rows = tables.flatMap(({ table, conversation }) => [...(conversation ? [conversation] : []), ...table]);
  const talks: { url: string; text: string; lines: string[] }[] = [];
  for (const row of rows) {
    if (!Array.isArray(row)) talks.push({ ...row, lines: [] });
    else if (key(row[1])) talks.at(-1)!.lines.push(recordings[key(row[1])!].uk);
  }
  expect(talks.map(({ url }) => stem(url).replace('conversation-lesson-09-', ''))).toEqual(
    ['boy', 'what', 'girl', 'friend', 'visitor', 'first-meeting', 'family-photo']);
  for (const { text, lines, url } of talks) {
    expect(lines.join(' ')).toBe(text);
    expect(recordings[stem(url)].uk).toBe(text);
  }
  // The two who meet say goodbye only at the end, and the visitor who leaves says it first.
  for (const [url, who] of [['visitor', 'visitor-goodbye'], ['first-meeting', 'nina-goodbye']] as const) {
    const { lines } = talks.find(talk => talk.url.endsWith(`-${url}.mp3`))!;
    const first = lines.indexOf('До поба́чення!');
    expect(lines.slice(first).filter(line => !['До поба́чення!', 'Будь ла́ска.'].includes(line))).toEqual([]);
    expect(recordings[who].uk).toBe('До поба́чення!');
  }
});

test('a wrong greeting explains itself and gives the right line to hear', () => {
  const { container } = render(<Quiz questions={[exercises.visit[0]]} englishOnly />);
  fireEvent.click(screen.getByRole('button', { name: 'Приві́т!' }));
  const feedback = within(container.querySelector<HTMLElement>('[data-activity="quiz-feedback"]')!);
  expect(feedback.getByText(/for Andrii and her other friends/)).toBeTruthy();
  expect(feedback.getByText(/suits someone she’s never met/)).toBeTruthy();
  expect(container.querySelector('[data-say]')?.textContent).toContain('До́брий день!');
});

test('a person in a conversation cannot change voice, or speak with the voice of the partner', () => {
  const voices: Record<string, string> = {
    Boy: 'computer-Puck', Girl: 'computer-Leda', Nina: 'computer-Gacrux', Andrii: 'computer-Puck', Mariia: 'computer-Leda', Visitor: 'computer-Puck',
  };
  const spoken = tables.flatMap(({ table }) => table).filter(([who]) => who in voices);
  expect(new Set(spoken.map(([who]) => who))).toEqual(new Set(Object.keys(voices)));
  for (const [who, cell] of spoken) expect([who, recordings[key(cell)!]?.voice]).toEqual([who, voices[who]]);
  for (const { table, conversation } of tables) {
    if (!conversation) continue;
    const people = [...new Set(table.map(([who]) => voices[who]).filter(Boolean))];
    expect(recordings[stem(conversation.url)].voice).toBe(people.join(' and '));
  }
});

test('an answer that is a line of a scene cannot play only a part, or play it in the voice of another person', () => {
  const heard = (questions: { sounds: { url: string; text: string }[] }[]) => questions.map(({ sounds: [{ url, text }] }) =>
    [text, recordings[stem(url)].voice.replace('computer-', '')]);
  expect(heard(exercises.part)).toEqual([
    ['До́брий день!', 'Gacrux'], ['Повторі́ть, будь ла́ска.', 'Gacrux'], ['Мене́ зва́ти Ні́на.', 'Gacrux'], ['А хто це?', 'Gacrux'], ['Ду́же дя́кую!', 'Gacrux'],
  ]);
  expect(heard(exercises.visit)).toEqual([
    ['До́брий день!', 'Leda'], ['Мене́ зва́ти Марі́я.', 'Leda'], ['Ду́же дя́кую!', 'Leda'], ['Будь ла́ска.', 'Leda'], ['До поба́чення!', 'Leda'],
  ]);
  expect(exercises.slips[3].sounds[0].text).toBe('мої́ дру́зі');
});
