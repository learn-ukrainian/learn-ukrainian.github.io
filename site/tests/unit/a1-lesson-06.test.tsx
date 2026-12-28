import { describe, expect, test } from 'vitest';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-06/lesson';
import { parseProse, soundsForEveryText, type LessonExercise } from '@site/src/trail-post/lesson/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
function task<K extends LessonExercise['kind']>(number: number, kind: K) {
  const found = tasks[number - 1];
  if (found.kind !== kind) throw new Error(`Exercise ${number} needs ${kind}`);
  return found as Extract<LessonExercise, { kind: K }>;
}
const plain = (word: string) => word.toLowerCase().replaceAll('́', '');

describe('The magazine picture index', () => {
  test('a missing letter or a misplaced soft sign makes a gap impossible to solve from the chart', () => {
    const alphabet = blocks.flatMap(block => 'letters' in block ? block.letters : []);
    expect(alphabet.join('')).toBe('АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ');
    for (const q of task(7, 'quiz').questions!) {
      const [left, right] = q.question.split('___').map(s => s.trim());
      const run = alphabet.slice(alphabet.indexOf(left), alphabet.indexOf(left) + 3);
      expect(run[2]).toBe(right);
      expect(q.options.filter(o => o.correct).map(o => o.text)).toEqual([run[1]]);
      expect(plain(q.sounds![0].text)).toContain(run[1].toLowerCase());
      for (const reason of q.optionWhy!) expect(reason).toContain(run.join(' '));
    }
  });

  test('a misplaced card or caption teaches the wrong Ukrainian alphabetical order', () => {
    const { items, correct_order } = task(8, 'order');
    const order = new Intl.Collator('uk');
    const index = lesson.parts.find(part => part.id === 'alphabet')!;
    const cards = index.blocks.flatMap(block => 'list' in block ? block.list.map(card => card.text) : []);
    expect(cards).toHaveLength(15);
    expect(cards).toEqual([...cards].sort(order.compare));
    expect(correct_order.map(i => items[i])).toEqual([...items].sort(order.compare));
    expect(new Set(items.map(item => item[0])).size).toBe(items.length);
  });

  test('a key or recording for a different question would misidentify people as objects', () => {
    const items = task(10, 'fill-in').items!;
    expect(items.map(i => i.answer)).toEqual(['Хто', 'Хто', 'Що', 'Що']);
    for (const item of items) {
      expect(item.sentence.replace('___', item.answer)).toBe(item.answer + '?');
      expect(item.sound?.text).toBe(item.answer.toLowerCase());
      expect(item.options?.filter(option => option !== item.answer)).toEqual([item.answer === 'Хто' ? 'Що' : 'Хто']);
    }
  });

  test('a pictured reply or completed sentence plays only the last word', () => {
    for (const q of task(1, 'quiz').questions!) {
      expect(q.sounds?.[0].text).toBe(q.options.find(o => o.correct)!.text);
    }
    for (const q of task(11, 'quiz').questions!.slice(1)) {
      const answer = q.options.find(o => o.correct)!.text;
      expect(q.question.replace('___', answer).endsWith(q.sounds![0].text)).toBe(true);
      expect(q.sounds![0].text).not.toBe(answer);
    }
  });

  test('a line of a conversation is silent, broken into single words or spoken in the other person’s voice', () => {
    const tables = blocks.flatMap(block => 'table' in block && block.table[0].length === 3 ? [block] : []);
    expect(tables.map(({ table }) => table.length)).toEqual([2, 6, 3]);
    const all = soundsForEveryText(lesson);
    expect(all).toBeDefined();
    for (const { table, conversation } of tables) {
      expect(conversation?.url).toMatch(/\/conversation-lesson-06-.*\.mp3$/);
      const lines = table.map(([speaker, line]) => {
        const tokens = parseProse(line, lesson.sounds, all);
        expect(tokens).toHaveLength(1);
        const [token] = tokens;
        if (token.type !== 'sound') throw new Error('Silent turn');
        const key = token.sound.url.split('/').at(-1)!.replace('.mp3', '') as keyof typeof recordings;
        expect(recordings[key].voice).toBe(speaker === 'Andrii' ? 'computer-Puck' : 'computer-Leda');
        return token.sound;
      });
      expect(conversation?.text).toBe(lines.map(line => line.text).join(' '));
      if (table.length === 3) {
        const replies = task(12, 'quiz').questions!.flatMap(q => q.sounds ?? []);
        expect(replies).toEqual([lines[0], lines[0], lines[1], lines[2]]);
      }
    }
    const [envelope, photos] = tables;
    const question = (line: string) => parseProse(line, lesson.sounds, all).find(t => t.type === 'sound')?.sound;
    expect(question(envelope.table[0][1])?.url).not.toBe(question(photos.table[0][1])?.url);
  });

  test('a counter quiz choice introduced only in the later phone call leaves a beginner guessing', () => {
    const quiz = task(11, 'quiz');
    const scene = lesson.parts.find(part => part.id === 'main-text')!.blocks;
    const before = scene.slice(0, scene.findIndex(block => 'exercise' in block && block.exercise === quiz));
    const lines = before.flatMap(block => 'p' in block ? [block.p] : 'table' in block ? block.table.flat() : []);
    const heard = lines.flatMap(line => parseProse(line, lesson.sounds, soundsForEveryText(lesson)))
      .flatMap(token => token.type === 'sound' ? [plain(token.sound.text).replace(/[.,!?]/g, '')] : []);
    const [caption, ...spoken] = quiz.questions!;
    // Learners can hear the map name and the form after the preposition.
    const mapName = caption.options.find(option => option.correct)!.text;
    expect(caption.sounds?.map(sound => sound.text)).toEqual([mapName]);
    expect(heard).toContain(plain(mapName));
    const captionForms = caption.options.filter(option => !heard.includes(plain(option.text)));
    expect(captionForms).toHaveLength(1);
    expect(heard).toContain('в ' + plain(captionForms[0].text));
    expect(heard).toContain('я живу в ' + plain(captionForms[0].text));
    const choices = spoken.flatMap(question => question.options.map(option => plain(option.text)));
    expect(choices.filter(choice => !heard.some(line => (' ' + line + ' ').includes(' ' + choice + ' ')))).toEqual([]);
  });

  test('a lost apostrophe or a second valid choice would teach the wrong spelling of a name label', () => {
    const items = task(4, 'fill-in').items!;
    expect(items.map(i => i.answer)).toEqual(['’', 'м', 'я']);
    for (const item of items) {
      const fits = item.options!.filter(o => plain(item.sentence.replace('___', o)) === plain(item.sound!.text));
      expect(fits).toEqual([item.answer]);
      expect(plain(item.sound!.text)).toBe('ім’я');
    }
  });

  test('a missing hand model leaves a learner copying an unseen letter or word', () => {
    const practice = task(6, 'handwriting');
    const before = blocks[blocks.findIndex(block => 'exercise' in block && block.exercise === practice) - 1];
    if (!('guide' in before)) throw new Error('No guide directly before tracing');
    const models = before.guide.letters.map(g => g.capital + ' ' + g.small);
    expect(models).toEqual(task(5, 'picture-to-letter').items!.map(i => i.answer.toUpperCase() + ' ' + i.answer));
    expect(practice.lines).toEqual(expect.arrayContaining([...models, ...before.guide.words]));
    expect(practice.lines.at(-1)).toBe(practice.copy);
  });
});
