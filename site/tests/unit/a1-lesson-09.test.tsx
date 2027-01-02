import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import Quiz from '@site/src/components/Quiz';
import { exercises, lesson, recordings } from '@site/src/data/a1/lessons/lesson-09/lesson';
import { pointing, postcard, prints, street, wall } from '@site/src/data/a1/lessons/lesson-09/pictures';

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
  const things = [...pointing.alt.matchAll(/\b([A-D])(?: is)? ([^,.]+)/g)].map(([, letter, what]) => [`Picture ${letter}. ___ це?`, /man$/.test(what) ? 'Хто' : 'Що']);
  expect(things).toHaveLength(4);
  expect(exercises.pointed.map(question => [question.question, right(question)[0]])).toEqual(things);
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

test('the boy’s cat cannot hang under another number than on the long wall, and no picture can give away the soup', () => {
  const number = (alt: string) => (/print (\d) with the same cat/.exec(alt) ?? /(\d) a ginger animal/.exec(alt))![1];
  expect(number(postcard.alt)).toBe(number(wall.alt));
  expect(postcard.svg).toContain(`>${number(wall.alt)}</text>`);
  expect(prints.swirl.alt).not.toMatch(/soup|beetroot|borshch|bowl/i);
  const blocks = lesson.parts.find(part => part.id === 'wall')!.blocks;
  const at = (picture: { src: string }) => blocks.findIndex(block => 'pictures' in block && block.pictures.some(({ src }) => src === picture.src));
  const answer = blocks.findIndex(block => 'table' in block && block.table.some(([, cell]) => cell === '{bowl-nina-borshch}'));
  expect([at(prints.swirl) < answer, answer < at(prints.soup)]).toEqual([true, true]);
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
  expect(nina.map(line => recordings[line].uk)).toEqual([
    'До́брий день! Мене́ зва́ти Ні́на.', 'Повторі́ть, будь ла́ска.', 'Ду́же приє́мно!', 'Це Ки́їв?', 'А хто це?', 'Будь ла́ска.',
  ]);
  const said = nina.map(line => recordings[line].uk).join(' ');
  for (const question of exercises.part.slice(0, 4)) expect(said).toContain(right(question)[0].replace(' …', ''));
  // The last question is about Mariia’s thanks, which Nina answers.
  expect(right(exercises.part[4])).toEqual([recordings['loose-card-mariia-thanks'].uk]);
});

test('“Play the conversation” cannot leave out a line, add one or play the lines in another order', () => {
  // The button stands below the lines, and one recording may span two tables.
  const talks: { url: string; text: string; lines: string[] }[] = [];
  let lines: string[] = [];
  for (const { table, conversation } of tables) {
    lines.push(...table.flatMap(([, cell]) => key(cell) ? [recordings[key(cell)!].uk] : []));
    if (!conversation) continue;
    talks.push({ ...conversation, lines });
    lines = [];
  }
  expect(lines).toEqual([]);
  expect(lesson.linesFirst).toBe(true);
  expect(talks.map(({ url }) => stem(url).replace('conversation-lesson-09-', ''))).toEqual(
    ['cat', 'bowl', 'girl', 'desk', 'delivery', 'loose-card', 'guest-book']);
  for (const { text, lines, url } of talks) {
    expect(lines.join(' ')).toBe(text);
    expect(recordings[stem(url)].uk).toBe(text);
  }
  // Whoever leaves says goodbye last but one, and nobody says it in the middle.
  for (const { lines } of talks) {
    const first = lines.findIndex(line => line.includes('До поба́чення!'));
    if (first >= 0) expect(lines.slice(first)).toEqual([lines[first], 'До поба́чення!']);
  }
});

test('no line before the repetition can tell the learner the name that a noise covers', () => {
  for (const [name, noise] of [['loose-card', 'Марі́я'], ['guest-book', 'Ні́на']]) {
    const said = tables.flatMap(({ table }) => table.map(([, cell]) => key(cell)!)).filter(line => line?.startsWith(name)).map(line => recordings[line].uk);
    const again = said.indexOf('Повторі́ть, будь ла́ска.');
    expect(again).toBeGreaterThan(0);
    expect(said.slice(0, again).join(' ')).not.toContain(noise);
    expect(said[again + 1]).toContain(noise);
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
    Boy: 'computer-Sulafat', Girl: 'computer-Leda', Nina: 'computer-Gacrux', Andrii: 'computer-Puck', Mariia: 'computer-Achernar', Visitor: 'computer-Puck',
  };
  const spoken = tables.flatMap(({ table }) => table).filter(([who]) => who in voices);
  expect(new Set(spoken.map(([who]) => who))).toEqual(new Set(Object.keys(voices)));
  for (const [who, cell] of spoken) expect([who, recordings[key(cell)!]?.voice]).toEqual([who, voices[who]]);
  let people = new Set<string>();
  for (const { table, conversation } of tables) {
    for (const [who] of table) if (voices[who]) people.add(voices[who]);
    if (!conversation) continue;
    expect(recordings[stem(conversation.url)].voice).toBe([...people].join(' and '));
    people = new Set();
  }
  // In exercise 5 the boy asks both questions himself.
  expect(exercises.pointed.map(question => recordings[stem(question.sounds[0].url)].voice)).toEqual(Array(4).fill(voices.Boy));
});

test('an answer that is a line of a scene cannot play only a part, or play it in the voice of another person', () => {
  const heard = (questions: { sounds: { url: string; text: string }[] }[]) => questions.map(({ sounds: [{ url, text }] }) =>
    [text, recordings[stem(url)].voice.replace('computer-', '')]);
  // Two whole lines would give away the answer to a later question, so Anna Ohoiko says the phrase that is asked for.
  expect(heard(exercises.part)).toEqual([
    ['До́брий день!', 'anna'], ['Повторі́ть, будь ла́ска.', 'Gacrux'], ['До́брий день! Мене́ зва́ти Ні́на.', 'Gacrux'], ['А хто це?', 'Gacrux'], ['Ду́же дя́кую!', 'Achernar'],
  ]);
  expect(heard(exercises.visit)).toEqual([
    ['До́брий день!', 'Achernar'], ['Мене́ зва́ти Марі́я.', 'Achernar'], ['Ду́же дя́кую!', 'Achernar'], ['Будь ла́ска!', 'anna'], ['До поба́чення!', 'Achernar'],
  ]);
  for (const questions of [exercises.visit, exercises.part]) questions.forEach((question, i) => {
    for (const later of questions.slice(i + 1)) expect(question.sounds[0].text).not.toContain(right(later)[0].replace(' …', ''));
  });
  expect(exercises.slips[3].sounds[0].text).toBe('мої́ дру́зі');
});
