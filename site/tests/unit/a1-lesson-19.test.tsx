import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import FillIn from '@site/src/components/FillIn';
import { QuizQuestion } from '@site/src/components/Quiz';
import { exercises, lesson } from '@site/src/data/a1/lessons/lesson-19/lesson';

const play = vi.hoisted(() => vi.fn((_clip: { url: string }) => ({ ok: true, token: 1 })));
vi.mock('@site/src/lib/audio/clip-playback', async original => ({
  ...(await original<object>()),
  getPageClipPlayer: () => ({ play, stop() {}, stopToken() {}, pause() {}, subscribe: () => () => {} }),
}));
afterEach(cleanup);

test('a change of listener cannot give away the notebook answer or mark the wrong address as correct', () => {
  const notebook = exercises[3];
  if (notebook.kind !== 'quiz') throw new Error('Missing notebook quiz');
  const expected = ['твій', 'ваш', 'ваш', 'твій'];
  expect(notebook.questions).toHaveLength(expected.length);
  notebook.questions.forEach((question, i) => {
    const { options, optionWhy, sounds } = question;
    for (const option of options) {
      play.mockClear();
      const { container, unmount } = render(<QuizQuestion {...question}
        options={options.map(o => o.text)} correctIndex={options.findIndex(o => o.correct)} />);
      expect(play).not.toHaveBeenCalled();
      expect(container.querySelector('[data-activity="listening-host"]')).toBeNull();
      const bank = within(container.querySelector<HTMLElement>('[data-activity="quiz-options"]')!);
      fireEvent.click(bank.getByRole('button', { name: option.text }));
      const feedback = container.querySelector('[data-activity="quiz-feedback"]');
      expect(feedback).toHaveAttribute('data-correct', String(option.text === expected[i]));
      expect(feedback).toHaveTextContent(optionWhy[options.indexOf(option)]);
      expect(sounds[0].text).toBe(expected[i]);
      expect(play.mock.calls[0][0].url).toBe(sounds[0].url);
      unmount();
    }
  });
});

test('each noun accepts only its matching form of their and plays the whole corrected phrase after a choice', () => {
  const gaps = exercises[2];
  if (gaps.kind !== 'fill-in') throw new Error('Missing caption exercise');
  const phrases = ['ї́хній син', 'ї́хня до́нька', 'ї́хнє фо́то', 'ї́хні ді́ти'];
  expect(gaps.items.map(item => item.sound.text).sort()).toEqual([...phrases].sort());
  for (const item of gaps.items) {
    for (const choice of item.options) {
      play.mockClear();
      const { container, unmount } = render(<FillIn englishOnly items={[item]} />);
      expect(play).not.toHaveBeenCalled();
      fireEvent.click(screen.getByRole('button', { name: choice }));
      const correct = phrases.includes(item.sentence.replace('___', choice));
      const feedback = container.querySelector('[data-activity="fillin-feedback"]');
      expect(feedback).toHaveAttribute('data-correct', String(correct));
      expect(feedback).toHaveTextContent(item.optionWhy[item.options.indexOf(choice)]);
      expect(play.mock.calls.map(([clip]) => clip.url)).toEqual([item.sound.url]);
      unmount();
    }
  }
});

test('the listening quiz cannot substitute the wrong voice prompt, meaning or replay', () => {
  const hearing = exercises[1];
  if (hearing.kind !== 'quiz') throw new Error('Missing listening quiz');
  const answers = hearing.questions.map(question => {
    if (!('host' in question)) throw new Error('No prompt before answering');
    const [answer] = question.sounds;
    expect(question.host.url).toBe(answer.url);
    const right = question.options.filter(o => o.correct).map(o => o.text);
    expect(right).toEqual([{ його́: 'his', її́: 'her', ї́хній: 'their' }[answer.text as 'його́' | 'її́' | 'ї́хній']]);
    return right[0];
  });
  expect(answers.sort()).toEqual(['her', 'her', 'his', 'his', 'their', 'their']);
});

test('the rehearsal cannot omit a turn or switch speaker, translation or sound from the album exchange', () => {
  const dialogue = exercises[5];
  if (dialogue.kind !== 'talk') throw new Error('Missing rehearsal');
  const passage = lesson.parts.find(part => part.id === 'main-text')!.blocks.find(block => 'table' in block);
  expect(dialogue.exchanges).toHaveLength(6);
  expect(passage?.table.map(([speaker, key, translationEn]) => {
    const { text, url } = lesson.sounds[key.slice(1, -1)];
    return { speaker, text, translationEn, audioUrl: url };
  })).toEqual(dialogue.exchanges);
});
