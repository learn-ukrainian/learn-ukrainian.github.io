import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonExercise } from '../../../../trail-post/lesson/lesson';
import { backOf, children, cover, driverCard, facing, grown, pile, print, roleCard, sign } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('́', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const shtooka = (uk: string, en: string) => ({ uk, en, voice: 'halia', source: commons + 'Uk-' + bare(uk) + '.ogg' });
const line = (voice: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${voice}`, source: gemini });
const olena = line('Leda'); // also the storyteller, the exercises and a friend who talks with “you”
const nina = line('Zephyr');
const you = line('Puck');

export const recordings = {
  // The conversation at the album
  'marko-q': nina('Це теж твій брат?', 'Is this your brother too?'),
  'my-brother': olena('Так, це мій брат.', 'Yes, that’s my brother.'),
  'and-brother': olena('А в те́бе є брат?', 'And do you have a brother?'),
  'nina-no': nina('Ні, нема́є.', 'No, I don’t.'),
  'nina-sister': nina('У ме́не є сестра́.', 'I have a sister.'),
  'her-name': olena('Як її́ зва́ти?', 'What’s her name?'),
  'lesia-q': nina('Ле́ся. А в те́бе є сестра́?', 'Lesia. And do you have a sister?'),
  no: olena('Ні, нема́є.', 'No, I don’t.'),
  'and-sister': nina('А в те́бе є сестра́?', 'And do you have a sister?'),
  'and-you': olena('А в те́бе?', 'And you?'),
  // A friend asks, you answer
  'ask-brother': olena('У те́бе є брат?', 'Do you have a brother?'),
  'ask-sister': olena('У те́бе є сестра́?', 'Do you have a sister?'),
  'ask-cat': olena('У те́бе є кіт?', 'Do you have a cat?'),
  'ask-photo': olena('У те́бе є фо́то?', 'Do you have a photo?'),
  yes: you('Так, є.', 'Yes, I do.'),
  'you-no': you('Ні, нема́є.', 'No, I don’t.'),
  // You ask, a friend answers
  'you-ask-brother': you('У те́бе є брат?', 'Do you have a brother?'),
  'you-ask-sister': you('У те́бе є сестра́?', 'Do you have a sister?'),
  'have-brother': olena('У ме́не є брат.', 'I have a brother.'),
  'have-sister': olena('У ме́не є сестра́.', 'I have a sister.'),
  'you-have-brother': you('У ме́не є брат.', 'I have a brother.'),
  'you-have-sister': you('У ме́не є сестра́.', 'I have a sister.'),
  'have-none': olena('У ме́не нема́є.', 'I don’t have one.'),
  'mene-zvaty': ohoiko('Мене́ зва́ти', 'My name is'),
  'yak-tebe-zvaty': ohoiko('Як тебе́ зва́ти?', 'What’s your name?', 'episode3'),
  buty: ohoiko('бу́ти', 'to be'),
  ye: shtooka('є', 'there is'),
  nemaie: shtooka('нема́є', 'there isn’t'),
  maty: ohoiko('ма́ти', 'to have'),
  maiu: ohoiko('Я ма́ю', 'I have'),
  // Brothers, people and things
  older: olena('Андрі́й — мій ста́рший брат.', 'Andrii is my older brother.'),
  younger: olena('Це мій моло́дший брат.', 'This is my younger brother.'),
  'only-sister': nina('У ме́не є ті́льки сестра́.', 'I only have a sister.'),
  'also-andrii': olena('Це та́кож Андрі́й.', 'This is also Andrii.'),
  'nina-photo': nina('У ме́не є фо́то.', 'I have a photo.'),
  'nina-maiu-photo': nina('Я ма́ю фо́то.', 'I have a photo.'),
  'car-q': nina('У те́бе є маши́на?', 'Do you have a car?'),
  starshyi: shtooka('ста́рший', 'older'),
  molodshyi: shtooka('моло́дший', 'younger'),
  tilky: shtooka('ті́льки', 'only'),
  bahato: shtooka('бага́то', 'a lot'),
  malo: shtooka('ма́ло', 'little, few, not enough'),
  khlopets: shtooka('хло́пець', 'young man'),
  divchyna: shtooka('ді́вчина', 'young woman'),
  khlopchyk: ohoiko('хло́пчик', 'little boy', 'ph-children'),
  divchynka: ohoiko('ді́вчинка', 'little girl', 'ph-children'),
  mashyna: ohoiko('маши́на', 'car', 'ph-places'),
  takozh: shtooka('та́кож', 'also'),
  tezh: shtooka('теж', 'too'),
  // Words that come back
  brat: ohoiko('брат', 'brother'),
  donka: shtooka('до́нька', 'daughter'),
  dochka: ohoiko('дочка́', 'daughter'),
  diadko: ohoiko('дя́дько', 'uncle'),
  titka: ohoiko('ті́тка', 'aunt'),
  syn: ohoiko('син', 'son'),
  kit: shtooka('кіт', 'cat'),
  foto: { uk: 'фо́то', en: 'photo', voice: 'andriana', source: commons + 'LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-фото-.wav' },
  metro: ohoiko('метро́', 'metro', 'ph-places'),
  nomer: shtooka('но́мер', 'number'),
  driver: ohoiko('воді́й, водійка', 'driver', 'ph-work'),
  'treba-ask': nina('Тре́ба запита́ти.', 'I need to ask.'),
  'ends-4759': nina("чоти́ри, сім, п'ять, де́в'ять", '4, 7, 5, 9'),
  'ends-7459': nina("сім, чоти́ри, п'ять, де́в'ять", '7, 4, 5, 9'),
  tvii: ohoiko('твій', 'your (one friend)'),
  nash: ohoiko('наш', 'our'),
  vash: ohoiko('ваш', 'your (polite or plural)'),
  yikhnii: ohoiko('ї́хній', 'their'),
  'our-uncle': olena('Це наш дя́дько.', 'This is our uncle.'),
  'our-aunt': olena('Це на́ша ті́тка.', 'This is our aunt.'),
  'her-daughter': olena('Це її́ до́нька.', 'This is her daughter.'),
  'your-daughter': olena('Це твоя́ до́нька?', 'Is this your daughter? (to one friend)'),
  'your-photo': olena('Це твоє́ фо́то?', 'Is this your photo? (to one friend)'),
  'your-kids': olena('Це твої́ ді́ти?', 'Are these your children? (to one friend)'),
  'our-photo': olena('Це на́ше фо́то.', 'This is our photo.'),
  'our-kids': olena('Це на́ші ді́ти.', 'These are our children.'),
  'polite-daughter': olena('Це ва́ша до́нька?', 'Is this your daughter? (polite or plural)'),
  'polite-photo': olena('Це ва́ше фо́то?', 'Is this your photo? (polite or plural)'),
  'polite-kids': olena('Це ва́ші ді́ти?', 'Are these your children? (polite or plural)'),
  'their-daughter': olena('Це ї́хня до́нька.', 'This is their daughter.'),
  'their-photo': olena('Це ї́хнє фо́то.', 'This is their photo.'),
  'their-kids': olena('Це ї́хні ді́ти.', 'These are their children.'),
};

type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key) => ({ url: `/audio/a1/lesson-20/${key}.mp3`, text: uk(key) });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const urls = (...items: Key[]) => Object.fromEntries(items.map(key => [uk(key), sound(key).url]));

const spoken = (speaker: string, key: Key) => ({
  speaker, text: uk(key), translationEn: recordings[key].en, audioUrl: sound(key).url, cell: `{${key}}`,
});
const turns = [
  spoken('Nina', 'marko-q'), spoken('Olena', 'my-brother'), spoken('Olena', 'and-brother'), spoken('Nina', 'nina-no'), spoken('Nina', 'nina-sister'),
  spoken('Olena', 'her-name'), spoken('Nina', 'lesia-q'), spoken('Olena', 'no'),
];

/** One question about the marked card. The card alone decides between the two short replies. */
function fromCard(key: 'ask-sister' | 'ask-brother' | 'ask-cat' | 'ask-photo', has: boolean, what: string) {
  const replies = ['yes', 'you-no'] as const;
  return {
    question: uk(key),
    options: replies.map(key => ({ text: uk(key), correct: (key === 'yes') === has })),
    optionWhy: replies.map(key => (key === 'yes') === has
      ? `The card says ${has ? 'yes' : 'no'} beside “${what}”.` : `Beside “${what}” the card says ${has ? 'yes' : 'no'}.`),
    sounds: [sound(has ? 'yes' : 'you-no'), sound(key)],
  };
}

const pronouns = ['ме́не', 'те́бе'];
/** One gap. A quiz keeps the whole line silent until the learner has chosen; a fill-in would play it first. */
function pronoun(key: 'you-ask-brother' | 'you-have-brother' | 'you-ask-sister' | 'you-have-sister', who: string) {
  const asks = key.startsWith('you-ask');
  const answer = pronouns[asks ? 1 : 0];
  return {
    question: uk(key).replace(answer, '___'), options: pronouns.map(text => ({ text, correct: text === answer })), sounds: [sound(key)],
    optionWhy: asks
      ? [`This would ask whether you have a ${who} yourself.`, `You’re asking your friend, so it’s у те́бе.`]
      : [`You’re talking about yourself, so it’s у ме́не.`, `This would tell your friend about your friend’s own ${who}.`],
  };
}

function whichBrother(key: 'starshyi' | 'molodshyi', number: number) {
  const older = key === 'starshyi';
  return {
    question: 'Which brother does this word describe?',
    host: { kind: 'audio', url: sound(key).url, label: `Recording ${number}` },
    options: [{ text: 'Andrii, Olena’s older brother', correct: older }, { text: 'Marko, Olena’s younger brother', correct: !older }],
    optionWhy: older ? ['ста́рший means “older”. That’s Andrii.', 'The word for Marko is моло́дший, “younger”.']
      : ['The word for Andrii is ста́рший, “older”.', 'моло́дший means “younger”. That’s Marko.'],
    sounds: [sound(key)],
  };
}

function howMany(count: 1 | 9) {
  const enough = count === 9;
  return {
    question: enough ? 'Nina finds a second pile. How does it look for four places?' : 'How does this pile look for four places?', image: pile(count),
    options: [{ text: uk('bahato'), correct: enough }, { text: uk('malo'), correct: !enough }],
    optionWhy: enough ? ['Nine prints for four places is a lot.', 'There are nine prints here. Four would do.']
      : ['There’s only one print here.', 'One print for four places is not enough.'],
    sounds: [sound(enough ? 'bahato' : 'malo')],
  };
}

function ending(key: 'ends-4759' | 'ends-7459', card: string) {
  const same = key === 'ends-4759';
  return {
    question: `Nina reads out the ending on the ${card} card. Is it the same as 4759?`,
    host: { kind: 'audio', url: sound(key).url, label: `The ${card} card` },
    options: [{ text: 'Yes, it’s the same', correct: same }, { text: 'No, it’s different', correct: !same }],
    optionWhy: same ? ['All four digits are in the same order, 4, 7, 5, 9.', 'Nina read 4, 7, 5, 9. That is the ending in the notebook.']
      : ['Nina read 7, 4, 5, 9. The notebook has the 4 before the 7.', 'The first two digits have changed places. Nina read 7, 4, 5, 9.'],
    sounds: [sound(key)],
  };
}

export const exercises = [
  {
    kind: 'match', name: 'Who is who to whom?',
    instruction: 'Match each word to the pair it describes. “Andrii to Olena” means who Andrii is for Olena.',
    pairs: [
      { left: uk('diadko'), right: 'Petro to Olena', why: 'Petro is Olena’s uncle.' },
      { left: uk('brat'), right: 'Andrii to Olena', why: 'Andrii is Olena’s brother.' },
      { left: uk('titka'), right: 'Olha to Olena', why: 'Olha is Olena’s aunt.' },
      { left: uk('donka'), right: 'Sofiia to Iryna', why: 'Sofiia is Iryna’s daughter.' },
    ],
    sounds: urls('diadko', 'brat', 'titka', 'donka'),
  },
  {
    kind: 'quiz', name: 'Answer from the card',
    instruction: 'The card is yours for four questions. Choose the short reply that fits its mark.',
    questions: [
      fromCard('ask-sister', false, 'sister'), fromCard('ask-brother', true, 'brother'),
      fromCard('ask-cat', true, 'cat'), fromCard('ask-photo', false, 'photo'),
    ],
  },
  {
    kind: 'quiz', name: 'Me or you?',
    instruction: 'You ask a friend, then you answer for yourself. A question mark shows that you’re asking. Complete each line.',
    questions: [pronoun('you-ask-brother', 'brother'), pronoun('you-have-brother', 'brother'), pronoun('you-ask-sister', 'sister'), pronoun('you-have-sister', 'sister')],
  },
  {
    kind: 'quiz', name: 'Andrii or Marko?',
    instruction: 'Play each word and choose the brother it describes.',
    questions: [whichBrother('molodshyi', 1), whichBrother('starshyi', 2), whichBrother('starshyi', 3), whichBrother('molodshyi', 4)],
  },
  {
    kind: 'sort', name: 'First print or second?',
    instruction: 'Put each word with the print it fits.',
    groups: {
      'First print, a little child': [
        { text: uk('khlopchyk'), why: 'This is Andrii in the first print, a little boy.' },
        { text: uk('divchynka'), why: 'This is Olena in the first print, a little girl.' },
      ],
      'Second print, a young adult': [
        { text: uk('khlopets'), why: 'This is Andrii in the second print, a young man.' },
        { text: uk('divchyna'), why: 'This is Olena in the second print, a young woman.' },
      ],
    },
    sounds: urls('khlopchyk', 'divchynka', 'khlopets', 'divchyna'),
  },
  {
    kind: 'quiz', name: 'Two last checks',
    instruction: 'The page has four empty places, and the number in Olena’s notebook ends in 4759. Compare each pile and each card with them.',
    questions: [howMany(1), howMany(9), ending('ends-7459', 'first'), ending('ends-4759', 'second')],
  },
  {
    kind: 'talk', name: 'Both sides of the table',
    instruction: 'Cover Nina’s lines and speak for her. Then change places and speak for Olena. The English is there when you need it.',
    exchanges: turns.map(({ cell: _, ...exchange }) => exchange),
  },
  {
    kind: 'type', name: 'Four words to keep',
    instruction: 'Cover the word lists above. Play each word and type it without a stress mark.',
    rows: ['абгеи', 'іклмо', 'птхць'].map(row => [...row]),
    items: (['malo', 'khlopets', 'tilky', 'bahato'] as const).map(key => ({
      prompt: recordings[key].en, sound: sound(key), answers: [bare(uk(key))],
    })),
  },
] satisfies LessonExercise[];

function joined(text: string) {
  const { width, strokes } = layoutHandwriting(text);
  return {
    width, height: HANDWRITING_HEIGHT, alt: `Joined handwriting for ${text}`,
    svg: `<rect width="${width}" height="${HANDWRITING_HEIGHT}" fill="#fffae8"/><path d="M0 36H${width}M0 60H${width}" stroke="#99bbd2"/>`
      + `<g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" fill="none">`
      + strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('') + '</g>',
  };
}

const linked = (voice: string) => new Intl.ListFormat('en').format(Object.values(recordings)
  .filter(r => r.voice === voice && r.source.startsWith(commons)).map(r => `[${r.uk}](${r.source})`));

export const lesson: Lesson = {
  number: 20,
  title: 'Do you have a brother?',
  subtitle: 'One more question before going home',
  description: 'Ask a friend about brothers and sisters, answer in full or in two words, and turn the question round.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'The evening class is over and the door is open. But Nina is still looking at the album. Who is that boy at the end of the row?',
    text: [
      'She knows the man in green. The boy in the striped top is new to her. One question about him turns into a short talk about brothers and sisters.',
      'By the end you’ll be able to ask a friend about their family, give a full answer or a very short one, and ask the same thing back. A pen and a few slips of paper will come in handy.',
    ],
  },
  parts: [
    { id: 'album', title: 'Back in the album', blocks: [
      { p: 'Nina has just put the photo of Olena’s cousins back in its place. The parents are Petro and Olha. Do you still remember what they are to Olena?' },
      { scene: facing },
      { p: 'Petro is her {diadko} (uncle) and Olha is her {titka} (aunt). Olena can introduce them for herself and her brothers. {our-uncle} “This is our uncle.” {our-aunt} “This is our aunt.”' },
      { p: 'The girl stands below Olha. {her-daughter} “This is her daughter.”' },
      { scene: print() },
      { p: 'Beside the cousins’ photo is the big family print from lesson 18. In green, on the left, is Olena’s {brat} (brother) Andrii. His wife Iryna and their {donka} (daughter) Sofiia are in the small print, tucked in behind this one.' },
      { exercise: exercises[0] },
    ] },
    { id: 'main-text', title: 'The boy in the striped top', blocks: [
      { scene: print('Marko') },
      { p: 'Nina’s finger moves across the print. It passes Olena and stops at the boy with fair hair. Her question has a word you know, {tezh} (too).' },
      { table: turns.map(({ speaker, cell, translationEn }) => [speaker, cell, translationEn]) },
      { p: 'The boy is Olena’s brother **Марко́** (Marko). Each friend asks about the other’s family, and each of them hears a “no”. Who has a sister, and who has two brothers?' },
      { p: 'Nina has a sister, Lesia. Olena has Andrii and Marko, and no sister. If you cover the Ukrainian, which of Olena’s four lines can you still say?' },
    ] },
    { id: 'answers', title: 'Yes, I do. No, I don’t.', blocks: [
      { p: 'Olena and Nina can each fill in a card. A tick means yes and a cross means no.' },
      { pictures: [
        { ...roleCard('Olena', { brother: true, sister: false }), caption: 'Olena’s answers' },
        { ...roleCard('Nina', { brother: false, sister: true }), caption: 'Nina’s answers' },
      ] },
      { p: 'Suppose the first card is yours. A friend asks {ask-brother} “Do you have a brother?” You answer {yes} “Yes, I do.” The little word {ye} means “there is”. It belongs to the verb {buty} (to be), and a short “yes” brings it along.' },
      { p: 'With Nina’s card the question is the same and the answer is {you-no} “No, I don’t.” The word {nemaie} means “there isn’t”.' },
      { p: 'That reply is complete with **нема́є**. A noun after it would have to change its form, so for now the full stop is your friend.' },
      { heading: 'The full answer' },
      { p: 'You may want to say who you do have. The question and the answer have the same three parts.' },
      { head: ['You ask', 'Your friend answers'], table: [['{you-ask-brother}', '{have-brother}'], ['{you-ask-sister}', '{have-sister}']] },
      { p: 'The beginning tells you who has someone, **у те́бе** for a friend and **у ме́не** for yourself. Then comes **є**. The brother or sister comes last.' },
      { p: 'English starts with “I”. Ukrainian says something closer to “with me there is a sister”. It’s easiest to keep **у ме́не є** (I have) and **у те́бе є** (you have) as whole phrases and change only the last word. When the answer is no, the phrase is {have-none} “I don’t have one.” It stops there too.' },
      { p: 'You already know both words from introductions. {mene-zvaty} begins “My name is”, and {yak-tebe-zvaty} asks a friend “What’s your name?” There the stress is on the second syllable, **мене́** and **тебе́**. After **у** and **в** it moves to the first, **ме́не** and **те́бе**.' },
      { heading: 'A card for you' },
      { scene: scene('reader-and-cat') },
      { p: 'This reader has company, a {kit} (cat). The next card has a cat on it too.' },
      { pictures: [roleCard('Your card', { brother: true, sister: false, cat: true, photo: false })] },
      { exercise: exercises[1] },
      { exercise: exercises[2] },
      { heading: 'And you?' },
      { p: 'Nina doesn’t stop after her sister’s name. She asks {and-sister} “And do you have a sister?” When the topic is clear, {and-you} (And you?) is enough.' },
      { p: 'After the vowel **а**, the little word **у** becomes **в**. The meaning stays the same, and the two vowels don’t run together.' },
    ] },
    { id: 'brothers', title: 'Older and younger', blocks: [
      { scene: print('Andrii', 'Marko') },
      { p: 'Nina wants to keep the two apart. Olena starts on the left. {older} “Andrii is my older brother.” Then she points to Marko. {younger} “This is my younger brother.”' },
      { p: 'The new words are {starshyi} (older) and {molodshyi} (younger). They stand between **мій** and **брат**, as “older” does in “my older brother”.' },
      { p: 'Nina has just one name to give, and one word says so, {tilky} (only). {only-sister} “I only have a sister.”' },
      { exercise: exercises[3] },
      { heading: 'Two captions by hand' },
      { p: 'In the album the captions are in italics, *старший брат* and *молодший брат*. In joined writing both words have **ш**, **и** and **й** in a row at the end. **Ш** goes down three times, **и** and **й** twice each, and **й** has its short curve on top.' },
      { scene: joined('старший брат') },
      { scene: joined('молодший брат') },
      { p: 'Copied once each on paper, the captions are ready for the album. With the models covered, can you write them again and count seven strokes down from **ш** to **й**?' },
    ] },
    { id: 'prints', title: 'The same door', blocks: [
      { p: 'Two loose prints have slipped out from behind the page. They show the same door and the same two people, many years apart. The colours of their clothes give them away.' },
      { pictures: [{ ...children, caption: 'The first print' }, { ...grown, caption: 'The second print' }] },
      { p: 'It’s Andrii and Olena. In the first print he’s a {khlopchyk} (little boy) and she’s a {divchynka} (little girl). In the second he’s a {khlopets} (young man) and she’s a {divchyna} (young woman). Both words fit teenagers too.' },
      { p: 'A caption can point out that someone is in both prints. There you may see {takozh} (also). It means the same as **теж** (too). A caption under the second print could be {also-andrii} “This is also Andrii.”' },
      { exercise: exercises[4] },
      { p: 'Olena puts the first print away. Nina is still holding the second. The word {foto} is “photo”, and she says {nina-photo} “I have a photo.” She could also say {nina-maiu-photo} That means the same.' },
      { p: '**Ма́ю** comes from {maty} (to have). It looks just like **ма́ти** (mother) under Mariia’s portrait, but it’s another word. You can say {maiu} about people too, but the word for a brother or sister then changes its form. Lesson 29 shows you how. Until then, **у ме́не є** is the easier choice for them.' },
      { heading: 'Before they go' },
      { p: 'The last page of the album has four empty places, so Olena needs four prints. The word {malo} means “little, few, not enough”. Its opposite is {bahato}, “a lot”.' },
      { p: 'It’s dark outside. Nina asks {car-q} “Do you have a car?” A {mashyna} (car) would be nice, but Olena’s answer is {no}' },
      { pictures: [{ ...driverCard, caption: 'One of two cards on the board by the door' }] },
      { p: 'Two drivers have left their cards on the board. The words {driver} (driver) are for a man and for a woman, and {nomer} is “number”. Olena once wrote down a good driver’s number. In her notebook it ends in 4759. Which card is it?' },
      { exercise: exercises[5] },
      { p: 'Now they know which driver to call. But Nina has looked through the door and seen another word she can read, {metro} (metro).' },
      { pictures: [{ ...sign, caption: 'Across the street' }] },
      { p: 'They won’t need the driver tonight. There’s still time for one more round of questions on the way.' },
    ] },
    { id: 'cards', title: 'Your turn to ask', blocks: [
      { exercise: exercises[6] },
      { heading: 'Whose card is it?' },
      { p: 'There are two new cards. One person has only a brother. The other has a brother and a sister. You can copy both cards onto slips of paper and turn them face down.' },
      { pictures: [
        { ...roleCard('Card A', { brother: true, sister: false }) }, { ...roleCard('Card B', { brother: true, sister: true }) },
      ] },
      { p: 'With a partner, one of you picks up a card and keeps it hidden. The other asks two questions, first about a brother and then about a sister. Which card is it? The person with the card gives one full answer and one short one, then asks {and-you}' },
      { p: 'On your own, you can ask each question aloud before you uncover the reply beside it.' },
      { table: [
        ['A brother?', '{have-brother}'], ['A sister?', '{no}'],
      ] },
      { p: 'Was the first answer enough to choose a card? No, because both people have a brother. Only the second question tells you that this is Card A.' },
      { p: 'Sometimes a reply isn’t the one you were waiting for. Then you can put the question once more and look at the back of the card together.' },
      { pictures: [backOf('Card A', ['brother']), backOf('Card B', ['brother', 'sister'])] },
      { p: 'Now it’s your turn to answer. You can be the person with Card B, or you can speak about your own family. Nobody needs to know which.' },
      { heading: 'A family from a legend' },
      { p: 'Kyiv has a famous family of its own. In an old legend three brothers, Kyi, Shchek and Khoryv, and their sister Lybid build a town. They name it after Kyi, the eldest. What would Lybid say to {ask-brother} And Kyi to {ask-sister}' },
      { p: 'Both can say {yes}' },
    ] },
    { id: 'words', title: 'Words to take home', blocks: [
      { heading: 'Words to use' },
      { p: 'With a brother or a sister, **у ме́не є** is the phrase to use for now. After {maiu} those words change.' },
      { list: cards('buty', 'ye', 'nemaie', 'have-brother', 'have-sister', 'maty', 'maiu', 'starshyi', 'molodshyi', 'tilky', 'bahato', 'malo', 'khlopets', 'divchyna', 'mashyna') },
      { heading: 'Words to recognise' },
      { list: cards('khlopchyk', 'divchynka', 'takozh') },
      { exercise: exercises[7] },
      { heading: 'Whose family?' },
      { scene: scene('family-photo') },
      { p: 'Everyone in this frame belongs to one **роди́на**, “family, including close relatives”. The words from lesson 19 fit all of them. For a {syn} (son) they are {tvii}, {nash}, {vash} and {yikhnii}. For a daughter, a photo and children the endings change.' },
      { list: cards('your-daughter', 'polite-daughter', 'their-daughter', 'your-photo', 'our-photo', 'polite-photo', 'their-photo', 'your-kids', 'our-kids', 'polite-kids', 'their-kids') },
      { p: 'For “daughter” you may also hear {dochka}. It means the same as **до́нька**.' },
      { p: 'Andrii is the older brother and Marko the younger one. But how old are they? Nina doesn’t know, so she says {treba-ask} “I need to ask.” In lesson 21 she does.' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads [essential words and phrases](${anna}ph-essential/), [places](${anna}ph-places/), [work](${anna}ph-work/) and [words about children](${anna}ph-children/). Her question «${uk('yak-tebe-zvaty')}» is from her podcast episode on [introducing yourself](${anna}episode3/). We trimmed the clips and adjusted their volume.`,
      `Halia Raptova reads ${linked('halia')}, recorded by Nicolas Vion for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). Andriana (Po ukraińsku) reads ${linked('andriana')} for Lingua Libre ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)). These clips were trimmed and their volume adjusted.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the album, the cards and the handwriting. Two prints are based on objects in the Ivan Honchar Museum in Kyiv. The reader wears [an embroidered shirt from Berezna](https://honchar.org.ua/collections/detail/3275). The framed picture follows [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko, 1941. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The legend of the brothers and their sister comes from the Primary Chronicle.',
    ],
  },
};
