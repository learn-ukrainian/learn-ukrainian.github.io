import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import type { TypeWordsItem } from '../../../../components/TypeWords';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { house, picture, view } from './pictures';
import { chest } from './scenes';

/**
 * Lesson 2, “This is…”: the letters Н, І, Е, С, Ц and Л. Every Ukrainian string of the page is in this file.
 * The lesson test checks that every Ukrainian word can be heard somewhere on the page.
 */
const anna = 'https://www.ukrainianlessons.com/';
const honchar = 'https://honchar.org.ua/collections/detail/';
type Computer = 'computer-Leda' | 'computer-Autonoe' | 'computer-Achernar' | 'computer-Gacrux' | 'computer-Puck';
type Voice = 'anna' | 'podorozhi' | Computer;
interface Recording { uk: string; en: string; voice: Voice; source: string }
const by = (voice: Voice, base: string) => (uk: string, en: string, source: string): Recording =>
  ({ uk, en, voice, source: base + source });
const ohoiko = by('anna', anna);
/** What Anna Ohoiko has not recorded alone: see docs/runbooks/computer-voice.md. */
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const line = (voice: Computer) => (uk: string, en: string): Recording => ({ uk, en, voice, source: gemini });
const leda = line('computer-Leda');
const olena = line('computer-Autonoe');
const stranger = line('computer-Achernar');
const nina = line('computer-Gacrux');
const dad = line('computer-Puck');

/** The key is the file name in site/public/audio/a1/lesson-02. */
export const own = {
  tse: ohoiko('це', 'this', 'ph-language/'),
  tam: ohoiko('там', 'there', 'ph-places/'),
  selo: ohoiko('село́', 'village', 'ph-places/'),
  lito: ohoiko('лі́то', 'summer', 'vocabulary-seasons/'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential/'),
  'bud-laska': ohoiko('Будь ла́ска!', 'Please', 'ph-essential/'),
  'you-are-welcome': ohoiko('Будь ла́ска!', 'You’re welcome!', 'ph-essential/'),
  // Exercises 7 and 16 tell these two apart by ear, so one speaker says both.
  ne: leda('не', 'not'),
  ni: leda('ні', 'no'),
  mak: leda('мак', 'poppy'),
  kino: leda('кіно́', 'cinema'),
  tsina: leda('ціна́', 'price'),
  nina: leda('Ні́на', 'Nina'),
  olena: leda('Оле́на', 'Olena'),
  oksana: leda('Окса́на', 'Oksana'),
  a: leda('а', 'and'),
  'metro-word': leda('метро́', 'metro'),
  // Five lines of a free course, whole and unchanged, as its licence asks. The page does not write them down.
  podorozhi: by('podorozhi', 'https://podorozhiua.com/')('Оди́н. Це метро́. Два. Я Окса́на. До́брого дня! Три. Це банк. Чоти́ри. Приві́т! Я Лука. П’ять. Це о́пера.', 'five short lines', '1-0/1-3m/'),
  // The conversations. Olena is Autonoe, Nina is Gacrux and Dad is Puck. Each line is cut from the take of its whole conversation.
  'hall-nina-voice': nina('Це ма́ма?', 'Is that your mum?'),
  'hall-olena-confirm': olena('Так, це ма́ма.', 'Yes, that’s Mum.'),
  'guest-dad-guess': dad('Це Окса́на?', 'Is that Oksana?'),
  'guest-olena-correct': olena('Ні, це не Окса́на. Це Ні́на.', 'No, it’s not Oksana. It’s Nina.'),
  'juice-nina-juice': nina('Це сік?', 'Is this juice?'),
  'juice-olena-juice': olena('Так, це сік.', 'Yes, it’s juice.'),
  'poppy-nina-first-parcel': nina('Тут мак?', 'Is this the poppy one?'),
  'poppy-olena-village': olena('Ні, тут село́.', 'No, that’s the village one.'),
  'poppy-nina-next-parcel': nina('А тут?', 'And this one?'),
  'poppy-olena-poppy': olena('Так, тут мак!', 'Yes, that’s the poppy one!'),
  'back-door-nina-noise': nina('Це кіт?', 'Is that the cat?'),
  'back-door-olena-dad': olena('Ні, це не кіт. Це та́то!', 'No, it’s not the cat. It’s Dad!'),
  'cat-nina-find-cat': nina('А кіт тут?', 'Is the cat in here?'),
  'cat-olena-window': olena('Ні, там.', 'No, he’s out there.'),
  'olena-hi': olena('Приві́т!', 'Hi!'),
  'guest-hi': nina('Приві́т!', 'Hi!'),
  'olena-juice': olena('Сік?', 'Juice?'),
  'you-yes-please': nina('Так, будь ла́ска!', 'Yes, please!'),
  'guest-thanks': nina('Дя́кую!', 'Thank you!'),
  'olena-offer': olena('Будь ла́ска!', 'You’re welcome!'),
  // At the door Achernar is a woman with heavy bags. Gacrux is the learner, as at Olena’s table.
  'welcome-thanks': stranger('Дя́кую!', 'Thank you!'),
  'welcome-reply': nina('Будь ла́ска!', 'You’re welcome!'),
  // The captions of the pictures, and the sentences of the explanations and the exercises.
  'olena-this-is-mum': leda('Це ма́ма, а це та́то.', 'This is Mum, and this is Dad.'),
  'olena-mum-is-here': leda('Ма́ма тут, а та́то там.', 'Mum’s here and Dad’s over there.'),
  'olena-and-nina': leda('Це Оле́на, а це Ні́на.', 'This is Olena, and this is Nina.'),
  'this-is-oksana': dad('Це Окса́на.', 'That’s Oksana.'),
  'not-oksana': leda('не Окса́на', 'not Oksana'),
  'mum-photo': leda('Це ма́ма.', 'This is Mum.'),
  'mum-here-whole': leda('ма́ма тут', 'Mum’s here.'),
  'dad-there': leda('Та́то там.', 'Dad’s over there.'),
  cat: leda('Це кіт.', 'This is a cat.'),
  juice: leda('Це сік.', 'This is juice.'),
  'a-poppy': leda('Це мак.', 'This is a poppy.'),
  'a-village': leda('Це село́.', 'This is a village.'),
  'a-cinema': leda('Це кіно́.', 'This is a cinema.'),
  'yes-cat': leda('Так, це кіт.', 'Yes, it’s the cat.'),
  // Olena’s answer from the back door, alone.
  'no-not-cat': olena('Ні, це не кіт.', 'No, it’s not the cat.'),
  'no-not-poppy': leda('Ні, це не мак.', 'No, it’s not a poppy.'),
  'not-juice': leda('Це не сік.', 'This isn’t juice.'),
  'no-nina': leda('Ні, це Ні́на.', 'No, this is Nina.'),
  'dad-not-here': leda('Та́то не тут.', 'Dad isn’t here.'),
  'no-cat-there': leda('Ні, кіт там.', 'No, the cat is there.'),
  'no-a-cat': leda('Ні, це кіт.', 'No, this is a cat.'),
  'not-cat': leda('Це не кіт.', 'This isn’t a cat.'),
  'juice-please': leda('Сік, будь ла́ска.', 'Juice, please.'),
} satisfies Record<string, Recording>;

/** Recordings of Anna Ohoiko in lesson 1 that come back. */
const reused = ['mama', 'tato', 'tak', 'pryvit', 'tut', 'kit', 'sik', 'bank'] as const;
type Reused = (typeof reused)[number];

const wordsAndLines = {
  ...own,
  ...(Object.fromEntries(reused.map((key) => [key, first[key]])) as Record<Reused, Recording>),
};
export type Key = keyof typeof wordsAndLines;

const url = (key: Key) => `/audio/a1/lesson-0${key in own ? 2 : 1}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ url: url(key), text: wordsAndLines[key].uk });
const said = (...keys: Key[]) => keys.map(sound);
const say = (key: Key) => ({ ...sound(key), en: wordsAndLines[key].en });
const cards = (...keys: Key[]) => keys.map(say);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [wordsAndLines[key].uk, url(key)]));

/** The line under a picture, with its English. */
const caption = (key: Key) => `**${wordsAndLines[key].uk}** ${wordsAndLines[key].en}`;

/** The whole take and its cuts share one order. Its credit names each voice once, the first speaker first. */
const scene = (name: string, turns: [string, Key, string?][]) => {
  const file = `conversation-lesson-02-${name}`;
  const text = turns.map(([, key]) => wordsAndLines[key].uk).join(' ');
  const voice = [...new Set(turns.map(([, key]) => wordsAndLines[key].voice))].join(' and ');
  return {
    turns,
    table: turns.map(([speaker, key, action = '']) => [speaker, `{${key}}`, action + wordsAndLines[key].en]),
    conversation: { url: `/audio/a1/lesson-02/${file}.mp3`, text },
    recording: { [file]: { uk: text, source: gemini, voice } },
  };
};

const hall = scene('hall', [['Nina', 'hall-nina-voice'], ['Olena', 'hall-olena-confirm']]);
const guest = scene('guest', [['Dad', 'guest-dad-guess'], ['Olena', 'guest-olena-correct']]);
const juice = scene('juice', [['Nina', 'juice-nina-juice'], ['Olena', 'juice-olena-juice']]);
const poppy = scene('poppy', [
  ['Nina', 'poppy-nina-first-parcel'], ['Olena', 'poppy-olena-village'], ['Nina', 'poppy-nina-next-parcel'], ['Olena', 'poppy-olena-poppy'],
]);
const backDoor = scene('back-door', [['Nina', 'back-door-nina-noise'], ['Olena', 'back-door-olena-dad']]);
const cat = scene('cat', [
  ['Nina', 'cat-nina-find-cat'], ['Olena', 'cat-olena-window', '(pointing through the window at the bench in the garden) '],
]);
const glass = scene('glass-of-juice', [
  ['Olena', 'olena-hi'], ['You', 'guest-hi'], ['Olena', 'olena-juice', '(pointing at the jug) '], ['You', 'you-yes-please'],
  ['You', 'guest-thanks', '(taking the glass) '], ['Olena', 'olena-offer'],
]);
const welcome = scene('welcome', [['Someone', 'welcome-thanks'], ['You', 'welcome-reply']]);

export const recordings = {
  ...wordsAndLines,
  ...hall.recording, ...guest.recording, ...juice.recording, ...poppy.recording,
  ...backDoor.recording, ...cat.recording, ...glass.recording, ...welcome.recording,
};

/* ---------- The six letters: print, hand, one word, Anna Ohoiko's video ---------- */
export const alphabet = ([
  ['Н', 'nina', 'vNUfiKHPYaU'], ['І', 'kit', 'Z9TH0H4ShGo'], ['Е', 'olena', 'KFlsroBW0dk'],
  ['С', 'sik', '7UsFBgSL91E'], ['Ц', 'tse', 'u44eCjR2Oz8'], ['Л', 'selo', 'v6-3Xg52Buk'],
] as [string, Key, string][]).map(([upper, word, video]) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: letterImage(`${upper} ${upper.toLowerCase()}`),
  key_word: recordings[word].uk, note: recordings[word].en, sound: url(word),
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
const gap = (sentence: string, answer: 'е' | 'і', key: Key, consonant: 'hard' | 'soft'): FillInQuestionProps => ({
  sentence, answer, options: ['е', 'і'], mode: 'orthography', sound: sound(key), explanation: `${recordings[key].uk} (“${recordings[key].en}”) starts with a ${consonant} consonant.`,
});
const fits = (src: string, alt: string, key: Key, options: Option[]) =>
  ask('Which sentence fits the picture?', options, said(key), { image: { src, alt } });
/** One recording answers all three questions. The names of the two places have letters that come later, so they are only heard. */
const inTheCity = (question: string, key: Key, options: Option[], hidden = false) =>
  ask(question, options, [hidden ? { ...sound(key), text: '' } : sound(key)], hear('podorozhi', 'five short lines'));
/** The learner knows these phrases by ear and can’t read all their letters yet, so each choice has its own player. */
const reply = (question: string, options: [Key, string, boolean, string][], extra: Extra = {}) =>
  ask(question, options.map(([, text, correct, why]) => [text, correct, why]), said(options.find(([, , correct]) => correct)![0]), {
    ...extra, option_media: options.map(([key]) => ({ kind: 'audio', src: url(key) })),
  });
const NOTE = { thanks: 'Дя́кую! is “Thank you!”', hi: 'Приві́т! is “Hi!”' };

export const exercises = {
  known: (() => {
    const pairs = ([
      ['mama', 'mum', 'ма́ма is “mum”.'], ['tato', 'dad', 'та́то is “dad”.'], ['tut', 'here', 'тут is the place where you are.'],
      ['tam', 'there', 'там is a place further away.'], ['tak', 'yes', 'так is “yes”.'], ['a', 'and, but', 'а moves from one person or thing to the next.'],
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
      ['kino', 'кіно́ means “cinema”. It begins with К. The word you heard begins with С.'],
      ['selo', 'село́ means “village”. It starts with the same letter as the word for “juice”.'],
      ['tato', 'та́то means “dad”. The stress falls on the first syllable. You heard it on the last.'],
    ]),
    read(3, 'olena', [
      ['oksana', 'In Окса́на, С comes just before the stressed vowel.'], ['nina', 'Ні́на begins with Н and has only two syllables.'],
      ['olena', 'In Оле́на, Л comes just before the stressed vowel.'],
    ]),
    read(4, 'kit', [['mak', 'мак ends in К.'], ['kit', 'кіт ends in Т.'], ['sik', 'сік ends in К.']]),
    read(5, 'kino', [['kino', 'кіно́ begins with К.'], ['selo', 'село́ begins with С.'], ['nina', 'Ні́на ends in А. The word you heard ends in О.']]),
  ],
  build: ([['і к т', 'kit'], ['к с і', 'sik'], ['а м к', 'mak'], ['о і к н', 'kino'], ['л о с е', 'selo']] as [string, Key][])
    .map(([scrambled, key]) => ({ scrambled, answer: recordings[key].uk, explanation: recordings[key].en, sound: sound(key) })),
  strong: said('nina', 'kino', 'tato', 'olena', 'selo', 'oksana'),
  sort: (() => {
    const groups: Record<string, [Key, string][]> = {
      Hard: [['ne', 'Н before е is hard.'], ['tse', 'Ц before е is hard.'], ['selo', 'С before е is hard.'],
        ['olena', 'Оле́на begins with a vowel, so Л is its first consonant. Л before е is hard.']],
      Soft: [['nina', 'Н before і is soft.'], ['tsina', 'Ц before і is soft.'], ['sik', 'С before і is soft.'], ['lito', 'Л before і is soft.']],
    };
    return {
      groups: Object.fromEntries(Object.entries(groups).map(([name, words]) => [name, words.map(([key, why]) => ({ text: wordsAndLines[key].uk, why }))])),
      sounds: byText(...Object.values(groups).flat().map(([key]) => key)),
    };
  })(),
  gaps: [
    gap('н___', 'і', 'ni', 'soft'), gap('с___к', 'і', 'sik', 'soft'), gap('ц___', 'е', 'tse', 'hard'),
    gap('л___то', 'і', 'lito', 'soft'), gap('н___', 'е', 'ne', 'hard'), gap('с___ло́', 'е', 'selo', 'hard'),
  ],
  pictures: [
    fits(picture('cat'), 'An animal with whiskers, two pointed ears and a long tail', 'cat',
      [['Це кіт.', true, 'кіт is a cat.'], ['Це сік.', false, 'сік is juice.'], ['Це мак.', false, 'мак is a poppy.']]),
    fits(picture('juice'), 'A full glass with a straw and a slice of orange', 'juice', [
      ['Це не сік.', false, 'With не, the sentence means “This isn’t juice.”'], ['Це сік.', true, 'сік means “juice”, which is what’s in the glass.'],
      ['Це село́.', false, 'село́ means “village”.'],
    ]),
    ask('Nina hears scraping outside and asks **Це кіт?** What does Olena say first?', [
      ['Так, це кіт.', false, 'That says the noise is the cat. Olena can see that it isn’t.'],
      ['Ні, це не кіт.', true, '“No, it’s not the cat.” Olena can see who’s really out there.'],
      ['Ні, це не мак.', false, 'That says “No, it’s not a poppy.” Nina didn’t ask about a poppy.'],
    ], said('no-not-cat', 'back-door-nina-noise'), { image: {
      src: view('door'), alt: 'Nina and Olena at a table beside the back door. Olena can see through the window to the step, where there are muddy boots. Nina can only see the door.',
    } }),
    fits(picture('village'), 'Three white cottages with thatched roofs among green hills', 'a-village',
      [['Це кіно́.', false, 'кіно́ is a cinema.'], ['Це мак.', false, 'мак is a flower.'], ['Це село́.', true, 'село́ is a village.']]),
  ],
  niOrNe: [
    ask('This isn’t juice. **Це … сік.**', [['ні', false, 'ні means “no”. Here we need “not”.'], ['не', true, 'не goes just before the word for “juice”.']], said('not-juice')),
    ask('No, this is Nina. **…, це Ні́на.**', [['Ні', true, 'Ні is the answer “no”.'], ['Не', false, 'Не means “not”. Here the speaker is answering “no”.']], said('no-nina')),
    ask('Dad isn’t here. **Та́то … тут.**', [['не', true, 'не before тут gives “not here”.'], ['ні', false, 'ні would answer a question with “no”.']], said('dad-not-here')),
    ask('No, the cat is there. **…, кіт там.**', [['Не', false, 'Не means “not”. Here the speaker answers “no”.'], ['Ні', true, 'Ні means “no”. The rest tells us where the cat is.']], said('no-cat-there')),
  ],
  evening: [
    ask('Who’s close by in the picture of the house?', [['ма́ма', true, 'Ма́ма тут. Mum’s here.'], ['та́то', false, 'Та́то там. Dad’s over there.']], said('mum-here-whole', 'dad-there')),
    ask('Which word is under the picture of Nina’s drink?', [['кіт', false, 'кіт is a cat, not a drink.'], ['сік', true, 'сік is “juice”. Nina has poured herself a glass.']], said('sik')),
    ask('Who’s asleep outside?', [
      ['та́то', false, 'Dad’s outside too, but he’s standing at the garden gate.'], ['ма́ма', false, 'Mum’s in the room beside the hall.'],
      ['кіт', true, 'Ні, там. Olena points at the bench, and there he is.'],
    ], said('kit')),
  ],
  city: [
    inTheCity('Which place comes after **це** in the first line?', 'metro-word', [
      ['the metro', true, 'The first line names the metro.'], ['a museum', false, 'You heard the name of the underground railway.'], ['a theatre', false, 'The speaker names a way to travel round the city.'],
    ], true),
    inTheCity('What’s the woman’s name in the second line?', 'oksana', [
      ['Оле́на', false, 'Her name has С in the middle.'], ['Окса́на', true, 'Окса́на is the only name here with С in the middle.'], ['Ні́на', false, 'Her name begins with О.'],
    ]),
    inTheCity('Which place comes in line three?', 'bank', [
      ['a pharmacy', false, 'The speaker names a place to keep money.'], ['a school', false, 'This place has more to do with money than with lessons.'], ['a bank', true, 'The word you heard means “bank”.'],
    ], true),
  ],
  situations: [
    reply('Someone has just given you a glass of juice.', [['diakuiu', 'Дя́кую!', true, NOTE.thanks], ['pryvit', 'Приві́т!', false, 'Приві́т! is a greeting.'], ['ni', 'Ні.', false, 'Ні is “no”.']]),
    reply('Someone has just thanked you.', [
      ['tak', 'Так.', false, 'Так is “yes”.'], ['you-are-welcome', 'Будь ла́ска!', true, 'Будь ла́ска! is “You’re welcome!”'], ['diakuiu', 'Дя́кую!', false, 'Дя́кую! is what the other person said.'],
    ]),
    reply('How do you greet a friend at your door?', [
      ['diakuiu', 'Дя́кую!', false, NOTE.thanks], ['bud-laska', 'Будь ла́ска!', false, 'Будь ла́ска! is “please” or “you’re welcome”, not a greeting.'], ['pryvit', 'Приві́т!', true, NOTE.hi],
    ]),
  ],
  talk: glass.turns.map(([speaker, key, action = '']) => ({
    speaker, text: recordings[key].uk, translationEn: action + recordings[key].en, audioUrl: url(key),
  })),
  writeGuide: { letters: letterGuides('І', 'Л', 'Ц', 'Н', 'С', 'Е'), words: ['кіт', 'це', 'село'] },
  write: {
    lines: ['І і', 'Л л', 'Ц ц', 'Н н', 'С с', 'Е е', 'сік', 'кіт', 'це', 'село', 'Ніна'], copy: 'Ніна',
    sounds: said('sik', 'kit', 'tse', 'selo', 'nina'),
  },
  type: (['tse', 'ni', 'tam', 'sik', 'kit', 'selo'] as const).map((key, index): TypeWordsItem =>
    ({ prompt: `Word ${index + 1}`, answers: [recordings[key].uk.replace('\u0301', '')], sound: sound(key) })),
  check: [
    ask('Which name is Nina?', [['Ні́на', true, 'Н is the N of Nina.'], ['Оле́на', false, 'This is Olena.'], ['Окса́на', false, 'This is Oksana.']], said('nina')),
    ask('In which word is **С** soft?', [['село́', false, 'Before е it’s hard.'], ['сік', true, 'Before і it’s soft.']], said('sik')),
    ask('Which sentence means “This isn’t a cat”?', [
      ['Ні, це кіт.', false, 'This says “No, this is a cat.”'], ['Це кіт?', false, 'This asks “Is this a cat?”'], ['Це не кіт.', true, 'не before кіт gives “not a cat”.'],
    ], said('not-cat')),
    ask('Which word do you hear?', [
      ['не', true, 'The vowel is е, so the first consonant is hard.'], ['ні', false, 'With і the first consonant would be soft. You heard the hard one.'],
    ], said('ne'), hear('ne', 'question 4')),
    reply('You hold the door for a woman with heavy bags. She says **Дя́кую!** How would you reply?', [
      ['pryvit', 'Приві́т!', false, NOTE.hi], ['welcome-reply', 'Будь ла́ска!', true, 'Будь ла́ска! is “You’re welcome!”'],
      ['diakuiu', 'Дя́кую!', false, 'You’d be saying “thank you” back. They’ve just thanked you.'],
    ], hear('welcome-thanks', 'question 5')),
  ],
};
/** The letters of the typing exercise and a few more, in the order of a Ukrainian keyboard. */
export const keyboard = [['ц', 'у', 'к', 'е', 'н'], ['і', 'а', 'о', 'л'], ['с', 'м', 'т']];

export const words = {
  use: cards('tse', 'sik', 'ni', 'kit', 'ne', 'tam', 'a', 'diakuiu', 'bud-laska').map((word) => ({ ...word, en: ({
    [recordings.a.uk]: 'and, but', [recordings['bud-laska'].uk]: 'Please / You’re welcome',
  } as Record<string, string>)[word.text] ?? word.en })),
  recognise: cards('selo', 'mak', 'kino', 'lito', 'tsina'),
};

const listed = new Intl.ListFormat('en-GB', { type: 'conjunction' });
const named = (en: string) => en.replace(/^(and|not|no|yes|here|there|Please|this.*|.*[!/].*)$/, '“$1”');
/** Anna Ohoiko’s pages, by the last part of their address. */
const annaPages: Record<string, string> = {
  'ph-essential/': 'essential words and phrases', 'ph-places/': 'places', 'ph-food/': 'food', 'ph-language/': 'language', 'ph-numbers/': 'numbers',
  'vocabulary-family/': 'family', 'vocabulary-seasons/': 'the seasons', 'animals-in-ukrainian-with-audio/': 'animals',
};
const annaReads = listed.format(Object.entries(annaPages).flatMap(([page, name]) => {
  const words = (Object.values(wordsAndLines) as Recording[]).filter(({ source }) => source === anna + page).map(({ en }) => named(en));
  return words.length ? [`[${name}](${anna}${page}) (${words.join(', ')})`] : [];
}));

const ledaWords = ['ne', 'ni', 'a', 'mak', 'kino', 'tsina', 'metro-word', 'nina', 'olena', 'oksana'] as const;

/* ---------- The lesson, in the order of the page ---------- */
export const lesson: Lesson = {
  number: 2,
  everyWordAloud: true,
  linesFirst: true,
  title: 'This is…',
  subtitle: 'Six letters and the sounds they make',
  description: 'Six more Ukrainian letters, how to say what something is and isn’t, and how to take a glass of juice politely.',
  cover: {
    scene: chest,
    lead: '**Це кіт.** This is a cat.',
    text: ['Nina’s visiting Olena for the first time. There’s juice on the table and a cat on the painted chest.'],
  },
  parts: [
    {
      id: 'at-olenas',
      title: 'At Olena’s',
      blocks: [
        { p: '**це** is “this”, though English often says “that” or “it” instead. Ukrainian needs no word for “is” here, and none for “a” or “the”. So **Це кіт** (“This is a cat”) and **Ма́ма тут** (“Mum is here”) are whole sentences.' },
        { p: '**тут** is “here” and **там** is “there”, further away.' },
        { p: '**а** moves from one person or thing to the next. In English it’s usually “and”, sometimes “but”. There’s a different word for “and” in “Mum and Dad”. You’ll meet it in lesson 4.' },
        { p: 'In Olena’s hall, Nina has stopped to look at a photograph. The line under it uses **а** to move from Mum to Dad.' },
        { pictures: [{ src: view('photograph'), alt: 'A framed photograph of a woman in red and a man with a beard', caption: caption('olena-this-is-mum') }] },
        { p: 'A woman calls from the next room. Nina can’t see who it is.' },
        { table: hall.table, conversation: hall.conversation },
        { p: 'Here’s the house without its front wall. The girls are in the hall and Mum’s in the next room. Dad’s a long way off, at the garden gate.' },
        { scene: house },
        { p: caption('olena-mum-is-here') },
        { p: 'Here **а** compares where the two of them are.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'match', name: 'Words you’ve met', instruction: 'Tap each word to hear it, then tap its meaning.', ...exercises.known } },
      ],
    },
    {
      id: 'letters',
      title: 'Six letters',
      blocks: [
        { p: 'Olena has two friends, Nina and Oksana.' },
        { words: cards('nina', 'olena', 'oksana') },
        { p: 'You saw **Н**, **І**, **Е** and **С** in lesson 1. Two of these letters can be misleading. **Н** is the N in Nina, and **С** is the S in Oksana. **І** is the first vowel in **Ні́на**.' },
        { p: 'The other two letters are **Л** and **Ц**. **Л** is the L in Olena, and **Е** comes just after it in **Оле́на**. **Ц** begins the word **це** and has a small tail at the bottom right.' },
        { alphabet },
        { p: 'In italics, *н*, *і*, *е* and *с* lean but keep their printed shapes. *ц* becomes round and *л* often gets a pointed top, much like their handwritten forms: *це*, *село́*.' },
        { heading: 'Five words to read' },
        { p: 'With these six letters and the ones in **ма́ма**, **та́то**, **тут** and **так**, you can read all five words below.' },
        { words: cards('sik', 'kit', 'mak', 'selo', 'kino') },
        { p: 'In **Ні́на** the stress falls on the first syllable. In **село́** and **кіно́** it falls on the last. Words with one syllable, like **сік** and **кіт**, don’t need a stress mark.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'find', name: 'Capitals and lowercase letters', instruction: 'Tap all three matches in each set, including lowercase.', rows: exercises.find } },
        { exercise: { kind: 'quiz', name: 'Which word is it?', instruction: 'Listen and choose the word you hear.', questions: exercises.read } },
        { exercise: { kind: 'anagram', name: 'Letter order', instruction: 'Listen and put the letters in order.', items: exercises.build } },
        { exercise: { kind: 'stress', name: 'Word stress', instruction: 'Listen and choose the stressed vowel.', sounds: exercises.strong } },
      ],
    },
    {
      id: 'hard-and-soft',
      title: 'Hard and soft',
      blocks: [
        { p: 'Many Ukrainian consonants come in two kinds, hard and soft. The words **не** (“not”) and **ні** (“no”) start with the same letter, but the **Н** in **не** is hard and the **Н** in **ні** is soft. For a soft consonant, the middle of your tongue rises towards the roof of your mouth, as it does at the start of “yes”. It does this while you say the consonant, so don’t add a separate “y” after it.' },
        { p: 'The vowel after the consonant tells you which it is. **Н**, **Л**, **С** and **Ц** are hard before **е** and soft before **і**.' },
        { table: [
          ['**Н**', '**не** not', '**ні** no'], ['**Л**', '**Оле́на** Olena', '**лі́то** summer'],
          ['**С**', '**село́** village', '**сік** juice'], ['**Ц**', '**це** this', '**ціна́** price'],
        ], head: ['Letter', 'Hard, before е', 'Soft, before і'] },
        { p: 'It can take a while to hear the difference.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'sort', name: 'Hard or soft?', instruction: 'Tap each word to hear it, then choose its group. Is the first consonant hard or soft? In Оле́на, the first consonant is Л.', ...exercises.sort } },
        { exercise: { kind: 'fill-in', name: 'The missing vowel', instruction: 'Listen and choose the missing vowel.', items: exercises.gaps } },
      ],
    },
    {
      id: 'yes-no-not',
      title: 'Yes, no and not',
      blocks: [
        { p: 'Dad comes in from the garden and hears the girls laughing. He knows about both of Olena’s friends, but he hasn’t met either of them. He catches Olena on her way to the kitchen to find out which one has come.' },
        { table: guest.table, conversation: guest.conversation },
        { p: 'Dad goes in to say hello on his way back out to the garden.' },
        { p: '**ні** answers Dad’s question. **не** means “not” and goes just before the word it applies to. Here **не Окса́на** means “not Oksana”.' },
        { p: 'A question can have the same words in the same order as a statement. In writing, the question mark tells them apart. In speech, the voice rises on the word you’re asking about.' },
        { list: cards('guest-dad-guess', 'this-is-oksana') },
        { p: 'At the table, Nina is about to pour herself a drink. The jug is made of dark glass, so she can’t tell what’s in it.' },
        { pictures: [{ src: view('jug'), alt: 'A hand on the handle of a dark glass jug, with an empty glass beside it' }] },
        { table: juice.table, conversation: juice.conversation },
        { p: 'Olena has wrapped three little paintings as birthday presents. Nina’s taking the one of a poppy to Oksana, but only Olena knows which ribbon goes with which painting.' },
        { pictures: [{ src: view('parcels'), alt: 'Three wrapped parcels, one with a red ribbon, one with a yellow ribbon and one with a blue ribbon' }] },
        { p: 'Nina picks up the parcel with the red ribbon. Here **тут** (“here”) asks what’s inside it.' },
        { table: poppy.table.slice(0, 2) },
        { pictures: [{ src: view('villagePainting'), alt: 'The painting inside, three thatched cottages and a windmill with red sails', caption: 'Inside the parcel with the red ribbon' }] },
        { p: 'She picks up another parcel. At the start of a question, **А** moves on to the next thing. So **А тут?** means “And this one?”' },
        { table: poppy.table.slice(2), conversation: poppy.conversation },
        { pictures: [{ src: view('poppyPainting'), alt: 'The painting inside, one large red poppy', caption: 'Inside the parcel with the yellow ribbon' }] },
        { p: 'You might say **Це ма́ма** as you show someone a family photo. If they get a name wrong, as Dad did, you can put them right with **Ні, це не Окса́на. Це Ні́на.**' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'What’s in the picture?', instruction: 'Choose the sentence that fits.', questions: exercises.pictures } },
        { p: 'Here’s the whole conversation from the third picture. Nina can’t see the step from her seat, but Olena can.' },
        { table: backDoor.table, conversation: backDoor.conversation },
        { pictures: [{ src: view('dad'), alt: 'A man with a beard on the back step, brushing a boot', caption: 'Dad’s cleaning the mud off his boots.' }] },
        { exercise: { kind: 'quiz', name: 'Ні or не?', instruction: 'Choose the missing word.', questions: exercises.niOrNe } },
        { exercise: { kind: 'quiz', name: 'Around the city', instruction: 'Listen to the five lines and answer the questions about the first three. You heard the names of both places in lesson 1.', questions: exercises.city } },
      ],
    },
    {
      id: 'main-text',
      title: 'The whole evening',
      blocks: [
        { p: 'Here’s the evening in pictures. The first three have a line in Ukrainian.' },
        { pictures: [
          { src: view('friends'), alt: 'Two young women side by side, one in yellow and one in blue', caption: '**Це Оле́на, а це Ні́на.**' },
          { src: house.src, alt: house.alt, caption: '**Ма́ма тут, а та́то там.**' },
          { src: picture('juice'), alt: 'A full glass with a straw and a slice of orange', caption: '**сік**' },
        ] },
        { p: 'When Nina arrived, the cat was on the painted chest. Now he’s gone.' },
        { pictures: [{ src: view('emptyChest'), alt: 'The painted chest with nothing on it' }] },
        { p: 'Nina looks round the room for him.' },
        { table: cat.table, conversation: cat.conversation },
        { pictures: [{ src: view('bench'), alt: 'Through the window, a black and white cat asleep on a garden bench' }] },
        { exercise: { kind: 'quiz', name: 'About the evening', instruction: 'Look at the pictures again and answer.', questions: exercises.evening } },
        { heading: 'The story in English' },
        { p: `${recordings['olena-and-nina'].en} Nina’s visiting Olena for the first time.` },
        { p: `${recordings['olena-mum-is-here'].en} Mum’s in the room beside the hall, and Dad’s out at the garden gate.` },
        { p: 'Nina pours herself some juice.' },
        { p: 'The cat was on the painted chest when Nina arrived, but now he’s gone. Nina looks round the room and asks if he’s in there. Olena says no and points through the window. The cat’s asleep on the bench outside.' },
      ],
    },
    {
      id: 'thank-you',
      title: 'Thank you',
      blocks: [
        { p: 'Nina’s back at Olena’s another evening. Olena says {olena-hi} and Nina answers {guest-hi} Olena points at a jug of juice and asks {olena-juice} (“Juice?”). Nina says {you-yes-please} (“Yes, please!”). Olena pours the juice and hands her the glass. Nina takes it and says {guest-thanks} (“Thank you!”). Olena replies {olena-offer} (“You’re welcome!”).' },
        { p: 'After an offer, **Будь ла́ска!** means “please”. It’s “please” in an order too. At a café, **Сік, будь ла́ска.** (“Juice, please”) is all you need. After a thank you, **Будь ла́ска!** means “you’re welcome”.' },
        { p: 'You can learn both phrases by ear before you know all the letters.' },
        { list: cards('diakuiu', 'bud-laska', 'you-are-welcome') },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'What do you say?', instruction: 'Play the three answers. Then choose what you’d say in each situation.', questions: exercises.situations } },
        { exercise: { kind: 'talk', name: 'A glass of juice', instruction: 'Olena greets you, then points at a jug of juice. Listen to her and say your three lines aloud.', title: 'At Olena’s table', exchanges: exercises.talk, conversation: glass.conversation } },
      ],
    },
    {
      id: 'by-hand',
      title: 'By hand',
      blocks: [
        { p: 'As in lesson 1, the letters stand on the writing line and lean a little to the right. Small letters reach the middle line and capitals the top line. Most letters end in a stroke that runs into the next one. The red ring only marks the place where two letters join. You don’t write it.' },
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
        { p: 'Here’s how the last exchange sounds at the door.' },
        { table: welcome.table, conversation: welcome.conversation },
      ],
    },
  ],
  sounds: {
    ...Object.fromEntries((Object.keys(wordsAndLines) as Key[]).map((key) => [key, sound(key)])),
  },
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the words and phrases from her pages about ${annaReads}. The [letter videos](${anna}ukrainian-alphabet/) are hers too.`,
      `Everything else outside exercise 10 is read by five computer-made voices from [Google Gemini](${gemini}). Autonoe is Olena, and Achernar is the woman at the door. Leda reads the lines under the pictures, the sentences in the exercises and the café order. She also reads the words for ${listed.format(ledaWords.map((key) => named(recordings[key].en)))}. Gacrux is Nina and reads your lines. Puck is Dad.`,
      `The five lines in exercise 10 are the unchanged recording from [PodorozhiUA](${recordings.podorozhi.source}) by Alla Nedashkivska and Olena Sivachenko ([CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/)).`,
      `The cat sits on [a painted chest](${honchar}2964) used in the Chernivtsi region. The windmill in the painting of the village follows [a decorated egg](${honchar}1083) from Novyi Dorohyn. Both are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
    ],
  },
};
