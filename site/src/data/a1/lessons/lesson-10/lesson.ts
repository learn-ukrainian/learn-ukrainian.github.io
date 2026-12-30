import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { clubPhoto, cover, fields, handwritten, tiles } from './pictures';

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
  // The learner’s line at the table. Anna Ohoiko is the partner there.
  'you-give-name': line('Puck', 'Мене́ зва́ти …', 'My name is …'),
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
  ask('You meet the librarian for the first time and want to be polite.', 'vy',
    ['ви', 'This is the polite way to address one adult.'], [['ти', 'That would be informal. You’ve just met.']]),
  ask('You and your partner have agreed to be informal. You ask her name.', 'ty',
    ['ти', 'You’re speaking informally to one person.'], [['ви', 'That would keep the question formal.']]),
  ask('You ask two close friends a question together.', 'vy',
    ['ви', 'Even with friends, you need the plural for two people.'], [['ти', 'That would address just one friend.']]),
  ask('You turn to just one of those friends for a chat. You always speak informally.', 'ty',
    ['ти', 'Now you’re talking to one friend.'], [['ви', 'You’re no longer talking to both of them.']]),
];
function gap(sentence: string, key: Key, answer: string, reasons: Record<string, string>): FillInQuestionProps {
  return { sentence, answer, sound: sound(key), options: Object.keys(reasons), optionWhy: Object.values(reasons), mode: 'form-choice' };
}
const moments = [
  gap('Як ___ зва́ти?', 'yak-tebe-zvaty', 'тебе́', {
    'тебе́': 'Your partner uses the informal question for one person.', 'вас': 'This would be polite or plural. You two agreed to be informal.',
  }),
  gap('До́брий ве́чір! Як ___ зва́ти?', 'library-welcome', 'вас', {
    'тебе́': 'That’s the informal question. Nazar has just met this guest.', 'вас': 'He’s asking a stranger politely.',
  }),
  gap('До́брий ве́чір! ___ зва́ти О́льга.', 'library-olha', 'Мене́', {
    'Її́': 'That would mean “Her name is Olha.”', 'Мене́': 'Olha gives her own name.', 'Тебе́': 'That would mean “Your name is Olha.”',
  }),
  gap('___ зва́ти Наза́р.', 'yoho-nazar', 'Його́', {
    'Мене́': 'You’d be giving your own name.', 'Його́': 'You’re telling someone the man’s name, Nazar.', 'Вас': 'That would tell the listener their own name.',
  }),
  gap('___ зва́ти О́льга.', 'yii-olha', 'Її́', {
    'Мене́': 'That would introduce you as Olha.', 'Вас': 'That would tell the listener their own name.', 'Її́': 'You’re giving the name of the woman in the picture.',
  }),
];
const door = {
  groups: {
    Arriving: [
      { text: lines['dobroho-ranku'].uk, why: 'This greeting is for the morning.' },
      { text: lines['dobryi-den'].uk, why: 'This is a polite hello during the day.' },
      { text: lines['dobryi-vechir'].uk, why: 'Nazar says this when Olha comes in.' },
      { text: lines.pryvit.uk, why: 'This is how friends say hello.' },
    ],
    Leaving: [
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
const captions: Pair[] = [
  ['yii-olha', 'the woman’s first name', 'Її́ introduces her name, Olha.'],
  ['yoho-nazar', 'the man’s first name', 'Його́ introduces his name, Nazar.'],
  ['tse-mii-znaiomyi', 'that the speaker knows a man', 'Знайо́мий tells you he’s an acquaintance.'],
  ['ya-radyi', 'how the speaker feels', 'The man says he’s glad.'],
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
const goodbye = [
  ask('You’re leaving. Which farewell can you say to one friend?', 'buvai-leda', [lines['buvai-leda'].uk, 'It’s short and friendly, and it’s for one person.'], [
    [lines['yak-spravy-puck'].uk, 'That’s a question for the start of a chat.'], [lines.pryvit.uk, 'That’s hello, and you’re on your way out.'],
  ]),
  ask('You met Nazar tonight. You say goodbye politely.', 'do-pobachennia', [lines['do-pobachennia'].uk, 'It’s polite and works at any time of day.'], [
    [lines['dobryi-vechir'].uk, 'That’s a greeting. You’re on your way out.'], [lines['buvai-leda'].uk, 'That’s for one friend, and you’ve only just met Nazar.'],
  ]),
];
export const exercises = { welcome: matched(welcome), who, moments, door, badges, captions: matched(captions), desk, typed, goodbye };

const bookmark = (image: LessonPicture, key: Key) => ({ ...image, caption: `{${key}} — ${lines[key].en}` });

const listed = new Intl.ListFormat('en-GB');
/** Anna Ohoiko’s pages, by the last part of their address. */
const annaPages: Record<string, string> = {
  'ph-essential/': 'essential words and phrases', 'ph-places/': 'places', 'ph-legal/': 'personal details', 'ph-feelings/': 'feelings',
  'adjectives-and-adverbs/': 'adjectives and adverbs', 'plural-of-ukrainian-nouns-special-forms/': 'plural nouns', 'useful-ukrainian-questions/': 'useful questions',
  'episode3/': 'introducing yourself',
};
const annaReads = listed.format(Object.entries(annaPages).map(([page, name]) => {
  const words = Object.values<Recording>(lines).filter(({ source }) => source === anna + page).map(({ en }) => `“${en.replace(/ \(.*\)$/, '').replace(/\.$/, '')}”`);
  return `[${name}](${anna}${page}) (${listed.format([...new Set(words)])})`;
}));

export const lesson: Lesson = {
  number: 10,
  title: 'What is your name?',
  subtitle: 'Two names on a guest list',
  everyWordAloud: true,
  linesFirst: true,
  description: 'Ask for a name politely or informally, give your first name and surname, and tell someone who’s in a photograph.',
  sounds,
  cover: {
    scene: cover,
    lead: 'It’s evening at a library in Kyiv. Olha has come to her first club meeting.',
    text: [
      'Nazar is at the desk with the guest list. He and Olha have never met. As she walks in, he picks up his pencil.',
      'Tonight you’ll learn to ask for a name, give your own and introduce somebody else.',
    ],
  },
  parts: [
    {
      id: 'main-text', title: 'At the library desk',
      blocks: [
        { p: 'Two entries begin with **О́льга** (Olha). Which one should **Наза́р** (Nazar) tick?' },
        { p: 'His greeting is До́брий ве́чір! (“Good evening!”). To tell the two guests apart he needs a **прі́звище** (“surname”). **Теж** means “too”.' },
        { p: 'When you meet someone, Ду́же приє́мно! means “Nice to meet you!”' },
        {
          table: library.map(([speaker, key]) => row(speaker, key)),
          conversation: { url: `/audio/a1/lesson-10/${whole}.mp3`, text: spoken },
        },
        { p: 'Nazar ticks the line with {melnyk} (Melnyk). It’s his surname too, though the two aren’t related.' },
        { exercise: { kind: 'match', name: 'What did you hear?', instruction: 'Match each line to what the speaker does. Then play Nazar’s last turn. Say the part that means “I’m a Melnyk too!”', ...exercises.welcome } },
      ],
    },
    {
      id: 'two-questions', title: 'A place at the table',
      blocks: [
        { p: 'At the desk, Olha and Nazar are strangers. At your table, everyone has agreed to be informal.' },
        { p: 'Your partner folds a place card in half. She needs a name to write on it. The third line is yours.' },
        { table: [
          row('Partner', 'pryvit'),
          row('Partner', 'yak-tebe-zvaty'),
          row('You', 'you-give-name'),
          row('Partner', 'duzhe-pryiemno'),
        ] },
        { p: 'Now it’s your turn to fill in her card. Which question will you ask?' },
        { table: [
          ['Як вас зва́ти?', 'Nazar asks Olha politely at the desk.'],
          ['Як тебе́ зва́ти?', 'You ask your partner informally at the table.'],
        ] },
        { p: 'Ukrainian has two words for “you”. In the name question, **ви** becomes **вас** and **ти** becomes **тебе́**. Your answer starts the same in both situations. In Мене́ зва́ти … the first word, **мене́**, means “me”. You don’t need a word for “is”.' },
        { table: [
          ['**ти**', 'one person you speak to informally, such as a close friend'],
          ['**ви**', 'one person you address politely, or two or more people, even friends'],
        ] },
        { exercise: { kind: 'quiz', name: 'Which “you”?', instruction: 'Choose the word for “you” in each situation. Then ask for your partner’s name aloud and give your own.', questions: who } },
      ],
    },
    {
      id: 'photograph', title: 'Two Melnyks in one picture',
      blocks: [
        { p: 'Someone at the club took a picture at the desk. A member is writing a caption. So far all she has is “Melnyk and Melnyk”. You can help her with the first names.' },
        { pictures: [clubPhoto] },
        { p: 'The woman, **жі́нка**, has a green notebook. The man, **чолові́к**, has the list. Here **її́** refers to her and **його́** to him.' },
        { table: [
          ['Її́ зва́ти О́льга.', 'Her name is Olha.'],
          ['Його́ зва́ти Наза́р.', 'His name is Nazar.'],
        ] },
        { p: 'Can you give both names without looking?' },
        { heading: 'Whose name?' },
        { table: [
          ['1', 'Your partner asks your name at the table where you’ve agreed to be informal.'],
          ['2', 'Nazar asks a guest’s name politely.'],
          ['3', 'Olha introduces herself.'],
          ['4', 'You name the man in the photo.'],
          ['5', 'You name the woman in the photo.'],
        ] },
        { exercise: { kind: 'fill-in', name: 'Five lines from the club', instruction: 'Follow situations 1 to 5 above. Choose the missing word, then listen to the complete line and say it aloud.', items: moments } },
      ],
    },
    {
      id: 'greetings', title: 'Coming and going',
      blocks: [
        { p: 'If you came to the library earlier, what would change in Nazar’s greeting?' },
        { scene: scene('morning-clock') },
        { table: [
          ['До́брого ра́нку!', 'Good morning!'],
          ['До́брий день!', 'Hello! Good afternoon!'],
          ['До́брий ве́чір!', 'Good evening!'],
        ] },
        { words: cards('ranok', 'vechir') },
        { p: 'In the morning greeting, both words change. **До́брий** becomes **до́брого** and **ра́нок** becomes **ра́нку**. It helps to learn the greeting as one phrase.' },
        { p: 'A friend might greet you with Приві́т! (“Hi!”) and ask Як спра́ви? (“How are you?”). Here **норма́льно** means “fine”. A short answer is Норма́льно, дя́кую! (“Fine, thank you!”).' },
        { p: 'On the way out, Бува́й! (“Bye!”) is for one person you call **ти**. До поба́чення! (“Goodbye!”) works for anyone, including a whole group. When it’s time for bed, there’s Добра́ніч! (“Good night!”).' },
        { exercise: { kind: 'sort', name: 'At the door', instruction: 'Tap each phrase to hear it, then choose its group. Sort the greetings under “Arriving” and the goodbyes under “Leaving”.', ...door } },
      ],
    },
    {
      id: 'badges', title: 'First name and surname',
      blocks: [
        { p: 'A guest picks up a blank card and asks Що це? (“What’s this?”). It’s a name badge. She writes her first name, then asks А ще? (“And what else?”). The second line is for her surname.' },
        { table: [
          ['**ім’я́**', 'first name, e.g. **О́льга**'],
          ['**прі́звище**', 'surname, e.g. {melnyk}'],
        ] },
        { p: 'At the desk, Olha gave just her surname. You can also give a full answer.' },
        { table: [['Моє́ прі́звище — Ме́льник.', 'My surname is Melnyk.']] },
        { heading: 'A badge by hand' },
        { p: 'In print the two lines read **О́льга** and **Ме́льник**. In italics, *Ольга* and *Мельник* share some letter shapes with handwriting. Both names have a soft sign after the same letter.' },
        { scene: handwritten },
        { p: 'On a form, either **ім’я́** or **прі́звище** can come first. The same goes for badges.' },
        { exercise: { kind: 'quiz', name: 'Two layouts', instruction: 'Choose the label for the line marked by the arrow. Then write your own badge by hand, first name above surname. You can copy Olha’s to practise.', questions: badges } },
      ],
    },
    {
      id: 'people', title: 'Someone you know',
      blocks: [
        { p: 'A friend asks about the man in the picture. Is he a friend of yours or just an acquaintance? For a man you know, the word is **знайо́мий**. For a woman, it’s **знайо́ма**.' },
        { table: [
          ['Це мій друг.', 'This is my friend.'],
          ['Це мій знайо́мий.', 'This is a man I know.'],
          ['Це моя́ знайо́ма.', 'This is a woman I know.'],
        ] },
        { p: 'The word for “my” changes too, from **мій** to **моя́**.' },
        { p: 'A man can use **ра́дий** to say he’s glad to meet you. Я ду́же ра́дий! means “I’m very glad!”' },
        { exercise: { kind: 'match', name: 'What does the speaker tell you?', instruction: 'Tap each line to hear it, then match it to the information it gives you.', ...exercises.captions } },
      ],
    },
    {
      id: 'desk-again', title: 'Your turn at the desk',
      blocks: [
        { p: 'This time you’re the next guest on the list. Nazar has his pencil ready.' },
        { exercise: { kind: 'order', name: 'Two questions, two answers', instruction: 'Rebuild the first four turns at the desk. Then answer both questions aloud with your own first name and surname. Change sides and ask a new guest politely.', ...desk } },
        { exercise: { kind: 'type', name: 'Three words by ear', instruction: 'Play each recording and type the word you hear. Leave out the stress mark.', items: typed, rows: keyboard } },
      ],
    },
    {
      id: 'words', title: 'Words from the evening',
      blocks: [
        { heading: 'Words to use' },
        { list: [
          ...cards('vy', 'prizvyshche', 'ranok', 'vechir'), { ...sound('buvai-leda'), en: 'Bye (to one friend)' },
          ...cards('tezh', 'normalno', 'duzhe-pryiemno'),
        ] },
        { heading: 'Words to understand' },
        { list: cards('znaiomyi', 'znaioma', 'radyi') },
        { heading: 'Words you’ve met again' },
        { list: cards('ty', 'imia', 'zhinka', 'cholovik', 'pryvit', 'dobryi-den', 'do-pobachennia', 'yak-spravy-puck', 'diakuiu', 'dobranich') },
        { heading: 'A bookmark for the notebook' },
        { p: 'The library has a tray of illustrated bookmarks. Olha slips the one with the boat into her green notebook.' },
        { pictures: [
          bookmark(tiles.capital, 'stolytsia'), bookmark(tiles.country, 'ukraina'), bookmark(tiles.metro, 'metro-word'),
          bookmark(tiles.restaurant, 'restoran'), bookmark(tiles.sea, 'more'),
        ] },
        { p: 'On her way out, Olha stops at the desk to say goodbye. This time Nazar looks up and smiles without checking the list.' },
        { exercise: { kind: 'quiz', name: 'Two goodbyes', instruction: 'Choose a farewell for each person. Then say goodbye to Nazar as Olha would.', questions: goodbye } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) is your partner at the table. She also reads words and phrases from her pages on ${annaReads}.`,
      `The four computer-made voices are from [Google Gemini](${gemini}). ${nazarVoice} plays Nazar, and Olha has a voice made for this course. Leda and Puck read the other examples and practice lines.`,
      'Learn Ukrainian drew the pictures and the handwriting. The rooster by the clock is based on [a watercolour](https://honchar.org.ua/collections/detail/2952) by Nadiia Bilokin from Petrykivka in the Ivan Honchar Museum in Kyiv. Our drawings are free to share ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
