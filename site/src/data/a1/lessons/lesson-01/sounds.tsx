import type { Clip, Exchange, Speaker } from '../../../../trail-post/lesson/Speech';
import type { Letter } from '../../../../trail-post/lesson/LetterPractice';
import { alphabetRows } from './alphabet';
import { Portrait, type Person } from './People';

const clip = (id: string, uk: string, en: string): Clip => ({ id, uk, en });
export const words = {
  hi: clip('pryvit', 'Приві́т!', 'Hi!'),
  hello: clip('dobryi-den', 'До́брий день!', 'Hello!'),
  good: clip('dobryi', 'до́брий', 'good'),
  day: clip('den', 'день', 'day'),
  how: clip('yak', 'як', 'how'),
  you: clip('vas', 'вас', 'you'),
  call: clip('zvaty', 'зва́ти', 'to call'),
  me: clip('mene', 'мене́', 'me'),
  very: clip('duzhe', 'ду́же', 'very'),
  nice: clip('pryiemno', 'приє́мно', 'nice'),
  mom: clip('mama', 'ма́ма', 'mom'),
  dad: clip('tato', 'та́то', 'dad'),
  here: clip('tut', 'тут', 'here'),
  there: clip('tam', 'там', 'there'),
  yes: clip('tak', 'так', 'yes'),
  tomato: clip('tomat', 'тома́т', 'tomato'),
  cocoa: clip('kakao', 'кака́о', 'cocoa'),
  poppy: clip('mak', 'мак', 'a poppy / the poppy'),
  marta: clip('marta', 'Ма́рта', 'Marta'),
  oleh: clip('oleh', 'Оле́г', 'Oleh'),
  a: clip('vowel-a', 'а', 'vowel'),
  and: clip('a', 'а', 'and, what about…?'),
  o: clip('vowel-o-leda', 'о', 'vowel'),
  u: clip('vowel-u', 'у', 'vowel'),
  learner: clip('vy', 'Ви', 'You'),
  coffee: clip('kava-anna', 'КА́ВА', 'coffee.'),
  secondTomato: clip('pomidor', 'помідо́р', 'tomato.'),
  ma: clip('ma', 'ма', 'syllable'),
  ta: clip('ta', 'та', 'syllable'),
  to: clip('to', 'то', 'syllable'),
};
export const commands = {
  listen: clip('slukhaite', 'Слу́хайте.', 'Listen.'),
  repeat: clip('povtoriuite', 'Повто́рюйте.', 'Repeat.'),
  read: clip('chytaite', 'Чита́йте.', 'Read.'),
  write: clip('pyshit', 'Пиші́ть.', 'Write.'),
};
export const learner: Speaker = { label: words.learner, portrait: <span className="mic" aria-hidden="true">🎙️</span> };
const person = (name: Person | 'Narrator', label: Clip): Speaker => ({ label, portrait: <Portrait person={name} /> });
export const marta = person('Marta', words.marta);
export const oleh = person('Oleh', words.oleh);
export const narrator = person('Narrator', clip('dyktor', 'Ди́ктор', 'Narrator'));
const friend = person('Friend', clip('druh', 'Друг', 'friend'));
const bookseller = person('Bookseller', clip('prodavchynia', 'Продавчи́ня', 'bookseller'));
const visitor = person('Visitor', clip('vidviduvach', 'Відві́дувач', 'visitor'));
const daughter = person('Daughter', clip('donka', 'До́нька', 'daughter'));
const son = person('Son', clip('syn', 'Син', 'son'));

export const lines = {
  parents: clip('mama-tato', 'Ма́ма. Та́то.', 'Mom. Dad.'),
  reverse: clip('tato-mama', 'Та́то. Ма́ма.', 'Dad. Mom.'),
  hereYes: clip('tut-tak', 'Тут. Так.', 'Here. Yes.'),
  yesHere: clip('tak-tut', 'Так. Тут.', 'Yes. Here.'),
  food: clip('tomat-kakao', 'Тома́т. Кака́о.', 'Tomato. Cocoa.'),
  momHere: clip('mama-tut', 'Ма́ма тут.', 'Mom is here.'),
  dadThere: clip('tato-tam', 'Та́то там.', 'Dad is there.'),
  poppyHere: clip('mak-tut', 'Мак тут.', 'The poppy is here.'),
  askMom: clip('mama-tut-q', 'Ма́ма тут?', 'Is Mom here?'),
  yesMom: clip('tak-mama-tut', 'Так, ма́ма тут.', 'Yes, Mom is here.'),
  dadHere: clip('tato-tut', 'Та́то тут.', 'Dad is here.'),
  momThere: clip('mama-tam', 'Ма́ма там.', 'Mom is there.'),
  askThere: clip('tato-tam-q', 'Та́то там?', 'Is Dad there?'),
  poppyThere: clip('mak-tam', 'Мак там.', 'The poppy is there.'),
  askName: clip('yak-vas-zvaty', 'Як вас зва́ти?', "What's your name?"),
  myName: clip('mene-zvaty', 'Мене́ зва́ти …', 'My name is …'),
  nameOleh: clip('name-oleh', 'Мене́ зва́ти Оле́г.', 'My name is Оле́г.'),
  blendMom: clip('ma-ma-mama', 'ма　ма　ма́ма', 'mom'),
  blendDad: clip('ta-to-tato', 'та　то　та́то', 'dad'),
  oDad: clip('o-tato', 'о　та́то', 'dad'),
  uHere: clip('u-tut', 'у　тут', 'here'),
  aYes: { ...clip('a-tak', 'а　так', 'yes'), readings: { [words.a.uk]: words.a } },
  matched: clip('match-list', 'Та́то. Тут. Ма́ма. Так.', 'Dad. Here. Mom. Yes.'),
  reverseFood: clip('kakao-tomat', 'Кака́о. Тома́т.', 'Cocoa. Tomato.'),
  momPoppy: clip('mom-poppy', 'Ма́ма тут. Мак тут.', 'Mom is here. The poppy is here.'),
  dadPoppy: clip('dad-poppy', 'Та́то тут. Мак там.', 'Dad is here. The poppy is there.'),
  dadTone: clip('dad-intonation', 'Та́то там.　Та́то там?', 'Dad is there. Is Dad there?'),
  momTone: clip('mom-intonation', 'Ма́ма тут.　Ма́ма тут?', 'Mom is here. Is Mom here?'),
  variant: clip('variant', 'Варіант', 'Option'),
  nameMarta: clip('name-marta', 'Мене́ зва́ти Ма́рта.', 'My name is Ма́рта.'),
  check: clip('check-name', 'Мене́ зва́ти … А як вас зва́ти?', "My name is … And what's yours?"),
  pleased: clip('duzhe-pryiemno', 'Ду́же приє́мно!', 'Nice to meet you!'),
  back: clip('marta-back', 'А як вас зва́ти?', "And what's your name?"),
  summary: clip('tato-tut-mama-tam', 'Та́то тут. Ма́ма там.', "Dad's here. Mom's there."),
};
const exchange = (speaker: Speaker, line: Clip): Exchange => ({ speaker, line });
export const reading = (line: Clip): Exchange => exchange(narrator, line);
export const olehPleased = { ...lines.pleased, id: 'oleh-pleased' };
export const martaAsk = exchange(marta, { ...lines.askName, id: 'marta-ask' });
export const martaName = exchange(marta, clip('marta-name', 'Мене́ зва́ти Ма́рта.', 'My name is Ма́рта.'));
export const ownNames = [exchange(learner, { ...lines.nameMarta, id: 'you-name-marta' }),
  exchange(learner, { ...lines.nameOleh, id: 'you-name-oleh' })];
const askBack = clip('', 'Мене́ зва́ти Ма́рта. А як вас зва́ти?', "My name is Marta. And what's your name?");

function conversation(name: string, turns: [Speaker, Clip][], starts: number[] = []) {
  const take = clip('conversation-lesson-01-' + name, turns.map(([, line]) => line.uk).join(' '), name);
  const lines = turns.map(([speaker, line], i) => ({
    speaker, line: { ...line, id: name + '-' + (i + 1) }, start: starts[i],
  }));
  return { take, lines };
}
export const wave = conversation('wave', [[marta, words.hi], [learner, words.hi]], [0, 1.25]);
export const mates = conversation('mates', [[friend, words.hi], [oleh, words.hi]], [0, 1.38]);
export const introduce = conversation('introduce', [
  [learner, lines.askName], [oleh, lines.nameOleh],
  [learner, clip('', 'Ду́же приє́мно! Мене́ зва́ти Ма́рта.', 'Nice to meet you! My name is Ма́рта.')],
], [0, 1.47, 3.45]);
export const shop = conversation('bookshop', [[visitor, words.hello], [bookseller, words.hello]], [0, 1.3]);
export const family = conversation('family', [
  [daughter, lines.askMom], [son, lines.yesMom], [daughter, clip('', 'А та́то?', 'What about Dad?')], [son, lines.dadThere],
], [0, 0.95, 2.52, 3.5]);
export const meeting = conversation('meet', [
  [marta, words.hello], [oleh, words.hello], [marta, askBack], [oleh, lines.nameOleh], [marta, lines.pleased],
], [0, 1.2, 2.35, 5.21, 6.81]);
export const read = conversation('read', [
  [daughter, clip('', 'Та́то тут?', 'Is Dad here?')], [son, clip('', 'Так, та́то тут.', 'Yes, Dad is here.')],
  [daughter, clip('', 'А ма́ма?', 'What about Mom?')], [son, lines.momThere],
], [0, 1.25, 2.77, 3.69]);
export const phone = conversation('phone', [
  [daughter, read.lines[0].line], [learner, read.lines[1].line], [daughter, lines.askMom], [learner, lines.yesMom],
]);
export const yours = conversation('your-turn', [
  [oleh, words.hello], [learner, words.hello], [oleh, lines.askName],
  [learner, { ...askBack, en: "My name is Ма́рта. And what's yours?" }], [oleh, lines.nameOleh], [learner, lines.pleased],
], [0, 1.69, 3.39, 5.26, 8.67, 10.83]);

const examples: Record<string, Clip> = {
  А: words.mom, М: words.mom, Т: words.dad, О: words.dad, У: words.here, К: words.yes,
};
const sounds: Record<string, Clip> = { А: words.a, О: words.o, У: words.u };
const explore: Record<string, Clip> = {
  Б: clip('bank', 'банк', 'bank'),
  В: clip('voda', 'вода́', 'water'),
  Г: clip('hotel', 'готе́ль', 'hotel'),
  Ґ: clip('gudzyk', 'ґу́дзик', 'button'),
  Д: clip('de', 'де', 'where'),
  Е: clip('ekzamen', 'екза́мен', 'exam'),
  Є: clip('yevro-word', 'є́вро', 'euro'),
  Ж: clip('zhurnal', 'журна́л', 'magazine'),
  З: clip('zebra', 'зе́бра', 'zebra'),
  І: clip('ivan', 'Іва́н', 'Ivan'),
  Ї: clip('kyiv', 'Ки́їв', 'Kyiv'),
  Й: clip('muzei', 'музе́й', 'museum'),
  Л: clip('lymon', 'лимо́н', 'lemon'),
  Н: clip('ni', 'ні', 'no'),
  Р: clip('restoran', 'рестора́н', 'restaurant'),
  С: clip('sup-anna', 'суп', 'soup'),
  Ф: clip('futbol', 'футбо́л', 'football'),
  Х: clip('khto', 'хто', 'who'),
  Ц: clip('tsentr', 'центр', 'centre'),
  Ч: clip('chai', 'чай', 'tea'),
  Ш: clip('shkola', 'шко́ла', 'school'),
  Щ: clip('borshch', 'борщ', 'borshch'),
  Ю: clip('menyu', 'меню́', 'menu'),
  Я: clip('ya', 'я', 'I'),
  И: clip('syn', 'син', 'son'), П: words.hi, Ь: words.day,
};
export const letters: Letter[] = alphabetRows.map(([upper, lower, , video]) => ({
  upper, lower, video, today: upper in examples, word: examples[upper] ?? explore[upper], sound: sounds[upper],
}));
const conversations = [wave, mates, shop, family, meeting, read, yours, introduce, phone];
const people = [marta, oleh, narrator, friend, bookseller, visitor, daughter, son];
export const vocabulary = [...Object.values(words), ...Object.values(explore), ...people.map(p => p.label)];
const all = [...vocabulary, ...Object.values(commands), ...Object.values(lines), olehPleased, martaAsk.line, martaName.line,
  ...ownNames.map(item => item.line), ...conversations.flatMap(group => [group.take, ...group.lines.map(item => item.line)])];
const otherLessons: Record<string, string> = { mak: '02', tam: '03', yak: '04', dobryi: '04', druh: '04', duzhe: '05', mene: '08', zvaty: '08', a: '08', vy: '10' };
export const paths = Object.fromEntries(all.filter(clip => clip.id).map(({ id }) => [id, `/audio/a1/lesson-${otherLessons[id] ?? '01'}/${id}.mp3`]));

// In an incomplete trial only, an existing reading of the exact phrase is still useful.
// Never assemble a missing conversation from turns.
export const readings = Object.fromEntries(all.flatMap(({ id, uk }) => {
  const match = [...Object.values(words), ...Object.values(lines)].find(clip => clip.uk === uk && clip.id !== id);
  return match?.id ? [[id, match.id]] : [];
}));
