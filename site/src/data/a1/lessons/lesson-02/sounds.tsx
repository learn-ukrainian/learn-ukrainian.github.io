import type { Clip, Exchange, Speaker } from '../../../../trail-post/lesson/Speech';
import type { Letter } from '../../../../trail-post/lesson/LetterPractice';
import { alphabetRows } from '../lesson-01/alphabet';
import { Portrait } from './Illustrations';

const clip = (id: string, uk: string, en: string): Clip => ({ id, uk, en });
export const words = {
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
  tomato: clip('tomat', 'тома́т', 'tomato'),
};
const syllables = ['ма', 'та', 'то', 'кі', 'но', 'се', 'ло'].map((uk, i) =>
  clip(['ma', 'ta', 'to', 'ki', 'no', 'se', 'lo'][i], uk, 'syllable'));
export const commands = {
  listen: clip('slukhaite', 'Слу́хайте.', 'Listen.'),
  repeat: clip('povtoriuite', 'Повто́рюйте.', 'Repeat.'),
  read: clip('chytaite', 'Чита́йте.', 'Read.'),
  write: clip('pyshit', 'Пиші́ть.', 'Write.'),
};

const speaker = (person: Parameters<typeof Portrait>[0]['person'], label: Clip): Speaker =>
  ({ label, portrait: <Portrait person={person} /> });
const woman = speaker('Woman', clip('zhinka', 'Жі́нка', 'Woman'));
const man = speaker('Man', clip('cholovik', 'Чолові́к', 'Man'));
const olena = speaker('Olena', words.olena);
const barista = speaker('Barista', clip('barista', 'Працівни́к кав’я́рні', 'Café worker'));
const partner = speaker('Partner', clip('partner', 'Співрозмо́вник', 'Conversation partner'));
const narrator = speaker('Narrator', clip('dyktor', 'Ди́ктор', 'Narrator'));
export const learner = speaker('You', clip('uchen', 'У́чень', 'You'));
export const reading = (line: Clip): Exchange => ({ speaker: narrator, line });
const people = [woman, man, olena, barista, partner, narrator, learner];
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
  welcome: expression(welcome),
  name: clip('yak-vas-zvaty', 'Як вас зва́ти?', 'What’s your name?'),
  mumHere: clip('mama-tut', 'Ма́ма тут.', 'Mum’s here.'),
  dadThere: clip('tato-tam', 'Та́то там.', 'Dad’s over there.'),
  mumThere: clip('mama-tam', 'Ма́ма там.', 'Mum’s over there.'),
  dadHere: clip('tato-tut', 'Та́то тут.', 'Dad’s here.'),
  mumThereQ: clip('mama-tam-q', 'Ма́ма там?', 'Is Mum over there?'),
  yesMum: clip('yes-mom', 'Так. Ма́ма тут.', 'Yes. Mum’s here.'),
  noCat: clip('no-cat', 'Ні. Кіт там.', 'No. The cat’s over there.'),
  yesDad: clip('yes-dad', 'Так. Та́то там.', 'Yes. Dad’s over there.'),
  noMum: clip('no-mom', 'Ні. Ма́ма тут.', 'No. Mum’s here.'),
  yesCat: clip('yes-cat', 'Так. Кіт там.', 'Yes. The cat’s over there.'),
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
  noJuiceThere: clip('no-juice-there', 'Ні, сік там.', 'No, the juice is over there.'),
  noCatHere: clip('no-cat-here', 'Ні, кіт тут.', 'No, the cat’s here.'),
  yesJuiceThere: clip('yes-juice-there', 'Так, сік там.', 'Yes, the juice is over there.'),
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
  summerVillage: clip('lito-selo', 'лі́то — село́', 'summer — village'),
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
  poppyTomato: clip('mak-tomat', 'мак — тома́т', 'poppy — tomato'),
  olenaAndCat: clip('olena-and-cat', 'Це Оле́на, а це кіт.', 'This is Olena, and this is a cat.'),
  reversePlaces: clip('reverse-places', 'Та́то тут, а ма́ма там.', 'Dad’s here, but Mum’s over there.'),
  catOlena: clip('cat-olena', 'Кіт тут, а Оле́на там.', 'The cat’s here, but Olena’s over there.'),
  notCocoa: clip('not-cocoa', 'Ні, це не кака́о, а сік.', 'No, it’s not cocoa, it’s juice.'),
  notOlena: clip('not-olena', 'Ні, це не Оле́на, а ма́ма.', 'No, it’s not Olena, it’s Mum.'),
  cocoaQ: clip('cocoa-q', 'Це кака́о?', 'Is this cocoa?'),
  correction: clip('correction', 'Це не сік, а кака́о.', 'It’s not juice, it’s cocoa.'),
  catDad: clip('cat-dad', 'Кіт тут, а та́то там.', 'The cat’s here, but Dad’s over there.'),
  yourSentence: clip('your-sentence', 'Оле́на тут, а кіт там.', 'Olena’s here, but the cat’s over there.'),
  yourCorrection: clip('your-correction', 'Ні, це не ма́ма, а Оле́на.', 'No, it’s not Mum, it’s Olena.'),
  yourReverse: clip('your-reverse', 'Кіт там, а Оле́на тут.', 'The cat’s over there, but Olena’s here.'),
};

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
    [woman, 'Це кіт?', 'Is that a cat?'], [man, 'Так, це кіт!', 'Yes, it’s a cat!'],
  ]),
  gate: conversation('gate', [
    [woman, 'Ма́ма тут?', 'Is Mum here?'], [man, 'Так, ма́ма тут.', 'Yes, Mum’s here.'],
    [woman, 'Та́то там?', 'Is Dad over there?'], [man, 'Так, та́то там.', 'Yes, Dad’s over there.'],
  ]),
  garden: conversation('garden', [
    [woman, ...catHere], [man, 'Так, кіт тут.', 'Yes, the cat’s here.'],
    [woman, 'Та́то тут?', 'Is Dad here?'], [man, 'Ні, та́то там.', 'No, Dad’s over there.'],
  ]),
  away: conversation('away', [[woman, ...catHere], [man, ...catAway]]),
  window: conversation('window', [
    [woman, 'Сік тут?', 'Is the juice here?'], [man, 'Так, сік тут.', 'Yes, the juice is here.'],
    [woman, ...catHere], [man, 'Ні, кіт не тут.', 'No, the cat isn’t here.'],
    [woman, ...catThere], [man, ...yesThere],
    [woman, 'Сік там?', 'Is the juice over there?'], [man, 'Ні, сік тут.', 'No, the juice is here.'],
  ]),
  cups: conversation('cups', [
    [woman, ...juiceQuestion], [man, ...yesJuice], [woman, ...juiceQuestion], [man, ...noJuice],
  ]),
  guess: conversation('guess', [
    [woman, ...juiceQuestion], [learner, ...yesJuice], [woman, ...juiceQuestion], [learner, ...noJuice],
    [woman, ...juiceQuestion], [learner, 'Ні, це не сік. Це кіт!', 'No, this isn’t juice. It’s a cat!'],
  ]),
  name: conversation('name', [
    [man, lines.name.uk, lines.name.en], [olena, 'Мене́ зва́ти Оле́на.', 'My name is Olena.'],
  ]),
  correct: conversation('correct', [
    [woman, ...juiceQuestion], [man, 'Ні, це не сік, а кака́о.', 'No, it’s not juice, it’s cocoa.'],
  ]),
  album: conversation('album', [
    [man, lines.mum.uk, lines.mum.en], [olena, 'А це?', 'And this?'], [man, lines.dad.uk, lines.dad.en],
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
    [woman, 'Це Оле́на?', 'Is this Olena?'], [man, 'Так, це Оле́на.', 'Yes, this is Olena.'],
    [woman, ...juiceQuestion], [man, ...noJuice], [woman, ...catHere], [man, 'Ні, кіт там.', 'No, the cat’s over there.'],
    [woman, 'А ма́ма?', 'What about Mum?'], [man, lines.places.uk, lines.places.en],
  ]),
};

const sources: Record<string, string[]> = {
  '01': ['kit', 'mama', 'tato', 'ni', 'tak', 'tut', 'sik', 'olena', 'vowel-i', 'vowel-e', 'vas', 'yak-vas-zvaty',
    'dyktor', 'kakao', 'tomat', 'ma', 'ta', 'to', 'mama-tut', 'tato-tam', 'chytaite', 'slukhaite', 'povtoriuite', 'mama-tam', 'tato-tut'],
  '03': ['ne'],
  '04': ['yak'],
  '05': ['cholovik'],
  '06': ['zhinka'],
  '08': ['mene', 'zvaty', 'a'],
};
const reused = Object.fromEntries(Object.entries(sources).flatMap(([number, ids]) => ids.map(id => [id, number])));
const all = [...vocabulary, ...Object.values(commands), ...Object.values(lines),
  ...Object.values(talks).flatMap(({ take, lines }) => [take, ...lines.map(item => item.line)])];
export const paths = Object.fromEntries(all.map(({ id }) => [id, `/audio/a1/lesson-${reused[id] ?? '02'}/${id}.mp3`]));
// The preview can use an existing reading of the same words while a speaker’s cut is pending.
export const readings = Object.fromEntries(Object.values(talks).flatMap(talk => talk.lines.flatMap(({ line }) => {
  const match = [words.thanks, welcome, lines.name].find(phrase => phrase.uk === line.uk && phrase.en === line.en);
  return match ? [[line.id, match.id]] : [];
})));
