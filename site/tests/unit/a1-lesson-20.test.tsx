import { cleanup, fireEvent, render, within } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import { exercises, lesson, recordings } from '@site/src/data/a1/lessons/lesson-20/lesson';

const play = vi.hoisted(() => vi.fn((_clip: { url: string }) => ({ ok: true, token: 1 })));
vi.mock('@site/src/lib/audio/clip-playback', async original => ({
  ...(await original<object>()),
  getPageClipPlayer: () => ({ play, stop() {}, stopToken() {}, pause() {}, subscribe: () => () => {} }),
}));
afterEach(cleanup);

const quiz = (name: string) => {
  const task = exercises.find(exercise => exercise.name === name);
  if (task?.kind !== 'quiz') throw new Error(`Missing quiz ${name}`);
  return task.questions;
};
const right = (question: { options: { text: string; correct: boolean }[] }) =>
  question.options.filter(option => option.correct).map(option => option.text);
const blocks = lesson.parts.flatMap(part => part.blocks);

test('a key that contradicts the mark on the card beside the questions is caught', () => {
  const at = blocks.findIndex(block => 'exercise' in block && block.exercise.name === 'Answer from the card');
  const above = blocks[at - 1];
  if (!('pictures' in above)) throw new Error('The card must stand directly above its questions');
  // The words of the picture are what a learner who cannot see it hears.
  const marks: Record<string, string> = Object.fromEntries(
    [...above.pictures[0].alt.matchAll(/(\w+), (yes|no)\./g)].map(([, what, mark]) => [what.toLowerCase(), mark]));
  const things = { 'сестра́': 'sister', 'брат': 'brother', 'кіт': 'cat', 'фо́то': 'photo' };
  const asked = quiz('Answer from the card').map(question => {
    const thing = Object.entries(things).find(([uk]) => question.question.includes(uk))![1];
    expect(right(question)).toEqual([marks[thing] === 'yes' ? 'Так, є.' : 'Ні, нема́є.']);
    expect(question.sounds[0].text).toBe(right(question)[0]);
    return thing;
  });
  expect(asked.sort()).toEqual(Object.keys(marks).sort());
});

test('swapping me and you in a question or a reply is marked wrong', () => {
  for (const question of quiz('Me or you?')) {
    const fits = question.question.endsWith('?') ? 'те́бе' : 'ме́не';
    expect(right(question)).toEqual([fits]);
    expect(question.sounds[0].text).toBe(question.question.replace('___', fits));
  }
});

test('older and younger cannot change places between the recording and the brother it names', () => {
  const brothers = { 'ста́рший': 'Andrii', 'моло́дший': 'Marko' };
  const heard = quiz('Andrii or Marko?').map(question => {
    if (!('host' in question)) throw new Error('Nothing to hear before the answer');
    expect(question.host.url).toBe(question.sounds[0].url);
    const word = question.sounds[0].text as keyof typeof brothers;
    expect(right(question)).toHaveLength(1);
    expect(right(question)[0].startsWith(brothers[word])).toBe(true);
    return word;
  });
  expect(heard.filter(word => word === 'ста́рший')).toHaveLength(2);
  expect(heard).toHaveLength(4);
});

test('a number with two digits exchanged is not accepted, and a short pile is not called a lot', () => {
  const digits = { 'чоти́ри': 4, 'сім': 7, "п'ять": 5, "де́в'ять": 9 };
  const instruction = exercises.find(exercise => exercise.name === 'Two last checks')!.instruction!;
  const note = /\d{4}/.exec(instruction)![0];
  const questions = quiz('Two last checks');
  for (const question of questions.slice(0, 2)) {
    if (!('image' in question)) throw new Error('No pile to see');
    const prints = / one loose print /.test(question.image.alt) ? 1 : 9;
    expect(right(question)).toEqual([prints < 4 ? 'ма́ло' : 'бага́то']);
  }
  const same = questions.slice(2).map(question => {
    const read = question.sounds[0].text.split(', ').map(word => digits[word as keyof typeof digits]).join('');
    expect(right(question)[0].startsWith('Yes')).toBe(read === note);
    return read === note;
  });
  expect(same.sort()).toEqual([false, true]);
});

test('a play button cannot give the answer away before the learner has chosen', () => {
  for (const question of exercises.flatMap(exercise => exercise.kind === 'quiz' ? exercise.questions : [])) {
    for (const option of question.options) {
      play.mockClear();
      const { container, unmount } = render(<QuizQuestion {...question}
        options={question.options.map(({ text }) => text)} correctIndex={question.options.findIndex(({ correct }) => correct)} />);
      expect(play).not.toHaveBeenCalled();
      const shown = container.textContent!;
      if ('host' in question) expect(shown).not.toContain(question.sounds[0].text);
      else expect(container.querySelector('[data-say]')).toBeNull();
      const bank = within(container.querySelector<HTMLElement>('[data-activity="quiz-options"]')!);
      fireEvent.click(bank.getByRole('button', { name: option.text }));
      const feedback = container.querySelector('[data-activity="quiz-feedback"]');
      expect(feedback).toHaveAttribute('data-correct', String(option.correct));
      expect(feedback).toHaveTextContent(question.optionWhy[question.options.indexOf(option)]);
      expect(play.mock.calls.map(([clip]) => clip.url)).toEqual([question.sounds[0].url]);
      unmount();
    }
  }
});

test('nobody in the conversation changes the voice, and the two friends never share one', () => {
  const talk = exercises.find(exercise => exercise.kind === 'talk');
  if (talk?.kind !== 'talk') throw new Error('Missing rehearsal');
  const voiceOf = (url: string) => recordings[/([^/]+)\.mp3$/.exec(url)![1] as keyof typeof recordings].voice;
  const voices = new Map<string, Set<string>>();
  for (const { speaker, audioUrl } of talk.exchanges) voices.set(speaker, (voices.get(speaker) ?? new Set()).add(voiceOf(audioUrl)));
  expect([...voices.values()].map(own => own.size)).toEqual([1, 1]);
  expect(new Set([...voices.values()].flatMap(own => [...own])).size).toBe(2);
});

test('the rehearsal cannot lose a turn or give it to the other speaker', () => {
  const talk = exercises.find(exercise => exercise.kind === 'talk');
  if (talk?.kind !== 'talk') throw new Error('Missing rehearsal');
  const table = lesson.parts.find(part => part.id === 'main-text')!.blocks.find(block => 'table' in block);
  if (!table || !('table' in table)) throw new Error('Missing conversation');
  expect(talk.exchanges.map(({ speaker, text, translationEn, audioUrl }) => [speaker, text, translationEn, audioUrl]))
    .toEqual(table.table.map(([speaker, key, english]) => {
      const said = lesson.sounds[key.slice(1, -1)];
      return [speaker, said.text, english, said.url];
    }));
});
