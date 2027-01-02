import type { Clip, Exchange, Speaker } from '../../../../trail-post/lesson/Speech';
import type { Letter } from '../../../../trail-post/lesson/LetterPractice';
import { alphabetRows } from '../lesson-01/alphabet';
import { Portrait } from './Illustrations';

const clip = (id: string, uk: string, en: string): Clip => ({ id, uk, en });
export const words = {
  hatch: clip('liuk', 'люк', 'hatch'),
  bow: clip('luk', 'лук', 'bow'),
  cat: clip('kit', 'кіт', 'cat'),
  mum: clip('mama', 'ма́ма', 'Mum'),
  dad: clip('tato', 'та́то', 'Dad'),
  no: clip('ni', 'ні', 'no'),
  yes: clip('tak', 'так', 'yes'),
  here: clip('tut', 'тут', 'here'),
  juice: clip('sik', 'сік', 'juice'),
  olena: clip('olena', 'Оле́на', 'Olena'),
  i: clip('vowel-i', 'і', 'vowel'),
  e: clip('vowel-e', 'е', 'vowel'),
  you: clip('vas', 'вас', 'you'),
  this: clip('tse', 'це', 'this, that'),
  there: clip('tam', 'там', 'over there'),
  village: clip('selo', 'село́', 'village'),
  summer: clip('lito', 'лі́то', 'summer'),
  thanks: clip('diakuiu', 'Дя́кую!', 'Thank you!'),
  poppy: clip('mak', 'мак', 'poppy'),
  cinema: clip('kino', 'кіно́', 'cinema, film'),
  price: clip('tsina', 'ціна́', 'price'),
  not: clip('ne', 'не', 'not'),
  how: clip('yak', 'як', 'how'),
  me: clip('mene', 'мене́', 'me'),
  call: clip('zvaty', 'зва́ти', 'to call'),
  and: clip('a', 'а', 'and, but'),
  cocoa: clip('kakao', 'кака́о', 'cocoa'),
};
const syllables = ['ма', 'та', 'то', 'кі', 'но', 'се', 'ло'].map((uk, i) =>
  clip(['ma', 'ta', 'to', 'ki', 'no', 'se', 'lo'][i], uk, 'syllable'));
export const commands = {
  listen: clip('slukhaite', 'Слу́хайте.', 'Listen.'),
  repeat: clip('povtoriuite', 'Повторі́ть.', 'Repeat.'),
  read: clip('chytaite', 'Чита́йте.', 'Read.'),
  write: clip('pyshit', 'Пиші́ть.', 'Write.'),
};

const speaker = (person: Parameters<typeof Portrait>[0]['person'], label: Clip): Speaker =>
  ({ label, portrait: <Portrait person={person} /> });
export const nina = speaker('Nina', clip('nina', 'Ні́на', 'Nina'));
export const maks = speaker('Maks', clip('maks', 'Макс', 'Maks'));
const olena = speaker('Olena', words.olena);
const barista = speaker('Barista', clip('barista', 'Працівни́к кав’я́рні', 'Café worker'));
const partner = speaker('Partner', clip('partner', 'Співрозмо́вник', 'Conversation partner'));
const narrator = speaker('Narrator', clip('narrator', 'Ди́ктор', 'Narrator'));
export const learner = speaker('You', clip('uchen', 'У́чень', 'You'));
export const reading = (line: Clip): Exchange => ({ speaker: narrator, line });
const people = [nina, maks, olena, barista, partner, learner];
export const vocabulary = [...Object.values(words), ...syllables, ...people.map(person => person.label)];

const examples: Record<string, Clip> = {
  І: words.cat, Н: words.no, Е: words.not, С: words.juice, Ц: words.this, Л: words.olena,
};
const vowels: Record<string, Clip> = { І: words.i, Е: words.e };
export const letters: Letter[] = alphabetRows.filter(([upper]) => upper in examples)
  .map(([upper, lower, , video]) => ({ upper, lower, word: examples[upper], video, sound: vowels[upper], today: true }));

// Keep the expression together, including when a learner taps either part.
const welcome = clip('you-are-welcome', 'Будь ла́ска!', 'You’re welcome!');
const expression = (line: Clip, meaning = line.en): Clip => {
  const phrase = { ...line, en: meaning };
  return { ...line, readings: { будь: phrase, ласка: phrase } };
};
export const lines = {
  hereQ: clip('tut-q', 'тут?', 'here?'),
  thereQ: clip('tam-q', 'там?', 'over there?'),
  catHereQ: clip('kit-tut-q', 'Кіт тут?', 'Is the cat here?'),
  yesCatHere: clip('tak-kit-tut', 'Так, кіт тут.', 'Yes, the cat’s here.'),
  noDadThere: clip('ni-tato-tam', 'Ні, та́то там.', 'No, Dad’s over there.'),
  catAway: clip('cat-away', 'Ні, кіт не тут. Кіт там.', 'No, the cat isn’t here. It’s over there.'),
  listenKey: clip('listen-key', 'ні — сік — не — кіт', 'no — juice — not — cat'),
  shortNo: clip('not-juice', 'Ні, це не сік.', 'No, this isn’t juice.'),
  maksParents: clip('maks-parents', 'Це ма́ма, а це та́то.', 'This is Mum, and this is Dad.'),
  negate: clip('negate', 'не …, а …', 'not …, but …'),
  noJuiceCocoa: clip('no-juice-cocoa', 'Ні, це не сік, а кака́о.', 'No, it’s not juice, it’s cocoa.'),
  softN: clip('soft-n', 'Кіт не тут. — Ні, кіт там.', 'The cat isn’t here. — No, the cat’s over there.'),
  softTs: clip('soft-ts', 'ціна́ — Це сік.', 'price — This is juice.'),
  softS: clip('soft-s', 'село́ — Сік тут.', 'village — The juice is here.'),
  softL: clip('soft-l', 'люк — лук', 'hatch — bow'),
  noCatThere: clip('ni-kit-tam', 'Ні, кіт там.', 'No, the cat’s over there.'),
  stressKey: clip('stress-key', 'кіно́ — Оле́на — село́ — лі́то', 'cinema — Olena — village — summer'),
  priceMum: clip('price-mum', 'ціна́ — ма́ма', 'price — Mum'),
  welcome: expression(welcome),
  myName: clip('mene-zvaty', 'Мене́ зва́ти …', 'My name is …'),
  please: expression(clip('bud-laska', 'Будь ла́ска!', 'Please / Here you are')),
  name: clip('yak-vas-zvaty', 'Як вас зва́ти?', 'What’s your name?'),
  mumHere: clip('mama-tut', 'Ма́ма тут.', 'Mum’s here.'),
  dadThere: clip('tato-tam', 'Та́то там.', 'Dad’s over there.'),
  mumThere: clip('mama-tam', 'Ма́ма там.', 'Mum’s over there.'),
  dadHere: clip('tato-tut', 'Та́то тут.', 'Dad’s here.'),
  yesQ: clip('yes-q', 'Так?', 'Yes?'),
  noQ: clip('no-q', 'Ні?', 'No?'),
  yesNo: clip('tak-ni', 'так — ні', 'yes — no'),
  notNo: clip('ne-ni', 'не — ні', 'not — no'),
  noNot: clip('ni-ne', 'ні — не', 'no — not'),
  catHere: clip('kit-tut', 'Кіт тут.', 'The cat’s here.'),
  catNotHere: clip('kit-ne-tut', 'Кіт не тут.', 'The cat isn’t here.'),
  juiceHere: clip('sik-tut', 'Сік тут.', 'The juice is here.'),
  catThere: clip('kit-tam', 'Кіт там.', 'The cat’s over there.'),
  notHere: clip('not-here', 'Ні, не тут.', 'No, not here.'),
  cat: clip('tse-kit', 'Це кіт.', 'This is a cat.'),
  juice: clip('tse-sik', 'Це сік.', 'This is juice.'),
  mum: clip('tse-mama', 'Це ма́ма.', 'This is Mum.'),
  dad: clip('tse-tato', 'Це та́то.', 'This is Dad.'),
  notJuice: clip('tse-ne-sik', 'Це не сік.', 'This isn’t juice.'),
  cocoa: clip('tse-kakao', 'Це кака́о.', 'This is cocoa.'),
  notCat: clip('tse-ne-kit', 'Це не кіт.', 'This isn’t a cat.'),
  notDad: clip('tse-ne-tato', 'Це не та́то.', 'This isn’t Dad.'),
  negative: clip('tse-ne', 'Це не …', 'This isn’t …'),
  contrast: clip('tse-ne-a', 'Це не …, а …', 'It’s not …, it’s …'),
  andWhat: clip('and-what', 'А це …?', 'And this …?'),
  olena: clip('tse-olena', 'Це Оле́на.', 'This is Olena.'),
  olenaHere: clip('olena-tut', 'Оле́на тут.', 'Olena’s here.'),
  olenaThere: clip('olena-tam', 'Оле́на там.', 'Olena’s over there.'),
  blendMum: clip('ma-ma-mama', 'ма — ма — ма́ма', 'Mum'),
  blendDad: clip('ta-to-tato', 'та — то — та́то', 'Dad'),
  blendCinema: clip('ki-no-kino', 'кі — но — кіно́', 'cinema, film'),
  blendVillage: clip('se-lo-selo', 'се — ло — село́', 'village'),
  mumDad: clip('mama-tato', 'ма́ма — та́то', 'Mum — Dad'),
  cinemaVillage: clip('kino-selo', 'кіно́ — село́', 'cinema — village'),
  village: clip('tse-selo', 'Це село́.', 'This is a village.'),
  cinema: clip('tse-kino', 'Це кіно́.', 'This is a film.'),
  thisPrice: clip('tse-tsina', 'це — ціна́', 'this — price'),
  villageSummer: clip('selo-lito', 'село́ — лі́то', 'village — summer'),
  villageJuice: clip('selo-sik', 'село́ — сік', 'village — juice'),
  hard: clip('hard', 'не — це — село́ — Оле́на', 'not — this — village — Olena'),
  soft: clip('soft', 'ні — ціна́ — лі́то — сік', 'no — price — summer — juice'),
  catCinema: clip('kit-kino', 'кіт — кіно́', 'cat — cinema'),
  priceThis: clip('tsina-tse', 'ціна́ — це', 'price — this'),
  olenaSummer: clip('olena-lito', 'Оле́на — лі́то', 'Olena — summer'),
  juiceVillage: clip('sik-selo', 'сік — село́', 'juice — village'),
  summerOlena: clip('lito-olena', 'лі́то — Оле́на', 'summer — Olena'),
  villageCinema: clip('selo-kino', 'село́ — кіно́', 'village — cinema'),
  parents: clip('parents', 'Це ма́ма, а це та́то.', 'This is Mum, and this is Dad.'),
  drinks: clip('drinks', 'Це сік, а це кака́о.', 'This is juice, and this is cocoa.'),
  places: clip('places', 'Ма́ма тут, а та́то там.', 'Mum’s here, but Dad’s over there.'),
  olenaCat: clip('olena-cat', 'Оле́на тут, а кіт там.', 'Olena’s here, but the cat’s over there.'),
  villagePoppy: clip('village-poppy', 'Це село́. А це мак.', 'This is a village. And this is a poppy.'),
  andMum: clip('and-mom', 'Та́то там. А ма́ма?', 'Dad’s over there. What about Mum?'),
  catJuice: clip('kit-sik', 'кіт — сік', 'cat — juice'),
  poppyCocoa: clip('mak-kakao', 'мак — кака́о', 'poppy — cocoa'),
  olenaAndCat: clip('olena-and-cat', 'Це Оле́на, а це кіт.', 'This is Olena, and this is a cat.'),
  reversePlaces: clip('reverse-places', 'Та́то тут, а ма́ма там.', 'Dad’s here, but Mum’s over there.'),
  catOlena: clip('cat-olena', 'Кіт тут, а Оле́на там.', 'The cat’s here, but Olena’s over there.'),
  notOlena: clip('not-olena', 'Ні, це не Оле́на, а ма́ма.', 'No, it’s not Olena, it’s Mum.'),
  correction: clip('correction', 'Це не сік, а кака́о.', 'It’s not juice, it’s cocoa.'),
  catDad: clip('cat-dad', 'Кіт тут, а та́то там.', 'The cat’s here, but Dad’s over there.'),
  yourSentence: clip('your-sentence', 'Оле́на тут, а кіт там.', 'Olena’s here, but the cat’s over there.'),
  yourCorrection: clip('your-correction', 'Ні, це не ма́ма, а Оле́на.', 'No, it’s not Mum, it’s Olena.'),
  yourReverse: clip('your-reverse', 'Кіт там, а Оле́на тут.', 'The cat’s over there, but Olena’s here.'),
};

export const placeOptions = [
  [clip('place-option-1', 'Ні, кіт не тут.', 'No, the cat isn’t here.'), clip('place-option-2', 'Ні, кіт не там.', 'No, the cat isn’t over there.')],
  [clip('place-option-3', 'Ні, сік не тут.', 'No, the juice isn’t here.'), clip('place-option-4', 'Ні, сік не там.', 'No, the juice isn’t over there.')],
  [clip('place-option-5', 'Ні, та́то не там.', 'No, Dad isn’t over there.'), clip('place-option-6', 'Ні, та́то не тут.', 'No, Dad isn’t here.')],
  [clip('place-option-7', 'Ні, ма́ма не там.', 'No, Mum isn’t over there.'), clip('place-option-8', 'Ні, ма́ма не тут.', 'No, Mum isn’t here.')],
];

function conversation(name: string, turns: [Speaker, string, string][], starts: number[] = []) {
  const take = clip('conversation-lesson-02-' + name, turns.map(([, uk]) => uk).join(' '), name);
  const lines: Exchange[] = turns.map(([speaker, uk, en], index) => {
    const line = clip(name + '-' + (index + 1), uk, en);
    if (uk === welcome.uk) return { speaker, line: expression(line), start: starts[index] };
    if (uk.includes('будь')) {
      const phrase = { ...line, en: 'please' };
      line.readings = { будь: phrase, ласка: phrase };
    }
    return { speaker, line, start: starts[index] };
  });
  return { take, lines };
}
const juiceQuestion = ['Це сік?', 'Is this juice?'] as const;
const yesJuice = ['Так, це сік.', 'Yes, this is juice.'] as const;
const noJuice = ['Ні, це не сік. Це кака́о.', 'No, this isn’t juice. It’s cocoa.'] as const;
const catHere = ['Кіт тут?', 'Is the cat here?'] as const;
const catThere = ['Кіт там?', 'Is the cat over there?'] as const;
const catAway = ['Ні, кіт не тут. Кіт там.', 'No, the cat isn’t here. It’s over there.'] as const;
const yesThere = ['Так, кіт там.', 'Yes, the cat’s over there.'] as const;
const thanks = [words.thanks.uk, words.thanks.en] as const;
const reply = [welcome.uk, welcome.en] as const;
const counter = (name: string, visitor: Speaker, server: Speaker) => conversation(name, [
  [visitor, ...juiceQuestion], [server, ...yesJuice], [visitor, ...thanks], [server, ...reply],
]);
export const talks = {
  chair: conversation('chair', [
    [nina, 'Це кіт?', 'Is that a cat?'], [maks, 'Так, це кіт!', 'Yes, it’s a cat!'],
  ]),
  gate: conversation('gate', [
    [nina, 'Ма́ма тут?', 'Is Mum here?'], [maks, 'Так, ма́ма тут.', 'Yes, Mum’s here.'],
    [nina, 'Та́то там?', 'Is Dad over there?'], [maks, 'Так, та́то там.', 'Yes, Dad’s over there.'],
  ]),
  garden: conversation('garden', [
    [nina, ...catHere], [maks, 'Так, кіт тут.', 'Yes, the cat’s here.'],
    [nina, 'Та́то тут?', 'Is Dad here?'], [maks, 'Ні, та́то там.', 'No, Dad’s over there.'],
  ]),
  away: conversation('away', [[nina, ...catHere], [maks, ...catAway]]),
  positions: conversation('positions', [
    [nina, 'Ма́ма тут?', 'Is Mum here?'], [maks, 'Так. Ма́ма тут.', 'Yes. Mum’s here.'],
    [nina, ...catHere], [maks, 'Ні. Кіт там.', 'No. The cat’s over there.'],
    [nina, 'Та́то там?', 'Is Dad over there?'], [maks, 'Так. Та́то там.', 'Yes. Dad’s over there.'],
    [nina, 'Ма́ма там?', 'Is Mum over there?'], [maks, 'Ні. Ма́ма тут.', 'No. Mum’s here.'],
    [nina, ...catThere], [maks, 'Так. Кіт там.', 'Yes. The cat’s over there.'],
  ]),
  mixed: conversation('mixed', [
    [nina, ...catHere], [maks, ...catAway],
    [nina, 'Сік там?', 'Is the juice over there?'], [maks, 'Ні, сік не там. Сік тут.', 'No, the juice isn’t over there. It’s here.'],
    [nina, 'Та́то тут?', 'Is Dad here?'], [maks, 'Ні, та́то не тут. Та́то там.', 'No, Dad isn’t here. He’s over there.'],
    [nina, 'Ма́ма там?', 'Is Mum over there?'], [maks, 'Ні, ма́ма не там. Ма́ма тут.', 'No, Mum isn’t over there. She’s here.'],
  ]),
  short: conversation('short', [
    [nina, 'Сік тут?', 'Is the juice here?'], [maks, 'Так, сік тут.', 'Yes, the juice is here.'],
    [nina, ...catThere], [maks, ...yesThere],
    [nina, 'Сік там?', 'Is the juice over there?'], [maks, 'Ні, сік тут.', 'No, the juice is here.'],
  ]),
  yourName: conversation('your-name', [
    [olena, lines.name.uk, lines.name.en], [learner, lines.myName.uk, lines.myName.en],
  ]),
  fix: conversation('fix', [
    [nina, ...juiceQuestion], [maks, lines.noJuiceCocoa.uk, lines.noJuiceCocoa.en],
    [nina, 'Це ма́ма?', 'Is this Mum?'], [maks, lines.yourCorrection.uk, lines.yourCorrection.en],
    [nina, 'Це кака́о?', 'Is this cocoa?'], [maks, 'Ні, це не кака́о, а сік.', 'No, it’s not cocoa, it’s juice.'],
  ]),
  askPhoto: conversation('ask-photo', [
    [maks, lines.mum.uk, lines.mum.en], [learner, 'А це?', 'And this?'], [maks, lines.dad.uk, lines.dad.en],
  ]),
  extra: conversation('extra', [
    [nina, 'Сік тут?', 'Is the juice here?'], [maks, 'Ні, сік там.', 'No, the juice is over there.'],
    [nina, ...catThere], [maks, 'Ні, кіт тут.', 'No, the cat’s here.'],
  ]),
  cups: conversation('cups', [
    [nina, ...juiceQuestion], [maks, ...yesJuice], [nina, ...juiceQuestion], [maks, ...noJuice],
  ]),
  guess: conversation('guess', [
    [nina, ...juiceQuestion], [learner, ...yesJuice], [nina, ...juiceQuestion], [learner, ...noJuice],
    [nina, ...juiceQuestion], [learner, 'Ні, це не сік. Це кіт!', 'No, this isn’t juice. It’s a cat!'],
  ]),
  name: conversation('name', [
    [maks, lines.name.uk, lines.name.en], [olena, 'Мене́ зва́ти Оле́на.', 'My name is Olena.'],
  ]),
  correct: conversation('correct', [
    [nina, ...juiceQuestion], [maks, 'Ні, це не сік, а кака́о.', 'No, it’s not juice, it’s cocoa.'],
  ]),
  album: conversation('album', [
    [maks, lines.mum.uk, lines.mum.en], [olena, 'А це?', 'And this?'], [maks, lines.dad.uk, lines.dad.en],
  ]),
  thanks: conversation('thanks', [[olena, ...thanks], [barista, ...reply]]),
  cafe: counter('cafe', olena, barista),
  customer: counter('customer', learner, barista),
  serve: counter('serve', olena, learner),
  please: conversation('please', [
    [olena, 'Сік, будь ла́ска.', 'Juice, please.'], [barista, welcome.uk, 'Here you are.'],
    [olena, ...thanks], [barista, ...reply],
  ]),
  bench: conversation('bench', [
    [partner, 'Це ма́ма?', 'Is this Mum?'], [learner, 'Ні, це не ма́ма. Це Оле́на.', 'No, this isn’t Mum. It’s Olena.'],
    [partner, ...juiceQuestion], [learner, ...yesJuice],
    [partner, ...catHere], [learner, ...catAway], [partner, ...catThere], [learner, ...yesThere],
  ]),
  phone: conversation('phone', [
    [nina, 'Це Оле́на?', 'Is this Olena?'], [maks, 'Так, це Оле́на.', 'Yes, this is Olena.'],
    [nina, ...juiceQuestion], [maks, ...noJuice], [nina, ...catHere], [maks, 'Ні, кіт там.', 'No, the cat’s over there.'],
    [nina, 'А ма́ма?', 'What about Mum?'], [maks, lines.places.uk, lines.places.en],
  ]),
};

const sources: Record<string, string[]> = {
  '01': ['pyshit', 'kit', 'mama', 'tato', 'ni', 'tak', 'tut', 'sik', 'olena', 'vas', 'yak-vas-zvaty', 'mene-zvaty',
    'kakao', 'ma', 'ta', 'to', 'mama-tut', 'tato-tam', 'chytaite', 'slukhaite', 'mama-tam', 'tato-tut'],
  '03': ['ne'],
  '04': ['yak'],
  '08': ['mene', 'zvaty'],
};
const reused = Object.fromEntries(Object.entries(sources).flatMap(([number, ids]) => ids.map(id => [id, number])));
const all = [...vocabulary, ...placeOptions.flat(), ...Object.values(commands), ...Object.values(lines),
  ...Object.values(talks).flatMap(({ take, lines }) => [take, ...lines.map(item => item.line)])];
export const paths = {
  ...Object.fromEntries(all.map(({ id }) => [id, `/audio/a1/lesson-${reused[id] ?? '02'}/${id}.mp3`])),
  povtoriuite: '/audio/a1/lesson-01/povtorit.mp3',
  a: '/audio/a1/lesson-01/anna-a.mp3',
  commonsI: '/audio/a1/lesson-01/vowel-i.mp3',
};
// The isolated vowel by Anna takes precedence as soon as the new file arrives.
export const readings = { 'vowel-i': 'commonsI' };
