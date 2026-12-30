import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { clubPhoto, cover, fields, handwritten } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const nazarVoice = 'Achird';
const olhaVoice = 'voice_h5mqoljvmpq9';
type Computer = typeof nazarVoice | typeof olhaVoice | 'Leda' | 'Puck';
/** `lesson` is the folder of the MP3. Only recordings by Anna Ohoiko that are public already come from other lessons. */
interface Recording { uk: string; en: string; voice: 'anna' | `computer-${Computer}`; source: string; lesson: string }
const ohoiko = (uk: string, en: string, page = 'ph-essential/', lesson = '10'): Recording => ({ uk, en, voice: 'anna', source: anna + page, lesson });
const line = (name: Computer, uk: string, en: string): Recording => ({ uk, en, voice: `computer-${name}`, source: gemini, lesson: '10' });

const lines = {
  // In print and italics the surname plays the word alone. The table and exercises name Olha’s cut explicitly.
  melnyk: line('Leda', 'Ме́льник', 'Melnyk'),
  // In print the learner hears Anna Ohoiko say it. The table at the desk names Olha’s cut.
  'duzhe-pryiemno': ohoiko('Ду́же приє́мно!', 'Nice to meet you!', 'ph-essential/', '01'),
  // One cut for each turn at the desk.
  'library-welcome': line(nazarVoice, 'До́брий ве́чір! Як вас зва́ти?', 'Good evening! What’s your name?'),
  'library-olha': line(olhaVoice, 'До́брий ве́чір! Мене́ зва́ти О́льга.', 'Good evening! My name is Olha.'),
  'library-surname': line(nazarVoice, 'А прі́звище?', 'And your surname?'),
  'library-melnyk': line(olhaVoice, 'Ме́льник.', 'Melnyk.'),
  'library-nazar': line(nazarVoice, 'О́льга Ме́льник? Я теж Ме́льник! Мене́ зва́ти Наза́р.', 'Olha Melnyk? I’m a Melnyk too! My name is Nazar.'),
  'library-nice': line(olhaVoice, 'Ду́же приє́мно!', 'Nice to meet you!'),
  // Independent readings for the list, the surname field and the photograph.
  olha: line('Leda', 'О́льга', 'Olha'),
  nazar: line('Leda', 'Наза́р', 'Nazar'),
  'surname-melnyk': line('Leda', 'Моє́ прі́звище — Ме́льник.', 'My surname is Melnyk.'),
  'yii-olha': line('Leda', 'Її́ зва́ти О́льга.', 'Her name is Olha.'),
  'yoho-nazar': line('Leda', 'Його́ зва́ти Наза́р.', 'His name is Nazar.'),
  // Practice prompts and examples.
  'normalno-diakuiu': line('Leda', 'Норма́льно, дя́кую!', 'Fine, thank you!'),
  'buvai-leda': line('Leda', 'Бува́й!', 'Bye!'),
  'yak-spravy-puck': line('Puck', 'Як спра́ви?', 'How are you?'),
  'tse-mii-druh': line('Leda', 'Це мій друг.', 'This is my friend.'),
  'tse-mii-znaiomyi': line('Leda', 'Це мій знайо́мий.', 'This is a man I know.'),
  'tse-moia-znaioma': line('Puck', 'Це моя́ знайо́ма.', 'This is a woman I know.'),
  'ya-radyi': line('Puck', 'Я ду́же ра́дий!', 'I’m very glad!'),
  pryvit: ohoiko('Приві́т!', 'Hi!', 'ph-essential/', '01'),
  'yak-tebe-zvaty': ohoiko('Як тебе́ зва́ти?', 'What’s your name?', 'episode3/', '04'),
  'yak-vas-zvaty': ohoiko('Як вас зва́ти?', 'What’s your name?', 'ph-essential/', '01'),
  'shcho-tse': ohoiko('Що це?', 'What’s this?', 'useful-ukrainian-questions/'),
  'a-shche': line('Leda', 'А ще?', 'And what else?'),
  dobranich: line('Leda', 'Добра́ніч!', 'Good night!'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!'),
  'dobroho-ranku': ohoiko('До́брого ра́нку!', 'Good morning!'),
  'dobryi-den': ohoiko('До́брий день!', 'Hello! Good afternoon!', 'ph-essential/', '01'),
  'dobryi-vechir': ohoiko('До́брий ве́чір!', 'Good evening!'),
  'do-pobachennia': ohoiko('До поба́чення!', 'Goodbye!'),
  'mene-zvaty': ohoiko('Мене́ зва́ти …', 'My name is …', 'ph-essential/', '01'),
  // The learner’s line in the informal conversation with Anna Ohoiko.
  'you-give-name': line('Puck', 'Мене́ зва́ти …', 'My name is …'),
  ya: ohoiko('я', 'I', 'ph-essential/', '01'),
  vin: ohoiko('він', 'he', 'ph-essential/', '03'),
  vona: ohoiko('вона́', 'she', 'ph-essential/', '01'),
  ty: ohoiko('ти', 'you (one friend)'),
  vy: ohoiko('ви', 'you (politely, or more than one person)'),
  tebe: line('Leda', 'тебе́', 'you, your (one friend)'),
  vas: line('Leda', 'вас', 'you, your (politely, or more than one person)'),
  mene: line('Leda', 'мене́', 'me, my'),
  yoho: ohoiko('його́', 'him, his'),
  yii: ohoiko('її́', 'her'),
  mii: ohoiko('мій', 'my', 'ph-essential/', '08'),
  moia: line('Leda', 'моя́', 'my'),
  ranok: ohoiko('ра́нок', 'morning'),
  ranku: line('Leda', 'ра́нку', 'morning (in the greeting)'),
  vechir: ohoiko('ве́чір', 'evening'),
  dobryi: ohoiko('до́брий', 'good', 'adjectives-and-adverbs/'),
  dobroho: line('Leda', 'до́брого', 'good (in the morning greeting)'),
  normalno: line('Leda', 'норма́льно', 'fine'),
  imia: ohoiko('ім’я́', 'first name', 'plural-of-ukrainian-nouns-special-forms/'),
  prizvyshche: line('Leda', 'прі́звище', 'surname'),
  tezh: line('Leda', 'теж', 'too'),
  zhinka: ohoiko('жі́нка', 'woman', 'ph-legal/'),
  cholovik: ohoiko('чолові́к', 'man'),
  znaiomyi: line('Leda', 'знайо́мий', 'a man you know'),
  znaioma: line('Leda', 'знайо́ма', 'a woman you know'),
  radyi: ohoiko('ра́дий', 'glad (said by a man)', 'ph-feelings/'),
  'metro-word': line('Leda', 'метро́', 'metro'),
  restoran: ohoiko('рестора́н', 'restaurant', 'ph-places/', '01'),
  ukraina: line('Leda', 'Украї́на', 'Ukraine'),
  more: line('Leda', 'мо́ре', 'sea'),
  stolytsia: line('Leda', 'столи́ця', 'capital city'),
} satisfies Record<string, Recording>;
type Key = keyof typeof lines;
const url = (key: Key) => `/audio/a1/lesson-${lines[key].lesson}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: lines[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: lines[key].en }));
const urls = (keys: Key[]) => Object.fromEntries(keys.map(key => [lines[key].uk, url(key)]));
const sounds = Object.fromEntries((Object.keys(lines) as Key[]).map(key => [key, sound(key)]));

const library = [
  ['Nazar', 'library-welcome'],
  ['Olha', 'library-olha'],
  ['Nazar', 'library-surname'],
  ['Olha', 'library-melnyk'],
  ['Nazar', 'library-nazar'],
  ['Olha', 'library-nice'],
] as const;
const whole = 'conversation-lesson-10-library';
const spoken = library.map(([, key]) => lines[key].uk).join(' ');
const row = (speaker: string, key: Key) => [speaker, `{${key}}`, lines[key].en];
export const recordings: Record<Key, Recording> & Record<string, { uk: string; voice: string; source: string }> = {
  ...lines,
  [whole]: { uk: spoken, voice: `computer-${nazarVoice} and computer-${olhaVoice}`, source: gemini },
};

type Pair = [Key, string, string];
const welcome: Pair[] = [
  ['library-welcome', 'greets a guest and asks for a name', 'Nazar greets the guest and asks what she’s called.'],
  ['library-olha', 'gives her first name', 'Olha returns the greeting and introduces herself.'],
  ['library-surname', 'asks for a surname', 'The word прі́звище tells you which part of the name is missing.'],
  ['library-melnyk', 'gives her surname', 'Melnyk is the name that lets Nazar tick the right line.'],
  ['library-nice', 'is pleased to meet someone', 'Olha says this when she learns Nazar’s name.'],
];
const matched = (pairs: Pair[]) => ({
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
  ask('A librarian you’ve never met.', 'vy',
    ['ви', 'You’re being polite to someone new.'], [['ти', 'That would be informal. You’ve just met.']]),
  ask('Your friend’s little son.', 'ty',
    ['ти', 'You’re talking to one child.'], [['ви', 'That would sound very formal here.']]),
  ask('Two close friends together.', 'vy',
    ['ви', 'You’re talking to both friends at once.'], [['ти', 'That would address just one friend.']]),
  ask('One close friend.', 'ty',
    ['ти', 'Just one friend this time.'], [['ви', 'That would keep things formal between friends.']]),
];

function gap(sentence: string, answer: string, reasons: Record<string, string>, key?: Key): FillInQuestionProps {
  return {
    sentence, answer, options: Object.keys(reasons), optionWhy: Object.values(reasons),
    mode: 'form-choice', sound: key && sound(key),
  };
}
const byEar = [
  gap('До́брий ве́чір! Як ___ зва́ти?', 'вас', {
    'тебе́': 'That’s the friendly question.', 'вас': 'Nazar asks politely.',
  }, 'library-welcome'),
  gap('Як ___ зва́ти?', 'тебе́', {
    'тебе́': 'Anna uses the friendly form.', 'вас': 'Listen again for the two syllables.',
  }, 'yak-tebe-zvaty'),
  gap('О́льга Ме́льник? Я теж Ме́льник! ___ зва́ти Наза́р.', 'Мене́', {
    'Тебе́': 'That would mean “Your name is Nazar.”', 'Мене́': 'Nazar gives his own name.',
  }, 'library-nazar'),
  gap('Як ___ зва́ти?', 'вас', {
    'тебе́': 'Listen again for a single syllable.', 'вас': 'You heard the polite question.',
  }, 'yak-vas-zvaty'),
];
const whose = [
  gap('Це жі́нка. — ___ зва́ти О́льга.', 'Її́', {
    'Її́': 'You’re giving her name.', 'Його́': 'That would give his name.', 'Мене́': 'That would give your own name.',
  }),
  gap('Це чолові́к. — ___ зва́ти Наза́р.', 'Його́', {
    'Мене́': 'That would give your own name.', 'Його́': 'You’re giving his name.', 'Її́': 'That would give her name.',
  }),
  gap('Olha introduces herself — До́брий ве́чір! ___ зва́ти О́льга.', 'Мене́', {
    'Її́': 'That would mean “Her name is Olha.”', 'Мене́': 'Olha gives her own name.',
  }),
  gap('You ask a friend’s child — Як ___ зва́ти?', 'тебе́', {
    'тебе́': 'You’re speaking to one child.', 'вас': 'That would sound very formal here.',
  }),
  gap('You greet a new neighbour politely — Як ___ зва́ти?', 'вас', {
    'тебе́': 'That would be informal.', 'вас': 'This is the polite question.',
  }),
];
const door = {
  groups: {
    'Приві́т! · Arriving': [
      { text: lines['dobroho-ranku'].uk, why: 'This greeting is for the morning.' },
      { text: lines['dobryi-den'].uk, why: 'This is a polite hello during the day.' },
      { text: lines['dobryi-vechir'].uk, why: 'Nazar says this when Olha comes in.' },
      { text: lines.pryvit.uk, why: 'This is how friends say hello.' },
    ],
    'До поба́чення! · Leaving': [
      { text: lines['buvai-leda'].uk, why: 'You say this to a friend on the way out.' },
      { text: lines['do-pobachennia'].uk, why: 'This is a polite goodbye.' },
    ],
  },
  sounds: urls(['dobroho-ranku', 'dobryi-den', 'dobryi-vechir', 'pryvit', 'buvai-leda', 'do-pobachennia']),
};
const field = (question: string, key: 'imia' | 'prizvyshche', right: string, wrong: string, image: LessonPicture) =>
  ask(question, key, [lines[key].uk, right], [[lines[key === 'imia' ? 'prizvyshche' : 'imia'].uk, wrong]], image);
const badges = [
  field('Which field does the arrow mark on Olha’s badge?', 'prizvyshche', 'Ме́льник is her surname.', 'Her first name is on the line above.', fields.nameFirst(1)),
  field('What’s on the bottom line of Nazar’s badge?', 'imia', 'Наза́р is a first name. It comes second here.', 'The surname is on the line above.', fields.surnameFirst(1)),
  field('Which field comes first on Nazar’s badge?', 'prizvyshche', 'Ме́льник is his surname too.', 'His first name is on the line below.', fields.surnameFirst(0)),
  field('What’s on the top line of Olha’s badge?', 'imia', 'О́льга is her first name.', 'Her surname comes second here.', fields.nameFirst(0)),
];
const turns = ['library-surname', 'library-welcome', 'library-melnyk', 'library-olha'] as const;
const desk = {
  items: turns.map(key => lines[key].uk),
  correct_order: [1, 3, 0, 2],
  explanation: 'Nazar asks for a name. Olha gives her first name. Two entries begin that way, so he asks for her surname and she supplies it.',
  sounds: urls([...turns]),
};
export const keyboard = [['й', 'у', 'е', 'н', 'р', 'ч'], ['і', 'в', 'а', 'о', 'л', 'к'], ['я', 'м', 'и', 'т', 'ь', 'б']];
const typed = (['vechir', 'vy', 'ranok'] as const).map(key => ({
  prompt: { vechir: 'Evening', vy: '“You” for a stranger', ranok: 'Morning' }[key], answers: [lines[key].uk.replace('́', '')], sound: sound(key),
}));
const atTheDesk = [
  ask('It’s evening. Greet an older man you don’t know.', 'dobryi-vechir',
    [lines['dobryi-vechir'].uk, 'A polite greeting for the evening.'], [
      [lines.pryvit.uk, 'That’s a friendly hello for someone you know.'], [lines['buvai-leda'].uk, 'That’s a goodbye.'],
    ]),
  ask('You want to know his name.', 'yak-vas-zvaty',
    [lines['yak-vas-zvaty'].uk, 'You’re asking politely.'], [
      [lines['yak-tebe-zvaty'].uk, 'That’s the informal question.'], [lines['yak-spravy-puck'].uk, 'That asks how he is.'],
    ]),
  ask('He says “А прі́звище?” What does he want to know?', 'library-surname',
    ['your surname', 'You can answer with just your surname.'], [
      ['your first name', 'That’s the other line on your badge.'], ['how you are', 'He wants a name for his list.'],
    ]),
  ask('You leave. Say goodbye to him.', 'do-pobachennia',
    [lines['do-pobachennia'].uk, 'A polite goodbye at any time of day.'], [
      [lines['buvai-leda'].uk, 'That’s for someone you call ти.'], [lines['dobryi-vechir'].uk, 'That’s a greeting.'],
    ]),
];
export const exercises = { welcome: matched(welcome), who, byEar, whose, badges, door, desk, typed, atTheDesk };

const goal = 'After this lesson you can ask for a first name and a surname, choose between polite and friendly “you”, and say what somebody else is called.';

export const lesson: Lesson = {
  number: 10,
  title: 'What is your name?',
  everyWordAloud: true,
  linesFirst: true,
  description: goal,
  sounds: {
    ...sounds,
    povtorit: { text: 'Повторі́ть', url: '/audio/a1/lesson-06/povtorit.mp3' },
  },
  cover: {
    scene: cover,
    lead: '{yak-vas-zvaty}',
    text: [goal],
  },
  parts: [
    {
      id: 'main-text', title: 'At the library desk',
      blocks: [
        { p: 'Olha has come to a library club in Kyiv for the first time. Nazar is at the desk, and there are two Olhas on his list.' },
        {
          table: library.map(([speaker, key]) => row(speaker, key)),
          conversation: { url: `/audio/a1/lesson-10/${whole}.mp3`, text: spoken },
        },
        { p: '**Прі́звище** means “surname”. Put **А** in front to ask a follow-up question.' },
        { p: '**Теж** means “too”. Here the surname {melnyk} is the same for a woman and a man.' },
        { exercise: { kind: 'match', name: 'What did you hear?', instruction: 'Match each line to what the speaker does.', ...exercises.welcome } },
      ],
    },
    {
      id: 'two-questions', title: 'Ти · ви — Two words for “you”',
      blocks: [
        { head: ['Сло́во', 'To say “you”', 'Як … зва́ти?'], table: [
          ['**ти**', 'to one friend, a child or someone in the family', '{yak-tebe-zvaty}'],
          ['**ви**', 'to one person politely, or to two or more people', '{yak-vas-zvaty}'],
        ] },
        { p: 'The answer is the same both times. Start with {mene-zvaty}' },
        { p: 'Nazar and Olha have just met, so he says **вас**. Two people your age at a party would probably say **тебе́**.' },
        { table: [
          row('Anna', 'pryvit'),
          row('Anna', 'yak-tebe-zvaty'),
          row('You', 'you-give-name'),
          row('Anna', 'duzhe-pryiemno'),
        ] },
        { exercise: { kind: 'quiz', name: 'Ти / ви?', instruction: 'Choose the word for “you” in each situation.', questions: who } },
        { exercise: { kind: 'fill-in', name: 'Тебе́ · вас · мене́ — Listen for “you” and “me”', instruction: 'Listen and choose the missing word.', items: byEar } },
      ],
    },
    {
      id: 'photograph', title: 'Його́ зва́ти…, її́ зва́ти… — His name, her name',
      blocks: [
        { pictures: [clubPhoto] },
        { head: ['Listen', 'English'], table: [
          ['{yii-olha}', 'Her name is Olha.'],
          ['{yoho-nazar}', 'His name is Nazar.'],
        ] },
        { p: 'The first word tells you whose name comes next. Here are all five forms.' },
        { head: ['Хто?', '… зва́ти'], table: [
          ['{ya}', '**мене́**'], ['{ty}', '**тебе́**'], ['{vin}', '**його́**'], ['{vona}', '**її́**'], ['{vy}', '**вас**'],
        ] },
        { exercise: { kind: 'fill-in', name: 'Whose name?', instruction: 'Look at the picture or the person named and choose the missing word.', items: whose } },
      ],
    },
    {
      id: 'badges', title: 'Ім’я́ · прі́звище — First name and surname',
      blocks: [
        { head: ['Ukrainian', 'English'], table: [
          ['**ім’я́**', 'first name, like **О́льга**'],
          ['**прі́звище**', 'surname, like {melnyk}'],
          ['{surname-melnyk}', 'My surname is Melnyk.'],
        ] },
        { p: 'On a form, either one can come first.' },
        { exercise: { kind: 'quiz', name: 'Which line is it?', instruction: 'Choose the word for the line with the arrow.', questions: badges } },
        { heading: 'By hand' },
        { p: 'Copy Olha’s badge with *Ольга* above *Мельник*. Then write your own first name and surname in Ukrainian letters.' },
        { scene: handwritten },
      ],
    },
    {
      id: 'greetings', title: 'Ра́нок · день · ве́чір — From morning to night',
      blocks: [
        { head: ['Listen', 'English'], table: [
          ['{dobroho-ranku}', 'Good morning! (**ра́нок** means “morning”)'],
          ['{dobryi-den}', 'Hello! Good afternoon!'],
          ['{dobryi-vechir}', 'Good evening! (**ве́чір** means “evening”)'],
          ['{yak-spravy-puck} — {normalno-diakuiu}', 'How are you? — Fine, thank you!'],
          ['{buvai-leda}', 'Bye! (to one person you call **ти**)'],
          ['{do-pobachennia}', 'Goodbye! (to anyone)'],
          ['{dobranich}', 'Good night! (at bedtime)'],
        ] },
        { p: 'Learn До́брого ра́нку! as one phrase. Both words have a different ending here.' },
        { exercise: { kind: 'sort', name: 'Приві́т! / До поба́чення!', instruction: 'Listen to each phrase. Would you say it as you arrive or as you leave?', ...door } },
      ],
    },
    {
      id: 'desk-again', title: 'Your turn at the desk',
      blocks: [
        { exercise: { kind: 'order', name: 'Put it in order', instruction: 'Tap the first four lines of the conversation in order.', ...desk } },
        { exercise: { kind: 'type', name: 'Three words by ear', instruction: 'Type the word you hear without the stress mark.', items: typed, rows: keyboard } },
        { exercise: { kind: 'quiz', name: 'What do you say?', instruction: 'Read the situation and choose. Say each Ukrainian answer aloud, play it, and repeat (Повторі́ть!).', questions: atTheDesk } },
      ],
    },
    {
      id: 'words', title: 'Words',
      blocks: [
        { heading: 'To use' },
        { list: cards('vy', 'prizvyshche', 'ranok', 'vechir', 'buvai-leda', 'tezh', 'normalno', 'duzhe-pryiemno') },
        { heading: 'Met again' },
        { list: cards('ty', 'vin', 'vona', 'imia', 'zhinka', 'cholovik', 'pryvit', 'dobryi-den', 'yak-spravy-puck', 'diakuiu', 'do-pobachennia', 'dobranich') },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) asks your name. Her recordings come from [introducing yourself](${anna}episode3/), [essential words and phrases](${anna}ph-essential/), [personal details](${anna}ph-legal/) and [plural nouns](${anna}plural-of-ukrainian-nouns-special-forms/).`,
      `The four computer-made voices are from [Google Gemini](${gemini}). ${nazarVoice} plays Nazar, and Olha has a voice made for this course. Leda and Puck read the other examples and practice lines.`,
      'Learn Ukrainian drew the pictures and the handwriting. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
