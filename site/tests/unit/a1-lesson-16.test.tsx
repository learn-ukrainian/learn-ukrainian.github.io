import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { expect, test } from 'vitest';
import { typingReply } from '@site/src/components/TypeWords';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-16/lesson';
import { parseProse } from '@site/src/trail-post/lesson/lesson';

const exercises = lesson.parts.flatMap(part => part.blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []));
const bare = (text: string) => text.replaceAll('́', '').toLowerCase();

test('the ordering key cannot reverse who asks for a turn and who grants it', () => {
  const dialogue = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block => 'table' in block ? block.table : []);
  const lines = dialogue.flatMap(([speaker, sentence]) =>
    parseProse(sentence, lesson.sounds).flatMap(token => token.type === 'sound' ? [{ speaker, ...token.sound }] : []));
  const order = exercises.find(exercise => exercise.kind === 'order')!;
  const ordered = order.correct_order.map(index => order.items[index]);
  const start = lines.findIndex(line => line.text === recordings.askFirst.uk);
  expect(start).toBeGreaterThan(0);
  expect(lines.slice(start, start + 4)).toEqual(ordered.map((text, index) => ({
    speaker: index % 2 ? 'Mariia' : 'Nina', text, url: order.sounds![text],
  })));
});

test('a permission request cannot be graded as asking the other speaker to repeat', () => {
  const [turns, transfer] = exercises.filter(exercise => exercise.kind === 'quiz');
  const solutions = [recordings.askFirst, recordings.repeat, recordings.repeat, recordings.askFirst,
    recordings.repeat, recordings.how, recordings.unknown];
  const questions = [...turns.questions!, ...transfer.questions!];
  expect(questions.map(q => q.options.filter(o => o.correct).map(o => o.text))).toEqual(solutions.map(line => [line.uk]));
  for (const [i, question] of questions.entries()) {
    expect(question.sounds![0].text).toBe(solutions[i].uk);
    expect(new Set(question.optionWhy).size).toBe(question.options.length);
  }
});

test('the gap key must reconstruct a complete request and replay that request, never just the missing word', () => {
  const fill = exercises.find(exercise => exercise.kind === 'fill-in')!;
  const requests = [recordings.askFirst, recordings.slowly, recordings.what, recordings.how];
  expect(fill.items.map(item => item.sentence.replace('___', item.answer))).toEqual(requests.map(line => line.uk));
  for (const [index, item] of fill.items.entries()) {
    expect(item.sound!.text).toBe(requests[index].uk);
    expect(item.options!.filter(choice => choice === item.answer)).toHaveLength(1);
    expect(item.optionWhy).toHaveLength(item.options!.length);
  }
});

test('the hidden dictation accepts keyboard input for its own clip and rejects the other word', () => {
  const task = exercises.find(exercise => exercise.kind === 'type')!;
  for (const [i, item] of task.items.entries()) {
    const heard = bare(item.sound!.text).replace(/!$/, '');
    const typed = [...heard].filter(letter => task.rows.flat().includes(letter)).join('');
    expect(typingReply(typed, item.answers)).toBe('');
    expect(typingReply(typed, task.items[1 - i].answers)).not.toBe('');
  }
});

test('matching tiles never play another label or offer a missing recording for the printed book', () => {
  const labels = new Map(Object.values(lesson.sounds).map(sound => [sound.url, sound.text]));
  for (const task of exercises.filter(exercise => exercise.kind === 'match')) {
    for (const pair of task.pairs) {
      const url = task.sounds[pair.left];
      if (bare(pair.left) === 'книжка') {
        expect(url).toBeUndefined();
      } else {
        expect(labels.get(url)).toBe(pair.left);
        expect(existsSync(resolve(__dirname, '../../public', url.slice(1)))).toBe(true);
      }
    }
  }
});

test('the pencil used to ask for a word cannot carry a matching letter into the final quiz', () => {
  const cue = exercises.filter(exercise => exercise.kind === 'quiz')[1].questions![1].image!;
  const images = lesson.parts.find(part => part.id === 'under-card')!.blocks
    .flatMap(block => 'pictures' in block ? block.pictures : []);
  expect(images.some(image => image.src === cue.src && image.caption)).toBe(true);
  expect(decodeURIComponent(cue.src)).not.toMatch(/>[A-F]<\/text>/);
});

test('a report of reading cannot be presented as the reply to a request to read', () => {
  const tables = lesson.parts.flatMap(part => part.blocks.flatMap(block => 'table' in block ? [block.table] : []));
  const requests = tables.filter(table => table.some(row => row.includes('{readNow}')));
  expect(requests.length).toBeGreaterThan(0);
  for (const table of requests) {
    expect(table.some(row => row.includes('{reading}'))).toBe(false);
  }
});
