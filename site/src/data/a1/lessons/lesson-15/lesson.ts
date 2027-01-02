import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterImage } from '../../../../components/letterStrokes';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonExercise } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { desk, picture, type ObjectName } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('́', '');
const fromPage = (page: string) => (uk: string, en: string) => ({ uk, en, voice: 'anna', source: anna + page });
const essential = fromPage('ph-essential/');
const work = fromPage('ph-work/');
const education = fromPage('ph-education/');
const places = fromPage('ph-places/');
const halia = (uk: string, en: string) => ({ uk, en, voice: 'halia', source: commons + 'Uk-' + bare(uk) + '.ogg' });
const google = (name: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });
const leda = google('Leda');
const zephyr = google('Zephyr');
const again = { vona: { ...first.vona, en: 'she, it' }, ni: first.ni, tut: first.tut, de: first.de, khto: first.khto };

export const recordings = {
  ...again,
  teacher: work('вчи́тель · вчи́телька', 'teacher'),
  doctor: work('лі́кар · лі́карка', 'doctor'),
  student: work('студе́нт · студе́нтка', 'student'),
  engineer: work('інжене́р · інжене́рка', 'engineer'),
  programmer: work('програмі́ст · програмі́стка', 'programmer'),
  vodii: halia('воді́й', 'driver'),
  robota: work('робо́та', 'work'),
  koleha: halia('коле́га', 'colleague'),
  zoshyt: education('зо́шит', 'notebook'),
  ruchka: education('ру́чка', 'pen'),
  olivets: education('оліве́ць', 'pencil'),
  slovnyk: education('словни́к', 'dictionary'),
  pidruchnyk: education('підру́чник', 'textbook'),
  vprava: halia('впра́ва', 'exercise'),
  chy: halia('чи', 'opens a yes-or-no question, or means “or”'),
  abo: halia('або́', 'or'),
  a: halia('а', 'and, what about'),
  ne: halia('не', 'not'),
  vin: essential('він', 'he, it'),
  vono: essential('воно́', 'it'),
  tse: essential('це', 'this'),
  shcho: essential('що', 'what'),
  ty: essential('ти', 'you (one friend)'),
  please: essential('будь ла́ска', 'please'),
  mii: essential('мій', 'my (masculine)'),
  moia: halia('моя́', 'my (feminine)'),
  moie: halia('моє́', 'my (neuter)'),
  tam: places('там', 'there'),
  misto: places('мі́сто', 'city'),
  imia: { uk: 'ім’я́', en: 'first name', voice: 'svitlana', source: commons + 'Uk-ім’я.ogg' },
  foto: { uk: 'фо́то', en: 'photo', voice: 'andriana', source: commons + 'LL-Q8798_(ukr)-Po_ukraińsku_(Andriana)-фото-.wav' },
  ukrainskyi: halia('украї́нський', 'Ukrainian (masculine)'),
  ukrainska: { uk: 'украї́нська', en: 'Ukrainian (feminine)', voice: 'tohaomg', source: commons + 'LL-Q8798_(ukr)-Tohaomg-українська.wav' },
  mova: halia('мо́ва', 'language'),
  tekst: halia('текст', 'text'),
  rechennia: halia('ре́чення', 'sentence'),
  pysaty: halia('писа́ти', 'to write'),
  ask: leda('Чи це мій зо́шит?', 'Is this my notebook?'),
  deny: zephyr('Ні, це не зо́шит.', 'No, it isn’t a notebook.'),
  where: leda('А де зо́шит?', 'Then where’s the notebook?'),
  here: zephyr('Він тут.', 'It’s here.'),
  pen: leda('А ру́чка?', 'What about the pen?'),
  there: zephyr('Вона́ там.', 'It’s there.'),
  photo: leda('А моє́ фо́то?', 'And my photo?'),
  found: zephyr('Воно́ тут!', 'It’s here!'),
  wherebook: leda('Де зо́шит?', 'Where’s the notebook?'),
  wherepen: leda('Де ру́чка?', 'Where’s the pen?'),
  wherephoto: leda('Де фо́то?', 'Where’s the photo?'),
  with: leda('Чи це зо́шит?', 'Is this a notebook?'),
  correction: zephyr('Ні, це не зо́шит, це ру́чка.', 'No, it isn’t a notebook, it’s a pen.'),
  choice: leda('Це ру́чка чи оліве́ць?', 'Is this a pen or a pencil?'),
  negative: leda('Ні, це оліве́ць.', 'No, it’s a pencil.'),
  no: leda('Ні, це фо́то.', 'No, it’s a photo.'),
  notpen: leda('Це не ру́чка, це оліве́ць.', 'It isn’t a pen, it’s a pencil.'),
  notphoto: leda('Це не фо́то, це ру́чка.', 'It isn’t a photo, it’s a pen.'),
  whothis: zephyr('Хто це?', 'Who’s this?'),
  mycolleague: leda('Це мій коле́га.', 'This is my colleague.'),
  whatthis: leda('Що це?', 'What’s this?'),
  mywork: zephyr('Це моя́ робо́та.', 'This is my work.'),
  bluebook: zephyr('Ні, це кни́жка.', 'No, it’s a book.'),
  without: leda('Це зо́шит?', 'Is this a notebook?'),
  either: leda('Зо́шит або́ словни́к, будь ла́ска.', 'A notebook or a dictionary, please.'),
  mynotebook: zephyr('Це мій зо́шит.', 'This is my notebook.'),
  mypen: zephyr('Це моя́ ру́чка.', 'This is my pen.'),
  penhere: zephyr('Вона́ тут.', 'It’s here.'),
  bookthere: zephyr('Він там.', 'It’s there.'),
  photothere: zephyr('Воно́ там.', 'It’s there.'),
  youhere: zephyr('Ти тут?', 'Are you here?'),
  noandyou: leda('Ні. А ти?', 'No. And you?'),
  andyou: leda('А ти?', 'And you?'),
  myzoshyt: leda('мій зо́шит', 'my notebook'),
  myolivets: leda('мій оліве́ць', 'my pencil'),
  myslovnyk: leda('мій словни́к', 'my dictionary'),
  myruchka: leda('моя́ ру́чка', 'my pen'),
  myknyzhka: leda('моя́ кни́жка', 'my book'),
  myknyha: leda('моя́ кни́га', 'my book'),
  myfoto: leda('моє́ фо́то', 'my photo'),
  mymisto: leda('моє́ мі́сто', 'my city'),
  myimia: leda('моє́ ім’я́', 'my first name'),
  ukrmova: leda('украї́нська мо́ва', 'Ukrainian language'),
  ukrtext: leda('украї́нський текст', 'Ukrainian text'),
};
const words = {
  ...recordings,
  knyha: { uk: 'кни́га', en: 'book' },
  knyzhka: { uk: 'кни́жка', en: 'book' },
};
type Key = keyof typeof words;
type Spoken = keyof typeof recordings;
const spoken = (key: Key): key is Spoken => key in recordings;
const uk = (key: Key) => words[key].uk;
const url = (key: Spoken) => `/audio/a1/lesson-${key in again ? '01' : '15'}/${key}.mp3`;
const sound = (key: Spoken) => ({ text: uk(key), url: url(key) });
const cards = (...keys: Spoken[]) => keys.map(key => ({ ...sound(key), en: words[key].en }));
const sounds = (keys: Key[]) => Object.fromEntries(keys.filter(spoken).map(key => [uk(key), url(key)]));
const tile = (key: Key, why: string) => ({ text: uk(key), why });
const roles: Spoken[] = ['teacher', 'doctor', 'student', 'engineer', 'programmer', 'vodii'];
const things: Key[] = ['zoshyt', 'ruchka', 'olivets', 'knyzhka', 'slovnyk', 'pidruchnyk'];
const talk: Spoken[] = ['ask', 'deny', 'where', 'here', 'pen', 'there', 'photo', 'found'];
const show = (keys: Key[]) => keys.map(key => [spoken(key) ? `{${key}}` : `**${uk(key)}**`, words[key].en]);

const drawings: [ObjectName, Key, string][] = [
  ['pen', 'ruchka', 'A red barrel with a clip and a ballpoint'],
  ['dictionary', 'slovnyk', 'Alphabet tabs down the edge'],
  ['notebook', 'zoshyt', 'Wire loops along the spine and a blank name label'],
  ['book', 'knyzhka', 'A blue cover with a flower and a ribbon bookmark'],
  ['pencil', 'olivets', 'A sharpened point and an eraser'],
  ['textbook', 'pidruchnyk', 'A yellow cover with a sum and three answer spaces'],
];
const letters = ['A', 'B', 'C', 'D', 'E', 'F'];
const pairs = (['olivets', 'knyzhka', 'pidruchnyk', 'ruchka', 'zoshyt', 'slovnyk'] as const).map(key => {
  const index = drawings.findIndex(([, word]) => word === key);
  return { left: uk(key), right: letters[index], why: drawings[index][2] + '.' };
});
const clues = (my: Key, ...nouns: Key[]) => nouns.map(noun => tile(noun, `${uk(my)} ${uk(noun)}`));

type Choice = [text: string, reason: string];
const quiz = (question: string, key: Spoken, why: string, ...others: Choice[]) => ({
  question,
  options: [{ text: uk(key), correct: true }, ...others.map(([text]) => ({ text, correct: false }))],
  optionWhy: [why, ...others.map(([, reason]) => reason)],
  sounds: [sound(key)],
});

const gap = (key: Spoken, answer: 'Ні' | 'не'): FillInQuestionProps => ({
  sentence: uk(key).replace(answer, '___'), answer, mode: 'form-choice', sound: sound(key),
  options: answer === 'Ні' ? ['Ні', 'Не'] : ['ні', 'не'],
  optionWhy: answer === 'Ні'
    ? ['Ні answers the question. The comma marks the pause before the correction.', 'Не belongs with the word you’re ruling out. It can’t answer on its own here.']
    : ['Ні means “no” and can stand alone. The gap here needs “not”.', 'Не goes just before the thing you’re ruling out.'],
});
const shuffled: Spoken[] = ['here', 'ask', 'where', 'deny'];
const exercises: LessonExercise[] = [
  {
    kind: 'sort', name: 'Two piles of cards',
    instruction: 'Tap a card, then choose its pile. Some cards already show two forms of the same job title. Ask “Who’s this?” or “What’s this?” in Ukrainian as you sort.',
    groups: {
      People: roles.map(key => tile(key, `Хто це? The card names a person (${words[key].en}).`)),
      Things: things.map(key => tile(key, `Що це? The card names an object (${words[key].en}).`)),
    },
    sounds: sounds([...roles, ...things]),
  },
  {
    kind: 'quiz', name: 'Here or there?',
    instruction: 'Without looking back at the picture or the replies above, say Nina’s answer to each question. Then choose it. She’s beside the table, a few steps from the chair.',
    questions: [
      quiz('Де зо́шит?', 'here', 'Він stands for the notebook. It’s here beside Nina.',
        ['Він там.', 'That puts the notebook over by the chair.'], ['Вона́ тут.', 'Вона́ fits ру́чка. For зо́шит you need він.']),
      quiz('Де ру́чка?', 'there', 'Вона́ stands for the pen. It’s over on the chair.',
        ['Воно́ там.', 'Воно́ fits фо́то. For ру́чка you need вона́.'], ['Вона́ тут.', 'The pen is over on the chair.']),
      quiz('Де фо́то?', 'found', 'Воно́ stands for the photo. Nina has just uncovered it.',
        ['Він тут!', 'Він fits зо́шит. For фо́то you need воно́.'], ['Воно́ там!', 'The photo is right beside Nina.']),
    ],
  },
  {
    kind: 'match', name: 'Six labels for six pictures',
    instruction: 'Match each label to the letter under its picture. For the book, choose the blue one with the ribbon.',
    pairs, sounds: sounds(things),
  },
  {
    kind: 'sort', name: 'Which word for “it”?',
    instruction: 'Say “my” with each word, then choose the word you’d use for “it”. Each pile takes three words.',
    groups: {
      він: clues('mii', 'zoshyt', 'olivets', 'slovnyk'),
      вона́: clues('moia', 'ruchka', 'knyzhka', 'knyha'),
      воно́: clues('moie', 'foto', 'misto', 'imia'),
    },
    sounds: sounds(['zoshyt', 'olivets', 'slovnyk', 'ruchka', 'knyzhka', 'knyha', 'foto', 'misto', 'imia']),
  },
  {
    kind: 'fill-in', name: 'A wrong guess',
    instruction: 'Choose the missing word. Say the whole reply, then play it to check where the speaker pauses. Is the object a pen or a pencil? Ask in Ukrainian. Then ask for a notebook or a dictionary. Either will do.',
    items: [gap('negative', 'Ні'), gap('notphoto', 'не'), gap('notpen', 'не'), gap('no', 'Ні')],
  },
  {
    kind: 'quiz', name: 'What’s marked on the page?',
    instruction: 'First copy the three labels above by hand, joining the letters. Then choose the Ukrainian label for each part of the writing task.',
    questions: [
      quiz('What does the bracket beside all three lines mark?', 'tekst',
        'The bracket takes in the entire passage.', [uk('pysaty'), 'This is what you do with a pen. The bracket marks the whole printed passage.']),
      quiz('Which label goes on the yellow book with a sum on its cover?', 'pidruchnyk',
        'This is the book the class learns from.', [uk('slovnyk'), 'The volume with alphabet tabs is for looking up words.']),
      quiz('What does the blue line under the first few words mark?', 'rechennia',
        'The blue line picks out one complete sentence.', [uk('mova'), 'That word means “language”.']),
      quiz('Number 3 asks you to rewrite two sentences about a notebook so they’re about a pen. What is this kind of task called?', 'vprava',
        'The number marks one exercise inside the book.', [uk('zoshyt'), 'You can write the answer in this.']),
    ],
  },
  {
    kind: 'type', name: 'Four things to pack',
    instruction: 'Listen and type each word without the stress mark. Before you move on, say it again with “my”.',
    rows: ['цукен', 'шзіва', 'пролч', 'сить'].map(row => [...row]),
    items: (['slovnyk', 'ruchka', 'zoshyt', 'olivets'] as const).map((key, index) => ({
      prompt: `Word ${index + 1}`, answers: [bare(uk(key))], sound: sound(key),
    })),
  },
  {
    kind: 'order', name: 'Your side of the table',
    instruction: 'Put the first four turns in order without looking back. Olena starts with a guess. Then answer her next two questions aloud as Nina, pointing to each place.',
    items: shuffled.map(uk), correct_order: [1, 3, 2, 0], sounds: sounds(shuffled),
    explanation: 'The guess gets a no. Olena then asks where the notebook is, and Nina points it out. The pen is on the chair and the photo is on the table.',
  },
];

const reads = (voice: string) => Object.values(recordings).filter(item => item.voice === voice)
  .map(({ uk, source }) => `[${uk}](${source})`).join(', ');
const labels = ['zoshyt', 'olivets', 'ruchka'] as const;

export const lesson: Lesson = {
  number: 15,
  title: 'Is this a notebook?',
  subtitle: 'Finding three things after class',
  description: 'Ask whether a notebook is yours, correct a guess and tell a friend where to find a pen or a photo.',
  sounds: Object.fromEntries((Object.keys(recordings) as Spoken[]).map(key => [key, sound(key)])),
  cover: {
    scene: desk(false),
    lead: 'Everyone’s ready to go home. Somehow everyone’s things have ended up in one bag.',
    text: [
      'Olena and Nina shared a table at an evening class. Now Mariia empties the bag onto the table. A folded handout covers something blue.',
      'By the time the three friends leave, you’ll be able to ask if something is yours and help someone else find what they’ve lost.',
    ],
  },
  parts: [
    {
      id: 'cards', title: 'The cards left on the table',
      blocks: [
        { p: 'The class has been talking about work. Nina holds up a picture of a man. {whothis} (“Who’s this?”) Olena knows him. {mycolleague} (“This is my colleague.”)' },
        { p: 'Next comes a page in Nina’s handwriting. {whatthis} (“What’s this?”) {mywork} (“This is my work.”)' },
        { heading: 'Who’s this?' },
        { p: 'Each picture has a job title on the back. Five cards give two forms, one for a man and one for a woman. The driver’s card shows just the one used for the man in the picture.' },
        { list: cards(...roles) },
        { heading: 'What’s this?' },
        { p: 'Six loose labels go with the things the friends brought to class. The dictionary and the textbook are both books. One helps you look up a word. The other has a lesson to work through.' },
        { table: show(things) },
        { p: 'The label {pidruchnyk} goes on the book the class learns from. Inside, {vprava} marks an exercise.' },
        { exercise: exercises[0] },
      ],
    },
    {
      id: 'main-text', title: 'A corner of blue',
      blocks: [
        { p: 'The bag blocks Olena’s view of the notebook. All she can see is a blue corner sticking out from under the handout. Nina is beside the table.' },
        { table: talk.map((key, index) => [index % 2 ? 'Nina' : 'Olena', `{${key}}`, words[key].en]) },
        { scene: desk(true) },
        { p: 'The blue corner belongs to a book. Nina could also have answered {bluebook} (“No, it’s a book.”) The photo was under the same sheet. The pen had slipped off the table onto the chair.' },
      ],
    },
    {
      id: 'point', title: 'Two things here, one over there',
      blocks: [
        { p: 'Nina taps the green cover. The notebook is {tut}, “here”. For the pen she points across to the chair. It’s {tam}, “there”.' },
        { p: 'Once she’s asked where the notebook is, Olena can leave out “where”. The word {a} brings in the next thing she’s looking for. Her short question {pen} means “What about the pen?”' },
        { p: '{wherebook} {here}' },
        { p: '{wherepen} {there}' },
        { p: '{wherephoto} {found}' },
        { p: 'In English, all three replies start with “it”. Nina uses three different words. She uses {vin} for the notebook, {vona} for the pen and {vono} for the photo.' },
        { exercise: exercises[1] },
      ],
    },
    {
      id: 'labels', title: 'The labels go back on',
      blocks: [
        { p: 'Nina has found her pencil on the table. It has an eraser at one end. Olena’s pen has a clip. That still leaves three books and a spiral notebook to sort out.' },
        { pictures: drawings.map(([name, , alt], index) => ({ src: picture(name), alt, caption: letters[index] })) },
        { exercise: exercises[2] },
        { p: 'The blue book has two labels, **кни́жка** and **кни́га**. Both mean “book”. Either fits.' },
        { heading: 'Why three words for “it”?' },
        { p: 'A noun is a word that names someone or something. A pronoun can take its place. In Nina’s reply, {vin} takes the place of {zoshyt}. You’ve met {vin} for “he” and {vona} for “she”. Both can refer to things, too.' },
        { p: 'Which pronoun fits depends on the noun’s grammatical gender. Ukrainian has three genders. The form of “my” you use with a noun gives you a clue to its gender.' },
        { p: 'The form goes with the noun, whoever is speaking. A woman says **мій зо́шит** for her notebook. A man says **моя́ ру́чка** for his pen.' },
        { heading: 'Masculine nouns and “my”' },
        { p: 'If you say **мій зо́шит**, use {vin} for “it”.' },
        { p: '{myzoshyt} · {myolivets} · {myslovnyk}' },
        { heading: 'Feminine nouns and “my”' },
        { p: 'If you say **моя́ ру́чка**, use {vona} for “it”.' },
        { p: '{myruchka} · {myknyzhka} · {myknyha}' },
        { heading: 'Neuter nouns and “my”' },
        { p: 'If you say **моє́ фо́то**, use {vono} for “it”.' },
        { p: "{myfoto} · {mymisto} · {myimia}" },
        { scene: scene('ram-and-schoolbooks') },
        { p: 'The two notebooks by the window are different shades of blue. For either one, Olena could ask {ask}' },
        { exercise: exercises[3] },
      ],
    },
    {
      id: 'guesses', title: 'A loose label',
      blocks: [
        { p: 'One label has come loose again. Mariia can barely read it and thinks it says “notebook”. There are two ways she can ask.' },
        { table: show(['with', 'without']) },
        { p: 'At the start, {chy} tells you straight away to expect a yes-or-no question. Without it, the speaker’s voice makes the question clear. In writing, both have a question mark.' },
        { p: 'Nina turns the label round. It belongs on the pen.' },
        { row: [sound('correction')] },
        { p: recordings.correction.en },
        { p: '{ni} answers the question. It can stand alone. The word {ne} means “not” and comes just before the noun Nina rules out. Then she says what the object is.' },
        { heading: 'A pen or a pencil?' },
        { p: 'Something else is poking out of a side pocket. This time Mariia offers a choice.' },
        { list: cards('choice') },
        { p: 'In a question like this, {chy} is the usual word for “or”. Nina’s answer could be just {olivets}.' },
        { p: 'Later, Mariia needs something flat to slip under the photo so it won’t bend. {either} (“A notebook or a dictionary, please.”) Here {abo} means “or”. Either one will do.' },
        { exercise: exercises[4] },
      ],
    },
    {
      id: 'writing', title: 'Inside the textbook',
      blocks: [
        { p: 'Nina opens the book at a tab marked {ukrmova} (“Ukrainian language”). The heading over the passage is {ukrtext} (“Ukrainian text”).' },
        { p: 'The passage is the {tekst}. It has three sentences. Nina has underlined the first {rechennia}, “sentence”, in blue.' },
        { scene: {
          width: 520, height: 224,
          alt: 'A bracket groups three sentences. The first is underlined in blue. Це моя́ робо́та. Це мій зо́шит. Він тут.',
          svg: `<rect width="520" height="224" fill="#fff1cf"/>
            <g stroke="#c1b89d" stroke-width="1"><path d="M0 75H520 M0 132H520 M0 189H520"/></g>
            <path d="M69 27 H48 V190 H69" fill="none" stroke="#923b1f" stroke-width="5"/>
            <g font-family="serif" font-size="37" fill="#422d21">
              <text x="90" y="65">Це моя́ робо́та.</text>
              <text x="90" y="122">Це мій зо́шит.</text>
              <text x="90" y="179">Він тут.</text>
            </g>
            <path d="M90 73 Q205 78 327 72" fill="none" stroke="#2265a2" stroke-width="4"/>`,
        } },
        { p: 'Below it is **Впра́ва 3** (“Exercise 3”). It’s a chance to practise how to write, {pysaty}. Nina has to replace the notebook with something else in the second sentence. With a pen instead of a notebook, even the next sentence changes.' },
        { table: [['{mynotebook}', '{here}'], ['{mypen}', '{penhere}']] },
        { heading: 'Three labels in joined writing' },
        { p: 'On the left are the printed labels in italics. On the right Nina joins the letters as she did on her name card. She leaves off the stress marks. In the first word, the last two letters, **и** and **т**, have much the same shapes on both sides.' },
        { scene: {
          width: 520, height: 300,
          alt: 'Each label in italics beside the same word in joined writing: ' + labels.map(key => bare(uk(key))).join(', ') + '.',
          svg: `<rect width="520" height="300" fill="#fff"/>
            ${labels.map((key, index) => {
              const word = bare(uk(key));
              return `<g transform="translate(0 ${100 * index})">
                <text x="20" y="62" font-family="Georgia, Times New Roman, Liberation Serif, serif" font-style="italic" font-size="46" fill="#422d21">${word}</text>
                <image x="224" width="280" height="100" href="${letterImage(word)}"/>
              </g>`;
            }).join('')}`,
        } },
        { exercise: exercises[5] },
      ],
    },
    {
      id: 'words', title: 'Words from this lesson',
      blocks: [
        { heading: 'For the table and the bag' },
        { p: 'The two words for “book” are here for reading only. Both go with the same blue book.' },
        { table: show(['zoshyt', 'ruchka', 'olivets', 'slovnyk', 'knyzhka', 'knyha']) },
        { heading: 'For a question or a reply' },
        { list: cards('chy', 'abo', 'vono', 'vin', 'vona', 'ni', 'ne', 'a', 'please') },
        { heading: 'Inside the book' },
        { list: cards('pidruchnyk', 'vprava', 'tekst', 'rechennia', 'pysaty', 'ukrainskyi', 'ukrainska', 'mova') },
        { heading: 'Job cards' },
        { list: cards(...roles) },
        { heading: 'From earlier conversations' },
        { list: cards('khto', 'shcho', 'tse', 'ty', 'koleha', 'robota', 'de', 'tut', 'tam', 'mii', 'moia', 'moie', 'foto', 'misto', 'imia'), columns: 2 },
        { exercise: exercises[6] },
      ],
    },
    {
      id: 'again', title: 'Before the friends go home',
      blocks: [
        { p: 'You’re beside the table. Olena can’t see past the bag. Can you help her find her things?' },
        { exercise: exercises[7] },
        { row: [sound('pen'), sound('photo')] },
        { heading: 'Beside the table' },
        { p: 'The pen is on the chair, so Nina says {there} The photo is on the table beside her, so she says {found}' },
        { heading: 'Beside the chair' },
        { p: 'Now it’s your partner’s turn to answer, or you can play both parts. From beside the chair, how would you answer all three questions? Can you say the replies before you look at the right column?' },
        { table: [
          ['{wherebook}', '{bookthere}'],
          ['{wherepen}', '{penhere}'],
          ['{wherephoto}', '{photothere}'],
        ] },
        { p: 'The pen is now here beside you. The notebook and photo are over there. In each reply the last word changes, but the first stays the same.' },
        { p: 'What if Olena asks about the blue book instead? How would you point it out from beside the chair?' },
        { heading: 'And you?' },
        { p: 'Before class Nina sent Olena a message. {youhere} (“Are you here?”) Olena was still on the bus. {noandyou} (“No. And you?”) With {andyou} Olena asks Nina the same question back.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the job titles in pairs and many of the other words. Her recordings come from [work](${anna}ph-work/), [education](${anna}ph-education/), [places](${anna}ph-places/) and [essential words](${anna}ph-essential/).`,
      `Halia Raptova recorded ${reads('halia')} with Nicolas Vion. Svitlana Churak recorded ${reads('svitlana')}. Both recorded for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `For Lingua Libre, Tohaomg recorded ${reads('tohaomg')} ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)) and Andriana recorded ${reads('andriana')} ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)). The recordings were trimmed and their volume adjusted.`,
      `All the spoken sentences are read by two computer-made voices from [Google Gemini](${gemini}), called Leda and Zephyr.`,
      'Learn Ukrainian drew the table, the six objects and the handwriting. The ram beside the books is based on [a vessel from Pistyn](https://honchar.org.ua/collections/detail/2977) in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
