import { parseProse, type Lesson, type LessonBlock, type LessonWord } from '@site/src/trail-post/lesson/lesson';

const parts = [
  ['listen', 'listen', 'Послухайте', 'Listen'],
  ['read', 'read', 'Прочитайте', 'Read'],
  ['practise', 'practise', 'Вправи', 'Practise'],
  ['write', 'write', 'Напишіть', 'Write'],
  ['yourTurn', 'your-turn', 'Ваша черга', 'Your turn'],
  ['onceMore', 'once-more', 'Ще раз', 'Once more'],
] as const;

type Draft = Pick<Lesson, 'number' | 'title' | 'description' | 'cover' | 'sounds' | 'credits'> & {
  mode: 'a1' | 'uk';
  subtitle: string;
  wordList: LessonWord[];
} & Record<typeof parts[number][0], LessonBlock[]>;

/** Build the same trail for teaching and review. The private page uses the existing lesson player. */
export function courseLesson(draft: Draft): Lesson & { ukrainianOnly?: true } {
  const { mode, number, title, subtitle, description, cover, sounds, credits, wordList } = draft;
  const label = (uk: string, en: string) => mode === 'uk' ? uk : uk + ' · ' + en;
  function check(condition: boolean, problem: string) {
    if (!condition) throw new Error(`Lesson ${number}: ${problem}`);
  }
  function heading(text: string) {
    check(Boolean(text.trim()) && !text.includes('\u0301'), 'Use a heading without stress marks: ' + text);
  }
  heading(title);
  heading(subtitle);
  heading(credits.title);
  const lead = parseProse(cover.lead, sounds);
  check(lead.some(token => token.type === 'sound' && Boolean(token.sound.url)), 'Give the opening a recording');
  check([cover.lead, ...cover.text].some(line => line.includes('?')), 'Ask a question on the cover');
  const sections: Lesson['parts'] = parts.map(([field, id, uk, en]) => {
    const blocks = draft[field];
    check(blocks.some(block => 'exercise' in block), 'Give the learner a turn in ' + en);
    for (const block of blocks) {
      if ('heading' in block) heading(block.heading);
      if ('exercise' in block) heading(block.exercise.name);
    }
    return { id, title: label(uk, en), blocks };
  });
  check(wordList.length > 0 && wordList.every(word => word.text.trim() && word.url.trim()), 'Give every word a play button');
  sections.push({ id: 'word-list', title: label('Словник', 'Word list'), blocks: [{ list: wordList }] });
  return {
    number, title, subtitle, description, cover, sounds, credits, parts: sections,
    linesFirst: true, everyWordAloud: true, ...(mode === 'uk' && { ukrainianOnly: true }),
  };
}
