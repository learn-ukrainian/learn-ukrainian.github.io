import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { card, cover, doors, pointed, prints, written } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const halia = (uk: string, en: string) => ({
  uk, en, voice: 'halia', source: commons + 'Uk-' + uk.replaceAll('́', '').replace('’', "'") + '.ogg',
});
const own = {
  tse: ohoiko('це', 'this, this is', 'ph-language/'),
  ty: ohoiko('ти', 'you (one friend)', 'ph-essential/'),
  yak: ohoiko('як', 'how', 'ph-essential/'),
  mii: ohoiko('мій', 'my', 'ph-essential/'),
  misto: ohoiko('мі́сто', 'town, city', 'ph-places/'),
  velykyi: ohoiko('вели́кий', 'big', 'ph-essential/'),
  harnyi: ohoiko('га́рний', 'beautiful, nice', 'ph-essential/'),
  pysaty: ohoiko('писа́ти', 'to write', 'ph-language/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  mahazyn: ohoiko('магази́н', 'shop', 'ph-places/'),
  tualet: ohoiko('туале́т', 'toilet', 'ph-needs/'),
  ukraina: ohoiko('Украї́на', 'Ukraine', 'express-support-to-ukrainians/'),
  moia: halia('моя́', 'my'),
  moie: halia('моє́', 'my'),
  moi: halia('мої́', 'my'),
  stolytsia: halia('столи́ця', 'capital city'),
  malenkyi: halia('мале́нький', 'small'),
  more: halia('мо́ре', 'sea'),
  rechennia: halia('ре́чення', 'sentence'),
  tekst: halia('текст', 'text'),
  slovo: halia('сло́во', 'word'),
  zvaty: halia('зва́ти', 'to call'),
  imia: halia('ім’я́', 'first name'),
  alfavit: halia('алфа́віт', 'alphabet'),
  vkhid: halia('вхід', 'entrance'),
  vykhid: halia('ви́хід', 'exit'),
  mariia: { uk: 'Марі́я', en: 'Mariia', voice: 'zhenia', source: commons + 'Uk-Марія.ogg' },
  dobranich: { uk: 'Добра́ніч!', en: 'Good night!', voice: 'tohaomg', source: commons + 'LL-Q8798_(ukr)-Tohaomg-добраніч.wav' },
};
const again = {
  mama: first.mama, tato: first.tato, kit: first.kit, ya: first.ya, khto: first.khto, de: first.de,
  'vowel-a': { ...first['vowel-a'], en: 'and, what about…?' }, 'mene-zvaty': first['mene-zvaty'],
  zhurnal: first.zhurnal, shkola: first.shkola, andrii: first.andrii, kyiv: first.kyiv,
};
export const recordings = { ...again, ...own };
type Key = keyof typeof recordings;
const url = (key: Key) => `/audio/a1/lesson-${key in again ? '01' : '08'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: recordings[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: recordings[key].en }));
const sounds = Object.fromEntries((Object.keys(recordings) as Key[]).map(key => [key, sound(key)]));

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
  ask(question, key, [recordings[key].uk, why], others.map(([other, reason]) => [recordings[other].uk, reason]), image);

const photo = [
  cue('Who is wearing red?', 'mama', 'Mariia says моя́ ма́ма about the woman on the left.', [
    ['tato', 'The man in green is her dad.'], ['kit', 'The cat is beside the child.'],
  ], pointed(46, 8, 'An arrow points to the woman in red.')),
  cue('Who has a beard?', 'tato', 'Мій та́то is how Mariia introduces her dad.', [
    ['mama', 'Her mum is on the left.'], ['kit', 'The cat has whiskers. The arrow points to the man.'],
  ], pointed(124, 9, 'An arrow points to the man in green.')),
  cue('Which word does Mariia use for herself?', 'ya', 'The child at the edge is Mariia. А це я! means “And that’s me!”', [
    ['ty', 'Andrii uses ти when he asks her a question.'], ['mama', 'Her mum is at the other end of the picture.'],
  ], pointed(246, 42, 'An arrow points to the child in yellow.')),
  cue('What does Andrii ask about last?', 'kit', 'А кіт? means “And the cat?”', [
    ['tato', 'Her dad comes second.'], ['mama', 'Her mum comes first.'],
  ], pointed(187, 66, 'An arrow points to the animal on the table.')),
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
  return cue('Which word is on the slip?', key, why, others, { src: written(recordings[key].uk.replaceAll('́', '')), alt });
}
const slips = [
  manuscript('imia', 'A dot above the first letter and a raised mark before the last', 'The apostrophe separates м and я.', [
    ['misto', 'The dot over і comes second in мі́сто.'], ['moi', 'The last letter of мої́ has two dots.'],
  ]),
  manuscript('misto', 'Five letters ending in an oval', 'The arches of т come just before the final о.', [
    ['more', 'The р in мо́ре reaches below the line.'], ['mama', 'The two halves of ма́ма look alike.'],
  ]),
  manuscript('pysaty', 'Six letters, with a single arch at the start and a double arch near the end', 'The first letter is п and the fifth is т.', [
    ['tato', 'Both the first and third letters of та́то have two arches.'], ['misto', 'The last letter of мі́сто is round.'],
  ]),
  manuscript('zhurnal', 'Six letters, two of them reaching below the line', 'The у and р of журна́л both go below the line.', [
    ['shkola', 'All five letters of шко́ла stay above the line or on it.'], ['pysaty', 'There are two и in писа́ти. Neither dips below the line.'],
  ]),
];
function caption(text: string, key: 'mariia' | 'andrii' | 'kyiv' | 'ukraina', instruction: string) {
  return { text, instruction, unit: 'words' as const, correctWords: [recordings[key].uk], sound: sound(key) };
}
const names = [
  caption('Мене́ зва́ти Марі́я.', 'mariia', 'First card'),
  caption('Моє́ мі́сто — Ки́їв.', 'kyiv', 'City view'),
  caption('А це Андрі́й.', 'andrii', 'Photographer'),
  caption('Це Украї́на.', 'ukraina', 'Country'),
];
const stress = (['velykyi', 'malenkyi', 'pysaty', 'more'] as const).map(sound);
function gap(sentence: string, answer: 'е' | 'и', key: 'mene-zvaty' | 'velykyi', explanation: string): FillInQuestionProps {
  return { sentence, answer, options: ['е', 'и'], mode: 'orthography', sound: sound(key), explanation };
}
const gaps = [
  gap('М___не́ зва́ти …', 'е', 'mene-zvaty', 'Мене́ has е twice. The second е carries the stress.'),
  gap('в___ли́кий', 'е', 'velykyi', 'The first vowel in вели́кий is е.'),
  gap('вели́к___й', 'и', 'velykyi', 'The last two vowels in вели́кий are both и. Only the first of those two is stressed.'),
];
const wall = [
  ask('Which caption goes with the portrait?', 'kit', ['мій кіт', 'The cat in the bow is Mariia’s cat.'], [
    ['моя́ ма́ма', 'Her mum wears red.'], ['мої́ дру́зі', 'Her friends are the two people together.'],
  ], prints.cat),
  ask('Who is in this close-up?', 'mama', ['моя́ ма́ма', 'The red top and the bun belong to her mum.'], [
    ['мій та́то', 'Her dad has a beard.'], ['мої́ дру́зі', 'Here we see just one person.'],
  ], prints.mother),
  ask('Which caption means “my city”?', 'misto', ['моє́ мі́сто', 'The buildings along the river are part of the city.'], [
    ['мої́ дру́зі', 'That means “my friends”.'], ['мій кіт', 'That means “my cat”.'],
  ], prints.city),
  ask('Which caption goes with the two friends?', 'druzi', ['мої́ дру́зі', 'This pair of words means “my friends”.'], [
    ['моя́ ма́ма', 'That caption is for her mum alone.'], ['моє́ мі́сто', 'That caption belongs under the city view.'],
  ], prints.friends),
  ask('What stretches all the way to the horizon?', 'more', ['мо́ре', 'The boat is out at sea.'], [
    ['мі́сто', 'There are no buildings in view.'], ['магази́н', 'A shop would have a door.'],
  ], prints.sea),
  ask('Which line says that Kyiv is the capital?', 'stolytsia', ['Ки́їв — столи́ця.', 'The word after the dash means “capital city”.'], [
    ['Моє́ мі́сто — Ки́їв.', 'That names Mariia’s city. It says nothing about a capital.'], ['Це Украї́на.', 'That names the country.'],
  ], prints.city),
];
const talk = [
  cue('___ це? You want to know who the woman is.', 'khto', 'Хто це? asks “Who’s this?”', [
    ['de', 'Де asks about a place.'], ['yak', 'Як means “how”.'],
  ]),
  cue('Це моя́ ___. Mariia points to the woman.', 'mama', 'She is Mariia’s mum.', [
    ['tato', 'Her dad is on the right.'], ['kit', 'The cat is between the child and the woman.'],
  ]),
  cue('А ___ ти? Andrii wants to find Mariia in the picture.', 'de', 'А де ти? asks where she is.', [
    ['khto', 'He already knows who she is.'], ['yak', 'He wants to know where, not how.'],
  ]),
  cue('А це ___! Mariia points to the child on the left.', 'ya', 'She’s pointing to herself, so she says я.', [
    ['ty', 'That would mean she’s pointing to Andrii.'], ['kit', 'The cat is next to the child.'],
  ]),
];
const sample = [
  cue('Whose first name is on the top line?', 'mariia', 'The first letter has the two high points of М. The р drops below the line.', [
    ['andrii', 'The first letter would be А and the last would be й.'], ['kyiv', 'The two dots of ї are on the lower line.'],
  ]),
  cue('Which place is on the second line?', 'kyiv', 'The capital К and the two dots over ї identify Ки́їв.', [
    ['ukraina', 'Украї́на has seven letters and starts with У.'], ['misto', 'The word for “city” ends in о.'],
  ]),
  cue('In the full caption, which word starts with a small letter after Моє́?', 'misto', 'The word for “city” starts with м in Моє́ мі́сто — Ки́їв.', [
    ['kyiv', 'The city’s name keeps its capital К.'], ['mariia', 'A person’s name starts with a capital too.'],
  ]),
];
const groups = {
  'In or out': [
    { text: recordings.vkhid.uk, why: 'The entrance is the way in.' },
    { text: recordings.vykhid.uk, why: 'The exit is the way out.' },
  ],
  'Opening hours': [
    { text: 'відчи́нено', why: 'The café is open.' },
    { text: 'зачи́нено', why: 'The café is closed.' },
  ],
  'Facilities': [{ text: recordings.tualet.uk, why: 'This sign marks the toilet.' }],
  'A late message': [{ text: recordings.dobranich.uk, why: 'Good night! is a farewell before sleep.' }],
};
const signSounds = Object.fromEntries(cards('vkhid', 'vykhid', 'tualet', 'dobranich').map(({ text, url }) => [text, url]));

export const exercises = { photo, shapes, slips, names, stress, gaps, wall, talk, sample, groups };

const listed = new Intl.ListFormat('en-GB');
function reads(voice: string) {
  return listed.format(Object.values(recordings).filter(r => r.voice === voice)
    .map(r => `[${r.uk}](${encodeURI(r.source)})`));
}
const pages = [
  ['ph-essential/', 'essential words'], ['ph-places/', 'places'], ['ph-education/', 'education'],
  ['ph-language/', 'language'], ['ph-needs/', 'basic needs'], ['vocabulary-family/', 'family'],
  ['animals-in-ukrainian-with-audio/', 'animals'], ['express-support-to-ukrainians/', 'support for Ukraine'],
];
const fromAnna = listed.format(pages.map(([page, name]) =>
  `[${name}](${anna}${page}) (${Object.values(recordings).filter(r => r.source === anna + page).map(r => r.uk).join(', ')})`));

export const lesson: Lesson = {
  number: 8,
  title: 'My name by hand',
  subtitle: 'A card for a photo exhibition',
  description: 'Read joined Ukrainian handwriting and write a first name and a city on your own exhibition card.',
  sounds,
  cover: {
    scene: cover,
    lead: 'One photograph has no names on the back.',
    text: [
      'At a café table, {mariia} and {andrii} are sorting prints for a school exhibition. The school, {shkola}, has a magazine, {zhurnal}. The magazine wants a handwritten card beside each group of photos.',
      'Tomorrow a visitor will be able to read a name and start a conversation. For your own card you’ll need a pen and a piece of paper.',
    ],
  },
  parts: [
    {
      id: 'main-text', title: 'At the café table',
      blocks: [
        { scene: scene('family-photo') },
        { p: 'The first picture is a family portrait in a frame. Under it lies a loose snapshot from Mariia’s childhood. Andrii recognises the cat straight away. Where’s Mariia?' },
        { pictures: [prints.family] },
        { p: 'Andrii points first to the woman, then to the man. Mariia is the child on the far right.' },
        { table: [
          ['Andrii', '**Хто це?**', 'Who’s this?'],
          ['Mariia', '**Це моя́ ма́ма.**', 'This is my mum.'],
          ['Andrii', '**А це?**', 'And this one?'],
          ['Mariia', '**Це мій та́то.**', 'This is my dad.'],
          ['Andrii', '**А де ти?**', 'And where are you?'],
          ['Mariia', '**А це я!**', 'And that’s me!'],
          ['Andrii', '**А кіт?**', 'And the cat?'],
          ['Mariia', '**Це мій кіт!**', 'That’s my cat!'],
        ] },
        { p: 'A short {vowel-a} turns the same question towards someone else. With a finger on the picture, two words are enough for “And this one?”' },
        { row: [sound('khto'), sound('tse'), sound('de'), sound('ty'), sound('ya')] },
        { p: 'Here are Mariia’s three answers about her family. The first word in each pair means “my”.' },
        { table: [['{moia} {mama}', 'my mum'], ['{mii} {tato}', 'my dad'], ['{mii} {kit}', 'my cat']] },
        { exercise: { kind: 'quiz', name: 'Whose picture?', instruction: 'Follow the arrows. Say Mariia’s lines aloud, then choose a word for each question.', questions: photo } },
      ],
    },
    {
      id: 'slips', title: 'Reading the slips',
      blocks: [
        { p: 'The magazine prints a label, {imia}, for the first name. Mariia jots the same word on a slip. In print the apostrophe sits between **м** and **я**. It stays there in handwriting too.' },
        { pictures: [{ src: written('ім’я'), alt: 'The word for first name in joined handwriting', caption: 'In print **ім’я**, in italics *ім’я*.' }] },
        { p: 'Beside the family picture is a view across the river. Its label is {misto}, “city”. Andrii pauses with his pencil in the air. **Як писа́ти сло́во?** “How do you write the word?”' },
        { list: cards('yak', 'pysaty', 'slovo') },
        { p: 'Some small letters in italics look much like handwriting. The **т** in *місто* has two round arches. The **и** in *писати* is open at the top.' },
        { p: 'On two more slips are a group of friends, {druzi}, and a portrait of the cat. Mariia has written **га́рний кіт**, “a beautiful cat”. In *друзі* the handwritten **д** has a loop below the line. In *гарний* the **г** looks like a short wave.' },
        { byHand: ['т', 'и', 'д', 'г'].map(letter => ({ letter, image: letterImage(letter) })) },
        { words: cards('misto', 'pysaty', 'druzi', 'harnyi') },
        { exercise: { kind: 'picture-to-letter', name: 'By hand', title: 'Which letter is it?', instruction: 'Choose the printed letter that matches the handwriting. Then listen for it in a word.', items: shapes } },
        { exercise: { kind: 'quiz', name: 'Two versions', instruction: 'Read the slip aloud, then find the same word in print.', questions: slips } },
      ],
    },
    {
      id: 'names', title: 'A name and a place',
      blocks: [
        { pictures: [{ ...prints.city, caption: '**Ки́їв — столи́ця.** Kyiv is the capital.' }] },
        { p: 'This is {kyiv}, the capital city, {stolytsia}, of {ukraina}. The dash in the caption stands where English has “is”.' },
        { p: 'Mariia signs the first line of her card. On the second she names the city in her photograph.' },
        { table: [['**Мене́ зва́ти Марі́я.**', 'My name is Mariia.'], ['Моє́ мі́сто — Ки́їв.', 'My city is Kyiv.']] },
        { p: 'The line in bold is one sentence, {rechennia}. Both lines together make up the text, {tekst}, of her card.' },
        { p: 'The word {zvaty} means “to call”. In {mene-zvaty} the whole phrase means “My name is …”. Her city comes after **моє́ мі́сто**, “my city”.' },
        { row: [sound('moie'), sound('misto'), sound('kyiv')] },
        { p: 'The first word of a sentence starts with a capital. A person’s name or a place name keeps its capital even in the middle of a line. That’s why *Марія* and *Київ* start with **М** and **К**, but *місто* and *кіт* have small letters in **Моє́ мі́сто** and **мій кіт**. Even “I” is small at the end of **А це я!**' },
        { heading: 'From the first stroke to the last dot' },
        { p: 'In *Марія* the **р** dips below the line and **і** has one dot. In *Київ* the **ї** has two. In *місто* the two arches of **т** lead into the final oval. A red ring marks a join in the drawings.' },
        { guide: { letters: letterGuides('М', 'К'), words: ['Марія', 'Київ', 'місто'] } },
        { exercise: { kind: 'handwriting', guided: true, name: 'Name and place', instruction: 'Trace each pair of letters and each word. Write Mariia’s name again without the outline. Check the height of the first letter, the stroke below the line and the dot.', lines: ['М м', 'К к', 'Марія', 'Київ', 'місто'], copy: 'Марія', sounds: cards('mariia', 'kyiv', 'misto') } },
        { exercise: { kind: 'find', name: 'Names in captions', instruction: 'Tap the one person or place name in each line. Check each answer, then read the whole line aloud.', rows: names } },
      ],
    },
    {
      id: 'spelling', title: 'When a vowel is hard to hear',
      blocks: [
        { p: 'Andrii has two more pictures. In one, a shop fills the frame. In the other, a kitten could almost fit inside a mug. The last print is a portrait of that same cat a year later.' },
        { pictures: [
          { ...prints.shop, caption: '**вели́кий магази́н** — a big shop' },
          { ...prints.small, caption: '**мале́нький кіт** — a small cat' },
          { ...prints.cat, caption: '**га́рний кіт** — a beautiful cat' },
        ] },
        { words: cards('velykyi', 'mahazyn', 'malenkyi', 'harnyi') },
        { p: 'There’s just room for a sailing boat on the wall. The caption needs only one word, {more}, “sea”.' },
        { pictures: [prints.sea] },
        { exercise: { kind: 'stress', name: 'Hear and see', instruction: 'Listen to each word and tap the vowel that carries the stress. Say the word again with the same stress.', sounds: stress } },
        { heading: 'The spelling on the card' },
        { p: 'In {mene-zvaty} the first vowel of the first word is easy to miss. In {velykyi} the middle vowel stands out. What about the other two?' },
        { p: 'Away from the stress, **е** and **и** can sound very close. The spelling is easier to remember by eye. The underlines show where the ear may leave you in doubt.' },
        { scene: {
          width: 580, height: 88, alt: 'The first е in мене and the first е and last и in великий are underlined.',
          svg: '<rect width="580" height="88" rx="8" fill="#fff4d9"/><g fill="#12305c" font-size="46" font-family="serif" text-anchor="middle" lang="uk"><text x="140" y="58">М<tspan text-decoration="underline">е</tspan>не́</text><text x="420" y="58">в<tspan text-decoration="underline">е</tspan>ли́к<tspan text-decoration="underline">и</tspan>й</text></g>',
        } },
        { exercise: { kind: 'fill-in', name: 'Hidden vowels', instruction: 'Cover the models and write the phrase and the word on paper from memory. Listen to the whole recording, then choose the missing letter in each line. Check your spelling against the answers.', items: gaps } },
      ],
    },
    {
      id: 'card', title: 'The exhibition card',
      blocks: [
        { scene: scene('letter-and-paper-boat') },
        { p: 'The boat has a place on the wall. The last photo shows two friends. On the back Mariia has written **мої́ дру́зі**, “my friends”.' },
        { pictures: [prints.friends] },
        { p: 'There are four ways of saying “my” on the slips. For now each pair belongs together, just as Mariia wrote it.' },
        { table: [
          ['{mii} {kit}', 'my cat'], ['{moia} {mama}', 'my mum'],
          ['{moie} {misto}', 'my city'], ['{moi} {druzi}', 'my friends'],
        ] },
        { exercise: { kind: 'quiz', name: 'On the wall', instruction: 'Choose the caption for each print. Listen to the word for what’s in the picture, then read the full caption aloud.', questions: wall } },
        { heading: 'Another table' },
        { p: 'A second print turns up at the next table. It was taken a moment later, when everyone had changed places.' },
        { pictures: [prints.other] },
        { exercise: { kind: 'quiz', name: 'A second photograph', instruction: 'Point to the woman, then to the child. Ask and answer both questions aloud, taking both parts. Choose the missing words to check what you said.', questions: talk } },
        { heading: 'One card for each contributor' },
        { p: 'Mariia’s small card has room for just a name and a city. The lines on the left help her keep the letters level. The plain card is yours to make on paper. In everyday handwriting the stress marks come off.' },
        { scene: card },
        { exercise: { kind: 'quiz', name: 'Your own card', instruction: 'Write a first name and a city on paper without tracing. Use Марія and Київ if you prefer or if you’re unsure of your spelling. For a larger card, write both full sentences from Mariia’s model. Lift your pen and leave a space between words. Cover the model and read your card back. Can you tell the name from the city? Do both have capitals? Keep your card private. Answer the questions about the ruled card above.', questions: sample } },
      ],
    },
    {
      id: 'words', title: 'Words from the exhibition',
      blocks: [
        { heading: 'Words to use' },
        { list: cards('mii', 'moia', 'moie', 'moi', 'misto', 'stolytsia', 'velykyi', 'malenkyi', 'harnyi', 'more', 'pysaty'), columns: 2 },
        { heading: 'On a card' },
        { list: cards('rechennia', 'tekst', 'imia', 'mene-zvaty', 'slovo', 'alfavit', 'zhurnal', 'shkola'), columns: 2 },
        { heading: 'After hours' },
        { scene: doors },
        { p: 'The café has three doors. At the front, {vkhid} marks the entrance. The sign turns from **відчи́нено** (open) to **зачи́нено** (closed). The arrow marks the way out, {vykhid}. The side door is marked {tualet}.' },
        { p: 'One last message arrives on Mariia’s phone. {dobranich} Good night!' },
        { exercise: { kind: 'sort', name: 'After hours', instruction: 'Sort the five signs and one message by what they tell you. Point to the right door in the sketch for each sign. Which words belong on the two sides of the same sign?', groups, sounds: signSounds } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and a phrase from her pages on ${fromAnna}.`,
      `Halia Raptova reads ${reads('halia')}. Zhenia Muzyka reads ${reads('zhenia')}. Nicolas Vion recorded them for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg recorded ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The recordings were trimmed and adjusted for volume.`,
      'Learn Ukrainian drew the illustrations and handwriting. The framed portrait draws on [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko. The birds beside the letter come from [a woven towel](https://honchar.org.ua/collections/detail/2314) from Makyshyn. Both originals are in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
