import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import type { TypeWordsItem } from '../../../../components/TypeWords';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { thing } from '../lesson-01/pictures';
import { picture, type Thing } from './pictures';
import { bag, birds, lens, letterBird, sheep } from './scenes';

/**
 * Lesson 3, “Who is this?”: the letters П, Р, И, В, Х and Д. This file is the text of the page;
 * plans/a1-course/lessons/lesson-03/lesson.md is the draft it was built from.
 * The recording keys bind each conversation turn to its cut. Ordinary prose finds its own recordings.
 */
const anna = 'https://www.ukrainianlessons.com/';
const honchar = 'https://honchar.org.ua/collections/detail/';
const museum = 'https://museum.mincult.gov.ua/';
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
type Computer = 'Achernar' | 'Autonoe' | 'Gacrux' | 'Leda' | 'Puck';
type Voice = 'anna' | `computer-${Computer}`;
interface Recording { uk: string; en: string; voice: Voice; source: string }
const line = (voice: Computer, uk: string, en: string): Recording => ({ uk, en, voice: `computer-${voice}`, source: google });
const ohoiko = (uk: string, en: string, page: string): Recording => ({ uk, en, voice: 'anna', source: anna + page });

/** The key is the file name in site/public/audio/a1/lesson-03. */
export const own = {
  ty: ohoiko('ти', 'you', 'ph-essential/'),
  vin: ohoiko('він', 'he', 'ph-essential/'),
  tam: ohoiko('там', 'there', 'ph-needs/'),
  tse: ohoiko('це', 'this is', 'ph-language/'),
  odyn: ohoiko('оди́н', 'one', 'ph-numbers/'),
  dva: ohoiko('два', 'two', 'ph-numbers/'),
  kava: ohoiko('ка́ва', 'coffee', 'ph-food/'),
  moloko: ohoiko('молоко́', 'milk', 'ph-food/'),
  sup: ohoiko('суп', 'soup', 'ph-food/'),
  'yak-tebe-zvaty': ohoiko('Як тебе́ зва́ти?', 'What’s your name?', 'episode3/'),
  slovo: line('Leda', 'сло́во', 'word'),
  dmytro: line('Leda', 'Дмитро́', 'Dmytro'),
  pavlo: line('Leda', 'Павло́', 'Pavlo'),
  nina: line('Leda', 'Ні́на', 'Nina'),
  kateryna: line('Leda', 'Катери́на', 'Kateryna'),
  vira: line('Leda', 'Ві́ра', 'Vira'),
  ivan: line('Leda', 'Іва́н', 'Ivan'),
  olena: line('Leda', 'Оле́на', 'Olena'),
  oksana: line('Leda', 'Окса́на', 'Oksana'),
  teatr: line('Leda', 'теа́тр', 'theatre'),
  'metro-word': line('Leda', 'метро́', 'metro'),
  ne: line('Leda', 'не', 'not'),
  'next-khto-tse': line('Gacrux', 'Хто це?', 'Who’s this?'),
  'check-a-de-dmytro': line('Gacrux', 'А де Дмитро́?', 'And where’s Dmytro?'),
  'friend-asks-name': line('Leda', 'Як тебе́ зва́ти?', 'What’s your name?'),
  'khto-tse': line('Gacrux', 'Хто це?', 'Who’s this?'),
  'tse-vira': line('Autonoe', 'Це Ві́ра.', 'This is Vira.'),
  'a-tse-khto': line('Gacrux', 'А це хто?', 'And who’s this?'),
  'tse-pavlo': line('Autonoe', 'Це Павло́.', 'This is Pavlo.'),
  'a-tse-dmytro': line('Gacrux', 'А це Дмитро́?', 'Is this Dmytro?'),
  'ni-tse-ne-dmytro': line('Autonoe', 'Ні, це не Дмитро́.', 'No, that’s not Dmytro.'),
  'tse-ivan': line('Autonoe', 'Це Іва́н.', 'That’s Ivan.'),
  'a-de-dmytro': line('Gacrux', 'А де Дмитро́?', 'So where’s Dmytro?'),
  'vin-tam': line('Autonoe', 'Він там.', 'He’s over there.'),
  'a-oksana': line('Gacrux', 'А Окса́на?', 'And Oksana?'),
  'vona-tut': line('Autonoe', 'Вона́ тут.', 'She’s here.'),
  'tail-who': line('Gacrux', 'А це хто?', 'And who’s this?'),
  'tse-kit-cat': line('Autonoe', 'Це кіт!', 'It’s the cat!'),
  'try-dva-odyn': line('Autonoe', 'Три, два, оди́н!', 'Three, two, one!'),
  'a-de-kit': line('Gacrux', 'А де кіт?', 'Where’s the cat?'),
  'vin-tam-cat': line('Autonoe', 'Він там!', 'He’s over there!'),
  'door-nina-knock': line('Gacrux', 'Хто там?', 'Who’s there?'),
  'door-vira-outside': line('Achernar', 'Це Ві́ра!', 'It’s Vira!'),
  'door-nina-welcome': line('Gacrux', 'Приві́т!', 'Hi!'),
  'door-vira-ask': line('Achernar', 'Приві́т! Як тебе́ зва́ти?', 'Hi! What’s your name?'),
  'door-nina-name': line('Gacrux', 'Мене́ зва́ти Ні́на.', 'I’m Nina.'),
  'door-vira-pleased': line('Achernar', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'vira-vira-introduce': line('Achernar', 'Приві́т! Мене́ зва́ти Ві́ра. Як тебе́ зва́ти?', 'Hi! I’m Vira. What’s your name?'),
  'vira-you-name': line('Puck', 'Приві́т! Мене́ зва́ти …', 'Hi! I’m …'),
  'vira-vira-pleased': line('Achernar', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'vira-you-face': line('Puck', 'Хто це?', 'Who’s this?'),
  'vira-vira-pavlo': line('Achernar', 'Це Павло́.', 'That’s Pavlo.'),
  'vira-you-dmytro': line('Puck', 'А це Дмитро́?', 'And is this Dmytro?'),
  'vira-vira-him': line('Achernar', 'Так, це він.', 'Yes, that’s him.'),
  'next-tse-ivan': line('Autonoe', 'Це Іва́н.', 'That’s Ivan.'),
  'a-de-vira': line('Gacrux', 'А де Ві́ра?', 'And where’s Vira?'),
  'vona-tam': line('Autonoe', 'Вона́ там.', 'She’s over there.'),
  'tse-pavlo-question': line('Gacrux', 'Це Павло́?', 'Is this Pavlo?'),
  'ni-tse-ne-pavlo': line('Autonoe', 'Ні, це не Павло́. Це Дмитро́.', 'No, that’s not Pavlo. That’s Dmytro.'),
  'a-de-ivan': line('Gacrux', 'А де Іва́н?', 'And where’s Ivan?'),
  'vin-tut': line('Autonoe', 'Він тут.', 'He’s here.'),
  'tse-oksana': line('Autonoe', 'Це Окса́на.', 'This is Oksana.'),
  'next-a-tse-khto': line('Gacrux', 'А це хто?', 'And who’s this?'),
  'check-vin-tut': line('Autonoe', 'Він тут.', 'He’s here.'),
  'you-give-name': line('Puck', 'Мене́ зва́ти …', 'My name is …'),
  'de-ivan': line('Leda', 'Де Іва́н?', 'Where’s Ivan?'),
  'ni-tse-ne-vin-leda': line('Leda', 'Ні, це не він.', 'No, that’s not him.'),
  'de-vin': line('Leda', 'Де він?', 'Where is he?'),
  'tse-ty': line('Leda', 'Це ти?', 'Is that you?'),
  'khto-vin': line('Leda', 'Хто він?', 'Who’s he?'),
  'de-vona': line('Leda', 'Де вона́?', 'Where is she?'),
  'tse-dmytro': line('Leda', 'Це Дмитро́.', 'That’s Dmytro.'),
  'pryvit-leda': line('Autonoe', 'Приві́т!', 'Hi!'),
  'ty-de': line('Autonoe', 'Ти де?', 'Where are you?'),
} satisfies Record<string, Recording>;

const reused = ['khto', 'de', 'voda', 'syr', 'restoran', 'kit', 'kyt', 'vona', 'ni', 'tut', 'tak', 'try', 'mene-zvaty', 'duzhe-pryiemno'] as const;
type Reused = (typeof reused)[number];

/** All recordings of the page: its own, and those of Anna Ohoiko in lesson 1 that come back. */
const lineRecordings = {
  ...own,
  // Exercise 13 prints the line of the photo scene without its exclamation mark and plays the same recording.
  'tse-kit': line('Autonoe', 'Це кіт.', 'It’s a cat.'),
  ...(Object.fromEntries(reused.map((key) => [key, first[key]])) as Record<Reused, Recording>),
  pryvit: { ...first.pryvit, uk: 'приві́т', en: 'hi' } as Recording,
};
export type Key = keyof typeof lineRecordings;

const url = (key: Key): string => key === 'tse-kit' ? url('tse-kit-cat')
  : `/audio/a1/lesson-0${key in own ? 3 : 1}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ url: url(key), text: lineRecordings[key].uk });
const said = (...keys: Key[]) => keys.map(sound);
const say = (key: Key) => ({ ...sound(key), en: lineRecordings[key].en });
const cards = (...keys: Key[]) => keys.map(say);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [lineRecordings[key].uk, url(key)]));
const takes = {
  'photo': ['khto-tse', 'tse-vira', 'a-tse-khto', 'tse-pavlo', 'a-tse-dmytro', 'ni-tse-ne-dmytro', 'tse-ivan', 'a-de-dmytro', 'vin-tam', 'a-oksana', 'vona-tut'],
  'tail': ['tail-who', 'tse-kit-cat'],
  'selfie': ['try-dva-odyn', 'a-de-kit', 'vin-tam-cat'],
  'door': ['door-nina-knock', 'door-vira-outside', 'door-nina-welcome', 'door-vira-ask', 'door-nina-name', 'door-vira-pleased'],
  'vira': ['vira-vira-introduce', 'vira-you-name', 'vira-vira-pleased', 'vira-you-face', 'vira-vira-pavlo', 'vira-you-dmytro', 'vira-vira-him'],
  'next-ivan': ['next-khto-tse', 'next-tse-ivan'],
  'next-vira': ['a-de-vira', 'vona-tam'],
  'next-pavlo': ['tse-pavlo-question', 'ni-tse-ne-pavlo'],
  'next-de-ivan': ['a-de-ivan', 'vin-tut'],
  'next-oksana': ['tse-oksana', 'next-a-tse-khto'],
  'where-dmytro': ['check-a-de-dmytro', 'check-vin-tut'],
  'your-name': ['friend-asks-name', 'you-give-name'],
} satisfies Record<string, Key[]>;
type Take = keyof typeof takes;

const takeFile = (name: Take) => `conversation-lesson-03-${name}`;
const takeText = (name: Take) => takes[name].map((key) => lineRecordings[key].uk).join(' ');
const conversation = (name: Take): ItemSound => ({ url: `/audio/a1/lesson-03/${takeFile(name)}.mp3`, text: takeText(name) });

/** A whole take names both voices, the first speaker first, as voices.tsv and recordings.tsv do. */
const wholeRecordings = Object.fromEntries((Object.keys(takes) as Take[]).map((name) => [
  takeFile(name),
  { uk: takeText(name), voice: [...new Set(takes[name].map((key) => lineRecordings[key].voice))].join(' and '), source: google },
]));

export const recordings = { ...lineRecordings, ...wholeRecordings };

const turn = (speaker: string, key: Key, translation = lineRecordings[key].en) => [speaker, `{${key}}`, translation];

/* ---------- The six letters: print, hand, one word, Anna Ohoiko's video ---------- */
export const alphabet = ([
  ['П', 'pryvit', 'JksSjjxyW5Y'], ['Р', 'restoran', 'fMGsQ5KPQgg'], ['И', 'try', 'W-1rCu0indE'],
  ['В', 'voda', 'aFcvYfvQ2X4'], ['Х', 'khto', 'vpr58zJSJKc'], ['Д', 'de', 'g4Bh-lqzd48'],
] as [string, Key, string][]).map(([upper, word, video]) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: letterImage(`${upper} ${upper.toLowerCase()}`),
  key_word: lineRecordings[word].uk, note: lineRecordings[word].en, sound: url(word), sound_type: upper === 'И' ? 'vowel' : 'consonant',
}));

/* ---------- Exercises ---------- */
type Option = [text: string, correct: boolean, why: string];
type Media = { kind: 'image'; src: string; alt: string } | { kind: 'audio'; src: string; text: string };
type Extra = { host?: { kind: 'audio'; url: string; label: string; text: string }; option_media?: Media[] };
const ask = (question: string, options: Option[], sounds: ItemSound[], extra: Extra = {}) => ({
  question, options: options.map(([option, correct]) => ({ text: option, correct })), optionWhy: options.map(([, , why]) => why), sounds, ...extra,
});
const hear = (key: Key, label: string): Extra => ({ host: { kind: 'audio', url: url(key), label, text: lineRecordings[key].uk } });
/** A word is heard; the learner finds it among three written words. */
const read = (n: number, key: Key, options: [Key, string][]) =>
  ask('Which word do you hear?', options.map(([option, why]) => [lineRecordings[option].uk, option === key, why]),
    said(key, ...options.map(([option]) => option).filter((option) => option !== key)), hear(key, `word ${n}`));
const gap = (sentence: string, answer: 'и' | 'і', key: Key, y: string, i: string): FillInQuestionProps => ({
  sentence, answer, options: ['и', 'і'], optionWhy: [y, i], mode: 'orthography', sound: sound(key),
});
const byHand = (answer: string, key: Key, alt: string, why: string, others: [string, string][]) => ({
  emoji: letterImage(answer), alt, answer, distractors: others.map(([letter]) => letter), optionWhy: [why, ...others.map(([, reason]) => reason)], sound: sound(key),
});
const unit: Record<Thing, [one: string, more: string]> = { cat: ['cat', 'cats'], whale: ['whale', 'whales'] };
const howMany = (n: number, key: Key, options: [Thing, 1 | 2 | 3, boolean, string][]) => {
  const named = options.map(([name, count, correct, why]) => ({ name, count, correct, why, text: `${['one', 'two', 'three'][count - 1]} ${unit[name][count === 1 ? 0 : 1]}` }));
  return ask('Which picture matches the number?', named.map(({ text, correct, why }) => [text, correct, why]), said(key), {
    ...hear(key, `number ${n}`), option_media: named.map(({ name, count, text }) => ({ kind: 'image', src: picture(name, count), alt: text })),
  });
};
type QuizTake = 'next-ivan' | 'next-vira' | 'next-pavlo' | 'next-de-ivan' | 'next-oksana' | 'where-dmytro' | 'your-name';
/** The correct reply is available on its own in the feedback, and the whole exchange plays once. */
const exchange = (name: QuizTake, question: string, options: Option[], extra?: Extra) =>
  ask(question, options, [conversation(name), sound(takes[name][1])], extra);

/** The learner hears the question before choosing how to give their name. */
const reply = (question: string, label: string, options: [Key, boolean, string][]) =>
  exchange('your-name', question, options.map(([key, correct, why]) => [lineRecordings[key].uk, correct, why]), {
    ...hear('friend-asks-name', label),
    option_media: options.map(([key]) => ({ kind: 'audio', src: url(key), text: lineRecordings[key].uk })),
  });

export const exercises = {
  known: (() => {
    const pairs = ([
      ['pryvit', 'A greeting for friends and family.'],
      ['voda', 'The stress falls on the final а́.'],
      ['kava', 'It’s the word on the café sign in lesson 1.'],
      ['syr', 'The vowel is и.'],
      ['sup', 'Like сир, it has three letters. Here the vowel is у.'],
      ['teatr', 'The two vowels are side by side.'],
      ['metro-word', 'The final о́ carries the stress.'],
      ['restoran', 'Eight letters, and you can read all of them.'],
    ] as [Key, string][]);
    return { pairs: pairs.map(([key, why]) => ({ left: lineRecordings[key].uk, right: lineRecordings[key].en, why })), sounds: byText(...pairs.map(([key]) => key)) };
  })(),
  read: [
    read(1, 'khto', [['kit', '“Cat”. The first letter is к.'], ['khto', 'The word for “who” starts with х.'], ['tut', '“Here”. There’s a т at each end.']]),
    read(2, 'vin', [['vin', '“He”. The first letter is в.'], ['ni', '“No”. Here н comes first.'], ['tam', 'The word for “there” has а in the middle.']]),
    read(3, 'vona', [['voda', '“Water”. The third letter is д.'], ['kava', '“Coffee”. The third letter is в.'], ['vona', '“She”. The third letter is н.']]),
    read(4, 'de', [['ni', '“No”. It begins with н.'], ['de', 'The word for “where” starts with д.'], ['tse', '“This is”. It begins with ц.']]),
    read(5, 'ty', [['try', '“Three”. There’s a р after the т.'], ['ty', 'The word for “you” has just two letters, т and и.'], ['tak', '“Yes”. The vowel is а.']]),
  ],
  gaps: [
    gap('т___', 'и', 'ty', 'ти, “you”', 'The missing vowel has no dot.'),
    gap('в___н', 'і', 'vin', 'The middle letter needs a dot.', 'він, “he”'),
    gap('тр___', 'и', 'try', 'три, “three”', 'The last letter is the same as in ти.'),
    gap('н___', 'і', 'ni', 'The vowel is the same as in він.', 'ні, “no”'),
    gap('с___р', 'и', 'syr', 'сир, “cheese”', 'It’s the same vowel as in три.'),
    gap('к___т', 'і', 'kit', 'There’s a dot over the middle letter.', 'кіт, “cat”'),
  ],
  handLetters: [
    byHand('п', 'pryvit', 'A letter with one rounded arch', 'The arch is round at the top.', [['и', 'The curve of и is at the bottom.'], ['т', 'Handwritten т has three downward strokes.']]),
    byHand('д', 'de', 'An oval with a loop below the line', 'An oval with a loop below the writing line.', [['у', 'Handwritten у is open at the top.'], ['а', 'Handwritten а has the same oval but no loop.']]),
    byHand('в', 'voda', 'A small oval with a tall loop above it', 'A tall loop above a small oval.', [['е', 'Handwritten е only reaches the middle line.'], ['л', 'The point of л just touches the middle line.']]),
    byHand('р', 'restoran', 'A long stroke down below the line, with one arch beside it', 'The first stroke goes below the writing line. The arch comes next.', [['п', 'Handwritten п has the same arch but doesn’t go below the writing line.'], ['х', 'Handwritten х has two curves back to back.']]),
    byHand('и', 'try', 'A letter open at the top and rounded below', 'The curve rests on the writing line.', [['п', 'The arch of п is at the top.'], ['н', 'A bar joins the two sides of н.']]),
  ],
  writeGuide: { letters: letterGuides('П', 'Р', 'И', 'В', 'Х', 'Д'), words: ['він', 'вода', 'привіт'] },
  write: { lines: ['П п', 'Р р', 'И и', 'В в', 'Х х', 'Д д', 'хто', 'він', 'вода', 'привіт'], copy: 'привіт', sounds: said('khto', 'vin', 'voda', 'pryvit') },
  syllables: ([
    ['kit', 1, 'One vowel, і.'], ['pryvit', 2, 'The vowels are и and і.'], ['oksana', 3, 'The vowels are о, а and а.'],
    ['try', 1, 'Only the last letter is a vowel.'], ['odyn', 2, 'The vowels are о and и.', 'one'], ['kateryna', 4, 'Four vowels: а, е, и and а.', 'Kateryna'],
  ] as [Key, number, string, string?][]).map(([key, correct, explanation, translation]) => ({ word: lineRecordings[key].uk, correct, explanation, translation, sound: sound(key) })),
  divide: ([
    ['kava', 'ка́·ва', 'Both syllables end in а.'], ['slovo', 'сло́·во', 'С and л stay together at the start.'],
    ['vira', 'Ві́·ра', 'Each syllable starts with a consonant and ends in a vowel.'], ['nina', 'Ні́·на', 'Both syllables start with the same consonant.'],
    ['olena', 'О·ле́·на', 'The first syllable is a single vowel.'],
  ] as [Key, string, string][]).map(([key, answer, explanation]) => ({ word: lineRecordings[key].uk, answer, explanation, sound: sound(key) })),
  strong: said('pryvit', 'slovo', 'odyn', 'vona', 'kava', 'dmytro'),
  sort: (() => {
    const groups: Record<string, [Key, string][]> = {
      'Він · he': [
        ['ivan', 'Ivan’s name ends in a consonant.'], ['pavlo', 'A man’s name ending in -о.'], ['dmytro', 'Another man’s name ending in -о.'],
        ['kit', 'Кіт is a male cat, and the word ends in a consonant.'],
      ],
      'Вона́ · she': [
        ['vira', 'Vira’s name ends in -а.'], ['oksana', 'Oksana and Vira both have names ending in -а.'], ['nina', 'Nina’s name ends in -а.'],
        ['olena', 'Olena’s name ends in -а too.'],
      ],
    };
    return {
      groups: Object.fromEntries(Object.entries(groups).map(([name, items]) => [name, items.map(([key, why]) => ({ text: lineRecordings[key].uk, why }))])),
      sounds: byText(...Object.values(groups).flat().map(([key]) => key)),
    };
  })(),
  replies: [
    exchange('next-ivan', '**Хто це?**', [['Він там.', false, '“He’s over there” tells you where to look.'], ['Це Іва́н.', true, '“It’s Ivan” tells you who’s in the photo.'], ['Де Іва́н?', false, '“Where’s Ivan?” is another question.']]),
    exchange('next-vira', '**А де Ві́ра?**', [['Вона́ там.', true, '“She’s over there.” Here вона́ refers to Vira.'], ['Він там.', false, 'Він means “he”. The question is about Vira.'], ['Це Ві́ра.', false, '“This is Vira” gives her name. We’re looking for her.']]),
    exchange('next-pavlo', '**Це Павло́?** You recognise Dmytro in the photo.', [['Вона́ тут.', false, 'Вона́ means “she”. The question is about Pavlo.'], ['Ні, це не Дмитро́.', false, 'This rules out Dmytro, the very person you’ve recognised.'], ['Ні, це не Павло́. Це Дмитро́.', true, '“No, that’s not Pavlo.” Then you give the right name.']]),
    exchange('next-de-ivan', '**А де Іва́н?**', [['Він тут.', true, 'In “He’s here”, він refers to Ivan.'], ['Вона́ тут.', false, 'Вона́ means “she”. Ivan is a man.'], ['Хто там?', false, 'This asks who’s there.']]),
    exchange('next-oksana', '**Це Окса́на.** You point to the next face and ask for a name.', [['А де кіт?', false, 'This asks where the cat is.'], ['Ні, це не він.', false, 'This means “No, that’s not him.”'], ['А це хто?', true, '“And who’s this?” Here а means “and”.']]),
  ],
  howMany: [
    howMany(1, 'dva', [['cat', 1, false, 'The word for “one” is оди́н.'], ['cat', 2, true, 'Два means “two”.'], ['cat', 3, false, 'The word for “three” is три.']]),
    howMany(2, 'odyn', [['whale', 1, true, 'Оди́н means “one”.'], ['whale', 2, false, 'For two, you’d hear два.'], ['whale', 3, false, 'For three, you’d hear три.']]),
    howMany(3, 'try', [['whale', 1, false, 'For one, you’d hear оди́н.'], ['cat', 2, false, 'For two, you’d hear два.'], ['whale', 3, true, 'Три means “three”.']]),
    howMany(4, 'odyn', [['cat', 3, false, 'The word for “three” is три.'], ['whale', 2, false, 'The word for “two” is два.'], ['cat', 1, true, 'Оди́н means “one”.']]),
    howMany(5, 'dva', [['whale', 3, false, 'For three, you’d hear три.'], ['whale', 2, true, 'Два means “two”.'], ['cat', 1, false, 'For one, you’d hear оди́н.']]),
  ],
  build: ([['н в і', 'vin'], ['о т х', 'khto'], ['р и т', 'try'], ['а н о в', 'vona'], ['н о и д', 'odyn'], ['о в л о с', 'slovo']] as [string, Key][])
    .map(([scrambled, key]) => ({ scrambled, answer: lineRecordings[key].uk, explanation: lineRecordings[key].en, sound: sound(key) })),
  situations: [
    ask('Someone knocks at your door.', [['Де він?', false, 'This means “Where is he?”'], ['Хто там?', true, '“Who’s there?”'], ['Три, два, оди́н!', false, 'That’s the countdown before a photo.']], said('door-nina-knock')),
    ask('A friend is late. You send a message asking where they are.', [['Ти де?', true, '“Where are you?”'], ['Це ти?', false, '“Is that you?” checks who’s there.'], ['Хто він?', false, '“Who is he?” asks about someone else.']], said('ty-de')),
    ask('Everyone’s ready. You’re about to take the photo.', [['Хто там?', false, '“Who’s there?” is what Nina asked at the door.'], ['Де вона́?', false, 'This means “Where is she?”'], ['Три, два, оди́н!', true, '“Three, two, one!”']], said('try-dva-odyn')),
    ask('Only a tail shows in the photo. You want to know which animal it belongs to.', [['Ти де?', false, 'This asks a friend “Where are you?”'], ['Хто це?', true, 'In Ukrainian, you use хто for animals too.'], ['Він тут.', false, 'This means “He’s here.”']], said('khto-tse')),
    reply('You meet a friend of a friend. Listen to the question. How do you reply?', 'the question', [['you-give-name', true, 'Your name goes straight after these words.'], ['vin-tam', false, '“He’s over there” tells someone where to look.'], ['tse-kit', false, 'This means “It’s a cat.”']]),
  ],
  /** A direction follows the English of a line, so it is read before the next line. */
  talk: ([
    ['Vira', 'vira-vira-introduce'], ['You', 'vira-you-name'],
    ['Vira', 'vira-vira-pleased', 'You point to a face in the group photograph.'],
    ['You', 'vira-you-face'],
    ['Vira', 'vira-vira-pavlo', 'Dmytro’s name is under the photograph too. You point to the next face.'],
    ['You', 'vira-you-dmytro'], ['Vira', 'vira-vira-him'],
  ] as [string, Key, string?][]).map(([speaker, key, direction]) => ({
    speaker, text: lineRecordings[key].uk, translationEn: lineRecordings[key].en + (direction ? ` (${direction})` : ''), audioUrl: url(key),
  })),
  type: ([['де', 'de'], ['ти', 'ty'], ['два', 'dva'], ['хто', 'khto'], ['він', 'vin'], ['привіт', 'pryvit']] as [string, Key][])
    .map(([answer, key], index): TypeWordsItem => ({ prompt: `Word ${index + 1}`, answers: [answer], sound: sound(key) })),
  check: [
    ask('Which word do you hear?', [['вода́', false, 'In the word for “water”, д comes third.'], ['вона́', true, 'In the word for “she”, н comes third.'], ['він', false, 'The word for “he” has only one syllable.']], said('vona'), hear('vona', 'question 1')),
    ask('How many syllables are there in **теа́тр**?', [['one', false, 'The two vowels are side by side. Each has its own syllable.'], ['two', true, 'There’s one syllable for е and one for а.'], ['three', false, 'The final р is a consonant. It doesn’t add a syllable.']], said('teatr')),
    ask('You point to a face in a photo. How do you ask who it is?', [['Хто це?', true, '“Who’s this?”'], ['Ти де?', false, '“Where are you?”'], ['Де він?', false, '“Where is he?”']], said('khto-tse')),
    exchange('where-dmytro', '**А де Дмитро́?** Which answer fits?', [['Вона́ тут.', false, 'Вона́ means “she”. The question is about Dmytro.'], ['Це Дмитро́.', false, 'This gives his name. The question asks where he is.'], ['Він тут.', true, '“He’s here.” Dmytro is a man’s name ending in -о.']]),
    reply('Listen to the question. How would you reply?', 'question 5', [['ni-tse-ne-vin-leda', false, '“No, that’s not him” is about someone else.'], ['try-dva-odyn', false, 'This is the countdown before a photo.'], ['you-give-name', true, '“My name is …” answers the question you heard.']]),
  ],
};
/** The 18 letters of the typing exercise, in the order of a Ukrainian keyboard; more than six keys in a row do not fit on a phone. */
export const keyboard = [['ц', 'у', 'к', 'е', 'н', 'х'], ['і', 'в', 'а', 'п', 'р', 'о'], ['л', 'д', 'с', 'м', 'и', 'т']];

/** The dictionary of the lesson: every new word, the phrases for the ear, and the words that can be read now. */
export const words = {
  new: cards('khto', 'de', 'vin', 'vona', 'ty', 'odyn', 'dva', 'try', 'slovo').map((word) => ({ ...word, en: word.text === lineRecordings.ty.uk ? 'you (informal, one person)' : word.en })),
  ear: [{ ...say('yak-tebe-zvaty'), en: 'What’s your name? (informal)' }, say('mene-zvaty'), say('duzhe-pryiemno')],
  readable: cards('pryvit', 'voda', 'kava', 'syr', 'sup', 'moloko', 'teatr', 'metro-word', 'restoran', 'kyt'),
};

const listed = new Intl.ListFormat('en-GB', { type: 'conjunction' });
const everyRecording = Object.values(lineRecordings);
/** Anna Ohoiko’s pages, by the last part of their address. */
const annaPages: Record<string, string> = {
  'ph-essential/': 'essential words and phrases', 'ph-numbers/': 'numbers', 'ph-needs/': 'basic needs', 'ph-places/': 'places', 'ph-food/': 'food',
  'ph-language/': 'languages', 'animals-in-ukrainian-with-audio/': 'animals', 'episode3/': 'introducing yourself',
};
const annaReads = listed.format(Object.entries(annaPages).map(([page, name]) => {
  const words = new Set(everyRecording.filter(({ source }) => source === anna + page).map(({ en }) => (/^[A-Z]/.test(en) ? `“${en}”` : en)));
  return words.size ? `[${name}](${anna}${page}) (${[...words].join(', ')})` : '';
}).filter(Boolean));

/* ---------- The lesson, in the order of the page ---------- */
export const lesson: Lesson = {
  number: 3,
  title: 'Who is this?',
  subtitle: 'Six more letters and five names',
  description: 'Six more Ukrainian letters, he and she, one, two and three, and how to ask who someone is.',
  everyWordAloud: true,
  linesFirst: true,
  sounds: Object.fromEntries((Object.keys(lineRecordings) as Key[]).map((key) => [key, sound(key)])),
  cover: {
    scene: birds,
    lead: '**Хто це?** Who’s this?',
    text: [
      'Nina’s still at Olena’s. They’re looking through photos on Olena’s phone.',
      'With six more letters, you can read all five names under one of the photos. You can also read a word you’ve been saying since lesson 1.',
    ],
  },
  parts: [
    {
      id: 'letters',
      title: 'Six more letters',
      blocks: [
        { scene: bag },
        { p: 'That word is **приві́т** (“hi”). Four of its six letters are new here — **п**, **р**, **и** and **в**. With **х** and **д** you can also read **хто** (“who”) and **де** (“where”).' },
        { p: '**Р**, **В** and **Х** look like English capitals. **П**, **И** and **Д** have no exact match in English.' },
        { alphabet },
        { table: [
          ['**П п**', 'It looks like the Greek capital pi.'],
          ['**Р р**', 'It’s the P shape at the start of **РЕСТОРАН**.'],
          ['**И и**', 'Very few words begin with this letter.'],
          ['**В в**', 'It looks like a B in **КАВА**, the word on the café sign.'],
          ['**Х х**', 'Both forms look like an X.'],
          ['**Д д**', 'In print, both forms have two small feet. By hand, the small letter looks like an English *g*.'],
        ], head: ['Letter', 'About the letter'] },
        { heading: 'И or і' },
        { p: 'Only the middle letter changes in these two words from lesson 1. In upright print, that letter has a dot in the first word and looks like a backwards N in the second.' },
        { words: [{ ...say('kit'), image: thing('cat') }, { ...say('kyt'), image: thing('whale') }] },
        { p: 'The dotted vowel is in **він** (“he”). The other is at the end of **ти**, a word for “you”.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'match', name: 'Words you know', instruction: 'Tap a word to hear it, then tap its meaning.', ...exercises.known } },
        { exercise: { kind: 'quiz', name: 'Listen and read', instruction: 'Choose the word you hear.', questions: exercises.read } },
        { exercise: { kind: 'fill-in', name: 'И or і', instruction: 'Listen and choose the missing vowel.', items: exercises.gaps } },
        { heading: 'How these six letters are written' },
        { p: 'Small **р** and **д** go below the writing line, and small **в** goes up to the top line. The other three stay between the middle line and the writing line.' },
        { p: 'In italics, some letters look handwritten. Small **п**, **и** and **д** change the most: *п*, *и*, *д*. In some typefaces the tail of italic **д** curls up, in others it loops down. Small **р**, **в** and **х** hardly change: *р*, *в*, *х*. In a book, the words for “hi”, “he” and “where” can look like this: *приві́т*, *він*, *де*.' },
        { guide: exercises.writeGuide },
        { exercise: { kind: 'handwriting', guided: true, name: 'Handwriting practice', instruction: 'Trace the letters and words, then copy the last word.', ...exercises.write } },
        { exercise: { kind: 'picture-to-letter', name: 'Handwritten letters', title: 'Which letter is it?', instruction: 'Choose the matching letter in print.', items: exercises.handLetters } },
      ],
    },
    {
      id: 'syllables',
      title: 'One vowel, one syllable',
      blocks: [
        { p: 'A word has as many syllables as it has vowels. Even with two consonants at the start, **хто** has just one syllable.' },
        { table: [['**хто** who', '1', '**хто**'], ['**вода́** water', '2', '**во · да́**'], ['**молоко́** milk', '3', '**мо · ло · ко́**']], head: ['Word', 'Vowels', 'Syllables'] },
        { p: 'In the words for “water” and “milk”, each consonant between two vowels starts a new syllable.' },
        { p: '**Рестора́н** has eight letters but only three vowels, so it has three syllables.' },
        { p: 'In Ukrainian, “word” is **сло́во**.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'syllables', name: 'How many syllables?', instruction: 'Listen and count the syllables.', items: exercises.syllables, maxCount: 4 } },
        { exercise: { kind: 'divide', name: 'Syllable by syllable', instruction: 'Tap between the letters to divide each word into syllables.', items: exercises.divide } },
        { exercise: { kind: 'stress', name: 'Word stress', instruction: 'Listen and choose the stressed vowel.', sounds: exercises.strong } },
      ],
    },
    {
      id: 'main-text',
      title: 'Who’s in the photo?',
      blocks: [
        { scene: lens },
        { p: 'Olena opens the group photo. Underneath are five names — **Ві́ра**, **Павло́**, **Іва́н**, **Дмитро́** and **Окса́на**. Nina can read them. The faces are another matter.' },
        { table: [
          turn('Nina', 'khto-tse'),
          turn('Olena', 'tse-vira'),
          turn('Nina', 'a-tse-khto'),
          turn('Olena', 'tse-pavlo'),
          turn('Nina', 'a-tse-dmytro'),
          turn('Olena', 'ni-tse-ne-dmytro', 'No, that’s not Dmytro. (Olena points to Ivan.)'),
          turn('Olena', 'tse-ivan'),
          turn('Nina', 'a-de-dmytro'),
          turn('Olena', 'vin-tam'),
          turn('Nina', 'a-oksana'),
          turn('Olena', 'vona-tut'),
        ], conversation: conversation('photo') },
        { p: 'Dmytro’s right at the back, behind someone’s hat. Oksana’s at the front. So that’s who Olena’s dad mistook Nina for in lesson 2.' },
        { p: 'Nina spots a tail at the edge of the next photo.' },
        { table: [turn('Nina', 'tail-who'), turn('Olena', 'tse-kit-cat')], conversation: conversation('tail') },
        { p: 'The rest of him is out of the picture.' },
      ],
    },
    {
      id: 'people',
      title: 'Who and where',
      blocks: [
        { p: 'Nina asks **Хто це?** about the first face and **А це хто?** about the next. **Де** means “where”. In Olena’s reply, **Він там** (“He’s over there”), there’s no separate word for “is”.' },
        { p: '**Він** means “he” and **вона́** means “she”. The end of a name is often a clue. Many women’s names end in **-а**, like **Ві́ра** and **Окса́на**. Many men’s names end in a consonant, like **Іва́н**, or in **-о**, like **Павло́** and **Дмитро́**.' },
        { p: 'In **Ні, це не Дмитро́**, **ні** means “no” and **не** means “not”.' },
        { p: 'Nina says **А це хто?** about the tail as well. In Ukrainian, you use **хто** for animals too. **Кіт** is a male cat, so he’s **він**.' },
        { words: [{ ...say('kit'), image: picture('cat', 1) }] },
        { heading: 'Exercises' },
        { exercise: { kind: 'sort', name: 'He or she?', instruction: 'Tap a word to hear it, then choose “he” or “she”.', ...exercises.sort } },
        { exercise: { kind: 'quiz', name: 'What comes next?', instruction: 'Choose the reply that fits.', questions: exercises.replies } },
      ],
    },
    {
      id: 'numbers',
      title: 'One, two, three',
      blocks: [
        { scene: sheep },
        { p: '**Оди́н** means “one”, **два** means “two” and **три** means “three”. These are the words for counting. In a phrase such as “two cats”, some words change their form. That comes later in the course.' },
        { p: 'Olena wants a photo of the three of them. The cat’s on a chair beside Nina. Olena holds the phone at arm’s length and counts down.' },
        { table: [turn('Olena', 'try-dva-odyn')] },
        { p: 'There are two smiles in the picture and an empty chair.' },
        { table: [turn('Nina', 'a-de-kit'), turn('Olena', 'vin-tam-cat')], conversation: conversation('selfie') },
        { p: 'He’s under the table, with his back to both of them.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'How many?', instruction: 'Choose the picture that matches the number you hear.', questions: exercises.howMany } },
        { exercise: { kind: 'anagram', name: 'Build the word', instruction: 'Listen and put the letters in order.', items: exercises.build } },
      ],
    },
    {
      id: 'door',
      title: 'Who’s there?',
      blocks: [
        { scene: letterBird },
        { p: 'Vira, the first person Nina asked about in the photo, is coming over too. She’s late, so Olena sends her a message.' },
        { table: [turn('Olena', 'pryvit-leda'), turn('Olena', 'ty-de')] },
        { p: '**Ти** is the informal “you” for one person, often a friend or someone in the family.' },
        { p: 'Vira doesn’t write back. Then there’s a knock at the door. When someone knocks, you can ask **Хто там?** (“Who’s there?”).' },
        { p: 'Vira will ask Nina’s name with **Як тебе́ зва́ти?** (“What’s your name?”). It’s the informal question, the kind friends of friends ask each other. Lesson 1 has a more formal one, the kind you might ask a stranger. Either way, the answer starts with {mene-zvaty} and your name comes next. You also know **Ду́же приє́мно!** (“Nice to meet you!”) from lesson 1.' },
        { p: 'You can read the first three lines of this conversation yourself. The last three have some letters that come later in the course. For now, it’s enough to recognise those lines by ear.' },
        { p: 'Nina answers the knock. She knows Vira from the photograph. Vira has never seen Nina before.' },
        { table: [turn('Nina', 'door-nina-knock'), turn('Vira', 'door-vira-outside')] },
        { p: 'Nina opens the door.' },
        { table: [turn('Nina', 'door-nina-welcome'), turn('Vira', 'door-vira-ask'), turn('Nina', 'door-nina-name'), turn('Vira', 'door-vira-pleased')], conversation: conversation('door') },
        { p: 'Now it’s your turn to meet Vira, at Olena’s table. She’ll give you her own name before she asks for yours. You’ll ask her about the group photograph too. If you guess a man’s name and you’re right, she’ll use the second line.' },
        { table: [['{vira-vira-introduce}', 'Hi! I’m Vira. What’s your name?'], ['{vira-vira-him}', 'Yes, that’s him.']] },
        { p: 'English has “him” in the second line. Ukrainian uses **він**, the word for “he”.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'What do you say?', instruction: 'Choose what you’d say in each situation.', questions: exercises.situations } },
        { exercise: { kind: 'talk', name: 'You and Vira', instruction: 'You’re visiting Olena. Vira sits down beside you at the table. You’ve never met. Give your own name. Ask about one face in the group photograph, then guess the next.', title: 'Meeting Vira at Olena’s', exchanges: exercises.talk, conversation: conversation('vira') } },
        { exercise: { kind: 'type', name: 'Spelling', instruction: 'Type the word you hear without the stress mark.', items: exercises.type, rows: keyboard } },
      ],
    },
    {
      id: 'words',
      title: 'Words from this lesson',
      blocks: [
        { heading: 'New words' },
        { list: words.new, columns: 2 },
        { heading: 'By ear' },
        { list: words.ear },
        { heading: 'Words you can now read' },
        { list: words.readable, columns: 2 },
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
  credits: {
    title: 'Voices and pictures',
    text: [
      `The conversations, most of the sentences, the names and the words for “word”, “not”, “theatre” and “metro” use five computer-made voices from [Google Gemini](${google}). Gacrux reads Nina, Autonoe reads Olena and Achernar reads Vira. Leda reads the friend in the exercises and the single words and names. Puck reads your lines.`,
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the other words. They come from her free recordings about ${annaReads}. The [letter videos](${anna}ukrainian-alphabet/) are hers too.`,
      'Learn Ukrainian provided the illustrations and handwriting.',
      `The birds under the umbrella are based on [a Petrykivka painting](${museum}en/collections/panno-buket-kvitiv-petrykivskyy-rozpys) by Liubov Davydenko. The flower under the lens comes from [a towel](${museum}collections/rushnyk-tkanyy-krolevetskyy-136419) woven by Valentyna Hetsevych in Krolevets.`,
      `Three designs come from the Ivan Honchar Museum in Kyiv. The bag of letters was inspired by [a shoulder bag](${honchar}3006) from Chernivtsi. The sheep are modelled on [a toy whistle](${honchar}1275) by Kupriian Nechyporuk. The bird carrying a letter comes from [a painting](${honchar}2066) by Halyna Kalenchenko.`,
      'Our drawings and handwriting are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
