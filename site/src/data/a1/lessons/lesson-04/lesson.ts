import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import type { TypeWordsItem } from '../../../../components/TypeWords';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { shopWindow, sign, thing, wide, type Building, type Thing } from './pictures';
import { jug, pots, street } from './scenes';

/**
 * Lesson 4, “Good day!”: the letters Б, З, Г, Й, Я and Ь. The plan is plans/a1-course/lessons/lesson-04/plan.md.
 * Every Ukrainian string of the page is in this file, and a word reaches the page through `recordings`, so no word can
 * appear without its sound; site/tests/unit/a1-lesson-04.test.tsx checks that.
 */
const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const honchar = 'https://honchar.org.ua/collections/detail/';
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
type Computer = 'Leda' | 'Puck';
type Voice = 'anna' | 'halia' | 'zhenia' | 'svitlana' | 'tohaomg' | `computer-${Computer}`;
interface Recording { uk: string; en: string; voice: Voice; source: string }
const by = (voice: Voice, base: string) => (uk: string, en: string, source: string): Recording =>
  ({ uk, en, voice, source: base + source });
const line = (voice: Computer, uk: string, en: string): Recording => ({ uk, en, voice: `computer-${voice}`, source: google });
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
  vin: ohoiko('він', 'he', 'ph-essential/'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential/'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!', 'ph-essential/'),
  mahazyn: ohoiko('магази́н', 'shop', 'ph-places/'),
  holub: ohoiko('го́луб', 'pigeon', 'animals-in-ukrainian-with-audio/'),
  druh: ohoiko('друг', 'friend', 'ph-education/'),
  podruha: ohoiko('по́друга', 'female friend', 'ph-education/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  rys: ohoiko('рис', 'rice', 'ph-food/'),
  // Two lines of the conversations in her podcast episode 1-01, and the opening of 1-03.
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1/'),
  'a-ty-yak': ohoiko('А ти як?', 'And you?', 'episode1/'),
  'mene-zvaty-anna': ohoiko('Мене́ зва́ти А́нна.', 'My name is Anna.', 'episode3/'),
  dobryi: halia('до́брий', 'good, kind', 'добрий.ogg'),
  dobre: halia('до́бре', 'well, fine', 'добре.ogg'),
  litera: halia('лі́тера', 'letter', 'літера.ogg'),
  zvuk: halia('звук', 'sound', 'звук.ogg'),
  // Words that the exercises tell apart by ear. Each pair has one speaker.
  lis: halia('ліс', 'forest', 'ліс.ogg'),
  los: halia('лось', 'elk', 'лось.ogg'),
  pan: halia('пан', 'gentleman', 'пан.ogg'),
  kin: halia('кінь', 'horse', 'кінь.ogg'),
  holod: halia('го́лод', 'hunger', 'голод.ogg'),
  kholod: halia('хо́лод', 'cold', 'холод.ogg'),
  plid: halia('плід', 'fruit', 'плід.ogg'),
  plit: halia('пліт', 'raft', 'пліт.ogg'),
  mariia: zhenia('Марі́я', 'Mariia', 'Марія.ogg'),
  sil: zhenia('сіль', 'salt', 'сіль.ogg'),
  'here-you-are': zhenia('Будь ла́ска.', 'Here you are.', 'будь_ласка.ogg'),
  'goodbye-too': zhenia('До поба́чення!', 'Goodbye!', 'до_побачення.ogg'),
  'yak-tebe-zvaty': zhenia('Як тебе́ зва́ти?', 'What’s your name?', 'Як_тебе_звати?.ogg'),
  buvai: svitlana('Бува́й!', 'Bye!', 'бувай.ogg'),
  natalia: tohaomg('Ната́ля', 'Natalia', 'Наталя.wav'),
  'tse-khlib': line('Leda', 'Це хліб.', 'This is bread.'),
  'tse-bank': line('Leda', 'Це банк.', 'This is a bank.'),
  'tse-mahazyn': line('Leda', 'Це магази́н.', 'This is a shop.'),
  'tse-sil': line('Leda', 'Це сіль.', 'This is salt.'),
  'tse-ne-muzei': line('Leda', 'Це не музе́й.', 'This isn’t a museum.'),
  'tse-zub': line('Leda', 'Це зуб.', 'This is a tooth.'),
  'andrii-day': line('Puck', 'До́брий день!', 'Good day!'),
  'assistant-day': line('Leda', 'До́брий день!', 'Good day!'),
  'assistant-bread': line('Leda', 'Будь ла́ска.', 'Here you are.'),
  'assistant-goodbye': line('Leda', 'До поба́чення!', 'Goodbye!'),
  'mariia-hi': line('Leda', 'Приві́т! Як спра́ви?', 'Hi! How are you?'),
  'andrii-hi': line('Puck', 'Приві́т! До́бре. А ти як?', 'Hi! Fine. And you?'),
  'mariia-shop': line('Leda', 'До́бре. О, хліб! А де магази́н?', 'Fine. Oh, bread! Where’s the shop?'),
  'mariia-bye': line('Leda', 'Дя́кую! Бува́й!', 'Thanks! Bye!'),
  'andrii-bye': line('Puck', 'Бува́й!', 'Bye!'),
  'khlib-bud-laska': line('Puck', 'Хліб, будь ла́ска.', 'Bread, please.'),
  'diakuiu-do-pobachennia': line('Puck', 'Дя́кую! До поба́чення!', 'Thank you! Goodbye!'),
  'khlib-i-sik-bud-laska': line('Puck', 'Хліб і сік, будь ла́ска', 'Bread and juice, please'),
  'tam-de-bank': line('Puck', 'Там, де банк.', 'Over there, by the bank.'),
  'tse-andrii': line('Leda', 'Це Андрі́й, а це Марі́я.', 'This is Andrii, and this is Mariia.'),
  'andrii-i-mariia': line('Leda', 'Андрі́й і Марі́я — дру́зі.', 'Andrii and Mariia are friends.'),
  'de-andrii': line('Leda', 'Де Андрі́й?', 'Where’s Andrii?'),
  'vin-tam-de-mahazyn': line('Leda', 'Він там, де магази́н.', 'He’s over there, by the shop.'),
  'a-de-khlib': line('Leda', 'А де хліб?', 'And where’s the bread?'),
  'khlib-tut': line('Leda', 'Хліб тут!', 'The bread is here!'),
  'de-khlib-i-sik': line('Leda', 'Де хліб і сік?', 'Where are the bread and the juice?'),
  'tse-mahazyn-a-ne-bank': line('Leda', 'Це магази́н, а не банк.', 'This is a shop, not a bank.'),
} satisfies Record<string, Recording>;

const reused = ['you-dobryi-den', 'pryvit', 'yak-vas-zvaty', 'ya', 'den', 'syn', 'bank', 'hotel', 'muzei', 'sup', 'sik', 'kit', 'olha',
  'andrii', 'mama', 'tato', 'tut'] as const;
type Reused = (typeof reused)[number];

/** All recordings of the page: the new ones, and those of lesson 1 that come back. */
export const recordings = {
  ...own,
  ...(Object.fromEntries(reused.map((key) => [key, first[key]])) as Record<Reused, Recording>),
  'dobryi-den': { ...first['dobryi-den'], en: 'Good day!' } as Recording,
  'yak-vas-zvaty': { ...first['yak-vas-zvaty'], en: 'What’s your name?' } as Recording,
  'you-dobryi-den': { ...first['you-dobryi-den'], en: 'Good day!' } as Recording,
  'vowel-i': { ...first['vowel-i'], en: 'and' } as Recording,
};
export type Key = keyof typeof recordings;

const url = (key: Key) => `/audio/a1/lesson-0${key in own ? 4 : 1}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ url: url(key), text: recordings[key].uk });
const said = (...keys: Key[]) => keys.map(sound);
const say = (key: Key) => ({ ...sound(key), en: recordings[key].en });
const cards = (...keys: Key[]) => keys.map(say);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [recordings[key].uk, url(key)]));
const bare = (text: string) => text.toLowerCase().replace(/[.,?!]/g, '');

/* ---------- The six letters: print, hand, two words, Anna Ohoiko's video ---------- */
const sixLetters: [upper: string, word: Key, second: Key, video: string][] = [
  ['Б', 'bank', 'khlib', 'V1hxBE_JbGg'], ['З', 'zub', 'mahazyn', 'BhASNxitC1A'], ['Г', 'holub', 'druh', 'gVnclpSI0DU'],
  ['Й', 'yohurt', 'muzei', 'aq0cjB90s3w'], ['Я', 'ya', 'mariia', 'yhSAf41LX8I'], ['Ь', 'den', 'sil', 'cJlal8XKBxo'],
];
export const alphabet = sixLetters.map(([upper, word, , video]) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: letterImage(upper === 'Ь' ? 'ь' : `${upper} ${upper.toLowerCase()}`),
  key_word: recordings[word].uk, note: recordings[word].en, sound: url(word),
  sound_type: upper === 'Я' ? 'vowel' : upper === 'Ь' ? 'special' : 'consonant',
}));

/* ---------- Exercises ---------- */
type Option = [text: string, correct: boolean, why: string];
type Media = { kind: 'image'; src: string; alt: string } | { kind: 'audio'; src: string };
type Extra = { host?: { kind: 'audio'; url: string; label: string }; image?: { src: string; alt: string }; option_media?: Media[] };
const ask = (question: string, options: Option[], sounds: ItemSound[], extra: Extra = {}) => ({
  question, options: options.map(([option, correct]) => ({ text: option, correct })), optionWhy: options.map(([, , why]) => why), sounds, ...extra,
});
const hear = (key: Key, label: string): Extra => ({ host: { kind: 'audio', url: url(key), label } });
const without = (letter: string, words: Key[], right: Key, why: string) =>
  ask(`Which word has no **${letter}**?`, words.map((key) => [recordings[key].uk, key === right, key === right ? why : recordings[key].uk === letter ? `The word ${letter} has just one letter, ${letter}.` : `${recordings[key].uk} has ${letter}.`]), said(right),
    { option_media: words.map((key) => ({ kind: 'audio', src: url(key) })) });
const pictures = {
  lis: ['forest', 'a forest', 'ліс, “forest”, ends in a hard с.'], los: ['elk', 'an elk', 'лось, “elk”, ends in a soft с.'],
  pan: ['gentleman', 'a gentleman', 'пан, “gentleman”, ends in a hard н.'], kin: ['horse', 'a horse', 'кінь, “horse”, ends in a soft н.'],
} satisfies Partial<Record<Key, [Thing, string, string]>>;
type Pictured = keyof typeof pictures;
const pair = (key: Pictured, options: Pictured[], extra: Extra, question: string) =>
  ask(question, options.map((option) => [pictures[option][1], option === key, pictures[option][2]]), said(key), {
    ...extra, option_media: options.map((option) => ({ kind: 'image', src: thing(pictures[option][0]), alt: pictures[option][1] })),
  });
const whichPicture = (n: number, key: Pictured, ...options: Pictured[]) => pair(key, options, hear(key, `word ${n}`), 'Which picture matches the word?');
const WHY: Partial<Record<Key, string>> = {
  holod: 'го́лод, “hunger”, begins with a voiced г.', kholod: 'хо́лод, “cold”, begins with a voiceless х.',
  plid: 'плід, “fruit”, ends in a voiced д.', plit: 'пліт, “raft”, ends in a voiceless т.',
};
const whichWord = (n: number, key: Key, ...options: Key[]) =>
  ask('Which word do you hear?', options.map((option) => [recordings[option].uk, option === key, WHY[option]!]), said(key), hear(key, `word ${n}`));
const last = (sentence: string, answer: 'ь' | '–', key: Key, letter: string): FillInQuestionProps => ({
  sentence, answer, options: ['ь', '–'], mode: 'orthography', sound: sound(key),
  explanation: `${recordings[key].uk}, “${recordings[key].en}”, ends in a ${answer === 'ь' ? 'soft' : 'hard'} ${letter}.`,
});
const shown = (src: string, alt: string, key: Key, isTrue: boolean, explanation: string, picture: Key) =>
  ({ image: { src, alt }, statement: recordings[key].uk, pictureWord: recordings[picture].uk, isTrue, explanation, sound: sound(key) });

export const exercises = {
  missing: [
    without('б', ['bank', 'druh', 'khlib', 'holub'], 'druh', 'друг has г, but no б.'),
    without('з', ['zub', 'muzei', 'sil', 'mahazyn'], 'sil', 'сіль has с, but no з.'),
    without('г', ['druh', 'holub', 'mahazyn', 'bank'], 'bank', 'банк has б, but no г.'),
    without('й', ['mahazyn', 'muzei', 'yohurt', 'andrii'], 'mahazyn', 'In магази́н, и has no curved mark above it.'),
    without('я', ['mariia', 'ya', 'andrii', 'natalia'], 'andrii', 'Андрі́й ends in й and has no я.'),
    without('ь', ['den', 'khlib', 'sil', 'hotel'], 'khlib', 'хліб ends in б, with no letter after it.'),
  ],
  watch: sixLetters.filter(([upper]) => upper !== 'Ь').map(([upper, word, , video]) => ({
    video: `https://www.youtube.com/watch?v=${video}`, letter: `${upper} ${upper.toLowerCase()}`, word: recordings[word].uk,
  })),
  isItTrue: [
    shown(wide('bread'), 'A loaf of bread with three cuts on top', 'tse-khlib', true, 'хліб is bread.', 'khlib'),
    shown(sign('hotel'), 'A red building with a green door. The sign reads ГОТЕЛЬ', 'tse-bank', false, 'The sign says готе́ль, “hotel”.', 'hotel'),
    shown(shopWindow, 'A shop window with a loaf, cheese and a jug under a striped awning', 'tse-mahazyn', true, 'магази́н is a shop.', 'mahazyn'),
    shown(wide('pigeon'), 'A grey pigeon with a green neck', 'tse-sil', false, 'The picture shows a pigeon, го́луб. The sentence says “salt”.', 'holub'),
    shown(sign('museum'), 'A building with a red vase between two windows. The sign reads МУЗЕЙ', 'tse-ne-muzei', false, 'The sign says музе́й. With не the sentence means “This isn’t a museum.”', 'muzei'),
    shown(wide('tooth'), 'A white tooth with two roots', 'tse-zub', true, 'зуб is a tooth.', 'zub'),
  ],
  forestOrElk: [
    whichPicture(1, 'los', 'lis', 'los'), whichPicture(2, 'pan', 'pan', 'kin'), whichPicture(3, 'lis', 'lis', 'los'), whichPicture(4, 'kin', 'pan', 'kin'),
  ],
  softOrNot: [
    last('ден___', 'ь', 'den', 'н'), last('магази́н___', '–', 'mahazyn', 'н'), last('сіл___', 'ь', 'sil', 'л'),
    last('ліс___', '–', 'lis', 'с'), last('готе́л___', 'ь', 'hotel', 'л'), last('пан___', '–', 'pan', 'н'),
  ],
  lastSound: (() => {
    const groups: Record<string, [Key, string][]> = {
      Voiced: [['khlib', 'хліб, “bread”, ends in a voiced б.'], ['zub', 'зуб, “tooth”, ends in a voiced б.'],
        ['druh', 'друг, “friend”, ends in a voiced г.'], ['kholod', 'хо́лод, “cold”, ends in a voiced д.']],
      Voiceless: [['sup', 'суп, “soup”, ends in a voiceless п.'], ['kit', 'кіт, “cat”, ends in a voiceless т.'],
        ['rys', 'рис, “rice”, ends in a voiceless с.'], ['plit', 'пліт, “raft”, ends in a voiceless т.']],
    };
    return {
      groups: Object.fromEntries(Object.entries(groups).map(([name, words]) => [name, words.map(([key, why]) => ({ text: recordings[key].uk, why }))])),
      sounds: byText(...Object.values(groups).flat().map(([key]) => key)),
    };
  })(),
  whichOne: [
    whichWord(1, 'kholod', 'holod', 'kholod'), whichWord(2, 'plid', 'plid', 'plit'),
    whichWord(3, 'holod', 'holod', 'kholod'), whichWord(4, 'plit', 'plid', 'plit'),
  ],
  writeGuide: { letters: letterGuides('Г', 'З', 'Б', 'Й', 'Я', 'Ь'), words: ['хліб', 'магазин', 'добрий'] },
  write: {
    lines: ['Г г', 'З з', 'Б б', 'Й й', 'Я я', 'ь', 'я', 'хліб', 'друг', 'магазин', 'добрий день'], copy: 'добрий день',
    sounds: said('ya', 'khlib', 'druh', 'mahazyn', 'dobryi-den'),
  },
  shop: ([
    ['Shop assistant', 'assistant-day', 'Good day!'], ['You', 'andrii-day', 'Good day!'], ['You', 'khlib-bud-laska', 'Bread, please.'],
    ['Shop assistant', 'assistant-bread', 'Here you are.'], ['You', 'diakuiu-do-pobachennia', 'Thank you! Goodbye!'], ['Shop assistant', 'assistant-goodbye', 'Goodbye!'],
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
  /** Each tile keeps its punctuation. The tiles stand here in a mixed order, and the exercise shows them so. */
  sentences: ([
    ['yak-spravy', 'спра́ви? / Як', 'How are you?', '“How” comes first in this question.'],
    ['mene-zvaty-anna', 'зва́ти / А́нна. / Мене́', 'My name is Anna.', 'The name comes last.'],
    ['de-khlib-i-sik', 'і / сік? / Де / хліб', 'Where are the bread and the juice?', 'і joins “bread” and “juice”, in that order.'],
    ['tse-mahazyn-a-ne-bank', 'а / Це / банк. / не / магази́н,', 'This is a shop, not a bank.', 'не goes just before the word for “bank”.'],
    ['yak-vas-zvaty', 'зва́ти? / вас / Як', 'What’s your name? (to a stranger)', 'The first word means “how”, although the English question begins with “what”. Next comes вас, “you”.'],
  ] as [Key, string, string, string][]).map(([key, words, hint, explanation]) => ({ words, wordsAreJumbled: true, answer: recordings[key].uk, hint, explanation, sound: sound(key) })),
  onTheStreet: [
    ask('How is Mariia?', [
      ['До́бре.', true, 'Mariia says До́бре, “fine”.'], ['Дя́кую.', false, 'She says Дя́кую, “thank you”, after Andrii gives her directions.'],
    ], said('dobre')),
    ask('What’s near the shop?', [
      ['a hotel', false, 'Andrii doesn’t mention a hotel.'], ['a bank', true, 'Там, де банк. “Over there, by the bank.”'], ['a museum', false, 'There’s no museum in the conversation.'],
    ], said('tam-de-bank', 'bank')),
    ask('How does Mariia say goodbye?', [
      ['До поба́чення!', false, 'До поба́чення! is the polite goodbye from the shop.'], ['Бува́й!', true, 'Бува́й! is an informal goodbye to one person.'],
    ], said('buvai')),
  ],
  passage: [
    ask('Who are Andrii and Mariia?', [
      ['mum and dad', false, 'The passage doesn’t call them ма́ма і та́то, “mum and dad”.'], ['friends', true, 'The passage calls them дру́зі, “friends”.'],
    ], said('andrii-i-mariia', 'druzi', 'mama', 'tato')),
    ask('Where’s Andrii?', [
      ['by the bank', false, 'The passage says магази́н, “shop”, and doesn’t mention the bank.'], ['by the shop', true, 'Він там, де магази́н. “He’s over there, by the shop.”'],
    ], said('vin-tam-de-mahazyn', 'vin', 'mahazyn')),
    ask('Where’s the bread?', [
      ['here', true, 'Хліб тут! means “The bread is here!”'], ['over there', false, 'там, “over there”, is where Andrii is.'],
    ], said('khlib-tut', 'tut', 'tam')),
  ],
  type: (['den', 'khlib', 'druh', 'dobryi', 'mahazyn', 'muzei'] as const).map((key, index): TypeWordsItem =>
    ({ prompt: `Word ${index + 1}`, answers: [recordings[key].uk.replace('\u0301', '')], sound: sound(key) })),
  check: [
    ask('Which letter has no sound of its own?', [
      ['й', false, 'й stands for a consonant sound.'], ['ь', true, 'ь marks the preceding consonant as soft.'], ['я', false, 'я stands for one or two sounds.'],
    ], said('den')),
    ask('What does the word you hear mean?', [['a forest', false, 'ліс ends in a hard с.'], ['an elk', true, 'лось ends in a soft с.']], said('los'), hear('los', 'question 2')),
    ask('Which word do you hear?', [['плід', true, 'плід ends in a voiced д.'], ['пліт', false, 'пліт ends in a voiceless т.']], said('plid'), hear('plid', 'question 3')),
    ask('Which word is written here?', [
      ['день', false, 'день ends in ь, a small oval on a stem.'], ['друг', true, 'The short wave at the end is г.'],
      ['хліб', false, 'хліб ends in a tall б.'],
    ], said('druh', 'den', 'khlib'), { image: { src: letterImage('друг'), alt: 'Four joined letters. The last one is a short wave' } }),
    ask('What does **МАГАЗИН** mean on a sign?', [
      ['a museum', false, 'A museum is музе́й.'], ['a magazine', false, 'The word looks like “magazine” but means “shop”.'], ['a shop', true, 'магази́н means “shop”.'],
    ], said('mahazyn', 'tse-mahazyn', 'tse')),
    ask('A friend asks **Як спра́ви?** How do you reply?', [
      ['Будь ла́ска!', false, 'Будь ла́ска! is “please” or “here you are”.'], ['До́бре!', true, 'До́бре! is “fine”.'], ['До́брий день!', false, 'До́брий день! is a greeting.'],
    ], said('dobre'), { ...hear('yak-spravy', 'question 6'),
      option_media: (['here-you-are', 'dobre', 'you-dobryi-den'] as const).map((key) => ({ kind: 'audio', src: url(key) })),
    }),
    ask('You’re leaving the shop. What do you say?', [
      ['Приві́т!', false, 'Приві́т! is a greeting between friends.'], ['Як спра́ви?', false, 'Як спра́ви? asks how someone is.'], ['До поба́чення!', true, 'До поба́чення! is a polite goodbye.'],
    ], said('do-pobachennia'), { option_media: (['pryvit', 'yak-spravy', 'goodbye-too'] as const).map((key) => ({ kind: 'audio', src: url(key) })) }),
  ],
};
/** The letters of the typing exercise and a few more, in the order of a Ukrainian keyboard. */
export const keyboard = [['й', 'у', 'е', 'н', 'г', 'з'], ['х', 'і', 'а', 'р', 'о', 'л'], ['д', 'я', 'м', 'и', 'ь', 'б']];

export const words = {
  use: cards('ya', 'vowel-i', 'den', 'dobryi', 'khlib', 'dobre', 'mahazyn', 'druh'),
  usePhrases: cards('dobryi-den', 'do-pobachennia'),
  recognise: cards('podruha', 'druzi', 'litera', 'zvuk', 'bank', 'hotel', 'muzei', 'yohurt', 'sup', 'sil', 'zub', 'syn',
    'rys', 'holub', 'kin', 'los', 'lis', 'pan', 'holod', 'kholod', 'plid', 'plit'),
  // Phrases need the wide column of a list on its own.
  recognisePhrases: [say('yak-spravy'), { ...say('a-ty-yak'), en: 'And you? (informal)' }, { ...say('buvai'), en: 'Bye! (informal)' },
    { ...say('yak-tebe-zvaty'), en: 'What’s your name? (informal)' }, { ...say('yak-vas-zvaty'), en: 'What’s your name? (polite)' }, say('mene-zvaty-anna')],
};

const listed = new Intl.ListFormat('en-GB', { type: 'conjunction' });
/** One plain name for a recording in the credits: “good, kind” is “good”, and a full stop would end the list. */
const named = ({ en }: Recording) => (en.startsWith('the vowel') ? en : `“${en.split(', ')[0].replace(/\.$/, '')}”`);
const linked = (items: Recording[]) => listed.format(items.map((item) => `[${named(item)}](${encodeURI(item.source).replace('?', '%3F')})`));
const everyRecording = Object.values<Recording>(recordings);
/** What one speaker reads: each recording by its English name, linked to its own page on Wikimedia Commons. */
const reads = (voice: Voice) => linked(everyRecording.filter((item) => item.voice === voice));
/** Anna Ohoiko’s pages, by the last part of their address. */
const annaPages: Record<string, string> = {
  'ph-essential/': 'essential words and phrases', 'ph-food/': 'food', 'ph-places/': 'places', 'ph-education/': 'education', 'ph-health/': 'health',
  'ph-language/': 'language', 'vocabulary-family/': 'family', 'animals-in-ukrainian-with-audio/': 'animals', 'episode1/': 'informal greetings', 'episode3/': 'introducing yourself',
};
const annaReads = listed.format(Object.entries(annaPages).map(([page, name]) =>
  `[${name}](${anna}${page}) (${everyRecording.filter(({ source }) => source === anna + page).map(named).join(', ')})`));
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
        { exercise: { kind: 'quiz', name: 'The odd one out', instruction: 'Choose the one word that doesn’t contain the letter.', questions: exercises.missing } },
        { exercise: { kind: 'watch', name: 'With Anna', instruction: 'Watch Anna, then say each letter and its word aloud. The soft sign has the next part to itself.', items: exercises.watch } },
        { exercise: { kind: 'true-false', name: 'Is it true?', instruction: 'Decide whether the sentence matches the picture.', items: exercises.isItTrue } },
      ],
    },
    {
      id: 'soft-sign',
      title: 'The soft sign',
      blocks: [
        { p: 'In Ukrainian, “letter” is {litera} and “sound” is {zvuk}. The soft sign **Ь** has no sound of its own. It shows that the consonant before it is soft.' },
        { p: 'In lesson 2 you heard soft consonants before **і**, as in {sik}. In {den} there’s no vowel after the last consonant, so **ь** tells you it’s soft. It does the same in the middle of the name {olha}, Olha, between two consonants.' },
        { p: 'In each row below, both words have the same letter for the last consonant. On the left the consonant is hard. On the right it’s soft, and **ь** shows that.' },
        { table: [['{lis} forest', '{los} elk'], ['{pan} gentleman', '{kin} horse']], head: ['Hard', 'Soft'] },
        { p: '{syn}, “son”, and {rys}, “rice”, end in a hard consonant too, so they have no **ь**.' },
        { p: 'The soft sign never begins a word.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'A forest or an elk?', instruction: 'Listen and choose the picture that matches the word.', questions: exercises.forestOrElk } },
        { exercise: { kind: 'fill-in', name: 'With ь or without?', instruction: 'Listen to the last consonant. Choose ь if it’s soft or a dash if it’s hard.', items: exercises.softOrNot } },
      ],
    },
    {
      id: 'voiced',
      title: 'Voiced and voiceless',
      blocks: [
        { scene: pots },
        { p: 'Many Ukrainian consonants come in pairs, like **б** and **п**. **Б** is voiced and **п** is voiceless. English *b* is voiced too, and *p* is voiceless.' },
        { table: [['Voiced', '**б**', '**д**', '**з**', '**г**'], ['Voiceless', '**п**', '**т**', '**с**', '**х**']] },
        { p: '**Г** and **х** may surprise you. Ukrainian **г** isn’t the sound of English *g*. You’ll meet the letter for that sound in lesson 6. The voiceless partner of **г** is **х**.' },
        { p: 'In each pair of words below, only one consonant changes.' },
        { table: [['{holod} hunger', '{kholod} cold'], ['{plid} fruit', '{plit} raft']], head: ['Voiced', 'Voiceless'] },
        { p: 'A voiced consonant stays voiced at the end of a word. You can hear it in {khlib}, which ends in **б**, and {druh}, which ends in **г**. In {sup}, “soup”, the last consonant is a voiceless **п**.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'sort', name: 'The last sound', instruction: 'Tap each word to hear it, then sort it by its last consonant.', ...exercises.lastSound } },
        { exercise: { kind: 'quiz', name: 'Which one is it?', instruction: 'Listen and choose the word you hear.', questions: exercises.whichOne } },
      ],
    },
    {
      id: 'by-hand',
      title: 'By hand',
      blocks: [
        { p: 'Most small letters sit on the writing line and reach the middle line. Capitals reach the top line. A short stroke up and to the right often joins one letter to the next.' },
        { p: 'In books, some letters look like handwriting when they’re in italics. Italic *г* is a short wave, as in *друг*. Italic *й* looks like the English letter *u* with a curved mark, as in *музей*. The other new letters, *б*, *з*, *я* and *ь*, look much as they do in upright print.' },
        { guide: exercises.writeGuide },
        { exercise: { kind: 'handwriting', guided: true, name: 'Letters and words by hand', instruction: 'Trace the letters and words, then copy the greeting.', ...exercises.write } },
      ],
    },
    {
      id: 'shop',
      title: 'In the shop',
      blocks: [
        { p: 'It’s noon, and the shop smells of fresh bread.' },
        { table: [
          ['Andrii', '{andrii-day}', 'Good day!'], ['Shop assistant', '{assistant-day}', 'Good day!'], ['Andrii', '{khlib-bud-laska}', 'Bread, please.'],
          ['Shop assistant', '{assistant-bread}', 'Here you are.'], ['Andrii', '{diakuiu-do-pobachennia}', 'Thank you! Goodbye!'], ['Shop assistant', '{assistant-goodbye}', 'Goodbye!'],
        ] },
        { p: '{do-pobachennia} is the usual goodbye in a shop, a bank or a hotel. The words mean “until we meet again”. One of the letters comes later in the course. You can learn the phrase by ear, just as you did with {diakuiu}' },
        { p: '{dobryi} describes people and things. {dobryi-den} is “good day”, and **до́брий друг** is a good friend.' },
        { p: '{vowel-i} means “and”. If Andrii wants juice too, he can say {khlib-i-sik-bud-laska}, “Bread and juice, please.”' },
        { p: 'Bread has a place of honour in Ukraine. Special guests are welcomed with a loaf and some salt, **хліб і сіль**, on an embroidered towel.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'talk', name: 'Your turn in the shop', instruction: 'Listen to the shop assistant and say your lines aloud.', title: 'A loaf of bread', exchanges: exercises.shop } },
      ],
    },
    {
      id: 'main-text',
      title: 'A friend on the street',
      blocks: [
        { scene: street },
        { p: 'Outside, Andrii meets Mariia. She can smell the bread too.' },
        { table: [
          ['Mariia', '{mariia-hi}', 'Hi! How are you?'],
          ['Andrii', '{andrii-hi}', 'Hi! Fine. And you?'],
          ['Mariia', '{mariia-shop}', 'Fine. Oh, bread! Where’s the shop?'],
          ['Andrii', '{tam-de-bank}', 'Over there, by the bank.'],
          ['Mariia', '{mariia-bye}', 'Thanks! Bye!'],
          ['Andrii', '{andrii-bye}', 'Bye!'],
        ] },
        { p: '{directions} is literally “there, where the bank is”. It’s a simple way to tell someone where a place is.' },
        { p: '{yak-spravy} means “How are you?” Here **спра́ви** refers to what’s going on in your life. A simple reply is {До́бре!} “Fine!”' },
        { p: '{buvai} is how you say goodbye to one friend. It goes with {pryvit} In the shop, {do-pobachennia} goes with {dobryi-den}' },
        { heading: 'Exercises' },
        { exercise: { kind: 'match', name: 'Phrases and meanings', instruction: 'Tap each phrase to hear it, then tap its meaning.', ...exercises.phrases } },
        { exercise: { kind: 'quiz', name: 'On the street', instruction: 'Read the conversation again and answer the questions.', questions: exercises.onTheStreet } },
      ],
    },
    {
      id: 'names',
      title: 'Names and friends',
      blocks: [
        { p: 'With the new letters you can also read what you’ve only heard so far.' },
        { table: [
          ['{yak-tebe-zvaty}', 'What’s your name? (to a friend of a friend or a child)'],
          ['{yak-vas-zvaty}', 'What’s your name? (to a stranger)'],
          ['{mene-zvaty-anna}', 'My name is Anna.'],
        ] },
        { p: 'In these questions **тебе́** is the informal “you” for one person, and **вас** is the polite “you”. The answer is the same for both.' },
        { heading: 'Friends' },
        { p: 'A male friend is a {druh} and a female friend is a {podruha}. Andrii and Mariia are {druzi}, “friends”.' },
        { p: '{tse-andrii} {andrii-i-mariia} {de-andrii} {vin-tam-de-mahazyn} {a-de-khlib} {khlib-tut}' },
        { p: 'This is Andrii, and this is Mariia. Andrii and Mariia are friends. Where’s Andrii? He’s over there, by the shop. And where’s the bread? The bread is here!' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'Andrii, Mariia and the bread', instruction: 'Read the short passage again and answer the questions.', questions: exercises.passage } },
        { exercise: { kind: 'unjumble', name: 'Sentences', instruction: 'Put the words in order to match the English.', items: exercises.sentences } },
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
        { exercise: { kind: 'quiz', name: 'Seven questions', instruction: 'Answer the seven questions from memory.', questions: exercises.check } },
      ],
    },
  ],
  sounds: {
    ...Object.fromEntries((Object.keys(recordings) as Key[]).map((key) => [key, sound(key)])),
    directions: { ...sound('tam-de-bank'), text: 'Там, де банк' },
    'До́бре!': { url: url('dobre'), text: 'До́бре!' },
  },
  credits: {
    title: 'Voices and pictures',
    text: [
      `Some of the sentences are read by two computer-made voices from [Google Gemini](${google}), called Leda and Puck.`,
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads many of the words. They come from her pages about ${annaReads}. The [letter videos](${anna}ukrainian-alphabet/) are hers too.`,
      `Three people recorded words for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). Halia Raptova reads ${reads('halia')}. Zhenia Muzyka reads ${reads('zhenia')}. ${reads('svitlana')} are read by Svitlana Churak. Nicolas Vion made these recordings with them.`,
      `Tohaomg recorded ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
      'Learn Ukrainian provided the illustrations and handwriting.',
      `The drawings of the milk jug and the twin pots are based on [a jug](${honchar}1128) from Malyi Rozhyn and [two joined pots](${honchar}519) made by Vasyl Shostopalets in Sokal in 1872. The patterned fish on the market street comes from [a decorated egg](${honchar}1357) from the Ivano-Frankivsk region. All three are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
    ],
  },
};
