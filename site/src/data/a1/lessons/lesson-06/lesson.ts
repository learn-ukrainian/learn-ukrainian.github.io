import type { FillInQuestionProps } from '../../../../components/FillIn';
import { letterGuides } from '../../../../components/letterGuides';
import { letterImage } from '../../../../components/letterStrokes';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonExercise } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { closeUp, counter, indexCards, nameLabel, portraits, detail } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const halia = (uk: string, en: string) => ({
  uk, en, voice: 'halia', source: commons + 'Uk-' + uk.replaceAll('́', '').replace('’', "'") + '.ogg',
});

// The same two complete lines as in lesson 5. All individual words have human voices.
const holos = 'https://huggingface.co/datasets/Morkon/holos-voices-uk-cc0';
const own = {
  city: { uk: 'Я живу́ в Ки́єві.', en: 'I live in Kyiv.', voice: 'computer-mariia', source: holos },
  repeat: { uk: 'Повторі́ть, будь ла́ска.', en: 'Please say that again.', voice: 'computer-mariia', source: holos },
  shcho: ohoiko('що', 'what', 'ph-essential/'),
  tse: ohoiko('це', 'this, this is', 'ph-language/'),
  imia: halia('ім’я́', 'first name'),
  kafe: halia('кафе́', 'café'),
  telefon: ohoiko('телефо́н', 'phone', 'ph-language/'),
  shche: halia('ще', 'still'),
  dobranich: { uk: 'Добра́ніч!', en: 'Good night!', voice: 'tohaomg', source: commons + 'LL-Q8798_(ukr)-Tohaomg-добраніч.wav' },
  alfavit: halia('алфа́віт', 'alphabet'),
  dzhem: halia('джем', 'jam'),
  dva: ohoiko('два', 'two', 'ph-numbers/'),
  dvi: ohoiko('дві', 'two (feminine)', 'ph-numbers/'),
  zvuk: halia('звук', 'sound'),
  litera: halia('лі́тера', 'letter'),
  zhyty: halia('жи́ти', 'to live'),
  zhinka: halia('жі́нка', 'woman'),
  cholovik: ohoiko('чолові́к', 'man', 'ph-essential/'),
  yizha: ohoiko('ї́жа', 'food', 'ph-food/'),
  povtoryty: ohoiko('повтори́ти', 'to repeat', 'ph-language/'),
  please: ohoiko('будь ла́ска', 'please', 'ph-essential/'),
  thanks: ohoiko('дя́кую', 'thank you', 'ph-essential/'),
  warm: ohoiko('Ду́же дя́кую!', 'Thank you very much!', 'ph-essential/'),
  ty: ohoiko('ти', 'you (to a friend)', 'ph-essential/'),
  mariia: { uk: 'Марі́я', en: 'Mariia', voice: 'zhenia', source: commons + 'Uk-Марія.ogg' },
  kyievi: { uk: 'Ки́єві', en: 'Kyiv (in Kyiv)', voice: 'bicolino', source: commons + 'LL-Q8798_(ukr)-Bicolino34-Києві.wav' },
};

export const recordings = {
  ...own, borshch: { ...first.borshch, en: 'borshch (beetroot soup)' }, gudzyk: first.gudzyk,
  shkola: first.shkola, hotel: first.hotel, andrii: first.andrii, kyiv: first.kyiv, den: first.den, khto: first.khto,
  ya: first.ya, de: first.de, tut: first.tut, tak: first.tak, metro: first.metro,
  'vowel-a': { ...first['vowel-a'], en: 'and' }, 'vowel-u': { ...first['vowel-u'], en: 'in' },
};
type Key = keyof typeof recordings;
const url = (key: Key) => `/audio/a1/lesson-0${key in own ? 6 : 1}/${key}.mp3`;
const sound = (key: Key, text = recordings[key].uk) => ({ text, url: url(key) });
const card = (key: Key) => ({ ...sound(key), en: recordings[key].en });
const cards = (...keys: Key[]) => keys.map(card);
const byText = (...keys: Key[]) => Object.fromEntries(keys.map(key => [recordings[key].uk, url(key)]));

const letters: [string, Key, string][] = [
  ['Щ', 'shcho', 'QmBLieIuf6Q'], ['Ф', 'telefon', 'haHRsFFZRQI'], ['Ґ', 'gudzyk', 'gNjHqjTW9WQ'],
];
const alphabet = letters.map(([upper, key, video]) => ({
  upper, lower: upper.toLowerCase(), video, handwriting: letterImage(upper + ' ' + upper.toLowerCase()),
  sound_type: 'consonant', key_word: recordings[key].uk, note: recordings[key].en, sound: url(key),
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
  ask('Що це? A spoon appears at the edge of the red patch. There’s a swirl of cream and a sprig of dill.', 'borshch', [
    ['Це борщ.', 'The spoon is in a bowl of borshch, a beetroot soup.'],
    ['Це джем.', 'Jam could be just as red. The dill is the clue to a savoury dish.'],
    ['Це кафе́.', 'The café is where the picture was taken. The question is about the dish.'],
  ]),
  ask('А хто це? And who’s this? The woman serving lunch recognises herself. What does she say?', 'ya', [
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
      { text: recordings.gudzyk.uk, why: 'The third and fourth letters in ґу́дзик go together.' },
      { text: recordings.dzhem.uk, why: 'The first two letters of джем give a single sound.' },
    ],
    'Two sounds': [
      { text: recordings.shcho.uk, why: 'In що, щ gives ш followed by ч at the start.' },
      { text: recordings.borshch.uk, why: 'In борщ, щ gives ш followed by ч at the end.' },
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
  hand('gudzyk', 'ґ', 'A short wave with a raised tip above it', 'The raised tip identifies ґ.',
    ['г', 'The wave of г has nothing above it.'], ['й', 'The short mark of й sits over the shape of и.']),
];

const runs: [string, Key, string, string][] = [
  ['Г Ґ Д', 'gudzyk', 'Б', 'Е'], ['Е Є Ж', 'kyievi', 'І', 'З'], ['І Ї Й', 'kyiv', 'И', 'Є'],
  ['Ї Й К', 'andrii', 'І', 'Л'], ['Ш Щ Ь', 'shcho', 'Ч', 'Ц'], ['Щ Ь Ю', 'den', 'Я', 'Й'],
];
const gaps = runs.map(([run, key, a, b]) => {
  const [left, middle, right] = run.split(' ');
  return ask(`${left}  ___  ${right}`, key, [middle, a, b].map(letter => [
    letter, letter === middle ? `${run}. The middle letter occurs in ${recordings[key].uk}.` : `${letter} falls outside this group. The order is ${run}.`,
  ]));
});
const files: Key[] = ['telefon', 'yizha', 'borshch', 'kafe', 'gudzyk'];
const index = {
  items: files.map(key => recordings[key].uk), correct_order: [2, 4, 1, 3, 0],
  explanation: 'The initials go in the order Б, Ґ, Ї, К, Т. The button goes between the bowl and the food basket.',
  sounds: byText(...files),
};
function ending(key: Key, last: string, a: Choice, b: Choice) {
  const word = recordings[key].uk;
  return ask(`Which letter ends **${word}**?`, key, [[last, `The last letter in ${word} is ${last}.`], a, b]);
}
const endings = [
  ending('borshch', 'щ', ['ш', 'The last letter has a tail.'], ['ч', 'The final two sounds share one letter.']),
  ending('telefon', 'н', ['ф', 'The ф is in the middle.'], ['о', 'One consonant follows the stressed о.']),
  ending('kafe', 'е', ['є', 'The final letter has a straight back.'], ['ф', 'There’s a vowel after ф.']),
  ending('imia', 'я', ['’', 'The apostrophe sits before the final vowel.'], ['а', 'After the apostrophe, one letter gives й and а.']),
];

const questions = (['zhinka', 'cholovik', 'yizha', 'telefon'] as const).map((key): FillInQuestionProps => {
  const person = key === 'zhinka' || key === 'cholovik';
  const word = person ? 'khto' : 'shcho';
  return {
    sentence: '___?', mode: 'form-choice', options: ['Хто', 'Що'], answer: person ? 'Хто' : 'Що',
    sound: sound(word), explanation: `${recordings[key].uk} means “${recordings[key].en}”. ${person ? 'Хто asks about the person.' : 'Що asks about the thing.'}`,
  };
});
const polite = [
  ask('Mariia gives her city in the caption. Я живу́ в ___.', 'kyievi', [
    ['Ки́єві', 'В Ки́єві means “in Kyiv”. The city name ends in і here.'],
    ['Ки́їв', 'Ки́їв is the name on the map. In this line the ending changes.'],
    ['тут', 'Тут means “here”. It doesn’t name the city.'],
  ]),
  ask('The grinder drowns out the price. You ask politely to hear it again. Повторі́ть, ___.', 'please', [
    ['будь ла́ска', 'Повторі́ть, будь ла́ска means “Please say that again.”'],
    ['дя́кую', 'That would thank the person. The missing words mean “please”.'],
    ['добра́ніч', 'This farewell is for bedtime.'],
  ]),
  ask('You’ve heard the price this time. How do you thank the person warmly? Ду́же ___!', 'thanks', [
    ['дя́кую', 'Ду́же дя́кую! means “Thank you very much!”'],
    ['будь ла́ска', 'These two words made the request polite.'],
    ['ще', 'Ще means “still” in the phone call.'],
  ]),
];
const call = [
  ask('The line goes quiet. Which word in **Ти ще тут?** means “here”?', 'tut', [
    ['тут', 'Тут is “here”. On the phone, “Are you still there?” is the natural English question.'],
    ['ще', 'Ще means “still” here.'], ['ти', 'Ти is “you” to a friend.'],
  ]),
  ask('Mariia is still on the line. Which word confirms it?', 'tak', [
    ['Так.', 'Так means “yes”. Andrii now knows she can hear him.'], ['Де?', 'Де asks “where?”'], ['Хто?', 'Хто asks “who?”'],
  ]),
  ask('They’re both off to bed. What does Andrii say back?', 'dobranich', [
    ['Добра́ніч!', 'Both friends can wish each other a good night.'],
    ['Де телефо́н?', 'He’s already using the phone. This asks where it is.'],
    ['А хто це?', 'That asks who someone is. He knows he’s talking to Mariia.'],
  ]),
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
  ask('Which letter comes immediately before that initial?', 'telefon', [
    ['С', 'The three neighbours are С Т У.'], ['У', 'У comes immediately after Т.'], ['Р', 'There’s one letter between Р and Т.'],
  ]),
];

const listed = new Intl.ListFormat('en-GB');
function credits(voice: string) {
  return listed.format(Object.values(recordings).filter(r => r.voice === voice)
    .map(r => `[${r.en}](${encodeURI(r.source)})`));
}
const pages: Record<string, string> = {
  'ph-essential/': 'essential phrases', 'ph-language/': 'language', 'ph-food/': 'food',
  'ph-numbers/': 'numbers', 'ph-places/': 'places', 'ukrainian-national-symbols/': 'national symbols',
};
const annaCredits = listed.format(Object.entries(pages).map(([path, label]) => {
  const words = Object.values(recordings).filter(r => r.source === anna + path).map(r => r.uk);
  return `[${label}](${anna}${path}) (${words.join(', ')})`;
}));

export const lesson: Lesson = {
  number: 6,
  title: 'The whole alphabet',
  subtitle: 'Two photos for a magazine',
  description: 'Ask about a person and a thing, write the last three Ukrainian letters and put picture captions in alphabetical order.',
  sounds: {
    ...Object.fromEntries((Object.keys(recordings) as Key[]).map(key => [key, sound(key)])),
    What: sound('shcho', 'Що'), thisQuestion: sound('tse', 'це?'), This: sound('tse', 'Це'), And: sound('vowel-a', 'А'),
    Where: sound('de', 'Де'), Here: sound('tut', 'Тут'), You: sound('ty', 'Ти'),
    Yes: sound('tak', 'Так'), I: sound('ya', 'Я'),
  },
  cover: {
    scene: closeUp,
    lead: '{What} {thisQuestion} What’s this?',
    text: [
      'After signing up at the school, Mariia meets Andrii at the café. He has two photos for the school magazine. On his phone the first is just a patch of red.',
      'A finger on the screen brings a little more of the picture into view.',
    ],
  },
  parts: [
    {
      id: 'close-up', title: 'The red patch',
      blocks: [
        { p: 'The window says {kafe}, “café”. There’s {dzhem}, jam, on the table and {borshch}, beetroot soup, on the menu. Either could account for all that red.' },
        { p: '“{What} {thisQuestion}” Andrii asks, pointing at the red patch. Then a woman’s face comes into view. “{And} {khto} {thisQuestion}” And who’s this? Mariia laughs. She knows that face.' },
        { exercise: { kind: 'quiz', name: 'Two views', instruction: 'Say each question aloud. Choose Mariia’s reply, first about the dish and then about the woman.', questions: views } },
        { scene: counter },
        { p: 'It’s a lunch at the school last year. Mariia is the one serving the soup.' },
        { table: [
          ['{What} {thisQuestion}', 'What’s this?'], ['{This} {borshch}.', 'It’s borshch.'],
          ['{And} {khto} {thisQuestion}', 'And who’s this?'], ['{This} {ya}!', 'It’s me!'],
        ] },
        { p: 'Here {shcho} asks about the thing and {khto} about the person. The reply can start with {tse} either way.' },
      ],
    },
    {
      id: 'cards', title: 'Three more letters',
      blocks: [
        { scene: scene('borshch') },
        { p: 'In the question, **щ** comes first in {shcho}. In the answer the same letter comes last in {borshch}.' },
        { p: 'Andrii puts his {telefon}, his phone, on the table. The word for a photo is **фо́то**. Both words have **ф**, and so does the sign in the window, **КАФЕ**.' },
        { scene: scene('tailor') },
        { p: 'Something rolls out from under the phone. A {gudzyk}, a button, has come off Andrii’s coat. The tailor next door can sew it back on.' },
        { p: 'In print, **Г** and **Ґ** have separate places in the alphabet. The top of **Г** in {hotel} (“hotel”) is flat. The tip of **Ґ** in {gudzyk} turns up. Each has its own sound.' },
        { alphabet },
        { p: 'In italics the three pairs are *Щ щ*, *Ф ф* and *Ґ ґ*. The little tail of *щ* drops below the line. In *ф* the long stroke goes between two ovals. The raised tip is still there in *ґ*.' },
        { exercise: { kind: 'watch', name: 'The last three cards', instruction: 'Watch Anna Ohoiko’s three videos and repeat her examples aloud.', items: alphabet.map(({ upper, lower, video }) => ({
          letter: upper + ' ' + lower, video: 'https://www.youtube.com/watch?v=' + video,
        })) } },
        { heading: 'The soup, the button and the jam' },
        { p: 'A letter, {litera}, is something you write. A sound, {zvuk}, is something you hear. One letter can give two sounds. In the first two words below, **щ** gives **ш** followed straight away by **ч**.' },
        { p: 'The reverse happens in the next two words. In the word for “button”, the third and fourth letters give one sound together. In the word for “jam”, it’s the first two. The blue letters show exactly which part to listen for.' },
        { words: models },
        { exercise: { kind: 'sort', name: 'One sound or two?', instruction: 'Say each word. Sort it by the number of sounds in the blue part of the example above. Leave the rest of the word out of your count.', ...sort } },
        { heading: 'A name under the picture' },
        { p: 'The magazine needs the server’s first name. Next to {imia}, “first name”, Andrii writes {mariia}. On the line for the photographer he writes {andrii}.' },
        { p: 'The small mark between **м** and **я** in {imia} is an apostrophe. It keeps **м** hard. The **я** after it gives two sounds, **й** and **а**. The apostrophe has no sound of its own. The little stroke above **я** marks the stress.' },
        { exercise: { kind: 'fill-in', name: 'Three copies of the label', instruction: 'Restore one mark or letter in each copy of “first name”. The label has no stress mark.', items: label } },
      ],
    },
    {
      id: 'label', title: 'A caption by hand',
      blocks: [
        { p: 'Andrii has written the captions on the backs of the prints. In joined writing, **щ** and **ш** start alike. The loop under **щ** is easy to miss. In **ґ** the detail that matters is above the line.' },
        { byHand: ['ш', 'щ', 'ф', 'г', 'ґ'].map(letter => ({ letter, image: letterImage(letter) })) },
        { exercise: { kind: 'picture-to-letter', name: 'From handwriting to print', title: 'Which letter is it?', instruction: 'Choose the printed letter that matches each handwritten one.', items: handwriting } },
        { heading: 'Where the pen leaves the paper' },
        { scene: nameLabel },
        { p: 'In **ім’я** the pen comes off the paper after **м**. The apostrophe is a short mark above the line. The **я** starts afresh. On an ordinary label there’s no stress mark.' },
        { p: 'In **що**, **фото** and **ґудзик** the first letter leads into a rounded vowel. A red ring shows the join. The ring itself stays off the label.' },
        { guide: { letters: letterGuides('Щ', 'Ф', 'Ґ'), words: ['що', 'фото', 'ґудзик'] } },
        { exercise: { kind: 'handwriting', name: 'On the back of a print', guided: true, instruction: 'Trace each pair and the three words. Then copy the word for “photo” on a fresh line.',
          lines: ['Щ щ', 'Ф ф', 'Ґ ґ', 'що', 'ґудзик', 'фото'], copy: 'фото', sounds: [sound('shcho'), sound('gudzyk')] } },
      ],
    },
    {
      id: 'alphabet', title: 'All 33 in order',
      blocks: [
        { p: 'The magazine files each picture under the first letter of its caption. To find the button, Mariia needs the place of **Ґ** in the {alfavit}, the alphabet. It comes just after **Г**.' },
        { p: 'The [alphabet recording from PodorozhiUA](https://podorozhiua.com/1-0/1-3m/) is track S1-11. It gives the name of each letter in order, with time to repeat it.' },
        { letters: Array.from('АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ') },
        { p: 'There’s a place for the soft sign, **ь**, between **щ** and **ю**. The apostrophe is a mark, so it has no place of its own in the alphabet.' },
        { p: 'The editor has a puzzle for Mariia. Can she fit the whole alphabet into fifteen cards? Every letter turns up at least once in her set below. Sometimes it’s at the very end, like the soft sign in {hotel}.' },
        { list: cards('andrii', 'borshch', 'please', 'hotel', 'gudzyk', 'thanks', 'imia', 'yizha', 'kyievi', 'povtoryty', 'telefon', 'khto', 'tse', 'cholovik', 'shkola'), columns: 2 },
        { exercise: { kind: 'quiz', name: 'Missing neighbours', instruction: 'Listen to track S1-11 above. Find an example of each letter in the fifteen cards. Then choose the missing letter in each group of three. After each answer you’ll hear a word with that letter.', questions: gaps } },
        { heading: 'The picture index' },
        { scene: indexCards },
        { p: 'One picture shows a particular dish, {borshch}. The basket has a more general label, {yizha}, “food”. The two labels start with different letters, so the pictures go in different places.' },
        { exercise: { kind: 'order', name: 'Five loose pictures', instruction: 'Tap the captions in alphabetical order. Each starts with a different letter.', ...index } },
        { exercise: { kind: 'quiz', name: 'The other end of the word', instruction: 'Check the last letter of each caption before it goes to print.', questions: endings } },
      ],
    },
    {
      id: 'main-text', title: 'The two photos',
      blocks: [
        { p: 'The friends have the first photo in front of them. Andrii needs his phone for the second one.' },
        { table: [
          ['Andrii', '{What} {thisQuestion}', 'What’s this?'],
          ['Mariia', '{This} {borshch}.', 'It’s borshch.'],
          ['Andrii', '{And} {khto} {thisQuestion}', 'And who’s this?'],
          ['Mariia', '{This} {ya}!', 'It’s me!'],
          ['Andrii', '{Where} {telefon}?', 'Where’s the phone?'],
          ['Mariia', '{Here}.', 'Here.'],
        ] },
        { p: 'The phone is under the print. The second photo shows the café table. How many photos do they have now? {dva}, “two”. The portraits below show a {zhinka}, a woman, and a {cholovik}, a man.' },
        { scene: portraits },
        { exercise: { kind: 'fill-in', name: 'At the table', instruction: 'For pictures 1 to 4, choose the one-word question “Who?” or “What?” Say the full question with це, then give your own answer.', items: questions } },
        { heading: 'At the counter' },
        { p: 'Mariia adds a line about herself under her picture. {city} “I live in Kyiv.” The city on the map is {kyiv}. Her sentence ends with {kyievi}.' },
        { p: 'The grinder starts just as the cashier says the price. Mariia asks, “{repeat}” That’s “Please say it again.” This time she hears the price. “{warm}” Thank you very much!' },
        { exercise: { kind: 'quiz', name: 'The caption and the coffee', instruction: 'Finish each line. Then say it in full.', questions: polite } },
        { heading: 'A late call' },
        { scene: scene('sleeping-lions') },
        { p: 'That night the friends send the photos. They’re both ready for bed. After a long silence Andrii wonders if Mariia is still on the line.' },
        { table: [
          ['Andrii', '{You} {shche} {tut}?', 'Are you still there?'],
          ['Mariia', '{Yes}. {dobranich}', 'Yes. Good night!'],
          ['Andrii', '{dobranich}', 'Good night!'],
        ] },
        { p: 'Here {shche} means “still”. {dobranich} is a farewell before sleep.' },
        { exercise: { kind: 'quiz', name: 'The last call', instruction: 'Read the call with a partner or take both parts yourself. Then answer from memory.', questions: call } },
      ],
    },
    {
      id: 'words', title: 'Words and one more picture',
      blocks: [
        { heading: 'For your own captions and conversations' },
        { list: cards('shcho', 'borshch', 'imia', 'kafe', 'telefon', 'shche', 'dobranich'), columns: 2 },
        { p: '**фо́то** — photo. On the back of the second print Mariia has written **кафе́**. Tomorrow they’ll need to find it again from the {metro}, the metro.' },
        { heading: 'For reading' },
        { list: cards('gudzyk', 'alfavit', 'dzhem', 'litera', 'zvuk'), columns: 2 },
        { heading: 'Words you’ve met before' },
        { list: cards('khto', 'tse', 'zhinka', 'cholovik', 'yizha', 'dva', 'dvi', 'zhyty', 'povtoryty', 'please', 'thanks', 'warm'), columns: 2 },
        { p: 'For two photos the number is {dva}. For two letters it’s {dvi}, because {litera} is feminine. In the city line, **в** means “in”. Another form of the same word is {vowel-u}.' },
        { exercise: { kind: 'quiz', name: 'Extra practice with another close-up', instruction: 'Choose a caption for this detail, then find its place in the index.', questions: extra } },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and phrases from her pages on ${annaCredits}. Her [alphabet videos](${anna}ukrainian-alphabet/) show the three letters.`,
      `For the Shtooka Project, Nicolas Vion recorded Halia Raptova reading ${credits('halia')} and Zhenia Muzyka reading ${credits('zhenia')} ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `For Lingua Libre, Tohaomg recorded ${credits('tohaomg')} ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)) and Bicolino34 recorded ${credits('bicolino')} ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)).`,
      `A computer-made voice reads Mariia’s two lines “I live in Kyiv” and “Please say that again”. It uses HolosTTS (MIT) with a voice from [holos-voices-uk-cc0](${holos}), based on Mozilla Common Voice Ukrainian ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)).`,
      'The short recordings were trimmed and their volume adjusted. The [complete alphabet](https://podorozhiua.com/1-0/1-3m/) is by Alla Nedashkivska and Olena Sivachenko, PodorozhiUA ([CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/)).',
      'The illustrations and handwriting are by Learn Ukrainian ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The bowl and the sleeping lions follow [a bowl from Pistyn](https://honchar.org.ua/collections/detail/2276) and [a clay lion from Ichnia](https://honchar.org.ua/collections/detail/1065) in the Ivan Honchar Museum. The tailor’s shirt follows [an embroidered shirt](https://museum.kh.ua/kolektsiia/tk-5267/) in the Sumtsov Kharkiv Historical Museum.',
    ],
  },
};
