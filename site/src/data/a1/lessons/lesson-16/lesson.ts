import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { cover, desk, ear, follow, hidden, page, pencilCue, prompts, readingSpeeds, reveal, roles } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('́', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const commons = (uk: string, en: string, voice = 'halia') =>
  ({ uk, en, voice, source: 'https://commons.wikimedia.org/wiki/File:Uk-' + bare(uk) + '.ogg' });
const google = (name: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });
const leda = google('Leda');
const zephyr = google('Zephyr');

export const recordings = {
  university: ohoiko('університе́т', 'university', 'ph-education'),
  check: leda('Чи це зо́шит?', 'Is this a notebook?'),
  here: leda('Він тут.', 'It’s here.'),
  please: ohoiko('будь ла́ска', 'please'),
  ruchka: ohoiko('ру́чка', 'pen', 'ph-education'),
  olivets: ohoiko('оліве́ць', 'pencil', 'ph-education'),
  slovnyk: ohoiko('словни́к', 'dictionary', 'ph-education'),
  pidruchnyk: ohoiko('підру́чник', 'textbook', 'ph-education'),
  number: commons('но́мер', 'number'),
  page: leda('Це впра́ва.', 'This is an exercise.'),
  start: leda('Слу́хайте, будь ла́ска.', 'Please listen.'),
  vybachte: ohoiko('Ви́бачте!', 'Excuse me! Sorry!'),
  askFirst: zephyr('Мо́жна запита́ти?', 'May I ask a question?'),
  goAhead: leda('Так, будь ла́ска.', 'Yes, go ahead.'),
  readQuestion: zephyr('Тре́ба чита́ти?', 'Do I need to read?'),
  correct: leda('Ні, тре́ба слу́хати.', 'No, you need to listen.'),
  listenAgain: leda('Тре́ба слу́хати.', 'You need to listen.'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!'),
  apology: zephyr('Проба́чте мені́!', 'I’m sorry!'),
  readNow: leda('Чита́йте, будь ла́ска!', 'Please read!'),
  reading: zephyr('Я чита́ю.', 'I’m reading.'),
  listening: zephyr('Я слу́хаю.', 'I’m listening.'),
  slowly: zephyr('Чита́йте пові́льно, будь ла́ска!', 'Please read slowly!'),
  what: zephyr('Скажі́ть, будь ла́ска, що це?', 'Please tell me, what’s this?'),
  ready: leda('Кажі́ть, я слу́хаю.', 'Go ahead, I’m listening.'),
  how: zephyr('Як це сказа́ти украї́нською?', 'How do you say this in Ukrainian?'),
  pen: zephyr('Це ру́чка.', 'It’s a pen.'),
  excuse: commons('ви́бачити', 'to excuse'),
  rozumity: ohoiko('розумі́ти', 'to understand'),
  permission: commons('мо́жна', 'may I, is it allowed'),
  ask: commons('запита́ти', 'to ask a question'),
  say: commons('сказа́ти', 'to say, to tell'),
  read: commons('чита́ти', 'to read'),
  listen: commons('слу́хати', 'to listen'),
  need: commons('тре́ба', 'it’s necessary'),
  znaty: ohoiko('зна́ти', 'to know'),
  kazaty: ohoiko('каза́ти', 'to say, to tell'),
  forgive: commons('проба́чити', 'to forgive'),
  slow: commons('пові́льно', 'slowly'),
  povtoryty: ohoiko('повтори́ти', 'to repeat', 'ph-language'),
  native: zephyr('Моя́ рі́дна мо́ва — англі́йська.', 'My native language is English.'),
  sorryNina: zephyr('Ви́бачте!', 'Excuse me! Sorry!'),
  lost: zephyr('Я не розумі́ю.', 'I don’t understand.'),
  repeat: zephyr('Повторі́ть, будь ла́ска!', 'Please say that again!'),
  thanksNina: zephyr('Дя́кую!', 'Thank you!'),
  unknown: zephyr('Я не зна́ю.', 'I don’t know.'),
  know: zephyr('Я зна́ю!', 'I know!'),
  eitherOne: zephyr('Зо́шит або́ словни́к, будь ла́ска.', 'A notebook or a dictionary, please.'),
  mayRepeat: zephyr('Мо́жна повтори́ти?', 'May I repeat it?'),
  listenShort: leda('Слу́хайте!', 'Listen!'),
  readShort: leda('Чита́йте!', 'Read!'),
};
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const url = (key: Key) => `/audio/a1/lesson-16/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: url(key) });
const byText = (items: Key[]) => Object.fromEntries(items.map(key => [uk(key), url(key)]));
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const turn = (speaker: string, key: Key) => [speaker, `{${key}}`, `“${recordings[key].en}”`];
const nina = (key: Key) => turn('Nina', key);
const mariia = (key: Key) => turn('Mariia', key);

function match(...items: [Key, string, string][]) {
  return {
    pairs: items.map(([key, right, why]) => ({ left: uk(key), right, why })),
    sounds: byText(items.map(([key]) => key)),
  };
}

const deskPairs = match(
  ['check', 'D', 'The notebook has a spiral binding and empty ruled pages.'],
  ['ruchka', 'C', 'The pen has a clip and a ballpoint.'],
  ['olivets', 'A', 'The sharpened pencil has an eraser at the other end.'],
  ['slovnyk', 'B', 'Alphabet tabs help you find a word in the dictionary.'],
  ['pidruchnyk', 'E', 'The textbook has a numbered exercise on its cover.'],
);
deskPairs.pairs.splice(3, 0, { left: 'кни́жка', right: 'F', why: 'The star marks the book of stories.' });
const actionPairs = match(
  ['reading', 'Nina • reading', 'Nina says what she’s doing as her finger moves along the line.'],
  ['start', 'Mariia • asking Nina to listen', 'Mariia wants Nina to hear the line she’s about to read.'],
  ['listening', 'Nina • listening', 'Nina says she’s listening while Mariia reads.'],
  ['readNow', 'Mariia • asking Nina to read', 'Mariia hands the reading over to Nina.'],
);
const middle: Key[] = ['readQuestion', 'askFirst', 'correct', 'goAhead'];

type Option = [Key, string];
function choose(question: string, right: Option, others: Option[], image?: LessonPicture) {
  const choices = [right, ...others];
  return {
    question, image,
    options: choices.map(([key]) => ({ text: uk(key), correct: key === right[0] })),
    optionWhy: choices.map(([, why]) => why),
    sounds: [sound(right[0])],
  };
}
const requests = [
  choose('You have a question about the exercise. How do you ask if you may put it to Mariia?',
    ['askFirst', 'You’re asking permission to ask a question.'],
    [['repeat', 'You’d hear the instruction again, but you still haven’t asked for a turn.']]),
  choose('You caught the number, but a door slammed just as Mariia said what to do. What gets you the same words again?',
    ['repeat', 'You’re asking Mariia to say the part you missed again.'],
    [['askFirst', 'Mariia would wait for your question. She wouldn’t yet know you missed a few words.']]),
  choose('Mariia said a new word. You’d like to hear her say it again.',
    ['repeat', 'It’s Mariia’s word you want to hear again.'],
    [['askFirst', 'That asks permission to put a question to Mariia. You want her to say the word again.']]),
  choose('The reading is over. You heard it all and have a question of your own. How do you ask permission?',
    ['askFirst', 'Mariia can now invite you to ask your question.'],
    [['repeat', 'This asks for another reading of something you already heard.']]),
];

function gap(key: Key, answer: string, why: string, other: string, otherWhy: string): FillInQuestionProps {
  return {
    mode: 'form-choice', sentence: uk(key).replace(answer, '___'), answer, options: [answer, other],
    optionWhy: [why, otherWhy], sound: sound(key),
  };
}
const gaps = [
  gap('askFirst', 'запита́ти', 'You want to ask a question about the exercise.', 'повтори́ти', 'You’d be asking if you could repeat something yourself.'),
  gap('slowly', 'пові́льно', 'The pause gives you time to follow the words.', 'мені́', 'You met this in the apology. It says nothing about speed.'),
  gap('what', 'Скажі́ть', 'This is how Nina asks someone to tell her what she’s pointing to.', 'Повторі́ть', 'You haven’t heard the name yet, so there’s nothing to repeat.'),
  gap('how', 'сказа́ти', 'You want to know how to say the word in Ukrainian.', 'слу́хати', 'Listening is what you do when you hear the answer.'),
];
const sortGroups = {
  'Asking someone to do something': ['repeat', 'slowly', 'what', 'start'],
  'Saying what I understand or do': ['lost', 'reading', 'listening', 'know'],
} satisfies Record<string, Key[]>;
const sort = {
  groups: Object.fromEntries(Object.entries(sortGroups).map(([group, items]) =>
    [group, items.map(key => ({ text: uk(key), why: recordings[key].en }))])),
  sounds: byText(Object.values(sortGroups).flat()),
};
const finish = [
  choose('Mariia has already given the instruction. You missed it. Which line asks her to give it again?',
    ['repeat', 'Mariia answers “Тре́ба слу́хати.” You can point to the ear and thank her.'],
    [['askFirst', 'You’d get permission to ask a question. You still need the instruction again.'],
      ['readQuestion', 'This checks a guess about reading. You’d like to hear the instruction again.']]),
  choose('You recognise this object and know its English name. How do you ask for the Ukrainian word?',
    ['how', 'You’ve specified Ukrainian, so your partner can supply the word.'],
    [['slowly', 'The speed of the reading isn’t the problem.'], ['ready', 'That invites your partner to speak. It doesn’t ask for a word.']], pencilCue),
  choose('Now you’re on the other side of the table. Your partner wants the name of the object under the card. You have no idea what’s there.',
    ['unknown', 'You understood the question. It’s the answer you don’t know.'],
    [['lost', 'You’d be saying the question itself was unclear.'], ['know', 'That would tell your partner you have the answer.']], hidden),
];

const halia = keys.filter(key => recordings[key].voice === 'halia').map(key => `[${uk(key)}](${recordings[key].source})`);
export const lesson: Lesson = {
  number: 16,
  title: "Sorry, I don't understand",
  subtitle: 'A question in the middle of a reading',
  description: 'Ask someone to say something again, slow down or give you a word in Ukrainian.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'Nina has found her notebook. Now she’s lost her place.',
    text: ['Mariia is halfway through a line when Nina raises her hand. The words in front of Nina have nothing to do with what she’s hearing.'],
  },
  parts: [
    {
      id: 'desk', title: 'Back at the university',
      blocks: [
        { p: 'The sign by the door says {university}. Beside it are the language cards from the last class. Nina recognises hers.' },
        { list: cards('native') },
        { p: 'Six things are still on the table. The book of stories, **кни́жка**, has a star on the cover. The textbook, {pidruchnyk}, has an exercise on it. The dictionary, {slovnyk}, has alphabet tabs.' },
        { p: 'Nina needs something to slip under the loose sheet she’s writing on. Either of two things will do. Mariia holds one up and gives Nina a quick quiz before handing it over.' },
        { table: [
          ['Nina', '{eitherOne}', '“A notebook or a dictionary, please.”'],
          mariia('check'),
        ] },
        { p: 'Nina nods. It is a notebook. She wants to know where the dictionary is, too. Mariia points. In her answer **Він** stands for **словни́к**.' },
        { list: cards('here') },
        { p: 'Two things roll off the table. The pen, {ruchka}, has a clip. The pencil, {olivets}, has an eraser at one end.' },
        { scene: desk },
        { exercise: { kind: 'match', name: 'Six things on the table', instruction: 'Match each word to a letter. For the question, choose the picture that would make you answer yes.', ...deskPairs } },
        { heading: 'Which exercise?' },
        { pictures: [page] },
        { p: '{page} The heading **Впра́ва** means “exercise”. The red circle marks the {number}, the number. Mariia is on exercise 1. Nina has opened the same textbook at exercise 3.' },
      ],
    },
    {
      id: 'main-text', title: 'Nina raises her hand',
      blocks: [
        { p: 'Here’s how the reading began. Where does Nina stop her? And whose voice should Nina hear next?' },
        { table: [
          mariia('start'),
          ['Nina', '{sorryNina} {lost} {askFirst}', '“Sorry! I don’t understand. May I ask a question?”'],
          mariia('goAhead'),
          nina('readQuestion'),
          mariia('correct'),
          nina('repeat'),
          mariia('listenAgain'),
          nina('thanksNina'),
        ] },
        { p: 'Nina looks across at Mariia’s page and turns to exercise 1. Now she can listen.' },
      ],
    },
    {
      id: 'interrupt', title: 'A moment to ask',
      blocks: [
        { scene: scene('bird-whistles') },
        { p: 'Nina begins with {vybachte} It can get someone’s attention, like “Excuse me!” It can also be an apology. Both fit here because she’s breaking into a reading.' },
        { p: 'What could you say between that first word and Mariia’s reply? There’s room for both the difficulty and a question.' },
        { table: [nina('lost'), nina('askFirst'), mariia('goAhead')] },
        { p: 'The two words {please} do different jobs. In Mariia’s first line they make a request polite. Here, after “yes”, they invite Nina to go ahead.' },
        { p: 'Here’s another way to apologise. Nina has picked up Mariia’s pen by mistake. As she hands it back she can say {apology} The whole phrase means “I’m sorry!”' },
        { exercise: { kind: 'order', name: 'A turn to speak', instruction: 'Nina has just said she doesn’t understand. Put the next four lines in the order you heard them. Then cover Nina’s lines and supply them aloud.',
          items: middle.map(uk), correct_order: [1, 3, 0, 2], sounds: byText(middle),
          explanation: 'Nina asks for a turn. Mariia gives her one. Only then does Nina ask about reading, and Mariia tells her what to do.' } },
        { heading: 'Who will say it again?' },
        { p: 'A classmate has just said a new word. Nina wants a turn to repeat it herself. Now imagine you missed the word. You want to hear it again.' },
        { table: [
          ['Nina', '{mayRepeat}', '“May I repeat it?”'],
          turn('You', 'repeat'),
        ] },
        { p: 'In both {askFirst} and {mayRepeat}, the word after {permission} names what you’d like to do. The action is {ask}, “to ask a question”, or {povtoryty}, “to repeat”.' },
        { p: 'To ask the other person to say it again, Nina leaves out **мо́жна**. She uses **Повторі́ть** in place of **повтори́ти** and adds **будь ла́ска**.' },
        { exercise: { kind: 'quiz', name: 'Your turn or theirs?', instruction: 'Say what you’d like to happen next. Choose the Ukrainian line that will make it clear.', questions: requests } },
      ],
    },
    {
      id: 'reading', title: 'Whose turn is it to read?',
      blocks: [
        { p: 'Mariia reads the first line while Nina listens. Then they swap.' },
        { pictures: [ear] },
        { table: [mariia('start'), nina('listening')] },
        { pictures: [follow] },
        { table: [mariia('readNow')] },
        { p: 'Nina begins to read aloud. Halfway down the page, a classmate comes in and asks what Nina is doing. Now she can say this.' },
        { table: [nina('reading')] },
        { p: 'In class you may hear just {listenShort} (“Listen!”) or {readShort} (“Read!”). Mariia adds “please” to both. Nina starts with **Я**, “I”, when she describes what she’s doing.' },
        { p: 'There’s another way Mariia can explain the task. In {listenAgain} the word {need} tells you what’s necessary. The action follows it. That’s why Nina could check her guess with {readQuestion}' },
        { exercise: { kind: 'match', name: 'Who says what?', instruction: 'Match each line to the speaker and the action. Then cover the English. When you hear a request, show what you would do.', ...actionPairs } },
        { heading: 'A little more time' },
        { p: 'Mariia turns the page and reads on. Nina is still looking for the first line. How could she ask Mariia to slow down?' },
        { table: [nina('slowly')] },
        { scene: readingSpeeds },
        { p: 'The extra word {slow} means “slowly”. Mariia reads the same line again, leaving a little space between the words.' },
      ],
    },
    {
      id: 'under-card', title: 'Under the green card',
      blocks: [
        { p: 'Mariia slides something under a card. From across the table Nina can’t see what it is.' },
        { pictures: [hidden] },
        { p: 'What could you say if you didn’t know? Nina has a short answer. Then she points at the card and asks for help.' },
        { table: [nina('unknown'), nina('what')] },
        { p: 'Mariia takes the card away. Nina spots the clip.' },
        { pictures: [reveal] },
        { table: [['Nina', '{know} {pen}', '“I know! It’s a pen.”']] },
        { p: 'A moment ago, **не** came just before **зна́ю**. Now that she knows, **Я не зна́ю** becomes **Я зна́ю!**' },
        { heading: 'When you know the thing but need the word' },
        { p: 'Now Nina can see the pencil on the table. Nina knows what it is. What she can’t remember is how to say it in Ukrainian.' },
        { pictures: [pencilCue] },
        { table: [nina('askFirst'), mariia('ready'), nina('how')] },
        { p: 'Mariia gives her the word for pencil, {olivets}.' },
        { p: 'These three lines are worth remembering whole. To invite someone to speak, you can say {ready} To ask what something is, you can say {what} If you need the Ukrainian word, you can point and ask {how}' },
        { p: 'Here’s the question in italics as a model for your handwriting. Your pen stays on the paper as you join the two letters of **Як**. Can you spot **т** and **и** in the third word?' },
        { p: '*Як це сказати українською?*' },
        { scene: prompts },
        { exercise: { kind: 'fill-in', name: 'Four moments at the table',
          instruction: 'Follow the numbered pictures to fill the four gaps. Ask permission to ask about the exercise, ask for a slower reading, ask what’s under the card and ask how to say the word for the pencil. Then copy the italic question by hand. Point to something else and ask it from memory.',
          items: gaps } },
      ],
    },
    {
      id: 'words', title: 'Words from the classroom',
      blocks: [
        { p: 'A dictionary gives you {read} for “to read”. The line Nina says about herself is {reading} The same goes for {listen} and {listening}' },
        { heading: 'The words behind the lines' },
        { list: cards('excuse', 'rozumity', 'ask', 'read', 'listen', 'znaty', 'say', 'kazaty'), columns: 2 },
        { p: 'Two entries have the same English meaning. In the question about the hidden object, **Скажі́ть** goes with {say}. In the invitation to speak, **Кажі́ть** goes with {kazaty}.' },
        { list: cards('permission', 'need') },
        { heading: 'Two more to recognise' },
        { list: cards('forgive', 'slow') },
        { p: 'For {vybachte} the dictionary entry is {excuse}. For {apology} it’s {forgive}.' },
        { heading: 'Who is going to do it?' },
        { p: 'In the first line Mariia asks Nina to do something. In the second, Nina tells us what she’s doing. Can you hear the different endings?' },
        { table: [mariia('start'), nina('listening')] },
        { exercise: { kind: 'sort', name: 'What is the speaker doing?', instruction: 'Put each line with the requests or with the statements about the speaker.', ...sort } },
        { p: 'Nina only needs one word to get Mariia’s attention and one to thank her. Both fit in the margin of her notebook.' },
        { exercise: { kind: 'type', name: 'At the start and at the end', instruction: 'Listen and type each word without the stress mark. The small letters on the keyboard are enough.',
          rows: [['у', 'к', 'е'], ['в', 'а', 'д'], ['я', 'ч', 'и', 'т', 'б', 'ю']],
          items: (['diakuiu', 'vybachte'] as const).map((key, index) => ({
            prompt: `Word ${index + 1}`, answers: [bare(uk(key)).slice(0, -1)], sound: sound(key),
          })) } },
      ],
    },
    {
      id: 'again', title: 'Back to the missed instruction',
      blocks: [
        { p: 'Mariia is halfway through the reading again. This time the person beside Nina has the wrong exercise open. What would you say in their place?' },
        { exercise: { kind: 'quiz', name: 'Your place at the table', instruction: 'Say your line aloud before you choose. After the first reply, point to the picture below that shows what to do and thank Mariia.', questions: finish } },
        { scene: roles },
        { p: 'One of you can give an instruction and the other can act it out. On your own, play one of Mariia’s lines and do what she asks.' },
        { table: [mariia('readNow'), mariia('start')] },
        { p: 'Someone comes in and asks what you’re doing. Which of Nina’s lines describes you?' },
        { table: [nina('reading'), nina('listening')] },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the words for the desk and the university from [Education](${anna}ph-education/), the two words you typed and other [essential phrases](${anna}ph-essential/). The word for repeating comes from [Language](${anna}ph-language/).`,
      `Halia Raptova reads ${new Intl.ListFormat('en').format(halia)}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). The human recordings were trimmed and their volume adjusted.`,
      `Some of the sentences are read by two computer-made voices from [Google Gemini](${gemini}), called Leda and Zephyr.`,
      'Learn Ukrainian drew the classroom and desk pictures. The two birds follow [a toy whistle](https://honchar.org.ua/collections/detail/1121) by Yurii Iliuk from Kosiv in the Ivan Honchar Museum in Kyiv ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
