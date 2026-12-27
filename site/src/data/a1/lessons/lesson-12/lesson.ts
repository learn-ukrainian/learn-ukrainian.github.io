import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { andriiByHand, andriiPhoto, cards as people, cover, kyivPhoto, ninaByHand, notes } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (uk: string) => uk.replaceAll('́', '');
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const shtooka = (voice: string) => (uk: string, en: string) => ({ uk, en, voice, source: `${commons}Uk-${bare(uk)}.ogg` });
const halia = shtooka('halia');
const zhenia = shtooka('zhenia');
const tohaomg = (uk: string, en: string) => ({ uk, en, voice: 'tohaomg', source: `${commons}LL-Q8798_(ukr)-Tohaomg-${bare(uk)}.wav` });
const line = (name: string, uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });

/** The key is the file name in site/public/audio/a1/lesson-12. */
const own = {
  nina: zhenia('Ні́на', 'Nina'),
  mova: halia('мо́ва', 'language'),
  'native-language': ohoiko('рі́дна мо́ва', 'native language', 'episode21/'),
  'native-ukrainian': ohoiko('Моя́ рі́дна мо́ва — украї́нська.', 'My native language is Ukrainian.', 'episode21/'),
  'i-am-ukrainian': ohoiko('Я украї́нка.', 'I’m Ukrainian.', 'episode4/'),
  'olena-reply': line('Leda', 'Моя́ рі́дна мо́ва — украї́нська. Я украї́нка.', 'My native language is Ukrainian. I’m Ukrainian.'),
  ukrainska: ohoiko('украї́нська', 'Ukrainian (the language)', 'episode21/'),
  ukrainka: ohoiko('украї́нка', 'Ukrainian (a woman)', 'episode4/'),
  ukrainets: tohaomg('украї́нець', 'Ukrainian (a man)'),
  'where-from': ohoiko('Зві́дки ти?', 'Where are you from?', 'episode4/'),
  vyvchaiu: ohoiko('Я вивча́ю украї́нську мо́ву.', 'I’m learning Ukrainian.', 'ph-language/'),
  which: ohoiko('Яки́й? Яка́? Яке́? Які́?', 'what, which', 'ph-essential/'),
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
  ukrainskyi: halia('украї́нський', 'Ukrainian (adjective)'),
  anhliiskyi: halia('англі́йський', 'English (adjective)'),
  vyvchaty: halia('вивча́ти', 'to learn, to study'),
  trokhy: halia('тро́хи', 'a little'),
  pysaty: halia('писа́ти', 'to write'),
  dobre: halia('до́бре', 'well, good'),
  ne: halia('не', 'not'),
  natsionalnist: halia('націона́льність', 'nationality, ethnic background'),
  inozemets: halia('інозе́мець', 'foreigner (a man)'),
  inozemka: tohaomg('інозе́мка', 'foreigner (a woman)'),
  kraina: halia('краї́на', 'country'),
  nazyvatysia: halia('назива́тися', 'to be called'),
  kanada: tohaomg('Кана́да', 'Canada'),
  polshcha: tohaomg('По́льща', 'Poland'),
  ameryka: tohaomg('Аме́рика', 'America'),
  anhliia: tohaomg('А́нглія', 'England'),
  frantsiia: tohaomg('Фра́нція', 'France'),
  'yaka-mova': line('Leda', 'Яка́ це мо́ва?', 'What language is this?'),
  'nina-reply': line('Zephyr', 'Англі́йська. Це моя́ рі́дна мо́ва. А це?', 'English. It’s my native language. And this?'),
  'very-good': line('Leda', 'Ду́же до́бре!', 'Very good!'),
  'from-canada': ohoiko('Я з Кана́ди.', 'I’m from Canada.', 'episode4/'),
  'from-poland': line('Leda', 'Я з По́льщі.', 'I’m from Poland.'),
  'from-america': line('Leda', 'Я з Аме́рики.', 'I’m from America.'),
  'from-england': ohoiko('Я з А́нглії.', 'I’m from England.', 'episode4/'),
  'from-france': line('Leda', 'Я з Фра́нції.', 'I’m from France.'),
  'from-ukraine': ohoiko('Я з Украї́ни.', 'I’m from Ukraine.', 'episode4/'),
  'she-poland': line('Leda', 'Вона́ з По́льщі.', 'She’s from Poland.'),
  'city-name': line('Leda', 'Як назива́ється мі́сто?', 'What’s the city called?'),
  'which-city': line('Puck', 'Яке́ це мі́сто?', 'What city is this?'),
  'nina-caption': line('Zephyr', 'Я з Кана́ди. Моя́ рі́дна мо́ва — англі́йська.', 'I’m from Canada. My native language is English.'),
  'and-ukrainian': line('Puck', 'А украї́нська?', 'And Ukrainian?'),
  'two-labels': line('Leda', 'Украї́нська і англі́йська.', 'Ukrainian and English.'),
  'not-english': line('Leda', 'Ні, не англі́йська.', 'No, not English.'),
  'label-language': line('Leda', 'Це украї́нська мо́ва.', 'This is the Ukrainian language.'),
  'friend-ukrainian': line('Leda', 'Мій друг — украї́нець.', 'My friend is Ukrainian.'),
  'she-ukrainian': line('Leda', 'Вона́ украї́нка.', 'She’s Ukrainian.'),
  'andrii-ukrainian': line('Puck', 'Я украї́нець.', 'I’m Ukrainian.'),
  'andrii-native': line('Puck', 'Моя́ рі́дна мо́ва — украї́нська.', 'My native language is Ukrainian.'),
  'are-you-ukrainian': line('Zephyr', 'Ти украї́нка?', 'Are you Ukrainian?'),
  'yes-ukrainian': line('Leda', 'Так, я украї́нка.', 'Yes, I’m Ukrainian.'),
  'kyiv-zephyr': line('Zephyr', 'Ки́їв.', 'Kyiv.'),
  'vyvchaiu-zephyr': line('Zephyr', 'Я вивча́ю украї́нську мо́ву.', 'I’m learning Ukrainian.'),
  'trokhy-zephyr': line('Zephyr', 'Тро́хи.', 'A little.'),
  'ukrainska-zephyr': line('Zephyr', 'Украї́нська!', 'Ukrainian!'),
};
const again = {
  olena: first.olena, andrii: first.andrii, ukraina: first.ukraina, shkola: first.shkola,
  tak: first.tak, vona: first.vona,
};
export const recordings = { ...again, ...own };
type Key = keyof typeof recordings;
const url = (key: Key) => `/audio/a1/lesson-${key in again ? '01' : '12'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: recordings[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map((key) => ({ ...sound(key), en: recordings[key].en }));
const sounds = {
  ...Object.fromEntries((Object.keys(recordings) as Key[]).map((key) => [key, sound(key)])),
  // The line inside an English sentence, without its full stop.
  'native-inside': { ...sound('native-ukrainian'), text: 'Моя́ рі́дна мо́ва — украї́нська' },
};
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
  ['ukraina', 'з Украї́ни', 'The last letter of **Украї́на** changes from а to и.'],
  ['ameryka', 'з Аме́рики', 'Like **Кана́да**, **Аме́рика** changes its last letter from а to и.'],
  ['anhliia', 'з А́нглії', 'The я at the end of **А́нглія** (England) turns into ї.'],
  ['frantsiia', 'з Фра́нції', 'Like **А́нглія**, **Фра́нція** (France) ends in ї after **з**.'],
];
// After a right pair the whole line plays: “з Кана́ди” is heard as “Я з Кана́ди.”
const whole = Object.fromEntries((['from-canada', 'from-poland', 'from-ukraine', 'from-america', 'from-england', 'from-france'] as Key[]).map((key) => [recordings[key].uk.slice(2, -1), url(key)]));
const answers = countries.map(([key, right, why]) => ({ left: recordings[key].uk, right, why }));

const groups = {
  'a place': [
    { text: recordings.ukraina.uk, why: 'This is the country, Ukraine. It starts with a capital.' },
    { text: recordings.kanada.uk, why: 'Canada is a country.' },
  ],
  'a person': [
    { text: recordings.ukrainets.uk, why: 'It means a Ukrainian man.' },
    { text: recordings.ukrainka.uk, why: 'It means a Ukrainian woman.' },
  ],
  'a language': [
    { text: recordings.ukrainska.uk, why: 'It’s short for **украї́нська мо́ва**, the Ukrainian language.' },
    { text: recordings.anhliiska.uk, why: 'This is the language Nina grew up with.' },
  ],
};

const capitals = [
  ask('The label on a Ukrainian book', 'label-language',
    ['Це украї́нська мо́ва.', 'A language has a small letter in the middle of a sentence.'],
    ['Це Украї́нська мо́ва.', 'In the middle of a sentence the word for the language needs a small **у**.']),
  ask('Under a photo of a friend', 'friend-ukrainian',
    ['Мій друг — украї́нець.', 'The word tells us who he is. It isn’t his name, so it has a small letter.'],
    ['Мій друг — Украї́нець.', 'This word says that he’s Ukrainian. In Ukrainian it has a small **у** here.']),
  ask('Under a photo of a woman', 'she-ukrainian',
    ['Вона́ украї́нка.', 'The word for a Ukrainian woman has a small letter inside a sentence.'],
    ['Вона́ Украї́нка.', '**Украї́нка** isn’t her name. It says that she’s Ukrainian, so it needs a small **у** here.']),
  ask('On the back of a postcard', 'from-ukraine',
    ['Я з Украї́ни.', 'The name of a country has a capital wherever it stands.'],
    ['Я з украї́ни.', 'This is the country itself, so **У** has to be a capital.']),
];

const question = [
  ask('Olena points to Nina’s note. Which word begins her question? ___ це мо́ва?', 'yaka-mova',
    ['Яка́', '**Яка́** goes with **мо́ва**, just as **моя́** does.'],
    ['Яки́й', '**Яки́й** goes with words like **друг**.'],
    ['Яке́', '**Яке́** goes with **мі́сто**.'],
    ['Які́', '**Які́** is for more than one, as with **дру́зі**.']),
  ask('What does she want to find out with that question?', 'yaka-mova',
    ['what language the note is in', 'She already knows whose note it is. She’s asking about the language.'],
    ['where Nina is from', 'That question would use **зві́дки**.'],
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
    ['англі́йська', 'Nina said so beside the two notes. English is her native language.'],
    ['украї́нська', 'That’s Olena’s native language. Card 1 shows Nina.'],
    ['украї́нка', 'That word is for a person. The line is about a language.']),
  gap('Моя́ рі́дна мо́ва — ___.', 'native-ukrainian',
    ['украї́нська', 'Olena named Ukrainian when Nina asked about her note.'],
    ['англі́йська', 'That’s Nina’s native language. Card 2 shows Olena.'],
    ['Украї́на', 'That’s the country. The caption needs the language.']),
  gap('Я ___.', 'i-am-ukrainian',
    ['украї́нка', 'This is Olena’s word for herself.'],
    ['украї́нець', 'That’s a Ukrainian man. Card 3 shows Olena.'],
    ['украї́нська', 'That’s the language Olena speaks.']),
  gap('Я вивча́ю ___ мо́ву.', 'vyvchaiu',
    ['украї́нську', 'Both words end in у here: **украї́нську мо́ву**.'],
    ['украї́нка', 'That would be a woman. Nina is learning a language.'],
    ['Украї́на', 'That would be the country on the map.']),
];

const letters = [
  { scrambled: 'в а м о', answer: recordings.mova.uk, hint: 'Ukrainian is one, and so is English.', explanation: '**Мо́ва** has two syllables. The first one is stressed.', sound: sound('mova') },
  { scrambled: 'о л ш а к', answer: recordings.shkola.uk, hint: 'The map hangs here.', explanation: '**Шко́ла** has two syllables, with the stress on о.', sound: sound('shkola') },
  { scrambled: 'х и т о р', answer: recordings.trokhy.uk, hint: 'How much Ukrainian does Nina know?', explanation: '**Тро́хи** ends in и.', sound: sound('trokhy') },
];

const labels = [
  { left: recordings.natsionalnist.uk, right: 'ethnic background', why: 'The word starts a little like “nation”.' },
  { left: recordings.inozemets.uk, right: 'a man from another country', why: 'It ends like **украї́нець**, so it’s a man.' },
  { left: recordings.inozemka.uk, right: 'a woman from another country', why: 'It ends like **украї́нка**, so it’s a woman.' },
];

const talk = (['olena-reply', 'yaka-mova', 'vyvchaiu-zephyr', 'nina-reply'] as const).map((key) => recordings[key].uk);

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
  description: 'Say which language you grew up with, ask what language a note is in and add that you’re learning Ukrainian.',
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
        { p: 'You already know the question {where-from} (“Where are you from?”). Six people have answered it, but their cards have fallen off the wall. Each answer has to go back to its country.' },
        { exercise: { kind: 'match', name: 'Back on the map', instruction: 'Tap a country to hear it, then tap the answer that goes with it. Say the whole answer aloud, starting with Я.', pairs: answers, whole, sounds: byText(...countries.map(([key]) => key)) } },
        { p: 'Here are the six answers in full. The short word **з** means “from”.' },
        { list: cards('from-canada', 'from-poland', 'from-ukraine', 'from-america', 'from-england', 'from-france') },
        { p: 'The third answer is Olena’s own.' },
        { p: 'She pins up the photo of a woman from Warsaw. {she-poland} “She’s from Poland.”' },
        { p: 'Nina’s second photo shows golden domes above a river. The label gives the {kraina} (“country”), but the city is missing.' },
        { pictures: [{ ...kyivPhoto, caption: '**Украї́на** — Ukraine' }] },
        { table: [['Olena', '{city-name}', 'What’s the city called?'], ['Nina', '{kyiv-zephyr}', 'Kyiv.']] },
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
          ['Nina', '{vyvchaiu-zephyr}', 'I’m learning Ukrainian.'],
          ['Olena', '{very-good}', 'Very good!'],
        ] },
        { p: 'The word {mova} means “language”, and {native-language} is “native language”, the one you grew up with. Some people have more than one.' },
      ],
    },
    {
      id: 'people', title: 'Country, person, language',
      blocks: [
        { p: 'In English, *Ukrainian* can mean a man, a woman or the language. In Ukrainian there’s a different word for each.' },
        { table: [
          ['{ukraina}', 'Ukraine, the country'],
          ['{ukrainets}', 'a Ukrainian man'],
          ['{ukrainka}', 'a Ukrainian woman'],
          ['{ukrainska}', 'Ukrainian, the language'],
        ] },
        { p: 'Olena says {i-am-ukrainian} about herself. Ukrainian doesn’t need a word for *am* or *a* here.' },
        { p: 'In {native-inside} there’s a dash where English has “is”. After **я**, **вона́** and **це** there’s usually none.' },
        { p: 'The full name of the language is **украї́нська мо́ва**. When it’s clear that you’re talking about languages, **украї́нська** is enough. The same goes for {anhliiska}, “English”.' },
        { exercise: { kind: 'sort', name: 'Where does it go?', instruction: 'Tap a word to hear it, then tap the group it belongs to.', groups, sounds: byText('ukraina', 'kanada', 'ukrainets', 'ukrainka', 'ukrainska', 'anhliiska') } },
        { heading: 'Capital or small letter?' },
        { p: 'The name of a country has a capital letter. The words for a Ukrainian man or woman and for the language don’t. Inside a sentence it’s **Украї́на**, but **украї́нець**, **украї́нка** and **украї́нська**.' },
        { p: 'The first word of a sentence still has its capital. That’s why Nina’s reply begins with **Англі́йська**.' },
        { exercise: { kind: 'quiz', name: 'Two versions', instruction: 'Each caption was written twice. Read both versions and choose the one with the right capitals.', questions: capitals } },
      ],
    },
    {
      id: 'which', title: 'What language? What city?',
      blocks: [
        { p: 'Olena’s question began with a word for “what” or “which”. It has four forms.' },
        { row: [sound('which')] },
        { p: 'The form depends on the word beside it. It’s the same with “my”, as you saw on the photo cards.' },
        { table: [
          ['**яки́й**', '{mii} {druh}', 'my friend'],
          ['**яка́**', '{moia} {mova}', 'my language'],
          ['**яке́**', '{moie} {misto}', 'my city'],
          ['**які́**', '{moi} {druzi}', 'my friends'],
        ], head: ['what, which', 'my', ''] },
        { p: 'A visitor stops at the photo with the golden domes. The word for “city” goes with **моє́**, so the question is {which-city} “What city is this?”' },
        { exercise: { kind: 'quiz', name: 'Olena’s question', instruction: 'Think back to the two notes and say Olena’s question aloud. Then answer.', questions: question } },
      ],
    },
    {
      id: 'caption', title: 'Andrii’s caption',
      blocks: [
        { p: '{andrii} is teaching today, but he has left his photo and the words to go with it.' },
        { pictures: [andriiPhoto] },
        { table: [
          ['Andrii', '{andrii-ukrainian}', 'I’m Ukrainian.'],
          ['Andrii', '{andrii-native}', 'My native language is Ukrainian.'],
        ] },
        { p: 'Before Nina writes the strip for Olena’s photo, she checks one thing.' },
        { table: [
          ['Nina', '{are-you-ukrainian}', 'Are you Ukrainian?'],
          ['Olena', '{yes-ukrainian}', 'Yes, I’m Ukrainian.'],
        ] },
        { p: 'Two people from the same country can have different native languages. So nobody fills in that line for anyone else.' },
      ],
    },
    {
      id: 'learning', title: 'Learning Ukrainian',
      blocks: [
        { p: 'Nina wants one more line in her caption. The word {vyvchaty} means “to learn, to study”, and {vyvchaiu} is “I’m learning Ukrainian.”' },
        { p: 'Both **украї́нську** and **мо́ву** end in **у** in this sentence. For now it’s easiest to know it as one whole line.' },
        { p: 'A visitor has heard Nina speaking English and is curious.' },
        { table: [['Visitor', '{and-ukrainian}', 'And Ukrainian?'], ['Nina', '{trokhy-zephyr}', 'A little.']] },
        { heading: 'Two lines by hand' },
        { p: 'The map hangs in a school, {shkola}, and all the captions on it are handwritten. The word {pysaty} means “to write”. Here’s Andrii’s caption in his own writing.' },
        { scene: andriiByHand },
        { p: 'In italics the same lines are *Я українець. Моя рідна мова — українська.* In Andrii’s handwriting the tails of **р**, **д**, **у** and **ц** go below the line, and **ї** keeps both its dots.' },
        { scene: people },
        { exercise: { kind: 'fill-in', name: 'What’s on the card?', instruction: 'On paper, write two lines by hand. Say where you’re from (Я з …) and name a language you grew up with, as Andrii does in his caption. If your country or language isn’t in this lesson, copy his two lines. Then complete the four lines below. Card 1 goes with the first line, card 2 with the second, and so on.', items: captions } },
      ],
    },
    {
      id: 'words', title: 'Words from the map',
      blocks: [
        { scene: scene('reader-and-cat') },
        { heading: 'Words to use' },
        { list: cards('mova', 'ridnyi', 'ukrainskyi', 'anhliiskyi', 'ukrainets', 'ukrainka', 'which', 'vyvchaty', 'trokhy') },
        { p: 'A dictionary gives **рі́дний**, **украї́нський** and **англі́йський**. Beside **мо́ва** they become **рі́дна**, **украї́нська** and **англі́йська**.' },
        { heading: 'Words to recognise' },
        { list: cards('natsionalnist', 'inozemets', 'inozemka') },
        { p: 'You may see **націона́льність** on a form. It often asks about ethnic background, which can be different from the country in your passport. An **інозе́мець** or an **інозе́мка** is a citizen of another country.' },
        { heading: 'Words you’ve met before' },
        { list: cards('kraina', 'zvidky', 'nazyvatysia', 'pysaty', 'vona', 'mii', 'dobre', 'shkola', 'tak', 'ne') },
        { exercise: { kind: 'anagram', name: 'Loose letters', instruction: 'The letters have come off three of the labels. Listen to the word, then tap the letters in the right order.', items: letters } },
        { exercise: { kind: 'match', name: 'On a form', instruction: 'Tap a word to hear it, then tap its English meaning.', pairs: labels, sounds: byText('natsionalnist', 'inozemets', 'inozemka') } },
      ],
    },
    {
      id: 'finished-map', title: 'The finished map',
      blocks: [
        { p: 'Two strips are left on the table. Olena reads them out: {two-labels} The word **і** means “and”.' },
        { p: 'Nina holds the English one under Olena’s photo, just to see whether she’s paying attention.' },
        { table: [['Olena', '{not-english}', 'No, not English.']] },
        { exercise: { kind: 'order', name: 'From start to finish', instruction: 'Tap the four lines in the order of the conversation. Then read both people’s lines aloud.', items: talk, correct_order: [1, 3, 0, 2], explanation: 'Olena asks about Nina’s note first. Nina answers and asks about the other note. Olena answers, and then Nina says what she’s learning.', sounds: byText('olena-reply', 'yaka-mova', 'vyvchaiu-zephyr', 'nina-reply') } },
        { p: 'One strip of paper is still blank. Nina takes the pen and adds what she’s learning.' },
        { scene: ninaByHand },
        { p: 'She pins it under her photo. Olena points at it and asks {yaka-mova} again. This time Nina has a new answer: {ukrainska-zephyr}' },
        { p: 'Nina would love a photo of the finished map. Olena can send her one, but she needs a phone number first.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and lines from ${fromAnna}.`,
      `Halia Raptova reads ${reads('halia')}. Zhenia Muzyka reads ${reads('zhenia')}. Nicolas Vion recorded both speakers for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg reads ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). All the recordings were trimmed and adjusted for volume.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the illustrations and the handwriting. The reader’s shirt is based on [an embroidered shirt](https://honchar.org.ua/collections/detail/3275) from Berezna in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
