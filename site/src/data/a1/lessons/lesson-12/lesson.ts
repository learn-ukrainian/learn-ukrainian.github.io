import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { andriiByHand, andriiPhoto, cards as people, cover, kyivPhoto, ninaByHand, notes } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const holos = 'https://huggingface.co/datasets/Morkon/holos-voices-uk-cc0';
const bare = (uk: string) => uk.replaceAll('́', '');
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const shtooka = (voice: string) => (uk: string, en: string) => ({ uk, en, voice, source: `${commons}Uk-${bare(uk)}.ogg` });
const halia = shtooka('halia');
const zhenia = shtooka('zhenia');
const tohaomg = (uk: string, en: string) => ({ uk, en, voice: 'tohaomg', source: `${commons}LL-Q8798_(ukr)-Tohaomg-${bare(uk)}.wav` });
const line = (uk: string, en: string) => ({ uk, en, voice: 'female-mezzo-senior-warm', source: holos });

/** The key is the file name in site/public/audio/a1/lesson-12. */
const own = {
  nina: zhenia('Ні́на', 'Nina'),
  mova: halia('мо́ва', 'language'),
  'native-language': ohoiko('рі́дна мо́ва', 'native language', 'episode21/'),
  'native-ukrainian': ohoiko('Моя́ рі́дна мо́ва — украї́нська.', 'My native language is Ukrainian.', 'episode21/'),
  'i-am-ukrainian': ohoiko('Я украї́нка.', 'I’m Ukrainian.', 'episode4/'),
  // Two lines of the same speaker, one after the other.
  'olena-reply': ohoiko('Моя́ рі́дна мо́ва — украї́нська. Я украї́нка.', 'My native language is Ukrainian. I’m Ukrainian.', 'episode21/'),
  ukrainska: ohoiko('украї́нська', 'Ukrainian (the language)', 'episode21/'),
  ukrainka: ohoiko('украї́нка', 'Ukrainian (a woman)', 'episode4/'),
  ukrainets: tohaomg('украї́нець', 'Ukrainian (a man)'),
  'where-from': ohoiko('Зві́дки ти?', 'Where are you from?', 'episode4/'),
  vyvchaiu: ohoiko('Я вивча́ю украї́нську мо́ву.', 'I’m learning Ukrainian.', 'ph-language/'),
  which: ohoiko('Яки́й? Яка́? Яке́? Які́?', 'which, what', 'ph-essential/'),
  anhliiska: ohoiko('англі́йська', 'English (the language)', 'ph-education/'),
  zvidky: ohoiko('зві́дки', 'where from', 'ph-essential/'),
  mii: ohoiko('мій', 'my', 'ph-essential/'),
  misto: ohoiko('мі́сто', 'city', 'ph-places/'),
  druh: ohoiko('друг', 'friend', 'ph-education/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  moia: halia('моя́', 'my'),
  moie: halia('моє́', 'my'),
  moi: halia('мої́', 'my'),
  ridnyi: halia('рі́дний', 'native, one’s own'),
  ukrainskyi: halia('украї́нський', 'Ukrainian (of a thing)'),
  anhliiskyi: halia('англі́йський', 'English (of a thing)'),
  vyvchaty: halia('вивча́ти', 'to learn, to study'),
  trokhy: halia('тро́хи', 'a little'),
  pysaty: halia('писа́ти', 'to write'),
  dobre: halia('до́бре', 'good, well'),
  ne: halia('не', 'not'),
  natsionalnist: halia('націона́льність', 'nationality, ethnic background'),
  inozemets: halia('інозе́мець', 'foreigner (a man)'),
  inozemka: tohaomg('інозе́мка', 'foreigner (a woman)'),
  kraina: halia('краї́на', 'country'),
  nazyvatysia: halia('назива́тися', 'to be called'),
  kanada: tohaomg('Кана́да', 'Canada'),
  polshcha: tohaomg('По́льща', 'Poland'),
  nimechchyna: zhenia('Німе́ччина', 'Germany'),
  ameryka: tohaomg('Аме́рика', 'America'),
  anhliia: tohaomg('А́нглія', 'England'),
  frantsiia: tohaomg('Фра́нція', 'France'),
  'yaka-mova': line('Яка́ це мо́ва?', 'What language is this?'),
  'nina-reply': line('Англі́йська. Це моя́ рі́дна мо́ва. А це?', 'English. It’s my native language. And this?'),
  'very-good': line('Ду́же до́бре!', 'Very good!'),
  'from-canada': line('Я з Кана́ди.', 'I’m from Canada.'),
  'from-poland': line('Я з По́льщі.', 'I’m from Poland.'),
  'from-germany': line('Я з Німе́ччини.', 'I’m from Germany.'),
  'from-america': line('Я з Аме́рики.', 'I’m from America.'),
  'from-england': line('Я з А́нглії.', 'I’m from England.'),
  'from-france': line('Я з Фра́нції.', 'I’m from France.'),
  'from-ukraine': line('Я з Украї́ни.', 'I’m from Ukraine.'),
  'she-poland': line('Вона́ з По́льщі.', 'She’s from Poland.'),
  'city-name': line('Як назива́ється мі́сто?', 'What’s the city called?'),
  'which-city': line('Яке́ це мі́сто?', 'What city is this?'),
  'nina-caption': line('Я з Кана́ди. Моя́ рі́дна мо́ва — англі́йська.', 'I’m from Canada. My native language is English.'),
  'and-ukrainian': line('А украї́нська?', 'And Ukrainian?'),
  'two-labels': line('Украї́нська і англі́йська.', 'Ukrainian and English.'),
  'not-english': line('Ні, не англі́йська.', 'No, not English.'),
};
const again = {
  olena: first.olena, andrii: first.andrii, ukraina: first.ukraina, kyiv: first.kyiv, shkola: first.shkola,
  ya: first.ya, tak: first.tak, vona: first.vona,
};
export const recordings = { ...again, ...own };
type Key = keyof typeof recordings;
const url = (key: Key) => `/audio/a1/lesson-${key in again ? '01' : '12'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: recordings[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map((key) => ({ ...sound(key), en: recordings[key].en }));
const sounds = Object.fromEntries((Object.keys(recordings) as Key[]).map((key) => [key, sound(key)]));
const byText = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [recordings[key].uk, url(key)]));

type Choice = [text: string, why: string];
function ask(question: string, key: Key, right: Choice, ...others: Choice[]) {
  const choices = [right, ...others];
  return {
    question, sounds: [sound(key)],
    options: choices.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: choices.map(([, why]) => why),
  };
}

const countries: [Key, string, string][] = [
  ['kanada', 'з Кана́ди', 'After **з** the last letter of **Кана́да** changes from а to и.'],
  ['polshcha', 'з По́льщі', 'The last letter of **По́льща** changes from а to і.'],
  ['nimechchyna', 'з Німе́ччини', '**Німе́ччина** is Germany. The last letter changes from а to и.'],
  ['ameryka', 'з Аме́рики', '**Аме́рика** ends the same way as **Кана́да**, and it changes the same way too.'],
  ['anhliia', 'з А́нглії', 'The я at the end of **А́нглія** (England) turns into ї.'],
  ['frantsiia', 'з Фра́нції', 'Like England, France swaps its final я for ї.'],
];
const answers = countries.map(([key, right, why]) => ({ left: recordings[key].uk, right, why }));

const groups = {
  'a place': [
    { text: recordings.ukraina.uk, why: 'This is the country, Ukraine. It starts with a capital.' },
    { text: recordings.kanada.uk, why: 'Canada is a country.' },
  ],
  'a person': [
    { text: recordings.ukrainets.uk, why: 'It means a Ukrainian man.' },
    { text: recordings.ukrainka.uk, why: 'Olena used this word for herself.' },
  ],
  'a language': [
    { text: recordings.ukrainska.uk, why: 'It goes with **мо́ва**, so it’s the language.' },
    { text: recordings.anhliiska.uk, why: 'This is the language Nina grew up with.' },
  ],
};

const capitals = [
  ask('The label on a Ukrainian book', 'ukrainska',
    ['Це украї́нська мо́ва.', 'A language has a small letter in the middle of a sentence.'],
    ['Це Украї́нська мо́ва.', 'The capital comes from English. Here the word for the language needs a small **у**.']),
  ask('Under a photo of a friend', 'ukrainets',
    ['Мій друг — украї́нець.', 'The word tells us who he is. It isn’t his name, so it has a small letter.'],
    ['Мій друг — Украї́нець.', 'Only his name would have a capital here.']),
  ask('Under a photo of a woman', 'ukrainka',
    ['Вона́ украї́нка.', '**Вона́** opens the sentence and has the capital. The word after it is small.'],
    ['Вона́ Украї́нка.', 'One capital is enough. It belongs to the first word.']),
  ask('On the back of a postcard', 'ukraina',
    ['Я з Украї́ни.', 'The name of a country has a capital wherever it stands.'],
    ['Я з украї́ни.', 'This is the country itself, so **У** has to be a capital.']),
];

const question = [
  ask('Olena points to the note and asks “What language is this?” Which form does she use?', 'which',
    ['яка́', '**Яка́** goes with **мо́ва**, just as **моя́** does.'],
    ['яки́й', '**Яки́й** goes with words like **друг**.'],
    ['яке́', '**Яке́** goes with **мі́сто**.'],
    ['які́', '**Які́** is for more than one, as with **дру́зі**.']),
  ask('What does Olena want to find out?', 'yaka-mova',
    ['what language the note is in', 'She already knows whose note it is. She’s asking about the language.'],
    ['where Nina is from', 'That question would start with **зві́дки**.'],
    ['what the city is called', 'That question would have **мі́сто** in it.']),
];

function gap(sentence: string, key: Key, ...choices: [right: Choice, ...others: Choice[]]): FillInQuestionProps {
  return {
    sentence, mode: 'form-choice', sound: sound(key),
    answer: choices[0][0], options: choices.map(([text]) => text), optionWhy: choices.map(([, why]) => why),
  };
}
const captions = [
  gap('Я з Кана́ди. Моя́ рі́дна мо́ва — ___.', 'nina-caption',
    ['англі́йська', 'Nina’s own note on card 1 is in English.'],
    ['украї́нська', 'Nina is learning Ukrainian. She grew up with the language of her note.'],
    ['украї́нка', 'That word is for a person. The line is about a language.']),
  gap('Моя́ рі́дна мо́ва — ___.', 'native-ukrainian',
    ['украї́нська', 'Olena wrote her note on card 2 in Ukrainian.'],
    ['англі́йська', 'The note on card 2 isn’t in English.'],
    ['Украї́на', 'That’s the country. The caption needs the language.']),
  gap('Я ___.', 'i-am-ukrainian',
    ['украї́нка', 'This is Olena’s word for herself.'],
    ['украї́нець', 'Andrii would say this about himself.'],
    ['украї́нська', 'That’s the language Olena speaks.']),
  gap('Я вивча́ю ___ мо́ву.', 'vyvchaiu',
    ['украї́нську', 'Both words end in у here: **украї́нську мо́ву**.'],
    ['украї́нка', 'That would be a woman. Nina is learning a language.'],
    ['Украї́на', 'That would be the country on the map.']),
];

const letters = [
  { scrambled: 'в а м о', answer: recordings.mova.uk, hint: 'Ukrainian is one, and so is English.', explanation: '**Мо́ва** has two syllables. The first one is stressed.', sound: sound('mova') },
  { scrambled: 'о л ш а к', answer: recordings.shkola.uk, hint: 'The map hangs here.', explanation: '**Шко́ла** has two syllables, with the stress on о.', sound: sound('shkola') },
  { scrambled: 'х и т о р', answer: recordings.trokhy.uk, hint: 'Nina’s modest answer about her Ukrainian', explanation: '**Тро́хи** ends in и.', sound: sound('trokhy') },
];

const labels = [
  { left: recordings.natsionalnist.uk, right: 'nationality', why: 'It sounds a little like the English word, and it’s the longest of the three.' },
  { left: recordings.inozemets.uk, right: 'a man from abroad', why: 'It ends like **украї́нець**, so it’s a man.' },
  { left: recordings.inozemka.uk, right: 'a woman from abroad', why: 'It ends like **украї́нка**, so it’s a woman.' },
];

const talk = (['olena-reply', 'yaka-mova', 'vyvchaiu', 'nina-reply'] as const).map((key) => recordings[key].uk);

export const exercises = { answers, groups, capitals, question, captions, letters, labels, talk };

const listed = new Intl.ListFormat('en-GB');
const all = Object.values(recordings);
const reads = (voice: string) => listed.format(all.filter((r) => r.voice === voice).map((r) => `[${r.uk}](${encodeURI(r.source)})`));
const pages = [
  ['ph-essential/', 'essential words'], ['ph-places/', 'places'], ['ph-education/', 'education'], ['ph-language/', 'language'],
  ['episode4/', 'podcast episode 4'], ['episode21/', 'podcast episode 21'],
];
const fromAnna = listed.format(pages.map(([page, name]) =>
  `[${name}](${anna}${page}) (${all.filter((r) => r.source === anna + page).map((r) => r.uk.replace(/[.]$/, '')).join(', ')})`));

export const lesson: Lesson = {
  number: 12,
  title: 'My language',
  subtitle: 'A caption for your photo',
  description: 'Say what your native language is, ask about someone else’s and add that you’re learning Ukrainian.',
  sounds,
  cover: {
    scene: cover,
    lead: 'A pin on a map shows where someone is from. It can’t show what language they grew up with.',
    text: [
      '{nina} has two pins on the school map, one in Canada and one in Kyiv. Now she and {olena} are writing the captions that go under the photos. One line is still blank on every strip of paper: the language.',
      'The two of them have each pinned up a short note to start with. There’s room for your caption too. It’s only two lines long, and you’ll need a pen and some paper.',
    ],
  },
  parts: [
    {
      id: 'pins', title: 'Six pins',
      blocks: [
        { p: 'Yesterday’s question was {where-from} (“Where are you from?”). Six people answered it, but their cards have fallen off the wall. Each answer has to go back to its country.' },
        { exercise: { kind: 'match', name: 'Back on the map', instruction: 'Tap a country to hear it, then tap the answer that belongs to it. Say the whole answer aloud, starting with Я.', pairs: answers, sounds: byText(...countries.map(([key]) => key)) } },
        { p: 'Here are the six answers in full. The short word **з** means “from”.' },
        { list: cards('from-canada', 'from-poland', 'from-germany', 'from-america', 'from-england', 'from-france') },
        { p: 'Olena’s own answer is {from-ukraine} “I’m from Ukraine.”' },
        { p: 'She pins up the photo of a woman from Warsaw. {she-poland} “She’s from Poland.”' },
        { p: 'Nina’s second photo shows golden domes above a river. The label gives the {kraina} (“country”), but the city is missing.' },
        { pictures: [{ ...kyivPhoto, caption: '**Украї́на** — Ukraine' }] },
        { table: [['Olena', '{city-name}', 'What’s the city called?'], ['Nina', '{kyiv}', 'Kyiv.']] },
      ],
    },
    {
      id: 'main-text', title: 'Two notes',
      blocks: [
        { scene: notes },
        { p: 'Nina and Olena have each written a greeting in the language they grew up with. To fill in the first blank strip, Olena points to Nina’s note and asks.' },
        { table: [
          ['Olena', '{yaka-mova}', 'What language is this?'],
          ['Nina', '{nina-reply}', 'English. It’s my native language. And this?'],
          ['Olena', '{olena-reply}', 'My native language is Ukrainian. I’m Ukrainian.'],
          ['Nina', '{vyvchaiu}', 'I’m learning Ukrainian.'],
          ['Olena', '{very-good}', 'Very good!'],
        ] },
        { p: 'The word {mova} means “language”, and {native-language} is “native language”, the one you grew up with.' },
      ],
    },
    {
      id: 'people', title: 'Country, person, language',
      blocks: [
        { p: 'In English, *Ukrainian* can be a man, a woman or a language. Ukrainian has a different word for each.' },
        { table: [
          ['{ukraina}', 'Ukraine, the country'],
          ['{ukrainets}', 'a Ukrainian man'],
          ['{ukrainka}', 'a Ukrainian woman'],
          ['{ukrainska}', 'Ukrainian, the language'],
        ] },
        { p: 'Olena says {i-am-ukrainian} about herself. There’s nothing between the two words, because Ukrainian doesn’t need *am* or *a* here.' },
        { p: 'The full name of the language is **украї́нська мо́ва**. When it’s clear that you’re talking about languages, **украї́нська** is enough. The same goes for {anhliiska}, “English”.' },
        { exercise: { kind: 'sort', name: 'Where does it go?', instruction: 'Tap a word to hear it, then put it under the right heading.', groups, sounds: byText('ukraina', 'kanada', 'ukrainets', 'ukrainka', 'ukrainska', 'anhliiska') } },
        { heading: 'Small letters for people and languages' },
        { p: 'In Ukrainian the country has a capital letter, but people and languages don’t. Inside a sentence it’s **Украї́на**, but **украї́нець**, **украї́нка** and **украї́нська**.' },
        { p: 'The first word of a sentence still has its capital. That’s why Nina’s reply begins with **Англі́йська**.' },
        { exercise: { kind: 'quiz', name: 'Two versions', instruction: 'Each caption was written twice. Read both versions and choose the one with the right capitals.', questions: capitals } },
      ],
    },
    {
      id: 'which', title: 'Which one?',
      blocks: [
        { p: 'Olena’s question began with a word for “which” or “what”. It has four forms.' },
        { row: [sound('which')] },
        { p: 'The form depends on the word it goes with, and you already know that pattern from “my”.' },
        { table: [
          ['**яки́й**', '{mii} {druh}', 'my friend'],
          ['**яка́**', '{moia} {mova}', 'my language'],
          ['**яке́**', '{moie} {misto}', 'my city'],
          ['**які́**', '{moi} {druzi}', 'my friends'],
        ], head: ['which', 'my', ''] },
        { p: 'A visitor stops at the photo with the golden domes. The word for “city” goes with **моє́**, so the question is {which-city} “What city is this?”' },
        { exercise: { kind: 'quiz', name: 'Olena’s question', instruction: 'Go back in your mind to the two notes. Say Olena’s question aloud before you answer.', questions: question } },
      ],
    },
    {
      id: 'caption', title: 'Andrii’s caption',
      blocks: [
        { p: '{andrii} is teaching today, but he has left his photo and the words to go with it.' },
        { pictures: [andriiPhoto] },
        { table: [
          ['Andrii', '**Я украї́нець.**', 'I’m Ukrainian.'],
          ['Andrii', '**Моя́ рі́дна мо́ва — украї́нська.**', 'My native language is Ukrainian.'],
        ] },
        { p: 'The dash stands where English has “is”. Nina reads the caption and turns to Olena.' },
        { table: [
          ['Nina', '**Ти украї́нка?**', 'Are you Ukrainian?'],
          ['Olena', '**Так, я украї́нка.**', 'Yes, I’m Ukrainian.'],
        ] },
        { p: 'Two people from the same country can have different native languages. So nobody fills in that line for anyone else.' },
        { heading: 'Learning Ukrainian' },
        { p: 'Nina wants one more line in her caption. The word {vyvchaty} means “to learn” or “to study”, and {vyvchaiu} is “I’m learning Ukrainian.”' },
        { p: 'Both **украї́нську** and **мо́ву** end in **у** in this sentence. For now it’s easiest to know it as one whole line.' },
        { p: 'A visitor has heard Nina speaking English and is curious.' },
        { table: [['Visitor', '{and-ukrainian}', 'And Ukrainian?'], ['Nina', '{trokhy}', 'A little.']] },
        { heading: 'Two lines by hand' },
        { p: 'The map hangs in a school, {shkola}, so everyone has agreed to write by hand. The word for “to write” is {pysaty}. This is Andrii’s caption in his own writing.' },
        { scene: andriiByHand },
        { p: 'In italics the same lines are *Я українець. Моя рідна мова — українська.* In Andrii’s handwriting the tails of **р**, **д** and **у** go below the line, and **ї** keeps both its dots.' },
        { scene: people },
        { exercise: { kind: 'fill-in', name: 'What’s on the card?', instruction: 'On paper, write two lines by hand: where you’re from and what your native language is. If your country or language isn’t in this lesson, be Olena or Andrii for a moment and write their two lines. Then look at the four cards. Sentence 1 goes with card 1, and so on. Choose the word that each person needs.', items: captions } },
      ],
    },
    {
      id: 'words', title: 'Words from the map',
      blocks: [
        { scene: scene('reader-and-cat') },
        { heading: 'Words to use' },
        { list: cards('mova', 'ridnyi', 'ukrainskyi', 'anhliiskyi', 'ukrainets', 'ukrainka', 'vyvchaty', 'trokhy') },
        { p: 'A dictionary gives **рі́дний**, **украї́нський** and **англі́йський**. Beside **мо́ва** they become **рі́дна**, **украї́нська** and **англі́йська**.' },
        { heading: 'Words to recognise' },
        { list: cards('natsionalnist', 'inozemets', 'inozemka') },
        { p: 'You may see **націона́льність** on a form. It usually asks about ethnic background, which can be different from the country in your passport. Nina is from Canada, so in Kyiv she’s an **інозе́мка**.' },
        { heading: 'Words you’ve met before' },
        { list: cards('kraina', 'zvidky', 'nazyvatysia', 'pysaty', 'vona', 'mii', 'dobre', 'tak', 'ne') },
        { exercise: { kind: 'anagram', name: 'Loose letters', instruction: 'The letters have come off three of the labels. Listen to the word, then tap the letters in the right order.', items: letters } },
        { exercise: { kind: 'match', name: 'On a form', instruction: 'Tap a word to hear it, then tap its English meaning.', pairs: labels, sounds: byText('natsionalnist', 'inozemets', 'inozemka') } },
      ],
    },
    {
      id: 'finished-map', title: 'The finished map',
      blocks: [
        { p: 'Two strips are left on the table. Olena reads them out: {two-labels} The word **і** means “and”.' },
        { p: 'Nina picks up the English one and holds it under Olena’s photo with a perfectly straight face.' },
        { table: [['Olena', '{not-english}', 'No, not English.']] },
        { exercise: { kind: 'order', name: 'From start to finish', instruction: 'Four lines of the conversation about the notes are out of order. Think back to who pointed at which note. Tap the lines in the right order, then say both parts aloud.', items: talk, correct_order: [1, 3, 0, 2], explanation: 'Nina’s reply ends with a question of her own, so Olena’s answer comes next. Nina’s line about learning follows it.', sounds: byText('olena-reply', 'yaka-mova', 'vyvchaiu', 'nina-reply') } },
        { p: 'One strip of paper is still blank. Nina takes the pen and writes slowly, without a single mistake.' },
        { scene: ninaByHand },
        { p: 'She pins it under her photo. Olena points at it and asks {yaka-mova} again. This time Nina has a new answer: {ukrainska}!' },
        { p: 'Nina would love a photo of the finished map. Olena can send her one, but she needs a phone number first.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and lines from ${fromAnna}. Olena’s longer reply joins two of these lines.`,
      `Halia Raptova reads ${reads('halia')}. Zhenia Muzyka reads ${reads('zhenia')}. Nicolas Vion recorded both speakers for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg reads ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). All the recordings were trimmed and adjusted for volume.`,
      `A computer-made voice reads the other whole lines. We used HolosTTS (MIT) with a voice from [holos-voices-uk-cc0](${holos}), made from Mozilla Common Voice Ukrainian ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)).`,
      'Learn Ukrainian drew the illustrations and the handwriting. The reader’s shirt is based on [an embroidered shirt](https://honchar.org.ua/collections/detail/3275) from Berezna in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
