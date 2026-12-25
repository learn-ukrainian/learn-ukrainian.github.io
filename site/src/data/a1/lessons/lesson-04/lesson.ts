import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { handwritingImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import type { TypeWordsItem } from '../../../../components/TypeWords';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { shopWindow, sign, thing, wide, type Building, type Thing } from './pictures';
import { jug, pots, street } from './scenes';

/**
 * Lesson 4, “Good day!”: the letters Б, З, Г, Й, Я and Ь. The text is plans/a1-course/lessons/lesson-04/lesson.md.
 * Every Ukrainian string of the page is in this file, and a word reaches the page through `recordings`, so no word can
 * appear without its sound; site/tests/unit/a1-lesson-04.test.tsx checks that.
 */
const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const honchar = 'https://honchar.org.ua/collections/detail/';
type Voice = 'anna' | 'halia' | 'zhenia' | 'svitlana' | 'tohaomg';
/** `parts` names the recordings that a phrase is joined from, when no speaker says it as a whole. */
interface Recording { uk: string; en: string; voice: Voice; source: string; parts?: string[] }
const by = (voice: Voice, base: string) => (uk: string, en: string, source: string, ...parts: string[]): Recording =>
  ({ uk, en, voice, source: base + source, ...(parts.length ? { parts } : {}) });
const ohoiko = by('anna', anna);
const halia = by('halia', `${commons}Uk-`);
const zhenia = by('zhenia', `${commons}Uk-`);
const svitlana = by('svitlana', `${commons}Uk-`);
const tohaomg = by('tohaomg', `${commons}LL-Q8798_(ukr)-Tohaomg-`);

/** The key is the file name in site/public/audio/a1/lesson-04. */
export const own = {
  khlib: ohoiko('хліб', 'bread', 'ph-food/'),
  yohurt: ohoiko('йо́гурт', 'yoghurt', 'ph-food/'),
  zub: ohoiko('зуб', 'tooth', 'ph-health/'),
  tam: ohoiko('там', 'there', 'ph-places/'),
  tse: ohoiko('це', 'this is', 'ph-language/'),
  ty: ohoiko('ти', 'you (to a friend)', 'ph-essential/'),
  vin: ohoiko('він', 'he', 'ph-essential/'),
  yak: ohoiko('як', 'how', 'ph-essential/'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential/'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!', 'ph-essential/'),
  mahazyn: halia('магази́н', 'shop', 'магазин.ogg'),
  hryb: halia('гриб', 'mushroom', 'гриб.ogg'),
  hryp: halia('грип', 'flu', 'грип.ogg'),
  druh: halia('друг', 'friend', 'друг.ogg'),
  podruha: halia('по́друга', 'friend (a woman or girl)', 'подруга.ogg'),
  druzi: halia('дру́зі', 'friends', 'друзі.ogg'),
  dobryi: halia('до́брий', 'good, kind', 'добрий.ogg'),
  dobre: halia('до́бре', 'well, fine', 'добре.ogg'),
  litera: halia('лі́тера', 'letter', 'літера.ogg'),
  zvuk: halia('звук', 'sound', 'звук.ogg'),
  rys: halia('рис', 'rice', 'рис.ogg'),
  bulka: tohaomg('бу́лка', 'bread roll', 'булка.wav'),
  'bulka-soft': halia('бу́лька', 'bubble', 'булька.ogg'),
  koza: halia('коза́', 'goat', 'коза.ogg'),
  kosa: halia('коса́', 'braid', 'коса.ogg'),
  holod: halia('го́лод', 'hunger', 'голод.ogg'),
  kholod: halia('хо́лод', 'cold', 'холод.ogg'),
  mariia: zhenia('Марі́я', 'Mariia', 'Марія.ogg'),
  sil: zhenia('сіль', 'salt', 'сіль.ogg'),
  'here-you-are': zhenia('Будь ла́ска.', 'Here you are.', 'будь_ласка.ogg'),
  'goodbye-too': zhenia('До поба́чення!', 'Goodbye! (the shop assistant)', 'до_побачення.ogg'),
  'yak-tebe-zvaty': zhenia('Як тебе́ зва́ти?', 'What’s your name?', 'Як_тебе_звати?.ogg'),
  'yak-spravy': svitlana('Як спра́ви?', 'How are you?', 'як_справи.ogg'),
  buvai: svitlana('Бува́й!', 'Bye!', 'бувай.ogg'),
  'rys-soft': tohaomg('рись', 'lynx', 'рись.wav'),
  natalia: tohaomg('Ната́ля', 'Natalia', 'Наталя.wav'),
  'khlib-bud-laska': ohoiko('Хліб, будь ла́ска.', 'Bread, please.', 'ph-food/', 'khlib', 'bud-laska'),
  'diakuiu-do-pobachennia': ohoiko('Дя́кую! До поба́чення!', 'Thank you! Goodbye!', 'ph-essential/', 'diakuiu', 'do-pobachennia'),
  'mene-zvaty-andrii': zhenia('Мене́ зва́ти Андрі́й.', 'My name is Andrii.', 'Андрій.ogg', 'mene-zvaty', 'andrii'),
  'de-khlib-i-sik': ohoiko('Де хліб і сік?', 'Where are the bread and the juice?', 'ph-food/', 'de', 'khlib', 'vowel-i', 'sik'),
  'tse-mahazyn-a-ne-bank': halia('Це магази́н, а не банк.', 'This is a shop, not a bank.', 'магазин.ogg', 'tse', 'mahazyn', 'vowel-a', 'ne', 'bank'),
} satisfies Record<string, Recording>;

/** Heard only inside a joined sentence; its speaker is credited all the same. */
const inside = { ne: halia('не', 'not', 'не.ogg') };

const reused = ['you-dobryi-den', 'pryvit', 'yak-vas-zvaty', 'ya', 'den', 'syn', 'de', 'bank', 'hotel', 'muzei', 'sup', 'sik', 'kit', 'olha',
  'andrii', 'mama', 'tato', 'tut', 'vowel-o'] as const;
type Reused = (typeof reused)[number];

/** All recordings of the page: the new ones, and those of lesson 1 that come back. */
export const recordings = {
  ...own,
  ...(Object.fromEntries(reused.map((key) => [key, first[key]])) as Record<Reused, Recording>),
  'dobryi-den': { ...first['dobryi-den'], en: 'Good day!' } as Recording,
  'vowel-a': { ...first['vowel-a'], en: 'and' } as Recording,
  'vowel-i': { ...first['vowel-i'], en: 'and' } as Recording,
};
export type Key = keyof typeof recordings;

const url = (key: Key) => `/audio/a1/lesson-0${key in own ? 4 : 1}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ url: url(key), text: recordings[key].uk });
const said = (...keys: Key[]) => keys.map(sound);
const say = (key: Key) => ({ ...sound(key), en: recordings[key].en });
const cards = (...keys: Key[]) => keys.map(say);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [recordings[key].uk, url(key)]));
/**
 * Nobody has recorded the conversation on the street, so each word of a sentence is its own button, and a phrase that
 * a speaker says as a whole is one button. The button shows the word as it stands there, with its capital and its mark.
 */
const inSentences: Record<string, ItemSound> = {};
const bare = (text: string) => text.toLowerCase().replace(/[.,?!]/g, '');
const keyOf = (text: string) => (Object.keys(recordings) as Key[]).find((name) => bare(recordings[name].uk) === bare(text));
const spoken = (sentence: string) => sentence.split(/(Як спра́ви\?| )/).filter((word) => word.trim()).map((word) => {
  if (word === '—') return word;
  const key = keyOf(word);
  if (!key) throw new Error(`“${word}” has no recording`);
  inSentences[word] = { url: url(key), text: word };
  return `{${word}}`;
}).join(' ');

/* ---------- The six letters: print, hand, two words, Anna Ohoiko's video ---------- */
const sixLetters: [upper: string, word: Key, second: Key, video: string][] = [
  ['Б', 'bank', 'khlib', 'V1hxBE_JbGg'], ['З', 'zub', 'mahazyn', 'BhASNxitC1A'], ['Г', 'hryb', 'druh', 'gVnclpSI0DU'],
  ['Й', 'yohurt', 'muzei', 'aq0cjB90s3w'], ['Я', 'ya', 'mariia', 'yhSAf41LX8I'], ['Ь', 'den', 'sil', 'cJlal8XKBxo'],
];
export const alphabet = sixLetters.map(([upper, word, , video]) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: handwritingImage(upper === 'Ь' ? 'ь' : `${upper} ${upper.toLowerCase()}`),
  key_word: recordings[word].uk, note: recordings[word].en, sound: url(word),
  sound_type: upper === 'Я' ? 'vowel' : upper === 'Ь' ? 'special' : 'consonant',
}));

/* ---------- Exercises ---------- */
type Option = [text: string, correct: boolean, why: string];
type Media = { kind: 'image'; src: string; alt: string } | { kind: 'audio'; src: string };
type Extra = { host?: { kind: 'audio'; url: string; label: string }; option_media?: Media[] };
const ask = (question: string, options: Option[], sounds: ItemSound[], extra: Extra = {}) => ({
  question, options: options.map(([option, correct]) => ({ text: option, correct })), optionWhy: options.map(([, , why]) => why), sounds, ...extra,
});
const hear = (key: Key, label: string): Extra => ({ host: { kind: 'audio', url: url(key), label } });
const without = (letter: string, words: Key[], right: Key, why: string) =>
  ask(`Which word has no **${letter}**?`, words.map((key) => [recordings[key].uk, key === right, key === right ? why : recordings[key].uk === letter ? `${letter} is the letter itself.` : `${recordings[key].uk} has ${letter}.`]), said(right),
    { option_media: words.map((key) => ({ kind: 'audio', src: url(key) })) });
const pictures = {
  rys: ['rice', 'rice', 'рис, “rice”, ends in a hard с.'], 'rys-soft': ['lynx', 'a lynx', 'рись, “lynx”, ends in a soft с.'],
  bulka: ['roll', 'a bread roll', 'бу́лка, “bread roll”, has a hard л.'], 'bulka-soft': ['bubble', 'a bubble', 'бу́лька, “bubble”, has a soft л.'],
} satisfies Partial<Record<Key, [Thing, string, string]>>;
type Pictured = keyof typeof pictures;
const pair = (key: Pictured, options: Pictured[], extra: Extra, question: string) =>
  ask(question, options.map((option) => [pictures[option][1], option === key, pictures[option][2]]), said(key), {
    ...extra, option_media: options.map((option) => ({ kind: 'image', src: thing(pictures[option][0]), alt: pictures[option][1] })),
  });
const whichPicture = (n: number, key: Pictured, ...options: Pictured[]) => pair(key, options, hear(key, `word ${n}`), 'Which picture matches the word?');
const WHY: Partial<Record<Key, string>> = {
  koza: 'коза́, “goat”, has a voiced з.', kosa: 'коса́, “braid”, has a voiceless с.',
  hryb: 'гриб, “mushroom”, ends in a voiced б.', hryp: 'грип, “flu”, ends in a voiceless п.',
  holod: 'го́лод, “hunger”, begins with a voiced г.', kholod: 'хо́лод, “cold”, begins with a voiceless х.',
};
const whichWord = (n: number, key: Key, ...options: Key[]) =>
  ask('Which word do you hear?', options.map((option) => [recordings[option].uk, option === key, WHY[option]!]), said(key), hear(key, `word ${n}`));
const last = (sentence: string, answer: 'ь' | '–', key: Key, letter: string): FillInQuestionProps => ({
  sentence, answer, options: ['ь', '–'], mode: 'orthography', sound: sound(key),
  explanation: `${recordings[key].uk}, “${recordings[key].en}”, ends in a ${answer === 'ь' ? 'soft' : 'hard'} ${letter}.`,
});
const shown = (src: string, alt: string, statement: string, isTrue: boolean, explanation: string, key: Key) =>
  ({ image: { src, alt }, statement, isTrue, explanation, sound: sound(key) });

export const exercises = {
  missing: [
    without('б', ['bank', 'druh', 'khlib', 'hryb'], 'druh', 'друг has г, but no б.'),
    without('з', ['zub', 'muzei', 'sil', 'mahazyn'], 'sil', 'сіль has с, but no з.'),
    without('г', ['druh', 'hryb', 'mahazyn', 'bank'], 'bank', 'банк has б, but no г.'),
    without('й', ['mahazyn', 'muzei', 'yohurt', 'andrii'], 'mahazyn', 'In магази́н, и has no curved mark above it.'),
    without('я', ['mariia', 'ya', 'andrii', 'natalia'], 'andrii', 'Андрі́й has а and й, but no я.'),
    without('ь', ['den', 'syn', 'sil', 'hotel'], 'syn', 'син ends in н, with no letter after it.'),
  ],
  watch: sixLetters.filter(([upper]) => upper !== 'Ь').map(([upper, word, , video]) => ({
    video: `https://www.youtube.com/watch?v=${video}`, letter: `${upper} ${upper.toLowerCase()}`, word: recordings[word].uk,
  })),
  isItTrue: [
    shown(wide('bread'), 'A loaf of bread with three cuts on top', 'Це хліб.', true, 'хліб is bread.', 'khlib'),
    shown(sign('hotel'), 'A red building with a green door. The sign reads ГОТЕЛЬ', 'Це банк.', false, 'The sign says готе́ль, “hotel”.', 'hotel'),
    shown(shopWindow, 'A shop window with a loaf, cheese and a jug under a striped awning', 'Це магази́н.', true, 'магази́н is a shop.', 'mahazyn'),
    shown(wide('mushroom'), 'A mushroom with a brown cap in the grass', 'Це сіль.', false, 'The picture shows a mushroom, гриб. The sentence says “salt”.', 'hryb'),
    shown(sign('museum'), 'A building with a red vase between two windows. The sign reads МУЗЕЙ', 'Це не музе́й.', false, 'The sign says музе́й. With не the sentence means “This isn’t a museum.”', 'muzei'),
    shown(wide('tooth'), 'A white tooth with two roots', 'Це зуб.', true, 'зуб is a tooth.', 'zub'),
  ],
  riceOrLynx: [
    whichPicture(1, 'rys-soft', 'rys', 'rys-soft'), whichPicture(2, 'bulka', 'bulka', 'bulka-soft'),
    whichPicture(3, 'rys', 'rys', 'rys-soft'), whichPicture(4, 'bulka-soft', 'bulka', 'bulka-soft'),
  ],
  softOrNot: [
    last('ден___', 'ь', 'den', 'н'), last('син___', '–', 'syn', 'н'), last('сіл___', 'ь', 'sil', 'л'),
    last('рис___', '–', 'rys', 'с'), last('готел___', 'ь', 'hotel', 'л'), last('рис___', 'ь', 'rys-soft', 'с'),
  ],
  lastSound: (() => {
    const groups: Record<string, [Key, string][]> = {
      Voiced: [['khlib', 'хліб, “bread”, ends in a voiced б.'], ['zub', 'зуб, “tooth”, ends in a voiced б.'],
        ['druh', 'друг, “friend”, ends in a voiced г.'], ['kholod', 'хо́лод, “cold”, ends in a voiced д.']],
      Voiceless: [['sup', 'суп, “soup”, ends in a voiceless п.'], ['kit', 'кіт, “cat”, ends in a voiceless т.'],
        ['rys', 'рис, “rice”, ends in a voiceless с.'], ['hryp', 'грип, “flu”, ends in a voiceless п.']],
    };
    return {
      groups: Object.fromEntries(Object.entries(groups).map(([name, words]) => [name, words.map(([key, why]) => ({ text: recordings[key].uk, why }))])),
      sounds: byText(...Object.values(groups).flat().map(([key]) => key)),
    };
  })(),
  whichOne: [
    whichWord(1, 'kosa', 'koza', 'kosa'), whichWord(2, 'hryb', 'hryb', 'hryp'), whichWord(3, 'kholod', 'holod', 'kholod'),
    whichWord(4, 'koza', 'koza', 'kosa'), whichWord(5, 'hryp', 'hryb', 'hryp'),
  ],
  writeGuide: { letters: letterGuides('Г', 'З', 'Б', 'Й', 'Я', 'Ь'), words: ['хліб', 'магазин', 'добрий'] },
  write: {
    lines: ['Г г', 'З з', 'Б б', 'Й й', 'Я я', 'ь', 'я', 'хліб', 'друг', 'магазин', 'добрий день'], copy: 'добрий день',
    sounds: said('ya', 'khlib', 'druh', 'mahazyn', 'dobryi', 'den'),
  },
  shop: ([
    ['Shop assistant', 'you-dobryi-den', 'Good day!'], ['You', 'dobryi-den', 'Good day!'], ['You', 'khlib-bud-laska', 'Bread, please.'],
    ['Shop assistant', 'here-you-are', 'Here you are.'], ['You', 'diakuiu-do-pobachennia', 'Thank you! Goodbye!'], ['Shop assistant', 'goodbye-too', 'Goodbye!'],
  ] as [string, Key, string][]).map(([speaker, key, translationEn]) => ({ speaker, text: recordings[key].uk, translationEn, audioUrl: url(key) })),
  phrases: (() => {
    const pairs = ([
      ['dobryi-den', 'hello to a shop assistant', 'До́брий день! is a polite greeting.'],
      ['do-pobachennia', 'goodbye to a shop assistant', 'До поба́чення! is a polite goodbye.'],
      ['buvai', 'goodbye to a friend', 'Бува́й! is an informal goodbye to one person.'],
      ['yak-spravy', 'How are you?', 'Як спра́ви? asks how things are going.'],
      ['dobre', 'Fine!', 'До́бре! tells the other person you’re well.'],
    ] as [Key, string, string][]).map(([key, right, why]) => ({ key, left: key === 'dobre' ? 'До́бре!' : recordings[key].uk, right, why }));
    return { pairs: pairs.map(({ left, right, why }) => ({ left, right, why })), sounds: Object.fromEntries(pairs.map(({ key, left }) => [left, url(key)])) };
  })(),
  /** A tile carries the mark at the end of the sentence, but no comma: the exercise takes a comma for the end of a tile. */
  sentences: ([
    ['yak-spravy', 'спра́ви? / Як', 'How are you?', '“How” comes first in this question.'],
    ['mene-zvaty-andrii', 'зва́ти / Андрі́й. / Мене́', 'My name is Andrii.', 'The name comes last.'],
    ['de-khlib-i-sik', 'і / сік? / Де / хліб', 'Where are the bread and the juice?', 'і joins “bread” and “juice”, in that order.'],
    ['tse-mahazyn-a-ne-bank', 'а / Це / банк. / не / магази́н', 'This is a shop, not a bank.', 'не goes just before the word for “bank”.'],
    ['yak-vas-zvaty', 'зва́ти? / вас / Як', 'What’s your name? (to a stranger)', 'вас is the polite “you”. It comes straight after “how”.'],
  ] as [Key, string, string, string][]).map(([key, words, hint, explanation]) => ({ words, answer: recordings[key].uk, hint, explanation, sound: sound(key) })),
  onTheStreet: [
    ask('How is Mariia?', [
      ['До́бре.', true, 'Mariia says До́бре, “fine”.'], ['Дя́кую.', false, 'She says Дя́кую, “thank you”, after Andrii gives her directions.'],
    ], said('dobre')),
    ask('What’s next to the shop?', [
      ['a hotel', false, 'Andrii doesn’t mention a hotel.'], ['a bank', true, 'Там, де банк. “Over there, by the bank.”'], ['a museum', false, 'There’s no museum in the conversation.'],
    ], said('bank')),
    ask('Who are Andrii and Mariia?', [
      ['mum and dad', false, 'The passage doesn’t call them ма́ма і та́то, “mum and dad”.'], ['friends', true, 'It calls them дру́зі, “friends”.'],
    ], said('druzi', 'mama', 'tato')),
  ],
  type: (['den', 'khlib', 'druh', 'dobryi', 'mahazyn', 'muzei'] as const).map((key, index): TypeWordsItem =>
    ({ prompt: `Word ${index + 1}`, answers: [recordings[key].uk.replace('\u0301', '')], sound: sound(key) })),
  check: [
    ask('Which letter has no sound of its own?', [
      ['й', false, 'й stands for a consonant sound.'], ['ь', true, 'ь marks the preceding consonant as soft.'], ['я', false, 'я stands for one or two sounds.'],
    ], said('den')),
    ask('What is it?', [['rice', false, 'рис ends in a hard с.'], ['a lynx', true, 'рись ends in a soft с.']], said('rys-soft'), hear('rys-soft', 'question 2')),
    ask('Which word do you hear?', [['гриб', true, 'гриб ends in a voiced б.'], ['грип', false, 'грип ends in a voiceless п.']], said('hryb'), hear('hryb', 'question 3')),
    ask('What does **МАГАЗИН** mean on a sign?', [
      ['a museum', false, 'A museum is музе́й.'], ['a magazine', false, 'The word looks like “magazine” but means “shop”.'], ['a shop', true, 'магази́н means “shop”.'],
    ], said('mahazyn')),
    ask('A friend asks **Як спра́ви?** How do you reply?', [
      ['Будь ла́ска!', false, 'Будь ла́ска! is “please” or “here you are”.'], ['До́бре!', true, 'До́бре! is “fine”.'], ['До́брий день!', false, 'До́брий день! is a greeting.'],
    ], said('dobre'), hear('yak-spravy', 'question 5')),
    ask('You’re leaving the shop. What do you say?', [
      ['Приві́т!', false, 'Приві́т! is a greeting between friends.'], ['Як спра́ви?', false, 'Як спра́ви? asks how someone is.'], ['До поба́чення!', true, 'До поба́чення! is a polite goodbye.'],
    ], said('do-pobachennia'), { option_media: (['pryvit', 'yak-spravy', 'do-pobachennia'] as const).map((key) => ({ kind: 'audio', src: url(key) })) }),
  ],
};
/** The letters of the typing exercise and a few more, in the order of a Ukrainian keyboard. */
export const keyboard = [['й', 'у', 'е', 'н', 'г', 'з'], ['х', 'і', 'а', 'р', 'о', 'л'], ['д', 'я', 'м', 'и', 'ь', 'б']];

export const words = {
  use: cards('ya', 'vowel-i', 'den', 'dobryi', 'khlib', 'dobre', 'mahazyn', 'druh'),
  usePhrases: cards('dobryi-den', 'do-pobachennia'),
  recognise: cards('podruha', 'druzi', 'litera', 'zvuk', 'bank', 'hotel', 'muzei', 'yohurt', 'sup', 'sil', 'zub', 'syn',
    'rys', 'rys-soft', 'bulka', 'bulka-soft', 'hryb', 'hryp', 'koza', 'kosa', 'holod', 'kholod'),
  // Phrases need the wide column of a list on its own.
  recognisePhrases: cards('yak-spravy', 'buvai', 'yak-vas-zvaty'),
};

/** The recordings of some voices, named in English and linked to their source. A joined phrase is named by its words. */
const credits = (...voices: Voice[]) => {
  const links = [...Object.values<Recording>(recordings), inside.ne].filter(({ voice, parts }) => voices.includes(voice) && !parts)
    .map(({ en, source }) => `[${en}](${encodeURI(source).replace('?', '%3F')})`);
  return `${links.slice(0, -1).join(', ')} and ${links.at(-1)}`;
};
const onSign = (name: Building, key: Key) => ({ src: sign(name), alt: `A building under the sign ${bare(recordings[key].uk).replace('\u0301', '').toUpperCase()}`, caption: `{${key}} ${recordings[key].en}` });

/* ---------- The lesson, in the order of the page ---------- */
export const lesson: Lesson = {
  number: 4,
  title: 'Good day!',
  subtitle: 'Six letters, and a loaf of bread',
  description: 'Six more Ukrainian letters, the soft sign, and what to say in a shop and to a friend on the street.',
  cover: {
    scene: jug,
    lead: '{dobryi-den} Good day!',
    text: [
      'You first heard this greeting in lesson 1. With three more letters, **б**, **й** and **ь**, you can read it too.',
      'Andrii stops at a small shop for a loaf of bread. On his way home he runs into a friend.',
    ],
  },
  parts: [
    {
      id: 'letters',
      title: 'Six letters',
      blocks: [
        { p: '**Б**, **З**, **Г** and **Й** are consonants. **Я** is a vowel letter and **Ь** is the soft sign.' },
        { alphabet },
        { p: 'Here is one more word with each letter.' },
        { words: sixLetters.map(([upper, , key]) => ({ ...say(key), mark: upper.toLowerCase() })) },
        { p: 'A {mahazyn} is a shop. You’ll meet the Ukrainian word for “magazine” in the next lesson.' },
        { heading: 'Й and Я' },
        { p: '**Й** looks like **и** with a small curved mark on top. **И** is a vowel. **Й** is a consonant, so it doesn’t add a syllable. The two vowels in **музе́й** give it two syllables.' },
        { p: '**Я** has two jobs. At the start of a word and after a vowel it stands for two sounds, **й** and **а**, as in {ya} and {mariia}. After a consonant it stands for just one sound, **а**, and shows that the consonant is soft, as in the name {natalia}, Natalia.' },
        { heading: 'Five signs' },
        { p: 'Signs often use capitals. You now know every letter on these five.' },
        { pictures: [onSign('bread', 'khlib'), onSign('shop', 'mahazyn'), onSign('bank', 'bank'), onSign('museum', 'muzei'), onSign('hotel', 'hotel')] },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'The missing letter', instruction: 'Choose the one word that doesn’t contain the letter.', questions: exercises.missing } },
        { exercise: { kind: 'watch', name: 'With Anna', instruction: 'Watch Anna, then say each letter and its word aloud. The soft sign has the next part to itself.', items: exercises.watch } },
        { exercise: { kind: 'true-false', name: 'Is it true?', instruction: 'Decide whether the sentence matches the picture.', items: exercises.isItTrue } },
      ],
    },
    {
      id: 'soft-sign',
      title: 'The soft sign',
      blocks: [
        { p: 'In Ukrainian, “letter” is {litera} and “sound” is {zvuk}. The soft sign **Ь** has no sound of its own. It shows that the consonant before it is soft.' },
        { p: 'In lesson 2 you heard soft consonants before **і**, as in {sik}. In {den} there’s no vowel after the last consonant, so **ь** tells you it’s soft. It does the same in the middle of {olha}, between two consonants.' },
        { p: 'Sometimes a soft consonant is all that distinguishes one word from another.' },
        { table: [['{rys} rice', '{rys-soft} lynx'], ['{bulka} bread roll', '{bulka-soft} bubble']], head: ['Hard', 'Soft'] },
        { p: '**Ь** never begins a word.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'Rice or a lynx?', instruction: 'Listen and choose the picture.', questions: exercises.riceOrLynx } },
        { exercise: { kind: 'fill-in', name: 'With ь or without?', instruction: 'Listen to the last consonant. Choose ь if it’s soft or a dash if it’s hard.', items: exercises.softOrNot } },
      ],
    },
    {
      id: 'voiced',
      title: 'Voiced and voiceless',
      blocks: [
        { scene: pots },
        { p: 'Many Ukrainian consonants come in pairs, like **б** and **п**. **Б** is voiced and **п** is voiceless. You use your voice for the first and only your breath for the second, just as with *b* and *p* in English.' },
        { table: [['Voiced', '**б**', '**д**', '**з**', '**г**'], ['Voiceless', '**п**', '**т**', '**с**', '**х**']] },
        { p: '**Г** and **х** may surprise you. English pairs *g* with *k*, but Ukrainian pairs **г** with **х**.' },
        { p: 'In each pair of words below, only one consonant changes.' },
        { table: [['{koza} goat', '{kosa} braid'], ['{holod} hunger', '{kholod} cold'], ['{hryb} mushroom', '{hryp} flu']], head: ['Voiced', 'Voiceless'] },
        { p: 'A voiced consonant stays voiced at the end of a word. You can hear it in {khlib}, which ends in **б**, and {druh}, which ends in **г**.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'sort', name: 'The last sound', instruction: 'Listen to each word and sort it by its last consonant.', ...exercises.lastSound } },
        { exercise: { kind: 'quiz', name: 'Which one is it?', instruction: 'Listen and choose the word you hear.', questions: exercises.whichOne } },
      ],
    },
    {
      id: 'by-hand',
      title: 'By hand',
      blocks: [
        { p: 'Most small letters sit on the writing line and reach the middle line. Capitals reach the top line. A short stroke up and to the right often joins one letter to the next.' },
        { guide: exercises.writeGuide },
        { exercise: { kind: 'handwriting', guided: true, name: 'Letters and words by hand', instruction: 'Trace the letters and words, then copy the last two words.', ...exercises.write } },
      ],
    },
    {
      id: 'shop',
      title: 'In the shop',
      blocks: [
        { p: 'It’s noon, and the shop smells of fresh bread.' },
        { table: [
          ['Andrii', '{dobryi-den}', 'Good day!'], ['Shop assistant', '{you-dobryi-den}', 'Good day!'], ['Andrii', '{khlib-bud-laska}', 'Bread, please.'],
          ['Shop assistant', '{here-you-are}', 'Here you are.'], ['Andrii', '{diakuiu-do-pobachennia}', 'Thank you! Goodbye!'], ['Shop assistant', '{goodbye-too}', 'Goodbye!'],
        ] },
        { p: '{do-pobachennia} is the usual goodbye in a shop, a bank or a hotel. The words mean “until we meet again”. One of the letters comes later in the course. You can learn the phrase by ear, just as you did with {diakuiu}' },
        { p: '{dobryi} means “good” or “kind”. **До́брий день!** is “good day”, and **до́брий друг** is a good friend.' },
        { p: '{vowel-i} means “and”. If Andrii wants juice too, he can say **Хліб і сік, будь ла́ска**, “Bread and juice, please.”' },
        { p: 'Bread has a place of honour in Ukraine. Special guests are welcomed with a loaf and some salt, **хліб і сіль**, on an embroidered towel.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'talk', name: 'Your turn in the shop', instruction: 'Listen to the shop assistant and say your lines aloud.', title: 'A loaf of bread', exchanges: exercises.shop } },
      ],
    },
    {
      id: 'street',
      title: 'A friend on the street',
      blocks: [
        { scene: street },
        { p: 'Outside, Andrii meets Mariia. She can smell the bread too.' },
        { table: [
          ['Mariia', spoken('Приві́т! Як спра́ви?'), 'Hi! How are you?'],
          ['Andrii', spoken('Приві́т! До́бре. А ти як?'), 'Hi! Fine. And you?'],
          ['Mariia', spoken('До́бре. О, хліб! А де магази́н?'), 'Fine. Oh, bread! Where’s the shop?'],
          ['Andrii', spoken('Там, де банк.'), 'Over there, by the bank.'],
          ['Mariia', spoken('Дя́кую! Бува́й!'), 'Thanks! Bye!'],
          ['Andrii', spoken('Бува́й!'), 'Bye!'],
        ] },
        { p: '**Там, де банк** is literally “there, where the bank is”. It’s a simple way to point someone to a place.' },
        { p: '{yak-spravy} means “How are you?” Here **спра́ви** refers to what’s going on in your life. A simple reply is {До́бре!} “Fine!”' },
        { p: '{buvai} is how you say goodbye to one friend. It goes with **Приві́т!** In the shop, **До поба́чення!** goes with **До́брий день!**' },
        { heading: 'Names on paper' },
        { p: 'With the new letters you can also read what you’ve only heard so far.' },
        { table: [
          ['{yak-tebe-zvaty}', 'What’s your name? (to a friend of a friend or a child)'],
          ['{yak-vas-zvaty}', 'What’s your name? (to a stranger)'],
          ['{mene-zvaty-andrii}', 'My name is Andrii.'],
        ] },
        { p: '**Тебе́** is the friendly “you” and **вас** the polite one. The answer is the same for both.' },
        { heading: 'Friends' },
        { p: 'A male friend is a {druh} and a female friend is a {podruha}. Andrii and Mariia are {druzi}, “friends”.' },
        { p: spoken('Це Андрі́й, а це Марі́я. Андрі́й і Марі́я — дру́зі. Де Андрі́й? Він там, де магази́н. А де хліб? Хліб тут!') },
        { p: 'This is Andrii, and this is Mariia. Andrii and Mariia are friends. Where’s Andrii? He’s over there, by the shop. And where’s the bread? The bread is here!' },
        { heading: 'Exercises' },
        { exercise: { kind: 'match', name: 'Phrases and meanings', instruction: 'Tap each phrase, then its meaning.', ...exercises.phrases } },
        { exercise: { kind: 'unjumble', name: 'Sentences', instruction: 'Put the words in order to match the English.', items: exercises.sentences } },
        { exercise: { kind: 'quiz', name: 'On the street', instruction: 'Read the conversation and the short passage again, then answer the questions.', questions: exercises.onTheStreet } },
      ],
    },
    {
      id: 'words',
      title: 'Words from this lesson',
      blocks: [
        { heading: 'To use' },
        { list: words.use, columns: 2 },
        { list: words.usePhrases },
        { heading: 'To recognise' },
        { list: words.recognise, columns: 2 },
        { list: words.recognisePhrases },
        { exercise: { kind: 'type', name: 'Spelling', instruction: 'Type the word you hear without the stress mark.', items: exercises.type, rows: keyboard } },
      ],
    },
    {
      id: 'check',
      title: 'A short check',
      blocks: [
        { exercise: { kind: 'quiz', name: 'Six questions', instruction: 'Answer the six questions from memory.', questions: exercises.check } },
      ],
    },
  ],
  // After the parts, which name the words of each sentence.
  sounds: {
    ...Object.fromEntries((Object.keys(recordings) as Key[]).map((key) => [key, sound(key)])),
    ...inSentences,
    'До́бре!': { url: url('dobre'), text: 'До́бре!' },
  },
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko’s recordings come from the free pages of [Ukrainian Lessons](${anna}), as do her [letter videos](${anna}ukrainian-alphabet/).`,
      `Halia Raptova, Zhenia Muzyka, Svitlana Churak and Nicolas Vion recorded ${credits('halia', 'zhenia', 'svitlana')} for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg recorded ${credits('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
      'The recordings are cut to the word and set to one loudness. A few sentences are joined from single words.',
      `The drawings of the milk jug and the twin pots are based on [a jug](${honchar}1128) from Malyi Rozhyn and [two joined pots](${honchar}519) made by Vasyl Shostopalets in Sokal in 1872. The patterned fish on the market street comes from [a decorated egg](${honchar}1357) from the Ivano-Frankivsk region. All three are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
    ],
  },
};
