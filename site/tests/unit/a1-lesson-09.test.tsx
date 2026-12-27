import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import Quiz from '@site/src/components/Quiz';
import { exercises, lesson, recordings } from '@site/src/data/a1/lessons/lesson-09/lesson';
import { pointing, street, wall } from '@site/src/data/a1/lessons/lesson-09/pictures';

afterEach(cleanup);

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

test('a word without a recording cannot get a button, and only the door signs and “capital city” have none', () => {
  const silent = ['ви́хід', 'відчи́нено', 'зачи́нено', 'столи́ця'];
  const played = Object.values(recordings).map(({ uk }) => uk.toLowerCase());
  for (const word of silent) expect(played.filter(text => text.includes(word))).toEqual([]);
  const said = new Set(played.flatMap(text => text.match(/[а-яіїєґ][а-яіїєґ’́]*/g) ?? []));
  const options = [...exercises.visit, ...exercises.part, ...exercises.interruption, ...exercises.slips, ...exercises.sample].flatMap(question => question.options);
  for (const { text } of options) for (const word of text.toLowerCase().match(/[а-яіїєґ][а-яіїєґ’́]*/g) ?? []) expect([...said, ...silent]).toContain(word);
});

test('the check after Nina’s part cannot ask for a line that the conversation does not have', () => {
  const rows = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block => 'table' in block ? block.table : []);
  const lines = rows.map(([who, text]) => [who, text.replace(/\{([^}]+)\}/g, (_, key: string) => lesson.sounds[key].text).replaceAll('**', '')]);
  const nina = lines.filter(([who]) => who === 'Nina').map(([, text]) => text);
  expect(nina).toHaveLength(5);
  exercises.part.forEach((question, i) => expect(nina[i]).toContain(right(question)[0].replace(' …', '')));
  expect(lines.map(([, text]) => text).join(' ')).toBe('До́брий день! До́брий день! Мене́ зва́ти Марі́я. Повторі́ть, будь ла́ска. Мене́ зва́ти Марі́я. Мене́ зва́ти Ні́на. Це Ки́їв? Так. Я живу́ в Ки́єві. А хто це? Це мої́ дру́зі. Ду́же дя́кую! Будь ла́ска. До поба́чення!');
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
    Boy: 'computer-Puck', Girl: 'computer-Leda', Nina: 'computer-Zephyr', Andrii: 'computer-Puck', Mariia: 'computer-Leda',
  };
  const rows = lesson.parts.flatMap(part => part.blocks).flatMap(block => 'table' in block ? block.table : []).filter(([who]) => who in voices);
  expect(rows).toHaveLength(20);
  for (const [who, line] of rows) {
    const keys = [...line.matchAll(/\{([^}]+)\}/g)].map(match => match[1] as keyof typeof recordings);
    // Two lines stand in print until there is a good recording; voices.tsv gives the reasons.
    expect(['', '**Приві́т! Як спра́ви?**', '**Це Ки́їв?**']).toContain(line.replace(/\{[^}]+\}/g, '').trim());
    for (const key of keys) expect(recordings[key].voice).toBe(voices[who]);
  }
});

test('an answer that is a line of a scene cannot play only a part, or play it in the voice of another person', () => {
  const heard = (questions: { sounds: { url: string; text: string }[] }[]) => questions.map(({ sounds: [{ url, text }] }) =>
    [text, recordings[url.split('/').at(-1)!.replace('.mp3', '') as keyof typeof recordings].voice.replace('computer-', '')]);
  expect(heard(exercises.part)).toEqual([
    ['До́брий день!', 'Zephyr'], ['Повторі́ть, будь ла́ска.', 'Zephyr'], ['Мене́ зва́ти Ні́на.', 'Zephyr'], ['А хто це?', 'Zephyr'], ['Ду́же дя́кую!', 'Zephyr'],
  ]);
  expect(heard(exercises.visit)).toEqual([
    ['До́брий день!', 'Leda'], ['Мене́ зва́ти Марі́я.', 'Leda'], ['Ду́же дя́кую!', 'Leda'], ['Будь ла́ска.', 'Leda'], ['До поба́чення!', 'Leda'],
  ]);
  expect(exercises.slips[3].sounds[0].text).toBe('мої́ дру́зі');
});
