import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { coffee, couple, cover, fields, handwritten, ninas, pair, tiles } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const ohoiko = (uk: string, en: string, page = 'ph-essential/') => ({ uk, en, voice: 'anna', source: anna + page });
const shtooka = (voice: string) => (uk: string, en: string, file: string) => ({ uk, en, voice, source: `${commons}Uk-${file}.ogg` });
const halia = shtooka('halia'), zhenia = shtooka('zhenia'), svitlana = shtooka('svitlana');
const tohaomg = (uk: string, en: string, file: string) => ({ uk, en, voice: 'tohaomg', source: `${commons}LL-Q8798_(ukr)-Tohaomg-${file}.wav` });
const line = (name: string, uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });

const own = {
  'evening-yak-vas': line('Puck', 'До́брий ве́чір! Як вас зва́ти?', 'Good evening! What’s your name?'),
  'evening-nina': line('Zephyr', 'До́брий ве́чір! Мене́ зва́ти Ні́на.', 'Good evening! My name is Nina.'),
  'a-prizvyshche': line('Puck', 'А прі́звище?', 'And your surname?'),
  'moie-prizvyshche': line('Zephyr', 'Моє́ прі́звище — Ковале́нко.', 'My surname is Kovalenko.'),
  'nina-kovalenko': line('Puck', 'Ні́на Ковале́нко?', 'Nina Kovalenko?'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!'),
  'a-khto-tse': line('Zephyr', 'А хто це?', 'And who’s that?'),
  'yoho-andrii': line('Leda', 'Його́ зва́ти Андрі́й.', 'His name is Andrii.'),
  'mene-andrii': line('Puck', 'Мене́ зва́ти Андрі́й.', 'My name is Andrii.'),
  'yak-tebe-zvaty': zhenia('Як тебе́ зва́ти?', 'What’s your name?', 'Як_тебе_звати?'),
  ty: ohoiko('ти', 'you (one friend)'),
  vy: ohoiko('ви', 'you (politely, or more than one person)'),
  'dobroho-ranku': ohoiko('До́брого ра́нку!', 'Good morning!'),
  'dobryi-vechir': ohoiko('До́брий ве́чір!', 'Good evening!'),
  ranok: ohoiko('ра́нок', 'morning'),
  vechir: ohoiko('ве́чір', 'evening'),
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1/'),
  normalno: halia('норма́льно', 'fine, all right', 'нормально'),
  buvai: svitlana('Бува́й!', 'Bye (to one friend)', 'бувай'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!'),
  imia: svitlana('ім’я́', 'first name', 'ім’я'),
  prizvyshche: halia('прі́звище', 'surname', 'прізвище'),
  'a-shche': line('Zephyr', 'А ще?', 'And what else?'),
  'shcho-tse': line('Zephyr', 'Що це?', 'What’s this?'),
  'ya-tezh-nina': line('Leda', 'Я теж Ні́на!', 'I’m Nina too!'),
  'nina-melnyk': line('Leda', 'Ні́на Ме́льник.', 'Nina Melnyk.'),
  tezh: halia('теж', 'too', 'теж'),
  nina: zhenia('Ні́на', 'Nina', 'Ніна'),
  zhinka: halia('жі́нка', 'woman', 'жінка'),
  cholovik: ohoiko('чолові́к', 'man'),
  'tse-mii-druh': line('Leda', 'Це мій друг.', 'This is my friend.'),
  'tse-mii-znaiomyi': line('Leda', 'Це мій знайо́мий.', 'This is a man I know.'),
  'tse-moia-znaioma': line('Puck', 'Це моя́ знайо́ма.', 'This is a woman I know.'),
  'ya-radyi': line('Puck', 'Я ду́же ра́дий!', 'I’m very glad!'),
  more: tohaomg('мо́ре', 'sea', 'Жовте_море'),
  ukraina: ohoiko('Украї́на', 'Ukraine', 'express-support-to-ukrainians/'),
  'tak-diakuiu': line('Zephyr', 'Так, дя́кую!', 'Yes, thank you!'),
  'normalno-diakuiu': line('Leda', 'Норма́льно, дя́кую!', 'Fine, thank you!'),
  'dobranich': line('Leda', 'Добра́ніч!', 'Good night!'),
  'pryvit-leda': line('Leda', 'Приві́т!', 'Hi!'),
  'yak-tebe-leda': line('Leda', 'Як тебе́ зва́ти?', 'What’s your name?'),
  'duzhe-pryiemno-leda': line('Leda', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'duzhe-pryiemno-zephyr': line('Zephyr', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'yak-vas-puck': line('Puck', 'Як вас зва́ти?', 'What’s your name?'),
  'yoho-andrii-zephyr': line('Zephyr', 'Його́ зва́ти Андрі́й.', 'His name is Andrii.'),
  'pryvit-puck': line('Puck', 'Приві́т!', 'Hi!'),
  'yak-spravy-puck': line('Puck', 'Як спра́ви?', 'How are you?'),
  'buvai-puck': line('Puck', 'Бува́й!', 'Bye!'),
  'buvai-leda': line('Leda', 'Бува́й!', 'Bye!'),
};
const again = {
  metro: first.metro, restoran: first.restoran, olena: first.olena, andrii: first.andrii, pryvit: first.pryvit,
  'dobryi-den': first['dobryi-den'], 'yak-vas-zvaty': first['yak-vas-zvaty'], 'mene-zvaty': first['mene-zvaty'],
  'duzhe-pryiemno': first['duzhe-pryiemno'],
};
export const recordings = { ...again, ...own };
type Key = keyof typeof recordings;
const url = (key: Key) => `/audio/a1/lesson-${key in again ? '01' : '10'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: recordings[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: recordings[key].en }));
const urls = (keys: Key[]) => Object.fromEntries(keys.map(key => [recordings[key].uk, url(key)]));
const sounds = {
  ...Object.fromEntries((Object.keys(recordings) as Key[]).map(key => [key, sound(key)])),
};

/* ---------- Exercises, in the order of the page ---------- */
const letters = ['A', 'B', 'C', 'D', 'E', 'F'];
const posters = [tiles.sea, tiles.man, tiles.metro, tiles.country, tiles.woman, tiles.restaurant];
const known = ([
  ['metro', 'C', 'The green М marks the way down to the trains.'],
  ['restoran', 'F', 'The plate is on a table in a restaurant.'],
  ['cholovik', 'B', 'Andrii is the man on the poster.'],
  ['zhinka', 'E', 'Olena is the woman on the poster.'],
  ['ukraina', 'D', 'That’s the blue and yellow flag of Ukraine.'],
  ['more', 'A', 'The boat is out at sea.'],
] as [Key, string, string][]);
const matched = (rows: [Key, string, string][]) => ({
  pairs: rows.map(([key, right, why]) => ({ left: recordings[key].uk, right, why })), sounds: urls(rows.map(([key]) => key)),
});

type Choice = [text: string, why: string];
function ask(question: string, key: Key, right: Choice, others: Choice[], image?: LessonPicture) {
  const choices = [right, ...others];
  return {
    question, image, sounds: [sound(key)],
    options: choices.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: choices.map(([, why]) => why),
  };
}
const who = [
  ask('A man you’ve never met sits down next to you. Which “you” do you use?', 'vy', ['ви', 'You don’t know him, so be polite.'], [['ти', 'That’s too familiar for an adult you’ve just met.']]),
  ask('Olena is a good friend. You ask her how she is.', 'ty', ['ти', 'She’s one person and a friend.'], [['ви', 'With a good friend that sounds distant.']]),
  ask('You have a question for Andrii at the desk. It’s your first evening here.', 'vy', ['ви', 'Andrii is an adult you’ve only just met.'], [['ти', 'That’s informal, and you and Andrii haven’t agreed on that.']]),
  ask('You ask Olena and Nina a question together. Both are your friends.', 'vy', ['ви', 'There are two of them, so it’s ви even between friends.'], [['ти', 'This word is for one person only.']]),
];
function gap(sentence: string, key: Key, answer: string, reasons: Record<string, string>): FillInQuestionProps {
  return { sentence, answer, sound: sound(key), options: Object.keys(reasons), optionWhy: Object.values(reasons), mode: 'form-choice' };
}
const moments = [
  gap('Як ___ зва́ти?', 'yak-tebe-leda', 'тебе́', { 'тебе́': 'She’s speaking informally to one person.', 'вас': 'That’s for a polite question or for several people. These two have agreed to be informal.' }),
  gap('Як ___ зва́ти?', 'yak-vas-puck', 'вас', { 'тебе́': 'The visitor is an adult and a stranger.', 'вас': 'This is how to ask a stranger politely.' }),
  gap('До́брий ве́чір! ___ зва́ти Ні́на.', 'evening-nina', 'Мене́', { 'Мене́': 'Nina is giving her own name.', 'Тебе́': 'That would mean “Your name is Nina.”', 'Його́': 'That would mean “His name is Nina.”' }),
  gap('___ зва́ти Андрі́й.', 'yoho-andrii', 'Його́', { 'Мене́': 'That would mean “My name is Andrii.” Here Olena is giving the man’s name.', 'Його́': 'Olena is telling Nina his name.', 'Вас': 'That would mean “Your name is Andrii.”' }),
];
const door = {
  groups: {
    Arriving: [
      { text: recordings['dobroho-ranku'].uk, why: 'This greeting is for the morning.' },
      { text: recordings['dobryi-den'].uk, why: 'This is a polite hello during the day.' },
      { text: recordings['dobryi-vechir'].uk, why: 'Andrii says this when Nina comes in.' },
      { text: recordings.pryvit.uk, why: 'This is how friends say hello.' },
    ],
    Leaving: [
      { text: recordings.buvai.uk, why: 'You say this to a friend on the way out.' },
      { text: recordings['do-pobachennia'].uk, why: 'This is a polite goodbye.' },
    ],
  },
  sounds: urls(['dobroho-ranku', 'dobryi-den', 'dobryi-vechir', 'pryvit', 'buvai', 'do-pobachennia']),
};
const field = (question: string, key: 'imia' | 'prizvyshche', right: string, wrong: string, image: LessonPicture) =>
  ask(question, key, [recordings[key].uk, right], [[recordings[key === 'imia' ? 'prizvyshche' : 'imia'].uk, wrong]], image);
const lines = [
  field('What’s on the bottom line of this badge?', 'prizvyshche', 'Коваленко is the surname from Andrii’s list.', 'The first name is on the line above.', fields.nameFirst(1)),
  field('This sample badge has a different layout. What’s on its bottom line?', 'imia', 'Олена is a first name. It comes second here.', 'The surname is on the line above.', fields.surnameFirst(1)),
  field('What’s on the top line of the sample badge?', 'prizvyshche', 'Мельник is the surname. Here it comes first.', 'The first name is on the line below.', fields.surnameFirst(0)),
  field('Back to the first badge. What’s on its top line?', 'imia', 'Ніна is a first name, and two people here share it.', 'Look one line down for the surname.', fields.nameFirst(0)),
];
const captions = ([
  ['yoho-andrii-zephyr', 'the man’s name', 'Його́ goes with a man.'],
  ['tse-mii-znaiomyi', 'that Olena knows the man', 'Знайо́мий is a man you know.'],
  ['ya-radyi', 'how a man feels', 'He’s glad. A man says ра́дий about himself.'],
] as [Key, string, string][]);
const photograph = matched(captions);
// This line has no sound until a good recording is there; voices.tsv gives the reason.
photograph.pairs.unshift({ left: 'Її́ зва́ти Оле́на.', right: 'the woman’s name', why: 'Її́ goes with a woman.' });
const turns = ['a-prizvyshche', 'evening-yak-vas', 'moie-prizvyshche', 'evening-nina'] as const;
const desk = {
  items: turns.map(key => recordings[key].uk),
  correct_order: [1, 3, 0, 2],
  explanation: 'Andrii asks for a name, and Nina gives her first name. Then he asks for her surname, and now he can find the right badge.',
  sounds: urls([...turns]),
};
export const keyboard = [['й', 'у', 'е', 'н', 'р', 'ч'], ['і', 'в', 'а', 'о', 'л', 'к'], ['я', 'м', 'и', 'т', 'ь', 'б']];
const typed = (['vechir', 'vy', 'ranok'] as const).map(key => ({
  prompt: { vechir: 'Evening', vy: '“You” for a stranger', ranok: 'Morning' }[key], answers: [recordings[key].uk.replace('́', '')], sound: sound(key),
}));
const goodbye = [
  ask('Olena is your friend. What do you say as you leave?', 'buvai', [recordings.buvai.uk, 'It’s short and friendly, and it’s for one person.'], [
    [recordings['yak-spravy'].uk, 'That’s a question for the start of a chat.'], [recordings.pryvit.uk, 'That’s hello, and you’re on your way out.'],
  ]),
  ask('You met Andrii tonight. You say goodbye politely.', 'do-pobachennia', [recordings['do-pobachennia'].uk, 'It’s polite and works at any time of day.'], [
    [recordings['dobryi-vechir'].uk, 'That’s a greeting. You’re on your way out.'], [recordings.buvai.uk, 'That’s for one friend, and you’ve only just met Andrii.'],
  ]),
];
export const exercises = { known, who, moments, door, lines, captions: photograph, desk, typed, goodbye };

const listed = new Intl.ListFormat('en-GB');
const reads = (voice: string) => listed.format(Object.values(recordings).filter(r => r.voice === voice).map(r => `[${r.uk.replace(/[.!?]$/, '')}](${encodeURI(r.source).replace('?', '%3F')})`));
const pages = [
  ['ph-essential/', 'essential words'], ['ph-places/', 'places'], ['episode1/', 'informal greetings'], ['express-support-to-ukrainians/', 'support for Ukraine'],
];
const fromAnna = listed.format(pages.map(([page, name]) => `[${name}](${anna}${page})`));

export const lesson: Lesson = {
  number: 10,
  title: 'What is your name?',
  subtitle: 'An evening course, a list and two people called Nina',
  description: 'Ask a stranger or a friend for a name, give your first name and surname, and introduce somebody else in Ukrainian.',
  sounds,
  cover: {
    scene: cover,
    lead: 'At the door, Andrii is handing out name badges.',
    text: [
      'After their talk in the last lesson, {nina} goes to an evening course with her friend {olena}. Olena already knows {andrii}, the man with the badges. Nina has never met him.',
      'By the end you’ll be able to give your name at a desk like this one, ask other people for theirs and say who somebody is.',
    ],
  },
  parts: [
    {
      id: 'way-in', title: 'On the way in',
      blocks: [
        { p: 'Five names come up this evening. Three are first names and two are surnames.' },
        { table: [
          ['{nina}', 'Nina', 'first name'], ['{olena}', 'Olena', 'first name'], ['{andrii}', 'Andrii', 'first name'],
          ['**Ковале́нко**', 'Kovalenko', 'surname'], ['**Ме́льник**', 'Melnyk', 'surname'],
        ] },
        { p: 'Nina and Olena are early. Posters from earlier courses hang along the corridor. You’ve met all these words before.' },
        { pictures: posters.map((poster, i) => ({ ...poster, caption: `Poster ${letters[i]}` })) },
        { exercise: { kind: 'match', name: 'Six posters', instruction: 'Tap a word to hear it, then tap the letter of its poster.', ...matched(known) } },
        { p: 'There’s one more poster by the door, a view of Kyiv. It’s the capital city, **столи́ця**.' },
        { pictures: [{ ...tiles.capital, caption: '**столи́ця** — capital city' }] },
      ],
    },
    {
      id: 'main-text', title: 'At the desk',
      blocks: [
        { scene: pair },
        { p: 'Two badges are waiting beside Andrii’s list. Which one is for Olena’s friend?' },
        { table: [
          ['Andrii', '{evening-yak-vas}', recordings['evening-yak-vas'].en],
          ['Nina', '{evening-nina}', recordings['evening-nina'].en],
          ['Andrii', '{a-prizvyshche}', recordings['a-prizvyshche'].en],
          ['Nina', '{moie-prizvyshche}', recordings['moie-prizvyshche'].en],
          ['Andrii', '{nina-kovalenko}', recordings['nina-kovalenko'].en],
          ['Nina', '{tak-diakuiu}', 'Yes, thank you!'],
        ] },
        { p: 'Both badges start with the same first name, so Andrii needs the surname to hand over the right one. Nina pins it on. Then she quietly asks Olena about the man at the desk.' },
        { table: [
          ['Nina', '{a-khto-tse}', recordings['a-khto-tse'].en],
          ['Olena', '{yoho-andrii}', recordings['yoho-andrii'].en],
        ] },
      ],
    },
    {
      id: 'two-questions', title: 'Two ways to ask',
      blocks: [
        { p: 'By the coffee machine, a woman with round glasses starts talking to Andrii. The two of them quickly agree to use {ty}, the informal word for “you”.' },
        { pictures: [coffee] },
        { table: [
          ['Woman', '{pryvit-leda} {yak-tebe-leda}', 'Hi! What’s your name?'],
          ['Andrii', '{mene-andrii}', recordings['mene-andrii'].en],
          ['Woman', '{duzhe-pryiemno-leda}', recordings['duzhe-pryiemno-leda'].en],
        ] },
        { p: 'Nina and Andrii both start their answers with {mene-zvaty}, but they were asked in different ways.' },
        { table: [
          ['{yak-vas-puck}', 'At the desk Andrii asks a stranger, so he’s polite.'],
          ['{yak-tebe-zvaty}', 'By the coffee machine the woman and Andrii have agreed to be informal.'],
        ] },
        { p: 'In English, “you” works for one person or several, for friends and strangers. In Ukrainian you choose between two words.' },
        { table: [
          ['{ty}', 'one person you speak to informally, such as a friend, a child or someone in your family'],
          ['{vy}', 'one person you address politely, such as an adult you don’t know well, or any two or more people'],
        ] },
        { exercise: { kind: 'quiz', name: 'Which word for “you”?', instruction: 'Choose the word for “you” in each situation.', questions: who } },
        { p: 'In the questions about names, **ти** turns into **тебе́** and **ви** turns into **вас**. With **мене́** you give your own name, and with **його́** you give a man’s. It’s easiest to remember each line whole. Here are four short scenes from the evening.' },
        { table: [
          ['1', 'By the coffee machine, the woman with the glasses asks Andrii his name. They’ve agreed to be informal.'],
          ['2', 'Andrii asks the next visitor in the queue, an adult he’s never seen before.'],
          ['3', 'Nina says who she is.'],
          ['4', 'Olena tells Nina who the man at the desk is.'],
        ] },
        { exercise: { kind: 'fill-in', name: 'Four short scenes', instruction: 'The four lines follow scenes 1 to 4 above. Choose the missing word in each one. Then listen to the whole line and say it aloud.', items: moments } },
      ],
    },
    {
      id: 'greetings', title: 'Hello and goodbye',
      blocks: [
        { scene: scene('morning-clock') },
        { p: 'The course meets in the evening, but on Saturdays it starts early. Then Andrii greets people with {dobroho-ranku} (“Good morning!”). During the day it’s {dobryi-den} (“Hello! Good afternoon!”), and in the evening {dobryi-vechir} (“Good evening!”).' },
        { words: cards('ranok', 'vechir') },
        { p: 'In the morning greeting both words look different. **До́брий** becomes **до́брого**, and **ра́нок** becomes **ра́нку**. It’s easiest to learn it whole. All three greetings are polite, and friends can use them too.' },
        { scene: scene('meeting-at-the-fence') },
        { p: 'Olena meets a friend outside. They stop for a quick chat before she goes in.' },
        { table: [
          ['Friend', '{pryvit-puck} {yak-spravy-puck}', 'Hi! How are you?'],
          ['Olena', '{pryvit-leda} {normalno-diakuiu}', 'Hi! Fine, thank you!'],
          ['Friend', '{buvai-puck}', 'Bye!'],
          ['Olena', '{buvai-leda}', 'Bye!'],
        ] },
        { p: 'You can say {buvai} to one friend. {do-pobachennia} (“Goodbye!”) works with everyone, so it’s the right one at the desk or for several people. Late at night, when everyone is off to bed, it’s {dobranich} (“Good night!”).' },
        { exercise: { kind: 'sort', name: 'At the door', instruction: 'Listen to each phrase. Put it under “Arriving” if it’s a greeting and under “Leaving” if it’s a goodbye.', ...door } },
      ],
    },
    {
      id: 'badges', title: 'First name and surname',
      blocks: [
        { p: 'A blank badge lies on the desk. A visitor asks, {shcho-tse} (“What’s this?”). Andrii explains that it’s for people who aren’t on the list. The badge has two empty lines.' },
        { table: [['{imia}', 'first name'], ['{prizvyshche}', 'surname']] },
        { p: 'The visitor writes a first name, stops and asks, {a-shche} (“And what else?”). Andrii points to the second line, the one for the surname.' },
        { p: 'Then the woman with the round glasses reads Nina’s badge and laughs. {ya-tezh-nina} (“I’m Nina too!”). She picks up the other badge from the desk, {nina-melnyk} Now the two Ninas have met. The word {tezh} means “too”.' },
        { pictures: [ninas] },
        { heading: 'A badge by hand' },
        { p: 'Handwriting and italics share some letter shapes. In print Nina’s badge says **Ні́на Ковале́нко**. In italics that’s *Ніна Коваленко*. By hand it looks like this.' },
        { scene: handwritten },
        { p: 'Badges and forms don’t all look the same. Some start with the first name, others with the surname.' },
        { exercise: { kind: 'quiz', name: 'Two kinds of badge', instruction: 'Take a piece of paper and make your own badge by hand, with your first name on the top line and your surname below. You can copy Nina’s if you like. Then look at the line each arrow points to. Is it a first name or a surname?', questions: lines } },
      ],
    },
    {
      id: 'photograph', title: 'Who’s in the photograph?',
      blocks: [
        { p: 'A photograph from last year’s course hangs behind the desk. It shows a woman, {zhinka}, and a man, {cholovik}. A new visitor asks who they are, and Nina already knows both names.' },
        { pictures: [couple] },
        { table: [['**Її́ зва́ти Оле́на.**', 'Her name is Olena.'], ['{yoho-andrii-zephyr}', recordings['yoho-andrii-zephyr'].en]] },
        { p: 'Is Andrii a friend of Olena’s? She could give one of two answers.' },
        { table: [
          ['{tse-mii-druh}', recordings['tse-mii-druh'].en],
          ['{tse-mii-znaiomyi}', recordings['tse-mii-znaiomyi'].en],
        ] },
        { p: 'Olena chooses the second, because she only knows Andrii from the course. Then he points to her in the picture. {tse-moia-znaioma} (“This is a woman I know.”). Two words change when he talks about a woman. **Мій** becomes **моя́**, and **знайо́мий** becomes **знайо́ма**.' },
        { p: 'There was no time to chat at the desk, so Olena now introduces Nina to Andrii. {duzhe-pryiemno-zephyr} (“Nice to meet you!”) says Nina. {ya-radyi} (“I’m very glad!”) answers Andrii. **Ра́дий** means “glad” when a man says it about himself.' },
        { exercise: { kind: 'match', name: 'People in the photograph', instruction: 'Tap a line, then tap what it tells you.', ...photograph } },
      ],
    },
    {
      id: 'desk-again', title: 'Back at the desk',
      blocks: [
        { p: 'The next visitor could be you. It’s the same short conversation that Nina had at the desk.' },
        { exercise: { kind: 'order', name: 'Your turn at the desk', instruction: 'Put the four lines in order. Then look away and answer Andrii’s two questions aloud, first as Nina and then with your own names. At the end, change sides and ask the questions yourself.', ...desk } },
        { exercise: { kind: 'type', name: 'Three words by ear', instruction: 'Play each recording and type the word you hear. Leave out the stress mark.', items: typed, rows: keyboard } },
      ],
    },
    {
      id: 'words', title: 'Words from the evening',
      blocks: [
        { heading: 'Words to use' },
        { list: cards('vy', 'prizvyshche', 'ranok', 'vechir', 'buvai', 'tezh', 'normalno', 'duzhe-pryiemno') },
        { heading: 'Words to understand' },
        { list: [
          { ...sound('tse-mii-znaiomyi'), en: 'знайо́мий — a man you know' },
          { ...sound('tse-moia-znaioma'), en: 'знайо́ма — a woman you know' },
          { ...sound('ya-radyi'), en: 'ра́дий — glad (a man speaking)' },
        ] },
        { heading: 'Words you’ve met again' },
        { list: cards('ty', 'imia', 'zhinka', 'cholovik', 'metro', 'restoran', 'more', 'ukraina', 'pryvit', 'dobryi-den', 'do-pobachennia', 'yak-spravy', 'diakuiu') },
        { table: [['**столи́ця**', 'capital city'], ['{dobranich}', 'Good night!']] },
        { heading: 'Time to go home' },
        { p: 'Tonight’s class is over. The two Ninas put on their coats and leave together. At the next class a third line goes on every badge, the name of a home town.' },
        { exercise: { kind: 'quiz', name: 'Two goodbyes', instruction: 'Choose the best thing to say to each person at the door.', questions: goodbye } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads most of the single words and set phrases. They come from her pages about ${fromAnna}.`,
      `Halia Raptova reads ${reads('halia')}. Zhenia Muzyka reads ${reads('zhenia')}. Svitlana Churak reads ${reads('svitlana')}. All three recorded words for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg reads ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The recordings were trimmed and adjusted for volume.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the pictures and the handwriting. We based the two people at the fence on [a painting](https://honchar.org.ua/collections/detail/2359) by Mariian Pryimak from Podillia. We based the rooster beside the clock on [a watercolour](https://honchar.org.ua/collections/detail/2952) by Nadiia Bilokin from Petrykivka. Both originals are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
