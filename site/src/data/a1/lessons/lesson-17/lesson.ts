import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { contact, couple, cover, desk, ear, faces, host, notes, pair, pins, ten, visitor, work } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (s: string) => s.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const number = (uk: string, en: string) => ohoiko(uk, en, 'ph-numbers');
const job = (uk: string, en: string) => ohoiko(uk, en, 'ph-work');
const school = (uk: string, en: string) => ohoiko(uk, en, 'ph-education');
const shtooka = (uk: string, en: string, voice = 'halia', file = bare(uk)) =>
  ({ uk, en, voice, source: commons + 'Uk-' + file + '.ogg' });
const libre = (uk: string, en: string) => ({ uk, en, voice: 'tohaomg', source: commons + 'LL-Q8798_(ukr)-Tohaomg-' + bare(uk) + '.wav' });
const google = (name: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });
const leda = google('Leda');
const zephyr = google('Zephyr');
const puck = google('Puck');

const shared = {
  'mene-zvaty': first['mene-zvaty'], pryvit: first.pryvit, 'yak-vas-zvaty': first['yak-vas-zvaty'], 'duzhe-pryiemno': first['duzhe-pryiemno'],
  tak: first.tak, sim: first.sim, try: first.try, vona: { ...first.vona, en: 'it (she for a person)' }, de: first.de, tut: first.tut,
};
export const recordings = {
  ...shared,
  nina: shtooka('Ні́на', 'Nina', 'zhenia'),
  'dobroho-ranku': ohoiko('До́брого ра́нку!', 'Good morning!'),
  'dobryi-vechir': ohoiko('До́брий ве́чір!', 'Good evening!'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!'),
  buvai: shtooka('Бува́й!', 'Bye! (to one friend)', 'svitlana', 'бувай'),
  guest: leda('До́брий ве́чір! Я теж Ні́на. Ні́на Ме́льник.', 'Good evening! I’m Nina too. Nina Melnyk.'),
  repeat: ohoiko('Повторі́ть, будь ла́ска.', 'Could you say that again, please?', 'episode11'),
  'moie-prizvyshche': zephyr('Моє́ прі́звище — Ковале́нко.', 'My surname is Kovalenko.'),
  'yak-tebe-zvaty': shtooka('Як тебе́ зва́ти?', 'What is your name?', 'zhenia', 'Як_тебе_звати%3F'),
  'yoho-andrii': zephyr('Його́ зва́ти Андрі́й.', 'His name is Andrii.'),
  'yii-olena': zephyr('Її́ зва́ти Оле́на.', 'Her name is Olena.'),
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!'),
  normalno: shtooka('норма́льно', 'fine'),
  tezh: shtooka('теж', 'too'),
  ranok: ohoiko('ра́нок', 'morning'),
  vechir: ohoiko('ве́чір', 'evening'),
  ty: ohoiko('ти', 'you (one person, informal)'),
  vy: ohoiko('ви', 'you (polite or plural)'),
  prizvyshche: shtooka('прі́звище', 'surname'),
  pryiemno: shtooka('приє́мно', 'pleasant'),
  zvidky: ohoiko('зві́дки', 'where from'),
  'zvidky-vy': ohoiko('Зві́дки ви?', 'Where are you from?', 'episode47'),
  kraina: shtooka('краї́на', 'country'),
  misto: ohoiko('мі́сто', 'city', 'ph-places'),
  nazyvatysia: shtooka('назива́тися', 'to be called'),
  kanada: libre('Кана́да', 'Canada'),
  polshcha: libre('По́льща', 'Poland'),
  nimechchyna: ohoiko('Німе́ччина', 'Germany', 'episode77'),
  ameryka: ohoiko('Аме́рика', 'America', 'episode5'),
  'z-kanady': ohoiko('Я з Кана́ди.', 'I’m from Canada.', 'episode4'),
  'z-polshchi': leda('Я з По́льщі.', 'I’m from Poland.'),
  'z-nimechchyny': leda('Я з Німе́ччини.', 'I’m from Germany.'),
  'z-ameryky': leda('Я з Аме́рики.', 'I’m from America.'),
  'tse-lviv': leda('Це Львів. Андрі́й зі Льво́ва.', 'This is Lviv. Andrii is from Lviv.'),
  'city-name': leda('Як назива́ється мі́сто?', 'What’s the city called?'),
  kyiv: ohoiko('Ки́їв', 'Kyiv', 'episode5'),
  iz: shtooka('із', 'from'),
  zi: shtooka('зі', 'from'),
  mova: shtooka('мо́ва', 'language'),
  ridnyi: shtooka('рі́дний', 'native'),
  ukrainskyi: shtooka('украї́нський', 'Ukrainian (describes a thing)'),
  anhliiskyi: shtooka('англі́йський', 'English (describes a thing)'),
  ukrainska: ohoiko('украї́нська', 'Ukrainian (language)', 'episode21'),
  anhliiska: school('англі́йська', 'English (language)'),
  ukrainets: libre('украї́нець', 'Ukrainian (man)'),
  ukrainka: ohoiko('украї́нка', 'Ukrainian (woman)', 'episode4'),
  vyvchaty: shtooka('вивча́ти', 'to learn'),
  'nina-caption': zephyr('Я з Кана́ди. Моя́ рі́дна мо́ва — англі́йська.', 'I’m from Canada. My native language is English.'),
  'yaka-mova': leda('Яка́ це мо́ва?', 'What language is this?'),
  'and-ukrainian': leda('А украї́нська?', 'What about Ukrainian?'),
  trokhy: shtooka('Тро́хи.', 'A little.', 'halia', 'трохи'),
  which: ohoiko('Яки́й? Яка́? Яке́? Які́?', 'which, what kind of'),
  nomer: shtooka('но́мер', 'number'),
  mobilnyi: shtooka('мобі́льний', 'mobile'),
  phone: leda('А но́мер телефо́ну?', 'And the phone number?'),
  skilky: ohoiko('Скі́льки?', 'How many?'),
  nul: number('нуль', 'zero'),
  odyn: number('оди́н', 'one'),
  dva: number('два', 'two'),
  chotyry: number('чоти́ри', 'four'),
  piat: number("п'ять", 'five'),
  shist: number('шість', 'six'),
  visim: number('ві́сім', 'eight'),
  deviat: number("де́в'ять", 'nine'),
  desiat: number('де́сять', 'ten'),
  vchytel: job('вчи́тель', 'teacher'),
  likar: job('лі́кар', 'doctor'),
  student: job('студе́нт', 'student'),
  inzhener: job('інжене́р', 'engineer'),
  prohramist: job('програмі́ст', 'programmer'),
  vodii: job('воді́й', 'driver'),
  'vchytel-pair': job('вчи́тель · вчи́телька', 'teacher'),
  'likar-pair': job('лі́кар · лі́карка', 'doctor'),
  'student-pair': job('студе́нт · студе́нтка', 'student'),
  'inzhener-pair': job('інжене́р · інжене́рка', 'engineer'),
  'prohramist-pair': job('програмі́ст · програмі́стка', 'programmer'),
  uchytelka: shtooka('учи́телька', 'teacher'),
  robota: job('робо́та', 'work'),
  koleha: shtooka('коле́га', 'colleague'),
  universytet: school('університе́т', 'university'),
  mii: ohoiko('мій', 'my'),
  chy: shtooka('чи', 'starts a yes or no question'),
  zoshyt: school('зо́шит', 'notebook'),
  ruchka: school('ру́чка', 'pen'),
  olivets: school('оліве́ць', 'pencil'),
  slovnyk: school('словни́к', 'dictionary'),
  foto: { uk: 'фо́то', en: 'photo', voice: 'andriana', source: commons + 'LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-фото-.wav' },
  vin: ohoiko('він', 'it (he for a person)'),
  vono: ohoiko('воно́', 'it'),
  abo: shtooka('або́', 'or'),
  vybachte: ohoiko('Ви́бачте!', 'Excuse me!'),
  vybachyty: shtooka('ви́бачити', 'to excuse'),
  rozumity: ohoiko('розумі́ти', 'to understand'),
  mozhna: shtooka('мо́жна', 'may I'),
  zapytaty: shtooka('запита́ти', 'to ask a question'),
  skazaty: shtooka('сказа́ти', 'to say'),
  chytaty: shtooka('чита́ти', 'to read'),
  slukhaty: shtooka('слу́хати', 'to listen'),
  treba: shtooka('тре́ба', 'it’s necessary'),
  znaty: ohoiko('зна́ти', 'to know'),
  kazaty: ohoiko('каза́ти', 'to say'),
  'ya-ne-znaiu': ohoiko('Я не зна́ю.', 'I don’t know.'),
  unsure: ohoiko('Я не розумі́ю.', 'I don’t understand.', 'ph-language'),
  ready: leda('Кажі́ть, я слу́хаю.', 'You can go ahead. I’m listening.'),
  say: zephyr('Як це сказа́ти украї́нською?', 'How do you say this in Ukrainian?'),
  commands: leda('Чита́йте! Слу́хайте!', 'Read! Listen!'),
  hear: leda('Тре́ба слу́хати.', 'We need to listen.'),
  host: zephyr('До́брий ве́чір! Я Ні́на. Як вас зва́ти?', 'Good evening! I’m Nina. What is your name?'),
  again: zephyr('Ви́бачте, повторі́ть, будь ла́ска.', 'Sorry, could you say that again, please?'),
  full: leda('Мене́ зва́ти Ні́на. Моє́ прі́звище — Ме́льник.', 'My name is Nina. My surname is Melnyk.'),
  'nice-zvidky': zephyr('Ду́же приє́мно! А зві́дки ви?', 'Nice to meet you! And where are you from?'),
  'host-kanada': zephyr('Я з Кана́ди.', 'I’m from Canada.'),
  'host-kyiv': zephyr('Я з Кана́ди. Я живу́ в Ки́єві.', 'I’m from Canada. I live in Kyiv.'),
  'native-ukrainian': leda('Моя́ рі́дна мо́ва — украї́нська.', 'My native language is Ukrainian.'),
  'trokhy-vyvchaiu': zephyr('Тро́хи. Я вивча́ю украї́нську мо́ву.', 'A little. I’m learning Ukrainian.'),
  'host-tak': zephyr('Так.', 'Yes.'),
  'host-pryvit': zephyr('Приві́т! Як спра́ви?', 'Hi! How are you?'),
  'tezh-z-kanady': leda('Я теж із Кана́ди.', 'I’m from Canada too.'),
  'ya-ukrainets': puck('Я украї́нець.', 'I’m Ukrainian. (man)'),
  'ya-ukrainka': zephyr('Я украї́нка.', 'I’m Ukrainian. (woman)'),
  'studentka-a-vy': leda('Я студе́нтка. А ви?', 'I’m a student. And you?'),
  'vchytelka-koleha': zephyr('Я вчи́телька. Це мій коле́га.', 'I’m a teacher. This is my colleague.'),
  'yakyi-nomer': leda('Яки́й но́мер телефо́ну?', 'What’s the phone number?'),
  'mii-nomer': zephyr('Мій но́мер — сім, нуль, два, оди́н.', 'My number is seven, zero, two, one.'),
  'chy-zoshyt': leda('Чи це зо́шит?', 'Is this a notebook?'),
  'zoshyt-abo': leda('Зо́шит або́ словни́к, будь ла́ска.', 'A notebook or a dictionary, please.'),
  'de-foto': zephyr('Де фо́то?', 'Where’s the photo?'),
  'vono-tut': leda('Воно́ тут.', 'It’s here.'),
  'de-ruchka': zephyr('Де ру́чка?', 'Where’s the pen?'),
  'vona-tut': leda('Вона́ тут.', 'It’s here.'),
  'de-zoshyt': zephyr('Де зо́шит?', 'Where’s the notebook?'),
  'vin-tut': leda('Він тут.', 'It’s here.'),
  'olivets-leda': leda('оліве́ць', 'pencil'),
  'vybachte-ne-rozumiiu': zephyr('Ви́бачте, я не розумі́ю.', 'Excuse me, I don’t understand.'),
  ask: zephyr('Мо́жна запита́ти?', 'May I ask a question?'),
  read: leda('Тре́ба чита́ти.', 'We need to read.'),
  'normalno-diakuiu': leda('Норма́льно, дя́кую!', 'Fine, thank you!'),
  'tse-nina': zephyr('Це Ні́на. Вона́ студе́нтка.', 'This is Nina. She’s a student.'),
  'ya-studentka': leda('Я студе́нтка.', 'I’m a student.'),
  'ya-tezh': leda('Я теж!', 'Me too!'),
  'vy-zvidky': zephyr('Ви зві́дки?', 'Where are you from?'),
  'ya-tezh-nina': leda('Я теж Ні́на.', 'I’m Nina too.'),
  'prizvyshche-melnyk': leda('Моє́ прі́звище — Ме́льник.', 'My surname is Melnyk.'),
  'z-polshchi-a-vy': leda('Я з По́льщі. А ви?', 'I’m from Poland. And you?'),
  'nomer-5804': leda("П'ять, ві́сім, нуль, чоти́ри.", 'Five, eight, zero, four.'),
  'host-full': zephyr('Мене́ зва́ти Ні́на. Моє́ прі́звище — Ковале́нко.', 'My name is Nina. My surname is Kovalenko.'),
  'z-kanady-a-vy': zephyr('Я з Кана́ди. А ви?', 'I’m from Canada. And you?'),
  'native-english': zephyr('Моя́ рі́дна мо́ва — англі́йська.', 'My native language is English.'),
  'vchytelka-a-vy': zephyr('Я вчи́телька. А ви?', 'I’m a teacher. And you?'),
  'nomer-7021': zephyr('Сім, нуль, два, оди́н.', 'Seven, zero, two, one.'),
  'nomer-5806': zephyr("П'ять, ві́сім, нуль, шість?", 'Five, eight, zero, six?'),
  'mii-nomer-5804': leda("Мій но́мер — п'ять, ві́сім, нуль, чоти́ри.", 'My number is five, eight, zero, four.'),
  'ya-vchytelka': zephyr('Я вчи́телька.', 'I’m a teacher.'),
  'from-kanada': leda('з Кана́ди', 'from Canada'),
  'from-polshcha': leda('з По́льщі', 'from Poland'),
  'from-nimechchyna': leda('з Німе́ччини', 'from Germany'),
  'from-ameryka': leda('з Аме́рики', 'from America'),
};
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({
  text: uk(key), url: `/audio/a1/lesson-${key in shared ? '01' : '17'}/${key}.mp3`,
});
const cards = (...items: Key[]) => items.map(k => ({ ...sound(k), en: recordings[k].en }));
const urls = (items: Key[]) => Object.fromEntries(items.map(k => [uk(k), sound(k).url]));

type Choice = [Key, string];
function question(question: string, right: Choice, ...others: Choice[]) {
  const choices = [right, ...others];
  return {
    question, sounds: [sound(right[0])],
    options: choices.map(([key], i) => ({ text: uk(key), correct: i === 0 })),
    optionWhy: choices.map(([, why]) => why),
  };
}
const greetings = [
  question('It’s eight in the morning. A new student comes in.',
    ['dobroho-ranku', 'At eight in the morning you’re on the early shift.'], ['dobryi-vechir', 'That greeting belongs to the evening.'], ['buvai', 'That’s a farewell to one friend.']),
  question('A friend arrives for class. You want to give her a casual “hi”.',
    ['pryvit', 'That’s a greeting between friends.'], ['buvai', 'She’s just arrived, so it’s too soon for “bye”.'], ['do-pobachennia', 'You’d say this on your way out.']),
  question('At seven this evening you meet an adult visitor for the first time.',
    ['dobryi-vechir', 'It’s a polite greeting for the evening.'], ['dobroho-ranku', 'That’s for the morning.'], ['pryvit', 'You haven’t met before. A polite greeting fits the desk better.']),
  question('The visitor leaves. You’re still speaking politely.',
    ['do-pobachennia', 'This farewell works with someone you’ve just met.'], ['buvai', 'That’s for one person you address informally.'], ['dobryi-vechir', 'That would welcome the visitor in.']),
];
const mixed: Key[] = ['again', 'host', 'full', 'guest'];

const match = (rows: [Key, string, string][]) => ({
  pairs: rows.map(([key, right, why]) => ({ left: uk(key), right, why })),
  sounds: urls(rows.map(([key]) => key)),
});
function sort(groups: Record<string, [Key | 'кни́жка', string][]>) {
  return {
    groups: Object.fromEntries(Object.entries(groups).map(([name, items]) =>
      [name, items.map(([key, why]) => ({ text: key === 'кни́жка' ? key : uk(key), why }))])),
    sounds: urls(Object.values(groups).flat().map(([key]) => key).filter(key => key !== 'кни́жка')),
  };
}
const places = match([
  ['kanada', 'з Кана́ди', 'The last а of Кана́да changes to и.'],
  ['polshcha', 'з По́льщі', 'After щ the ending here is і.'],
  ['nimechchyna', 'з Німе́ччини', 'Both forms keep the double ч. The last а changes to и.'],
  ['ameryka', 'з Аме́рики', 'Only the last а changes. It becomes и.'],
]);
const placesWhole = urls(['from-kanada', 'from-polshcha', 'from-nimechchyna', 'from-ameryka']);
const fields = sort({
  Country: [['kanada', 'Canada goes on the map.'], ['polshcha', 'Poland answers the question about a country.']],
  Nationality: [['ukrainets', 'A man can use this word to say he’s Ukrainian.'], ['ukrainka', 'A woman can use this word to say she’s Ukrainian.']],
  Language: [['ukrainska', 'This is the name of the language in the second note.'], ['anhliiska', 'This is English, the language of the first note.']],
  'Work or study': [['vchytel', 'A teacher gives lessons.'], ['student', 'A student takes classes.']],
});
const digits: Key[] = ['nul', 'odyn', 'dva', 'try', 'chotyry', 'piat', 'shist', 'sim', 'visim', 'deviat', 'desiat'];
const dictation = [7, 0, 2, 1, 4, 8, 3, 5, 9, 6, 10].map((n, i) => ({
  prompt: `Number ${i + 1} of 11`, answers: [bare(uk(digits[n]))], sound: sound(digits[n]),
}));
const slips = [
  question('A. The slip reads 7021.',
    ['tak', 'All four places match the screen.'], ['odyn', 'One is already in the last place.'], ['dva', 'Two is already in the third place.']),
  question('B. The slip reads 7081.',
    ['dva', 'The third digit should be two in place of eight.'], ['tak', 'The third digit differs.'], ['visim', 'Eight is the mistake on the slip.']),
  question('C. The slip reads 4021.',
    ['sim', 'The first digit should be seven in place of four.'], ['tak', 'Only the last three digits match.'], ['chotyry', 'Four is the digit to cross out.']),
  question('D. The slip reads 7021.',
    ['tak', 'Seven, zero, two, one. The order is right too.'], ['nul', 'Zero already comes second.'], ['sim', 'Seven is already at the start.']),
];
const objects = sort({
  він: [['zoshyt', 'The phrase is мій зо́шит.'], ['slovnyk', 'It’s мій словни́к, like мій зо́шит.'], ['olivets', 'You say мій оліве́ць, so it goes with він.']],
  вона́: [['ruchka', 'It’s моя́ ру́чка.'], ['кни́жка', 'The red book is моя́ кни́жка.']],
  воно́: [['foto', 'The reply about the photo begins with воно́.'], ['misto', 'The city is моє́ мі́сто.'], ['prizvyshche', 'The visitor said моє́ прі́звище.']],
});
const requests = [
  question('You missed the surname. You want the visitor to say it again.',
    ['repeat', 'You’ve asked the other person to repeat it.'], ['ask', 'This asks permission to put a question.'], ['ya-ne-znaiu', 'That says you don’t know. It leaves the visitor guessing what you need.']),
  question('You have a question of your own. How do you ask permission?',
    ['ask', 'Мо́жна asks whether you may do something.'], ['ready', 'That invites the other person to speak.'], ['repeat', 'You don’t need the previous words again.']),
  question('You see **Чита́йте!** Your partner wants to know what to do.',
    ['read', 'The two words чита́йте and чита́ти point to reading.'], ['hear', 'That would suit the ear symbol.'], ['ready', 'That gives the other person the floor.']),
  question('The teacher says **Слу́хайте!** A late arrival asks what the class needs to do.',
    ['hear', 'The instruction and the reply both refer to listening.'], ['read', 'That would mean it was time to read.'], ['unsure', 'That tells someone you don’t understand, but you caught the instruction.']),
];
const jobs = match([
  ['vchytel', 'gives lessons at a school', 'A teacher plans the lesson and teaches the class.'],
  ['likar', 'examines patients', 'A doctor sees people who are ill.'],
  ['student', 'takes a course at university', 'This card describes the person studying.'],
  ['inzhener', 'designs bridges', 'The bridge designer on this card is an engineer.'],
  ['prohramist', 'writes computer programs', 'This person writes code for a living.'],
  ['vodii', 'drives a city bus', 'The person at the wheel is the driver.'],
]);
function gap(key: Key, answer: string, why: string, other: string, whyNot: string): FillInQuestionProps {
  return {
    mode: 'form-choice', sentence: uk(key).replace(answer, '___'), answer, options: [answer, other],
    optionWhy: [why, whyNot], sound: sound(key),
  };
}
const introductions = [
  gap('yak-vas-zvaty', 'вас', 'You’re asking a stranger politely.', 'тебе́', 'You haven’t agreed to be informal.'),
  gap('yak-tebe-zvaty', 'тебе́', 'You’ve agreed to use ти with each other.', 'вас', 'That would keep the polite distance you’ve just agreed to drop.'),
  gap('yoho-andrii', 'Його́', 'You’re giving the man’s name.', 'Її́', 'That would introduce the woman.'),
  gap('yii-olena', 'Її́', 'You’re giving the woman’s name.', 'Його́', 'That would introduce the man.'),
];

const reads = (voice: string) => keys.filter(k => recordings[k].voice === voice)
  .map(k => `[${bare(uk(k))}](${recordings[k].source})`).join(', ');

export const lesson: Lesson = {
  number: 17,
  title: 'Review: meeting people',
  subtitle: 'At the evening class',
  description: 'Welcome a visitor to an evening class, check a name and a phone number and introduce two people in Ukrainian.',
  sounds: { ...Object.fromEntries(keys.map(k => [k, sound(k)])), four: { ...sound('chotyry'), text: 'Чоти́ри.' } },
  cover: {
    scene: cover,
    lead: 'Two badges say {nina} — Nina. One is yours.',
    text: [
      'It’s the last evening of the unit. This time you’re behind the desk, in Nina’s place. The woman in round glasses is here for her first class. Olena is waving from the doorway.',
      'Can you fill in her badge, check four digits and introduce her to Olena?',
    ],
  },
  parts: [
    { id: 'entrance', title: 'Back at the entrance', blocks: [
      { p: 'The morning shift starts with {dobroho-ranku} By the time your shift starts, the lamps are on.' },
      { scene: scene('morning-clock') },
      { p: 'Which greeting fits your picture? The Day and Night switch at the top changes the clock from seven in the morning to ten at night.' },
      { list: cards('ranok', 'dobroho-ranku', 'vechir', 'dobryi-vechir'), columns: 2 },
      { p: 'A friend passing the desk gets a quick {pryvit} On the way out, {buvai} is for one person you know well. {do-pobachennia} works with a stranger or a friend.' },
      { exercise: { kind: 'quiz', name: 'Coming or going?', instruction: 'Choose a greeting or a farewell for each person.', questions: greetings } },
      { heading: 'The line the printer left blank' },
      { p: 'Your badge says **Ні́на Ковале́нко** (Nina Kovalenko). The list has one other surname, **Ме́льник** (Melnyk). The door swings shut as the visitor says hers. How does the host ask to hear it again?' },
      { scene: faces },
    ] },
    { id: 'main-text', title: 'What did the door drown out?', blocks: [
      { table: [
        ['Host', '{host}', recordings.host.en],
        ['Visitor', '{guest}', recordings.guest.en],
        ['Host', '{again}', recordings.again.en],
        ['Visitor', '{full}', recordings.full.en],
        ['Host', '{nice-zvidky}', 'Nice to meet you! And where are you from?'],
        ['Visitor', '{z-polshchi-a-vy}', 'I’m from Poland. And you?'],
        ['Host', '{host-kanada}', 'I’m from Canada.'],
      ] },
    ] },
    { id: 'badge', title: 'A badge for the visitor', blocks: [
      { p: 'The host caught {tezh}, “too”. She knows they’re both called Nina. It’s the {prizvyshche}, the surname, she missed.' },
      { p: 'How much of the request can you say with the conversation out of sight? Here’s a shorter version. {repeat}' },
      { exercise: {
        kind: 'order', name: 'At the desk', instruction: 'Start with the host. Put the first four turns in order. Say the request yourself before you tap it.',
        items: mixed.map(uk), correct_order: [1, 3, 0, 2], sounds: urls(mixed),
        explanation: 'The host gives her name and asks a question. The visitor says “too”. After the request she gives the surname its own sentence.',
      } },
      { scene: pair },
      { p: 'The badge on the right goes to the visitor. Can you give your own name and surname from the badge on the left?' },
      { p: '{host-full} The first sentence gives your name. The second singles out the surname.' },
      { heading: 'Two pins on the map' },
      { p: 'The flag marks the {kraina} (country) you’re from. The round pin marks the {universytet} (university) where you meet. Where do the flags go?' },
      { scene: pins },
      { table: [
        ['Visitor', '{z-polshchi}', 'I’m from Poland.'],
        ['Host', '{host-kyiv}', 'I’m from Canada. I live in Kyiv.'],
      ] },
      { p: '**в Ки́єві** means “in Kyiv”. The answer to {city-name} is just {kyiv}. The host’s flag goes in Canada even though she lives in Kyiv.' },
      { exercise: { kind: 'match', name: 'A flag moves', instruction: 'Match each country on the map to the words you’d put after Я to say where you’re from.', ...places, whole: placesWhole } },
      { p: 'How would your answer change if you moved the flag? Germany gives you {z-nimechchyny} America gives you {z-ameryky} The host says {host-kanada} What if you’re from Canada too? {tezh-z-kanady} After **теж** comes {iz}. Here **з**, **із** and {zi} all mean “from”.' },
      { p: 'Andrii’s card says **зі Льво́ва** (from Lviv). {tse-lviv}' },
    ] },
    { id: 'notes', title: 'Two notes on the board', blocks: [
      { pictures: notes },
      { p: 'The visitor points to a note. {yaka-mova} Which language would you write under each note?' },
      { table: [
        ['Host', '{nina-caption}', recordings['nina-caption'].en],
        ['Visitor', '{native-ukrainian}', recordings['native-ukrainian'].en],
        ['Visitor', '{and-ukrainian}', 'What about Ukrainian?'],
        ['Host', '{trokhy-vyvchaiu}', 'A little. I’m learning Ukrainian.'],
      ] },
      { p: 'The answers are {anhliiska} and {ukrainska}, in that order. Could you have guessed the visitor’s native language from her flag?' },
      { p: 'Two people added a line of their own to last week’s cards. A man wrote {ya-ukrainets} A woman wrote {ya-ukrainka} Both say “I’m Ukrainian.”' },
      { heading: 'The last line on the badge' },
      { pictures: work },
      { table: [
        ['Visitor', '{studentka-a-vy}', 'I’m a student. And you?'],
        ['Host', '{vchytelka-koleha}', 'I’m a teacher. This is my colleague.'],
      ] },
      { p: 'The host points to Andrii. She teaches by day and comes here to learn in the evening. Which title did she put on her badge?' },
      { exercise: { kind: 'sort', name: 'Loose labels', instruction: 'Put each label in the right column of the class list. The language column is for the names of languages.', ...fields } },
      { p: 'The badges now read **Ні́на Ковале́нко · вчи́телька** and **Ні́на Ме́льник · студе́нтка**.' },
    ] },
    { id: 'contact', title: 'Four digits on a slip', blocks: [
      { pictures: [ten, contact('••••')] },
      { p: 'The tray is full of blank badges. {skilky} Two rows of five make {desiat}. On the phone, {mobilnyi} means “mobile”. Only the last four digits go on the slip. They’re made up.' },
      { p: 'The visitor asks {yakyi-nomer} — “What’s the phone number?” A shorter question works too. {phone}' },
      { exercise: {
        kind: 'type', name: 'The host’s four digits and seven more',
        instruction: 'Listen and spell each number in Ukrainian. Jot down the first four as digits. Use the apostrophe key for five and nine.',
        items: dictation, rows: ['авдеи', 'ілмно', 'прсту', "чшья'"].map(row => [...row]),
      } },
      { pictures: [contact('7021')] },
      { p: '{mii-nomer} The host’s number ends in 7021. The zero holds the second place, even when you say the digits quickly.' },
      { exercise: {
        kind: 'quiz', name: 'What belongs on the slip?',
        instruction: 'Check each slip against 7021. Choose так for an exact match. For a mistake choose the digit that should go there.', questions: slips,
      } },
      { heading: 'A line for your notebook' },
      { p: 'In italics the four words run like this.' },
      { p: '*сім, нуль, два, один*' },
      { p: 'Can you write all four words in joined handwriting from memory? A partner can read them back or you can check against the model.' },
    ] },
    { id: 'help', title: 'The things on the desk', blocks: [
      { scene: scene('ram-and-schoolbooks') },
      { p: 'The visitor left a book beside the ram with the tulips. Somebody’s moved it to the desk.' },
      { pictures: [desk] },
      { table: [
        ['Visitor', '{chy-zoshyt}', 'Is this a notebook?'],
        ['Host', '{host-tak}', 'Yes.'],
        ['Visitor', '{zoshyt-abo}', 'A notebook or a dictionary, please.'],
        ['Host', '{de-foto}', 'Where’s the photo?'],
        ['Visitor', '{vono-tut}', 'It’s here.'],
      ] },
      { p: 'The visitor lifts the notebook and hands back the photo. Either of two things would do. Which two?' },
      { p: 'What if she’d found a pen instead? {de-ruchka} — {vona-tut} With the notebook it’s {de-zoshyt} — {vin-tut} What changes each time?' },
      { exercise: { kind: 'sort', name: 'It’s here', instruction: 'Sort each word by the one you’d use to refer to it again. The words for “my” can help.', ...objects } },
      { p: '**Зо́шит або́ словни́к** means either would do. The visitor takes the notebook and opens her book.' },
      { heading: 'When you lose your place' },
      { p: 'The host has a question for the visitor. She points at the pencil.' },
      { table: [
        ['Host', '{vybachte-ne-rozumiiu} {ask}', 'Excuse me, I don’t understand. May I ask a question?'],
        ['Visitor', '{ready}', recordings.ready.en],
        ['Host', '{say}', recordings.say.en],
        ['Visitor', '{olivets-leda}', 'Pencil.'],
      ] },
      { p: 'With {unsure} the host tells the visitor she doesn’t understand. With {ya-ne-znaiu} she’d be saying she doesn’t know the answer.' },
      { pictures: [ear] },
      { p: 'The teacher gives two instructions. {commands} The ear marks the second.' },
      { exercise: { kind: 'quiz', name: 'A question from the next seat', instruction: 'Choose the reply that gets the help you need or tells your neighbour what to do.', questions: requests } },
    ] },
    { id: 'words', title: 'Words for the evening', blocks: [
      { heading: 'At the entrance' },
      { list: cards('ranok', 'vechir', 'dobroho-ranku', 'dobryi-vechir', 'pryvit', 'buvai', 'do-pobachennia', 'ty', 'vy', 'prizvyshche', 'tezh', 'pryiemno', 'duzhe-pryiemno', 'normalno', 'yak-spravy', 'diakuiu') },
      { list: cards('mene-zvaty') },
      { heading: 'On the map' },
      { p: 'In {z-kanady} the word **з** means “from”.' },
      { list: cards('iz', 'zi', 'kraina', 'misto', 'zvidky', 'nazyvatysia', 'kanada', 'polshcha', 'nimechchyna', 'ameryka', 'universytet') },
      { heading: 'On the notes' },
      { list: cards('mova', 'ridnyi', 'ukrainskyi', 'anhliiskyi', 'ukrainska', 'anhliiska', 'ukrainets', 'ukrainka', 'vyvchaty', 'trokhy') },
      { list: cards('which') },
      { heading: 'At the phone' },
      { list: cards('mobilnyi', 'nomer', 'skilky', ...digits) },
      { heading: 'On the desk' },
      { list: cards('chy', 'abo', 'zoshyt', 'ruchka', 'olivets', 'slovnyk', 'foto', 'vin', 'vona', 'vono', 'de', 'tut', 'mii'), columns: 2 },
      { p: 'Both **кни́жка** and **кни́га** mean “book”.' },
      { heading: 'When you need help' },
      { list: cards('vybachyty', 'rozumity', 'mozhna', 'zapytaty', 'skazaty', 'chytaty', 'slukhaty', 'treba', 'znaty', 'kazaty'), columns: 2 },
      { p: 'The host opens with {vybachte} — “Excuse me!” You heard it in {again}' },
      { list: cards('repeat', 'unsure', 'ya-ne-znaiu') },
      { table: [
        ['{read}', recordings.read.en],
        ['{hear}', recordings.hear.en],
      ] },
      { heading: 'The old work cards' },
      { p: 'Can you match the six titles to what each person does before you check the cards below?' },
      { exercise: { kind: 'match', name: 'Who does what?', instruction: 'Tap a title to hear it. Match it to the work or study described on the card.', ...jobs } },
      { p: 'In each pair the second title is the one a woman can use for herself. Another pair for “teacher” is **учи́тель** and **учи́телька**, in the same order.' },
      { list: cards('vchytel-pair', 'uchytelka', 'likar-pair', 'student-pair', 'inzhener-pair', 'prohramist-pair', 'vodii', 'robota', 'koleha') },
    ] },
    { id: 'door', title: 'Olena waves you in', blocks: [
      { scene: scene('meeting-at-the-fence') },
      { p: 'You recognise the wave from the picture by the fence. At the classroom door it’s your friend Olena. How would you greet her now?' },
      { table: [
        ['Host', '{host-pryvit}', 'Hi! How are you?'],
        ['Olena', '{normalno-diakuiu}', 'Fine, thank you!'],
        ['Host', '{tse-nina}', 'This is Nina. She’s a student.'],
      ] },
      { p: 'Olena and the visitor have something in common. The visitor says {ya-studentka} Olena can answer {ya-tezh} — “Me too!”' },
      { pictures: [couple] },
      { p: 'In the photo, Olena wears red and Andrii wears green. Now you do the talking.' },
      { table: [
        ['1', 'You ask an adult stranger at the desk for a name.'],
        ['2', 'You ask one person in the coffee queue. You’ve agreed to use ти.'],
        ['3', 'You tell the visitor the man’s name.'],
        ['4', 'You tell the visitor the woman’s name.'],
      ] },
      { exercise: { kind: 'fill-in', name: 'From the desk to the photo', instruction: 'Follow situations 1 to 4 in order. Choose in print first, then play the complete line to check.', items: introductions } },
      { list: cards('yak-vas-zvaty', 'yak-tebe-zvaty', 'yoho-andrii', 'yii-olena') },
      { p: 'The question for a stranger has **вас**. After you agree to use **ти**, the same question takes **тебе́**. In the last two lines you’re telling someone else the names.' },
    ] },
    { id: 'meeting', title: 'Your turn at the desk', blocks: [
      { p: 'You’ll need two blank badges, a slip of paper and something to cover the replies. The conversation above stays out of sight.' },
      { heading: 'First round · you’re the host' },
      { pictures: [host] },
      { p: '**Ні́на Ковале́нко** · **Кана́да** · **англі́йська** · **вчи́телька** · 7021' },
      { p: 'Can you greet the visitor, give your name and ask for hers? The door cuts off her surname. You’ll need to ask again before you write her badge.' },
      { p: 'Where are you each from? Either order works, {zvidky-vy} or {vy-zvidky} When you give your native language, she’ll give hers. She’ll tell you her role and ask for yours. How about the last four digits? {phone}' },
      { p: 'In pairs, each person sees only their own card. On your own, a sheet of paper hides the replies below. After each turn you can slide it down one row.' },
      { heading: 'The visitor’s side · one reply at a time' },
      { table: [
        ['At the door', '{ya-tezh-nina} …'],
        ['After your request', '{prizvyshche-melnyk}'],
        ['Place', '{z-polshchi-a-vy}'],
        ['Language', '{native-ukrainian}'],
        ['Role', '{studentka-a-vy}'],
        ['Last four digits', '{nomer-5804}'],
      ] },
      { p: 'Your pencil slipped. The number on the slip ends in 5806. What will the visitor say when you read it back? Once the number is right, you can thank her and introduce her to Olena.' },
      { heading: 'Second round · you’re the visitor' },
      { pictures: [visitor] },
      { p: '**Ні́на Ме́льник** · **По́льща** · **украї́нська** · **студе́нтка** · 5804' },
      { p: 'Now you’re the student. Can you ask the host her name and where she’s from, give all five details and catch the mistake when she reads back your number?' },
      { heading: 'The host’s side · one reply at a time' },
      { p: 'On your own, the host’s replies stay covered until you need each one.' },
      { table: [
        ['Name', '{host-full}'],
        ['Place', '{z-kanady-a-vy}'],
        ['Language', '{native-english}'],
        ['Role', '{vchytelka-a-vy}'],
        ['Last four digits', '{nomer-7021}'],
        ['What she reads back', '{nomer-5806}'],
      ] },
      { heading: 'What went on the slip?' },
      { p: 'A short {four} fixes the last place. Did the zero stay in the right place on both slips?' },
      { table: [
        ['Host', '**Ні́на Ковале́нко · вчи́телька**', '7021'],
        ['Visitor', '**Ні́на Ме́льник · студе́нтка**', '5804'],
      ] },
      { p: 'One last check. Which Nina said each of these? Can you say their surnames with the badges covered?' },
      { p: '{z-polshchi} {native-ukrainian} {ya-studentka} {mii-nomer-5804}' },
      { p: '{host-kyiv} {native-english} {ya-vchytelka} {mii-nomer}' },
      { p: 'The first Nina is the visitor. {prizvyshche-melnyk} The second is the host. {moie-prizvyshche}' },
      { p: 'Did you ask again for the surname? {repeat} And who did you introduce to Olena? {tse-nina} At the desk the visitor can say {do-pobachennia} Later, Olena can say {buvai} to her friend.' },
      { p: 'Olena turns the old photo over. There’s another picture on the back. Next time you’ll find out who’s in her family.' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the numbers and the words and phrases from [essential phrases](${anna}ph-essential/), [places](${anna}ph-places/), [languages](${anna}ph-language/), [numbers](${anna}ph-numbers/), [education](${anna}ph-education/) and [work](${anna}ph-work/). We also used her podcast episodes ${[1, 4, 5, 11, 21, 47, 77].map(n => `[${n}](${anna}episode${n}/)`).join(', ')}. Some recordings are trimmed. The job titles play separately and in their original pairs.`,
      `For the Shtooka Project, Halia Raptova reads ${reads('halia')}. Zhenia Muzyka reads ${reads('zhenia')}. Svitlana Churak reads ${reads('svitlana')}. The recordings are on Wikimedia Commons under [CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/).`,
      `For Lingua Libre, Tohaomg reads ${reads('tohaomg')} ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). Andriana reads ${reads('andriana')} ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)). We trimmed pauses and adjusted the volume.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the illustrations. Three follow works in the Ivan Honchar Museum in Kyiv, [a rooster by Nadiia Bilokin](https://honchar.org.ua/collections/detail/2952), [a ram vessel from Pistyn](https://honchar.org.ua/collections/detail/2977) and [a meeting by the fence by Mariian Pryimak](https://honchar.org.ua/collections/detail/2359). Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
