import type { TypeWordsItem } from '../../../../components/TypeWords';
import { handwritingImage } from '../../../../components/handwriting';
import { closeUp, scene } from './pictures';

/**
 * Lesson 1, “Hello!”. Every Ukrainian string on the page is in this file.
 * Text inside `ear` is only for listening. Everything else is for reading and may use
 * only the six letters in `letters`; site/tests/unit/a1-lesson-01.test.tsx checks both.
 * “hear” says where the sound is in a recorded word. The videos are extra: they show untaught words.
 */
export const letters = [
  { upper: 'М', lower: 'м', cue: 'm in “map”', word: 'mum', hear: 'the first sound', video: 'Ez95H4ibuJo', step: 1 },
  { upper: 'А', lower: 'а', cue: 'a in “father”', word: 'mum', hear: 'the last sound', video: 'hvB3VpcR3ZE', step: 1 },
  { upper: 'Т', lower: 'т', cue: 't in “stop”', word: 'dad', hear: 'the first sound', video: 'm-jcLR_gK0k', step: 2 },
  { upper: 'О', lower: 'о', cue: 'o in “more”, but shorter', word: 'dad', hear: 'the last sound', video: 'gJFxRIPRZbI', step: 2 },
  { upper: 'У', lower: 'у', cue: 'oo in “food”', word: 'here', hear: 'the middle sound', video: 'VB1O6PmtYRU', step: 3 },
  { upper: 'К', lower: 'к', cue: 'k in “sky”', word: 'yes', hear: 'the last sound', video: 'J7sGEI4-xJo', step: 3 },
] as const;
/** The six keys in the order they have on a Ukrainian keyboard. */
export const keyboard = [['у', 'к'], ['а', 'о'], ['м', 'т']];

/* Recordings: Anna Ohoiko, public files played from her own hosts, never copied here. */
export interface Clip { audioUrl: string; audioStart?: number; audioEnd?: number; sourceEpisode: string; sourceUrl: string }
const lessons = 'https://www.ukrainianlessons.com/';
const greetings = (audioStart: number, audioEnd: number): Clip => ({
  audioUrl: 'https://www.buzzsprout.com/1370836/episodes/5566339-ulp-1-01-informal-greetings-in-ukrainian-podcast.mp3',
  audioStart, audioEnd, sourceEpisode: 'Anna Ohoiko, ULP 1-01', sourceUrl: `${lessons}episode1/`,
});
const family = (audioStart: number, audioEnd: number): Clip => ({
  audioUrl: 'https://www.buzzsprout.com/1370836/episodes/5566324-ulp-1-06-talking-about-family-in-ukrainian-i-have.mp3',
  audioStart, audioEnd, sourceEpisode: 'Anna Ohoiko, ULP 1-06', sourceUrl: `${lessons}episode6/`,
});
const phrasebook = (file: string, page: string): Clip => ({
  audioUrl: `https://e786f826.delivery.rocketcdn.me/wp-content/uploads/2022/04/${file}.mp3`,
  sourceEpisode: 'Anna Ohoiko, Ukrainian phrasebook', sourceUrl: `${lessons}${page}/`,
});

export const clips = {
  hi: phrasebook('2_pryvit', 'ph-essential'), howAreYou: greetings(342.48, 343.62), fine: greetings(440.44, 441.28),
  wholeTalk: greetings(247.2, 254.86),
  mum: family(292.78, 293.52), dad: family(303.5, 304.12),
  asks: family(180.8, 181.84), tells: family(204.5, 205.62),
  yes: phrasebook('5_tak', 'ph-essential'), here: phrasebook('21_tut', 'ph-needs'), there: phrasebook('22_tam', 'ph-needs'),
};
const heard = (clip: Clip, label: string) => ({
  kind: 'audio', url: clip.audioUrl, label, audioStart: clip.audioStart, audioEnd: clip.audioEnd,
  credit: { text: clip.sourceEpisode, url: clip.sourceUrl },
});

/** For listening only: these words use letters from later lessons. */
export const ear = {
  phrases: [
    { uk: 'Приві́т!', en: 'Hi!', clip: clips.hi },
    { uk: 'Як спра́ви?', en: 'How are you?', clip: clips.howAreYou },
    { uk: 'До́бре.', en: 'Fine. / Good.', clip: clips.fine },
  ],
  talk: [
    { speaker: 'Anna', text: 'Приві́т!', translationEn: 'Hi!', ...greetings(247.2, 247.84) },
    { speaker: 'Inna', text: 'Приві́т!', translationEn: 'Hi!', ...greetings(247.88, 248.46) },
    { speaker: 'Anna', text: 'Як спра́ви?', translationEn: 'How are you?', ...greetings(248.72, 249.48) },
    { speaker: 'Inna', text: 'Чудо́во! Ра́да тебе́ ба́чити.', translationEn: 'Great! I’m glad to see you.', ...greetings(249.52, 251.42) },
    { speaker: 'Anna', text: 'Я теж.', translationEn: 'Me too.', ...greetings(251.5, 252.46) },
    { speaker: 'Inna', text: 'А у те́бе як спра́ви?', translationEn: 'And how are you?', ...greetings(252.48, 253.66) },
    { speaker: 'Anna', text: 'До́бре.', translationEn: 'Fine.', ...greetings(253.96, 254.88) },
  ].map(({ audioUrl, audioStart, audioEnd, sourceEpisode, sourceUrl, ...line }) => ({
    ...line, audioUrl, audioStart, audioEnd, audioEpisode: sourceEpisode, audioSourceUrl: sourceUrl,
  })),
  /** The same words as a question and as a statement. */
  voice: [
    { uk: 'У те́бе є?', en: 'Do you have it?', clip: clips.asks },
    { uk: 'У те́бе є.', en: 'You have it.', clip: clips.tells },
  ],
};

export const words = [
  { uk: 'ма́ма', en: 'mum', clip: clips.mum, image: closeUp('mum') },
  { uk: 'та́то', en: 'dad', clip: clips.dad, image: closeUp('dad') },
  { uk: 'тут', en: 'here', clip: clips.here },
  { uk: 'там', en: 'there', clip: clips.there },
  { uk: 'так', en: 'yes', clip: clips.yes },
  { uk: 'мак', en: 'poppy', image: closeUp('poppy') },
];

/** Syllables first, then the words they build. */
export const reading = {
  mum: ['ма', 'ам', 'ма-ма'],
  dad: ['та', 'то', 'ат', 'от', 'та-то'],
  uk: ['ту', 'ут', 'ка', 'ак'],
  handwrittenT: 'т',
  first: { lines: ['Ма́ма там.', 'Та́то там.'], image: scene({ there: 'dad' }) },
  places: [
    { line: 'Ма́ма тут. Та́то там.', image: scene({ here: 'mum', there: 'dad' }), alt: 'Mum is next to you. Dad is far away, by the house.' },
    { line: 'Мак тут. Ма́ма там.', image: scene({ here: 'poppy', there: 'mum' }), alt: 'A poppy is next to you. Mum is far away, by the house.' },
  ],
  voice: { up: 'Ма́ма тут?', down: 'Ма́ма тут.' },
  neighbour: {
    image: scene({ here: 'mum', there: 'dad' }),
    talk: [
      { speaker: 'Neighbour', text: 'Ма́ма тут?' },
      { speaker: 'You', text: 'Так, ма́ма тут.' },
      { speaker: 'Neighbour', text: 'Та́то тут?' },
      { speaker: 'You', text: 'Та́то там.' },
    ],
  },
};

type Option = [text: string, correct: boolean, why: string];
type Extra = { host?: ReturnType<typeof heard>; image?: { src: string; alt: string }; option_media?: ReturnType<typeof choiceClip>[] };
const ask = (question: string, options: Option[], extra: Extra = {}) => ({
  question, options: options.map(([text, correct]) => ({ text, correct })), optionWhy: options.map(([, , why]) => why), ...extra,
});
const choiceClip = (clip: Clip) => {
  const { url, credit, audioStart, audioEnd } = heard(clip, '');
  return { kind: 'audio' as const, src: url, credit, audioStart, audioEnd };
};
const greetingClips = [clips.hi, clips.fine, clips.howAreYou].map(choiceClip);

// A wrong answer shows two of these, so each one names the phrase or word it is about.
const HI = '“Hi!” is what you say first.';
const HOW = '“How are you?” is a question. The voice asks something.';
const FINE = '“Fine.” is the answer to “How are you?”';
const MUM = 'ма́ма has two м.';
const DAD = 'та́то has two т and ends in о.';
const HERE = 'тут means here, in this place.';
const THERE = 'там means there, in that place.';
const YES = 'так means yes.';
const POPPY = 'мак is the red flower.';

export const exercises = {
  listen: [
    ask('What do you hear?', [['Hi!', false, HI], ['How are you?', false, HOW], ['Fine.', true, FINE]], { host: heard(clips.fine, 'question 1') }),
    ask('What do you hear?', [['Hi!', false, HI], ['How are you?', true, HOW], ['Fine.', false, FINE]], { host: heard(clips.howAreYou, 'question 2') }),
    ask('You meet a friend in the street. What do you say first?', [
      ['Clip 1', true, 'You start with “Hi!”'], ['Clip 2', false, 'This one means “Fine.” Nobody has asked you yet.'],
      ['Clip 3', false, 'This one means “How are you?” Say hi first.'],
    ], { option_media: greetingClips }),
    ask('Your friend asks how you are. What do you answer?', [
      ['Clip 1', false, 'This one means “Hi!”'], ['Clip 2', true, 'The right one means “Fine.”'],
      ['Clip 3', false, 'This one is your friend’s question, “How are you?”'],
    ], { option_media: greetingClips }),
  ],
  find: [
    { text: 'М А а М м А', correctWords: ['А', 'а'], sound: 'a in “father”' },
    { text: 'т О м Т а о т', correctWords: ['Т', 'т'], sound: 't in “stop”' },
    { text: 'К у о У а к у', correctWords: ['У', 'у'], sound: 'oo in “food”' },
  ],
  readTwo: [
    ask('Who is this?', [['ма́ма', true, MUM], ['та́то', false, DAD]], { image: { src: closeUp('mum'), alt: 'Mum' } }),
    ask('Which word do you hear?', [['ма́ма', false, MUM], ['та́то', true, DAD], ['там', false, THERE]], { host: heard(clips.dad, 'question 2') }),
    ask('Which word do you hear?', [['ма́ма', false, MUM], ['та́то', false, DAD], ['там', true, THERE]], { host: heard(clips.there, 'question 3') }),
    ask('This is handwriting. Which word is it?', [
      ['ма́ма', false, 'Look at the first letter. A handwritten т has three legs.'], ['та́то', true, 'The letters with three legs are т.'],
    ], { image: { src: handwritingImage('тато'), alt: 'A handwritten word. The first and third letters have three legs. The last letter is round.' } }),
  ],
  buildWords: [
    { words: 'т / о / т / а', answer: 'та́то', hint: 'dad' },
    { words: 'м / т / а', answer: 'там', hint: 'there' },
  ],
  readAll: [
    ask('Which letter sounds like oo in “food”?', [
      ['у', true, 'It looks like an English y, but it is always oo.'], ['о', false, 'о is the sound in “more”.'], ['а', false, 'а is the sound in “father”.'],
    ]),
    ask('Which word do you hear?', [['тут', true, HERE], ['там', false, THERE], ['так', false, YES]], { host: heard(clips.here, 'question 2') }),
    ask('Which word do you hear?', [['тут', false, HERE], ['там', false, THERE], ['так', true, YES]], { host: heard(clips.yes, 'question 3') }),
    ask('What is this?', [['мак', true, POPPY], ['так', false, YES], ['ма́ма', false, MUM]], { image: { src: closeUp('poppy'), alt: 'A red poppy' } }),
    ask('This is handwriting. Which word is it?', [
      ['тут', true, 'The middle letter goes below the line. That is у.'], ['там', false, 'In там no letter goes below the line.'], ['мак', false, 'Count the legs of the first letter: т has three.'],
    ], { image: { src: handwritingImage('тут'), alt: 'A handwritten word of three letters. The middle letter goes below the line.' } }),
  ],
  pictures: [
    ask('Which sentence fits the picture?', [['Ма́ма тут.', true, 'She is here, in the same place as you.'], ['Ма́ма там.', false, 'там means there, in that place. She is in the same place as you.'], ['Та́то тут.', false, 'та́то is dad.']],
      { image: { src: scene({ here: 'mum' }), alt: 'Mum is next to you.' } }),
    ask('Which sentence fits the picture?', [['Та́то тут.', false, 'тут means here, in this place. He is in another place, by the house.'], ['Та́то там.', true, 'He is there, by the house.'], ['Ма́ма там.', false, 'ма́ма is mum.']],
      { image: { src: scene({ there: 'dad' }), alt: 'Dad is far away, by the house.' } }),
    ask('Which sentence fits the picture?', [['Мак там.', true, 'The poppy is there, by the house.'], ['Мак тут.', false, 'тут means here, in this place. The poppy is by the house.'], ['Ма́ма там.', false, 'Look at the last letter: мак ends in к.']],
      { image: { src: scene({ there: 'poppy' }), alt: 'A poppy is far away, by the house.' } }),
    ask('Somebody asks you: **Та́то тут?** Look at the picture and answer.', [['Так, та́то тут.', true, 'Yes, he is here, in the same place as you.'], ['Та́то там.', false, 'там means there, in that place. He is in the same place as you.'], ['Так, ма́ма тут.', false, 'The question is about dad.']],
      { image: { src: scene({ here: 'dad' }), alt: 'Dad is next to you.' } }),
  ],
  buildSentences: [
    { words: 'тут? / Ма́ма', answer: 'Ма́ма тут?', hint: 'Is mum here?' },
    { words: 'там. / Мак', answer: 'Мак там.', hint: 'The poppy is there.' },
    { words: 'Та́то / тут. / там. / Ма́ма', answer: 'Ма́ма тут. Та́то там.', hint: 'Mum is here. Dad is there.' },
  ],
  type: [
    { prompt: 'mum', answers: ['мама'], image: { src: closeUp('mum'), alt: '' } },
    { prompt: 'dad', answers: ['тато'], image: { src: closeUp('dad'), alt: '' } },
    { prompt: 'poppy', answers: ['мак'], image: { src: closeUp('poppy'), alt: '' } },
    { prompt: 'here', answers: ['тут'] },
    { prompt: 'yes', answers: ['так'] },
    { prompt: 'Dad is there.', answers: ['тато там'] },
  ] as TypeWordsItem[],
  aboutYou: [
    { prompt: 'Where is your mum now: here or there?', answers: ['мама тут', 'мама там'] },
    { prompt: 'Where is your dad now?', answers: ['тато тут', 'тато там'] },
  ] as TypeWordsItem[],
  check: [
    ask('Which one means “How are you?”', [
      ['Clip 1', false, 'This one means “Hi!”'], ['Clip 2', false, 'This one means “Fine.”'], ['Clip 3', true, 'Now you can ask a friend how they are.'],
    ], { option_media: greetingClips }),
    ask('Which word means “yes”?', [['так', true, YES], ['там', false, THERE], ['тут', false, HERE]]),
    ask('Which word means “here”?', [['тут', true, HERE], ['там', false, THERE], ['мак', false, POPPY]]),
    ask('**Та́то там.** What does it mean?', [['Dad is there.', true, 'You read a whole sentence.'], ['Dad is here.', false, 'Here is тут.'], ['Is dad there?', false, 'A question ends with a question mark.']]),
    ask('Which one is a question?', [['Ма́ма там?', true, 'The question mark shows it. Your voice goes up.'], ['Ма́ма там.', false, 'This one tells you where mum is.'], ['Так, ма́ма там.', false, 'This one is an answer.']]),
  ],
  longListen: [
    ask('Listen to the talk from the park once more, without the text. How many times do you hear “How are you?”', [['once', false, 'Listen again. The other friend asks too.'], ['twice', true, 'Anna asks first. Then Inna asks her back.'], ['three times', false, 'There are only two questions.']], { host: heard(clips.wholeTalk, 'the whole talk') }),
  ],
  moreMarks: { text: 'так там тут мак там так там', correctWords: ['там'] },
  moreWords: [
    { words: 'к / м / а', answer: 'мак', hint: 'poppy' },
    { words: 'к / а / т', answer: 'так', hint: 'yes' },
    { words: 'у / т / т', answer: 'тут', hint: 'here' },
    { words: 'а / м / м / а', answer: 'ма́ма', hint: 'mum' },
  ],
};

export const handwriting = {
  one: { print: ['М м', 'А а'], joined: ['М м', 'А а', 'мама'], copy: 'мама' },
  two: { print: ['Т т', 'О о'], joined: ['Т т', 'О о', 'тато'], copy: 'тато' },
  three: { print: ['У у', 'К к'], joined: ['У у', 'К к', 'тут', 'так'], copy: 'так' },
  sentences: ['Мама тут.', 'Тато там.'],
};
