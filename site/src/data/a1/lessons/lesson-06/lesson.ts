import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonExercise } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { recordings as second } from '../lesson-02/lesson';
import { recordings as third } from '../lesson-03/lesson';
import { recordings as fourth } from '../lesson-04/lesson';
import { recordings as fifth } from '../lesson-05/lesson';
import { closeUp, counter, indexCards, nameLabel, portraits, detail } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const halia = (uk: string, en: string) => ({
  uk, en, voice: 'halia', source: commons + 'Uk-' + uk.replaceAll('́', '').replace('’', "'") + '.ogg',
});

// Computer audio is always labelled with the entire spoken line.
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const line = (voice: 'Leda' | 'Puck', uk: string, en: string) =>
  ({ uk, en, voice: `computer-${voice}`, source: gemini });
const own = {
  // The cover, red patch and its quiz use these lines when playback is picked by text.
  'patch-what': line('Puck', 'Що це?', 'What’s this?'),
  'patch-borshch': line('Leda', 'Це борщ.', 'It’s borshch.'),
  'patch-who': line('Puck', 'А хто це?', 'And who’s this?'),
  'patch-me': line('Leda', 'Це я!', 'It’s me!'),
  'what-this': line('Puck', 'Що це?', 'What’s this?'),
  'this-borshch': line('Leda', 'Це борщ.', 'It’s borshch.'),
  'who-this': line('Puck', 'А хто це?', 'And who’s this?'),
  'this-me': line('Leda', 'Це я!', 'It’s me!'),
  'where-phone': line('Puck', 'Де телефо́н?', 'Where’s the phone?'),
  'here': line('Leda', 'Тут.', 'Here.'),
  'print-what-this': line('Puck', 'Що це?', 'What’s this?'),
  'this-photo': line('Leda', 'Це фо́то.', 'It’s a photo.'),
  'still-there': line('Puck', 'Ти ще тут?', 'Are you still there?'),
  'yes-goodnight': line('Leda', 'Так. Добра́ніч!', 'Yes. Good night!'),
  'goodnight-andrii': line('Puck', 'Добра́ніч!', 'Good night!'),
  'this-jam': line('Leda', 'Це джем.', 'It’s jam.'),
  'this-cafe': line('Leda', 'Це кафе́.', 'It’s a café.'),
  'this-andrii': line('Leda', 'Це Андрі́й.', 'It’s Andrii.'),
  foto: line('Leda', 'фо́то', 'photo'),
  'alfavit-word': line('Leda', 'алфа́віт', 'alphabet'),
  shcho: ohoiko('що', 'what', 'ph-essential/'),
  imia: { uk: 'ім’я́', en: 'first name', voice: 'svitlana', source: commons + 'Uk-ім’я.ogg' },
  kafe: halia('кафе́', 'café'),
  telefon: ohoiko('телефо́н', 'phone', 'ph-language/'),
  shche: halia('ще', 'still'),
  dzhem: halia('джем', 'jam'),
  dvi: halia('дві', 'two (as in two letters)'),
};
const fromFirst = {
  borshch: { ...first.borshch, en: 'borshch (beetroot soup)' }, gudzyk: first.gudzyk,
  'yevro-word': line('Leda', 'є́вро', 'euro'), shkola: first.shkola, hotel: first.hotel,
  andrii: first.andrii, kyiv: first.kyiv, den: first.den, khto: first.khto, de: first.de,
  tak: first.tak, tut: first.tut, abetka: first.abetka,
  'vowel-u': { ...first['vowel-u'], en: 'in' },
};
const fromSecond = {
  tse: { ...second.tse, en: 'this, this is' },
  'bud-laska': { ...second['bud-laska'], uk: 'будь ла́ска', en: 'please' },
  diakuiu: { ...second.diakuiu, uk: 'дя́кую', en: 'thank you' },
};
const fromThird = { dva: third.dva, ty: { ...third.ty, en: 'you (to a friend)' } };
const fromFourth = {
  litera: { ...fourth.litera, en: 'letter of the alphabet' }, zvuk: fourth.zvuk, mariia: fourth.mariia,
};
const fromFifth = {
  zhinka: fifth.zhinka, cholovik: fifth.cholovik, yizha: fifth.yizha, povtoryty: fifth.povtoryty,
  zhyty: { uk: 'жи́ти', en: 'to live', voice: 'UnconcernedCape',
    source: commons + 'LL-Q8798_(ukr)-UnconcernedCape-жити.wav' },
  povtorit: line('Leda', 'Повторі́ть', 'say that again'),
  kyievi: line('Leda', 'Ки́єві', 'Kyiv, after “in”'),
  'v-kyievi': line('Leda', 'в Ки́єві', 'in Kyiv'),
  'mariia-city': fifth['mariia-city'],
  'mariia-repeat': fifth['mariia-repeat'],
  // The counter uses Mariia’s reply. The word list names Anna’s recording by key.
  'mariia-thanks': fifth['mariia-thanks'],
  thanks: fifth.thanks,
};
// The word “here” in the quiz has its own button. The reply in the table uses the take from the scene.
const clips = { ...fromFirst, ...fromSecond, ...fromThird, ...fromFourth, ...fromFifth, ...own };
type Key = keyof typeof clips;
const url = (key: Key) => {
  const number = key in own ? 6 : key in fromFifth ? 5 : key in fromFourth ? 4
    : key in fromThird ? 3 : key in fromSecond ? 2 : 1;
  return `/audio/a1/lesson-0${number}/${key}.mp3`;
};
const sound = (key: Key) => ({ text: clips[key].uk, url: url(key) });
const dialogue = (name: string, turns: [string, Key][]) => {
  // Two questions have the same words but come from different takes.
  const table = turns.map(([speaker, key]) => [speaker, `{${key}}`, clips[key].en]);
  const text = turns.map(([, key]) => clips[key].uk).join(' ');
  const file = `conversation-lesson-06-${name}`;
  const conversation = { url: `/audio/a1/lesson-06/${file}.mp3`, text };
  return { table, conversation, file };
};
const redPatch = dialogue('red-patch', [
  ['Andrii', 'patch-what'], ['Mariia', 'patch-borshch'], ['Andrii', 'patch-who'], ['Mariia', 'patch-me'],
]);
const photos = dialogue('two-photos', [
  ['Andrii', 'what-this'], ['Mariia', 'this-borshch'], ['Andrii', 'who-this'], ['Mariia', 'this-me'],
  ['Andrii', 'where-phone'], ['Mariia', 'here'],
]);
const print = dialogue('print', [['Andrii', 'print-what-this'], ['Mariia', 'this-photo']]);
const phone = dialogue('call', [['Andrii', 'still-there'], ['Mariia', 'yes-goodnight'], ['Andrii', 'goodnight-andrii']]);

// Only the individual turns belong in the automatic phrase lookup.
export const recordings = {
  ...clips,
  ...Object.fromEntries([redPatch, photos, print, phone].map(({ conversation, file }) => [
    file,
    { uk: conversation.text, en: 'conversation', voice: 'computer-Puck and computer-Leda', source: gemini },
  ])),
};
const card = (key: Key) => ({ ...sound(key), en: clips[key].en });
const cards = (...keys: Key[]) => keys.map(card);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map(key => [clips[key].uk, url(key)]));

const letters: [string, Key, string][] = [
  ['Щ', 'shcho', 'QmBLieIuf6Q'], ['Ф', 'telefon', 'haHRsFFZRQI'], ['Ґ', 'gudzyk', 'gNjHqjTW9WQ'],
];
const alphabet = letters.map(([upper, key, video]) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: letterImage(upper + ' ' + upper.toLowerCase()),
  sound_type: 'consonant', key_word: clips[key].uk, note: clips[key].en, sound: url(key),
}));

type Question = NonNullable<Extract<LessonExercise, { kind: 'quiz' }>['questions']>[number];
type Choice = [text: string, why: string];
// The first choice is the key. Quiz shuffles the choices together with their reasons.
function ask(question: string, key: Key, choices: Choice[], extra: Partial<Question> = {}): Question {
  return {
    question, options: choices.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: choices.map(([, why]) => why), sounds: [sound(key)], ...extra,
  };
}

const views = [
  ask('Що це? A spoon appears at the edge of the red patch. There’s a swirl of cream and a sprig of dill.', 'patch-borshch', [
    ['Це борщ.', 'The spoon is in a bowl of borshch, a beetroot soup.'],
    ['Це джем.', 'Jam could be just as red. The dill is the clue to a savoury dish.'],
    ['Це кафе́.', 'The café is where Mariia and Andrii are sitting now. The question is about the dish.'],
  ]),
  ask('А хто це? And who’s this? The woman serving lunch recognises herself. What does she say?', 'patch-me', [
    ['Це я!', 'She recognises herself. Це я! means “It’s me!”'],
    ['Це Андрі́й.', 'That would put Andrii in the picture. He’s the one asking.'],
    ['Це борщ.', 'That tells us what’s in the bowl. Now he’s asking about the woman.'],
  ]),
];

const models = [
  { ...card('shcho'), mark: 'щ' }, { ...card('borshch'), mark: 'щ' },
  { ...card('gudzyk'), mark: 'дз' }, { ...card('dzhem'), mark: 'дж' },
];
const sort = {
  groups: {
    'One sound': [
      { text: clips.gudzyk.uk, why: 'The third and fourth letters in ґу́дзик give one sound.' },
      { text: clips.dzhem.uk, why: 'The first two letters of джем give a single sound.' },
    ],
    'Two sounds': [
      { text: clips.shcho.uk, why: 'In що, щ gives ш followed by ч at the start.' },
      { text: clips.borshch.uk, why: 'In борщ, щ gives ш followed by ч at the end.' },
    ],
  },
  sounds: byText('shcho', 'borshch', 'gudzyk', 'dzhem'),
};

function gap(sentence: string, answer: string, options: string[], explanation: string): FillInQuestionProps {
  return { sentence, answer, options, mode: 'orthography', sound: sound('imia'), explanation };
}
const label = [
  gap('ім___я', '’', ['ь', '’', 'й'], 'The apostrophe goes between м and я in ім’я́. It keeps м hard.'),
  gap('і___’я', 'м', ['м', 'н', 'т'], 'The letter before the apostrophe in ім’я́ is м.'),
  gap('ім’___', 'я', ['ю', 'є', 'я'], 'The last letter in ім’я́ gives the two sounds й and а.'),
];

function hand(key: Key, answer: string, alt: string, why: string, a: Choice, b: Choice) {
  return { emoji: letterImage(answer), alt, answer, distractors: [a[0], b[0]], optionWhy: [why, a[1], b[1]], sound: sound(key) };
}
const handwriting = [
  hand('shcho', 'щ', 'Three downstrokes with a little loop below the line', 'The loop after the third stroke belongs to щ.',
    ['ш', 'The three strokes of ш end without a loop.'], ['ц', 'Only two downstrokes come before the loop in ц.']),
  hand('telefon', 'ф', 'Two ovals with a long stroke between them', 'The long stroke of ф goes between two ovals.',
    ['о', 'There’s only one oval in о.'], ['р', 'The long stroke of р has no oval on the left.']),
  hand('gudzyk', 'ґ', 'A slanting downstroke with a hook at the bottom and a short top stroke that turns up on the right', 'The tip of the top stroke turns up in ґ.',
    ['г', 'Handwritten г is a wave with no stroke across the top.'], ['й', 'The short mark of й sits over the shape of и.']),
];

const runs: [string, Key, string, string][] = [
  ['Г Ґ Д', 'gudzyk', 'Б', 'Е'], ['Е Є Ж', 'yevro-word', 'І', 'З'], ['І Ї Й', 'kyiv', 'И', 'Є'],
  ['Ї Й К', 'andrii', 'І', 'Л'], ['Ш Щ Ь', 'shcho', 'Ч', 'Ц'], ['Щ Ь Ю', 'den', 'Я', 'Й'],
];
const gaps = runs.map(([run, key, a, b]) => {
  const [left, middle, right] = run.split(' ');
  return ask(`${left}  ___  ${right}`, key, [middle, a, b].map(letter => [
    letter, letter === middle ? `${run}. The middle letter is in ${clips[key].uk}.` : `${letter} doesn’t go here. The order is ${run}.`,
  ]));
});
const files: Key[] = ['telefon', 'yizha', 'borshch', 'kafe', 'gudzyk'];
const index = {
  items: files.map(key => clips[key].uk), correct_order: [2, 4, 1, 3, 0],
  explanation: 'The initials go in the order Б, Ґ, Ї, К, Т. The button goes between the bowl and the food basket.',
  sounds: byText(...files),
};
function ending(key: Key, last: string, a: Choice, b: Choice) {
  const word = clips[key].uk;
  return ask(`Which letter ends **${word}**?`, key, [[last, `The last letter in ${word} is ${last}.`], a, b]);
}
const endings = [
  ending('borshch', 'щ', ['ш', 'The last letter has a tail, and ш doesn’t.'], ['ч', 'You hear ш and ч at the end, but one letter, щ, stands for both.']),
  ending('telefon', 'н', ['ф', 'The ф is in the middle.'], ['о', 'There’s one more letter after о.']),
  ending('kafe', 'е', ['є', 'The top loop of е is closed. In є it’s open on the right.'], ['ф', 'There’s a vowel after ф.']),
  ending('imia', 'я', ['’', 'The apostrophe sits before the final vowel.'], ['а', 'After the apostrophe, one letter gives й and а.']),
];

const questions = (['zhinka', 'cholovik', 'yizha', 'telefon'] as const).map((key): FillInQuestionProps => {
  const person = key === 'zhinka' || key === 'cholovik';
  const word = person ? 'khto' : 'shcho';
  return {
    sentence: '___?', mode: 'form-choice', options: ['Хто', 'Що'], answer: person ? 'Хто' : 'Що',
    sound: sound(word), explanation: `${clips[key].uk} means “${clips[key].en}”. ${person ? 'Хто asks about the person.' : 'Що asks about the thing.'}`,
  };
});
const polite = [
  ask('The caption says “Я живу́ в Ки́єві.” Which name will you look for on the map?', 'kyiv', [
    ['Ки́їв', 'Ки́їв is the name on the map. The caption has в Ки́єві, “in Kyiv”.'],
    ['Ки́єві', 'That form follows в in the caption. The name on the map is Ки́їв.'],
    ['тут', 'Тут means “here”. It doesn’t name the city.'],
  ]),
  ask('The grinder drowns out the price. You ask politely to hear it again. Повторі́ть, ___.', 'mariia-repeat', [
    ['будь ла́ска', 'Повторі́ть, будь ла́ска means “Please say that again.”'],
    ['дя́кую', 'Дя́кую means “thank you”. The missing words mean “please”.'],
    ['де', 'Де asks “where?” Here you need the words for “please”.'],
  ]),
  ask('You’ve heard the price this time. How do you thank the person warmly? Ду́же ___!', 'mariia-thanks', [
    ['дя́кую', 'Ду́же дя́кую! means “Thank you very much!”'],
    ['будь ла́ска', 'Here будь ла́ска means “please”. The missing word means “thank you”.'],
    ['тут', 'Тут means “here”. Which word thanks the cashier?'],
  ]),
];
const call = [
  ask('The line goes quiet. Which word in **Ти ще тут?** means “here”?', 'still-there', [
    ['тут', 'Тут means “here”. In English we’d ask “Are you still there?” on the phone.'],
    ['ще', 'Ще means “still” here.'], ['ти', 'Ти is “you” to a friend.'],
  ]),
  ask('The line goes quiet for a moment. Which word in his question means “still”?', 'still-there', [
    ['ще', 'Ще means “still” in Ти ще тут?'], ['тут', 'Тут tells us where.'], ['ти', 'Ти means “you”.'],
  ]),
  ask('Mariia confirms she’s there and says good night. How does her reply begin? ___. Добра́ніч!', 'yes-goodnight', [
    ['Так', 'Так means “yes”. Andrii replies with just the farewell, Добра́ніч!'],
    ['Де', 'Де asks “where?” Mariia is answering a question.'],
    ['Хто', 'Хто asks “who?” Mariia already knows who’s calling.'],
  ], { sounds: [sound('yes-goodnight'), sound('goodnight-andrii')] }),
];
const extra = [
  ask('Which caption fits this corner of the second picture?', 'telefon', [
    ['телефо́н', 'The camera lenses in the corner belong to the phone.'],
    ['кафе́', 'The café is the setting. The detail shows something on the table.'],
    ['борщ', 'Those two circles are lenses. The bowl was in the other picture.'],
  ], { image: detail }),
  ask('Which letter will you file the phone under?', 'telefon', [
    ['Т', 'Телефо́н starts with т.'], ['Ф', 'The ф comes after the second е.'], ['Н', 'The н is at the other end.'],
  ]),
  ask('Which letter comes just before that one in the alphabet?', 'telefon', [
    ['С', 'The three neighbours are С Т У.'], ['У', 'У comes immediately after Т.'], ['Р', 'There’s one letter between Р and Т.'],
  ]),
];

const listed = new Intl.ListFormat('en-GB');
function credits(voice: string) {
  return listed.format(Object.values(clips).filter(r => r.voice === voice)
    .map(r => `[“${r.en}”](${encodeURI(r.source)})`));
}
const pages: Record<string, string> = {
  'ph-essential/': 'essential phrases', 'ph-language/': 'language',
  'ph-numbers/': 'numbers', 'ph-needs/': 'daily needs', 'ph-places/': 'places', 'ukrainian-national-symbols/': 'national symbols',
};
const annaCredits = listed.format(Object.entries(pages).flatMap(([path, label]) => {
  const words = Object.values(clips).filter(r => r.source === anna + path).map(r => r.uk);
  return words.length ? [`[${label}](${anna}${path}) (${words.join(', ')})`] : [];
}));

export const lesson: Lesson = {
  number: 6,
  everyWordAloud: true,
  title: 'The whole alphabet',
  subtitle: 'Two photos for a magazine',
  description: 'Ask about a person and a thing, write the last three Ukrainian letters and put picture captions in alphabetical order.',
  sounds: Object.fromEntries((Object.keys(clips) as Key[]).map(key => [key, sound(key)])),
  cover: {
    scene: closeUp,
    lead: '**Що це?** What’s this?',
    text: [
      'After signing up at the school, Mariia meets Andrii at the café. He has two photos for the school magazine. On his phone the first is just a patch of red.',
      'A finger on the screen brings a little more of the picture into view.',
    ],
  },
  parts: [
    {
      id: 'close-up', title: 'The red patch',
      blocks: [
        { p: 'The window says **кафе́**, “café”. There’s **джем**, jam, on the table and **борщ**, beetroot soup, on the menu. Which one is the red patch in the photo?' },
        { p: '“**Що це?**” Andrii asks, pointing at the red patch. Then a woman’s face comes into view. “**А хто це?**” And who’s this? Mariia laughs. She knows that face.' },
        { exercise: { kind: 'quiz', name: 'Two views', instruction: 'Say each question aloud. Choose Mariia’s reply, first about the dish and then about the woman.', questions: views } },
        { scene: counter },
        { p: 'The photo shows lunch at the school last year. Mariia is the one serving the soup. Here are the first four lines of their conversation.' },
        { table: redPatch.table.map(([, turn, en]) => [turn, en]), conversation: redPatch.conversation },
        { p: 'Here **що** asks about the thing and **хто** about the person. The reply can start with **це** either way.' },
      ],
    },
    {
      id: 'cards', title: 'Three more letters',
      blocks: [
        { scene: scene('borshch') },
        { p: 'In the question, **щ** comes first in **що**. In the answer the same letter comes last in **борщ**.' },
        { p: 'Andrii puts his **телефо́н**, his phone, on the table. Mariia holds up a closed envelope, and he can’t see what’s inside.' },
        { table: print.table, conversation: print.conversation },
        { p: 'Mariia slides the print out of the envelope and shows it to Andrii.' },
        { p: 'Both words, **телефо́н** and **фо́то**, have **ф**, and so does the sign in the window, **КАФЕ**.' },
        { scene: scene('tailor') },
        { p: 'Something rolls out from under the phone. A **ґу́дзик**, a button, has come off Andrii’s coat. The tailor next door can sew it back on.' },
        { p: '**Г** and **Ґ** are two different letters, each with its own sound. In print, the top of **Г** in **готе́ль** (“hotel”) is flat. The tip of **Ґ** in **ґу́дзик** turns up.' },
        { alphabet },
        { p: 'In italics the three pairs are *Щ щ*, *Ф ф* and *Ґ ґ*. The little tail of *щ* drops below the line. In *ф* the long stroke goes between two ovals. The raised tip is still there in *ґ*.' },
        { exercise: { kind: 'watch', name: 'The last three cards', instruction: 'Watch the three videos and repeat each example after Anna Ohoiko.', items: alphabet.map(({ upper, lower, video }) => ({
          letter: upper + ' ' + lower, video: 'https://www.youtube.com/watch?v=' + video,
        })) } },
        { heading: 'The soup, the button and the jam' },
        { p: 'A letter, **лі́тера**, is something you write. A sound, **звук**, is something you hear. One letter can give two sounds. In the first two words below, **щ** gives **ш** followed straight away by **ч**.' },
        { p: 'In the next two words it’s the other way round, and two letters give one sound. They’re the third and fourth letters in the word for “button” and the first two in the word for “jam”. The blue letters show which part to listen for.' },
        { words: models },
        { exercise: { kind: 'sort', name: 'One sound or two?', instruction: 'Say each word, then sort it by its blue letters in the list above. Do they give one sound or two?', ...sort } },
        { heading: 'A name under the picture' },
        { p: 'The magazine needs the first name of the woman serving the soup. Next to **ім’я́**, “first name”, Andrii writes **Марі́я**. On the line for the photographer he writes **Андрі́й**.' },
        { p: 'The small mark between **м** and **я** in **ім’я́** is an apostrophe. It keeps **м** hard. The **я** after it gives two sounds, **й** and **а**. The apostrophe has no sound of its own, and no letter is missing. The little stroke above **я** marks the stress.' },
        { exercise: { kind: 'fill-in', name: 'Three copies of the label', instruction: 'Choose the missing mark or letter in each copy of “first name”. The label has no stress mark.', items: label } },
      ],
    },
    {
      id: 'label', title: 'A caption by hand',
      blocks: [
        { p: 'Andrii has written the captions on the backs of the prints. In joined writing, **щ** and **ш** start alike. The loop under **щ** is easy to miss. The handwritten **г** is a short wave. In **ґ** a stroke runs across the top and turns up at the right.' },
        { byHand: ['ш', 'щ', 'ф', 'г', 'ґ'].map(letter => ({ letter, image: letterImage(letter) })) },
        { exercise: { kind: 'picture-to-letter', name: 'From handwriting to print', title: 'Which letter is it?', instruction: 'Choose the matching letter in print.', items: handwriting } },
        { heading: 'Where the pen leaves the paper' },
        { scene: nameLabel },
        { p: 'In **ім’я** the pen comes off the paper after **м**. The apostrophe is a short mark above the middle line. The **я** starts afresh. On an ordinary label there’s no stress mark.' },
        { p: 'Here are the same three pairs in print (**Щ щ**, **Ф ф**, **Ґ ґ**) and italics (*Щ щ*, *Ф ф*, *Ґ ґ*) beside the handwritten forms below. In **що**, **фото** and **ґудзик** the red ring shows where the first letter joins the next one. The ring stays off the label.' },
        { guide: { letters: letterGuides('Щ', 'Ф', 'Ґ'), words: ['що', 'фото', 'ґудзик'] } },
        { exercise: { kind: 'handwriting', name: 'On the back of a print', guided: true, instruction: 'Trace the letters and words, then copy the last word on a fresh line.',
          lines: ['Щ щ', 'Ф ф', 'Ґ ґ', 'що', 'ґудзик', 'фото'], copy: 'фото', sounds: [sound('shcho'), sound('gudzyk')] } },
      ],
    },
    {
      id: 'alphabet', title: 'All 33 in order',
      blocks: [
        { p: 'The magazine files each picture under the first letter of its caption. The index starts with the alphabet, a row of all 33 letters, and both **алфа́віт** and **абе́тка** mean “alphabet”. Mariia finds **Ґ** for the button just after **Г**.' },
        { p: 'The [alphabet recording from PodorozhiUA](https://podorozhiua.com/1-0/1-3m/) is track S1-11. It gives the name of each letter in order, with time to repeat it.' },
        { letters: Array.from('АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ') },
        { p: 'There’s a place for the soft sign, **ь**, between **щ** and **ю**. The apostrophe is a mark, so it has no place of its own in the alphabet.' },
        { p: 'The editor has a puzzle for Mariia. Can she fit the whole alphabet into fifteen cards? Every letter turns up at least once in her set below. Sometimes a letter comes at the very end, like the soft sign in **готе́ль**.' },
        { list: cards('andrii', 'borshch', 'bud-laska', 'hotel', 'gudzyk', 'diakuiu', 'yevro-word', 'imia', 'yizha', 'povtoryty', 'telefon', 'khto', 'tse', 'cholovik', 'shkola'), columns: 2 },
        { exercise: { kind: 'quiz', name: 'Missing neighbours', instruction: 'Listen to track S1-11 above. Choose the missing letter in each group of three. After each answer you’ll hear a word with that letter.', questions: gaps } },
        { heading: 'The picture index' },
        { scene: indexCards },
        { p: 'The bowl of soup is labelled **борщ**. The basket is labelled **ї́жа**, “food”. The labels start with different letters, so the two pictures go in different places in the index.' },
        { exercise: { kind: 'order', name: 'Five loose pictures', instruction: 'Tap the captions in alphabetical order. Each starts with a different letter.', ...index } },
        { exercise: { kind: 'quiz', name: 'The other end of the word', instruction: 'Choose the last letter of each caption.', questions: endings } },
      ],
    },
    {
      id: 'main-text', title: 'The two photos',
      blocks: [
        { p: 'The friends have the first photo in front of them. Andrii pats the table for his phone. He needs it for the second photo.' },
        { table: photos.table, conversation: photos.conversation },
        { p: 'Mariia lifts the print and hands Andrii his phone. The second photo shows the café table. How many photos do they have now? **два**, “two”. Pictures 1 and 2 below show a **жі́нка**, a woman, and a **чолові́к**, a man.' },
        { scene: portraits },
        { exercise: { kind: 'fill-in', name: 'At the table', instruction: 'Start with picture 1 and work through to picture 4, one question per picture. Choose “Who?” or “What?” Then say the full question with це aloud and answer it.', items: questions } },
        { heading: 'At the counter' },
        { p: 'Mariia writes a caption under her picture. **Я живу́ в Ки́єві.** “I live in Kyiv.” The city on the map is **Ки́їв**. In the caption, **в Ки́єві** means “in Kyiv”.' },
        { p: 'The coffee grinder starts just as the cashier says the price. Mariia asks, “**Повторі́ть, будь ла́ска.**” That’s “Please say that again.” This time she hears the price. “**Ду́же дя́кую!**” Thank you very much!' },
        { exercise: { kind: 'quiz', name: 'The caption and the coffee', instruction: 'Match the caption to the map. Then complete the two lines at the counter.', questions: polite } },
        { heading: 'A late call' },
        { scene: scene('sleeping-lions') },
        { p: 'That night the friends send off the photos. Then they talk on the phone, both ready for bed. After a long silence Andrii wonders if Mariia is still on the line.' },
        { table: phone.table, conversation: phone.conversation },
        { p: 'Here **ще** means “still”. The friends both say **Добра́ніч!**, “Good night!”, before bed.' },
        { exercise: { kind: 'quiz', name: 'The last call', instruction: 'Listen to the call above. Read it with a partner or take both parts yourself. Then answer from memory.', questions: call } },
      ],
    },
    {
      id: 'words', title: 'Words and one more picture',
      blocks: [
        { heading: 'For your own captions and conversations' },
        { list: cards('shcho', 'borshch', 'imia', 'kafe', 'telefon', 'shche'), columns: 2 },
        { table: [['**фо́то**', 'photo']] },
        { p: 'The farewell before bed is **Добра́ніч!**, “Good night!”' },
        { heading: 'For reading' },
        { table: [['**алфа́віт**', 'alphabet']] },
        { list: cards('gudzyk', 'abetka', 'dzhem'), columns: 2 },
        { heading: 'Words you’ve met before' },
        { list: cards('khto', 'tse', 'zhinka', 'cholovik', 'yizha', 'litera', 'zvuk', 'dva', 'dvi', 'povtoryty', 'bud-laska', 'diakuiu', 'thanks', 'ty'), columns: 2 },
        { p: 'How many photos? **два**. How many letters in **що**? **дві**. Both answers mean “two”.' },
        { p: 'The word **жи́ти** means “to live”. In Mariia’s caption, **Я живу́ в Ки́єві**, the first two words mean “I live”. The little word **в** means “in”. Another form is {vowel-u}. At the counter she says “**Повторі́ть, будь ла́ска.**” You hear **Повторі́ть**, “say that again”, from **повтори́ти**.' },
        { exercise: { kind: 'quiz', name: 'Extra practice with another close-up', instruction: 'Choose a caption for this detail, then find its place in the index.', questions: extra } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and phrases from her pages on ${annaCredits}. Her [alphabet videos](${anna}ukrainian-alphabet/) show the three letters.`,
      `For the Shtooka Project, Nicolas Vion recorded Halia Raptova reading ${credits('halia')} and recorded Zhenia Muzyka reading ${credits('zhenia')} ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Svitlana Churak reads ${credits('svitlana')} for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). Tohaomg recorded ${credits('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).`,
      `UnconcernedCape reads ${credits('UnconcernedCape')} for Lingua Libre ([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)).`,
      `Leda reads Mariia’s lines and the words for “photo”, “alphabet”, “euro”, “Kyiv” after “in”, “in Kyiv” and “say that again”. Puck reads Andrii’s lines. Both are computer-made voices from [Google Gemini](${gemini}).`,
      'The short recordings were trimmed and their volume adjusted. The [complete alphabet](https://podorozhiua.com/1-0/1-3m/) is by Alla Nedashkivska and Olena Sivachenko, PodorozhiUA ([CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/)).',
      'The illustrations and handwriting are by Learn Ukrainian ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The bowl and the sleeping lions follow [a bowl from Pistyn](https://honchar.org.ua/collections/detail/2276) and [a clay lion from Ichnia](https://honchar.org.ua/collections/detail/1065) in the Ivan Honchar Museum. The tailor’s shirt follows [an embroidered shirt](https://museum.kh.ua/kolektsiia/tk-5267/) in the Sumtsov Kharkiv Historical Museum.',
    ],
  },
};
