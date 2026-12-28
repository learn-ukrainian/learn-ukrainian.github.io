import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { coffee, couple, cover, fields, handwritten, ninas, pair, tiles } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
type Person = 'anna' | 'halia' | 'zhenia' | 'svitlana' | 'UnconcernedCape' | 'andriana';
type Computer = 'Gacrux' | 'Leda' | 'Puck' | 'Sulafat' | 'Zephyr';
/** `lesson` is the folder of the MP3. A recording that several lessons play is kept once, in the first of them. */
interface Recording { uk: string; en: string; voice: Person | `computer-${Computer}`; source: string; lesson: string }
const by = (voice: Person, base: string, ending = '') => (uk: string, en: string, file: string, lesson = '10'): Recording =>
  ({ uk, en, voice, source: base + file + ending, lesson });
const ohoiko = (uk: string, en: string, page = 'ph-essential/', lesson = '10') => by('anna', anna)(uk, en, page, lesson);
const halia = by('halia', `${commons}Uk-`, '.ogg'), zhenia = by('zhenia', `${commons}Uk-`, '.ogg'), svitlana = by('svitlana', `${commons}Uk-`, '.ogg');
const unconcernedCape = by('UnconcernedCape', `${commons}LL-Q8798_(ukr)-UnconcernedCape-`, '.wav');
const andriana = by('andriana', `${commons}LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-`, '.wav');
const line = (name: Computer, uk: string, en: string, lesson = '10'): Recording => ({ uk, en, voice: `computer-${name}`, source: gemini, lesson });

// Where two people say the same words, the page plays the first one of this list outside their conversations.
const lines = {
  // At the desk
  'evening-yak-vas': line('Puck', 'До́брий ве́чір! Як вас зва́ти?', 'Good evening! What’s your name?'),
  'evening-nina': line('Gacrux', 'До́брий ве́чір! Мене́ зва́ти Ні́на.', 'Good evening! My name is Nina.'),
  'a-prizvyshche': line('Puck', 'А прі́звище?', 'And your surname?'),
  'moie-prizvyshche': line('Gacrux', 'Моє́ прі́звище — Ковале́нко.', 'My surname is Kovalenko.'),
  'nina-kovalenko': line('Puck', 'Ні́на Ковале́нко?', 'Nina Kovalenko?'),
  'tak-diakuiu': line('Gacrux', 'Так, дя́кую!', 'Yes, thank you!'),
  'a-khto-tse': line('Gacrux', 'А хто це?', 'And who’s that?'),
  'yoho-andrii': line('Leda', 'Його́ зва́ти Андрі́й.', 'His name is Andrii.'),
  // At the fence
  'pryvit-leda': line('Leda', 'Приві́т!', 'Hi!'),
  'normalno-diakuiu': line('Leda', 'Норма́льно, дя́кую!', 'Fine, thank you!'),
  'olena-and-you': line('Leda', 'А ти як?', 'And you?'),
  'buvai-leda': line('Leda', 'Бува́й!', 'Bye!'),
  'pryvit-puck': line('Puck', 'Приві́т!', 'Hi!'),
  'yak-spravy-puck': line('Puck', 'Як спра́ви?', 'How are you?'),
  'friend-dobre': line('Puck', 'До́бре!', 'Fine!'),
  'buvai-puck': line('Puck', 'Бува́й!', 'Bye!'),
  // In front of the photograph
  'yii-olena': line('Gacrux', 'Її́ зва́ти Оле́на.', 'Her name is Olena.'),
  'yoho-andrii-nina': line('Gacrux', 'Його́ зва́ти Андрі́й.', 'His name is Andrii.'),
  'tse-mii-druh': line('Leda', 'Це мій друг.', 'This is my friend.'),
  'tse-mii-znaiomyi': line('Leda', 'Це мій знайо́мий.', 'This is a man I know.'),
  'tse-moia-znaioma': line('Puck', 'Це моя́ знайо́ма.', 'This is a woman I know.'),
  'duzhe-pryiemno-zephyr': line('Gacrux', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'ya-radyi': line('Puck', 'Я ду́же ра́дий!', 'I’m very glad!'),
  // By the coffee machine
  'woman-hi': line('Sulafat', 'Приві́т!', 'Hi!'),
  'woman-yak-tebe': line('Sulafat', 'Як тебе́ зва́ти?', 'What’s your name?'),
  'mene-andrii': line('Puck', 'Мене́ зва́ти Андрі́й.', 'My name is Andrii.'),
  'woman-nice': line('Sulafat', 'Ду́же приє́мно!', 'Nice to meet you!'),
  'woman-name': line('Sulafat', 'Мене́ зва́ти Ні́на.', 'My name is Nina.'),
  // One line at a time
  'yak-vas-puck': line('Puck', 'Як вас зва́ти?', 'What’s your name?'),
  'shcho-tse': line('Zephyr', 'Що це?', 'What’s this?'),
  'a-shche': line('Zephyr', 'А ще?', 'And what else?'),
  'tezh-nina-sulafat': line('Sulafat', 'Я теж Ні́на!', 'I’m Nina too!'),
  'nina-melnyk-sulafat': line('Sulafat', 'Ні́на Ме́льник.', 'Nina Melnyk.'),
  'nina-kovalenko-badge': line('Leda', 'Ні́на Ковале́нко', 'Nina Kovalenko'),
  dobranich: line('Leda', 'Добра́ніч!', 'Good night!'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!'),
  'dobroho-ranku': ohoiko('До́брого ра́нку!', 'Good morning!'),
  'dobryi-den': ohoiko('До́брий день!', 'Hello! Good afternoon!', 'ph-essential/', '01'),
  'dobryi-vechir': ohoiko('До́брий ве́чір!', 'Good evening!'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!'),
  'mene-zvaty': ohoiko('Мене́ зва́ти …', 'My name is …', 'ph-essential/', '01'),
  // Single words
  ty: ohoiko('ти', 'you (one friend)'),
  vy: ohoiko('ви', 'you (politely, or more than one person)'),
  tebe: unconcernedCape('тебе́', 'you, your (one friend)', 'тебе', '04'),
  vas: unconcernedCape('вас', 'you, your (politely, or more than one person)', 'вас', '01'),
  mene: unconcernedCape('мене́', 'me, my', 'мене', '08'),
  yoho: ohoiko('його́', 'him, his'),
  yii: ohoiko('її́', 'her'),
  mii: ohoiko('мій', 'my', 'ph-essential/', '08'),
  moia: halia('моя́', 'my', 'моя', '08'),
  ranok: ohoiko('ра́нок', 'morning'),
  ranku: line('Leda', 'ра́нку', 'morning (in the greeting)'),
  vechir: ohoiko('ве́чір', 'evening'),
  dobryi: halia('до́брий', 'good', 'добрий', '04'),
  dobroho: line('Leda', 'до́брого', 'good (in the morning greeting)'),
  normalno: halia('норма́льно', 'fine, all right', 'нормально'),
  imia: svitlana('ім’я́', 'first name', 'ім’я'),
  prizvyshche: halia('прі́звище', 'surname', 'прізвище'),
  nina: zhenia('Ні́на', 'Nina', 'Ніна'),
  olena: zhenia('Оле́на', 'Olena', 'Олена', '01'),
  andrii: zhenia('Андрі́й', 'Andrii', 'Андрій', '01'),
  kovalenko: andriana('Ковале́нко', 'Kovalenko', 'коваленко'),
  melnyk: halia('Ме́льник', 'Melnyk', 'мельник'),
  tezh: halia('теж', 'too', 'теж'),
  zhinka: halia('жі́нка', 'woman', 'жінка'),
  cholovik: ohoiko('чолові́к', 'man'),
  znaiomyi: halia('знайо́мий', 'a man you know', 'знайомий'),
  znaioma: line('Leda', 'знайо́ма', 'a woman you know'),
  radyi: ohoiko('ра́дий', 'glad (a man speaking)', 'ph-feelings/'),
  'metro-word': line('Leda', 'метро́', 'metro', '01'),
  restoran: ohoiko('рестора́н', 'restaurant', 'ph-places/', '01'),
  ukraina: zhenia('Украї́на', 'Ukraine', 'Україна', '01'),
  more: halia('мо́ре', 'sea', 'море', '08'),
  stolytsia: line('Leda', 'столи́ця', 'capital city', '08'),
} satisfies Record<string, Recording>;
type Key = keyof typeof lines;
const url = (key: Key) => `/audio/a1/lesson-${lines[key].lesson}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: lines[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: lines[key].en }));
const urls = (keys: Key[]) => Object.fromEntries(keys.map(key => [lines[key].uk, url(key)]));
const sounds = Object.fromEntries((Object.keys(lines) as Key[]).map(key => [key, sound(key)]));

/** Each conversation is one recording, and each of its lines is cut from it. The third text is a stage direction. */
type Turn = [speaker: string, key: Key, direction?: string];
const conversations = {
  desk: [
    ['Andrii', 'evening-yak-vas'], ['Nina', 'evening-nina'], ['Andrii', 'a-prizvyshche'], ['Nina', 'moie-prizvyshche'],
    ['Andrii', 'nina-kovalenko', 'He holds out her badge.'], ['Nina', 'tak-diakuiu', 'She takes it.'],
  ],
  whisper: [['Nina', 'a-khto-tse'], ['Olena', 'yoho-andrii']],
  coffee: [['Woman', 'woman-hi'], ['Woman', 'woman-yak-tebe'], ['Andrii', 'mene-andrii'], ['Woman', 'woman-nice'], ['Woman', 'woman-name']],
  fence: [
    ['Friend', 'pryvit-puck'], ['Friend', 'yak-spravy-puck'], ['Olena', 'pryvit-leda'], ['Olena', 'normalno-diakuiu'], ['Olena', 'olena-and-you'],
    ['Friend', 'friend-dobre'], ['Friend', 'buvai-puck', 'He waves and hurries off.'], ['Olena', 'buvai-leda'],
  ],
  'people-you-know': [
    ['Olena', 'tse-mii-znaiomyi', 'She points to Andrii in the picture.'], ['Andrii', 'tse-moia-znaioma', 'He points to Olena.'],
  ],
  glad: [['Nina', 'duzhe-pryiemno-zephyr'], ['Andrii', 'ya-radyi']],
} satisfies Record<string, Turn[]>;
type Name = keyof typeof conversations;
const file = (name: Name) => `conversation-lesson-10-${name}`;
const spoken = (name: Name) => conversations[name].map(([, key]) => lines[key as Key].uk).join(' ');
const rows = (turns: Turn[]) => turns.map(([speaker, key, direction]) => (
  [speaker, `{${key}}`, direction ? `${lines[key].en} (${direction})` : lines[key].en]
));
const talk = (name: Name) => ({
  conversation: { url: `/audio/a1/lesson-10/${file(name)}.mp3`, text: spoken(name) }, table: rows(conversations[name]),
});
/** The lines and words, and each conversation as a whole with its voices in the order in which they speak. */
export const recordings: Record<Key, Recording> & Record<string, { uk: string; voice: string; source: string }> = {
  ...lines,
  ...Object.fromEntries((Object.keys(conversations) as Name[]).map(name => [file(name), {
    uk: spoken(name), voice: [...new Set(conversations[name].map(([, key]) => lines[key as Key].voice))].join(' and '), source: gemini,
  }])),
};

/* ---------- Exercises, in the order of the page ---------- */
const letters = ['A', 'B', 'C', 'D', 'E', 'F'];
const posters = [tiles.sea, tiles.man, tiles.metro, tiles.country, tiles.woman, tiles.restaurant];
const known = ([
  ['metro-word', 'C', 'The green М marks the way down to the trains.'],
  ['restoran', 'F', 'The plate is on a table in a restaurant.'],
  ['cholovik', 'B', 'Andrii is the man on the poster.'],
  ['zhinka', 'E', 'Olena is the woman on the poster.'],
  ['ukraina', 'D', 'That’s the blue and yellow flag of Ukraine.'],
  ['more', 'A', 'The boat is out at sea.'],
] as [Key, string, string][]);
const matched = (pairs: [Key, string, string][]) => ({
  pairs: pairs.map(([key, right, why]) => ({ left: lines[key].uk, right, why })), sounds: urls(pairs.map(([key]) => key)),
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
  gap('Як ___ зва́ти?', 'woman-yak-tebe', 'тебе́', { 'тебе́': 'She’s speaking informally to one person.', 'вас': 'That’s for a polite question or for several people. These two have agreed to be informal.' }),
  gap('Як ___ зва́ти?', 'yak-vas-puck', 'вас', { 'тебе́': 'The visitor is an adult and a stranger.', 'вас': 'This is how to ask a stranger politely.' }),
  gap('До́брий ве́чір! ___ зва́ти Ні́на.', 'evening-nina', 'Мене́', { 'Мене́': 'Nina is giving her own name.', 'Тебе́': 'That would mean “Your name is Nina.”', 'Його́': 'That would mean “His name is Nina.”' }),
  gap('___ зва́ти Андрі́й.', 'yoho-andrii', 'Його́', { 'Мене́': 'That would mean “My name is Andrii.” Here Olena is giving the man’s name.', 'Його́': 'Olena is telling Nina his name.', 'Вас': 'That would mean “Your name is Andrii.”' }),
];
const door = {
  groups: {
    Arriving: [
      { text: lines['dobroho-ranku'].uk, why: 'This greeting is for the morning.' },
      { text: lines['dobryi-den'].uk, why: 'This is a polite hello during the day.' },
      { text: lines['dobryi-vechir'].uk, why: 'Andrii says this when Nina comes in.' },
      { text: lines['pryvit-leda'].uk, why: 'This is how friends say hello.' },
    ],
    Leaving: [
      { text: lines['buvai-leda'].uk, why: 'You say this to a friend on the way out.' },
      { text: lines['do-pobachennia'].uk, why: 'This is a polite goodbye.' },
    ],
  },
  sounds: urls(['dobroho-ranku', 'dobryi-den', 'dobryi-vechir', 'pryvit-leda', 'buvai-leda', 'do-pobachennia']),
};
const field = (question: string, key: 'imia' | 'prizvyshche', right: string, wrong: string, image: LessonPicture) =>
  ask(question, key, [lines[key].uk, right], [[lines[key === 'imia' ? 'prizvyshche' : 'imia'].uk, wrong]], image);
const badges = [
  field('What’s on the bottom line of this badge?', 'prizvyshche', 'Коваленко is the surname from Andrii’s list.', 'The first name is on the line above.', fields.nameFirst(1)),
  field('This sample badge has a different layout. What’s on its bottom line?', 'imia', 'Олена is a first name. It comes second here.', 'The surname is on the line above.', fields.surnameFirst(1)),
  field('What’s on the top line of the sample badge?', 'prizvyshche', 'Мельник is the surname. Here it comes first.', 'The first name is on the line below.', fields.surnameFirst(0)),
  field('Back to the first badge. What’s on its top line?', 'imia', 'Ніна is a first name, and two people here share it.', 'Look one line down for the surname.', fields.nameFirst(0)),
];
const captions = ([
  ['yii-olena', 'the woman’s name', 'Її́ goes with a woman.'],
  ['yoho-andrii-nina', 'the man’s name', 'Його́ goes with a man.'],
  ['tse-mii-znaiomyi', 'that Olena knows the man', 'Знайо́мий is a man you know.'],
  ['ya-radyi', 'how a man feels', 'He’s glad. A man says ра́дий about himself.'],
] as [Key, string, string][]);
const turns = ['a-prizvyshche', 'evening-yak-vas', 'moie-prizvyshche', 'evening-nina'] as const;
const desk = {
  items: turns.map(key => lines[key].uk),
  correct_order: [1, 3, 0, 2],
  explanation: 'Andrii asks for a name, and Nina gives her first name. Then he asks for her surname, and now he can find the right badge.',
  sounds: urls([...turns]),
};
export const keyboard = [['й', 'у', 'е', 'н', 'р', 'ч'], ['і', 'в', 'а', 'о', 'л', 'к'], ['я', 'м', 'и', 'т', 'ь', 'б']];
const typed = (['vechir', 'vy', 'ranok'] as const).map(key => ({
  prompt: { vechir: 'Evening', vy: '“You” for a stranger', ranok: 'Morning' }[key], answers: [lines[key].uk.replace('́', '')], sound: sound(key),
}));
const goodbye = [
  ask('Olena is your friend. What do you say as you leave?', 'buvai-leda', [lines['buvai-leda'].uk, 'It’s short and friendly, and it’s for one person.'], [
    [lines['yak-spravy-puck'].uk, 'That’s a question for the start of a chat.'], [lines['pryvit-leda'].uk, 'That’s hello, and you’re on your way out.'],
  ]),
  ask('You met Andrii tonight. You say goodbye politely.', 'do-pobachennia', [lines['do-pobachennia'].uk, 'It’s polite and works at any time of day.'], [
    [lines['dobryi-vechir'].uk, 'That’s a greeting. You’re on your way out.'], [lines['buvai-leda'].uk, 'That’s for one friend, and you’ve only just met Andrii.'],
  ]),
];
export const exercises = { known, who, moments, door, badges, captions: matched(captions), desk, typed, goodbye };

const listed = new Intl.ListFormat('en-GB');
const reads = (voice: string) => listed.format(Object.values<Recording>(lines).filter(r => r.voice === voice).map(r => `[${r.uk.replace(/[.!?]$/, '')}](${encodeURI(r.source).replace('?', '%3F')})`));
const pages = [
  ['ph-essential/', 'essential words'], ['ph-places/', 'places'], ['ph-feelings/', 'feelings'],
];
const fromAnna = listed.format(pages.map(([page, name]) => `[${name}](${anna}${page})`));

export const lesson: Lesson = {
  number: 10,
  title: 'What is your name?',
  subtitle: 'An evening course, a list and two people called Nina',
  everyWordAloud: true,
  description: 'Ask a stranger or a friend for a name, give your first name and surname, and introduce somebody else in Ukrainian.',
  sounds,
  cover: {
    scene: cover,
    lead: 'At the door, Andrii is handing out name badges.',
    text: [
      'After their talk in the last lesson, Ні́на goes to an evening course with her friend Оле́на. Olena already knows Андрі́й, the man with the badges. Nina has never met him.',
      'By the end you’ll be able to give your name at a desk like this one, ask other people for theirs and say who somebody is.',
    ],
  },
  parts: [
    {
      id: 'way-in', title: 'On the way in',
      blocks: [
        { p: 'Five names come up this evening. Three are first names and two are surnames.' },
        { table: [
          ['**Ні́на**', 'Nina', 'first name'], ['**Оле́на**', 'Olena', 'first name'], ['**Андрі́й**', 'Andrii', 'first name'],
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
        talk('desk'),
        { p: 'Both badges start with the same first name, so Andrii needs the surname to hand over the right one. Nina pins it on. Then she quietly asks Olena about the man at the desk.' },
        talk('whisper'),
      ],
    },
    {
      id: 'two-questions', title: 'Two ways to ask',
      blocks: [
        { p: 'By the coffee machine, a woman with round glasses starts talking to Andrii. The two of them quickly agree to use ти, the informal word for “you”.' },
        { pictures: [coffee] },
        talk('coffee'),
        { p: 'Nina and Andrii both start their answers with Мене́ зва́ти …, but they were asked in different ways.' },
        { table: [
          ['Як вас зва́ти?', 'At the desk Andrii asks a stranger, so he’s polite.'],
          ['Як тебе́ зва́ти?', 'By the coffee machine the woman and Andrii have agreed to be informal.'],
        ] },
        { p: 'In English, “you” works for one person or several, for friends and strangers. In Ukrainian you choose between two words.' },
        { table: [
          ['**ти**', 'one person you speak to informally, such as a friend, a child or someone in your family'],
          ['**ви**', 'one person you address politely, such as an adult you don’t know well, or any two or more people'],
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
        { p: 'The course meets in the evening, but on Saturdays it starts early. Then Andrii greets people with До́брого ра́нку! (“Good morning!”). During the day it’s До́брий день! (“Hello! Good afternoon!”), and in the evening До́брий ве́чір! (“Good evening!”).' },
        { words: cards('ranok', 'vechir') },
        { p: 'In the morning greeting both words look different. **До́брий** becomes **до́брого**, and **ра́нок** becomes **ра́нку**. It’s easiest to learn it whole. All three greetings are polite, and friends can use them too.' },
        { scene: scene('meeting-at-the-fence') },
        { p: 'Olena meets a friend outside. They stop for a quick chat before she goes in.' },
        talk('fence'),
        { p: 'You can say Бува́й! to one friend. До поба́чення! (“Goodbye!”) works with everyone, so it’s the right one at the desk or for several people. Late at night, when everyone is off to bed, it’s Добра́ніч! (“Good night!”).' },
        { exercise: { kind: 'sort', name: 'At the door', instruction: 'Listen to each phrase. Put it under “Arriving” if it’s a greeting and under “Leaving” if it’s a goodbye.', ...door } },
      ],
    },
    {
      id: 'badges', title: 'First name and surname',
      blocks: [
        { p: 'A blank badge lies on the desk. A visitor asks, Що це? (“What’s this?”). Andrii explains that it’s for people who aren’t on the list. The badge has two empty lines.' },
        { table: [['**ім’я́**', 'first name'], ['**прі́звище**', 'surname']] },
        { p: 'The visitor writes a first name, stops and asks, А ще? (“And what else?”). Andrii points to the second line, the one for the surname.' },
        { p: 'Then the woman with the round glasses reads Nina’s badge and laughs. Я теж Ні́на! (“I’m Nina too!”). She picks up the other badge from the desk, Ні́на Ме́льник. Now the two Ninas have met. The word теж means “too”.' },
        { pictures: [ninas] },
        { heading: 'A badge by hand' },
        { p: 'Handwriting and italics share some letter shapes. In print Nina’s badge says **Ні́на Ковале́нко**. In italics that’s *Ніна Коваленко*. By hand it looks like this.' },
        { scene: handwritten },
        { p: 'Badges and forms don’t all look the same. Some start with the first name, others with the surname.' },
        { exercise: { kind: 'quiz', name: 'Two kinds of badge', instruction: 'Take a piece of paper and make your own badge by hand, with your first name on the top line and your surname below. You can copy Nina’s if you like. Then look at the line each arrow points to. Is it a first name or a surname?', questions: badges } },
      ],
    },
    {
      id: 'photograph', title: 'Who’s in the photograph?',
      blocks: [
        { p: 'A photograph from last year’s course hangs behind the desk. It shows a woman, жі́нка, and a man, чолові́к. A new visitor asks who they are, and Nina already knows both names.' },
        { pictures: [couple] },
        { table: rows([['Nina', 'yii-olena'], ['Nina', 'yoho-andrii-nina']]) },
        { p: 'Is Andrii a friend of Olena’s? She could give one of two answers.' },
        { table: [
          ['Це мій друг.', lines['tse-mii-druh'].en],
          ['Це мій знайо́мий.', lines['tse-mii-znaiomyi'].en],
        ] },
        { p: 'Olena chooses the second, because she only knows Andrii from the course. Then he says the same about her.' },
        talk('people-you-know'),
        { p: 'Two words change when he talks about a woman. **Мій** becomes **моя́**, and **знайо́мий** becomes **знайо́ма**.' },
        { p: 'There was no time to chat at the desk, so Olena now introduces Nina to Andrii.' },
        talk('glad'),
        { p: 'When a man says he’s glad, the word is **ра́дий**.' },
        { exercise: { kind: 'match', name: 'People in the photograph', instruction: 'Tap a line, then tap what it tells you.', ...matched(captions) } },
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
        { list: [
          ...cards('vy', 'prizvyshche', 'ranok', 'vechir'), { ...sound('buvai-leda'), en: 'Bye (to one friend)' },
          ...cards('tezh', 'normalno', 'duzhe-pryiemno-zephyr'),
        ] },
        { heading: 'Words to understand' },
        { list: cards('znaiomyi', 'znaioma', 'radyi') },
        { heading: 'Words you’ve met again' },
        { list: cards('ty', 'imia', 'zhinka', 'cholovik', 'metro-word', 'restoran', 'more', 'ukraina', 'pryvit-leda', 'dobryi-den', 'do-pobachennia', 'yak-spravy-puck', 'diakuiu') },
        { table: [['**столи́ця**', 'capital city'], ['**Добра́ніч!**', 'Good night!']] },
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
      `UnconcernedCape reads ${reads('UnconcernedCape')}, and Andriana reads ${reads('andriana')}. Both recorded words for Lingua Libre ([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)). We trimmed the recordings and adjusted their volume.`,
      `Five computer-made voices from [Google Gemini](${gemini}) read the conversations and some of the words and sentences. Gacrux is Nina, Leda is Olena, and Puck is Andrii and the friend outside. Sulafat is the woman with the round glasses, and Zephyr is the visitor with the blank badge. Leda also reads single words and Nina’s badge.`,
      'Learn Ukrainian drew the pictures and the handwriting. We based the two people at the fence on [a painting](https://honchar.org.ua/collections/detail/2359) by Mariian Pryimak from Podillia. We based the rooster beside the clock on [a watercolour](https://honchar.org.ua/collections/detail/2952) by Nadiia Bilokin from Petrykivka. Both originals are in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
