import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { card, cover, doors, pointed, prints, written } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const computer = (name: 'Leda' | 'Puck') => (uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: google });
const leda = computer('Leda');
const puck = computer('Puck');
/** The key is the file name in site/public/audio/a1/lesson-08. */
const own = {
  tse: ohoiko('це', 'this, this is', 'ph-language/'),
  ty: ohoiko('ти', 'you (one friend)', 'ph-essential/'),
  yak: ohoiko('як', 'how', 'ph-essential/'),
  mii: ohoiko('мій', 'my', 'ph-essential/'),
  misto: ohoiko('мі́сто', 'city', 'ph-places/'),
  velykyi: ohoiko('вели́кий', 'big', 'ph-essential/'),
  harnyi: ohoiko('га́рний', 'beautiful, nice', 'ph-essential/'),
  pysaty: ohoiko('писа́ти', 'to write', 'vocabulary-verbs/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  tualet: ohoiko('туале́т', 'toilet', 'ph-needs/'),
  imia: ohoiko('ім’я́', 'first name', 'plural-of-ukrainian-nouns-special-forms/'),
  mahazyn: ohoiko('магази́н', 'shop', 'vocabulary-town/'),
  vidchyneno: ohoiko('відчи́нено', 'open', 'fmu18/'),
  zachyneno: ohoiko('зачи́нено', 'closed', 'fmu18/'),
  vykhid: ohoiko('ви́хід', 'exit', 'fmu43/'),
  // Andrii (Puck) and Mariia (Leda) keep their voices from the first line to the last, and Puck reads the learner’s part.
  // The lines of a conversation come from one take. Where a line returns, the first recording in this list plays.
  'khto-tse': puck('Хто це?', 'Who’s this?'),
  'tse-moia-mama': leda('Це моя́ ма́ма.', 'That’s my mum.'),
  'a-tse': puck('А це?', 'And this one?'),
  'tse-mii-tato': leda('Це мій та́то.', 'That’s my dad.'),
  'a-de-ty': puck('А де ти?', 'And where are you?'),
  'os-ya-mii-kit': leda('Ось я! А це мій кіт!', 'Here I am! And that’s my cat!'),
  'yak-pysaty-misto': puck('Як писа́ти сло́во «мі́сто»?', 'How do you write “city”?'),
  'os-tak': leda('Ось так.', 'Like this.'),
  'second-who': puck('А це хто?', 'And who’s this?'),
  'second-mama': leda('Це моя́ ма́ма.', 'That’s my mum.'),
  'second-where': puck('А де ти?', 'And where are you?'),
  'second-me': leda('Ось я!', 'Here I am!'),
  'mene-zvaty-mariia': leda('Мене́ зва́ти Марі́я.', 'My name is Mariia.'),
  'moie-misto-kyiv': leda('Моє́ мі́сто — Ки́їв.', 'My city is Kyiv.'),
  dobranich: leda('Добра́ніч!', 'Good night!'),
  // Leda also reads the captions and the words that Anna Ohoiko has not recorded alone.
  'a-tse-andrii': leda('А це Андрі́й.', 'And this is Andrii.'),
  'tse-ukraina': leda('Це Украї́на.', 'This is Ukraine.'),
  'kyiv-stolytsia': leda('Ки́їв — столи́ця.', 'Kyiv is the capital.'),
  'mii-kit': leda('мій кіт', 'my cat'),
  'mii-tato': leda('мій та́то', 'my dad'),
  'moia-mama': leda('моя́ ма́ма', 'my mum'),
  'moie-misto': leda('моє́ мі́сто', 'my city'),
  'moi-druzi': leda('мої́ дру́зі', 'my friends'),
  'harnyi-kit': leda('га́рний кіт', 'a beautiful cat'),
  'malenkyi-kit': leda('мале́нький кіт', 'a small cat'),
  'velykyi-mahazyn': leda('вели́кий магази́н', 'a big shop'),
  a: leda('а', 'and, what about…?'),
  alfavit: leda('алфа́віт', 'alphabet'),
  andrii: leda('Андрі́й', 'Andrii'),
  kafe: leda('кафе́', 'café'),
  litera: leda('лі́тера', 'letter'),
  malenkyi: leda('мале́нький', 'small'),
  mariia: leda('Марі́я', 'Mariia'),
  mene: leda('мене́', 'me'),
  moi: leda('мої́', 'my'),
  moia: leda('моя́', 'my'),
  moie: leda('моє́', 'my'),
  more: leda('мо́ре', 'sea'),
  rechennia: leda('ре́чення', 'sentence'),
  slovo: leda('сло́во', 'word'),
  stolytsia: leda('столи́ця', 'capital city'),
  tekst: leda('текст', 'text'),
  ukraina: leda('Украї́на', 'Ukraine'),
  vkhid: leda('вхід', 'entrance'),
  zhurnal: leda('журна́л', 'magazine'),
  zvaty: leda('зва́ти', 'to call'),
};
/** Recordings of Anna Ohoiko and Tohaomg in lesson 1 that come back. */
const again = {
  mama: first.mama, tato: first.tato, kit: first.kit, ya: first.ya, khto: first.khto, de: first.de,
  'mene-zvaty': first['mene-zvaty'], shkola: first.shkola, kyiv: first.kyiv,
};
const clips = { ...again, ...own };
type Key = keyof typeof clips;
const url = (key: Key) => `/audio/a1/lesson-${key in own ? '08' : '01'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: clips[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: clips[key].en }));
const sounds = Object.fromEntries((Object.keys(clips) as Key[]).map(key => [key, sound(key)]));

const turns = {
  'conversation-lesson-08-family': ['khto-tse', 'tse-moia-mama', 'a-tse', 'tse-mii-tato', 'a-de-ty', 'os-ya-mii-kit'],
  'conversation-lesson-08-caption': ['yak-pysaty-misto', 'os-tak'],
  'conversation-lesson-08-second-photo': ['second-who', 'second-mama', 'second-where', 'second-me'],
} as const satisfies Record<string, readonly Key[]>;
type Take = keyof typeof turns;
const conversation = (take: Take): ItemSound => ({
  url: `/audio/a1/lesson-08/${take}.mp3`, text: turns[take].map(key => clips[key].uk).join(' '),
});
export const recordings = {
  ...clips,
  ...Object.fromEntries((Object.keys(turns) as Take[]).map(take => [take, {
    uk: conversation(take).text, voice: 'computer-Puck and computer-Leda', source: google,
  }])),
};

type Choice = [text: string, why: string];
function ask(question: string, key: Key, right: Choice, others: Choice[], image?: LessonPicture) {
  const choices = [right, ...others];
  return {
    question, image, sounds: [sound(key)],
    options: choices.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: choices.map(([, why]) => why),
  };
}
const cue = (question: string, key: Key, why: string, others: [Key, string][], image?: LessonPicture) =>
  ask(question, key, [clips[key].uk, why], others.map(([other, reason]) => [clips[other].uk, reason]), image);

const photo = [
  cue('Who is wearing red?', 'mama', 'Mariia says моя́ ма́ма about the woman on the left.', [
    ['tato', 'The man in green is her dad.'], ['kit', 'The kitten is in Mariia’s arms.'],
  ], pointed(44, 8, 'An arrow points to the woman in red.')),
  cue('Who has a beard?', 'tato', 'Мій та́то is how Mariia introduces her dad.', [
    ['mama', 'Her mum is on the left.'], ['kit', 'The kitten has whiskers. The arrow points to the man.'],
  ], pointed(114, 9, 'An arrow points to the man in green.')),
  cue('Who is Mariia holding?', 'kit', 'Mariia says Ось я! А це мій кіт! It means “Here I am! And that’s my cat!”', [
    ['tato', 'Her dad has a beard. He is standing beside her mum.'], ['mama', 'Her mum is the woman in red on the left.'],
  ], pointed(262, 166, 'An arrow points to the animal in the arms of the child in blue.', 180)),
  cue('Which word does Mariia use for herself?', 'ya', 'The child in blue is Mariia. Ось я! means “Here I am!”', [
    ['ty', 'Andrii uses ти when he asks her a question.'], ['mama', 'Her mum is at the other end of the picture.'],
  ], pointed(262, 42, 'An arrow points to the child in blue on the far right.')),
];
function letter(answer: string, key: Key, alt: string, why: string, others: Choice[]) {
  return {
    emoji: letterImage(answer), alt, answer, sound: sound(key),
    distractors: others.map(([text]) => text), optionWhy: [why, ...others.map(([, reason]) => reason)],
  };
}
const shapes = [
  letter('т', 'tato', 'Two rounded arches', 'The two arches belong to т.', [['м', 'The two peaks of м are sharp.'], ['п', 'The letter п has only one arch.']]),
  letter('и', 'pysaty', 'A curve open at the top', 'Both strokes of и stop at the line.', [['у', 'The tail of у dips below the line.'], ['н', 'There is a bar across н.']]),
  letter('д', 'druzi', 'An oval and a loop below the line', 'The loop of д starts beside an oval.', [['у', 'The top of у is open.'], ['б', 'The long stroke of б goes up.']]),
  letter('г', 'harnyi', 'A short wave on the line', 'The wave is г.', [['з', 'The tail of з goes below the line.'], ['ч', 'The right side of ч is straight.']]),
];
function manuscript(key: Key, alt: string, why: string, others: [Key, string][]) {
  return cue('Which word is written here?', key, why, others, { src: written(clips[key].uk.replaceAll('́', '')), alt });
}
const slips = [
  manuscript('imia', 'A dot above the first letter and a raised mark before the last', 'The apostrophe separates м and я.', [
    ['misto', 'The dot over і comes second in мі́сто.'], ['kit', 'The word кіт ends in the two arches of т.'],
  ]),
  manuscript('misto', 'Five letters ending in an oval', 'The arches of т come just before the final о.', [
    ['tato', 'The first letter of та́то already has two arches.'], ['mama', 'The two halves of ма́ма look alike.'],
  ]),
  manuscript('pysaty', 'Six letters, with a single arch at the start and a double arch near the end', 'The first letter is п and the fifth is т.', [
    ['tato', 'Both the first and third letters of та́то have two arches.'], ['misto', 'The last letter of мі́сто is round.'],
  ]),
  manuscript('zhurnal', 'Six letters, two of them reaching below the line', 'The у and р of журна́л both go below the line.', [
    ['shkola', 'All five letters of шко́ла stay above the line or on it.'], ['pysaty', 'There are two и in писа́ти. Neither dips below the line.'],
  ]),
];
function caption(line: Key, key: 'mariia' | 'andrii' | 'kyiv' | 'ukraina', instruction: string) {
  return { text: clips[line].uk, instruction, unit: 'words' as const, correctWords: [clips[key].uk], sound: sound(line) };
}
const names = [
  caption('mene-zvaty-mariia', 'mariia', 'First card'),
  caption('moie-misto-kyiv', 'kyiv', 'City view'),
  caption('a-tse-andrii', 'andrii', 'Photographer'),
  caption('tse-ukraina', 'ukraina', 'Country'),
];
const stress = (['velykyi', 'malenkyi', 'pysaty', 'more'] as const).map(sound);
function gap(sentence: string, answer: 'е' | 'и', key: 'mene-zvaty' | 'velykyi', explanation: string): FillInQuestionProps {
  return { sentence, answer, options: ['е', 'и'], mode: 'orthography', sound: sound(key), explanation };
}
const gaps = [
  gap('М___не́ зва́ти …', 'е', 'mene-zvaty', 'Мене́ has е twice. The second е carries the stress.'),
  { ...gap('в___ли́кий', 'е', 'velykyi', 'The first vowel is е. Without stress it can sound close to и.'), maskLetter: 6 },
  { ...gap('вели́к___й', 'и', 'velykyi', 'The last two vowels are both и. Only the middle vowel carries the stress.'), maskLetter: 2 },
];
const wall = [
  ask('Which caption goes with the portrait?', 'mii-kit', ['мій кіт', 'The cat wearing the bow tie is Mariia’s cat.'], [
    ['моя́ ма́ма', 'Her mum wears red.'], ['мої́ дру́зі', 'Her friends are the two people together.'],
  ], prints.cat),
  ask('Who is in this close-up?', 'moia-mama', ['моя́ ма́ма', 'The red top and the bun belong to her mum.'], [
    ['мій та́то', 'Her dad has a beard.'], ['мої́ дру́зі', 'Here we see just one person.'],
  ], prints.mother),
  ask('Which caption means “my city”?', 'moie-misto', ['моє́ мі́сто', 'The buildings along the river are part of the city.'], [
    ['мої́ дру́зі', 'That means “my friends”.'], ['мій кіт', 'That means “my cat”.'],
  ], prints.city),
  ask('Which caption goes with the two friends?', 'moi-druzi', ['мої́ дру́зі', 'This pair of words means “my friends”.'], [
    ['моя́ ма́ма', 'That caption is for her mum alone.'], ['моє́ мі́сто', 'That caption belongs under the city view.'],
  ], prints.friends),
  ask('What stretches all the way to the horizon?', 'more', ['мо́ре', 'The boat is out at sea.'], [
    ['мі́сто', 'There are no buildings in view.'], ['магази́н', 'A shop would have a door.'],
  ], prints.sea),
  ask('Which line says that Kyiv is the capital?', 'kyiv-stolytsia', ['Ки́їв — столи́ця.', 'The word after the dash means “capital city”.'], [
    ['Моє́ мі́сто — Ки́їв.', 'That names Mariia’s city. It says nothing about a capital.'], ['Це Украї́на.', 'That names the country.'],
  ], prints.city),
];
/** The answer fills a gap, so the learner hears the whole line. */
const whole = (line: Key, question: ReturnType<typeof ask>) => ({ ...question, sounds: [sound(line)] });
const talk = [
  ask('А це ___? You want to know who the woman is.', 'second-who', ['хто', 'А це хто? asks “And who’s this?” Here the question word comes last.'], [
    ['де', 'де asks about a place, as in А де ти?'], ['як', 'як means “how”.'],
  ]),
  whole('second-mama', cue('Це моя́ ___. Mariia points to the woman.', 'mama', 'She is Mariia’s mum.', [
    ['tato', 'That means “dad”. Mariia calls him мій та́то.'], ['kit', 'That means “cat”. Mariia calls him мій кіт.'],
  ])),
  whole('second-where', cue('А ___ ти? Andrii wants to find Mariia in the picture.', 'de', 'А де ти? asks where she is.', [
    ['khto', 'He already knows who she is.'], ['yak', 'He wants to know where, not how.'],
  ])),
  whole('second-me', cue('Ось ___! Mariia points to the child on the left.', 'ya', 'She’s pointing to herself, so she says я.', [
    ['ty', 'That would mean she’s pointing to Andrii.'], ['kit', 'That means “cat”. Mariia is pointing to herself.'],
  ])),
];
const sample = [
  cue('Whose first name is on the top line?', 'mariia', 'The first letter has the two high points of М. The р drops below the line.', [
    ['andrii', 'The first letter would be А and the last would be й.'], ['kyiv', 'The two dots of ї are on the lower line.'],
  ]),
  cue('Which place is on the second line?', 'kyiv', 'The capital К and the two dots over ї identify Ки́їв.', [
    ['ukraina', 'Украї́на has seven letters and starts with У.'], ['misto', 'The word for “city” ends in о.'],
  ]),
  cue('Which word starts with a small letter in the middle of Mariia’s city caption?', 'misto', 'мі́сто means “city”. It isn’t a name, so it has a small letter in Моє́ мі́сто — Ки́їв.', [
    ['kyiv', 'The city’s name keeps its capital К.'], ['mariia', 'A person’s name starts with a capital too.'],
  ]),
];
const groups = {
  'вхід': [{ text: clips.mariia.uk, why: 'Mariia comes in through the entrance.' }],
  'ви́хід': [{ text: clips.andrii.uk, why: 'Andrii leaves through the exit.' }],
  'туале́т': [{ text: clips.tato.uk, why: 'Her dad is looking for the toilet.' }],
  'відчи́нено': [{ text: clips.mahazyn.uk, why: 'The shop is still open.' }],
  'зачи́нено': [{ text: clips.kafe.uk, why: 'The café has closed for the night.' }],
  'Добра́ніч!': [{ text: clips.druzi.uk, why: 'Her friends get the goodnight message.' }],
};
const signSounds = Object.fromEntries(cards('mariia', 'andrii', 'tato', 'mahazyn', 'kafe', 'druzi').map(({ text, url }) => [text, url]));

export const exercises = { photo, shapes, slips, names, stress, gaps, wall, talk, sample, groups };

/** Anna Ohoiko’s pages, by the last part of their address. */
const pages = {
  'fmu18/': 'shopping', 'fmu43/': 'describing a home', 'ph-essential/': 'essential words', 'ph-places/': 'places',
  'ph-education/': 'education', 'ph-language/': 'language', 'ph-needs/': 'basic needs', 'vocabulary-family/': 'family',
  'vocabulary-town/': 'the town', 'vocabulary-verbs/': 'verbs', 'animals-in-ukrainian-with-audio/': 'animals',
  'plural-of-ukrainian-nouns-special-forms/': 'nouns with special plurals',
};
const fromAnna = new Intl.ListFormat('en-GB').format(Object.entries(pages).map(([page, name]) =>
  `[${name}](${anna}${page}) (${Object.values(clips).filter(r => r.source === anna + page).map(r => r.uk).join(', ')})`));

export const lesson: Lesson = {
  number: 8,
  everyWordAloud: true,
  linesFirst: true,
  title: 'My name by hand',
  subtitle: 'A card for a photo exhibition',
  description: 'Read joined Ukrainian handwriting and write a first name and a city on your own exhibition card.',
  sounds,
  cover: {
    scene: cover,
    lead: 'One photograph has no names on the back.',
    text: [
      'At a café table, **Марі́я** and **Андрі́й** are sorting prints for an exhibition. Their school, **шко́ла**, is helping a magazine, **журна́л**, that collects pictures from all over Ukraine. The magazine wants a handwritten card beside each group of photos.',
      'Tomorrow a visitor will be able to read a name and start a conversation. For your own card you’ll need a pen and a piece of paper.',
    ],
  },
  parts: [
    {
      id: 'main-text', title: 'At the café table',
      blocks: [
        { scene: scene('family-photo') },
        { p: 'The first picture is a family portrait in a frame. Under it lies a loose snapshot from a party when Mariia was little.' },
        { pictures: [prints.family] },
        { p: 'When Mariia shows who is who, she’ll need three pairs of words. The first word in each pair means “my”. It’s easiest to learn the two words together.' },
        { table: [['**моя́ ма́ма**', 'my mum'], ['**мій та́то**', 'my dad'], ['**мій кіт**', 'my cat']] },
        { p: 'To point herself out in the photo, she’ll say **Ось я!** “Here I am!”' },
        { row: [sound('khto'), sound('tse'), sound('de'), sound('ty'), sound('ya')] },
        { p: 'Andrii knows how to ask who and where. Moving on to the next person, he only needs **А це?** “And this one?” The little word {a} means “and” here.' },
        { p: 'Andrii has never seen Mariia’s parents. In the photograph there are several children, all wearing paper crowns. Mariia is the one holding a kitten.' },
        { p: 'Andrii points to the woman in red, then to the man beside her. Then he looks along the row of children.' },
        { conversation: conversation('conversation-lesson-08-family'), table: [
          ['Andrii', '{khto-tse}', 'Who’s this?'],
          ['Mariia', '{tse-moia-mama}', 'That’s my mum.'],
          ['Andrii', '{a-tse}', 'And this one?'],
          ['Mariia', '{tse-mii-tato}', 'That’s my dad.'],
          ['Andrii', '{a-de-ty}', 'And where are you?'],
          ['Mariia', '{os-ya-mii-kit}', 'Here I am! And that’s my cat!'],
        ] },
        { exercise: { kind: 'quiz', name: 'Who’s in the picture?', instruction: 'Read Mariia’s lines in the conversation aloud. Then look at the arrow in each picture and choose the right word.', questions: photo } },
      ],
    },
    {
      id: 'slips', title: 'Reading handwriting',
      blocks: [
        { p: 'The magazine’s printed label says **ім’я́** for “first name”. Mariia copies the word by hand onto a slip of paper. The apostrophe between **м** and **я** stays in handwriting too.' },
        { pictures: [{ src: written('ім’я'), alt: 'The word for first name in joined handwriting', caption: 'The apostrophe sits above the line.' }] },
        { p: 'Beside the family picture lies a view of **Ки́їв** across the river. It needs a caption too.' },
        { pictures: [prints.city] },
        { p: 'Four words help you ask about it.' },
        { list: cards('yak', 'pysaty', 'slovo', 'misto') },
        { p: 'Anyone who shows you how to do something can say {os-tak} “Like this.”' },
        { p: 'You’re making a card for the photograph of Kyiv. You know the letters, but you’re unsure how to join them.' },
        { conversation: conversation('conversation-lesson-08-caption'), table: [
          ['You', '{yak-pysaty-misto}', 'How do you write “city”?'],
          ['', '*Mariia writes місто on a spare piece of paper.*', ''],
          ['Mariia', '{os-tak}', 'Like this.'],
        ] },
        { pictures: [{ src: written('місто'), alt: 'The word for city in joined handwriting', caption: 'мі́сто — city' }] },
        { p: 'You can try the joins of **мі́сто** on a piece of paper too. The accent mark in print only shows the stress, so Mariia leaves it out.' },
        { p: 'Every letter, **лі́тера**, of the alphabet, **алфа́віт**, has its own shape in handwriting. Some small letters in italics look much like it. The **т** in *місто* has two round arches. The **и** in *писати* is open at the top.' },
        { p: 'Two more prints show two friends, **дру́зі**, and the cat. Mariia has written **га́рний кіт**, “a beautiful cat”. In *гарний* the **г** looks like a short wave. On Mariia’s slip below, the handwritten **д** has a loop below the line.' },
        { pictures: [{ src: written('друзі'), alt: 'Joined handwriting with a loop below the line on the first letter, д', caption: 'дру́зі — friends' }] },
        { byHand: ['т', 'и', 'д', 'г'].map(letter => ({ letter, image: letterImage(letter) })) },
        { words: cards('druzi', 'harnyi') },
        { exercise: { kind: 'picture-to-letter', name: 'By hand', title: 'Which letter is it?', instruction: 'Choose the matching letter in print. Then listen for it in a word.', items: shapes } },
        { exercise: { kind: 'quiz', name: 'Two versions', instruction: 'Read the word aloud, then choose the matching word in print.', questions: slips } },
      ],
    },
    {
      id: 'names', title: 'A name and a place',
      blocks: [
        { pictures: [{ ...prints.city, caption: '**Ки́їв — столи́ця.** Kyiv is the capital.' }] },
        { p: 'The city is **Ки́їв** and the country is **Украї́на** (Ukraine). The word **столи́ця** means “capital city”. In this caption the dash stands where English has “is”.' },
        { p: 'Mariia signs the first line of her card. On the second she names the city in her photograph.' },
        { table: [['**Мене́ зва́ти Марі́я.**', 'My name is Mariia.'], ['**Моє́ мі́сто — Ки́їв.**', 'My city is Kyiv.']] },
        { p: 'Each line is a sentence. The word **ре́чення** means “sentence”. The two together make up the **текст** or text of the card.' },
        { p: 'On its own, **зва́ти** means “to call by name”. The whole phrase **Мене́ зва́ти …** means “My name is …”. Her city comes after **моє́ мі́сто**, “my city”.' },
        { row: [sound('moie'), sound('misto'), sound('kyiv')] },
        { p: 'The first word of a sentence starts with a capital. A person’s name or a place name keeps its capital anywhere in a sentence. That’s why *Марія* and *Київ* start with **М** and **К**, but *місто* and *кіт* have small letters in **Моє́ мі́сто** and **мій кіт**. The word for “I” has a small letter inside a sentence, as in **Ось я!**' },
        { heading: 'How М and К are written' },
        { p: 'In *Марія* the **р** dips below the line and **і** has one dot. In *Київ* the **ї** has two. In *місто* the two arches of **т** lead into the final oval. In the two-letter examples, the red rings mark where the letters join.' },
        { guide: { letters: letterGuides('М', 'К'), words: ['Марія', 'Київ', 'місто'] } },
        { exercise: { kind: 'handwriting', guided: true, name: 'Name and place', instruction: 'Trace the letters and words, then copy Марія without the outline. Check that М is tall, р goes below the line and і has its dot.', lines: ['М м', 'К к', 'Марія', 'Київ', 'місто'], copy: 'Марія', sounds: cards('mariia', 'kyiv', 'misto') } },
        { exercise: { kind: 'find', name: 'Names in captions', instruction: 'Tap the name of a person or place in each line, then read the line aloud.', rows: names } },
      ],
    },
    {
      id: 'spelling', title: 'When е and и sound close',
      blocks: [
        { p: 'Andrii lays out three prints. A big shop fills one frame. In another, a kitten sits beside a mug. The cat wearing the bow tie is the same kitten a year later.' },
        { pictures: [
          { ...prints.shop, caption: '**вели́кий магази́н** — a big shop' },
          { ...prints.small, caption: '**мале́нький кіт** — a small cat' },
          { ...prints.cat, caption: '**га́рний кіт** — a beautiful cat' },
        ] },
        { words: cards('velykyi', 'mahazyn', 'malenkyi', 'harnyi') },
        { p: 'There’s room for one more picture, a sailing boat at sea. Its caption is a single word. **мо́ре** means “sea”.' },
        { pictures: [prints.sea] },
        { exercise: { kind: 'stress', name: 'Hear and see', instruction: 'Listen and choose the stressed vowel. Then say the word aloud.', sounds: stress } },
        { heading: 'The spelling on the card' },
        { p: 'In **Мене́ зва́ти …** the first word has its stress on the second **е**. In **вели́кий** the middle vowel is stressed.' },
        { p: 'When **е** and **и** are unstressed, they can sound so close that you can’t always tell which to write. The underlined letters are the ones to remember by eye.' },
        { scene: {
          width: 580, height: 88, alt: 'The first е in мене and the first е and last и in великий are underlined.',
          svg: '<rect width="580" height="88" rx="8" fill="#fff4d9"/><g fill="#12305c" font-size="46" font-family="serif" text-anchor="middle" lang="uk"><text x="140" y="58">М<tspan text-decoration="underline">е</tspan>не́</text><text x="420" y="58">в<tspan text-decoration="underline">е</tspan>ли́к<tspan text-decoration="underline">и</tspan>й</text></g>',
        } },
        { exercise: { kind: 'fill-in', name: 'Which letter?', instruction: 'Cover the models and write both examples from memory. Listen to each recording and choose the letter you remember for the gap. In the last two lines a dot covers the other unstressed vowel. Compare your paper with the models.', items: gaps } },
      ],
    },
    {
      id: 'card', title: 'The exhibition card',
      blocks: [
        { scene: scene('letter-and-paper-boat') },
        { p: 'The boat has its caption. Now it’s the turn of the two friends. On the back Mariia has written **мої́ дру́зі**, “my friends”.' },
        { pictures: [prints.friends] },
        { p: 'Mariia uses four forms of “my”. Each one goes with the word beside it.' },
        { table: [
          ['**мій кіт**', 'my cat'], ['**моя́ ма́ма**', 'my mum'],
          ['**моє́ мі́сто**', 'my city'], ['**мої́ дру́зі**', 'my friends'],
        ] },
        { exercise: { kind: 'quiz', name: 'On the wall', instruction: 'Choose the right caption for each picture, then read it aloud.', questions: wall } },
        { heading: 'Another family photo' },
        { p: 'In a snapshot from the same party, a woman with her back to the camera is leading a line of children round the garden. Andrii turns the print towards Mariia.' },
        { pictures: [prints.other] },
        { exercise: { kind: 'quiz', name: 'A second photograph', instruction: 'Look at the second photo. Ask who the woman is and where Mariia is. Answer aloud as Mariia, then choose the missing words.', questions: talk } },
        { p: 'Here’s the whole conversation about the second photo.' },
        { conversation: conversation('conversation-lesson-08-second-photo'), table: [
          ['Andrii', '{second-who}', 'And who’s this?'],
          ['Mariia', '{second-mama}', 'That’s my mum.'],
          ['Andrii', '{second-where}', 'And where are you?'],
          ['Mariia', '{second-me}', 'Here I am!'],
        ] },
        { heading: 'Two cards' },
        { p: 'Mariia’s small card has room for just a name and a city. The ruled lines on the left help her keep the letters level. The plain card on the right stands for yours, which you’ll write on paper. Everyday handwriting has no stress marks.' },
        { scene: card },
        { exercise: { kind: 'quiz', name: 'Your own card', instruction: 'On paper, write a first name and a city without tracing. Start both with capitals. If you’re unsure of the spelling, use Марія and Київ. For a larger card, write both sentences from Mariia’s model. Leave a space between words. Read your card aloud. Can you tell the name from the city? Keep your card private. Answer two questions about the ruled card and one about the full city caption.', questions: sample } },
      ],
    },
    {
      id: 'words', title: 'Words from the exhibition',
      blocks: [
        { heading: 'Words to use' },
        { list: [
          { ...sound('mii'), en: 'my · мій кіт (my cat)' },
          { ...sound('moia'), en: 'my · моя́ ма́ма (my mum)' },
          { ...sound('moie'), en: 'my · моє́ мі́сто (my city)' },
          { ...sound('moi'), en: 'my · мої́ дру́зі (my friends)' },
        ], columns: 2 },
        { list: cards('misto', 'velykyi', 'malenkyi', 'harnyi', 'more', 'pysaty', 'second-me', 'os-tak'), columns: 2 },
        { table: [['**столи́ця**', 'capital city'], ['**Ки́їв — столи́ця.**', 'Kyiv is the capital.']] },
        { heading: 'More words from this lesson' },
        { list: cards('rechennia', 'tekst', 'imia', 'mene-zvaty', 'slovo', 'litera', 'alfavit', 'zhurnal', 'shkola'), columns: 2 },
        { heading: 'After hours' },
        { scene: doors },
        { p: 'On the left, **вхід** marks the entrance. The sign in the window turns from **відчи́нено** (it’s open) to **зачи́нено** (it’s closed). The arrow on the middle door marks the exit, **ви́хід**. On the right, **туале́т** means “toilet”.' },
        { p: 'Just before closing time, Mariia comes in for her coat. Andrii goes out with the empty frames. Mariia’s dad is looking for the toilet.' },
        { p: 'A few minutes later the lights go out in the café. The shop next door is still open. On the way home Mariia sends her friends one last message. “**Добра́ніч!**” (Good night!)' },
        { row: [sound('kafe'), sound('mahazyn'), sound('druzi')] },
        { exercise: { kind: 'sort', name: 'After hours', instruction: 'Match each person or place to one of the five signs or the message. Use each heading once. Which doors do Mariia and Andrii use?', groups, sounds: signSounds } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `The conversations, the sentences, the captions and some of the words are read by two computer-made voices from [Google Gemini](${google}), called Leda and Puck. Leda reads Mariia, the captions and some of the single words. Puck reads Andrii and your part.`,
      `Tohaomg reads ${clips.kyiv.uk} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The recording was trimmed and its volume adjusted.`,
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the other words and the phrase Мене́ зва́ти …. They come from her free recordings on ${fromAnna}, used with credit.`,
      'Learn Ukrainian drew the illustrations and handwriting. The framed portrait draws on [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko. The birds beside the letter come from [a woven towel](https://honchar.org.ua/collections/detail/2314) from Makyshyn. Both originals are in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
