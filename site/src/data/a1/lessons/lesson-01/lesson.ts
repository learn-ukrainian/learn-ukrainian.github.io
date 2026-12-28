import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { handwritingImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import type { TypeWordsItem } from '../../../../components/TypeWords';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import metroSign from './metro-sign.webp?url&no-inline';
import { sign, thing } from './pictures';
import { birds, reader, shelf, street } from './scenes';

/**
 * Lesson 1, “Hello!”: the alphabet and the vowels. Every Ukrainian string of the page is in this file.
 * The page is trail-post/lesson/LessonPage.astro. A word or phrase can play automatically from the lesson's recordings;
 * site/tests/unit/a1-lesson-01.test.tsx checks that.
 */
const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const honchar = 'https://honchar.org.ua/collections/detail/';
type Voice = 'anna' | 'halia' | 'zhenia' | 'svitlana' | 'tohaomg' | 'computer-Puck' | 'computer-Leda';
interface Recording { uk: string; en: string; voice: Voice; source: string }
const by = (voice: Voice, base: string) => (uk: string, en: string, source: string): Recording =>
  ({ uk, en, voice, source: base + source });
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const leda = (uk: string, en: string) => by('computer-Leda', gemini)(uk, en, '');
const puck = (uk: string, en: string) => by('computer-Puck', gemini)(uk, en, '');
const ohoiko = by('anna', anna);
const halia = by('halia', `${commons}Uk-`);
const zhenia = by('zhenia', `${commons}Uk-`);
const tohaomg = by('tohaomg', `${commons}LL-Q8798_(ukr)-Tohaomg-`);

/** The key is the file name in site/public/audio/a1/lesson-01. */
const wordsAndLines = {
  mama: ohoiko('ма́ма', 'mum', 'vocabulary-family/'),
  tato: ohoiko('та́то', 'dad', 'vocabulary-family/'),
  tak: ohoiko('так', 'yes', 'ph-essential/'),
  ni: ohoiko('ні', 'no', 'ph-essential/'),
  ya: ohoiko('я', 'I', 'ph-essential/'),
  tut: ohoiko('тут', 'here', 'ph-places/'),
  khto: ohoiko('хто', 'who', 'ph-essential/'),
  de: ohoiko('де', 'where', 'ph-essential/'),
  voda: ohoiko('вода́', 'water', 'ph-needs/'),
  vona: ohoiko('вона́', 'she', 'ph-essential/'),
  my: ohoiko('ми', 'we', 'ph-essential/'),
  syn: ohoiko('син', 'son', 'ph-essential/'),
  brat: ohoiko('брат', 'brother', 'ph-essential/'),
  den: ohoiko('день', 'day', 'ph-essential/'),
  sto: ohoiko('сто', 'a hundred', 'ph-numbers/'),
  sim: ohoiko('сім', 'seven', 'ph-numbers/'),
  try: ohoiko('три', 'three', 'ph-numbers/'),
  taksi: ohoiko('таксі́', 'taxi', 'ph-places/'),
  restoran: ohoiko('рестора́н', 'restaurant', 'ph-places/'),
  muzei: ohoiko('музе́й', 'museum', 'ph-places/'),
  apteka: ohoiko('апте́ка', 'pharmacy', 'ph-places/'),
  bank: ohoiko('банк', 'bank', 'ph-places/'),
  hotel: ohoiko('готе́ль', 'hotel', 'ph-places/'),
  ekzamen: ohoiko('екза́мен', 'exam', 'ph-education/'),
  futbol: ohoiko('футбо́л', 'football', 'ph-education/'),
  shkola: ohoiko('шко́ла', 'school', 'ph-places/'),
  borshch: ohoiko('борщ', 'borshch', 'ukrainian-national-symbols/'),
  'ya-tut': ohoiko('Я тут', 'I’m here', 'support-ukrainian-military/'),
  pryvit: ohoiko('Приві́т!', 'Hi!', 'ph-essential/'),
  'dobryi-den': ohoiko('До́брий день!', 'Hello! Good afternoon!', 'ph-essential/'),
  'reply-question': puck('Як вас зва́ти?', 'What is your name?'),
  'yak-vas-zvaty': ohoiko('Як вас зва́ти?', 'What is your name?', 'ph-essential/'),
  vas: leda('вас', 'you'),
  'reply-name': leda('Мене́ зва́ти …', 'My name is …'),
  'mene-zvaty': ohoiko('Мене́ зва́ти …', 'My name is …', 'ph-essential/'),
  'duzhe-pryiemno': ohoiko('Ду́же приє́мно!', 'Nice to meet you!', 'ph-essential/'),
  // The podcast opening is one take. The separate question has its own button.
  'anna-hello': ohoiko('До́брий день! Мене́ зва́ти А́нна.', 'Hello! My name is Anna.', 'episode3/'),
  // One speaker for the pair, with the clearest і and и found: plan.md, “Sound”.
  kit: ohoiko('кіт', 'cat', 'animals-in-ukrainian-with-audio/'),
  kyt: ohoiko('кит', 'whale', 'animals-in-ukrainian-with-audio/'),
  sik: ohoiko('сік', 'juice', 'ph-food/'),
  syr: ohoiko('сир', 'cheese', 'ph-food/'),
  'sup-anna': ohoiko('суп', 'soup', 'ph-food/'),
  'kava-anna': ohoiko('ка́ва', 'coffee', 'ph-food/'),
  'moloko-anna': ohoiko('молоко́', 'milk', 'ph-food/'),
  'metro-word': leda('метро́', 'metro'),
  supermarket: ohoiko('суперма́ркет', 'supermarket', 'ph-places/'),
  tema: leda('те́ма', 'topic'),
  'teatr-leda': leda('теа́тр', 'theatre'),
  'abetka-leda': leda('абе́тка', 'alphabet'),
  sklad: leda('склад', 'syllable'),
  'gudzyk-leda': leda('ґу́дзик', 'button'),
  'yevro-word': leda('є́вро', 'euro'),
  'zhurnal-leda': leda('журна́л', 'magazine'),
  zebra: ohoiko('зе́бра', 'zebra', 'animals-in-ukrainian-with-audio/'),
  lymon: leda('лимо́н', 'lemon'),
  menyu: leda('меню́', 'menu'),
  tsentr: leda('центр', 'centre'),
  chai: ohoiko('чай', 'tea', 'ph-food/'),
  'andrii-leda': leda('Андрі́й', 'Andrii'),
  'olha-leda': leda('О́льга', 'Olha'),
  ukraina: leda('Украї́на', 'Ukraine'),
  'ivan-leda': leda('Іва́н', 'Ivan'),
  'olena-leda': leda('Оле́на', 'Olena'),
  iryna: leda('Іри́на', 'Iryna'),
  'oksana-leda': leda('Окса́на', 'Oksana'),
  'kyiv-leda': leda('Ки́їв', 'Kyiv'),
  'vowel-a-leda': leda('а', 'the vowel А'),
  'vowel-u-leda': leda('у', 'the vowel У'),
  'vowel-i-leda': leda('і', 'the vowel І'),
  'vowel-o-leda': leda('о', 'the vowel О'),
  'vowel-e': leda('е', 'the vowel Е'),
  'vowel-y': leda('и', 'the vowel И'),
  // One take of the scene in exercise 16. Each line is a button there and in the small table before it.
  'strangers-ivan-hello': puck('До́брий день!', 'Hello!'),
  'strangers-you-introduce': leda('До́брий день! Мене́ зва́ти Оле́на. Як вас зва́ти?', 'Hello! I’m Olena. What’s your name?'),
  'strangers-ivan-name': puck('Мене́ зва́ти Іва́н.', 'I’m Ivan.'),
  'strangers-you-pleased': leda('Ду́же приє́мно!', 'Nice to meet you!'),
} satisfies Record<string, Recording>;
export type Key = keyof typeof wordsAndLines;

const strangers = ['strangers-ivan-hello', 'strangers-you-introduce', 'strangers-ivan-name', 'strangers-you-pleased'] as const;
const reply = ['reply-question', 'reply-name'] as const;
/** Both voices of one take, the first speaker first, as in voices.tsv and recordings.tsv. */
const conversation = (keys: readonly Key[], partner: string) => ({
  uk: keys.map((key) => wordsAndLines[key].uk).join(' '),
  en: keys.map((key) => wordsAndLines[key].en).join(' '),
  source: gemini, voice: 'computer-Puck and computer-Leda', voices: { [partner]: 'Puck', You: 'Leda' },
});
/** This page plays none of these. The public editions of lessons 2 to 10 do, so the older recordings keep their names here.
 * Each one goes, with its file and its row in voices.tsv, when the last of its lessons has another recording. */
export const forOtherLessons = {
  metro: ohoiko('метро́', 'metro', 'ph-places/'),
  yevro: ohoiko('є́вро', 'euro', 'ph-numbers/'),
  'you-dobryi-den': by('svitlana', `${commons}Uk-`)('До́брий день!', 'Hello!', 'добрий_день.ogg'),
  abetka: halia('абе́тка', 'alphabet', 'абетка.ogg'),
  andrii: zhenia('Андрі́й', 'Andrii', 'Андрій.ogg'),
  gudzyk: halia('ґу́дзик', 'button', 'ґудзик.ogg'),
  ivan: zhenia('Іва́н', 'Ivan', 'Іван.ogg'),
  kyiv: tohaomg('Ки́їв', 'Kyiv', 'Київ.wav'),
  oksana: zhenia('Окса́на', 'Oksana', 'Оксана.ogg'),
  olena: zhenia('Оле́на', 'Olena', 'Олена.ogg'),
  olha: zhenia('О́льга', 'Olha', 'Ольга.ogg'),
  teatr: halia('теа́тр', 'theatre', 'театр.ogg'),
  zhurnal: halia('журна́л', 'magazine', 'журнал.ogg'),
  kava: halia('ка́ва', 'coffee', 'кава.ogg'),
  moloko: halia('молоко́', 'milk', 'молоко.ogg'),
  sup: halia('суп', 'soup', 'суп.ogg'),
  'vowel-a': halia('а', 'the vowel А', 'а.ogg'),
  'vowel-i': halia('і', 'the vowel І', 'і.ogg'),
  'vowel-o': tohaomg('о', 'the vowel О', 'О.wav'),
  'vowel-u': halia('у', 'the vowel У', 'у.ogg'),
} satisfies Record<string, Recording>;
export const recordings = {
  ...wordsAndLines,
  'conversation-lesson-01-strangers': conversation(strangers, 'Ivan'),
  'conversation-lesson-01-reply': conversation(reply, 'Stranger'),
  ...forOtherLessons,
};

const url = (key: keyof typeof recordings) => `/audio/a1/lesson-01/${key}.mp3`;
export const say = (key: Key): ItemSound & { en: string } => ({ url: url(key), text: recordings[key].uk, en: recordings[key].en });
const sound = (key: keyof typeof recordings): ItemSound => ({ url: url(key), text: recordings[key].uk });
const said = (...keys: Key[]) => keys.map(sound);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [recordings[key].uk, url(key)]));
const cards = (...keys: Key[]) => keys.map(say);

/* ---------- What the text shows ---------- */
const pair = (key: Key, mark: string) => ({ ...say(key), mark });
const withPicture = (key: Key, name: Parameters<typeof thing>[0]) => ({ ...say(key), image: thing(name) });

/** Each vowel alone, then in three words. */
export const vowels = ([
  ['А', 'vowel-a-leda', ['tak', 'mama', 'brat']],
  ['О', 'vowel-o-leda', ['sto', 'vona', 'moloko-anna']],
  ['У', 'vowel-u-leda', ['tut', 'sup-anna', 'muzei']],
  ['І', 'vowel-i-leda', ['ni', 'sim', 'taksi']],
  ['Е', 'vowel-e', ['de', 'den', 'apteka']],
  ['И', 'vowel-y', ['my', 'syn', 'try']],
] as [string, Key, Key[]][]).map(([letter, alone, words]) => ({ letter, alone: say(alone), words: cards(...words) }));

/* ---------- The alphabet: print, hand, one word, Anna Ohoiko's video ---------- */
const alphabetRows: [upper: string, lower: string, word: Key, video: string][] = [
  ['А', 'а', 'apteka', 'hvB3VpcR3ZE'], ['Б', 'б', 'bank', 'V1hxBE_JbGg'], ['В', 'в', 'voda', 'aFcvYfvQ2X4'],
  ['Г', 'г', 'hotel', 'gVnclpSI0DU'], ['Ґ', 'ґ', 'gudzyk-leda', 'gNjHqjTW9WQ'], ['Д', 'д', 'de', 'g4Bh-lqzd48'],
  ['Е', 'е', 'ekzamen', 'KFlsroBW0dk'], ['Є', 'є', 'yevro-word', 'O0bwRyyBQSc'], ['Ж', 'ж', 'zhurnal-leda', 'dIrGVcqPwqM'],
  ['З', 'з', 'zebra', 'BhASNxitC1A'], ['И', 'и', 'syn', 'W-1rCu0indE'], ['І', 'і', 'ivan-leda', 'Z9TH0H4ShGo'],
  ['Ї', 'ї', 'kyiv-leda', 'UcjdjQXhAY8'], ['Й', 'й', 'muzei', 'aq0cjB90s3w'], ['К', 'к', 'kava-anna', 'J7sGEI4-xJo'],
  ['Л', 'л', 'lymon', 'v6-3Xg52Buk'], ['М', 'м', 'mama', 'Ez95H4ibuJo'], ['Н', 'н', 'ni', 'vNUfiKHPYaU'],
  ['О', 'о', 'olha-leda', 'gJFxRIPRZbI'], ['П', 'п', 'pryvit', 'JksSjjxyW5Y'], ['Р', 'р', 'restoran', 'fMGsQ5KPQgg'],
  ['С', 'с', 'sup-anna', '7UsFBgSL91E'], ['Т', 'т', 'taksi', 'm-jcLR_gK0k'], ['У', 'у', 'ukraina', 'VB1O6PmtYRU'],
  ['Ф', 'ф', 'futbol', 'haHRsFFZRQI'], ['Х', 'х', 'khto', 'vpr58zJSJKc'], ['Ц', 'ц', 'tsentr', 'u44eCjR2Oz8'],
  ['Ч', 'ч', 'chai', 'UsJkbdsY2RA'], ['Ш', 'ш', 'shkola', '1D-6MIw3OXY'], ['Щ', 'щ', 'borshch', 'QmBLieIuf6Q'],
  ['Ь', 'ь', 'den', 'cJlal8XKBxo'], ['Ю', 'ю', 'menyu', '9JdIBYCTWGw'], ['Я', 'я', 'ya', 'yhSAf41LX8I'],
];
export const alphabet = alphabetRows.map(([upper, lower, word, video]) => ({
  upper, lower, video, handwriting: handwritingImage(upper === 'Ь' ? lower : `${upper} ${lower}`), // no word begins with ь, so its handwritten form is only small
  key_word: recordings[word].uk, note: recordings[word].en, sound: url(word),
  sound_type: 'АЕЄИІЇОУЮЯ'.includes(upper) ? 'vowel' : upper === 'Ь' ? 'special' : 'consonant',
}));
const videoOf = (letter: string) => alphabet.find(({ upper }) => upper === letter)!.video;

/* ---------- Exercises ---------- */
type Option = [text: string, correct: boolean, why: string];
type Extra = { host?: { kind: 'audio'; url: string; label: string }; image?: { src: string; alt: string }; option_media?: { kind: 'image'; src: string; alt: string }[] };
const ask = (question: string, options: Option[], sounds: ItemSound[], extra: Extra = {}) => ({
  question, options: options.map(([option, correct]) => ({ text: option, correct })), optionWhy: options.map(([, , why]) => why), sounds, ...extra,
});
const hear = (key: Key, label: string): Extra => ({ host: { kind: 'audio', url: url(key), label } });
const readSign = (kind: Parameters<typeof sign>[0], word: string, key: Key, options: Option[]) =>
  ask('What does the sign say?', options, said(key), { image: { src: sign(kind, word, true), alt: `A sign reading ${word}` } });
const byHand = (word: string, key: Key, others: [Key, string][], alt: string, why: string) =>
  ask('Which word is written here?', [[recordings[key].uk, true, why], ...others.map(([other, reason]): Option => [recordings[other].uk, false, reason])],
    said(key, ...others.map(([other]) => other)), { image: { src: handwritingImage(word), alt } });
const firstVowel = (key: Key, answer: string, others: string[], n: number) =>
  ask('Which vowel starts this name?', [answer, ...others].map((vowel): Option =>
    [vowel, vowel === answer, vowel === answer ? `${recordings[key].uk} begins with ${answer}.` : `${vowel} isn’t the first vowel here.`]), said(key), hear(key, `name ${n}`));
const pictured = (key: Key, answer: Parameters<typeof thing>[0], others: Parameters<typeof thing>[0][], n: number) => {
  const names = { juice: 'sik', cheese: 'syr', soup: 'sup-anna', cat: 'kit', whale: 'kyt' } as const;
  const all = [answer, ...others];
  return ask('Which picture matches the word?', all.map((name): Option => [name, name === answer, `“${name}” is ${recordings[names[name]].uk}.`]), said(key), {
    ...hear(key, `word ${n}`), option_media: all.map((name) => ({ kind: 'image', src: thing(name), alt: name })),
  });
};
const situation = (question: string, options: [Key, boolean, string][]) =>
  ask(question, options.map(([key, correct, why]) => [recordings[key].uk, correct, why]), said(options.find(([, correct]) => correct)![0]));
const gap = (sentence: string, answer: 'і' | 'и', key: Key): FillInQuestionProps => ({
  sentence, answer, options: ['і', 'и'], mode: 'orthography', sound: sound(key), explanation: `${recordings[key].uk}: ${recordings[key].en}`,
});
const HI = 'Приві́т! is a casual “hi” for friends and family.';
const HELLO = 'До́брий день! is a polite daytime greeting.';
const NAME = 'Your name goes after Мене́ зва́ти …';
const NICE = 'Ду́же приє́мно! means “Nice to meet you!”';
const QUESTION = 'Як вас зва́ти? asks the other person’s name.';

export const exercises = {
  signs: [
    readSign('taxi', 'ТАКСІ', 'taksi', [['a taxi', true, 'ТАКСІ means “taxi”.'], ['a tax office', false, 'This sign is for a ride across town.'], ['a tattoo', false, 'The last three letters complete the word for “taxi”.']]),
    readSign('metro', 'МЕТРО', 'metro-word', [['the metro', true, 'МЕТРО means “metro”.'], ['a market', false, 'Here М starts the five-letter word for “metro”.'], ['a parking meter', false, 'The P shape before the final O is the clue to “metro”.']]),
    readSign('theatre', 'ТЕАТР', 'teatr-leda', [['a theatre', true, 'ТЕАТР means “theatre”.'], ['a tea room', false, 'The first three letters are only part of “theatre”.'], ['a tyre shop', false, 'This is the word for “theatre” you heard earlier.']]),
    readSign('restaurant', 'РЕСТОРАН', 'restoran', [['a restaurant', true, 'РЕСТОРАН means “restaurant”.'], ['a rest room', false, 'This is a place to eat.'], ['a post office', false, 'This is the restaurant sign with the P shape.']]),
    readSign('cafe', 'КАВА', 'kava-anna', [['coffee', true, 'КАВА means “coffee”.'], ['a cave', false, 'This is the word on the café sign.'], ['cake', false, 'The sign names a drink.']]),
  ],
  find: ([
    ['В', 'Б В З в Ь В ф', 'vona'], ['Н', 'Н К н П и Н м', 'ni'], ['Р', 'Я Р п р Ф Р ь', 'restoran'], ['У', 'У Ч у Х й У ц', 'tut'],
  ] as [string, string, Key][]).map(([letter, row, key]) => ({
    text: row, correctWords: [letter, letter.toLowerCase()], sound: sound(key), instruction: `${letter} ${letter.toLowerCase()}`,
  })),
  handLetters: ([
    ['т', ['м', 'п'], 'tato', 'A letter with two rounded arches', 'The two arches belong to т.', ['Handwritten м has two sharp peaks.', 'Handwritten п has just one arch.']],
    ['и', ['у', 'н'], 'syn', 'A letter open at the top and rounded below', 'The curve of и rests on the line.', ['The loop of у dips below the line.', 'A bar joins the two sides of н.']],
    ['п', ['л', 'н'], 'sup-anna', 'A letter with one rounded arch', 'The single arch belongs to п.', ['Handwritten л has a pointed top.', 'A bar joins the two sides of н.']],
    ['д', ['у', 'б'], 'de', 'An oval with a loop below the line', 'The oval and loop belong to д.', ['Handwritten у is open at the top.', 'The tail of б goes upwards.']],
    ['г', ['з', 'ч'], 'hotel', 'A small wave resting on the line', 'The short wave is г.', ['The loop of з goes below the line.', 'Handwritten ч has a straight back.']],
  ] as [string, string[], Key, string, string, string[]][]).map(([answer, distractors, key, alt, why, whyNot]) => ({
    emoji: handwritingImage(answer), alt, answer, distractors, optionWhy: [why, ...whyNot], sound: sound(key),
  })),
  handWords: [
    byHand('мама', 'mama', [['tato', 'та́то ends in о.'], ['tak', 'так has only three letters.']], 'Four letters in two identical pairs', 'The same pair of letters appears twice.'),
    byHand('тато', 'tato', [['mama', 'The first letter has the two rounded arches of т.'], ['tut', 'тут has only three letters.']], 'Four letters ending in a circle', 'The word ends in о.'),
    byHand('тут', 'tut', [['tak', 'All three letters of так stay on the line.'], ['kit', 'The middle letter of кіт has a dot.']], 'Three letters with a loop below the middle one', 'The loop below the line belongs to у.'),
    byHand('так', 'tak', [['tato', 'та́то has four letters.'], ['tut', 'The middle letter of тут dips below the line.']], 'Three letters, all on the line', 'The third letter is к.'),
  ],
  writeGuide: { letters: letterGuides('А', 'М', 'Т', 'О', 'У', 'К'), words: ['мама', 'тато', 'так'] },
  write: { letters: ['А а', 'М м', 'Т т', 'О о', 'У у', 'К к', 'мама', 'тато', 'так'], copy: 'так', sounds: cards('mama', 'tato', 'tak') },
  watchVowels: vowels.map(({ letter }) => ({ video: `https://www.youtube.com/watch?v=${videoOf(letter)}`, letter: `${letter} ${letter.toLowerCase()}` })),
  firstVowel: [
    firstVowel('ivan-leda', 'І', ['А', 'О'], 1), firstVowel('oksana-leda', 'О', ['У', 'А'], 2), firstVowel('andrii-leda', 'А', ['І', 'У'], 3),
    firstVowel('ukraina', 'У', ['О', 'І'], 4), firstVowel('iryna', 'І', ['А', 'О'], 5),
  ],
  gaps: [gap('н___', 'і', 'ni'), gap('с___н', 'и', 'syn'), gap('с___м', 'і', 'sim'), gap('тр___', 'и', 'try'), gap('м___', 'и', 'my'), gap('такс___', 'і', 'taksi')],
  pictures: [
    pictured('syr', 'cheese', ['juice', 'soup'], 1), pictured('kyt', 'whale', ['cat'], 2), pictured('sup-anna', 'soup', ['cheese', 'juice'], 3),
    pictured('kit', 'cat', ['whale'], 4), pictured('sik', 'juice', ['soup', 'cheese'], 5),
  ],
  syllables: ([['sik', 1], ['kava-anna', 2], ['moloko-anna', 3], ['apteka', 3], ['supermarket', 4]] as [Key, number][]).map(([key, correct]) => ({
    word: recordings[key].uk, translation: recordings[key].en, correct, sound: sound(key),
  })),
  strong: said('mama', 'voda', 'apteka', 'tato', 'restoran', 'moloko-anna'),
  build: ([['т і к', 'kit'], ['р с и', 'syr'], ['в а к а', 'kava-anna'], ['р о м е т', 'metro-word'], ['т р а е т', 'teatr-leda']] as [string, Key][])
    .map(([scrambled, key]) => ({ scrambled, answer: recordings[key].uk, explanation: recordings[key].en, sound: sound(key) })),
  type: ([['ні', 'ni'], ['тато', 'tato'], ['син', 'syn'], ['кіт', 'kit'], ['кава', 'kava-anna'], ['вона', 'vona']] as [string, Key][])
    .map(([answer, key], index): TypeWordsItem => ({ prompt: `Word ${index + 1}`, answers: [answer], sound: sound(key) })),
  phrases: {
    pairs: (['pryvit', 'dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno'] as const).map((key, index) => ({
      left: recordings[key].uk, right: recordings[key].en, why: [HI, HELLO, QUESTION, NAME, NICE][index],
    })),
    sounds: byText('pryvit', 'dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno'),
  },
  situations: [
    situation('It’s evening. You greet a close friend at the door.', [['pryvit', true, HI], ['dobryi-den', false, HELLO], ['mene-zvaty', false, NAME]]),
    situation('It’s noon. You walk into a pharmacy where you don’t know anybody.', [['dobryi-den', true, HELLO], ['pryvit', false, HI], ['duzhe-pryiemno', false, NICE]]),
    situation(`Someone asks you **${recordings['reply-question'].uk}**`, [['reply-name', true, NAME], ['pryvit', false, HI], ['duzhe-pryiemno', false, NICE]]),
    situation('Someone has just told you their name.', [['duzhe-pryiemno', true, NICE], ['reply-question', false, QUESTION], ['pryvit', false, HI]]),
  ],
  talk: ([
    ['Anna', 'anna-hello'], ['You', 'dobryi-den', 'Hello!'], ['Anna', 'yak-vas-zvaty'],
    ['You', 'reply-name'], ['Anna', 'duzhe-pryiemno'], ['You', 'duzhe-pryiemno'],
  ] as [string, Key, string?][]).map(([speaker, key, en = recordings[key].en]) => ({
    speaker, text: recordings[key].uk, translationEn: en,
    ...(speaker === 'Anna' && { audioUrl: url(key) }),
  })),
  order: {
    items: (['strangers-ivan-name', 'strangers-ivan-hello', 'strangers-you-pleased', 'strangers-you-introduce'] as const).map((key) => recordings[key].uk),
    correct_order: [1, 3, 0, 2],
    explanation: 'Ivan greets you. You return the greeting, introduce yourself and ask his name. He answers, and you say you’re pleased to meet him.',
    sounds: byText(...strangers),
    conversation: sound('conversation-lesson-01-strangers'),
  },
  sort: (() => {
    const groups: Record<string, Key[]> = {
      Family: ['mama', 'tato', 'brat', 'syn'], 'Food and drink': ['kava-anna', 'syr', 'sup-anna', 'moloko-anna'], Places: ['apteka', 'muzei', 'restoran', 'teatr-leda'],
    };
    return {
      groups: Object.fromEntries(Object.entries(groups).map(([name, keys]) => [name, keys.map((key) => ({ text: recordings[key].uk, why: `${recordings[key].uk} means “${recordings[key].en}”.` }))])),
      sounds: byText(...Object.values(groups).flat()),
    };
  })(),
  check: [
    ask('Which word means “cat”?', [['кіт', true, 'кіт has і in the middle.'], ['кит', false, 'кит means “whale”.'], ['сік', false, 'сік means “juice”.']], said('kit', 'kyt', 'sik')),
    ask('Which vowel is missing in **с_р**?', [['и', true, 'сир means “cheese”.'], ['і', false, 'The vowel і appears in сік, “juice”.'], ['у', false, 'The vowel у appears in суп, “soup”.']], said('syr'), hear('syr', 'question 2')),
    ask('Which vowel carries the stress in **вода**?', [['the first', false, 'The first vowel carries the stress in ма́ма. Here it’s the second.'], ['the second', true, 'In вода́ the stress falls on the second vowel.']], said('voda'), hear('voda', 'question 3')),
    ask('Which word is written here?', [['та́то', true, 'The word ends in о.'], ['ма́ма', false, 'The first letter has the two arches of т.'], ['так', false, 'так has only three letters.']], said('tato', 'mama', 'tak'), { image: { src: handwritingImage('тато'), alt: 'Four letters ending in a circle' } }),
    ask('How would you reply?', [['Мене́ зва́ти …', true, NAME], ['Приві́т!', false, 'Приві́т! is a casual “hi”. The question asks for your name.'], ['Так.', false, 'так means “yes”. The question asks for your name.']], said('reply-name'), hear('reply-question', 'question 5')),
  ],
};
/** The 13 letters of the typing exercise, in the order of a Ukrainian keyboard. */
export const keyboard = [['у', 'к', 'е', 'н'], ['і', 'в', 'а', 'р', 'о'], ['с', 'м', 'и', 'т']];

export const words = {
  first: cards('tak', 'ni', 'ya', 'tut', 'khto', 'de', 'mama', 'tato', 'voda', 'kava-anna'),
  more: cards('abetka-leda', 'apteka', 'brat', 'vona', 'den', 'kyt', 'kit', 'metro-word', 'my', 'moloko-anna', 'muzei', 'restoran', 'syn', 'syr', 'sik', 'sim', 'sklad', 'sto', 'sup-anna', 'supermarket', 'taksi', 'teatr-leda', 'tema', 'try'),
};

const listed = new Intl.ListFormat('en-GB', { type: 'conjunction' });
/** Anna Ohoiko’s pages, by the last part of their address. */
const annaPages: Record<string, string> = {
  'ph-essential/': 'essential words and phrases', 'ph-places/': 'places', 'ph-numbers/': 'numbers', 'ph-needs/': 'basic needs',
  'ph-food/': 'food', 'ph-education/': 'education', 'vocabulary-family/': 'family', 'animals-in-ukrainian-with-audio/': 'animals',
  'ukrainian-national-symbols/': 'national symbols', 'support-ukrainian-military/': 'words of support', 'episode3/': 'introducing yourself',
};
const annaReads = listed.format(Object.entries(annaPages).map(([page, name]) =>
  `[${name}](${anna}${page}) (${(Object.values(wordsAndLines) as Recording[]).filter(({ source }) => source === anna + page).map(({ en }) => en.replace(/^I$/, '“I”')).join(', ')})`));

/* ---------- The lesson, in the order of the page ---------- */
export const lesson: Lesson = {
  number: 1,
  title: 'Hello!',
  subtitle: 'The alphabet and the vowels',
  description: 'Ukrainian letters, vowels and word stress, with a first conversation.',
  everyWordAloud: true,
  linesFirst: true,
  sounds: Object.fromEntries((Object.keys(wordsAndLines) as Key[]).map((key) => [key, sound(key)])),
  cover: {
    scene: street,
    lead: 'Приві́т! Hi!',
    text: ['That greeting has two syllables. The stroke above **і** marks the stressed one. Here the stress falls on the second.'],
  },
  parts: [
    {
      id: 'ukrainian',
      title: 'Your first words',
      blocks: [
        { p: 'Ukrainian is the state language of Ukraine. You may already recognise the words for “taxi”, “restaurant” and “theatre” by ear.' },
        { row: said('taksi', 'restoran', 'teatr-leda') },
        { p: 'Ukrainian has no articles, so кіт can mean “a cat” or “the cat”.' },
        { p: 'Я тут means “I’m here”. The two words are “I” and “here”. There’s no separate word for “am” in this sentence.' },
        { p: 'Ukrainian spelling is fairly regular. Once you know the letters, you can often read a new word aloud.' },
      ],
    },
    {
      id: 'alphabet',
      title: 'The alphabet',
      blocks: [
        { scene: shelf },
        { p: 'The Ukrainian alphabet, абе́тка, has 33 Cyrillic letters. In the next lessons we’ll get to know them a few at a time.' },
        { heading: 'Seven familiar shapes' },
        { letters: ['А', 'Е', 'І', 'К', 'М', 'О', 'Т'] },
        { p: 'These seven capitals look familiar from English. The five words below use only those letters, in lowercase.' },
        { words: cards('mama', 'tato', 'kit', 'tak', 'tema') },
        { heading: 'A restaurant in Kyiv' },
        { letters: ['В', 'Н', 'Р', 'С', 'У', 'Х'] },
        { p: 'These six shapes can be misleading. The sign **РЕСТОРАН** seems to start with an English P. It’s a word you’ve already heard — рестора́н, “restaurant”. In метро́ (“metro”, a city railway that is often underground), the same shape comes just before the final O. At the café next door, ка́ва means “coffee”.' },
        { pictures: [
          { src: sign('restaurant', 'РЕСТОРАН'), alt: 'A restaurant sign reading РЕСТОРАН' },
          { src: metroSign, alt: 'A big green letter М on a post at the entrance of a metro station', caption: 'A metro sign in Kyiv. [Photo: Roland Geider, public domain](https://commons.wikimedia.org/wiki/File:Kiev_metro_-_metro_sign.jpg)' },
          { src: sign('cafe', 'КАВА'), alt: 'A café sign reading КАВА' },
        ] },
        { words: [pair('vona', 'в'), pair('ni', 'н'), pair('restoran', 'р'), pair('sto', 'с'), pair('tut', 'у'), pair('khto', 'х')] },
        { heading: 'Joined handwriting' },
        { p: 'Some letters change shape in joined handwriting. The first four may remind you of the English letters *m*, *u*, *n* and *g*, in that order, and the fifth is a short wave.' },
        { byHand: ['т', 'и', 'п', 'д', 'г'].map((letter) => ({ letter, image: handwritingImage(letter) })) },
        { p: 'These shapes aren’t only for writing by hand. In books, words in italics use most of them too: *т*, *и*, *п*, *г*. The italic *д* can have its tail at the bottom, as in handwriting, or at the top.' },
        { heading: 'All 33 letters' },
        { p: 'Each card shows one letter in print and by hand, along with a word or name. Blue borders mark the ten vowel letters, and the green one marks **ь**, the soft sign. If you’re curious, Anna Ohoiko teaches each letter in a short video.' },
        { alphabet },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'Signs', instruction: 'Choose what each sign means.', questions: exercises.signs } },
        { exercise: { kind: 'find', name: 'Capitals and lowercase letters', instruction: 'Tap all three matches in each set, including lowercase.', rows: exercises.find } },
        { exercise: { kind: 'picture-to-letter', name: 'Handwritten letters', title: 'Which letter is it?', instruction: 'Choose the matching letter in print.', items: exercises.handLetters } },
        { exercise: { kind: 'quiz', name: 'Handwritten words', instruction: 'Choose the matching word in print.', questions: exercises.handWords } },
        { heading: 'How six letters are written' },
        { p: 'Printed letters stand apart. In handwriting the pen stays on the paper as long as it can, so corners become curves and most letters end in a stroke that runs into the next one. The letters lean to the right.' },
        { p: 'In the drawings of two joined letters, the red ring only marks the place where they join. You don’t write it.' },
        { guide: exercises.writeGuide },
        { exercise: { kind: 'handwriting', guided: true, name: 'Handwriting practice', instruction: 'Trace the letters and words, then copy the last word.', lines: exercises.write.letters, copy: exercises.write.copy, sounds: exercises.write.sounds } },
      ],
    },
    {
      id: 'vowels',
      title: 'The vowels',
      blocks: [
        { p: 'Ukrainian has ten vowel letters and six vowel sounds. These six names introduce all six.' },
        { words: [pair('andrii-leda', 'А'), pair('olha-leda', 'О́'), pair('ukraina', 'У'), pair('ivan-leda', 'І'), pair('olena-leda', 'е́'), pair('iryna', 'и́')] },
        { p: 'The first four names begin with the vowel shown in blue. In the last two it’s the second vowel — **е** in Оле́на and **и** in Іри́на. Very few Ukrainian words begin with **И**.' },
        { heading: 'Six vowels on their own and in words' },
        { vowels },
        { p: 'The other four vowel letters, **Є**, **Ї**, **Ю** and **Я**, come later in the course.' },
        { heading: 'Different vowels, different words' },
        { p: '**і** and **и** are two different vowels. One vowel changes the meaning: the word for “cat” has **і**, and the word for “whale” has **и**. In upright print, **і** has a dot and **и** looks like a backwards N.' },
        { words: [withPicture('kit', 'cat'), withPicture('kyt', 'whale')] },
        { p: 'The words for juice, cheese and soup show three of the six vowels: **і**, **и** and **у**.' },
        { words: [withPicture('sik', 'juice'), withPicture('syr', 'cheese'), withPicture('sup-anna', 'soup')] },
        { heading: 'Stress' },
        { p: 'A syllable, склад in Ukrainian, is a part of a word with one vowel in it. So ма́ма has two syllables and апте́ка has three. One syllable stands out: it is stressed. Different words have it in different places, so you learn the stress together with the word.' },
        { words: [{ ...say('mama'), place: 'at the start' }, { ...say('apteka'), place: 'in the middle' }, { ...say('voda'), place: 'at the end' }] },
        { p: 'As in the greeting, the stress mark goes above the stressed vowel (**а́**). It’s common in dictionaries and textbooks, rare on signs and in messages. Words with one syllable don’t need it.' },
        { p: 'In молоко́ (“milk”), all three vowels are **О**. Only the last one is stressed.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'watch', name: 'Six vowels with Anna', instruction: 'Repeat each vowel after Anna.', items: exercises.watchVowels } },
        { exercise: { kind: 'quiz', name: 'The first vowel', instruction: 'Choose the first vowel you hear in each name.', questions: exercises.firstVowel } },
        { exercise: { kind: 'fill-in', name: 'The missing vowel', instruction: 'Listen and choose the missing vowel.', items: exercises.gaps } },
        { exercise: { kind: 'quiz', name: 'Words and pictures', instruction: 'Choose the picture that matches the word you hear.', questions: exercises.pictures } },
        { exercise: { kind: 'syllables', name: 'Syllables', instruction: 'Listen and count the syllables.', items: exercises.syllables, maxCount: 4 } },
        { exercise: { kind: 'stress', name: 'Word stress', instruction: 'Listen and choose the stressed vowel.', sounds: exercises.strong } },
        { exercise: { kind: 'anagram', name: 'Letter order', instruction: 'Listen and put the letters in order.', items: exercises.build } },
        { exercise: { kind: 'type', name: 'Spelling', instruction: 'Type the word you hear without the stress mark.', items: exercises.type, rows: keyboard } },
      ],
    },
    {
      id: 'hello',
      title: 'Meeting someone',
      blocks: [
        { scene: birds },
        { p: 'Приві́т! is an informal “hi” for friends, family and children. До́брий день! is a polite daytime greeting. It works just as well with a stranger as with the pharmacist you see every week.' },
        { list: cards('pryvit', 'dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno') },
        { p: 'Here’s a polite way to ask someone’s name. Your name goes straight after the two words of the reply.' },
        { table: [
          ['Stranger', '{reply-question}', recordings['reply-question'].en],
          ['You', '{reply-name}', recordings['reply-name'].en],
        ], conversation: sound('conversation-lesson-01-reply') },
        { p: 'In this question **вас** means “you”, said politely to one person, or to several people. It isn’t the only Ukrainian word for “you”: other sentences need another form, and with one friend or child you usually use another word. You’ll meet those later in the course.' },
        { p: 'When someone has told you their name, you can say Ду́же приє́мно!' },
        { heading: 'Exercises' },
        { exercise: { kind: 'match', name: 'Five phrases', instruction: 'Tap each phrase to hear it, then tap its meaning.', ...exercises.phrases } },
        { exercise: { kind: 'quiz', name: 'What do you say?', instruction: 'Choose what you’d say in each situation.', questions: exercises.situations } },
        { p: 'You’re at a table for two at a language class. Your partner has just arrived.' },
        { p: 'In this conversation you’re Olena. Here are the four lines, first Ivan’s two and then your two.' },
        { table: (['strangers-ivan-hello', 'strangers-ivan-name', 'strangers-you-introduce', 'strangers-you-pleased'] as const)
          .map((key) => [key.includes('-you-') ? 'You' : 'Ivan', `{${key}}`, recordings[key].en]) },
        { exercise: { kind: 'order', name: 'Two strangers', instruction: 'Your partner greets you. Introduce yourself as Olena, ask his name and say you’re pleased to meet him. Tap the lines in order.', ...exercises.order } },
        { exercise: { kind: 'talk', name: 'You and Anna', instruction: 'Play each of Anna’s lines, then say your next line aloud.', title: 'A first meeting', exchanges: exercises.talk, conversation: false } },
      ],
    },
    {
      id: 'words',
      title: 'Words from this lesson',
      blocks: [
        { scene: reader },
        { heading: 'Ten to start with' },
        { list: words.first, columns: 2 },
        { heading: 'More words you’ve met' },
        { list: words.more, columns: 2 },
        { exercise: { kind: 'sort', name: 'Family, food and places', instruction: 'Tap each word to hear it, then choose its group.', ...exercises.sort } },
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
      'The recordings were trimmed for the lesson.',
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads most of the words. They come from her pages about ${annaReads}. The [letter videos](${anna}ukrainian-alphabet/) are hers too.`,
      `The six vowels, the other words and names, and your lines use a computer-made voice from [Google Gemini](${gemini}) called Leda. Another one, Puck, reads the lines of the stranger and of Ivan.`,
      'Learn Ukrainian provided the illustrations and handwriting.',
      `The birds follow [a toy whistle](${honchar}1121) by Yurii Iliuk from Kosiv, the ram [a vessel](${honchar}2977) from Pistyn, and the reader’s sleeve [a shirt](${honchar}3275) from Berezna. All three objects are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
    ],
  },
};
