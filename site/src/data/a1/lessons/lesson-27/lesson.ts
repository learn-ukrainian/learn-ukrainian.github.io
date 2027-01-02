import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { board, closed, counter, cover, cups, doorway, icons, named, orders, ruled, slips, table4, trays, windowTable } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const food = (uk: string, en: string) => ohoiko(uk, en, 'ph-food');
const shtooka = (uk: string, en: string) => ({ uk, en, voice: 'halia', source: `${commons}Uk-${bare(uk)}.ogg` });
const line = (voice: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${voice}`, source: gemini });
// One voice for each person. Taras and the customer never meet, and “You” speaks only with the barista.
const barista = line('Leda');
const story = line('Leda');
const nina = line('Zephyr');
const taras = line('Puck');
const customer = line('Puck');
const you = line('Puck');

export const recordings = {
  // At the window
  'nina-over': taras('Ні́но, сюди́! Ми тут.', 'Nina, over here! Here we are.'),
  'here-together': nina('Добри́день! Ви тут ра́зом?', 'Hello! Are you here together?'),
  'here-borshch': taras('Звича́йно! Вдо́ма ти́хо, а тут борщ!', 'Of course! At home it’s quiet, but here there’s borshch!'),
  // The conversation
  'hello-barista': barista('До́брий день!', 'Hello!'),
  'nina-order': nina('До́брий день! Ка́ву, будь ла́ска.', 'Hello! A coffee, please.'),
  'milk-q': barista('Ка́ву з молоко́м чи без молока́?', 'A coffee with milk or without milk?'),
  'with-milk': nina('З молоко́м, будь ла́ска.', 'With milk, please.'),
  'sugar-q': barista('А цу́кор?', 'And sugar?'),
  'no-sugar': nina('Ні, дя́кую. Без цу́кру.', 'No, thank you. Without sugar.'),
  'coffee-here': barista('Ось, будь ла́ска. Ка́ва ду́же гаря́ча!', 'Here you are. The coffee’s very hot!'),
  'tea-q': nina('Дя́кую! А це чай?', 'Thank you! And is this tea?'),
  'its-kompot': barista('Ні, це компо́т. Він холо́дний і ду́же смачни́й.', 'No, it’s kompot. It’s cold and very tasty.'),
  'kompot-too': nina('І компо́т, будь ла́ска!', 'And a kompot, please!'),
  // Ready lines
  'coffee-please': story('Ка́ву, будь ла́ска.', 'A coffee, please.'),
  'water-please': story('Во́ду, будь ла́ска.', 'Some water, please.'),
  'may-coffee': story('Мо́жна ка́ву, будь ла́ска?', 'May I have a coffee, please?'),
  'c-milk': story('Ка́ва з молоко́м.', 'Coffee with milk.'),
  'c-no-milk': story('Ка́ва без молока́.', 'Coffee without milk.'),
  'c-sugar': story('Ка́ва з цу́кром.', 'Coffee with sugar.'),
  'c-no-sugar': story('Ка́ва без цу́кру.', 'Coffee without sugar.'),
  'e-no-sugar': story('Без цу́кру.', 'Without sugar.'),
  'e-kompot': story('Це компо́т.', 'It’s kompot.'),
  'e-very-hot': story('Ка́ва ду́же гаря́ча!', 'The coffee’s very hot!'),
  // A name, a bowl and the next customer
  'name-q': barista('Як вас зва́ти?', 'What’s your name?'),
  'nina-name': nina('Ні́на.', 'Nina.'),
  'who-they-are': nina('Це пан Тара́с і па́ні Окса́на. Вони́ тут ра́зом.', 'That’s Mr Taras and Ms Oksana. They’re here together.'),
  'their-borshch': nina('Це ї́хній борщ.', 'It’s their borshch.'),
  'drinks': barista('Ось напо́ї.', 'Here are the drinks.'),
  'cocoa-q': customer('Кака́о є?', 'Do you have cocoa?'),
  'only-tea': barista('Ні. Є ті́льки чай і ка́ва.', 'No. There’s only tea and coffee.'),
  'give-tea': customer('Да́йте, будь ла́ска, чай без цу́кру.', 'Please give me a tea without sugar.'),
  // Five orders
  'o-milk': story('Ка́ву з молоко́м, будь ла́ска.', 'A coffee with milk, please.'),
  'o-tea-plain': story('Чай без цу́кру, будь ла́ска.', 'A tea without sugar, please.'),
  'o-black': story('Ка́ву без молока́, будь ла́ска.', 'A coffee without milk, please.'),
  'o-tea-sugar': story('Чай з цу́кром, будь ла́ска.', 'A tea with sugar, please.'),
  'o-water': story('Да́йте, будь ла́ска, во́ду.', 'Please give me some water.'),
  // At the window table
  'nina-drinks': nina('У ме́не ка́ва й компо́т!', 'I have a coffee and a kompot!'),
  'taras-has': taras('Ма́ю борщ! А ось газе́та.', 'I have borshch! And here’s the newspaper.'),
  'lazy-cat': nina('Ліни́вий кіт!', 'What a lazy cat!'),
  'neighbour-q': nina('Це ваш сусі́д?', 'Is he your neighbour?'),
  'a-pupil': taras('Ні, це у́чень.', 'No, he’s a pupil.'),
  't-tea-hot': story('Чай гаря́чий.', 'The tea is hot.'),
  't-coffee-hot': story('Ка́ва гаря́ча.', 'The coffee is hot.'),
  't-milk-hot': story('Молоко́ гаря́че.', 'The milk is hot.'),
  't-tea-cold': story('Чай холо́дний.', 'The tea is cold.'),
  't-coffee-cold': story('Ка́ва холо́дна.', 'The coffee is cold.'),
  't-milk-cold': story('Молоко́ холо́дне.', 'The milk is cold.'),
  't-tea-tasty': story('Чай смачни́й.', 'The tea is tasty.'),
  't-coffee-tasty': story('Ка́ва смачна́.', 'The coffee is tasty.'),
  't-milk-tasty': story('Молоко́ смачне́.', 'The milk is tasty.'),
  'e-water-cold': story('Вода́ холо́дна.', 'The water is cold.'),
  'e-borshch': story('Борщ ду́же смачни́й!', 'The borshch is very tasty!'),
  // Your turn
  'you-tea': you('До́брий день! Чай, будь ла́ска.', 'Hello! A tea, please.'),
  'hot-or-cold': barista('Гаря́чий чи холо́дний?', 'Hot or cold?'),
  'you-hot': you('Гаря́чий, будь ла́ска.', 'Hot, please.'),
  'you-sugar': you('Так, будь ла́ска. З цу́кром.', 'Yes, please. With sugar.'),
  'tea-here': barista('Ось, будь ла́ска. Чай ду́же гаря́чий!', 'Here you are. The tea’s very hot!'),
  'you-bye': you('Дя́кую! До поба́чення!', 'Thank you! Goodbye!'),
  'm-coffee': you('Ка́ву з молоко́м, без цу́кру, будь ла́ска.', 'A coffee with milk, without sugar, please.'),
  'm-water': you('Во́ду, будь ла́ска.', 'Some water, please.'),
  'm-tea': you('Чай без цу́кру, будь ла́ска.', 'A tea without sugar, please.'),
  // The door
  'sorry-door': nina('Проба́чте!', 'Sorry!'),
  'quick-door': taras('Шви́дко!', 'Quickly!'),
  'bye-barista': barista('До поба́чення!', 'Goodbye!'),

  kava: food('ка́ва', 'coffee'),
  chai: food('чай', 'tea'),
  moloko: food('молоко́', 'milk'),
  voda: food('вода́', 'water'),
  daty: shtooka('да́ти', 'to give'),
  bez: shtooka('без', 'without'),
  tsukor: shtooka('цу́кор', 'sugar'),
  hariachyi: food('гаря́чий', 'hot'),
  kholodnyi: food('холо́дний', 'cold'),
  smachnyi: food('смачни́й', 'tasty'),
  'z-tsukrom': food('з цу́кром', 'with sugar'),
  'bez-tsukru': food('без цу́кру', 'without sugar'),
  pyvo: shtooka('пи́во', 'beer'),
  vyno: shtooka('вино́', 'wine'),
  napii: shtooka('напі́й', 'drink'),
  kakao: shtooka('кака́о', 'cocoa'),
  kompot: shtooka('компо́т', 'kompot, a fruit drink'),
  davaty: ohoiko('дава́ти', 'to give (again and again)'),

  os: shtooka('ось', 'here is'),
  siudy: story('Сюди́!', 'Over here!'),
  shvydko: story('Шви́дко!', 'Quickly!'),
  tykho: story('Ти́хо!', 'Quiet!'),
  vdoma: shtooka('вдо́ма', 'at home'),
  tilky: shtooka('ті́льки', 'only'),
  borshch: ohoiko('борщ', 'borshch', 'ukrainian-national-symbols'),
  sik: food('сік', 'juice'),
  please: ohoiko('будь ла́ска', 'please'),
  zvaty: shtooka('зва́ти', 'to call (by name)'),
  dobryi: shtooka('до́брий', 'good, kind'),
  bye: ohoiko('До поба́чення!', 'Goodbye!'),
  dobranich: story('Добра́ніч!', 'Good night!'),
  probachyty: shtooka('проба́чити', 'to forgive'),
  yikhnii: ohoiko('ї́хній', 'their'),
  buty: ohoiko('бу́ти', 'to be'),
  ye: shtooka('є', 'there is'),
  maty: ohoiko('ма́ти', 'to have'),
  linyvyi: shtooka('ліни́вий', 'lazy'),
  vony: ohoiko('вони́', 'they'),
  my: ohoiko('ми', 'we'),
  hazeta: shtooka('газе́та', 'newspaper'),
  pan: shtooka('пан', 'Mr'),
  pani: shtooka('па́ні', 'Ms'),
  susid: shtooka('сусі́д', 'neighbour (a man)'),
  zvychaino: ohoiko('звича́йно', 'of course'),
  dobryden: story('Добри́день!', 'Hello!'),
  uchen: shtooka('у́чень', 'pupil (a boy)'),
  slovnyk: ohoiko('словни́к', 'dictionary', 'ph-education'),
};
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/lesson-27/${key}.mp3` });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const urls = (...items: Key[]) => Object.fromEntries(items.map(key => [uk(key), sound(key).url]));
const quoted = (key: Key) => `{${key}} “${recordings[key].en}”`;
const turn = (speaker: string, key: Key) => [speaker, `{${key}}`, recordings[key].en];
const captioned = (picture: LessonPicture, key: Key) => ({ ...picture, caption: quoted(key) });

/** The first option is the right one. The whole line plays only after the choice. */
function ask(question: string, reply: Key, options: [text: string, why: string][], image?: LessonPicture) {
  return {
    question, options: options.map(([text], i) => ({ text, correct: !i })), optionWhy: options.map(([, why]) => why),
    sounds: [sound(reply)], ...(image && { image: { src: image.src, alt: image.alt } }),
  };
}
/** An order card: only the greeting plays, and the model order follows the choice. */
const draw = (question: string, slip: LessonPicture, model: Key, options: [text: string, why: string, tray: LessonPicture][]) => ({
  ...ask(question, model, options.map(([text, why]) => [text, why]), slip),
  host: { kind: 'audio', label: 'The barista', url: sound('hello-barista').url },
  option_media: options.map(([, , { src, alt }]) => ({ kind: 'image' as const, src, alt })),
});
const anagram = (key: Key, scrambled: string) => ({
  scrambled, answer: bare(uk(key)), hint: recordings[key].en, explanation: `${uk(key)} means “${recordings[key].en}”.`, sound: sound(key),
});
const recall: [Key, right: string, why: string][] = [
  ['os', 'here is', 'You say it as you put a cup on the table in front of somebody.'],
  ['siudy', 'over here', 'Taras wants Nina to come to his table.'],
  ['shvydko', 'quickly', 'You need this one when the soup is getting cold.'],
  ['tykho', 'quiet', 'Somebody at the next table is trying to read.'],
  ['vdoma', 'at home', 'This is where you are when you haven’t gone out for lunch.'],
  ['tilky', 'only', 'One spoon and two people, for example.'],
];
const taste = {
  'смачни́й': [['chai', 'чай ends in a consonant, so it’s masculine.'], ['kompot', 'компо́т ends in a consonant, so it’s masculine.'], ['sik', 'сік ends in a consonant, so it’s masculine.']],
  'смачна́': [['kava', 'ка́ва ends in а, so it’s feminine.'], ['voda', 'вода́ ends in а, so it’s feminine.']],
  'смачне́': [['moloko', 'молоко́ ends in о, so it’s neuter.'], ['kakao', 'кака́о ends in о, so it’s neuter.'], ['pyvo', 'пи́во ends in о, so it’s neuter.'], ['vyno', 'вино́ ends in о, so it’s neuter.']],
} satisfies Record<string, [Key, string][]>;
const tasted = Object.values(taste).flat().map(([key]) => key as Key);
const counterTalk: [string, Key][] = [['Barista', 'hello-barista'], ['You', 'you-tea'], ['Barista', 'hot-or-cold'], ['You', 'you-hot'], ['Barista', 'sugar-q'], ['You', 'you-sugar'], ['Barista', 'tea-here'], ['You', 'you-bye']];
const links = (voice: string) => new Intl.ListFormat('en-GB').format(keys.filter(key => recordings[key].voice === voice).map(key => `[${uk(key)}](${recordings[key].source})`));

export const lesson: Lesson = {
  number: 27,
  title: 'A coffee, please',
  subtitle: 'One line ready, two questions back',
  description: 'Order a hot or cold drink at a counter, say how you take it and answer the question that comes back.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'Nina has been practising one line since the tram stop. At the counter it works. Then the barista asks her something back.',
    text: [
      'She came in for one coffee. She’s leaving with a hot cup in one hand, a cold one in the other and no hand for the door. How did that happen?',
      'By the end of the lesson, you’ll be able to order a hot or cold drink, say how you take it and answer the question that comes back. You’ll also write an order slip, so a pen and paper will come in handy.',
    ],
  },
  parts: [
    { id: 'window', title: 'Two neighbours at the window: Ні́но, сюди́!', blocks: [
      { p: 'Olena’s photos are in the album, and Nina is on her way home. She has said her line to a lamp post, a ticket machine and a sleepy dog. Now she opens the door of the café. Before she gets to the counter, somebody waves.' },
      { table: [turn('Taras', 'nina-over'), turn('Nina', 'here-together'), turn('Taras', 'here-borshch')] },
      { p: 'Taras and Oksana are the neighbours who posed for Olena’s photo. Oksana smiles and says nothing. She has just taken a big bite of bread.' },
      { scene: scene('cafe') },
      { p: 'You know every word that Taras has used. How many of these six can you still match without looking anything up?' },
      { exercise: {
        kind: 'match', name: 'Six small words', instruction: 'Cover the conversation above. Say each word aloud and match it to its meaning.',
        pairs: recall.map(([key, right, why]) => ({ left: uk(key), right, why })), sounds: urls(...recall.map(([key]) => key)),
      } },
    ] },
    { id: 'main-text', title: 'The question she hadn’t practised: А цу́кор?', blocks: [
      { scene: counter },
      { p: 'It’s Nina’s turn. The barista is friendly and quick. She has had this conversation a hundred times today.' },
      { table: [turn('Barista', 'hello-barista'), turn('Nina', 'nina-order'), turn('Barista', 'milk-q')] },
      { p: 'Nina’s line has worked, and now it’s used up. But the barista’s question has both answers in it, one on each side of **чи** (“or”). Which one would you give her?' },
      { p: 'Nina takes a breath and borrows the first one.' },
      { table: [turn('Nina', 'with-milk'), turn('Barista', 'sugar-q'), turn('Nina', 'no-sugar'), turn('Barista', 'coffee-here'), turn('Nina', 'tea-q'), turn('Barista', 'its-kompot'), turn('Nina', 'kompot-too')] },
      { p: 'The tall jug fooled her. Kompot is a sweet drink made by boiling fruit in water, and people have it hot or cold. It isn’t the English “compote”, which you eat with a spoon.' },
      { p: 'The second question was only two words long. Did you notice how little you need for a whole conversation at a counter?' },
    ] },
    { id: 'milk', title: 'Milk, sugar, neither: Молоко́ й цу́кор', blocks: [
      { p: 'Four cups are waiting on the counter. How does each customer take their coffee?' },
      { pictures: [captioned(cups.milk, 'c-milk'), captioned(cups.black, 'c-no-milk'), captioned(cups.sugar, 'c-sugar'), captioned(cups.plain, 'c-no-sugar')] },
      { p: 'Four short phrases do all the work.' },
      { head: ['With', 'Without'], table: [['**з молоко́м**', '**без молока́**'], ['**з цу́кром**', '**без цу́кру**']] },
      { p: '**З** means “with” here. In lesson 11 it meant “from”. With {bez} you get the opposite. After these two little words **молоко́** and **цу́кор** get new endings. For now it’s enough to know the four phrases as they are, each in one piece.' },
      { exercise: {
        kind: 'quiz', name: 'What happened at the counter?', instruction: 'Cover the conversation and the four cups. Answer from memory and say the answer aloud.',
        questions: [
          ask('Which cup is Nina’s?', 'c-milk', [
            [uk('c-milk'), 'She told the barista З молоко́м, будь ла́ска.'], [uk('c-no-milk'), 'That was the other half of the barista’s question.'], ['Чай з молоко́м.', 'She ordered a coffee.'],
          ]),
          ask('What does she say about sugar?', 'e-no-sugar', [
            [uk('e-no-sugar'), 'First she says “No, thank you.” Then she makes it quite clear.'], ['З цу́кром.', 'She turned the sugar down.'], ['Без молока́.', 'This is about milk, and she did take milk.'],
          ]),
          ask('What’s in the jug?', 'e-kompot', [
            [uk('e-kompot'), 'It’s cold, tasty and full of fruit.'], ['Це чай.', 'That was Nina’s guess, and the barista put her right.'], ['Це сік.', 'It’s red and fruity, but nobody called it juice.'],
          ]),
          ask('Why should Nina wait before she drinks her coffee?', 'e-very-hot', [
            [uk('e-very-hot'), 'The barista warned her as she handed it over.'], [uk('c-milk'), 'That’s true, but milk is no reason to wait.'], [uk('c-no-sugar'), 'That’s true, but it’s no reason to wait.'],
          ]),
        ],
      } },
      { heading: 'A name on the cup: Як вас зва́ти?' },
      { p: 'Many cafés write your name on the cup. Nobody here knows Nina, so the barista asks politely, with **вас**.' },
      { table: [turn('Barista', 'name-q'), turn('Nina', 'nina-name')] },
      { pictures: [{ ...named, caption: 'No need for a whole sentence. One word fits on the cup.' }] },
      { p: `The barista is holding a second spoon. Who ordered one bowl of borshch for two? Nina nods towards the window. ${quoted('who-they-are')} ${quoted('their-borshch')}` },
      { heading: 'The next customer: Кака́о є?' },
      { p: `Nina steps aside, and a man with a black beard comes up. He can’t decide. The barista points to the board. ${quoted('drinks')}` },
      { scene: board },
      { p: 'The word {napii} means one drink, and the heading on the board is the plural. Six of the nine words may be old friends by now. Which of the others can you guess from the pictures?' },
      { table: [turn('Man', 'cocoa-q'), turn('Barista', 'only-tea'), turn('Man', 'give-tea')] },
      { p: 'The cocoa tin is empty, so tea and coffee are the only hot drinks left. **Да́йте** means “give” when you’re polite to one person or speaking to several. With **будь ла́ска** beside it, it’s a perfectly polite way to order.' },
      { p: 'In the dictionary you’ll find both {daty} and {davaty} for “to give”. At a counter you need only **Да́йте**.' },
      { p: `So there are three ways to ask a stranger, and they’re all right. You can name the drink. ${quoted('coffee-please')} You can start with **Да́йте**, like the man with the beard. Or you can ask with a word you know from lesson 16. ${quoted('may-coffee')}` },
      { p: `You’ll find {kava} and {voda} in the dictionary, but in an order both words change. ${quoted('water-please')} These two are ready lines, and lesson 29 explains the ending. **Чай**, **сік**, **компо́т**, **молоко́** and **кака́о** are easier. They stay the same in an order.` },
      { p: 'English needs “a coffee” or “some water”. The Ukrainian line is complete without a word like that.' },
      { exercise: {
        kind: 'quiz', name: 'Five orders', instruction: 'Cover the phrases above. Look at the picture, choose the missing word and say the whole order aloud.',
        questions: [
          ask('**Ка́ву з ___, будь ла́ска.**', 'o-milk', [
            ['молоко́м', 'The milk jug is there, and з asks for this form.'], ['молока́', 'This form goes with без.'], ['молоко́', 'This is the dictionary form. It changes after з.'],
          ], orders.milk),
          ask('**Чай без ___, будь ла́ска.**', 'o-tea-plain', [
            ['цу́кру', 'The sugar is crossed out, and без asks for this form.'], ['цу́кром', 'This form goes with з.'], ['цу́кор', 'This is the dictionary form. It changes after без.'],
          ], orders.teaPlain),
          ask('**Ка́ву без ___, будь ла́ска.**', 'o-black', [
            ['молока́', 'The milk is crossed out, and без asks for this form.'], ['молоко́м', 'This form goes with з.'], ['молоко́', 'This is the dictionary form. It changes after без.'],
          ], orders.black),
          ask('**Чай з ___, будь ла́ска.**', 'o-tea-sugar', [
            ['цу́кром', 'The sugar cubes are there, and з asks for this form.'], ['цу́кру', 'This form goes with без.'], ['цу́кор', 'This is the dictionary form. It changes after з.'],
          ], orders.teaSugar),
          ask('**Да́йте, будь ла́ска, ___.**', 'o-water', [
            ['во́ду', 'This is the form for an order, with the stress on о.'], ['вода́', 'This is the dictionary form. In an order it changes.'],
          ], orders.water),
        ],
      } },
    ] },
    { id: 'hot', title: 'Too hot to drink: Гаря́чий чи холо́дний?', blocks: [
      { p: 'Nina carries both cups to the window table. The coffee has to wait, but she can show off already.' },
      { scene: windowTable },
      { table: [turn('Nina', 'nina-drinks'), turn('Taras', 'taras-has'), turn('Nina', 'lazy-cat')] },
      { p: 'Taras would love to read his newspaper. The café’s cat has other plans. Nina starts with **у ме́не** and Taras with **ма́ю**, and both of them mean “I have”.' },
      { p: 'In the corner a boy with a mug of milk is reading. Nina has met so many neighbours today that she asks about him too.' },
      { table: [turn('Nina', 'neighbour-q'), turn('Taras', 'a-pupil')] },
      { p: 'His milk is steaming, and Nina’s kompot is cold. In each pair below, the first drink is hot and the second is cold. The endings are the ones you met in lesson 22.' },
      { table: [['Tea', '{t-tea-hot} {t-tea-cold}'], ['Coffee', '{t-coffee-hot} {t-coffee-cold}'], ['Milk', '{t-milk-hot} {t-milk-cold}']] },
      { p: 'You can use {hariachyi} for anything that’s hot to touch or to drink. Hot weather needs another word, and that one can wait.' },
      { p: 'The word for “tasty” works in the same way. All three forms have the stress at the end.' },
      { row: [sound('t-tea-tasty'), sound('t-coffee-tasty'), sound('t-milk-tasty')] },
      { p: 'What about the other drinks on the board? In the next exercise it’s the gender that counts. Whether you like beer makes no difference.' },
      { exercise: {
        kind: 'sort', name: 'Nine tasty drinks', instruction: 'Cover the lines above. Say each drink aloud and put it with the form of “tasty” that fits.',
        groups: Object.fromEntries(Object.entries(taste).map(([form, items]) => [form, items.map(([key, why]) => ({ text: uk(key as Key), why }))])),
        sounds: urls(...tasted),
      } },
      { exercise: {
        kind: 'quiz', name: 'What’s on the table?', instruction: 'Look at each picture. Choose the line that fits and say it aloud.',
        questions: [
          ask('A customer’s tea', 't-tea-hot', [[uk('t-tea-hot'), 'You can see the steam.'], [uk('t-tea-cold'), 'Cold tea doesn’t steam.']], table4.tea),
          ask('The jug by the window', 'e-water-cold', [[uk('e-water-cold'), 'There’s ice in it.'], ['Вода́ гаря́ча.', 'The ice would have melted long ago.']], table4.water),
          ask('The boy’s mug', 't-milk-hot', [[uk('t-milk-hot'), 'You can see the steam.'], [uk('t-milk-cold'), 'Cold milk doesn’t steam.']], table4.milk),
          ask('Oksana’s verdict', 'e-borshch', [[uk('e-borshch'), 'Her thumb says it all.'], ['Борщ ду́же холо́дний!', 'It’s steaming, and she’s smiling.']], table4.borshch),
        ],
      } },
    ] },
    { id: 'slip', title: 'An order by hand: Чай, ка́ва, вода́', blocks: [
      { p: 'At lunchtime the barista writes each order on a slip of paper. One of them says *кава без цукру*. The slip names the drink and doesn’t ask for it, so *кава* keeps its dictionary form.' },
      { scene: ruled('кава без цукру') },
      { p: 'Three letters in the last word go below the line. The tail of *ц* is short and stays under its letter. The tail of *у* is long and comes back up in a loop, while *р* goes straight down. In the word before it, *б* has a flag at the top.' },
      { p: 'Does your copy look like the slip? And can you write it again with the model covered?' },
      { p: 'What would the barista write for you? The four phrases with milk and sugar work after *чай* as well.' },
    ] },
    { id: 'counter', title: 'Your turn at the counter: До́брий день! Чай, будь ла́ска', blocks: [
      { p: 'The queue has gone, and the barista is looking at you. You’d like a tea. She has two questions, and you know both answers.' },
      { exercise: {
        kind: 'talk', name: 'Tea for you', instruction: 'Play the whole conversation once. Then cover your own lines. Say each one aloud before you play it and compare.',
        exchanges: counterTalk.map(([speaker, key]) => ({ speaker, text: uk(key), translationEn: recordings[key].en, audioUrl: sound(key).url })),
      } },
      { p: 'Regulars don’t wait for the questions. They say everything at once, and so can you.' },
      { exercise: {
        kind: 'quiz', name: 'Three order cards', instruction: 'Cover the conversation. Play the barista’s greeting, look at the card and say the whole order aloud. Then choose what she should put in front of you. After that you hear one way to say the order.',
        questions: [
          draw('The first card', slips.coffee, 'm-coffee', [
            ['Coffee with milk, no sugar', 'Your order needed both з молоко́м and без цу́кру.', trays.latte],
            ['Coffee with milk and sugar', 'The sugar is crossed out on the card.', trays.latteSugar],
            ['Black coffee, no sugar', 'There’s a milk jug on the card.', trays.black],
          ]),
          draw('The second card', slips.water, 'm-water', [
            ['A glass of water', 'One word and “please” are enough here.', trays.water],
            ['A glass of milk', 'That would be молоко́.', trays.milk],
            ['A glass of tea', 'That would be чай.', trays.tea],
          ]),
          draw('The third card', slips.tea, 'm-tea', [
            ['Tea, no sugar', 'You needed без цу́кру.', trays.tea],
            ['Tea with sugar', 'The sugar is crossed out on the card.', trays.teaSugar],
            ['Black coffee', 'There’s a glass of tea on the card.', trays.black],
          ]),
        ],
      } },
      { p: 'And what would you really like? With a partner, one of you can be the barista and ask about milk and sugar. On your own, you can play both parts, as long as nobody at the next table minds.' },
      { heading: 'No hand for the door: Шви́дко!' },
      { p: 'It’s time for Nina to go. She tries the door handle with her elbow and bumps into Taras, who has jumped up to help.' },
      { scene: doorway },
      { table: [turn('Nina', 'sorry-door'), turn('Taras', 'quick-door'), turn('Barista', 'bye-barista')] },
      { p: 'Taras isn’t being rude. He can see how hot that cup is. In the dictionary, Nina’s word is {probachyty} (“to forgive”).' },
      { p: 'One coffee, one kompot and one open door. She practised a single line and used a dozen.' },
    ] },
    { id: 'words', title: 'The dictionary: Словни́к', blocks: [
      { p: 'Here’s a pocket {slovnyk} for your next visit to a café.' },
      { heading: 'To use' },
      { words: (['kava', 'chai', 'moloko', 'voda', 'tsukor'] as const).map(key => ({ ...cards(key)[0], image: icons[key] })) },
      { list: cards('daty', 'bez', 'bez-tsukru', 'z-tsukrom', 'hariachyi', 'kholodnyi', 'smachnyi') },
      { heading: 'To understand' },
      { words: (['kompot', 'kakao', 'pyvo', 'vyno'] as const).map(key => ({ ...cards(key)[0], image: icons[key] })) },
      { list: cards('napii', 'davaty') },
      { heading: 'From earlier lessons' },
      { list: cards('please', 'os', 'siudy', 'shvydko', 'tykho', 'vdoma', 'tilky', 'zvychaino', 'borshch', 'sik', 'hazeta', 'dobryi', 'dobryden', 'bye', 'zvaty', 'probachyty', 'buty', 'ye', 'maty', 'my', 'vony', 'yikhnii', 'pan', 'pani', 'susid', 'uchen', 'linyvyi') },
      { exercise: {
        kind: 'type', name: 'Five words by ear', instruction: 'Cover the word lists. Play each word and type it without a stress mark.',
        items: (['tsukor', 'voda', 'chai', 'moloko', 'kava'] as const).map((key, i) => ({ prompt: `Word ${i + 1}`, sound: sound(key), answers: [bare(uk(key))] })),
        rows: [[...'авдйк'], [...'лмору'], [...'цч']],
      } },
      { exercise: {
        kind: 'anagram', name: 'Loose letters', instruction: 'Keep the word lists covered. Read the English word, say the Ukrainian one aloud and spell it.',
        items: [anagram('smachnyi', 'ч и с й м а н'), anagram('hariachyi', 'ч г й а и р я'), anagram('kholodnyi', 'л й о х и д н о')],
      } },
      { p: `The last cup is washed, and the cat has found a new place to sleep. The barista hangs a card on the door. ${quoted('dobranich')}` },
      { scene: closed },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads ${links('anna')}.`,
      `Halia Raptova reads ${links('halia')}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). We trimmed the human recordings and adjusted their volume.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'The soup bowl follows [a glazed bowl from Opishnia](https://honchar.org.ua/collections/detail/2264) in the Poltava region. It’s in the Ivan Honchar Museum in Kyiv.',
      'Learn Ukrainian drew the pictures and the handwriting. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
