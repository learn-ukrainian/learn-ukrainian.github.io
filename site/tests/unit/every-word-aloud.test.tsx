import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import Anagram from '@site/src/components/Anagram';
import CountSyllables from '@site/src/components/CountSyllables';
import FillIn from '@site/src/components/FillIn';
import GroupSort from '@site/src/components/GroupSort';
import ImageToLetter from '@site/src/components/ImageToLetter';
import MatchUpAloud from '@site/src/components/MatchUpAloud';
import Order from '@site/src/components/Order';
import Quiz from '@site/src/components/Quiz';
import WatchAndRepeat from '@site/src/components/WatchAndRepeat';
import TrueFalseAloud from '@site/src/trail-post/lesson/TrueFalseAloud';
import { playSound } from '@site/src/components/playSound';

vi.mock('@site/src/components/playSound', () => ({ playSound: vi.fn() }));

const aloud = ['сік', 'сир', 'суп', 'Це сік?'].map((text) => ({ text, url: `/${text}.mp3` }));
/** The recordings that the learner can start now, by their addresses. */
const buttons = (box: ParentNode = document) => [...box.querySelectorAll<HTMLElement>('button[data-say]')].map((button) => button.dataset.say);
const played = () => vi.mocked(playSound).mock.calls.map(([url]) => url).filter(Boolean);
const quiz = (question: object) => ({ question: 'What is it?', options: ['сік', 'сир', 'кіт'].map((text, index) => ({ text, correct: !index })), ...question });

beforeEach(() => { document.documentElement.dataset.chromeLocale = 'en'; vi.mocked(playSound).mockClear(); });
afterEach(cleanup);

describe('a choice of an answer', () => {
  const kinds = {
    'a quiz': <Quiz englishOnly aloud={aloud} questions={[quiz({})]} />,
    'a quiz by ear': <Quiz englishOnly aloud={aloud} questions={[quiz({ question: 'Which word do you hear?', host: { kind: 'audio', url: '/audio/x.mp3' } })]} />,
    'a sentence with a gap': <FillIn englishOnly aloud={aloud} items={[{ sentence: 'Це ___.', answer: 'сік', options: ['сік', 'сир', 'кіт'], mode: 'form-choice' }]} />,
    'a picture': <ImageToLetter isUkrainian={false} aloud={aloud} items={[{ emoji: '🧃', answer: 'сік', distractors: ['сир', 'кіт'] }]} />,
  };
  test.each(Object.entries(kinds))('defect class: in %s a choice can be heard before the answer, or some not after it', (name, exercise) => {
    render(exercise);
    expect(buttons()).toEqual([]);
    // Under a picture the learner tries again until the answer is right.
    fireEvent.click(screen.getByRole('button', { name: name === 'a picture' ? 'сік' : 'сир' }));
    const choices = Object.fromEntries([...document.querySelectorAll('[data-aloud-choice]')].map((choice) => [choice.textContent, buttons(choice)]));
    expect(choices).toEqual({ сік: ['/сік.mp3'], сир: ['/сир.mp3'], кіт: [] });
  });

  test('defect class: the button is inside the choice, so that hearing a word chooses it', () => {
    render(<GroupSort englishOnly aloud={aloud} groups={{ drinks: ['сік'], food: ['сир'] }} />);
    for (const [word, group] of [['сік', 'drinks'], ['сир', 'food']]) {
      fireEvent.click(screen.getByRole('button', { name: word }));
      fireEvent.click(screen.getByRole('button', { name: `Move to group "${group}"` }));
    }
    expect(buttons()).toEqual([]);
    fireEvent.click(screen.getByRole('button', { name: 'Check Answers' }));
    expect(buttons()).toEqual(['/сік.mp3', '/сир.mp3']);
    expect(document.querySelectorAll('button button')).toHaveLength(0);
  });

  test('defect class: only the choices with a recording get room, and the room tells the answer', () => {
    render(kinds['a quiz']);
    expect(document.querySelectorAll('[data-aloud-room]')).toHaveLength(3);
  });

  test.each([
    ['no tile plays by itself', undefined, 3],
    ['one tile plays by itself', { кіт: '/own.mp3' }, 3],
    ['every tile plays by itself', { сік: '/1.mp3', борщ: '/2.mp3', кіт: '/3.mp3' }, 0],
  ])('defect class: where %s, a sorted tile shows by its room that it has a recording', (_, sounds, rooms) => {
    render(<GroupSort englishOnly aloud={aloud} sounds={sounds} groups={{ drinks: ['сік'], other: ['борщ', 'кіт'] }} />);
    for (const word of ['сік', 'борщ', 'кіт']) {
      fireEvent.click(screen.getByRole('button', { name: word }));
      fireEvent.click(screen.getByRole('button', { name: 'Move to group "other"' }));
    }
    expect(document.querySelectorAll('[data-aloud-room]')).toHaveLength(rooms);
    expect(buttons()).toEqual([]);
  });
});

describe('the other texts of an exercise', () => {
  test.each(['form-choice', undefined] as const)('defect class: bold print cuts a word out of a sentence with a gap (mode %s)', (mode) => {
    const sentences = ['Це **сік** ___.', '**Сир** і ___ **суп**', '**Суп.** Це ___. **Сир.**'];
    render(<FillIn englishOnly aloud={[...aloud, { text: 'це', url: '/це.mp3' }]} items={sentences.map((sentence) => ({ sentence, answer: 'а', options: ['а', 'о'], mode }))} />);
    expect(buttons()).toEqual(['/суп.mp3', '/сир.mp3']);
  });

  test('defect class: a question or an instruction plays one of its answers before the learner has answered', () => {
    render(<Quiz englishOnly aloud={aloud} instruction="Find сік. A word: суп." questions={[quiz({ question: 'Is сік the same as суп?' })]} />);
    expect(buttons()).toEqual(['/суп.mp3', '/суп.mp3']);
    fireEvent.click(screen.getByRole('button', { name: 'сік' }));
    expect(buttons(document.querySelector('[class*="questionText"]')!)).toEqual(['/сік.mp3', '/суп.mp3']);
  });

  test('defect class: a question about the sound of a word plays that word first', () => {
    render(<Quiz englishOnly aloud={aloud} questions={[quiz({ question: 'How many syllables are in суп?', options: [{ text: 'one', correct: true }, { text: 'two', correct: false }] })]} />);
    expect(buttons()).toEqual([]);
    expect(screen.getByText('суп')).toBeVisible();
  });

  test('defect class: a recording plays by itself that did not play before, or one that did play is lost', () => {
    const question = quiz({ explanation: 'It is сік.', sounds: [aloud[0]] });
    for (const words of [undefined, aloud]) {
      vi.mocked(playSound).mockClear();
      render(<Quiz englishOnly aloud={words} questions={[question]} />);
      fireEvent.click(screen.getByRole('button', { name: 'сік' }));
      expect(played()).toEqual(['/сік.mp3']);
      expect(buttons(document.querySelector('[data-activity="quiz-feedback"]')!)).toEqual(['/сік.mp3']);
      cleanup();
    }
  });

  test('defect class: the explanation, the name of a group or the word beside a video stays silent', () => {
    render(<WatchAndRepeat onClickOnly isUkrainian={false} aloud={aloud} items={[{ video: 'https://youtu.be/abcdefghijk', letter: 'С', word: 'сік', note: 'Like сир.' }]} />);
    expect(buttons()).toEqual(['/сік.mp3', '/сир.mp3']);
    cleanup();
    render(<GroupSort englishOnly aloud={aloud} groups={{ 'Це сік?': ['а'], 'Це сік.': ['б'] }} />);
    expect(buttons()).toEqual(['/Це сік?.mp3']);
    cleanup();
    render(<CountSyllables isUkrainian={false} aloud={aloud} items={[{ word: 'суп', correct: 1, explanation: 'Like сир.' }]} />);
    fireEvent.click(screen.getByRole('button', { name: '1' }));
    expect(buttons()).toEqual(['/сир.mp3']);
  });

  test('defect class: the line that names the right answer after a mistake stays silent, or its recording has two buttons', () => {
    render(<FillIn englishOnly aloud={aloud} items={[{ sentence: 'Це ___.', answer: 'сік', options: ['сік', 'сир'], mode: 'form-choice', sound: aloud[0] }]} />);
    fireEvent.click(screen.getByRole('button', { name: 'сир' }));
    expect(buttons(document.querySelector('[data-activity="fillin-feedback"]')!)).toEqual(['/сік.mp3']);
  });

  test('defect class: a true-or-false question loses its statement, or its feedback has no sound', () => {
    render(<TrueFalseAloud isUkrainian={false} aloud={aloud} statement="Це сік?" isTrue={false} optionWhy={['It is сир.', 'Yes, сир.']} />);
    expect(buttons()).toEqual(['/Це сік?.mp3']);
    fireEvent.click(screen.getByRole('button', { name: 'False' }));
    expect(buttons()).toEqual(['/Це сік?.mp3', '/сир.mp3']);
  });

  test('defect class: a statement shows by its button that it has a recording, before the learner has answered', () => {
    const { container } = render(<TrueFalseAloud wait isUkrainian={false} aloud={aloud} statement="**Це сік?**" isTrue={false} />);
    expect(buttons()).toEqual([]);
    expect(container.querySelector('[data-waiting]')).toBeNull();
    expect(screen.getByText('Це сік?')).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'True' }));
    expect(buttons()).toEqual(['/Це сік?.mp3']);
  });

  test('defect class: a finished matching board leaves out a left tile whose recording only the lesson has', () => {
    const { container } = render(<MatchUpAloud aloud={aloud} pairs={[{ left: 'сік', right: 'juice' }, { left: 'сир', right: 'суп' }]} sounds={{ сік: '/own.mp3' }} />);
    for (const index of [0, 1]) for (const side of ['left', 'right']) {
      fireEvent.click(container.querySelector(`[data-activity="match-${side}-tile"][data-original-index="${index}"]`)!);
    }
    expect(buttons()).toEqual(['/own.mp3', '/сир.mp3', '/суп.mp3']);
  });

  test('defect class: a finished matching board cannot be heard again, or it starts anew when it is finished', () => {
    const { container } = render(<MatchUpAloud aloud={aloud} pairs={[{ left: 'сік', right: 'juice', why: 'сік means “juice”.' }, { left: 'сир', right: 'cheese' }]} sounds={{ сік: '/сік.mp3', сир: '/сир.mp3' }} />);
    const tap = (side: string, index: number) => fireEvent.click(container.querySelector(`[data-activity="match-${side}-tile"][data-original-index="${index}"]`)!);
    for (const index of [0, 1]) { tap('left', index); expect(buttons()).toEqual([]); tap('right', index); }
    expect(buttons()).toEqual(['/сік.mp3', '/сир.mp3']);
    expect(played()).toEqual(['/сік.mp3', '/сир.mp3']);
    expect(container.querySelectorAll('[data-matched="true"]')).toHaveLength(4);
  });
});

test('defect class: an exercise of a lesson without the switch looks different', () => {
  const { container } = render(<>
    <Quiz englishOnly instruction="Choose сік." questions={[quiz({ explanation: 'It is сік.' })]} />
    <Order isUkrainian={false} items={['сир', 'сік']} correct_order={[1, 0]} instruction="Put сік first." explanation="It is сік." />
    <Anagram isUkrainian={false} items={[{ scrambled: 'с і к', answer: 'сік', hint: 'Like суп.', explanation: 'It is сік.' }]} />
    <FillIn englishOnly items={[{ sentence: 'Це ___.', answer: 'сік', options: ['сік', 'сир'], mode: 'form-choice', explanation: 'It is сік.' }]} />
  </>);
  for (const choice of screen.getAllByRole('button', { name: 'сік' })) fireEvent.click(choice);
  expect(screen.getAllByText('It is сік.').length).toBeGreaterThan(1);
  expect(buttons()).toEqual([]);
  expect(container.querySelector('[data-aloud-choice], [data-aloud-room], [data-inline], [data-waiting]')).toBeNull();
});
