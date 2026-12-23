import type { FillInQuestionProps } from '../../../../components/FillIn';
import { handwritingImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import type { TypeWordsItem } from '../../../../components/TypeWords';
import { sign, thing } from './pictures';

/**
 * Lesson 1, “The alphabet and the vowels”. Every Ukrainian string of the page is in this file.
 * A word reaches the page through `recordings`, so no word can appear without its sound;
 * site/tests/unit/a1-lesson-01.test.tsx checks that.
 */
const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
type Voice = 'anna' | 'halia' | 'zhenia' | 'svitlana' | 'tohaomg' | 'andriana';
interface Recording { uk: string; en: string; voice: Voice; source: string }
const by = (voice: Voice, base: string) => (uk: string, en: string, source: string): Recording =>
  ({ uk, en, voice, source: base + source });
const ohoiko = by('anna', anna);
const halia = by('halia', `${commons}Uk-`);
const zhenia = by('zhenia', `${commons}Uk-`);
const svitlana = by('svitlana', `${commons}Uk-`);
const tohaomg = by('tohaomg', `${commons}LL-Q8798_(ukr)-Tohaomg-`);
const andriana = by('andriana', `${commons}LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-`);

/** The key is the file name in site/public/audio/a1/lesson-01. */
export const recordings = {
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
  'ya-tut': ohoiko('Я тут', 'I am here', 'support-ukrainian-military/'),
  pryvit: ohoiko('Приві́т!', 'Hi!', 'ph-essential/'),
  'dobryi-den': ohoiko('До́брий день!', 'Hello! Good afternoon!', 'ph-essential/'),
  'yak-vas-zvaty': ohoiko('Як вас зва́ти?', 'What is your name?', 'ph-essential/'),
  'mene-zvaty': ohoiko('Мене́ зва́ти …', 'My name is …', 'ph-essential/'),
  'duzhe-pryiemno': ohoiko('Ду́же приє́мно!', 'Nice to meet you!', 'ph-essential/'),
  kit: halia('кіт', 'cat', 'кіт.ogg'),
  kyt: halia('кит', 'whale', 'кит.ogg'),
  sik: halia('сік', 'juice', 'сік.ogg'),
  syr: halia('сир', 'cheese', 'сир.ogg'),
  sup: halia('суп', 'soup', 'суп.ogg'),
  kava: halia('ка́ва', 'coffee', 'кава.ogg'),
  moloko: halia('молоко́', 'milk', 'молоко.ogg'),
  metro: halia('метро́', 'underground', 'метро.ogg'),
  teatr: halia('теа́тр', 'theatre', 'театр.ogg'),
  abetka: halia('абе́тка', 'alphabet', 'абетка.ogg'),
  gudzyk: halia('ґу́дзик', 'button', 'ґудзик.ogg'),
  yevro: halia('є́вро', 'euro', 'євро.ogg'),
  zhurnal: halia('журна́л', 'magazine', 'журнал.ogg'),
  zoopark: halia('зоопа́рк', 'zoo', 'зоопарк.ogg'),
  lymon: halia('лимо́н', 'lemon', 'лимон.ogg'),
  menyu: halia('меню́', 'menu', 'меню.ogg'),
  tsentr: halia('центр', 'centre', 'центр.ogg'),
  chai: halia('чай', 'tea', 'чай.ogg'),
  andrii: zhenia('Андрі́й', 'Andrii', 'Андрій.ogg'),
  olha: zhenia('О́льга', 'Olha', 'Ольга.ogg'),
  ukraina: zhenia('Украї́на', 'Ukraine', 'Україна.ogg'),
  ivan: zhenia('Іва́н', 'Ivan', 'Іван.ogg'),
  olena: zhenia('Оле́на', 'Olena', 'Олена.ogg'),
  iryna: zhenia('Іри́на', 'Iryna', 'Ірина.ogg'),
  oksana: zhenia('Окса́на', 'Oksana', 'Оксана.ogg'),
  kyiv: zhenia('Ки́їв', 'Kyiv', 'Київ.ogg'),
  'you-dobryi-den': svitlana('До́брий день!', 'Hello! (your line)', 'добрий_день.ogg'),
  'you-duzhe-pryiemno': svitlana('Ду́же приє́мно!', 'Nice to meet you! (your line)', 'дуже_приємно.ogg'),
  'vowel-a': halia('а', 'the vowel A', 'а.ogg'),
  'vowel-u': halia('у', 'the vowel U', 'у.ogg'),
  'vowel-i': halia('і', 'the vowel I', 'і.ogg'),
  'vowel-o': tohaomg('о', 'the vowel O', 'О.wav'),
  'vowel-e': andriana('е', 'the vowel E', 'е.wav'),
  'vowel-y': andriana('и', 'the vowel Y', 'и.wav'),
} satisfies Record<string, Recording>;
export type Key = keyof typeof recordings;

const url = (key: Key) => `/audio/a1/lesson-01/${key}.mp3`;
export const say = (key: Key): ItemSound & { en: string } => ({ url: url(key), text: recordings[key].uk, en: recordings[key].en });
const sound = (key: Key): ItemSound => ({ url: url(key), text: recordings[key].uk });
const said = (...keys: Key[]) => keys.map(sound);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [recordings[key].uk, url(key)]));
const cards = (...keys: Key[]) => keys.map(say);

/* ---------- What the text shows ---------- */
const pair = (key: Key, mark: string) => ({ ...say(key), mark });
export const text = {
  hi: say('pryvit'), stressed: 'і',
  byEar: cards('taksi', 'restoran', 'teatr'),
  cat: say('kit'), iAmHere: say('ya-tut'), alphabet: say('abetka'),
  familiar: ['А', 'Е', 'І', 'К', 'М', 'О', 'Т'],
  familiarWords: cards('mama', 'tato', 'kit', 'tak'),
  other: ['В', 'Н', 'Р', 'С', 'У', 'Х'],
  otherWords: [pair('vona', 'в'), pair('ni', 'н'), pair('restoran', 'р'), pair('sto', 'с'), pair('tut', 'у'), pair('khto', 'х')],
  door: { image: sign('restaurant', 'РЕСТОРАН'), word: say('restoran'), sign: 'РЕСТОРАН' },
  cafe: { image: sign('cafe', 'КАВА'), word: say('kava'), sign: 'КАВА' },
  byHand: ['т', 'и', 'п', 'д'].map((letter) => ({ letter, image: handwritingImage(letter) })),
  names: [pair('andrii', 'А'), pair('olha', 'О́'), pair('ukraina', 'У'), pair('ivan', 'І'), pair('olena', 'е́'), pair('iryna', 'и́')],
  rare: { e: 'Е', y: 'И', late: ['Є', 'Ї', 'Ю', 'Я'] },
  kitchen: [{ ...say('sik'), image: thing('juice') }, { ...say('syr'), image: thing('cheese') }, { ...say('sup'), image: thing('soup') }],
  animals: [{ ...say('kit'), image: thing('cat') }, { ...say('kyt'), image: thing('whale') }],
  close: { i: 'і', y: 'и', s: 'С' },
  stress: [
    { ...say('mama'), place: 'at the start' }, { ...say('apteka'), place: 'in the middle' }, { ...say('voda'), place: 'at the end' },
  ],
  stressMark: 'а́', milk: say('moloko'), o: 'О', mum: say('mama'), pharmacy: say('apteka'),
  phrases: cards('pryvit', 'dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno'),
};
export const phrase = {
  hi: say('pryvit'), hello: say('dobryi-den'), question: say('yak-vas-zvaty'), name: say('mene-zvaty'), nice: say('duzhe-pryiemno'),
};

/** Each vowel alone, then in three words. */
export const vowels = ([
  ['А', 'vowel-a', ['tak', 'mama', 'brat']],
  ['О', 'vowel-o', ['sto', 'vona', 'moloko']],
  ['У', 'vowel-u', ['tut', 'sup', 'muzei']],
  ['І', 'vowel-i', ['ni', 'sim', 'taksi']],
  ['Е', 'vowel-e', ['de', 'den', 'apteka']],
  ['И', 'vowel-y', ['my', 'syn', 'try']],
] as [string, Key, Key[]][]).map(([letter, alone, words]) => ({ letter, alone: say(alone), words: cards(...words) }));

/* ---------- The alphabet: print, hand, one word, Anna Ohoiko's video ---------- */
const alphabetRows: [upper: string, lower: string, word: Key, video: string][] = [
  ['А', 'а', 'apteka', 'hvB3VpcR3ZE'], ['Б', 'б', 'bank', 'V1hxBE_JbGg'], ['В', 'в', 'voda', 'aFcvYfvQ2X4'],
  ['Г', 'г', 'hotel', 'gVnclpSI0DU'], ['Ґ', 'ґ', 'gudzyk', 'gNjHqjTW9WQ'], ['Д', 'д', 'de', 'g4Bh-lqzd48'],
  ['Е', 'е', 'ekzamen', 'KFlsroBW0dk'], ['Є', 'є', 'yevro', 'O0bwRyyBQSc'], ['Ж', 'ж', 'zhurnal', 'dIrGVcqPwqM'],
  ['З', 'з', 'zoopark', 'BhASNxitC1A'], ['И', 'и', 'syn', 'W-1rCu0indE'], ['І', 'і', 'ivan', 'Z9TH0H4ShGo'],
  ['Ї', 'ї', 'kyiv', 'UcjdjQXhAY8'], ['Й', 'й', 'muzei', 'aq0cjB90s3w'], ['К', 'к', 'kava', 'J7sGEI4-xJo'],
  ['Л', 'л', 'lymon', 'v6-3Xg52Buk'], ['М', 'м', 'mama', 'Ez95H4ibuJo'], ['Н', 'н', 'ni', 'vNUfiKHPYaU'],
  ['О', 'о', 'olha', 'gJFxRIPRZbI'], ['П', 'п', 'pryvit', 'JksSjjxyW5Y'], ['Р', 'р', 'restoran', 'fMGsQ5KPQgg'],
  ['С', 'с', 'sup', '7UsFBgSL91E'], ['Т', 'т', 'taksi', 'm-jcLR_gK0k'], ['У', 'у', 'ukraina', 'VB1O6PmtYRU'],
  ['Ф', 'ф', 'futbol', 'haHRsFFZRQI'], ['Х', 'х', 'khto', 'vpr58zJSJKc'], ['Ц', 'ц', 'tsentr', 'u44eCjR2Oz8'],
  ['Ч', 'ч', 'chai', 'UsJkbdsY2RA'], ['Ш', 'ш', 'shkola', '1D-6MIw3OXY'], ['Щ', 'щ', 'borshch', 'QmBLieIuf6Q'],
  ['Ь', 'ь', 'den', 'cJlal8XKBxo'], ['Ю', 'ю', 'menyu', '9JdIBYCTWGw'], ['Я', 'я', 'ya', 'yhSAf41LX8I'],
];
export const alphabet = alphabetRows.map(([upper, lower, word, video]) => ({
  upper, lower, video, handwriting: handwritingImage(`${upper} ${lower}`),
  key_word: recordings[word].uk, note: recordings[word].en, sound: url(word),
  sound_type: 'АЕЄИІЇОУЮЯ'.includes(upper) ? 'vowel' : upper === 'Ь' ? 'special' : 'consonant',
}));
const videoOf = (letter: string) => alphabet.find(({ upper }) => upper === letter)!.video;

/* ---------- Exercises ---------- */
type Option = [text: string, correct: boolean, why: string];
type Extra = { host?: { kind: 'audio'; url: string; label: string }; image?: { src: string; alt: string }; option_media?: ({ kind: 'image'; src: string; alt: string } | { kind: 'audio'; src: string })[] };
const ask = (question: string, options: Option[], sounds: ItemSound[], extra: Extra = {}) => ({
  question, options: options.map(([option, correct]) => ({ text: option, correct })), optionWhy: options.map(([, , why]) => why), sounds, ...extra,
});
const hear = (key: Key, label: string): Extra => ({ host: { kind: 'audio', url: url(key), label } });
const readSign = (kind: Parameters<typeof sign>[0], word: string, key: Key, options: Option[]) =>
  ask('What does the sign say?', options, said(key), { image: { src: sign(kind, word, true), alt: `A sign with the word ${word}` } });
const byHand = (word: string, key: Key, others: [Key, string][], alt: string, why: string) =>
  ask('Which word is it?', [[recordings[key].uk, true, why], ...others.map(([other, reason]): Option => [recordings[other].uk, false, reason])],
    said(key, ...others.map(([other]) => other)), { image: { src: handwritingImage(word), alt } });
const firstVowel = (key: Key, answer: string, others: string[], n: number) =>
  ask('Which vowel comes first?', [answer, ...others].map((vowel): Option =>
    [vowel, vowel === answer, vowel === answer ? `${recordings[key].uk} begins with ${answer}.` : `${vowel} is not the first vowel here.`]), said(key), hear(key, `name ${n}`));
const pictured = (key: Key, answer: Parameters<typeof thing>[0], others: Parameters<typeof thing>[0][], n: number) => {
  const names = { juice: 'sik', cheese: 'syr', soup: 'sup', cat: 'kit', whale: 'kyt' } as const;
  const all = [answer, ...others];
  return ask('Which picture is it?', all.map((name): Option => [name, name === answer, `“${name}” is ${recordings[names[name]].uk}.`]), said(key), {
    ...hear(key, `word ${n}`), option_media: all.map((name) => ({ kind: 'image', src: thing(name), alt: name })),
  });
};
const situation = (question: string, options: [Key, boolean, string][]) =>
  ask(question, options.map(([key, correct, why]) => [recordings[key].uk, correct, why]), said(options.find(([, correct]) => correct)![0]),
    { option_media: options.map(([key]) => ({ kind: 'audio', src: url(key) })) });
const gap = (sentence: string, answer: 'і' | 'и', key: Key): FillInQuestionProps => ({
  sentence, answer, options: ['і', 'и'], mode: 'orthography', sound: sound(key), explanation: `${recordings[key].uk}: ${recordings[key].en}`,
});
const HI = 'Приві́т! is for friends, family and children.';
const HELLO = 'До́брий день! is polite and fits people you don’t know well.';
const NAME = 'Мене́ зва́ти … is how you give your own name.';
const NICE = 'Ду́же приє́мно! comes after you’ve heard a name.';
const QUESTION = 'Як вас зва́ти? asks for a name.';

export const exercises = {
  signs: [
    readSign('taxi', 'ТАКСІ', 'taksi', [['a taxi', true, 'ТАКСІ is a taxi.'], ['a tax office', false, 'It starts the same way, but look at the end of the word.'], ['a tattoo', false, 'Look at the letters after ТА.']]),
    readSign('metro', 'МЕТРО', 'metro', [['an underground train', true, 'МЕТРО is the underground.'], ['a market', false, 'Look at the letters after М.'], ['a parking meter', false, 'Close! But this one takes you across the city.']]),
    readSign('theatre', 'ТЕАТР', 'teatr', [['a theatre', true, 'ТЕАТР is a theatre.'], ['a tea room', false, 'It starts the same way, but look at the end of the word.'], ['a tyre shop', false, 'Look at the middle of the word.']]),
    readSign('restaurant', 'РЕСТОРАН', 'restoran', [['a restaurant', true, 'РЕСТОРАН is a restaurant.'], ['a rest room', false, 'It is longer than that. Think of dinner.'], ['a post office', false, 'It only looks as if it starts with an English P.']]),
    readSign('cafe', 'КАВА', 'kava', [['coffee', true, 'КАВА is coffee.'], ['a cave', false, 'It looks like one. But this sign hangs on a café.'], ['cake', false, 'Something to drink with your cake.']]),
  ],
  find: ([
    ['В', 'Б В З в Ь В ф', 'vona'], ['Н', 'Н К н П и Н м', 'ni'], ['Р', 'Я Р п р Ф Р ь', 'restoran'], ['У', 'У Ч у Х й У ц', 'tut'],
  ] as [string, string, Key][]).map(([letter, row, key]) => ({
    text: row, correctWords: [letter, letter.toLowerCase()], sound: sound(key), instruction: `${letter} ${letter.toLowerCase()}`,
  })),
  handLetters: ([
    ['т', ['м', 'п'], 'tato', 'A handwritten letter with three legs', 'Three legs by hand: that is т.', ['By hand, м starts with a small hook on the line.', 'By hand, п has two legs.']],
    ['и', ['у', 'н'], 'syn', 'A handwritten letter that is open at the top', 'It is open at the top and stays on the line: и.', ['By hand, у goes below the line.', 'By hand, н has a bar in the middle.']],
    ['п', ['л', 'н'], 'pryvit', 'A handwritten letter with an arch', 'An arch with two legs: that is п.', ['By hand, л has a sharp top.', 'By hand, н has a bar in the middle.']],
    ['д', ['у', 'б'], 'de', 'A handwritten letter with a round part and a loop below the line', 'A round part and a loop below the line: д.', ['By hand, у is open at the top.', 'By hand, б has its tail at the top.']],
    ['г', ['з', 'ч'], 'hotel', 'A small wavy handwritten letter that stays on the line', 'A small wave on the line: г.', ['By hand, з goes below the line.', 'By hand, ч has a straight back.']],
  ] as [string, string[], Key, string, string, string[]][]).map(([answer, distractors, key, alt, why, whyNot]) => ({
    emoji: handwritingImage(answer), alt, answer, distractors, optionWhy: [why, ...whyNot], sound: sound(key),
  })),
  handWords: [
    byHand('мама', 'mama', [['tato', 'та́то has о at the end.'], ['tak', 'так has only three letters.']], 'A handwritten word of four letters, the same two twice', 'The same two letters, twice.'),
    byHand('тато', 'tato', [['mama', 'By hand, т has three legs. Here the first letter has two sharp tops.'], ['tut', 'тут has only three letters.']], 'A handwritten word of four letters that ends in a round letter', 'It ends in a round о.'),
    byHand('тут', 'tut', [['tak', 'In так no letter goes below the line.'], ['kit', 'In кіт the middle letter has a dot.']], 'A handwritten word of three letters. The middle letter goes below the line', 'The у in the middle goes below the line.'),
    byHand('так', 'tak', [['tato', 'та́то has four letters.'], ['tut', 'In тут the middle letter goes below the line.']], 'A handwritten word of three letters. No letter goes below the line', 'Three letters, and к at the end.'),
  ],
  write: { letters: ['А а', 'М м', 'Т т', 'О о', 'У у', 'К к', 'мама', 'тато', 'так'], copy: 'так', sounds: cards('mama', 'tato', 'tak') },
  watchVowels: vowels.map(({ letter }) => ({ video: `https://www.youtube.com/watch?v=${videoOf(letter)}`, letter: `${letter} ${letter.toLowerCase()}` })),
  firstVowel: [
    firstVowel('ivan', 'І', ['А', 'О'], 1), firstVowel('oksana', 'О', ['У', 'А'], 2), firstVowel('andrii', 'А', ['І', 'У'], 3),
    firstVowel('ukraina', 'У', ['О', 'І'], 4), firstVowel('iryna', 'І', ['А', 'О'], 5),
  ],
  gaps: [gap('н___', 'і', 'ni'), gap('с___н', 'и', 'syn'), gap('с___м', 'і', 'sim'), gap('тр___', 'и', 'try'), gap('м___', 'и', 'my'), gap('такс___', 'і', 'taksi')],
  pictures: [
    pictured('syr', 'cheese', ['juice', 'soup'], 1), pictured('kyt', 'whale', ['cat'], 2), pictured('sup', 'soup', ['cheese', 'juice'], 3),
    pictured('kit', 'cat', ['whale'], 4), pictured('sik', 'juice', ['soup', 'cheese'], 5),
  ],
  syllables: ([['sik', 1], ['kava', 2], ['moloko', 3], ['apteka', 3], ['ukraina', 4]] as [Key, number][]).map(([key, correct]) => ({
    word: recordings[key].uk, translation: recordings[key].en, correct, sound: sound(key),
  })),
  strong: said('mama', 'voda', 'apteka', 'tato', 'restoran', 'moloko'),
  build: ([['т і к', 'kit'], ['р с и', 'syr'], ['в а к а', 'kava'], ['д о а в', 'voda'], ['о к м о л о', 'moloko']] as [string, Key][])
    .map(([scrambled, key]) => ({ scrambled, answer: recordings[key].uk, explanation: recordings[key].en, sound: sound(key) })),
  type: ([['ні', 'ni'], ['тато', 'tato'], ['син', 'syn'], ['кіт', 'kit'], ['кава', 'kava'], ['вона', 'vona']] as [string, Key][])
    .map(([answer, key], index): TypeWordsItem => ({ prompt: `Word ${index + 1}`, answers: [answer], sound: sound(key) })),
  phrases: {
    pairs: (['pryvit', 'dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno'] as const).map((key, index) => ({
      left: recordings[key].uk, right: recordings[key].en, why: [HI, HELLO, QUESTION, NAME, NICE][index],
    })),
    sounds: byText('pryvit', 'dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno'),
  },
  situations: [
    situation('A good friend is at the door.', [['pryvit', true, HI], ['dobryi-den', false, HELLO], ['mene-zvaty', false, NAME]]),
    situation('The pharmacist looks up as you come in.', [['dobryi-den', true, HELLO], ['pryvit', false, HI], ['duzhe-pryiemno', false, NICE]]),
    situation(`Somebody asks: **${recordings['yak-vas-zvaty'].uk}**`, [['mene-zvaty', true, NAME], ['pryvit', false, HI], ['duzhe-pryiemno', false, NICE]]),
    situation('Somebody has just told you their name.', [['duzhe-pryiemno', true, NICE], ['yak-vas-zvaty', false, QUESTION], ['pryvit', false, HI]]),
  ],
  talk: ([
    ['Anna', 'dobryi-den'], ['You', 'you-dobryi-den'], ['Anna', 'yak-vas-zvaty'], ['You', 'mene-zvaty'], ['Anna', 'duzhe-pryiemno'], ['You', 'you-duzhe-pryiemno'],
  ] as [string, Key][]).map(([speaker, key]) => ({
    speaker, text: recordings[key].uk, translationEn: recordings[key].en.replace(' (your line)', ''), audioUrl: url(key),
  })),
  order: {
    items: (['mene-zvaty', 'dobryi-den', 'duzhe-pryiemno', 'yak-vas-zvaty'] as const).map((key) => recordings[key].uk),
    correct_order: [1, 3, 0, 2],
    explanation: 'First the greeting, then the question, the name and “Nice to meet you!”',
    sounds: byText('mene-zvaty', 'dobryi-den', 'duzhe-pryiemno', 'yak-vas-zvaty'),
  },
  sort: (() => {
    const groups: Record<string, Key[]> = {
      Family: ['mama', 'tato', 'brat', 'syn'], 'Food and drink': ['kava', 'syr', 'sup', 'moloko'], Places: ['apteka', 'muzei', 'restoran', 'teatr'],
    };
    return {
      groups: Object.fromEntries(Object.entries(groups).map(([name, keys]) => [name, keys.map((key) => ({ text: recordings[key].uk, why: `${recordings[key].uk} means “${recordings[key].en}”.` }))])),
      sounds: byText(...Object.values(groups).flat()),
    };
  })(),
  check: [
    ask('Which word means “cat”?', [['кіт', true, 'кіт has і in the middle.'], ['кит', false, 'кит is a whale.'], ['сік', false, 'сік is juice.']], said('kit', 'kyt', 'sik')),
    ask('Which vowel is missing in **с_р**?', [['и', true, 'сир is cheese.'], ['і', false, 'With і you’d hear the vowel of сік.'], ['у', false, 'With у you’d hear the vowel of суп.']], said('syr'), hear('syr', 'question 2')),
    ask('Which vowel is strong in **вода**?', [['the first', false, 'ма́ма is strong at the start. This word is not.'], ['the second', true, 'вода́ is strong at the end.']], said('voda'), hear('voda', 'question 3')),
    ask('Which word is it?', [['та́то', true, 'It ends in a round о.'], ['ма́ма', false, 'By hand, т has three legs.'], ['так', false, 'так has only three letters.']], said('tato', 'mama', 'tak'), { image: { src: handwritingImage('тато'), alt: 'A handwritten word of four letters that ends in a round letter' } }),
    ask('What do you answer?', [['Мене́ зва́ти …', true, NAME], ['Приві́т!', false, HI], ['Так.', false, 'так means “yes”, and this question asks for a name.']], said('mene-zvaty', 'pryvit', 'tak'), hear('yak-vas-zvaty', 'question 5')),
  ],
};
/** The 13 letters of the typing exercise, in the order of a Ukrainian keyboard. */
export const keyboard = [['у', 'к', 'е', 'н'], ['і', 'в', 'а', 'р', 'о'], ['с', 'м', 'и', 'т']];

export const words = {
  first: cards('tak', 'ni', 'ya', 'tut', 'khto', 'de', 'mama', 'tato', 'voda', 'kava'),
  more: cards('abetka', 'apteka', 'brat', 'vona', 'den', 'kyt', 'kit', 'metro', 'my', 'moloko', 'muzei', 'restoran', 'syn', 'syr', 'sik', 'sim', 'sto', 'sup', 'taksi', 'teatr', 'try'),
};

/** Every recording in the page, for the credits. */
export const credits = (voices: Voice[]) =>
  (Object.keys(recordings) as Key[]).filter((key) => voices.includes(recordings[key].voice)).map((key) => ({ en: recordings[key].en, href: encodeURI(recordings[key].source) }));
