import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { coffee, couple, cover, fields, handwritten, ninas, pair, tiles } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const holos = 'https://huggingface.co/datasets/Morkon/holos-voices-uk-cc0';
const ohoiko = (uk: string, en: string, page = 'ph-essential/') => ({ uk, en, voice: 'anna', source: anna + page });
const shtooka = (voice: string) => (uk: string, en: string, file: string) => ({ uk, en, voice, source: `${commons}Uk-${file}.ogg` });
const halia = shtooka('halia'), zhenia = shtooka('zhenia'), svitlana = shtooka('svitlana');
const tohaomg = (uk: string, en: string, file: string) => ({ uk, en, voice: 'tohaomg', source: `${commons}LL-Q8798_(ukr)-Tohaomg-${file}.wav` });
const line = (uk: string, en: string) => ({ uk, en, voice: 'female-mezzo-senior-warm', source: holos });

const own = {
  'evening-yak-vas': ohoiko('До́брий ве́чір! Як вас зва́ти?', 'Good evening! What’s your name?'),
  'evening-nina': line('До́брий ве́чір! Мене́ зва́ти Ні́на.', 'Good evening! My name is Nina.'),
  'a-prizvyshche': line('А прі́звище?', 'And your surname?'),
  'moie-prizvyshche': line('Моє́ прі́звище — Ковале́нко.', 'My surname is Kovalenko.'),
  'nina-kovalenko': line('Ні́на Ковале́нко?', 'Nina Kovalenko?'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!'),
  'a-khto-tse': line('А хто це?', 'And who’s that?'),
  'yoho-andrii': line('Його́ зва́ти Андрі́й.', 'His name is Andrii.'),
  'yii-olena': line('Її́ зва́ти Оле́на.', 'Her name is Olena.'),
  'mene-andrii': line('Мене́ зва́ти Андрі́й.', 'My name is Andrii.'),
  'yak-tebe-zvaty': zhenia('Як тебе́ зва́ти?', 'What’s your name?', 'Як_тебе_звати?'),
  ty: ohoiko('ти', 'you (one friend)'),
  vy: ohoiko('ви', 'you (politely, or more than one person)'),
  'dobroho-ranku': ohoiko('До́брого ра́нку!', 'Good morning!'),
  'dobryi-vechir': ohoiko('До́брий ве́чір!', 'Good evening!'),
  ranok: ohoiko('ра́нок', 'morning'),
  vechir: ohoiko('ве́чір', 'evening'),
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1/'),
  normalno: halia('норма́льно', 'fine, all right', 'нормально'),
  buvai: svitlana('Бува́й!', 'Bye!', 'бувай'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!'),
  imia: svitlana('ім’я́', 'first name', 'ім’я'),
  prizvyshche: halia('прі́звище', 'surname', 'прізвище'),
  'a-shche': line('А ще?', 'And what else?'),
  'shcho-tse': ohoiko('Що це?', 'What’s this?'),
  'ya-tezh-nina': line('Я теж Ні́на!', 'I’m Nina too!'),
  'nina-melnyk': line('Ні́на Ме́льник.', 'Nina Melnyk.'),
  tezh: halia('теж', 'too, also', 'теж'),
  nina: zhenia('Ні́на', 'Nina', 'Ніна'),
  zhinka: halia('жі́нка', 'woman', 'жінка'),
  cholovik: ohoiko('чолові́к', 'man'),
  'tse-mii-druh': line('Це мій друг.', 'This is my friend.'),
  'tse-mii-znaiomyi': line('Це мій знайо́мий.', 'This is a man I know.'),
  'tse-moia-znaioma': line('Це моя́ знайо́ма.', 'This is a woman I know.'),
  'ya-radyi': line('Я ду́же ра́дий!', 'I’m very glad!'),
  more: tohaomg('мо́ре', 'sea', 'Жовте_море'),
  ukraina: ohoiko('Украї́на', 'Ukraine', 'express-support-to-ukrainians/'),
};
const again = {
  tak: first.tak, metro: first.metro, restoran: first.restoran, olena: first.olena, andrii: first.andrii, pryvit: first.pryvit,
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
  'tak-comma': { ...sound('tak'), text: 'Так,' },
  'normalno-comma': { ...sound('normalno'), text: 'Норма́льно,' },
  'diakuiu-after': { ...sound('diakuiu'), text: 'дя́кую!' }, // after a comma
};

/* ---------- Exercises, in the order of the page ---------- */
const letters = ['A', 'B', 'C', 'D', 'E', 'F'];
const posters = [tiles.sea, tiles.man, tiles.metro, tiles.country, tiles.woman, tiles.restaurant];
const known = ([
  ['metro', 'C', 'The green М marks the way down to the trains.'],
  ['restoran', 'F', 'The plate is on a table in a restaurant.'],
  ['cholovik', 'B', 'The man on the poster is Andrii.'],
  ['zhinka', 'E', 'The woman on the poster is Olena.'],
  ['ukraina', 'D', 'The blue and yellow flag stands for the country.'],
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
  ask('You have a question for Andrii at the desk. It’s your first evening here.', 'vy', ['ви', 'You and Andrii have only just met.'], [['ти', 'Wait until you’ve agreed to be less formal.']]),
  ask('You wave to Olena and Nina. Both are your friends.', 'vy', ['ви', 'There are two of them, so it’s ви even between friends.'], [['ти', 'This word is for one person only.']]),
];
function gap(sentence: string, key: Key, answer: string, reasons: Record<string, string>): FillInQuestionProps {
  return { sentence, answer, sound: sound(key), options: Object.keys(reasons), optionWhy: Object.values(reasons), mode: 'form-choice' };
}
const moments = [
  gap('Як ___ зва́ти?', 'yak-tebe-zvaty', 'тебе́', { 'тебе́': 'They’re all on friendly terms.', 'вас': 'That’s the polite form, or the one for several people.' }),
  gap('Як ___ зва́ти?', 'yak-vas-zvaty', 'вас', { 'тебе́': 'The visitor is an adult and a stranger.', 'вас': 'This is how to ask a stranger politely.' }),
  gap('До́брий ве́чір! ___ зва́ти Ні́на.', 'evening-nina', 'Мене́', { 'Мене́': 'Nina is talking about herself.', 'Тебе́': 'That would be about the other person.', 'Його́': 'That would be about a man.' }),
  gap('___ зва́ти Андрі́й.', 'yoho-andrii', 'Його́', { 'Мене́': 'Only Andrii himself can say that.', 'Його́': 'Olena is talking about a man.', 'Вас': 'That would be about the person she’s speaking to.' }),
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
  field('This badge is laid out differently. What’s on its bottom line?', 'imia', 'Olena’s first name comes second here.', 'The surname is on the line above.', fields.surnameFirst(1)),
  field('What’s on the top line of the same badge?', 'prizvyshche', 'Мельник is the surname. You saw it on a badge before.', 'Olena’s first name is on the line below.', fields.surnameFirst(0)),
  field('Back to the first badge. What’s on its top line?', 'imia', 'Ніна is a first name, and two people here share it.', 'Two visitors have this name, but their surnames are different.', fields.nameFirst(0)),
];
const captions = ([
  ['yii-olena', 'You tell Nina the woman’s name.', 'Її́ goes with a woman.'],
  ['yoho-andrii', 'You tell Nina the man’s name.', 'Його́ goes with a man.'],
  ['tse-mii-znaiomyi', 'You say how you know the man.', 'You know him, but he isn’t a close friend.'],
  ['ya-radyi', 'A man says how he feels.', 'A man says ра́дий when he’s glad.'],
] as [Key, string, string][]);
const turns = ['a-prizvyshche', 'evening-yak-vas', 'moie-prizvyshche', 'evening-nina'] as const;
const desk = {
  items: turns.map(key => recordings[key].uk),
  correct_order: [1, 3, 0, 2],
  explanation: 'First come the greetings and the first name. Andrii has two people called Nina on his list, so he needs the surname as well.',
  sounds: urls([...turns]),
};
export const keyboard = [['й', 'у', 'е', 'н', 'р', 'ч'], ['і', 'в', 'а', 'о', 'л', 'к'], ['я', 'м', 'и', 'т', 'ь', 'б']];
const typed = (['vechir', 'vy', 'ranok'] as const).map(key => ({
  prompt: { vechir: 'Evening', vy: '“You” for a stranger', ranok: 'Morning' }[key], answers: [recordings[key].uk.replace('́', '')], sound: sound(key),
}));
const goodbye = [
  ask('Olena is your friend. What do you say as you leave?', 'buvai', [recordings.buvai.uk, 'It’s short and friendly, and it’s for one person.'], [
    [recordings['yak-spravy'].uk, 'That’s a question for the start of a chat.'], [recordings['do-pobachennia'].uk, 'That’s right for someone you don’t know well. Olena is a friend.'],
  ]),
  ask('You met Andrii tonight. You say goodbye politely.', 'do-pobachennia', [recordings['do-pobachennia'].uk, 'It’s polite and works at any time of day.'], [
    [recordings['dobryi-vechir'].uk, 'That’s what you said when you came in.'], [recordings.buvai.uk, 'Keep that one for friends.'],
  ]),
];
export const exercises = { known, who, moments, door, lines, captions, desk, typed, goodbye };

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
    lead: 'There are two people called Nina on tonight’s list.',
    text: [
      'After their talk in the last lesson, {nina} goes to an evening course with her friend {olena}. At the entrance {andrii} is giving out the badges. Olena knows him. Nina has never met him.',
      'By the end you’ll be able to give your name at a desk like this one, ask other people for theirs and say who somebody is.',
    ],
  },
  parts: [
    {
      id: 'way-in', title: 'On the way in',
      blocks: [
        { p: 'Nina and Olena are early. Posters from earlier courses hang along the corridor. You’ve met all these words before.' },
        { pictures: posters.map((poster, i) => ({ ...poster, caption: letters[i] })) },
        { exercise: { kind: 'match', name: 'Six posters', instruction: 'Tap a word to hear it, then tap the letter of its poster.', ...matched(known) } },
        { p: 'There’s one more poster by the door, a view of Kyiv. The word on it is **столи́ця**, “capital city”.' },
        { pictures: [{ ...tiles.capital, caption: '**столи́ця** — capital city' }] },
        { p: 'Five names come up this evening. Three are first names and two are surnames.' },
        { table: [
          ['{nina}', 'Nina', 'first name'], ['{olena}', 'Olena', 'first name'], ['{andrii}', 'Andrii', 'first name'],
          ['**Ковале́нко**', 'Kovalenko', 'surname'], ['**Ме́льник**', 'Melnyk', 'surname'],
        ] },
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
          ['Nina', '{tak-comma} {diakuiu-after}', 'Yes, thank you!'],
          ['Nina', '{a-khto-tse}', recordings['a-khto-tse'].en],
          ['Olena', '{yoho-andrii}', recordings['yoho-andrii'].en],
        ] },
        { p: 'The first name isn’t enough, because both badges start with it. The surname tells Andrii which one to hand over. As Nina pins it on, she whispers the last question to Olena.' },
      ],
    },
    {
      id: 'two-questions', title: 'Two ways to ask',
      blocks: [
        { p: 'By the coffee machine, a woman with round glasses starts talking to Andrii. The people in this corner have agreed to use {ty} with each other.' },
        { pictures: [coffee] },
        { table: [
          ['Woman', '{pryvit} {yak-tebe-zvaty}', 'Hi! What’s your name?'],
          ['Andrii', '{mene-andrii}', recordings['mene-andrii'].en],
          ['Woman', '{duzhe-pryiemno}', recordings['duzhe-pryiemno'].en],
        ] },
        { p: 'Both answers begin with {mene-zvaty}, but the questions are different.' },
        { table: [
          ['{yak-vas-zvaty}', 'At the desk Andrii asks a stranger, so he’s polite.'],
          ['{yak-tebe-zvaty}', 'By the coffee machine people talk like friends.'],
        ] },
        { p: 'English has one “you”. In Ukrainian you choose between two.' },
        { table: [
          ['{ty}', 'one friend, a child or someone in your family'],
          ['{vy}', 'an adult you don’t know well, and always two or more people'],
        ] },
        { exercise: { kind: 'quiz', name: 'One friend or a stranger?', instruction: 'Choose the word for “you” in each situation.', questions: who } },
        { p: 'In the questions about names, **ти** turns into **тебе́** and **ви** turns into **вас**. It’s easiest to remember each question whole. Here are four short scenes from the evening.' },
        { table: [
          ['1', 'The woman with the glasses asks another friendly person by the coffee machine.'],
          ['2', 'Andrii asks the next visitor in the queue, an adult he’s never seen before.'],
          ['3', 'Nina says who she is.'],
          ['4', 'Olena tells Nina who the man at the desk is.'],
        ] },
        { exercise: { kind: 'fill-in', name: 'Four short scenes', instruction: 'The four lines follow scenes 1 to 4. Choose the missing word first. Then play the line to check it by ear, and say it aloud.', items: moments } },
      ],
    },
    {
      id: 'greetings', title: 'Hello and goodbye',
      blocks: [
        { scene: scene('morning-clock') },
        { p: 'The course meets in the evening, but on Saturdays it starts early. Then Andrii greets people with {dobroho-ranku} After lunch it’s {dobryi-den} and when it gets dark, {dobryi-vechir}' },
        { words: cards('ranok', 'vechir') },
        { p: 'In the greeting, **ра́нок** changes to **ра́нку**. All three greetings are polite, and friends can use them too.' },
        { scene: scene('meeting-at-the-fence') },
        { p: 'Olena meets a friend outside. They have a minute before the course starts.' },
        { table: [
          ['Friend', '{pryvit} {yak-spravy}', 'Hi! How are you?'],
          ['Olena', '{normalno-comma} {diakuiu-after}', 'Fine, thank you!'],
          ['Friend', '{buvai}', 'Bye!'],
        ] },
        { p: 'You can say {buvai} to one friend. At the desk {do-pobachennia} is the better choice. Late at night, when everyone is off to bed, it’s **Добра́ніч!** (“Good night!”).' },
        { exercise: { kind: 'sort', name: 'At the door', instruction: 'Tap each phrase to hear it. Are you arriving or leaving?', ...door } },
      ],
    },
    {
      id: 'badges', title: 'First name and surname',
      blocks: [
        { p: 'A blank badge lies on the desk. {shcho-tse} asks a visitor. Andrii explains that it’s for people who aren’t on the list. The badge has two empty lines.' },
        { table: [['{imia}', 'first name'], ['{prizvyshche}', 'surname']] },
        { p: 'The visitor writes a first name and stops. {a-shche} Andrii points to the second line. That one is for the surname.' },
        { p: 'Then the woman with the round glasses reads Nina’s badge and laughs. {ya-tezh-nina} She picks up the other badge from the desk, {nina-melnyk} So the two people on the list have met. The word {tezh} means “too”.' },
        { pictures: [ninas] },
        { heading: 'A badge by hand' },
        { p: 'Handwriting and italics share some letter shapes. In print Nina’s badge says **Ні́на Ковале́нко**. In italics that’s *Ніна Коваленко*. By hand it looks like this.' },
        { scene: handwritten },
        { p: 'Badges and forms don’t all look the same. Some start with the first name, others with the surname.' },
        { exercise: { kind: 'quiz', name: 'Two kinds of badge', instruction: 'Take a piece of paper and make your own badge by hand, with your first name on the top line and your surname below. You can copy Nina’s if you like. Then look at the arrow in each picture and choose what the line shows.', questions: lines } },
      ],
    },
    {
      id: 'photograph', title: 'Who’s in the photograph?',
      blocks: [
        { p: 'A photograph from last year’s course hangs behind the desk. It shows a woman, {zhinka}, and a man, {cholovik}. Olena is happy to explain.' },
        { pictures: [couple] },
        { table: [['{yii-olena}', recordings['yii-olena'].en], ['{yoho-andrii}', recordings['yoho-andrii'].en]] },
        { p: 'Is Andrii a friend? Olena could choose between two answers.' },
        { table: [
          ['{tse-mii-druh}', 'This is my friend. You’re close.'],
          ['{tse-mii-znaiomyi}', 'This is a man I know. You talk now and then.'],
        ] },
        { p: 'Olena chooses the second. Then Andrii points to her in the picture. {tse-moia-znaioma} About a woman, the word ends in **а**.' },
        { p: 'Now Nina and Andrii can meet properly. {duzhe-pryiemno} says Nina. {ya-radyi} answers Andrii. **Ра́дий** is what a man says about himself.' },
        { exercise: { kind: 'match', name: 'You explain the photograph', instruction: 'Tap each line to hear it, then tap what you use it for.', ...matched(captions) } },
      ],
    },
    {
      id: 'desk-again', title: 'Back at the desk',
      blocks: [
        { p: 'The next visitor could be you. The conversation at the desk starts the same way every time.' },
        { exercise: { kind: 'order', name: 'Your turn at the desk', instruction: 'Put the first four lines of the conversation in order. Then hide them and answer Andrii aloud, first as Nina and then with your own name.', ...desk } },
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
        { list: cards('ty', 'imia', 'zhinka', 'cholovik', 'metro', 'restoran', 'more', 'ukraina', 'yak-spravy', 'diakuiu'), columns: 2 },
        { table: [['**столи́ця**', 'capital city'], ['**Добра́ніч!**', 'Good night!']] },
        { exercise: { kind: 'type', name: 'Three words by ear', instruction: 'Listen and type each word without its stress mark.', items: typed, rows: keyboard } },
        { heading: 'Time to go home' },
        { p: 'The course is over and people are putting on their coats. The two Ninas leave together. Tomorrow a third line goes on every badge, the name of a home town.' },
        { exercise: { kind: 'quiz', name: 'Two goodbyes', instruction: 'Choose the best thing to say to each person at the door.', questions: goodbye } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads most of the single words and set phrases. They come from her pages about ${fromAnna}. We joined two of her recordings for Andrii’s first question at the desk and for Що це?`,
      `Halia Raptova reads ${reads('halia')}. Zhenia Muzyka reads ${reads('zhenia')}. Svitlana Churak reads ${reads('svitlana')}. All three recorded words for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg reads ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The recordings were trimmed and adjusted for volume.`,
      `A computer-made voice reads the whole lines that no person has recorded freely, such as **До́брий ве́чір! Мене́ зва́ти Ні́на.** We used HolosTTS (MIT) with a voice from [holos-voices-uk-cc0](${holos}), made from Mozilla Common Voice Ukrainian ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)).`,
      'Learn Ukrainian drew the pictures and the handwriting. The two people at the fence follow [a painting](https://honchar.org.ua/collections/detail/2359) by Mariian Pryimak from Podillia. The rooster beside the clock follows [a watercolour](https://honchar.org.ua/collections/detail/2952) by Nadiia Bilokin from Petrykivka. Both originals are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
