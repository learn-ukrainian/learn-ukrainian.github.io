import { describe, expect, test } from 'vitest';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-15/lesson';
import { picture } from '@site/src/data/a1/lessons/lesson-15/pictures';
import { numberExercises, parseProse } from '@site/src/trail-post/lesson/lesson';

const tasks = [...numberExercises(lesson).keys()].flatMap(block => 'exercise' in block ? [block.exercise] : []);
const dialogue = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block =>
  'table' in block ? block.table.map(row => parseProse(row[1], lesson.sounds).map(token =>
    token.type === 'sound' ? token.sound.text : token.text).join('')) : []);

describe('Finding the notebook', () => {
  test('a wrong location or pronoun must not pass as Nina’s reply, or a stale sequence as the conversation', () => {
    const [, replies, , , , , , order] = tasks;
    if (replies.kind !== 'quiz' || !replies.questions || order.kind !== 'order') throw new Error('Missing conversation practice');
    const answers = replies.questions.map(item => item.options.filter(option => option.correct).map(option => option.text));
    expect(answers).toEqual([['Він тут.'], ['Вона́ там.'], ['Воно́ тут!']]);
    expect(answers.flat()).toEqual([dialogue[3], dialogue[5], dialogue[7]]);
    expect(order.correct_order.map(index => order.items[index])).toEqual(dialogue.slice(0, 4));
  });

  test('a moved picture must not leave the old letter as the correct match', () => {
    const match = tasks[2];
    if (match.kind !== 'match') throw new Error('Missing labels');
    const pictures = lesson.parts.find(part => part.id === 'labels')!.blocks.flatMap(block =>
      'pictures' in block ? block.pictures : []);
    const key = new Map(match.pairs.map(pair => [pair.left, pictures.find(pic => pic.caption === pair.right)?.src]));
    expect(key).toEqual(new Map([
      ['ру́чка', picture('pen')], ['оліве́ць', picture('pencil')], ['кни́жка', picture('book')],
      ['підру́чник', picture('textbook')], ['зо́шит', picture('notebook')], ['словни́к', picture('dictionary')],
    ]));
  });

  test('a job pair split across tiles or a book sorted by a different gender teaches a false distinction', () => {
    const [jobs, , , nouns] = tasks;
    if (jobs.kind !== 'sort' || nouns.kind !== 'sort') throw new Error('Missing sorting practice');
    const words = (group: typeof jobs.groups[string]) => group.map(entry => typeof entry === 'string' ? entry : entry.text);
    expect(words(jobs.groups.People).map(pair => pair.split(' · ').length).sort()).toEqual([1, 2, 2, 2, 2, 2]);
    expect(words(jobs.groups.People)).toContain('воді́й');
    expect(words(nouns.groups.він).sort()).toEqual(['зо́шит', 'оліве́ць', 'словни́к'].sort());
    expect(words(nouns.groups['вона́']).sort()).toEqual(['кни́жка', 'кни́га', 'ру́чка'].sort());
    expect(words(nouns.groups['воно́']).sort()).toEqual(['фо́то', 'мі́сто', 'ім’я́'].sort());
  });

  test('a gap that accepts “no” for “not” disagrees with the complete spoken reply', () => {
    const gaps = tasks[4];
    if (gaps.kind !== 'fill-in') throw new Error('Missing corrections');
    for (const item of gaps.items) {
      expect(item.sentence.split('___')).toHaveLength(2);
      expect(item.answer).toBe(item.sentence.startsWith('___,') ? 'Ні' : 'не');
      expect(item.sentence.replace('___', item.answer)).toBe(item.sound?.text);
    }
  });

  test('dictation must be solvable from one human voice and the keys provided', () => {
    const task = tasks[6];
    if (task.kind !== 'type') throw new Error('Missing dictation');
    for (const item of task.items) {
      const key = item.sound!.url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings;
      expect(recordings[key].voice).toBe('anna');
      expect(item.answers).toContain(recordings[key].uk.replaceAll('́', ''));
      for (const letter of item.answers[0]) expect(task.rows.flat()).toContain(letter);
    }
  });

  test('a synthetic single word or a line with stressed и must never be offered for imitation', () => {
    for (const { uk, voice } of Object.values(recordings)) {
      if (voice !== 'female-mezzo-senior-warm') continue;
      expect(uk).toContain(' ');
      expect(uk).not.toContain('и́');
    }
  });
});
