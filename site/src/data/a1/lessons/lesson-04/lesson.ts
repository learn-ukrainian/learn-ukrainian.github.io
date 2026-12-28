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
 */
const anna = 'https://www.ukrainianlessons.com/';
const honchar = 'https://honchar.org.ua/collections/detail/';
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
type Computer = 'Leda' | 'Puck';
type Voice = 'anna' | `computer-${Computer}`;
interface Recording { uk: string; en: string; voice: Voice; source: string }
const line = (voice: Computer, uk: string, en: string): Recording => ({ uk, en, voice: `computer-${voice}`, source: google });
const ohoiko = (uk: string, en: string, page: string): Recording => ({ uk, en, voice: 'anna', source: anna + page });

/** The key is the file name in site/public/audio/a1/lesson-04. */
export const own = {
  khlib: ohoiko('хліб', 'bread', 'ph-food/'),
  yohurt: ohoiko('йо́гурт', 'yoghurt', 'ph-food/'),
  zub: ohoiko('зуб', 'tooth', 'ph-health/'),
  tam: ohoiko('там', 'there', 'ph-places/'),
  tse: ohoiko('це', 'this is', 'ph-language/'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential/'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!', 'ph-essential/'),
  // Lessons 5 to 7 play this file too, so it keeps its old name.
  'mahazyn-leda': ohoiko('магази́н', 'shop', 'vocabulary-town/'),
  holub: ohoiko('го́луб', 'pigeon', 'animals-in-ukrainian-with-audio/'),
  druh: ohoiko('друг', 'friend', 'ph-education/'),
  podruha: ohoiko('по́друга', 'female friend', 'ph-education/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  rys: ohoiko('рис', 'rice', 'ph-food/'),
  sup: ohoiko('суп', 'soup', 'ph-food/'),
  os: ohoiko('ось', 'here is, here are', 'ph-needs/'),
  yak: ohoiko('як', 'how', 'ph-essential/'),
  'you-are-welcome': ohoiko('Будь ла́ска!', 'You’re welcome!', 'ph-essential/'),
  // Whole phrases with quiet on either side in their original recordings.
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1/'),
  'a-ty-yak': ohoiko('А ти як?', 'And you?', 'episode1/'),
  'mene-zvaty-anna': ohoiko('Мене́ зва́ти А́нна.', 'My name is Anna.', 'episode3/'),
  dobryi: ohoiko('до́брий', 'good, kind', 'adjectives-and-adverbs/'),
  dobre: ohoiko('до́бре', 'well, fine', 'adjectives-and-adverbs/'),
  litera: line('Leda', 'лі́тера', 'letter'),
  zvuk: line('Leda', 'звук', 'sound'),
  i: line('Leda', 'і', 'and'),
  ne: line('Leda', 'не', 'not'),
  vas: line('Leda', 'вас', 'you (polite)'),
  andrii: line('Leda', 'Андрі́й', 'Andrii'),
  olha: line('Leda', 'О́льга', 'Olha'),
  // Words that the exercises tell apart by ear. One voice says both words of a pair.
  lis: line('Leda', 'ліс', 'forest'),
  los: line('Leda', 'лось', 'elk'),
  pan: line('Leda', 'пан', 'gentleman'),
  kin: line('Leda', 'кінь', 'horse'),
  holod: line('Leda', 'го́лод', 'hunger'),
  kholod: line('Leda', 'хо́лод', 'cold'),
  plid: line('Leda', 'плід', 'fruit'),
  plit: line('Leda', 'пліт', 'raft'),
  mariia: line('Leda', 'Марі́я', 'Mariia'),
  sil: line('Leda', 'сіль', 'salt'),
  'yak-tebe-zvaty': ohoiko('Як тебе́ зва́ти?', 'What’s your name?', 'episode3/'),
  tebe: line('Leda', 'тебе́', 'you (informal)'),
  natalia: line('Leda', 'Ната́ля', 'Natalia'),
  'tse-khlib': line('Leda', 'Це хліб.', 'This is bread.'),
  'tse-bank': line('Leda', 'Це банк.', 'This is a bank.'),
  'tse-mahazyn': line('Leda', 'Це магази́н.', 'This is a shop.'),
  'tse-sil': line('Leda', 'Це сіль.', 'This is salt.'),
  'tse-ne-muzei': line('Leda', 'Це не музе́й.', 'This is not a museum.'),
  'tse-zub': line('Leda', 'Це зуб.', 'This is a tooth.'),
  'dobryi-druh': line('Leda', 'до́брий друг', 'a good friend'),
  'khlib-i-sil': line('Leda', 'хліб і сіль', 'bread and salt'),
  spravy: line('Leda', 'спра́ви', 'affairs'),
  'mama-i-tato': line('Leda', 'ма́ма і та́то', 'mum and dad'),
  'andrii-day': line('Puck', 'До́брий день!', 'Hello!'),
  'assistant-day': line('Leda', 'До́брий день!', 'Hello!'),
  'assistant-is-that-all': line('Leda', 'Це все?', 'Is that all?'),
  'assistant-here': line('Leda', 'Ось хліб, а ось сік.', 'Here’s the bread, and here’s the juice.'),
  'assistant-goodbye': line('Leda', 'До поба́чення!', 'Goodbye!'),
  'mariia-hi': line('Leda', 'Приві́т! Як спра́ви?', 'Hi! How are you?'),
  'andrii-hi': line('Puck', 'Приві́т! До́бре. А ти як?', 'Hi! Fine. And you?'),
  'mariia-olha': line('Leda', 'До́бре! А де О́льга?', 'Fine! And where’s Olha?'),
  'mariia-bye': line('Leda', 'Дя́кую! Бува́й!', 'Thanks! Bye!'),
  'andrii-bye': line('Puck', 'Бува́й!', 'Bye!'),
  'khlib-bud-laska': line('Puck', 'Хліб, будь ла́ска.', 'Bread, please.'),
  'andrii-and-juice': line('Puck', 'І сік.', 'And juice.'),
  'diakuiu-do-pobachennia': line('Puck', 'Дя́кую! До поба́чення!', 'Thank you! Goodbye!'),
  'vona-tam-de-bank': line('Puck', 'Вона́ там, де банк.', 'She’s over there, by the bank.'),
  'andrii-i-mariia': line('Leda', 'Андрі́й і Марі́я — дру́зі.', 'Andrii and Mariia are friends.'),
  'andrii-tut': line('Leda', 'Андрі́й тут.', 'Andrii is here.'),
  'khlib-i-sik-tut': line('Leda', 'Хліб і сік тут.', 'The bread and the juice are here.'),
  'mariia-i-olha': line('Leda', 'А Марі́я і О́льга там, де банк.', 'And Mariia and Olha are over there, by the bank.'),
  'tse-mahazyn-a-ne-bank': line('Leda', 'Це магази́н, а не банк.', 'This is a shop, not a bank.'),
} satisfies Record<string, Recording>;

const reused = ['pryvit', 'yak-vas-zvaty', 'ya', 'den', 'syn', 'bank', 'hotel', 'muzei', 'sik', 'kit',
  'mama', 'tato', 'tut'] as const;
type Reused = (typeof reused)[number];

/** All recordings of the page: its own, and those of Anna Ohoiko in lesson 1 that come back. */
const clips = {
  ...own,
  ...(Object.fromEntries(reused.map((key) => [key, first[key]])) as Record<Reused, Recording>),
  'dobryi-den': { ...first['dobryi-den'], en: 'Hello!' } as Recording,
  'yak-vas-zvaty': { ...first['yak-vas-zvaty'], en: 'What’s your name?' } as Recording,
};
export type Key = keyof typeof clips;

const url = (key: Key) => `/audio/a1/lesson-${key in own ? '04' : '01'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ url: url(key), text: clips[key].uk });
const said = (...keys: Key[]) => keys.map(sound);
const say = (key: Key) => ({ ...sound(key), en: recordings[key].en });
const cards = (...keys: Key[]) => keys.map(say);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [recordings[key].uk, url(key)]));
const bare = (text: string) => text.toLowerCase().replace(/[.,?!]/g, '');

const shop = [
  ['Shop assistant', 'assistant-day'],
  ['Andrii', 'andrii-day'],
  ['Andrii', 'khlib-bud-laska'],
  ['Shop assistant', 'assistant-is-that-all'],
  ['Andrii', 'andrii-and-juice'],
  ['Shop assistant', 'assistant-here', 'She puts both on the counter.'],
  ['Andrii', 'diakuiu-do-pobachennia'],
  ['Shop assistant', 'assistant-goodbye'],
] satisfies Turn[];
const onTheStreet = [
  ['Mariia', 'mariia-hi'],
  ['Andrii', 'andrii-hi'],
  ['Mariia', 'mariia-olha'],
  ['Andrii', 'vona-tam-de-bank', 'He points down the street.'],
  ['Mariia', 'mariia-bye'],
  ['Andrii', 'andrii-bye'],
] satisfies Turn[];
type Turn = [speaker: string, key: Key, direction?: string];
const translation = (key: Key, direction?: string) => direction ? `${clips[key].en} (${direction})` : clips[key].en;
const conversation = (name: string, turns: Turn[]): ItemSound => ({
  url: `/audio/a1/lesson-04/conversation-${name}.mp3`,
  text: turns.map(([, key]) => clips[key].uk).join(' '),
});
const shopConversation = conversation('lesson-04-shop', shop);
const streetConversation = conversation('lesson-04-street', onTheStreet);
/** Includes whole takes for the course sound checker, separately from the inline recordings. */
export const recordings = {
  ...clips,
  ...Object.fromEntries([shopConversation, streetConversation].map(({ url, text }) => [
    url.split('/').at(-1)!.replace(/\.mp3$/, ''), { uk: text, voice: 'computer-Leda and computer-Puck', source: google },
  ])),
};
// The text before a conversation gives each line with its sound and its meaning, so its table has only the lines and what
// people do. Duplicate greetings in the same scene keep their speaker’s own recording.
const dialogue = (turns: Turn[]) => turns.map(([speaker, key, direction]) => [speaker, `{${key}}`, direction ? `(${direction})` : '']);

/* ---------- The six letters: print, hand, two words, Anna Ohoiko's video ---------- */
const sixLetters: [upper: string, word: Key, second: Key, video: string][] = [
  ['Б', 'bank', 'khlib', 'V1hxBE_JbGg'], ['З', 'zub', 'mahazyn-leda', 'BhASNxitC1A'], ['Г', 'holub', 'druh', 'gVnclpSI0DU'],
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
  ask(`Which word has no **${letter}**?`, words.map((key) => [recordings[key].uk, key === right, key === right ? why : `${recordings[key].uk} has ${letter}.`]), said(right));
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
// After a false statement the recording names the object in the picture.
const shown = (src: string, alt: string, statement: string, isTrue: boolean, explanation: string, picture: Key, sentence?: Key) =>
  ({ image: { src, alt }, statement, isTrue, explanation, sound: sound(sentence ?? picture),
    ...(sentence ? { pictureWord: recordings[picture].uk } : {}) });

export const exercises = {
  missing: [
    without('б', ['bank', 'druh', 'khlib', 'holub'], 'druh', 'друг has г, but no б.'),
    without('з', ['zub', 'muzei', 'sil', 'mahazyn-leda'], 'sil', 'сіль has с, but no з.'),
    without('г', ['druh', 'holub', 'mahazyn-leda', 'bank'], 'bank', 'банк has б, but no г.'),
    without('й', ['mahazyn-leda', 'muzei', 'yohurt', 'andrii'], 'mahazyn-leda', 'In магази́н, и has no curved mark above it.'),
    without('я', ['mariia', 'ya', 'andrii', 'natalia'], 'andrii', 'Андрі́й ends in й and has no я.'),
    without('ь', ['den', 'khlib', 'sil', 'hotel'], 'khlib', 'хліб ends in б, with no letter after it.'),
  ],
  watch: sixLetters.filter(([upper]) => upper !== 'Ь').map(([upper, word, , video]) => ({
    video: `https://www.youtube.com/watch?v=${video}`, letter: `${upper} ${upper.toLowerCase()}`, word: recordings[word].uk,
  })),
  isItTrue: [
    shown(wide('bread'), 'A loaf of bread with three cuts on top', recordings['tse-khlib'].uk, true, 'хліб is bread.', 'khlib', 'tse-khlib'),
    shown(sign('hotel'), 'A red building with a green door. The sign reads ГОТЕЛЬ', 'Це банк.', false, 'The sign says готе́ль, “hotel”.', 'hotel'),
    shown(shopWindow, 'A shop window with a loaf, cheese and a jug under a striped awning', recordings['tse-mahazyn'].uk, true, 'магази́н is a shop.', 'mahazyn-leda', 'tse-mahazyn'),
    shown(wide('pigeon'), 'A grey pigeon with a green neck', 'Це сіль.', false, 'The picture shows a pigeon, го́луб. The sentence says “salt”.', 'holub'),
    shown(sign('museum'), 'A building with a red vase between two windows. The sign reads МУЗЕЙ', 'Це не музе́й.', false, 'The sign says музе́й. With не the sentence means “This isn’t a museum.”', 'muzei'),
    shown(wide('tooth'), 'A white tooth with two roots', recordings['tse-zub'].uk, true, 'зуб is a tooth.', 'zub', 'tse-zub'),
  ],
  forestOrElk: [
    whichPicture(1, 'los', 'lis', 'los'), whichPicture(2, 'pan', 'pan', 'kin'), whichPicture(3, 'lis', 'lis', 'los'), whichPicture(4, 'kin', 'pan', 'kin'),
  ],
  softOrNot: [
    last('ден___', 'ь', 'den', 'н'), last('магази́н___', '–', 'mahazyn-leda', 'н'), last('сіл___', 'ь', 'sil', 'л'),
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
    sounds: said('ya', 'khlib', 'druh', 'mahazyn-leda', 'dobryi-den'),
  },
  shop: shop.map(([speaker, key, direction]) => ({
    speaker: speaker === 'Andrii' ? 'You' : speaker,
    text: recordings[key].uk,
    translationEn: translation(key, direction),
    audioUrl: url(key),
  })),
  phrases: (() => {
    const pairs = ([
      ['dobryi-den', 'hello to a shop assistant', 'До́брий день! is a polite greeting.'],
      ['do-pobachennia', 'goodbye to a shop assistant', 'До поба́чення! is a polite goodbye.'],
      ['andrii-bye', 'goodbye to a friend', 'Бува́й! is an informal goodbye to one person.'],
      ['assistant-is-that-all', 'Is that all?', 'Це все? asks if you’d like anything else.'],
      ['yak-spravy', 'How are you?', 'Як спра́ви? asks how things are going.'],
      ['dobre', 'Fine!', 'До́бре! tells the other person you’re well.', 'До́бре!'],
    ] as [Key, string, string, string?][]).map(([key, right, why, printed]) => ({ key, left: printed ?? recordings[key].uk, right, why }));
    return { pairs: pairs.map(({ left, right, why }) => ({ left, right, why })), sounds: Object.fromEntries(pairs.map(({ key, left }) => [left, url(key)])) };
  })(),
  /** Each tile keeps its punctuation. The tiles stand here in a mixed order, and the exercise shows them so. */
  sentences: ([
    ['yak-spravy', 'спра́ви? / Як', 'How are you?', '“How” comes first in this question.'],
    ['mene-zvaty-anna', 'зва́ти / А́нна. / Мене́', 'My name is Anna.', 'The name comes last.'],
    ['assistant-here', 'сік. / ось / хліб, / Ось / а', 'Here’s the bread, and here’s the juice.', 'ось goes before each thing, and а moves on from the first to the second.'],
    ['tse-mahazyn-a-ne-bank', 'а / Це / банк. / не / магази́н,', 'This is a shop, not a bank.', 'не goes just before the word for “bank”.'],
    ['yak-vas-zvaty', 'зва́ти? / вас / Як', 'What’s your name? (to a stranger)', 'The first word means “how”, although the English question begins with “what”. Next comes вас, “you”.'],
  ] as [Key, string, string, string][]).map(([key, words, hint, explanation]) => ({ words, wordsAreJumbled: true, answer: recordings[key].uk, hint, explanation, sound: sound(key) })),
  onTheStreet: [
    ask('Who is Mariia looking for?', [
      ['Андрі́й', false, 'Андрі́й is the friend she’s talking to.'], ['О́льга', true, 'Mariia says До́бре! А де О́льга? “Fine! And where’s Olha?”'],
    ], said('olha')),
    ask('Where’s Olha?', [
      ['by a hotel', false, 'Andrii doesn’t mention a hotel.'], ['by the bank', true, 'Вона́ там, де банк. “She’s over there, by the bank.”'],
      ['in the shop', false, 'The shop is where Andrii bought his bread and juice.'],
    ], said('vona-tam-de-bank', 'bank')),
    ask('How does Mariia say goodbye?', [
      ['До поба́чення!', false, 'До поба́чення! is the polite goodbye from the shop.'], ['Бува́й!', true, 'Бува́й! is an informal goodbye to one person.'],
    ], said('andrii-bye')),
  ],
  passage: [
    ask('Who are Andrii and Mariia?', [
      ['a family', false, 'The passage doesn’t say they’re related.'], ['friends', true, 'The passage calls them дру́зі, “friends”.'],
    ], said('andrii-i-mariia')),
    ask('What does Andrii have with him?', [
      ['bread and salt', false, 'The word for “salt” is сіль. The passage has сік, “juice”.'], ['bread and juice', true, 'Хліб і сік тут. “The bread and the juice are here.”'],
    ], said('khlib-i-sik-tut')),
    ask('Where are Mariia and Olha?', [
      ['with Andrii', false, 'Andrii is тут, “here”. Mariia and Olha are там, “over there”.'], ['by the bank', true, 'А Марі́я і О́льга там, де банк. “And Mariia and Olha are over there, by the bank.”'],
    ], said('mariia-i-olha')),
  ],
  type: (['den', 'khlib', 'druh', 'dobryi', 'mahazyn-leda', 'muzei'] as const).map((key, index): TypeWordsItem =>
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
    ], said('mahazyn-leda', 'tse-mahazyn', 'tse')),
    ask('A friend asks **Як спра́ви?** How do you reply?', [
      ['Будь ла́ска!', false, 'Будь ла́ска! is “please” or “you’re welcome”.'], ['До́бре!', true, 'До́бре! is “fine”.'], ['До́брий день!', false, 'До́брий день! is a greeting.'],
    ], said('dobre')),
    ask('You’ve asked for bread. The shop assistant says **Це все?** You’d like juice too. What do you say?', [
      ['І сік.', true, 'І сік. is “And juice.”'], ['До поба́чення!', false, 'До поба́чення! is “Goodbye!” You still want your juice.'], ['Приві́т!', false, 'Приві́т! is a greeting between friends.'],
    ], said('andrii-and-juice')),
    ask('You’re leaving the shop. What do you say?', [
      ['Приві́т!', false, 'Приві́т! is a greeting between friends.'], ['Як спра́ви?', false, 'Як спра́ви? asks how someone is.'], ['До поба́чення!', true, 'До поба́чення! is a polite goodbye.'],
    ], said('do-pobachennia')),
  ],
};
/** The letters of the typing exercise and a few more, in the order of a Ukrainian keyboard. */
export const keyboard = [['й', 'у', 'е', 'н', 'г', 'з'], ['х', 'і', 'а', 'р', 'о', 'л'], ['д', 'я', 'м', 'и', 'ь', 'б']];

export const words = {
  use: cards('ya', 'i', 'den', 'dobryi', 'khlib', 'dobre', 'mahazyn-leda', 'druh'),
  usePhrases: cards('dobryi-den', 'do-pobachennia'),
  recognise: cards('yak', 'os', 'podruha', 'druzi', 'litera', 'zvuk', 'bank', 'hotel', 'muzei', 'yohurt', 'sup', 'sil', 'zub', 'syn',
    'rys', 'holub', 'kin', 'los', 'lis', 'pan', 'holod', 'kholod', 'plid', 'plit'),
  // Phrases need the wide column of a list on its own.
  recognisePhrases: [say('assistant-is-that-all'), say('yak-spravy'), { ...say('a-ty-yak'), en: 'And you? (informal)' }, { ...say('andrii-bye'), en: 'Bye! (informal)' },
    { ...say('yak-tebe-zvaty'), en: 'What’s your name? (informal)' }, { ...say('yak-vas-zvaty'), en: 'What’s your name? (polite)' }, say('mene-zvaty-anna')],
};

const listed = new Intl.ListFormat('en-GB', { type: 'conjunction' });
/** One plain name for a recording in the credits: “good, kind” is “good”, and a full stop would end the list. */
const named = ({ en }: Recording) => `“${en.split(', ')[0].replace(/\.$/, '')}”`;
const everyRecording = Object.values<Recording>(clips);
/** Anna Ohoiko’s pages, by the last part of their address. */
const annaPages: Record<string, string> = {
  'ph-essential/': 'essential words and phrases', 'ph-food/': 'food', 'ph-places/': 'places', 'ph-education/': 'education', 'ph-health/': 'health', 'ph-needs/': 'basic needs',
  'ph-language/': 'language', 'vocabulary-family/': 'family', 'animals-in-ukrainian-with-audio/': 'animals',
  'vocabulary-town/': 'the town', 'adjectives-and-adverbs/': 'adjectives and adverbs', 'episode1/': 'informal greetings', 'episode3/': 'introducing yourself',
};
const annaReads = listed.format(Object.entries(annaPages).flatMap(([page, name]) => {
  const items = everyRecording.filter(({ source }) => source === anna + page);
  return items.length ? [`[${name}](${anna}${page}) (${items.map(named).join(', ')})`] : [];
}));
const onSign = (name: Building, key: Key) => ({ src: sign(name), alt: `A building under the sign ${bare(recordings[key].uk).replace('\u0301', '').toUpperCase()}`, caption: `**${recordings[key].uk}** ${recordings[key].en}` });

/* ---------- The lesson, in the order of the page ---------- */
export const lesson: Lesson = {
  number: 4,
  everyWordAloud: true,
  linesFirst: true,
  title: 'Good day!',
  subtitle: 'Six letters, bread and juice',
  description: 'Six more Ukrainian letters, the soft sign, and what to say in a shop and to a friend on the street.',
  cover: {
    scene: jug,
    lead: '**До́брий день!** Hello!',
    text: [
      'You first heard this greeting in lesson 1. With three more letters, **б**, **й** and **ь**, you can read it too.',
      'Andrii buys bread and juice in a small shop. Later, on the street, he runs into his friend Mariia. She’s looking for their friend Olha.',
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
        { p: 'A **магази́н** is a shop, not a magazine. You’ll meet the Ukrainian word for “magazine” in the next lesson.' },
        { heading: 'Й and Я' },
        { p: '**Й** looks like **и** with a small curved mark on top. **И** is a vowel. **Й** is a consonant, so it doesn’t add a syllable. The two vowels in **музе́й** give it two syllables.' },
        { p: '**Я** has two jobs. At the start of a word and after a vowel it stands for two sounds, **й** and **а**, as in **я** and **Марі́я**. After a consonant it stands for just one sound, **а**, and shows that the consonant is soft, as in the name **Ната́ля**, Natalia.' },
        { heading: 'Five signs' },
        { p: 'Signs often use capitals. You now know every letter on these five.' },
        { pictures: [onSign('bread', 'khlib'), onSign('shop', 'mahazyn-leda'), onSign('bank', 'bank'), onSign('museum', 'muzei'), onSign('hotel', 'hotel')] },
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
        { p: 'In Ukrainian, “letter” is **лі́тера** and “sound” is **звук**. The soft sign **Ь** has no sound of its own. It shows that the consonant before it is soft.' },
        { p: 'In lesson 2 you heard soft consonants before **і**, as in **сік**. In **день** there’s no vowel after the last consonant, so **ь** tells you it’s soft. It does the same in the middle of the name **О́льга**, Olha, between two consonants.' },
        { p: 'In each row below, both words have the same letter for the last consonant. On the left the consonant is hard. On the right it’s soft, and **ь** shows that.' },
        { table: [['**ліс** forest', '**лось** elk'], ['**пан** gentleman', '**кінь** horse']], head: ['Hard', 'Soft'] },
        { p: '**син**, “son”, and **рис**, “rice”, end in a hard consonant too, so they have no **ь**.' },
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
        { p: 'Many Ukrainian consonants come in pairs, like **б** and **п**. **Б** is voiced, which means that your throat hums as you say it, and **п** is voiceless, which means that it doesn’t. English *b* and *p* are the same kind of pair.' },
        { table: [['Voiced', '**б**', '**д**', '**з**', '**г**'], ['Voiceless', '**п**', '**т**', '**с**', '**х**']] },
        { p: '**Г** and **х** may surprise you. Ukrainian **г** isn’t the sound of English *g*. You’ll meet the letter for that sound in lesson 6. The voiceless partner of **г** is **х**.' },
        { p: 'In each pair of words below, only one consonant changes.' },
        { table: [['**го́лод** hunger', '**хо́лод** cold'], ['**плід** fruit', '**пліт** raft']], head: ['Voiced', 'Voiceless'] },
        { p: 'A voiced consonant stays voiced at the end of a word. You can hear it in **хліб**, which ends in **б**, and **друг**, which ends in **г**. In **суп**, “soup”, the last consonant is a voiceless **п**.' },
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
        { p: 'In books, some letters look like handwriting when they’re in italics. Italic *г* is a short wave, as in *друг*. Italic *й* looks like the English letter *u* with a curved mark, as in *музе́й*. The other new letters, *б*, *з*, *я* and *ь*, look much as they do in upright print.' },
        { guide: exercises.writeGuide },
        { exercise: { kind: 'handwriting', guided: true, name: 'Letters and words by hand', instruction: 'Trace the letters and words, then copy the greeting.', ...exercises.write } },
      ],
    },
    {
      id: 'shop',
      title: 'In the shop',
      blocks: [
        { p: 'It’s noon, and the shop smells of fresh bread. The shop assistant greets Andrii with {assistant-day} He answers {andrii-day}' },
        { p: '**До́брий день!** means “Hello!” (literally “good day”). **до́брий** means “good, kind”, so **до́брий друг** is a good friend.' },
        { p: 'Andrii asks for bread. {khlib-bud-laska} “Bread, please.”' },
        { p: 'The shop assistant wants to know if he’d like anything else. {assistant-is-that-all} “Is that all?”' },
        { p: 'Andrii remembers the juice. {andrii-and-juice} “And juice.” **і** means “and”. It adds one thing to another, as in **ма́ма і та́то**, “mum and dad”.' },
        { p: 'The shop assistant puts both on the counter. {assistant-here} “Here’s the bread, and here’s the juice.” You say **ось** as you point to something close by or hand it over. You know **а** from lesson 2. Here it moves on from the bread to the juice.' },
        { p: 'Andrii picks up his shopping. {diakuiu-do-pobachennia} “Thank you! Goodbye!” The shop assistant says goodbye too. {assistant-goodbye} “Goodbye!”' },
        { p: '**До поба́чення!** is the usual goodbye in a shop, a bank or a hotel. The words mean “until we meet again”. One of the letters comes later in the course. You can learn the phrase by ear, just as you did with **Дя́кую!**' },
        { p: 'And here’s the whole conversation, from hello to goodbye.' },
        { table: dialogue(shop), conversation: shopConversation },
        { p: 'Bread has a place of honour in Ukraine. Special guests are welcomed with a loaf and some salt, **хліб і сіль**, on an embroidered towel.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'talk', name: 'Your turn in the shop', instruction: 'Listen to the shop assistant and say your lines aloud.', title: 'Bread and juice', exchanges: exercises.shop, conversation: shopConversation } },
      ],
    },
    {
      id: 'street',
      title: 'A friend on the street',
      blocks: [
        { scene: street },
        { heading: 'How are you?' },
        { p: '**Як** means “how”. When friends meet, they often ask **Як спра́ви?** “How are you?” Here **спра́ви** refers to what’s going on in your life. A simple reply is **До́бре!** “Fine!”' },
        { heading: 'Where’s Olha?' },
        { p: 'On the street, away from the shop, Andrii runs into Mariia. She’s looking for their friend Olha, and he saw Olha a minute ago.' },
        { p: 'Mariia is happy to see him. {mariia-hi} “Hi! How are you?”' },
        { p: 'Andrii is fine, and he asks her the same. {andrii-hi} “Hi! Fine. And you?”' },
        { p: 'Mariia is fine too. Then she asks about Olha. {mariia-olha} “Fine! And where’s Olha?”' },
        { p: 'Andrii points down the street. {vona-tam-de-bank} “She’s over there, by the bank.” The last three words literally mean “there, where the bank is”. It’s a simple way to say where someone or something is.' },
        { p: 'Mariia thanks him and hurries off. {mariia-bye} “Thanks! Bye!” Andrii calls after her. {andrii-bye} “Bye!”' },
        { p: '**Бува́й!** is how you say goodbye to one friend. It goes with **Приві́т!** In the shop, **До поба́чення!** goes with **До́брий день!**' },
        { heading: 'Exercises' },
        { exercise: { kind: 'match', name: 'Phrases and meanings', instruction: 'Tap each phrase to hear it, then tap its meaning.', ...exercises.phrases } },
      ],
    },
    {
      id: 'main-text',
      title: 'The whole conversation',
      blocks: [
        { p: 'You know every line now. This is how the conversation sounds when Andrii and Mariia meet.' },
        { table: dialogue(onTheStreet), conversation: streetConversation },
        { p: 'Mariia heads for the bank. Andrii stays where he is for a moment with his bread and juice.' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'On the street', instruction: 'Read the conversation again and answer the questions.', questions: exercises.onTheStreet } },
      ],
    },
    {
      id: 'names',
      title: 'Names and friends',
      blocks: [
        { p: 'With the new letters you can also read what you’ve only heard so far.' },
        { table: [
          ['**Як тебе́ зва́ти?**', 'What’s your name? (to a friend of a friend or a child)'],
          ['**Як вас зва́ти?**', 'What’s your name? (to a stranger)'],
          ['**Мене́ зва́ти А́нна.**', 'My name is Anna.'],
        ] },
        { p: 'In these questions **тебе́** is the informal “you” for one person, and **вас** is the polite “you”. The answer is the same for both. Each question begins with **як**, “how”, where English has “what”.' },
        { heading: 'Friends' },
        { p: 'A male friend is a **друг** and a female friend is a **по́друга**. The plural is **дру́зі**, “friends”.' },
        { p: 'Andrii is still on the street with his shopping, and Mariia has just joined Olha down by the bank. The first sentence about them has a dash. Between two nouns Ukrainian writes a dash where English says “is” or “are”.' },
        { p: '**Андрі́й і Марі́я — дру́зі.** **Андрі́й тут.** **Хліб і сік тут.** **А Марі́я і О́льга там, де банк.**' },
        { p: 'Andrii and Mariia are friends. Andrii is here. The bread and the juice are here. And Mariia and Olha are over there, by the bank.' },
        { p: 'Together with **не**, the word **а** says “this, not that”, as in **Це магази́н, а не банк.** “This is a shop, not a bank.”' },
        { heading: 'Exercises' },
        { exercise: { kind: 'quiz', name: 'Who is where?', instruction: 'Read the short passage again and answer the questions.', questions: exercises.passage } },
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
        { exercise: { kind: 'quiz', name: 'Eight questions', instruction: 'Answer the eight questions from memory.', questions: exercises.check } },
      ],
    },
  ],
  sounds: {
    ...Object.fromEntries((Object.keys(clips) as Key[]).map((key) => [key, sound(key)])),
  },
  credits: {
    title: 'Voices and pictures',
    text: [
      `The conversations, the sentences and some of the words use the computer-made voices Leda and Puck from [Google Gemini](${google}). Leda reads the shop assistant, Mariia and the single words and sentences. Puck reads Andrii and your part.`,
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads many of the words. They come from her free recordings about ${annaReads}, used with credit. The [letter videos](${anna}ukrainian-alphabet/) are hers too.`,
      'Learn Ukrainian provided the illustrations and handwriting.',
      `The drawings of the milk jug and the twin pots are based on [a jug](${honchar}1128) from Malyi Rozhyn and [two joined pots](${honchar}519) made by Vasyl Shostopalets in Sokal in 1872. The patterned fish on the market street comes from [a decorated egg](${honchar}1357) from the Ivano-Frankivsk region. All three are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
    ],
  },
};
