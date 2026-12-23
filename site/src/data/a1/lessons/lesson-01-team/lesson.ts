import type { TypeWordsItem } from '../../../../components/TypeWords';
import { handwritingImage } from '../../../../components/handwriting';
import { closeUp, scene } from './pictures';

/**
 * Lesson 1, “Hello!”. Every Ukrainian string on the page is in this file.
 * Text inside `ear` is only for listening. Everything else is for reading and may use
 * only the six letters in `letters`; site/tests/unit/a1-lesson-01-team.test.tsx checks both.
 */
// The page permits same-origin media. Even the shortest sounds need real URLs for ClipPlayer.
const recordings = import.meta.glob<string>('./*.mp3', { eager: true, query: '?url&no-inline', import: 'default' });
// Vite retains its transform flag in dev. The player accepts only plain local file paths.
const audio = (name: string) => recordings[`./${name}.mp3`].replace(/\?no-inline$/, '');

// Number position, then arrow position and angle in the same coordinates as the pen path.
// Adapted from the print guides in #14116. Start each pair with the capital.
type Stroke = [path: string, numberX: number, numberY: number, arrowX: number, arrowY: number, degrees: number];
const print = {
  m: [
    [['M12 12 V62', 3, 10, 12, 39, 90], ['M12 12 L32 44 L52 12', 25, 10, 24, 31, 58], ['M52 12 V62', 61, 10, 52, 39, 90]],
    [['M12 28 V62', 7, 15, 12, 48, 90], ['M12 28 L32 52 L52 28', 24, 15, 23, 41, 50], ['M52 28 V62', 52, 15, 52, 48, 90]],
  ],
  a: [
    [['M32 12 L10 62', 20, 10, 21, 36, 114], ['M32 12 L54 62', 44, 10, 43, 36, 66], ['M19 43 H45', 6, 44, 32, 43, 0]],
    [['M46 35 C39 24 17 26 15 46 S36 66 46 53', 27, 15, 22, 32, 144], ['M46 28 V62', 48, 15, 46, 48, 90]],
  ],
  t: [
    [['M10 12 H54', 1, 12, 24, 12, 0], ['M32 12 V62', 44, 26, 32, 40, 90]],
    [['M12 29 H52', 10, 15, 22, 29, 0], ['M32 29 V62', 33, 15, 32, 48, 90]],
  ],
  o: [
    [['M32 12 A21 25 0 1 0 32 62 A21 25 0 1 0 32 12', 32, 24, 13, 26, 117]],
    [['M32 28 A16 17 0 1 0 32 62 A16 17 0 1 0 32 28', 32, 15, 18, 37, 120]],
  ],
  u: [
    [['M10 12 L32 45', 1, 10, 21, 28, 56], ['M54 12 L26 55 Q21 64 11 61', 63, 10, 43, 29, 123]],
    [['M13 28 L32 63', 13, 15, 21, 43, 62], ['M51 28 L25 77 Q22 82 15 81', 51, 15, 43, 43, 118]],
  ],
  k: [
    [['M13 12 V62', 3, 10, 13, 36, 90], ['M52 12 L13 40', 62, 10, 35, 24, 144], ['M29 29 L54 62', 54, 35, 46, 52, 53]],
    [['M16 28 V62', 14, 15, 16, 48, 90], ['M47 28 L16 46', 48, 15, 35, 35, 150], ['M25 41 L49 62', 51, 45, 37, 52, 41]],
  ],
} satisfies Record<string, [Stroke[], Stroke[]]>;

const sound = (id: string): Clip => ({
  audioUrl: audio(`slet${id}`),
  sourceEpisode: 'Marta Jenkala, Read Ukrainian! 1.2',
  sourceUrl: 'https://www.ukrainianlanguage.uk/read/unit01/page1-2.htm',
});
export const letters = [
  { upper: 'М', lower: 'м', cue: 'm in “map”', clip: sound('17-m'), print: print.m, step: 1 },
  { upper: 'А', lower: 'а', cue: 'a in “father”', clip: sound('01-a'), print: print.a, step: 1 },
  { upper: 'Т', lower: 'т', cue: 't in “stop”', clip: sound('23-t'), print: print.t, step: 2 },
  { upper: 'О', lower: 'о', cue: 'o in “more”', clip: sound('19-o'), print: print.o, step: 2 },
  { upper: 'У', lower: 'у', cue: 'oo in “food”', clip: sound('24-u'), print: print.u, step: 3 },
  { upper: 'К', lower: 'к', cue: 'k in “sky”', clip: sound('15-k'), print: print.k, step: 3 },
] as const;
/** The six keys in the order they have on a Ukrainian keyboard. */
export const keyboard = [['у', 'к'], ['а', 'о'], ['м', 'т']];

/* Anna’s word and phrase recordings stream from her site. */
export interface Clip { audioUrl: string; audioStart?: number; audioEnd?: number; sourceEpisode: string; sourceUrl: string }
const lessons = 'https://www.ukrainianlessons.com/';
const uploads = 'https://e786f826.delivery.rocketcdn.me/wp-content/uploads/';
const basic = (file: string, audioStart: number, audioEnd: number): Clip => ({
  audioUrl: `${uploads}2016/06/${file}.mp3`, audioStart, audioEnd,
  sourceEpisode: 'Anna Ohoiko, 14 Basic Ukrainian Phrases', sourceUrl: `${lessons}14-basic-ukrainian-phrases/`,
});
const family = (file: string): Clip => ({
  audioUrl: `${uploads}2016/09/${file}.mp3`,
  sourceEpisode: 'Anna Ohoiko, Family Vocabulary', sourceUrl: `${lessons}vocabulary-family/`,
});
const phrasebook = (file: string, page: string): Clip => ({
  audioUrl: `${uploads}2022/04/${file}.mp3`,
  sourceEpisode: 'Anna Ohoiko, Ukrainian phrasebook', sourceUrl: `${lessons}${page}/`,
});

const friend = (take: string, word: string): Clip => {
  const file = `Uk-${encodeURIComponent(word)}.ogg`;
  return {
    audioUrl: audio(`friend-${take}`),
    sourceEpisode: 'Halia Raptova, Shtooka', sourceUrl: `https://commons.wikimedia.org/wiki/File:${file}`,
  };
};

export const clips = {
  friendHi: friend('hi', 'привіт'), friendFine: friend('fine', 'добре'),
  hi: basic('1-pryvit', 0.18, 1.36), howAreYou: basic('5-yak-spravy', 0.42, 1.86),
  // Only the final word of the answer. The second takes on these tracks are slower.
  fine: basic('6-duzhe-dobre', 1.00, 1.95),
  slowHi: basic('1-pryvit', 2.2, 3.95), slowQuestion: basic('5-yak-spravy', 2.5, 5.18),
  slowAnswer: basic('6-duzhe-dobre', 4.46, 6.05), anotherHi: phrasebook('2_pryvit', 'ph-essential'),
  mum: family('4_mama'), dad: family('5_tato'),
  yes: phrasebook('5_tak', 'ph-essential'), here: phrasebook('21_tut', 'ph-needs'), there: phrasebook('22_tam', 'ph-needs'),
};
const heard = (clip: Clip, label: string) => ({
  kind: 'audio', url: clip.audioUrl, label, audioStart: clip.audioStart, audioEnd: clip.audioEnd,
  credit: { text: clip.sourceEpisode, url: clip.sourceUrl },
});

/** For listening only: these words use letters from later lessons. */
export const ear = {
  phrases: [
    { uk: 'Приві́т!', en: 'Hi!', clip: clips.hi, slow: clips.slowHi },
    { uk: 'Як спра́ви?', en: 'How are you?', clip: clips.howAreYou, slow: clips.slowQuestion },
    { uk: 'До́бре.', en: 'Fine.', clip: clips.fine, slow: clips.slowAnswer },
  ],
  // English cues only. Each turn plays a single, continuous recording.
  talk: [
    { speaker: 'You', text: 'Hi!', ...clips.hi },
    { speaker: 'Friend', text: 'Hi!', ...clips.friendHi },
    { speaker: 'You', text: 'How are you?', ...clips.howAreYou },
    { speaker: 'Friend', text: 'Fine.', ...clips.friendFine },
  ].map(({ audioUrl, audioStart, audioEnd, sourceEpisode, sourceUrl, ...line }) => ({
    ...line, audioUrl, audioStart, audioEnd, audioEpisode: sourceEpisode, audioSourceUrl: sourceUrl,
  })),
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
  mum: ['ма', 'ма', 'ма́ма'],
  dad: ['та', 'то', 'та́то', 'та', 'там'],
  uk: ['ту', 'тут', 'та', 'так', 'ма', 'мак'],
  handwrittenT: 'т',
  first: { lines: ['Та́то там.', 'Ма́ма там.'], image: scene({ there: 'dad' }) },
  pitch: [
    { text: 'Ма́ма тут.', label: 'Mum is here.', audioUrl: audio('mum-here-statement') },
    { text: 'Ма́ма тут?', label: 'Is Mum here?', audioUrl: audio('mum-here-question') },
  ],
  places: [
    { line: 'Ма́ма тут. Та́то там.', image: scene({ here: 'mum', there: 'dad' }), alt: 'Mum is next to you. Dad is far away, by the house.' },
    { line: 'Мак тут. Ма́ма там.', image: scene({ here: 'poppy', there: 'mum' }), alt: 'A poppy is next to you. Mum is far away, by the house.' },
  ],
  neighbour: {
    image: scene({ here: 'dad', there: 'mum' }),
    talk: [
      { speaker: 'Neighbour', text: 'Ма́ма тут?' },
      { speaker: 'You', text: 'Ма́ма там.' },
      { speaker: 'Neighbour', text: 'Та́то тут?' },
      { speaker: 'You', text: 'Так, та́то тут.' },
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
const HI = '“Hi!” is the short greeting you hear twice at the start.';
const HOW = '“How are you?” is the longer line. Listen for two words.';
const FINE = '“Fine” is the one-word reply at the end.';
const MUM = 'ма́ма means mum. Both halves sound the same.';
const DAD = 'та́то means dad. Listen for the final о.';
const HERE = 'тут means here, in this place. It starts and ends with т.';
const THERE = 'там means there, in that place. Listen for м at the end.';
const YES = 'так means yes. It ends in к.';
const POPPY = 'мак is the red flower. It starts with м.';

export const exercises = {
  listen: [
    ask('Which line do you hear?', [['Hi!', false, HI], ['How are you?', true, HOW], ['Fine.', false, FINE]], { host: heard(clips.howAreYou, 'first line to recognise') }),
    ask('What does the reply mean?', [['Hi!', false, HI], ['How are you?', false, HOW], ['Fine.', true, FINE]], { host: heard(clips.fine, 'second line to recognise') }),
    ask('You see a friend in the park. Which clip says hi?', [
      ['Clip 1', true, HI], ['Clip 2', false, FINE], ['Clip 3', false, HOW],
    ], { option_media: greetingClips }),
    ask('Listen. Which clip answers the question?', [
      ['Clip 1', false, '“Hi!” takes you back to the start.'], ['Clip 2', true, '“Fine” tells your friend how you are.'],
      ['Clip 3', false, 'That repeats the question.'],
    ], { host: heard(clips.howAreYou, 'the question'), option_media: greetingClips }),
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
    { words: 'т / о / т / а', answer: 'та́то', hint: 'dad', explanation: 'Start each half with т. Read та, then то.' },
    { words: 'м / т / а', answer: 'там', hint: 'there', explanation: 'Start like та́то. Finish with the first letter of ма́ма.' },
  ],
  readAll: [
    ask('Which letter goes in the middle of **т_т** for “here”?', [
      ['у', true, 'The middle of тут sounds like the oo in “food”.'], ['о', false, 'о is the last sound in та́то.'], ['а', false, 'а is the middle sound in там.'],
    ]),
    ask('Which word do you hear?', [['тут', true, HERE], ['там', false, THERE], ['так', false, YES]], { host: heard(clips.here, 'question 2') }),
    ask('Which word do you hear?', [['тут', false, HERE], ['там', false, THERE], ['так', true, YES]], { host: heard(clips.yes, 'question 3') }),
    ask('What is this?', [['мак', true, POPPY], ['так', false, YES], ['ма́ма', false, MUM]], { image: { src: closeUp('poppy'), alt: 'A red poppy' } }),
    ask('This is handwriting. Which word is it?', [
      ['тут', true, 'The middle letter goes below the line. That is у.'], ['там', false, 'In там no letter goes below the line.'], ['мак', false, 'мак starts with м. Find the loop below the line instead.'],
    ], { image: { src: handwritingImage('тут'), alt: 'A handwritten word of three letters. The middle letter goes below the line.' } }),
  ],
  pictures: [
    ask('Which sentence fits the picture?', [['Ма́ма тут.', true, 'Mum is here with you in this picture.'], ['Ма́ма там.', false, 'там means there. In this picture that’s the house.'], ['Та́то тут.', false, 'The place fits, but та́то means dad.']],
      { image: { src: scene({ here: 'mum' }), alt: 'Mum is next to you.' } }),
    ask('Where is Dad?', [['Та́то тут.', false, 'тут means here. In this picture Mum is here.'], ['Та́то там.', true, 'Dad is there, by the house.'], ['Ма́ма тут.', false, 'True, but this tells us about Mum.']],
      { image: { src: scene({ here: 'mum', there: 'dad' }), alt: 'Mum is beside you. Dad is by the house.' } }),
    ask('A friend asks **Мак тут?** What do you tell them?', [['Мак там.', true, 'Point to the poppy by the house as you say там.'], ['Мак тут.', false, 'тут means here. Look for the flower by the house.'], ['Ма́ма там.', false, 'Look at the first word. The question is about the flower.']],
      { image: { src: scene({ there: 'poppy' }), alt: 'A poppy is by the house.' } }),
    ask('Ask a friend “Is Dad over there?”', [['Та́то там?', true, 'The question mark turns “Dad is there” into “Is Dad there?”'], ['Та́то тут?', false, 'This asks if Dad is here with you.'], ['Так, та́то там.', false, 'This is the reply. Так means yes.']]),
  ],
  buildSentences: [
    { words: 'тут? / Ма́ма', answer: 'Ма́ма тут?', hint: 'Is Mum here?', explanation: 'Start with Mum. Put the question mark after the place.' },
    { words: 'там. / Мак', answer: 'Мак там.', hint: 'The poppy is there.', explanation: 'Name the flower, then point to the place.' },
    { words: 'Та́то / тут. / там. / Ма́ма', answer: 'Ма́ма тут. Та́то там.', hint: 'Mum is here. Dad is there.', explanation: 'Pair ма́ма with тут and та́то with там.' },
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
    { prompt: 'Who or what is here? Type a sentence.', answers: ['мама тут', 'тато тут', 'мак тут'] },
    { prompt: 'Who or what is over there? Type a sentence.', answers: ['тато там', 'мама там', 'мак там'] },
  ] as TypeWordsItem[],
  check: [
    ask('Which one means “How are you?”', [
      ['Clip 1', false, 'This one means “Hi!”'], ['Clip 2', false, 'This one means “Fine.”'], ['Clip 3', true, 'Listen for the two words in “How are you?”'],
    ], { option_media: greetingClips }),
    ask('Which word means “yes”?', [['так', true, YES], ['там', false, THERE], ['тут', false, HERE]]),
    ask('Which word means “here”?', [['тут', true, HERE], ['там', false, THERE], ['мак', false, POPPY]]),
    ask('**Та́то там.** What does it mean?', [['Dad is there.', true, 'та́то is dad and там puts him over there.'], ['Dad is here.', false, '“Here” is тут.'], ['Is Dad there?', false, 'A question ends with a question mark.']]),
    ask('A friend asks **Ма́ма там?** She is. How do you answer?', [
      ['Так, ма́ма там.', true, 'Так confirms it. Mum is over there.'],
      ['Ма́ма тут.', false, 'This says Mum is here. For “there”, use там.'],
      ['Ма́ма там?', false, 'That repeats the question. Start your answer with так.'],
    ]),
  ],
  listenAgain: [
    ask('Your friend speaks first. Which clip says the same thing back?', [
      ['Clip 1', true, 'Return the greeting with “Hi!”'], ['Clip 2', false, '“Fine” answers a question. Have you heard one yet?'],
      ['Clip 3', false, 'In the park the friends both say hi before the question.'],
    ], { host: heard(clips.anotherHi, 'a new recording'), option_media: greetingClips }),
  ],
  moreMarks: { text: 'так там тут мак там так там', correctWords: ['там'] },
  moreWords: [
    { words: 'к / м / а', answer: 'мак', hint: 'poppy', explanation: 'Begin like ма́ма, then add к.' },
    { words: 'к / а / т', answer: 'так', hint: 'yes', explanation: 'Keep the last two letters of мак. Change the first to т.' },
    { words: 'у / т / т', answer: 'тут', hint: 'here', explanation: 'Put у between the two т letters.' },
    { words: 'а / м / м / а', answer: 'ма́ма', hint: 'mum', explanation: 'Build ма twice.' },
  ],
};

export const handwriting = {
  one: ['М м', 'А а', 'мама'],
  two: ['Т т', 'О о', 'тато', 'там'],
  three: ['У у', 'К к', 'тут', 'так', 'мак'],
  sentences: ['Мама тут.', 'Тато там.'],
};
