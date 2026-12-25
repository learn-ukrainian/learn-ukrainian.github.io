import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { handwritingImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import type { TypeWordsItem } from '../../../../components/TypeWords';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { picture } from './pictures';
import { chest, wall } from './scenes';

/**
 * Lesson 2, “This is…”: the letters Н, І, Е, С, Ц and Л. The text is plans/a1-course/lessons/lesson-02/lesson.md.
 * Every Ukrainian string of the page is in this file, and a word reaches the page through `recordings`, so no word can
 * appear without its sound; site/tests/unit/a1-lesson-02.test.tsx checks that.
 */
const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const honchar = 'https://honchar.org.ua/collections/detail/';
type Voice = 'anna' | 'halia' | 'zhenia' | 'podorozhi';
interface Recording { uk: string; en: string; voice: Voice; source: string }
const by = (voice: Voice, base: string) => (uk: string, en: string, source: string): Recording =>
  ({ uk, en, voice, source: base + source });
const ohoiko = by('anna', anna);
const halia = by('halia', `${commons}Uk-`);
const zhenia = by('zhenia', `${commons}Uk-`);

/** The key is the file name in site/public/audio/a1/lesson-02. */
export const own = {
  tse: ohoiko('це', 'this, this is', 'ph-language/'),
  tam: ohoiko('там', 'there', 'ph-places/'),
  selo: ohoiko('село́', 'village', 'ph-places/'),
  sik: ohoiko('сік', 'juice', 'ph-food/'),
  lito: ohoiko('лі́то', 'summer', 'vocabulary-seasons/'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential/'),
  'bud-laska': ohoiko('Будь ла́ска!', 'Please! Here you are!', 'ph-essential/'),
  'you-are-welcome': ohoiko('Будь ла́ска!', 'You’re welcome!', 'ph-essential/'),
  ne: halia('не', 'not', 'не.ogg'),
  mak: halia('мак', 'poppy', 'мак.ogg'),
  kino: halia('кіно́', 'cinema', 'кіно.ogg'),
  tsina: halia('ціна́', 'price', 'ціна.ogg'),
  nina: zhenia('Ні́на', 'Nina', 'Ніна.ogg'),
  // Five lines of a free course, whole and unchanged, as its licence asks. The page does not write them down.
  podorozhi: by('podorozhi', 'https://podorozhiua.com/')('', 'five short lines', '1-0/1-3m/'),
} satisfies Record<string, Recording>;

const reused = ['mama', 'tato', 'tak', 'ni', 'pryvit', 'tut', 'kit', 'olena', 'oksana', 'metro', 'bank'] as const;
type Reused = (typeof reused)[number];

/** All recordings of the page: the new ones, and those of lesson 1 that come back. */
export const recordings = {
  ...own,
  ...(Object.fromEntries(reused.map((key) => [key, first[key]])) as Record<Reused, Recording>),
  'vowel-a': { ...first['vowel-a'], en: 'and' } as Recording,
};
export type Key = keyof typeof recordings;

const url = (key: Key) => `/audio/a1/lesson-0${key in own ? 2 : 1}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ url: url(key), text: recordings[key].uk });
const said = (...keys: Key[]) => keys.map(sound);
const say = (key: Key) => ({ ...sound(key), en: recordings[key].en });
const cards = (...keys: Key[]) => keys.map(say);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [recordings[key].uk, url(key)]));
/**
 * Nobody has recorded the sentences, so each word of a sentence is its own button. The button shows the word as it
 * stands there, with its capital and its mark: a comma or a question mark never starts a line alone.
 */
const inSentences: Record<string, ItemSound> = {};
const bare = (text: string) => text.toLowerCase().replace(/[.,?!]/g, '');
const spoken = (sentence: string) => sentence.split(' ').map((word) => {
  const key = (Object.keys(recordings) as Key[]).find((name) => bare(recordings[name].uk) === bare(word));
  if (!key) throw new Error(`“${word}” has no recording`);
  inSentences[word] = { url: url(key), text: word };
  return `{${word}}`;
}).join(' ');

/* ---------- The six letters: print, hand, one word, Anna Ohoiko's video ---------- */
export const alphabet = ([
  ['Н', 'nina', 'vNUfiKHPYaU'], ['І', 'kit', 'Z9TH0H4ShGo'], ['Е', 'olena', 'KFlsroBW0dk'],
  ['С', 'sik', '7UsFBgSL91E'], ['Ц', 'tse', 'u44eCjR2Oz8'], ['Л', 'selo', 'v6-3Xg52Buk'],
] as [string, Key, string][]).map(([upper, word, video]) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: handwritingImage(`${upper} ${upper.toLowerCase()}`),
  key_word: recordings[word].uk, note: word === 'tse' ? 'this' : recordings[word].en, sound: url(word),
  sound_type: 'ІЕ'.includes(upper) ? 'vowel' : 'consonant',
}));

/* ---------- Exercises ---------- */
type Option = [text: string, correct: boolean, why: string];
type Extra = { host?: { kind: 'audio'; url: string; label: string }; image?: { src: string; alt: string }; option_media?: { kind: 'audio'; src: string }[] };
const ask = (question: string, options: Option[], sounds: ItemSound[], extra: Extra = {}) => ({
  question, options: options.map(([option, correct]) => ({ text: option, correct })), optionWhy: options.map(([, , why]) => why), sounds, ...extra,
});
const hear = (key: Key, label: string): Extra => ({ host: { kind: 'audio', url: url(key), label } });
/** A word is heard; the learner finds it among three written words. */
const read = (n: number, key: Key, options: [Key, string][]) =>
  ask('Which word do you hear?', options.map(([option, why]) => [recordings[option].uk, option === key, why]), said(key), hear(key, `word ${n}`));
const gap = (sentence: string, answer: 'е' | 'і', key: Key, consonant: 'hard' | 'soft', en = recordings[key].en): FillInQuestionProps => ({
  sentence, answer, options: ['е', 'і'], mode: 'orthography', sound: sound(key), explanation: `${recordings[key].uk} (“${en}”) starts with a ${consonant} consonant.`,
});
const fits = (src: string, alt: string, key: Key, options: Option[]) =>
  ask('Which sentence fits the picture?', options, said(key), { image: { src, alt } });
/** One recording answers all three questions. The names of the two places have letters that come later, so they are only heard. */
const inTheCity = (question: string, key: Key, options: Option[], hidden = false) =>
  ask(question, options, [hidden ? { ...sound(key), text: '' } : sound(key)], hear('podorozhi', 'five short lines'));
/** The learner cannot read every letter of these phrases yet, so each choice can be heard. */
const reply = (question: string, options: [Key, string, boolean, string][], extra: Extra = {}) =>
  ask(question, options.map(([, text, correct, why]) => [text, correct, why]), said(options.find(([, , correct]) => correct)![0]), {
    ...extra, option_media: options.map(([key]) => ({ kind: 'audio', src: url(key) })),
  });
const NOTE = { thanks: 'Дя́кую! is “Thank you!”', hi: 'Приві́т! is “Hi!”' };

export const exercises = {
  known: (() => {
    const pairs = ([
      ['mama', 'mum', 'ма́ма is “mum”.'], ['tato', 'dad', 'та́то is “dad”.'], ['tut', 'here', 'тут is the place where you are.'],
      ['tam', 'there', 'там is a place further away.'], ['tak', 'yes', 'так is “yes”.'], ['vowel-a', 'and, but', 'а sets two people or things side by side.'],
    ] as [Key, string, string][]);
    return { pairs: pairs.map(([key, right, why]) => ({ left: recordings[key].uk, right, why })), sounds: byText(...pairs.map(([key]) => key)) };
  })(),
  find: ([
    ['Н', 'Н К н М Н л', 'nina'], ['І', 'Т і І Л і м', 'kit'], ['Е', 'Е С о е О Е', 'olena'],
    ['С', 'о с С Е с а', 'sik'], ['Ц', 'ц Н Ц у ц Л', 'tse'], ['Л', 'М Л м л А Л', 'selo'],
  ] as [string, string, Key][]).map(([letter, row, key]) => ({
    text: row, correctWords: [letter, letter.toLowerCase()], sound: sound(key), instruction: `${letter} ${letter.toLowerCase()}`,
  })),
  read: [
    read(1, 'sik', [['sik', 'сік begins with С.'], ['kit', 'кіт begins with К.'], ['tak', 'так begins with Т.']]),
    read(2, 'selo', [
      ['kino', 'кіно́ means “cinema”. It starts with a different consonant.'],
      ['selo', 'село́ means “village”. It starts with the same letter as the word for “juice”.'],
      ['tato', 'та́то means “dad”. The stress falls on the first syllable. You heard it on the last.'],
    ]),
    read(3, 'olena', [
      ['oksana', 'In Окса́на, С comes just before the stressed vowel.'], ['nina', 'Ні́на begins with Н and has only two syllables.'],
      ['olena', 'In Оле́на, Л comes just before the stressed vowel.'],
    ]),
    read(4, 'kit', [['mak', 'мак ends in К.'], ['kit', 'кіт ends in Т.'], ['sik', 'сік ends in К.']]),
    read(5, 'kino', [['kino', 'кіно́ begins with К.'], ['selo', 'село́ begins with С.'], ['nina', 'Ні́на ends in А.']]),
  ],
  build: ([['і к т', 'kit'], ['к с і', 'sik'], ['а м к', 'mak'], ['о і к н', 'kino'], ['л о с е', 'selo']] as [string, Key][])
    .map(([scrambled, key]) => ({ scrambled, answer: recordings[key].uk, explanation: recordings[key].en, sound: sound(key) })),
  strong: said('nina', 'kino', 'tato', 'olena', 'selo', 'oksana'),
  sort: (() => {
    const groups: Record<string, [Key, string][]> = {
      Hard: [['ne', 'Н before е is hard.'], ['tse', 'Ц before е is hard.'], ['selo', 'С before е is hard.'],
        ['olena', 'Her name begins with a vowel. Л is the first consonant, and before е it’s hard.']],
      Soft: [['nina', 'Н before і is soft.'], ['tsina', 'Ц before і is soft.'], ['sik', 'С before і is soft.'], ['lito', 'Л before і is soft.']],
    };
    return {
      groups: Object.fromEntries(Object.entries(groups).map(([name, words]) => [name, words.map(([key, why]) => ({ text: recordings[key].uk, why }))])),
      sounds: byText(...Object.values(groups).flat().map(([key]) => key)),
    };
  })(),
  gaps: [
    gap('н___', 'і', 'ni', 'soft'), gap('с___к', 'і', 'sik', 'soft'), gap('ц___', 'е', 'tse', 'hard', 'this'),
    gap('л___то', 'і', 'lito', 'soft'), gap('н___', 'е', 'ne', 'hard'), gap('с___ло', 'е', 'selo', 'hard'),
  ],
  pictures: [
    fits(picture('cat'), 'An animal with whiskers, two pointed ears and a long tail', 'kit',
      [['Це кіт.', true, 'кіт is a cat.'], ['Це сік.', false, 'сік is juice.'], ['Це мак.', false, 'мак is a poppy.']]),
    fits(picture('juice'), 'A full glass with a straw and a slice of orange', 'sik', [
      ['Це не сік.', false, 'With не, the sentence means “This isn’t juice.”'], ['Це сік.', true, 'сік means “juice”, which is what’s in the glass.'],
      ['Це село́.', false, 'село́ means “village”.'],
    ]),
    fits(picture('poppy'), 'A red flower with four petals and a dark centre', 'mak', [
      ['Це кіт.', false, 'This says it’s a cat. The picture shows a poppy.'], ['Це не кіт.', true, '“This isn’t a cat” fits because it’s a poppy.'],
      ['Це не мак.', false, 'Here не makes the sentence mean “This isn’t a poppy.”'],
    ]),
    fits(picture('village'), 'Three white cottages with thatched roofs among green hills', 'selo',
      [['Це кіно́.', false, 'кіно́ is a cinema.'], ['Це мак.', false, 'мак is a flower.'], ['Це село́.', true, 'село́ is a village.']]),
  ],
  niOrNe: [
    ask('This isn’t juice. **Це … сік.**', [['ні', false, 'ні means “no”. Here we need “not”.'], ['не', true, 'не goes just before the word for “juice”.']], said('ne')),
    ask('No, this is Nina. **…, це Ні́на.**', [['Ні', true, 'Ні is the answer “no”.'], ['Не', false, 'Не means “not”. Here the speaker is answering “no”.']], said('ni')),
    ask('Dad isn’t here. **Та́то … тут.**', [['не', true, 'не before тут gives “not here”.'], ['ні', false, 'ні would answer a question with “no”.']], said('ne')),
    ask('No, the cat is there. **…, кіт там.**', [['Не', false, 'Не means “not”. Here the speaker answers “no”.'], ['Ні', true, 'Ні means “no”. The rest tells us where the cat is.']], said('ni')),
  ],
  evening: [
    ask('Who is close by?', [['ма́ма', true, 'Ма́ма тут. Mum’s here.'], ['та́то', false, 'Та́то там. Dad’s over there.']], said('mama')),
    ask('What comes after “Yes, this is…”?', [['кіт', false, 'кіт comes later, in the last sentence.'], ['сік', true, 'Так, це сік. Yes, this is juice.']], said('sik')),
    ask('What do they name last?', [
      ['сік', false, 'Це не сік. It isn’t juice.'], ['село́', false, 'The village is in the picture on the wall, not in this story.'], ['кіт', true, 'Це кіт! The cat comes last.'],
    ], said('kit')),
  ],
  city: [
    inTheCity('Which place do you hear after **це** in the first line?', 'metro', [
      ['the metro', true, 'The first line names the metro.'], ['a museum', false, 'You heard the name of the underground railway.'], ['a theatre', false, 'The speaker names a way to travel round the city.'],
    ], true),
    inTheCity('What’s the woman’s name in the second line?', 'oksana', [
      ['Оле́на', false, 'Her name has С in the middle.'], ['Окса́на', true, 'She’s called Окса́на.'], ['Ні́на', false, 'Her name begins with О.'],
    ]),
    inTheCity('Which place comes in line three?', 'bank', [
      ['a pharmacy', false, 'The speaker names a place to keep money.'], ['a school', false, 'This place has more to do with money than with lessons.'], ['a bank', true, 'The word you heard means “bank”.'],
    ], true),
  ],
  situations: [
    reply('You accept a glass of juice.', [['diakuiu', 'Дя́кую!', true, NOTE.thanks], ['pryvit', 'Приві́т!', false, 'Приві́т! is a greeting.'], ['ni', 'Ні.', false, 'Ні is “no”.']]),
    reply('Someone has just thanked you.', [
      ['tak', 'Так.', false, 'Так is “yes”.'], ['you-are-welcome', 'Будь ла́ска!', true, 'Будь ла́ска! is “You’re welcome!”'], ['diakuiu', 'Дя́кую!', false, 'Дя́кую! is what the other person said.'],
    ]),
    reply('A friend is at your door.', [
      ['diakuiu', 'Дя́кую!', false, NOTE.thanks], ['bud-laska', 'Будь ла́ска!', false, 'Будь ла́ска! is “please”, “here you are” or “you’re welcome”, not a greeting.'], ['pryvit', 'Приві́т!', true, NOTE.hi],
    ]),
  ],
  talk: ([['Olena', 'pryvit', 'Hi!'], ['You', 'pryvit', 'Hi!'], ['Olena', 'bud-laska', 'Here you are!'], ['You', 'diakuiu', 'Thank you!'], ['Olena', 'you-are-welcome', 'You’re welcome!']] as [string, Key, string][])
    .map(([speaker, key, translationEn]) => ({ speaker, text: recordings[key].uk, translationEn, audioUrl: url(key) })),
  writeGuide: { letters: letterGuides('І', 'Л', 'Ц', 'Н', 'С', 'Е'), words: ['кіт', 'це', 'село'] },
  write: {
    lines: ['І і', 'Л л', 'Ц ц', 'Н н', 'С с', 'Е е', 'сік', 'кіт', 'це', 'село', 'Ніна'], copy: 'Ніна',
    sounds: said('sik', 'kit', 'tse', 'selo', 'nina'),
  },
  type: (['tse', 'ni', 'tam', 'sik', 'kit', 'selo'] as const).map((key, index): TypeWordsItem =>
    ({ prompt: `Word ${index + 1}`, answers: [recordings[key].uk.replace('\u0301', '')], sound: sound(key) })),
  check: [
    ask('How do you spell Nina in Ukrainian?', [['Ні́на', true, 'Н is the N of Nina.'], ['Оле́на', false, 'This is Olena.'], ['Окса́на', false, 'This is Oksana.']], said('nina')),
    ask('In which word is **С** soft?', [['село́', false, 'Before е it’s hard.'], ['сік', true, 'Before і it’s soft.']], said('sik')),
    ask('Which sentence means “This isn’t a cat”?', [
      ['Ні, це кіт.', false, 'This says “No, this is a cat.”'], ['Це кіт?', false, 'This asks “Is this a cat?”'], ['Це не кіт.', true, 'не before кіт gives “isn’t a cat”.'],
    ], said('ne')),
    ask('Which word do you hear?', [
      ['не', true, 'The vowel is е, so the first consonant is hard.'], ['ні', false, 'With і the first consonant would be soft. You heard the hard one.'],
    ], said('ne'), hear('ne', 'question 4')),
    reply('Someone says **Дя́кую!** What do you answer?', [
      ['pryvit', 'Приві́т!', false, NOTE.hi], ['you-are-welcome', 'Будь ла́ска!', true, 'Будь ла́ска! is “You’re welcome!”'],
      ['diakuiu', 'Дя́кую!', false, 'You’d be saying “thank you” back. They’ve just thanked you.'],
    ], hear('diakuiu', 'question 5')),
  ],
};
/** The letters of the typing exercise and a few more, in the order of a Ukrainian keyboard. */
export const keyboard = [['ц', 'у', 'к', 'е', 'н'], ['і', 'а', 'о', 'л'], ['с', 'м', 'т']];

export const words = {
  use: cards('tse', 'sik', 'ni', 'kit', 'ne', 'tam', 'vowel-a', 'diakuiu', 'bud-laska').map((word) => ({ ...word, en: ({
    [recordings['vowel-a'].uk]: 'and, but', [recordings['bud-laska'].uk]: 'Please / Here you are / You’re welcome',
  } as Record<string, string>)[word.text] ?? word.en })),
  recognise: cards('selo', 'mak', 'kino', 'lito', 'tsina'),
};

/** The recordings of some voices, named in English and linked to their source. */
const credits = (...voices: Voice[]) => {
  const links = (Object.keys(recordings) as Key[]).map((key): Recording => recordings[key]).filter(({ voice }) => voices.includes(voice))
    .map(({ en, source }) => `[${en}](${encodeURI(source)})`);
  return `${links.slice(0, -1).join(', ')} and ${links.at(-1)}`;
};

/* ---------- The lesson, in the order of the page ---------- */
export const lesson: Lesson = {
  number: 2,
  title: 'This is…',
  subtitle: 'Six letters, hard and soft',
  description: 'Six more Ukrainian letters, how to say what something is and isn’t, and how to take a glass of juice politely.',
  cover: {
    scene: chest,
    lead: `${spoken('Це кіт.')} This is a cat.`,
    text: ['Nina’s visiting Olena for the first time. There’s juice on the table and a cat on the painted chest.'],
  },
  parts: [
    {
      id: 'at-olenas',
      title: 'At Olena’s',
      blocks: [
        { p: 'Olena’s parents are in the hall.' },
        { table: [
          ['Olena', spoken('Це ма́ма, а це та́то.'), 'This is Mum, and this is Dad.'],
          ['Olena', spoken('Ма́ма тут, а та́то там.'), 'Mum is here, and Dad is over there.'],
        ] },
        { p: `${spoken('Це')} is “this”. Ukrainian needs no word for “is” here, so **Це ма́ма** (“This is Mum”) and **Ма́ма тут** (“Mum is here”) are whole sentences.` },
        { p: `${spoken('А')} sets two people or things side by side, as Olena does with her parents. In English it’s usually “and”, sometimes “but”.` },
        { p: `${spoken('Тут')} is “here” and {tam} is “there”.` },
        { heading: 'Exercises' },
        { exercise: { kind: 'match', name: 'Words you’ve met', instruction: 'Tap each word, then its meaning.', ...exercises.known } },
      ],
    },
    {
      id: 'letters',
      title: 'Six letters',
      blocks: [
        { p: 'Olena has two friends, Nina and Oksana.' },
        { words: cards('nina', 'olena', 'oksana') },
        { p: 'Five of the six letters are in these three names. **Н** looks like an H, but it’s the N in Nina. **С** looks like a C, but it’s the S in Oksana. **Л** and **Е** are the L and E in Olena. **І** is the first vowel in Nina.' },
        { p: `The sixth letter, **Ц**, begins the word ${spoken('це.')} It has a small tail at the bottom right.` },
        { alphabet },
        { heading: 'Whole words' },
        { p: 'The six new letters and the ones in **ма́ма**, **та́то**, **тут** and **так** are enough to read these five words.' },
        { words: cards('sik', 'kit', 'mak', 'selo', 'kino') },
        { p: 'In **Ні́на** the stress falls on the first syllable. In **село́** and **кіно́** it falls on the last. One-syllable words like **сік** and **кіт** don’t need a stress mark.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'find', name: 'Capitals and small letters', instruction: 'Tap all three matches in each row, including the small letters.', rows: exercises.find } },
        { exercise: { kind: 'quiz', name: 'Which word is it?', instruction: 'Listen and choose the word you hear.', questions: exercises.read } },
        { exercise: { kind: 'anagram', name: 'Letter order', instruction: 'Listen and put the letters in order.', items: exercises.build } },
        { exercise: { kind: 'stress', name: 'Word stress', instruction: 'Listen and choose the stressed vowel.', sounds: exercises.strong } },
      ],
    },
    {
      id: 'hard-and-soft',
      title: 'Hard and soft',
      blocks: [
        { p: 'The words {ne} (“not”) and {ni} (“no”) start with the same letter. The **Н** in **не** is hard. The **Н** in **ні** is soft.' },
        { p: '**Н**, **Л**, **С** and **Ц** can all be hard or soft. The next letter tells you which. Before **е** they’re hard. Before **і** they’re soft.' },
        { table: [
          ['**Н**', '{ne} not', '{ni} no'], ['**Л**', '{olena} Olena', '{lito} summer'],
          ['**С**', '{selo} village', '{sik} juice'], ['**Ц**', '{tse} this', '{tsina} price'],
        ], head: ['Letter', 'Hard, before е', 'Soft, before і'] },
        { p: 'Before **а**, **о** and **у** they’re hard too, like the **Н** in **Окса́на**. It can take a while to hear the difference.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'sort', name: 'Hard or soft?', instruction: 'Tap each word to hear it, then sort it by its first consonant.', ...exercises.sort } },
        { exercise: { kind: 'fill-in', name: 'The missing vowel', instruction: 'Listen and choose е or і.', items: exercises.gaps } },
      ],
    },
    {
      id: 'yes-no-not',
      title: 'Yes, no and not',
      blocks: [
        { p: 'Dad has heard about both friends, but he hasn’t met either of them.' },
        { table: [
          ['Dad', spoken('Це Окса́на?'), 'Is this Oksana?'],
          ['Olena', spoken('Ні, це не Окса́на. Це Ні́на.'), 'No, this isn’t Oksana. This is Nina.'],
        ] },
        { p: `${spoken('Ні')} answers Dad’s question. ${spoken('Не')} means “not” and goes just before the word it applies to. Here **не Окса́на** means “not Oksana”.` },
        { p: 'The words stay in the same order in **Це Окса́на.** and **Це Окса́на?** In writing, only the question mark tells them apart. In speech, it’s the tone of voice.' },
        { p: 'At the table it’s Nina who asks.' },
        { table: [
          ['Nina', spoken('Це сік?'), 'Is this juice?'],
          ['Olena', spoken('Так, це сік.'), 'Yes, this is juice.'],
          ['Nina', spoken('А кіт? Кіт там?'), 'And the cat? Is the cat over there?'],
          ['Olena', spoken('Ні, кіт тут.'), 'No, the cat is here.'],
        ] },
        { p: 'There’s a picture on Olena’s wall, with a windmill, a village and red flowers.' },
        { scene: wall },
        { table: [
          ['Olena', spoken('Це село́.'), 'This is a village.'],
          ['Nina', spoken('А це?'), 'And this?'],
          ['Olena', spoken('Це мак.'), 'This is a poppy.'],
        ] },
        { heading: 'The whole evening' },
        { p: 'Now the cat is on the table too, right beside the glass.' },
        { p: spoken('Це Оле́на, а це Ні́на. Ма́ма тут, а та́то там. Це сік? Так, це сік. А це? Це не сік. Це кіт!') },
        { p: 'You might say **Це ма́ма** as you show someone a family photo, or **Це не сік** if they mistake your coffee for juice.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'What’s in the picture?', instruction: 'Choose the sentence that fits.', questions: exercises.pictures } },
        { exercise: { kind: 'quiz', name: 'Ні or не?', instruction: 'Choose the missing word.', questions: exercises.niOrNe } },
        { exercise: { kind: 'quiz', name: 'The whole evening', instruction: 'Read the story again and answer.', questions: exercises.evening } },
        { heading: 'The story in English' },
        { p: 'This is Olena, and this is Nina. Mum is here, and Dad is over there. Is this juice? Yes, this is juice. And this? This isn’t juice. This is the cat!' },
        { exercise: { kind: 'quiz', name: 'Places in a city', instruction: 'Listen to the five short lines and answer.', questions: exercises.city } },
      ],
    },
    {
      id: 'thank-you',
      title: 'Thank you',
      blocks: [
        { p: 'Olena hands Nina a glass of juice and says {bud-laska} “Here you are.” Nina replies {diakuiu} “Thank you.” Olena says {you-are-welcome} again. This time it means “You’re welcome.”' },
        { p: 'It can also mean “please”. At a café, **Сік, будь ла́ска** (“Juice, please”) is all you need to place an order.' },
        { p: 'You can learn both phrases by ear before you know all the letters.' },
        { list: cards('diakuiu', 'bud-laska', 'you-are-welcome') },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'What do you say?', instruction: 'Choose what you’d say in each situation.', questions: exercises.situations } },
        { exercise: { kind: 'talk', name: 'A glass of juice', instruction: 'Listen to Olena and say your two lines aloud.', title: 'At Olena’s table', exchanges: exercises.talk } },
      ],
    },
    {
      id: 'by-hand',
      title: 'By hand',
      blocks: [
        { p: 'As in lesson 1, the letters stand on the writing line and lean a little to the right. Small letters reach the middle line and capitals the top line. Most letters end in a stroke that runs into the next one.' },
        { guide: exercises.writeGuide },
        { exercise: { kind: 'handwriting', guided: true, name: 'Letters and words by hand', instruction: 'Trace the letters and words, then copy the last word.', ...exercises.write } },
      ],
    },
    {
      id: 'words',
      title: 'Words from this lesson',
      blocks: [
        { heading: 'To use' },
        { list: words.use, columns: 2 },
        { heading: 'To recognise' },
        { list: words.recognise, columns: 2 },
        { exercise: { kind: 'type', name: 'Spelling', instruction: 'Type the word you hear without the stress mark.', items: exercises.type, rows: keyboard } },
      ],
    },
    {
      id: 'check',
      title: 'A short check',
      blocks: [
        { exercise: { kind: 'quiz', name: 'Five questions', instruction: 'Answer the five questions from memory.', questions: exercises.check } },
      ],
    },
  ],
  // After the parts, which name the words of each sentence.
  sounds: {
    ...Object.fromEntries((Object.keys(recordings) as Key[]).map((key) => [key, sound(key)])),
    ...inSentences,
  },
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko’s recordings come from [Ukrainian Lessons](${anna}), as do her [letter videos](${anna}ukrainian-alphabet/).`,
      `Halia Raptova, Zhenia Muzyka and Nicolas Vion recorded ${credits('halia', 'zhenia')} for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `The five lines in exercise 11 are from [PodorozhiUA](${recordings.podorozhi.source}) by Alla Nedashkivska and Olena Sivachenko ([CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/)).`,
      `The cat sits on [a painted chest](${honchar}2964) used in the Chernivtsi region. The windmill follows [a decorated egg](${honchar}1083) from Novyi Dorohyn. Both are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
    ],
  },
};
