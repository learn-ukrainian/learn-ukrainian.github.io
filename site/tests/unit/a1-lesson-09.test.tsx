import '@testing-library/jest-dom/vitest';
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import Quiz from '@site/src/components/Quiz';
import Trial from '@site/src/data/a1/lessons/lesson-09/Trial';
import { paths, recordings as meetupRecordings } from '@site/src/data/a1/lessons/lesson-09/sounds';
import list from '@site/src/data/a1/lessons/lesson-09/words-9.json';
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

test('the meetup accepts each keyed choice after a wrong attempt and holds back the matched photos until all three answers are settled', () => {
  const { container } = render(<Trial files={paths} />);
  const answers = [
    'Фо́то Б.', 'Оде́са.', 'Рома́н.', 'В', 'А', 'Г', 'Б',
    'Вели́кий магази́н.', 'Мале́нький рестора́н.', 'Жі́нка і чолові́к. Шко́ла.', 'Мак', 'ґу́дзик', 'кіно́.',
    'До́бре! Дя́кую!', 'Я тут!', 'До́брий день! Як вас зва́ти?', 'Приві́т! Як тебе́ зва́ти?',
    'Та́то тут.', 'Ма́ма тут?', 'Та́то тут?', 'Ма́ма тут.',
    'Хто це?', 'Що це?', 'Де хліб?', 'Це сік?', 'Де він?',
    'Вхід тут.', 'Ви́хід там.', 'Туале́т там.', 'Так, відчи́нено.', 'Так, зачи́нено.', 'No smoking.',
    'До поба́чення!', 'Добра́ніч!', 'Приві́т! Ду́же до́бре!',
  ];
  const questions = container.querySelectorAll<HTMLElement>('fieldset:not(.stress)');
  expect(questions).toHaveLength(answers.length);
  const caption = () => container.querySelector('#cities [aria-label^="Play Я Рома́н."]');
  questions.forEach((question, i) => {
    const choices = () => Array.from(question.querySelectorAll<HTMLButtonElement>('.choice'));
    const key = choices().findIndex(button => button.textContent === answers[i]);
    expect(key, answers[i]).toBeGreaterThanOrEqual(0);
    if (i < 3) expect(caption()).toBeNull();
    fireEvent.click(choices()[(key + 1) % choices().length]);
    expect(within(question).getByRole('status')).toHaveTextContent('Try again');
    if (i === 2) expect(caption()).toBeNull();
    fireEvent.click(choices()[key]);
    expect(within(question).getByRole('status')).toHaveTextContent('Correct');
    if (i === 2) expect(caption()).toBeEnabled();
    fireEvent.click(choices()[(key + 1) % choices().length]);
    expect(choices()[key]).toHaveAttribute('aria-pressed', 'true');
  });
});

test('each stress caption hides its accent until a vowel is tried and accepts the right vowel on a retry', () => {
  const { container } = render(<Trial files={paths} />);
  const quiz = container.querySelector<HTMLElement>('.stress')!;
  const keys = ['Кіно́ — о, 2.', 'Чолові́к — і, 3.', 'Мале́нький — е, 2.', 'Телефо́н — о, 3.', 'Столи́ця — и, 2.'];
  keys.forEach((key, index) => {
    expect(quiz.querySelector('mark')).not.toHaveTextContent('\u0301');
    expect(within(quiz).queryByRole('status')).toBeNull();
    fireEvent.click(quiz.querySelector('mark button')!);
    expect(within(quiz).getByRole('status')).toHaveTextContent('Try again');
    expect(within(quiz).getByRole('status')).not.toHaveTextContent(key);
    fireEvent.click(within(quiz).getByRole('button', { name: key.split(' — ')[1].slice(0, -1) }));
    expect(within(quiz).getByRole('status')).toHaveTextContent('Correct');
    fireEvent.click(quiz.querySelector('mark button')!);
    expect(within(quiz).getByRole('status')).toHaveTextContent('Correct');
    expect(within(quiz).getByRole('status')).toHaveTextContent(key);
    if (index < keys.length - 1) fireEvent.click(within(quiz).getByRole('button', { name: /Next/ }));
  });
});

test('the two visitors stay anonymous until their own model opens, with a learner pause before either greeting', () => {
  const { container } = render(<Trial files={paths} sources={paths} />);
  const desk = container.querySelector<HTMLElement>('#desk')!;
  const models = within(desk).getAllByRole('button', { name: /Show a sample/ });
  const prompts = desk.querySelectorAll('.prompts');
  expect(prompts).toHaveLength(2);
  prompts.forEach(group => {
    expect(group.querySelector('.pause[data-ready=true]')).toBeInTheDocument();
    expect(group.querySelector('.face[data-say]')).toBeNull();
  });
  expect(desk).not.toHaveTextContent(/Андрі́й|Марі́я/);
  fireEvent.click(models[0]);
  expect(desk).toHaveTextContent('Андрі́й');
  expect(desk).not.toHaveTextContent('Марі́я');
  fireEvent.click(models[1]);
  expect(desk).toHaveTextContent('Марі́я');
});

test('the word list plays each assigned line, leaves silent entries alone and keeps narrator labels out of the controls', () => {
  const { container } = render(<Trial files={paths} sources={paths} />);
  const intro = container.querySelector<HTMLElement>('#welcome')!;
  expect(within(intro).getAllByText('Narrator')).toHaveLength(4);
  expect(intro).not.toHaveTextContent(/Ди́?ктор/);
  const words = list.groups.flatMap(group => group.items);
  const entries = container.querySelectorAll('#words li');
  expect(entries).toHaveLength(words.length);
  entries.forEach((entry, i) => {
    const button = entry.querySelector('button');
    if (!words[i].line) expect(button).toBeNull();
    else {
      expect(button).toBeEnabled();
      const clip = meetupRecordings.find(recording => paths[recording.id] === button?.getAttribute('data-say'));
      expect(clip?.uk).toBe(words[i].line);
    }
  });
});

test('covering the signs leaves the desk questions and dictation accessible', () => {
  const { container } = render(<Trial files={paths} />);
  const directions = within(container.querySelector<HTMLElement>('#directions')!);
  const [cover] = directions.getAllByRole('button', { name: 'Hide words' });
  fireEvent.click(cover);
  expect(directions.queryByRole('table')).toBeNull();
  expect(directions.getAllByRole('group')).toHaveLength(6);
  expect(directions.getAllByRole('button', { name: 'Narrator. Play the prompt' })).toHaveLength(4);
  fireEvent.click(directions.getByRole('button', { name: 'Show words' }));
  expect(directions.getByRole('table')).toBeVisible();
});

test('isolated readings use human recordings without changing the voices in the scene', () => {
  const { container } = render(<Trial files={paths} sources={paths} />);
  const audio = (selector: string) => container.querySelector(selector)?.getAttribute('data-say');
  expect(audio('#welcome h2 button')).toBe('/audio/a1/lesson-01/dobryi-den.mp3');
  expect(audio('#welcome .dialogue .face')).toBe('/audio/a1/lesson-09/welcome-1.mp3');
  expect(audio('#welcome .cue [aria-label="Повторі́ть."]')).toBe('/audio/a1/lesson-01/povtorit.mp3');
  expect(audio('#words li button')).toBe('/audio/a1/lesson-01/dobryi-den.mp3');
  expect(audio('#words li:nth-child(6) button')).toBe('/audio/a1/lesson-02/diakuiu.mp3');
});

test('one play introduces the friend in two takes, with a half-second pause after Roman replies', () => {
  const started: string[] = [];
  let ended: (() => void) | undefined;
  class Take {
    constructor(public src: string) {}
    onended?: () => void;
    play = async () => { started.push(this.src); ended = this.onended; };
    pause() {}
    removeAttribute() {}
    load() {}
  }
  vi.stubGlobal('Audio', Take);
  vi.useFakeTimers();
  try {
    const { container } = render(<Trial files={paths} sources={paths} />);
    const scene = container.querySelectorAll<HTMLElement>('#friends .dialogue')[0];
    const play = within(scene).getByRole('button', { name: /Play the conversation/ });
    expect(scene.querySelectorAll('.turn')).toHaveLength(8);
    fireEvent.click(play);
    const first = '/audio/a1/lesson-09/conversation-lesson-09-friend-a.mp3';
    const second = '/audio/a1/lesson-09/conversation-lesson-09-friend-b.mp3';
    expect(started).toEqual([first]);
    act(() => { ended?.(); vi.advanceTimersByTime(499); });
    expect(started).toEqual([first]);
    act(() => { vi.advanceTimersByTime(1); });
    expect(started).toEqual([first, second]);
    act(() => { ended?.(); });
    expect(play).toHaveAttribute('aria-pressed', 'false');
  } finally {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  }
});
