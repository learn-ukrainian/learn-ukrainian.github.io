import { letterGuides } from '../../../../components/letterGuides';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { badge, cities, cover, mapCards, shops, street, twoPins, visitor } from './scenes';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const shtooka = (voice: string) => (uk: string, en: string) => ({
  uk, en, voice, source: commons + 'Uk-' + uk.replaceAll('́', '') + '.ogg',
});
const halia = shtooka('halia');
const tohaomg = (uk: string, en: string) => ({
  uk, en, voice: 'tohaomg', source: commons + 'LL-Q8798_(ukr)-Tohaomg-' + uk.replaceAll('́', '') + '.wav',
});
const line = (name: string, uk: string, en: string) => ({ uk, en, voice: `computer-${name}`, source: gemini });

const own = {
  zvidky: ohoiko('зві́дки', 'where from', 'ph-essential/'),
  ty: ohoiko('ти', 'you (one friend)', 'ph-essential/'),
  vy: ohoiko('ви', 'you (polite, or several people)', 'ph-essential/'),
  misto: ohoiko('мі́сто', 'city, town', 'ph-places/'),
  tualet: ohoiko('туале́т', 'toilet', 'ph-needs/'),
  ranok: ohoiko('ра́нок', 'morning', 'ph-essential/'),
  velykyi: ohoiko('вели́кий', 'big', 'ph-essential/'),
  harnyi: ohoiko('га́рний', 'beautiful, nice', 'ph-essential/'),
  vidchyneno: ohoiko('відчи́нено', 'open', 'fmu18/'),
  zachyneno: ohoiko('зачи́нено', 'closed', 'fmu18/'),
  vykhid: ohoiko('ви́хід', 'exit', 'fmu43/'),
  kyiv: ohoiko('Ки́їв', 'Kyiv', 'episode5/'),
  ameryka: ohoiko('Аме́рика', 'America, the USA', 'episode5/'),
  nimechchyna: ohoiko('Німе́ччина', 'Germany', 'episode77/'),
  lviv: ohoiko('Львів', 'Lviv', 'episode106/'),
  'zvidky-ty': ohoiko('Зві́дки ти?', 'Where are you from?', 'episode4/'),
  'zvidky-vy': ohoiko('Зві́дки ви?', 'Where are you from?', 'episode47/'),
  'olena-home': line('Leda', 'Я з Украї́ни. Я живу́ в Ки́єві.', 'I’m from Ukraine. I live in Kyiv.'),
  'z-kanady': ohoiko('Я з Кана́ди.', 'I’m from Canada.', 'episode4/'),
  'z-ukrainy': ohoiko('Я з Украї́ни.', 'I’m from Ukraine.', 'episode4/'),
  'z-anhlii': ohoiko('Я з А́нглії.', 'I’m from England.', 'episode4/'),
  'v-kyievi': ohoiko('Я живу́ в Ки́єві.', 'I live in Kyiv.', 'episode4/'),
  'z-frantsii': ohoiko('Фра́нції', 'France, after “from”', 'episode4/'),
  'nina-z-kanady': line('Zephyr', 'Я з Кана́ди. А ти?', 'I’m from Canada. And you?'),
  'nina-tezh': line('Zephyr', 'Я теж живу́ в Ки́єві!', 'I live in Kyiv too!'),
  vkhid: halia('вхід', 'entrance'),
  malenkyi: halia('мале́нький', 'small'),
  prizvyshche: halia('прі́звище', 'surname'),
  kraina: halia('краї́на', 'country'),
  nazyvatysia: halia('назива́тися', 'to be called'),
  kanada: tohaomg('Кана́да', 'Canada'),
  polshcha: tohaomg('По́льща', 'Poland'),
  anhliia: tohaomg('А́нглія', 'England'),
  frantsiia: tohaomg('Фра́нція', 'France'),
  buvai: { uk: 'Бува́й!', en: 'Bye! (to a friend)', voice: 'svitlana', source: commons + 'Uk-бувай.ogg' },
  'z-polshchi': line('Leda', 'Я з По́льщі.', 'I’m from Poland.'),
  'z-nimechchyny': line('Zephyr', 'Я з Німе́ччини.', 'I’m from Germany.'),
  'z-ameryky': line('Leda', 'Я з Аме́рики.', 'I’m from America.'),
  'tezh-iz-nimechchyny': line('Puck', 'Я теж із Німе́ччини.', 'I’m from Germany too.'),
  'tse-misto': line('Zephyr', 'Як назива́ється це мі́сто?', 'What’s this city called?'),
  'tse-lviv': line('Leda', 'Це Львів. Андрі́й зі Льво́ва.', 'It’s Lviv. Andrii is from Lviv.'),
  'z-kyieva': line('Leda', 'Я з Ки́єва.', 'I’m from Kyiv.'),
  'misto-lviv': line('Leda', 'Мі́сто назива́ється Львів.', 'The city is called Lviv.'),
  'a-ty-zvidky': line('Leda', 'А ти зві́дки?', 'And where are you from?'),
  'pryvit-puck': line('Puck', 'Приві́т!', 'Hi!'),
  'zvidky-ty-leda': line('Leda', 'Зві́дки ти?', 'Where are you from?'),
  'zvidky-vy-zephyr': line('Zephyr', 'Зві́дки ви?', 'Where are you from?'),
  'zvidky-ty-puck': line('Puck', 'Зві́дки ти?', 'Where are you from?'),
  'ya-z-frantsii': line('Leda', 'Я з Фра́нції.', 'I’m from France.'),
};
const again = {
  ya: first.ya, ukraina: first.ukraina, olena: first.olena, andrii: first.andrii,
  pryvit: first.pryvit, 'yak-vas-zvaty': first['yak-vas-zvaty'],
};
export const recordings = { ...again, ...own };
type Key = keyof typeof recordings;
const url = (key: Key) => `/audio/a1/lesson-${key in again ? '01' : '11'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: recordings[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map((key) => ({ ...sound(key), en: recordings[key].en }));
const urls = (...keys: Key[]) => Object.fromEntries(keys.map((key) => [recordings[key].uk, url(key)]));
const sounds = Object.fromEntries((Object.keys(recordings) as Key[]).map((key) => [key, sound(key)]));

/** A question whose choices are whole recorded lines or words. The right one comes first and plays after the answer. */
function ask(question: string, [key, why]: [Key, string], others: [Key, string][], more: { image?: LessonPicture; heard?: boolean } = {}) {
  const choices = [[key, why] as const, ...others];
  return {
    question, image: more.image, sounds: [sound(key)],
    host: more.heard ? { kind: 'audio' as const, url: url(key), label: 'Hear the card' } : undefined,
    options: choices.map(([choice], index) => ({ text: recordings[choice].uk, correct: index === 0 })),
    optionWhy: choices.map(([, reason]) => reason),
  };
}

const signs = ([
  ['vkhid', 'the way in', 'The arrow goes through the door.'],
  ['vykhid', 'the way out', 'The arrow leaves the room.'],
  ['tualet', 'the toilet', 'The two figures on the door mean the same all over the world.'],
  ['vidchyneno', 'we’re open', 'The lights are on behind this sign.'],
  ['zachyneno', 'we’re closed', 'The café is still dark.'],
] as [Key, string, string][]).map(([key, right, why]) => ({ left: recordings[key].uk, right, why }));

const pins = [
  ask('The arrow points to Nina’s flag. Which line goes with it?', ['z-kanady', 'The flag is in Canada, where Nina is from.'], [
    ['v-kyievi', 'That line says where Nina lives. The flag shows where she’s from.'], ['z-ukrainy', 'Olena guessed that from the surname. Nina’s answer was different.'],
  ], { image: visitor('canada', 'ukraine', 'flag', 'A flag pin stands in Canada and a round pin in Kyiv. The arrow points to the flag.') }),
  ask('Now the arrow points to Nina’s round pin. What does she say about it?', ['v-kyievi', 'The round pin is for home now, and Nina lives in Kyiv.'], [
    ['z-kanady', 'That’s what her flag says.'], ['z-ukrainy', 'She lives there now, but she came from another country.'],
  ], { image: visitor('canada', 'ukraine', 'round', 'A flag pin stands in Canada and a round pin in Kyiv. The arrow points to the round pin.') }),
  ask('Both pins on this card are Olena’s. Which line goes with the flag?', ['z-ukrainy', 'Olena is from Ukraine and still lives there.'], [
    ['z-kanady', 'There’s no pin in Canada on her card.'], ['v-kyievi', 'It’s true, but it goes with the round pin.'],
  ], { image: visitor('ukraine', 'ukraine', 'flag', 'A flag pin and a round pin both stand in Ukraine. The arrow points to the flag.') }),
  ask('This card belongs to another visitor. What does the flag say?', ['z-ukrainy', 'The flag is in Ukraine, so that’s where this person is from.'], [
    ['z-kanady', 'The pin in Canada is round. It shows where this person lives now.'], ['v-kyievi', 'That line says “I live in Kyiv”, but the round pin on this card is in Canada.'],
  ], { image: visitor('ukraine', 'canada', 'flag', 'A flag pin stands in Ukraine and a round pin in Canada. The arrow points to the flag.') }),
];

// After a right pair the whole line plays: “з Кана́ди” is heard as “Я з Кана́ди.”
const whole = Object.fromEntries((['z-kanady', 'z-polshchi', 'z-nimechchyny', 'z-ameryky', 'z-ukrainy', 'z-anhlii', 'ya-z-frantsii'] as Key[]).map((key) => [recordings[key].uk.slice(2, -1), url(key)]));
const places = ([
  ['kanada', 'з Кана́ди'], ['polshcha', 'з По́льщі'], ['nimechchyna', 'з Німе́ччини'], ['ameryka', 'з Аме́рики'],
  ['ukraina', 'з Украї́ни'], ['anhliia', 'з А́нглії'], ['frantsiia', 'з Фра́нції'],
] as [Key, string][]).map(([key, right]) => {
  const en = recordings[key].en.split(',')[0];
  return { left: recordings[key].uk, right, why: `${recordings[key].uk} is ${en}, and ${right} is “from ${en}”.` };
});

function gap(key: Key, answer: string, why: string, label: [string, string], other: [string, string]) {
  return {
    sentence: recordings[key].uk.replace(answer, '___'), answer, mode: 'form-choice' as const, sound: sound(key),
    options: [answer, label[0], other[0]], optionWhy: [why, label[1], other[1]], explanation: why,
  };
}
const gaps = [
  gap('z-kanady', 'Кана́ди', 'The label Кана́да changes its last letter after з.', ['Кана́да', 'That’s the label on the map. After з the last letter is different.'], ['Аме́рики', 'That form is “from America”. Listen again for the country the speaker names.']),
  gap('z-ameryky', 'Аме́рики', 'Аме́рика becomes Аме́рики, with и at the end like Кана́ди.', ['Аме́рика', 'This is the name on the map. After з its last letter changes to и.'], ['Украї́ни', 'That’s Olena’s country. The word in the recording begins with А.']),
  gap('z-polshchi', 'По́льщі', 'По́льща becomes По́льщі, with і at the end.', ['По́льща', 'This is still the map label. The а at the end changes.'], ['Украї́ни', 'That form is “from Ukraine”. Listen again for the country the speaker names.']),
  gap('tezh-iz-nimechchyny', 'Німе́ччини', 'After із the name changes in the same way as after з.', ['Німе́ччина', 'The short word is із now, but the name still has to change.'], ['Аме́рики', 'The word in the recording begins with Н.']),
  gap('tse-lviv', 'Льво́ва', 'The city is Львів. In the answer і gives way to о, and а is added.', ['Львів', 'That’s the name on the map. After зі it sounds different.'], ['Ки́єва', 'That would make Andrii a Kyiv man.']),
];

const heard = [
  ask('Olena picks up a card. Which country is it?', ['polshcha', 'По́льща is Poland. The stress is on the first vowel.'], [
    ['frantsiia', 'Фра́нція starts with Ф.'], ['kanada', 'In Кана́да you’d hear а three times.'],
  ], { heard: true }),
  ask('Which country is on the next card?', ['anhliia', 'А́нглія is England. The stressed А comes right at the start.'], [
    ['frantsiia', 'The two names end alike, but Фра́нція begins with two consonants.'], ['polshcha', 'По́льща has only two syllables.'],
  ], { heard: true }),
  ask('A visitor is waiting for a card. Which one is it?', ['kanada', 'Кана́да has three syllables, all with а.'], [
    ['anhliia', 'А́нглія starts with a vowel.'], ['polshcha', 'По́льща starts with П.'],
  ], { heard: true }),
  ask('Somebody else would like a card. Which name does Olena read this time?', ['frantsiia', 'Фра́нція is France. You can hear ф and р at the start.'], [
    ['anhliia', 'А́нглія ends in the same way, but nothing comes before its А.'], ['kanada', 'Кана́да begins with К.'],
  ], { heard: true }),
];

const desk = [
  ask('You’ve made a new friend at the course, and they say **Приві́т!** Ask where they’re from.', ['zvidky-ty', 'You’re friends, so ти is right.'], [
    ['zvidky-vy', 'Ви is for a stranger or for several people. With a friend, use ти.'], ['tse-misto', 'That question is for a place on the map.'],
  ]),
  ask('A man you’ve never met is looking at the map. Ask where he’s from.', ['zvidky-vy', 'Ви is the polite choice with an adult you don’t know.'], [
    ['zvidky-ty', 'Ти can sound too familiar with a stranger.'], ['tse-misto', 'This asks about a city, not about him.'],
  ]),
  ask('He points to a dot with no name next to it. You’d like to know its name.', ['tse-misto', 'A city is a place, so you ask with назива́ється.'], [
    ['yak-vas-zvaty', 'That’s how you ask a person’s name.'], ['zvidky-vy', 'That asks where he’s from.'],
  ]),
];

const talk: Key[] = ['zvidky-ty-leda', 'nina-z-kanady', 'olena-home', 'nina-tezh'];
const mixed: Key[] = ['nina-z-kanady', 'nina-tezh', 'zvidky-ty-leda', 'olena-home'];

export const exercises = { signs, pins, places, gaps, heard, desk };

const listed = new Intl.ListFormat('en-GB');
const reads = (voice: string) => listed.format(Object.values(recordings).filter((r) => r.voice === voice)
  .map((r) => `[${r.uk.replaceAll('!', '')}](${encodeURI(r.source)})`));
const episodes = [
  ['episode4/', 'where you live and where you’re from'], ['episode5/', 'numbers'], ['episode77/', 'the Second World War'], ['episode106/', 'weekend events'], ['episode47/', 'food festivals'],
  ['fmu18/', 'opening hours'], ['fmu43/', 'a flat'],
];

export const lesson: Lesson = {
  number: 11,
  title: 'Where are you from?',
  subtitle: 'Two pins on a map',
  description: 'Ask where somebody is from, answer with your country and say which city you live in now.',
  sounds,
  cover: {
    scene: cover,
    lead: 'Nina has one badge but needs two pins.',
    text: [
      'Olena has put up a big map in the course room. Everybody who comes in gets a flag for where they’re from and a round pin for where they live now.',
      'Today you’ll put yourself on that map. You’ll ask a friend and a stranger where they’re from, and you’ll have an answer ready when they ask you.',
    ],
  },
  parts: [
    {
      id: 'arrival', title: 'Back at the course',
      blocks: [
        { scene: street },
        { p: 'It’s nine in the morning, {ranok}, and Nina is early. The café is still dark. Next door, at the course, the lights are on. You’ve met all five signs before.' },
        { exercise: { kind: 'match', name: 'Five signs', instruction: 'Tap a sign to hear it, then tap its meaning.', pairs: signs, sounds: urls('vkhid', 'vykhid', 'tualet', 'vidchyneno', 'zachyneno') } },
        { p: 'The badges from last time are on the desk, sorted by {prizvyshche}, or surname. Nina finds hers under **К**.' },
        { pictures: [badge] },
      ],
    },
    {
      id: 'main-text', title: 'Two pins on the map',
      blocks: [
        { p: 'Nina’s surname is Ukrainian, so Olena is already holding a flag over Ukraine. Then she stops, because she has never actually asked.' },
        { table: [
          ['Olena', '{zvidky-ty-leda}', 'Where are you from?'],
          ['Nina', '{nina-z-kanady}', 'I’m from Canada. And you?'],
          ['Olena', '{olena-home}', 'I’m from Ukraine. I live in Kyiv.'],
          ['Nina', '{nina-tezh}', 'I live in Kyiv too!'],
        ] },
        { scene: twoPins },
        { p: 'Nina’s flag goes to Canada and Olena’s goes to Ukraine. Their round pins end up side by side in Kyiv. Olena writes the city on the back of Nina’s badge as well.' },
        { p: 'A Ukrainian surname in Canada is nothing unusual. In the 2021 census about 1.3 million people there [named Ukrainian as one of their origins](https://www150.statcan.gc.ca/n1/daily-quotidien/221026/dq221026b-eng.htm).' },
        { exercise: { kind: 'quiz', name: 'Flag or round pin?', instruction: 'Look at the pin under the arrow. Say what its owner would say, then choose the line.', questions: pins } },
      ],
    },
    {
      id: 'from', title: 'Saying where you’re from',
      blocks: [
        { p: 'In the question, {zvidky} is a single word for “where from”. In the answer {ya} is “I” and **з** is “from”. Ukrainian doesn’t need a word for “am” here.' },
        { p: 'On the map each country, {kraina}, has its label. The label for Canada is {kanada}. When you say you’re from there, the end of the name changes and you get **з Кана́ди**. Here’s how to say you’re from each of these five countries.' },
        { list: cards('kanada', 'z-kanady', 'polshcha', 'z-polshchi', 'nimechchyna', 'z-nimechchyny', 'ameryka', 'z-ameryky', 'ukraina', 'z-ukrainy') },
        { p: 'In everyday talk **Аме́рика** usually means the United States, much as “America” does in English.' },
        { p: 'Two more labels are good to recognise. {anhliia} is England only, since Scotland and Wales have names of their own. {frantsiia} is France. An English visitor might say {z-anhlii} After **з**, the name of France becomes {z-frantsii}.' },
        { p: 'City names can change after “from” too. The label is {kyiv}, but somebody who grew up there can say {z-kyieva}' },
        { exercise: { kind: 'talk', name: 'Take Nina’s part', instruction: 'Play Olena’s lines and say Nina’s answers yourself. Then do it again with another country from the list. If yours is there, take that one.', exchanges: talk.map((key, index) => ({
          speaker: index % 2 ? 'Nina' : 'Olena', text: recordings[key].uk, translationEn: recordings[key].en, audioUrl: url(key),
        })) } },
        { exercise: { kind: 'match', name: 'From the map to the answer', instruction: 'Tap a country name to hear it, then tap the matching “from” phrase.', pairs: places, whole, sounds: urls('kanada', 'polshcha', 'nimechchyna', 'ameryka', 'ukraina', 'anhliia', 'frantsiia') } },
      ],
    },
    {
      id: 'cards', title: 'Four map cards',
      blocks: [
        { p: 'Olena has made four cards to help visitors find their countries on the map. She reads each name aloud before she hands the card over.' },
        { scene: mapCards },
        { exercise: { kind: 'quiz', name: 'Listen for the country', instruction: 'Play each recording and choose the country you hear.', questions: heard } },
        { heading: 'One label by hand' },
        { p: 'Nina copies her own label for the wall and writes her answer under it. In italics they look like this: *Канада* and *Я з Канади*. The name of the country starts with the same capital **К** in both, and only its last letter changes.' },
        { guide: { letters: letterGuides('К', 'Я', 'З'), words: ['Канада', 'Я з Канади'] } },
        { exercise: { kind: 'handwriting', guided: true, name: 'A label and an answer', instruction: 'Trace the letters, the label and the answer. Leave a small space between the words of the answer. Then write the label again without the outline.', lines: ['К к', 'Я я', 'З з', 'Канада', 'Я з Канади'], copy: 'Канада', sounds: cards('kanada', 'z-kanady') } },
      ],
    },
    {
      id: 'desk', title: 'At the desk',
      blocks: [
        { p: 'Andrii, {andrii}, is on the phone. On the map of Ukraine he has put his flag on his home city, but there’s no name beside it. Nina hardly knows him, so she says {vy} and not {ty}.' },
        { table: [['Nina', '{zvidky-vy-zephyr}', 'Where are you from?']] },
        { p: 'He smiles, points to his flag and goes back to his call. Nina turns to {olena}.' },
        { scene: cities },
        { table: [
          ['Nina', '{tse-misto}', 'What’s this city called?'],
          ['Olena', '{tse-lviv}', 'It’s Lviv. Andrii is from Lviv.'],
        ] },
        { p: 'The full answer would be {misto-lviv} The word for “city” is {misto}, and {nazyvatysia} means “to be called”. Here it asks for the name of a city. For a person’s name you already know {yak-vas-zvaty}' },
        { p: 'The city with two round pins is Kyiv. It’s also the capital of Ukraine, its **столи́ця**.' },
        { heading: 'Easier to say' },
        { p: 'The city is {lviv}, but Olena said **зі Льво́ва**. The name changes after “from”, and here the word for “from” is **зі**. Without the extra vowel too many consonants would come together.' },
        { p: 'Then two more visitors arrive. The first says {z-nimechchyny} The second answers {tezh-iz-nimechchyny} Between **теж** and **Німе́ччини** you hear **із**. The words **з**, **із** and **зі** all mean “from”, and for now it’s enough to remember these lines as they are.' },
        { exercise: { kind: 'fill-in', name: 'What did they say?', instruction: 'Listen to the line. Choose the name you hear, with its right ending, and repeat the whole line aloud.', items: gaps } },
        { heading: 'With a friend' },
        { scene: scene('meeting-at-the-fence') },
        { p: 'You say **ти** to one person you know well, such as a friend. Over a garden fence the talk can start with {pryvit-puck} and go straight on to {zvidky-ty-puck} The other person can ask back with {a-ty-zvidky} Both orders are natural.' },
        { exercise: { kind: 'quiz', name: 'What do you ask?', instruction: 'Decide what you’d ask in each situation and say it aloud. Then choose the question.', questions: desk } },
        { exercise: { kind: 'order', name: 'Olena and Nina again', instruction: 'Tap the lines in the order of the conversation. You’ll hear each one as you tap it.', items: mixed.map((key) => recordings[key].uk), correct_order: talk.map((key) => mixed.indexOf(key)),
          explanation: 'Olena asks first. Nina answers and asks back. Then Olena names her country and her city, and Nina is pleased that they share it.', sounds: urls(...mixed) } },
      ],
    },
    {
      id: 'words', title: 'Words for the next visitor',
      blocks: [
        { heading: 'Words to use' },
        { list: cards('zvidky', 'kraina', 'nazyvatysia', 'kanada', 'polshcha', 'nimechchyna', 'ameryka') },
        { table: [
          ['**з**', 'from', '{z-ukrainy}'],
          ['**із**', 'from', '{tezh-iz-nimechchyny}'],
          ['**зі**', 'from', '{tse-lviv}'],
        ] },
        { heading: 'Words to recognise' },
        { list: cards('anhliia', 'frantsiia'), columns: 2 },
        { heading: 'The box is empty' },
        { p: 'By eleven every pin is on the map. There are three shops in the street, and Olena knows which one sells pins.' },
        { scene: shops },
        { list: cards('velykyi', 'malenkyi', 'harnyi') },
        { p: 'The one with the flowers has them in its window, and Nina offers to go. {buvai} Olena calls after her.' },
        { exercise: { kind: 'anagram', name: 'Three words from today', instruction: 'Listen and put the letters in order.', items: ([
          ['misto', 'о і т м с', 'Kyiv and Lviv are both this.'], ['ranok', 'к а о р н', 'It’s the time of day when the course begins.'],
          ['kraina', 'а ї н к а р', 'Each flag on the map stands in one.'],
        ] as [Key, string, string][]).map(([key, scrambled, hint]) => ({
          hint, scrambled, answer: recordings[key].uk.replaceAll('́', ''), explanation: `${recordings[key].uk} means “${recordings[key].en}”.`, sound: sound(key),
        })) } },
        { p: 'When Nina comes back with a new box, somebody she doesn’t know is standing at the map. Which question does she ask, and how would you answer it?' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads the words from her pages on [essential words](${anna}ph-essential/), [places](${anna}ph-places/) and [basic needs](${anna}ph-needs/). The lines in her voice, the words on the signs and the names **Ки́їв**, **Аме́рика**, **Німе́ччина** and **Львів** come from her podcast episodes about ${listed.format(episodes.map(([page, name]) => `[${name}](${anna}${page})`))}. They were cut out and adjusted for volume.`,
      `Halia Raptova reads ${reads('halia')}. Zhenia Muzyka reads ${reads('zhenia')}. Svitlana Churak reads ${reads('svitlana')}. These recordings come from the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg reads ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). All these recordings were trimmed and adjusted for volume.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the pictures. The maps use outlines from [Natural Earth](https://www.naturalearthdata.com/), which are in the public domain. The scene at the fence is based on [Meeting by the Wattle Fence](https://honchar.org.ua/collections/detail/2359) by Mariian Pryimak, painted in 1983 and kept in the Ivan Honchar Museum in Kyiv. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
