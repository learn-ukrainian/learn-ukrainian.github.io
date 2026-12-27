import type { ItemSound } from '../../../../components/SayWord';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { after, bag, before, buckwheat, cakePrint, captionPhotos, catSays, cover, dessert, emptyPot, hannaCalls, icons, menu, onBread, photos, plates, ruled, slicePrint, supper, sweetsAndCoffee, tables } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const food = (uk: string, en: string) => ohoiko(uk, en, 'ph-food');
const shtooka = (uk: string, en: string) => ({ uk, en, voice: 'halia', source: `${commons}Uk-${bare(uk)}.ogg` });
const line = (voice: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${voice}`, source: gemini });
// One voice for each person. Bohdan and “You” never speak in the same call.
const hanna = line('Zephyr');
const bohdan = line('Puck');
const you = line('Puck');
const story = line('Leda');

export const recordings = {
  // The call at dinner time
  'hanna-hello': hanna('Приві́т! Що ви їсте́?', 'Hi! What are you all eating?'),
  'bohdan-fish': bohdan('Приві́т! Я їм ри́бу, а Марко́ їсть ка́шу.', 'Hi! I’m eating fish, and Marko’s eating porridge.'),
  'hanna-olena': hanna('А Оле́на?', 'And Olena?'),
  'bohdan-olena': bohdan("Оле́на їсть сала́т і п'є во́ду.", 'Olena’s eating salad and drinking water.'),
  'hanna-cat': hanna('А кіт?', 'And the cat?'),
  'bohdan-cat': bohdan('Кіт? Він їсть ри́бу!', 'The cat? He’s eating the fish!'),
  'hanna-you': hanna('А ти?', 'And you?'),
  'bohdan-kasha': bohdan('А я їм ка́шу.', 'And I’m eating porridge.'),
  'hanna-tasty': hanna('Ка́ша смачна́?', 'Is the porridge tasty?'),
  'bohdan-very': bohdan('Ду́же смачна́! А ви що їсте́?', 'Very tasty! And what are you two eating?'),
  'hanna-we': hanna("Ми їмо́ борщ і п'ємо́ чай!", 'We’re eating borshch and drinking tea!'),
  // Hanna rings the learner
  'call-eat': hanna('Приві́т! Що ти їси́?', 'Hi! What are you eating?'),
  'you-kasha': you('Я їм ка́шу. А ви?', 'I’m eating porridge. And you?'),
  'call-borshch': hanna('А я їм борщ. Ти лю́биш борщ?', 'And I’m eating borshch. Do you like borshch?'),
  'you-love': you('Так, ду́же люблю́!', 'Yes, very much!'),
  'call-drink': hanna("А що ти п'єш?", 'And what are you drinking?'),
  'you-coffee': you("Я п'ю ка́ву з молоко́м.", 'I’m drinking coffee with milk.'),
  'call-cat': hanna('До́бре! А кіт?', 'Good! And the cat?'),
  'you-cat': you('Кіт їсть ри́бу!', 'The cat’s eating the fish!'),
  'card-fish': you("Я їм ри́бу і п'ю во́ду.", 'I’m eating fish and drinking water.'),
  'card-soup': you("Я їм суп і п'ю чай.", 'I’m eating soup and drinking tea.'),
  'card-chicken': you("Я їм ку́рку й рис і п'ю сік.", 'I’m eating chicken and rice and drinking juice.'),
  // Plates, and the six forms in whole lines
  'eat-fish': story('Я їм ри́бу.', 'I’m eating fish.'),
  'eat-kasha': story('Я їм ка́шу.', 'I’m eating porridge.'),
  'eat-salad': story('Я їм сала́т.', 'I’m eating salad.'),
  'drink-water': story("Я п'ю во́ду.", 'I’m drinking water.'),
  'yisty-ty': story('Ти їси́ ка́шу.', 'You’re eating porridge.'),
  'yisty-vona': story('Вона́ їсть сала́т.', 'She’s eating salad.'),
  'yisty-my': story('Ми їмо́ борщ.', 'We’re eating borshch.'),
  'yisty-vy': story('Ви їсте́ ри́бу.', 'You’re eating fish.'),
  'yisty-vony': story('Вони́ їдя́ть ка́шу.', 'They’re eating porridge.'),
  'pyty-ya': story("Я п'ю чай.", 'I’m drinking tea.'),
  'pyty-ty': story("Ти п'єш ка́ву.", 'You’re drinking coffee.'),
  'pyty-vin': story("Він п'є молоко́.", 'He’s drinking milk.'),
  'pyty-my': story("Ми п'ємо́ компо́т.", 'We’re drinking kompot.'),
  'pyty-vy': story("Ви п'єте́ кака́о.", 'You’re drinking cocoa.'),
  'pyty-vony': story("Вони́ п'ють сік.", 'They’re drinking juice.'),
  // Dictionary form or accusative
  'eat-potatoes': story('Я їм карто́плю.', 'I’m eating potatoes.'),
  'eat-chicken': story('Я їм ку́рку.', 'I’m eating chicken.'),
  'eat-soup': story('Я їм суп.', 'I’m eating soup.'),
  'eat-rice': story('Я їм рис.', 'I’m eating rice.'),
  'eat-pasta': story('Я їм макаро́ни.', 'I’m eating pasta.'),
  'eat-varenyky': story('Я їм варе́ники.', 'I’m eating varenyky.'),
  'eat-ice': story('Я їм моро́зиво.', 'I’m eating ice cream.'),
  'drink-milk': story("Я п'ю молоко́.", 'I’m drinking milk.'),
  'kasha-tasty': story('Ка́ша смачна́.', 'The porridge is tasty.'),
  'coffee-please': story('Ка́ву, будь ла́ска.', 'A coffee, please.'),
  'love-coffee': story('Я люблю́ ка́ву.', 'I like coffee.'),
  // Exercises
  'quiz-marko': story('Марко́ їсть ка́шу.', 'Marko’s eating porridge.'),
  'quiz-olena': story("Оле́на п'є во́ду.", 'Olena’s drinking water.'),
  'quiz-cat': story('Кіт їсть ри́бу.', 'The cat’s eating the fish.'),
  'quiz-kasha': story('Ка́ша ду́же смачна́!', 'The porridge is very tasty!'),
  'gap-ty': story('Ти їси́ ри́бу?', 'Are you eating fish?'),
  'gap-olena': story('Оле́на їсть борщ.', 'Olena’s eating borshch.'),
  'gap-my': story('Ми їмо́ ри́бу.', 'We’re eating fish.'),
  'gap-vy': story('Ви їсте́ ка́шу?', 'Are you eating porridge?'),
  'gap-vony': story('Вони́ їдя́ть сала́т.', 'They’re eating salad.'),
  'glass-ty': story("Ти п'єш ка́ву?", 'Are you drinking coffee?'),
  'glass-marko': story("Марко́ п'є молоко́.", 'Marko’s drinking milk.'),
  'glass-vy': story("Ви п'єте́ кака́о?", 'Are you drinking cocoa?'),
  'glass-children': story("Ді́ти п'ють сік.", 'The children are drinking juice.'),
  'form-fish': story('Ри́ба ду́же смачна́.', 'The fish is very tasty.'),
  'form-water': story("Марко́ п'є во́ду.", 'Marko’s drinking water.'),
  'form-this': story('Це карто́пля.', 'These are potatoes.'),
  'form-we': story('Ми їмо́ карто́плю.', 'We’re eating potatoes.'),
  'form-like': story('Мені́ подо́бається ка́ша.', 'I like the porridge.'),
  // Captions
  'older-sister': story('ста́рша сестра́', 'older sister'),
  'her-parents': story('її́ батьки́', 'her parents'),
  'marko-hrechka': story('Марко́ їсть ка́шу. Це гре́чка.', 'Marko’s eating porridge. It’s buckwheat.'),
  'likes-salo': story('Діду́сь лю́бить са́ло.', 'Grandfather likes salo.'),
  'pizza-mushroom': story('Це пі́ца, а це гриб.', 'This is pizza, and this is a mushroom.'),
  'cat-says': story('Мені́ подо́бається ри́ба, але́ вона́ соло́на.', 'I like the fish, but it’s salty.'),
  'her-soup': story('Її́ улю́блений суп — борщ.', 'Her favourite soup is borshch.'),
  // Supper at Uncle Petro’s
  'supper-ostap': story('Діду́сь їсть борщ.', 'Grandfather’s eating borshch.'),
  'supper-petro': story('Дя́дько Петро́ й ті́тка О́льга їдя́ть варе́ники.', 'Uncle Petro and Aunt Olha are eating varenyky.'),
  'supper-anna': story('Ї́хня до́нька А́нна не їсть ри́бу.', 'Their daughter Anna doesn’t eat fish.'),
  'supper-potatoes': story('Вона́ їсть карто́плю і сала́т.', 'She’s eating potatoes and salad.'),
  'supper-tea': story("Вони́ п'ють чай.", 'They’re drinking tea.'),
  'supper-sugar': story('Без цу́кру? Ні, з цу́кром!', 'Without sugar? No, with sugar!'),
  'dessert-all': story('торт, моро́зиво, шокола́д і цуке́рки', 'cake, ice cream, chocolate and sweets'),
  'dessert-cake': story('Чудо́вий торт! Він соло́дкий.', 'A wonderful cake! It’s sweet.'),
  'dessert-parents': story("Ді́ти лю́блять цуке́рки, а батьки́ п'ють ка́ву.", 'Children like sweets, and parents drink coffee.'),

  yisty: food('ї́сти', 'to eat'),
  pyty: food('пи́ти', 'to drink'),
  ryba: food('ри́ба', 'fish'),
  kasha: food('ка́ша', 'porridge'),
  sup: food('суп', 'soup'),
  rys: food('рис', 'rice'),
  kartoplia: food('карто́пля', 'potatoes'),
  salat: food('сала́т', 'salad'),
  varenyk: shtooka('варе́ник', 'a dumpling'),
  kurka: food('ку́рка', 'chicken'),
  salo: shtooka('са́ло', 'salo'),
  makarony: shtooka('макаро́ни', 'pasta'),
  pitsa: food('пі́ца', 'pizza'),
  hryb: shtooka('гриб', 'mushroom'),
  hrechka: shtooka('гре́чка', 'buckwheat'),
  chy: shtooka('чи', 'or'),

  batky: ohoiko('батьки́', 'parents', 'ph-children'),
  sestra: ohoiko('сестра́', 'sister'),
  batko: ohoiko('ба́тько', 'father'),
  didus: ohoiko('діду́сь', 'grandfather'),
  donka: shtooka('до́нька', 'daughter'),
  titka: ohoiko('ті́тка', 'aunt'),
  diadko: ohoiko('дя́дько', 'uncle'),
  dytyna: ohoiko('дити́на', 'child'),
  dity: ohoiko('ді́ти', 'children'),
  starshyi: shtooka('ста́рший', 'older'),
  yii: ohoiko('її́', 'her'),
  vony: ohoiko('вони́', 'they'),
  kava: food('ка́ва', 'coffee'),
  chai: food('чай', 'tea'),
  moloko: food('молоко́', 'milk'),
  voda: food('вода́', 'water'),
  sik: food('сік', 'juice'),
  tsukor: shtooka('цу́кор', 'sugar'),
  borshch: ohoiko('борщ', 'borshch', 'ukrainian-national-symbols'),
  ale: shtooka('але́', 'but'),
  liubyty: shtooka('люби́ти', 'to like, to love'),
  podobatysia: shtooka('подо́батися', 'to be pleasing'),
  uliublenyi: shtooka('улю́блений', 'favourite'),
  chudovyi: shtooka('чудо́вий', 'wonderful'),
  solodkyi: ohoiko('соло́дкий', 'sweet'),
  solonyi: ohoiko('соло́ний', 'salty'),
  tort: ohoiko('торт', 'cake'),
  shokolad: shtooka('шокола́д', 'chocolate'),
  morozyvo: shtooka('моро́зиво', 'ice cream'),
  tsukerka: shtooka('цуке́рка', 'a sweet'),
};
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/lesson-29/${key}.mp3` });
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
/** A plate card: Hanna’s question plays, and the model answer follows the choice. */
const plateCard = (question: string, picture: LessonPicture, model: Key, asked: Key, options: [text: string, why: string][]) => ({
  ...ask(question, model, options, picture), host: { kind: 'audio', label: 'Hanna', url: sound(asked).url },
});
const anagram = (key: Key, scrambled: string) => ({
  scrambled, answer: bare(uk(key)), hint: recordings[key].en, explanation: `${uk(key)} means “${recordings[key].en}”.`, sound: sound(key),
});
const relatives: [Key, right: string, why: string][] = [
  ['batky', 'Bohdan and Mariia together, for Olena', 'Two people in one photo, so it’s “parents”.'],
  ['sestra', 'Olena, for Marko', 'Marko and Olena have the same parents.'],
  ['batko', 'Bohdan, for Olena and Marko', 'He’s their father.'],
  ['didus', 'Ostap, for Olena', 'He’s her grandfather. Nobody else in the family has a beard like that.'],
  ['donka', 'Anna, for Petro and Olha', 'She’s their daughter.'],
  ['titka', 'Olha, for Olena', 'Olha is married to Uncle Petro, so she’s Olena’s aunt.'],
];
const accusative = {
  'It changes': [
    ['ryba', 'ри́ба is feminine and ends in а, so the line has ри́бу.'], ['kasha', 'ка́ша is feminine and ends in а, so the line has ка́шу.'],
    ['kartoplia', 'карто́пля is feminine and ends in я, so the line has карто́плю.'], ['kurka', 'ку́рка is feminine and ends in а, so the line has ку́рку.'],
    ['voda', 'вода́ is feminine and ends in а, so the line has во́ду.'],
  ],
  'It stays the same': [
    ['salat', 'сала́т is masculine and names a thing.'], ['sup', 'суп is masculine and names a thing.'], ['rys', 'рис is masculine and names a thing.'],
    ['moloko', 'молоко́ is neuter.'], ['morozyvo', 'моро́зиво is neuter.'],
  ],
} satisfies Record<string, [Key, string][]>;
const sorted = Object.values(accusative).flat().map(([key]) => key as Key);
const secondCall: [string, Key][] = [['Hanna', 'call-eat'], ['You', 'you-kasha'], ['Hanna', 'call-borshch'], ['You', 'you-love'], ['Hanna', 'call-drink'], ['You', 'you-coffee'], ['Hanna', 'call-cat'], ['You', 'you-cat']];
const links = (voice: string) => new Intl.ListFormat('en-GB').format(keys.filter(key => recordings[key].voice === voice).map(key => `[${uk(key)}](${recordings[key].source})`));

export const lesson: Lesson = {
  number: 29,
  title: 'What are we eating?',
  subtitle: 'A full report from the dinner table',
  description: 'Say what you and the people around you are eating and drinking, and ask somebody the same on the phone.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'Bohdan is telling Hanna what everybody’s eating. He hasn’t looked at his own plate for a minute. Marko has.',
    text: [
      'It’s dinner time, and Olena’s grandmother is on the phone. She wants a full report, plate by plate. When she gets to the cat, the report changes.',
      'By the end of the lesson, you’ll be able to say what you and the people around you are eating and drinking, and ask somebody the same on the phone. You’ll also write two lines about your own plate, so a pen and paper will be useful.',
    ],
  },
  parts: [
    { id: 'table', title: 'Who’s at the table? Ба́тько, до́нька, діду́сь', blocks: [
      { p: 'Mariia is out this evening, so Bohdan is in charge of dinner. Olena’s grandmother Hanna is at home, with six framed photos on her kitchen wall and a phone in her hand. Whose dinner should she worry about first?' },
      { scene: photos },
      { p: 'You met these people when Olena opened the family album. Bohdan is “father” to one person and “husband” to another, so in the exercise it matters who’s looking at the photo.' },
      { exercise: {
        kind: 'match', name: 'Six photos on the wall', instruction: 'Say each word aloud and match it to the photo and the person looking at it.',
        pairs: relatives.map(([key, right, why]) => ({ left: uk(key), right, why })), sounds: urls(...relatives.map(([key]) => key)),
      } },
      { p: 'There are two more on Hanna’s fridge, each with a caption. The first is there for Marko, who’s peeping in from the corner. In the second, **її́** (“her”) means Olena’s.' },
      { pictures: [captioned(captionPhotos.sister, 'older-sister'), captioned(captionPhotos.parents, 'her-parents')] },
      { p: 'So with Mariia out, there are three people at the table this evening. And one cat under it.' },
    ] },
    { id: 'main-text', title: 'Hanna rings at dinner time: Що ви їсте́?', blocks: [
      { p: 'There’s something different in front of everybody tonight. Which of these would you choose?' },
      { pictures: [captioned(plates.fish, 'eat-fish'), captioned(plates.kasha, 'eat-kasha'), captioned(plates.salad, 'eat-salad'), captioned(plates.water, 'drink-water')] },
      { p: 'The phone rings. In Hanna’s first question, **ви** means everybody in the house. When she wants to know about Bohdan alone, she says **ти**, and he says **ти** to her as well.' },
      { scene: before },
      { p: 'On the first listen, your eyes can stay on the picture. Whose plate is Bohdan talking about each time?' },
      { table: [turn('Hanna', 'hanna-hello'), turn('Bohdan', 'bohdan-fish'), turn('Hanna', 'hanna-olena'), turn('Bohdan', 'bohdan-olena'), turn('Hanna', 'hanna-cat'), turn('Bohdan', 'bohdan-cat')] },
      { p: 'Before that last answer, Bohdan stops for a moment. He has looked down at last.' },
      { scene: after },
      { table: [turn('Hanna', 'hanna-you'), turn('Bohdan', 'bohdan-kasha'), turn('Hanna', 'hanna-tasty'), turn('Bohdan', 'bohdan-very'), turn('Hanna', 'hanna-we')] },
      { p: 'Bohdan has helped himself to Marko’s porridge and carries on as if nothing had happened. He doesn’t say whose fish it was. Has Hanna guessed?' },
      { p: 'His last question is for two people, Hanna and Ostap, so she answers for both of them.' },
      { p: 'After the call, Marko goes back for a second helping, and Olena would like a bowl too. What’s left in the pot?' },
      { scene: emptyPot },
      { p: 'One spoon. Only the cat has had enough.' },
      { exercise: {
        kind: 'quiz', name: 'What does Hanna know now?', instruction: 'Cover the pictures and the conversation. Answer from memory and say the answer aloud.',
        questions: [
          ask('What’s Marko eating?', 'quiz-marko', [
            [uk('quiz-marko'), 'Bohdan tells Hanna about it in his first answer.'], ['Марко́ їсть ри́бу.', 'The fish was on Bohdan’s plate.'], ['Марко́ їсть сала́т.', 'That’s what Olena is eating.'],
          ]),
          ask('What’s Olena drinking?', 'quiz-olena', [
            [uk('quiz-olena'), 'The glass stands next to her salad.'], ["Оле́на п'є чай.", 'Hanna and Ostap are the ones with tea.'], ["Оле́на п'є молоко́.", 'Nobody has mentioned milk.'],
          ]),
          ask('Who’s eating the fish at the end?', 'quiz-cat', [
            [uk('quiz-cat'), 'It took him one phone call.'], [`Марко́ їсть ри́бу.`, 'He saw it happen, but he has only had porridge.'], ['Оле́на їсть ри́бу.', 'She has kept to her salad.'],
          ]),
          ask('What does Bohdan say about the porridge?', 'quiz-kasha', [
            [uk('quiz-kasha'), 'It was very tasty, and it’s the only dinner he has left.'], ['Ка́ша ду́же соло́на!', 'He says nothing about salt.'], ['Ка́ша не ду́же смачна́.', 'He would hardly say that with his mouth full.'],
          ]),
        ],
      } },
    ] },
    { id: 'verbs', title: 'I eat, you eat: Ї́сти й пи́ти', blocks: [
      { p: 'All of Hanna’s questions come down to two verbs, {yisty} (“to eat”) and {pyty} (“to drink”). **Я їм** can mean both “I eat” and “I’m eating”.' },
      { p: 'Four of the six forms of **ї́сти** were in the call. Here they all are, each in a whole line.' },
      { head: ['One person', 'More than one'], table: [['{eat-fish}', '{yisty-my}'], ['{yisty-ty}', '{yisty-vy}'], ['{yisty-vona}', '{yisty-vony}']] },
      { p: 'These endings don’t follow the verbs you know, so it helps to learn each form with its food. The four longer ones, **їси́**, **їмо́**, **їсте́** and **їдя́ть**, all have the stress at the end.' },
      { p: 'You can say **він** or a name in place of **вона́**. And as always, **ви** is for several people or for one person you’re polite to.' },
      { exercise: {
        kind: 'quiz', name: 'Six people eating', instruction: 'Cover the table. Say the whole line, then choose the missing word.',
        questions: [
          ask('**Я ___ сала́т.**', 'eat-salad', [['їм', 'With я it’s the shortest form.'], ['їсть', 'That goes with one other person.'], ['їси́', 'That goes with ти.']]),
          ask('**Ти ___ ри́бу?**', 'gap-ty', [['їси́', 'This is how you ask a friend.'], ['їм', 'That goes with я.'], ['їсте́', 'That goes with ви.']]),
          ask('**Оле́на ___ борщ.**', 'gap-olena', [['їсть', 'Olena is one other person, like вона́.'], ['їм', 'That goes with я.'], ['їдя́ть', 'That goes with several other people.']]),
          ask('**Ми ___ ри́бу.**', 'gap-my', [['їмо́', 'Both ми and їмо́ have an м.'], ['їм', 'That goes with я alone.'], ['їсте́', 'That goes with ви.']]),
          ask('**Ви ___ ка́шу?**', 'gap-vy', [['їсте́', 'Hanna’s first question had the same form.'], ['їси́', 'That goes with ти.'], ['їмо́', 'That goes with ми.']]),
          ask('**Вони́ ___ сала́т.**', 'gap-vony', [['їдя́ть', 'Several other people are eating here.'], ['їсть', 'That goes with one other person.'], ['їмо́', 'That goes with ми.']]),
        ],
      } },
      { heading: 'What’s in the glass? Чай, ка́ва, сік' },
      { p: 'Three forms of **пи́ти** were in the call or beside the glass of water. Here’s the whole set.' },
      { head: ['One person', 'More than one'], table: [['{pyty-ya}', '{pyty-my}'], ['{pyty-ty}', '{pyty-vy}'], ['{pyty-vin}', '{pyty-vony}']] },
      { p: "All six begin with **п'**. The apostrophe keeps **п** hard, and **ю** and **є** after it start with the sound of **й**. The letter **ї** always starts with it, with or without an apostrophe." },
      { p: "Again the stress moves to the end in **п'ємо́** and **п'єте́**." },
      { exercise: {
        kind: 'quiz', name: 'Six people drinking', instruction: 'Cover both tables and your earlier answers. Say the whole line, then choose the missing word.',
        questions: [
          ask('**Я ___ чай.**', 'pyty-ya', [["п'ю", 'With я the word ends in ю.'], ["п'є", 'That goes with one other person.'], ["п'ють", 'That goes with several other people.']]),
          ask('**Ти ___ ка́ву?**', 'glass-ty', [["п'єш", 'With ти the word ends in ш.'], ["п'ю", 'That goes with я.'], ["п'єте́", 'That goes with ви.']]),
          ask('**Марко́ ___ молоко́.**', 'glass-marko', [["п'є", 'Marko is one other person, like він.'], ["п'ю", 'That goes with я.'], ["п'ють", 'That goes with several other people.']]),
          ask('**Ми ___ компо́т.**', 'pyty-my', [["п'ємо́", 'With ми it ends like їмо́.'], ["п'є", 'That goes with one other person.'], ["п'єте́", 'That goes with ви.']]),
          ask('**Ви ___ кака́о?**', 'glass-vy', [["п'єте́", 'With ви it ends like їсте́.'], ["п'єш", 'That goes with ти.'], ["п'ють", 'That goes with several other people.']]),
          ask('**Ді́ти ___ сік.**', 'glass-children', [["п'ють", 'The children are several people, like вони́.'], ["п'є", 'That goes with one other person.'], ["п'ємо́", 'That goes with ми.']]),
        ],
      } },
      { p: 'If there’s a cup beside you right now, what would you tell Hanna about it?' },
    ] },
    { id: 'fish', title: 'Fish on the plate: Ри́ба чи ри́бу?', blocks: [
      { p: 'Hanna knew about the fish before she rang. She had sent it over herself, in a blue bag.' },
      { pictures: [captioned(bag, 'ryba'), captioned(plates.fish, 'eat-fish')] },
      { p: 'The bag says **ри́ба**. On the plate it has become **ри́бу**. What has changed? You’ve already met porridge, water and coffee with the same new ending.' },
      { p: 'Here are six more things that might turn up on the table.' },
      { words: (['sup', 'rys', 'kartoplia', 'kurka', 'varenyk', 'makarony'] as const).map(key => ({ ...cards(key)[0], image: icons[key] })) },
      { p: '**Ку́рка** is also the word for a hen. **Карто́пля** can be one potato or a whole pot of them. Now the word from the dictionary can stand beside the line from the table.' },
      { head: ['It changes', 'What you say'], table: [['{ryba}', '{eat-fish}'], ['{kasha}', '{eat-kasha}'], ['{voda}', '{drink-water}'], ['{kartoplia}', '{eat-potatoes}']] },
      { head: ['It stays the same', 'What you say'], table: [['{salat}', '{eat-salad}'], ['{chai}', '{pyty-ya}'], ['{moloko}', '{drink-milk}'], ['{makarony}', '{eat-pasta}']] },
      { p: 'The form for what you eat or drink is called the **accusative**. A feminine word for one thing changes, **а** to **у** and **я** to **ю**. When they name things, masculine and neuter words stay as they are.' },
      { p: `Words for several things stay the same too. One dumpling is **варе́ник**, and nobody stops at one. ${quoted('eat-varenyky')} **Макаро́ни** never comes as just one.` },
      { p: `You’ve used the accusative in the last two lessons without its name. ${quoted('coffee-please')} ${quoted('love-coffee')} It works the same way after “eat”, “drink” and “like”.` },
      { p: `And when nobody’s doing anything to the food? ${quoted('kasha-tasty')} The porridge is the subject here, so it keeps its **а**. After **Мені́ подо́бається** the food is the subject too.` },
      { p: 'The rule here is for food and drink. People and animals have a surprise of their own, and it can wait. So can **а** at the end of a word that isn’t feminine. You’ll meet one in the next lesson.' },
      { exercise: {
        kind: 'sort', name: 'Changed or unchanged?', instruction: 'Cover the pictures and tables. Say each word, then say that you’re eating or drinking it. Does the word change in the accusative?',
        groups: Object.fromEntries(Object.entries(accusative).map(([group, items]) => [group, items.map(([key, why]) => ({ text: uk(key as Key), why }))])),
        sounds: urls(...sorted),
      } },
      { exercise: {
        kind: 'quiz', name: 'Eaten or just talked about?', instruction: 'Keep the tables covered. Read the whole line, choose the form that fits and say it aloud.',
        questions: [
          ask('**Я їм ___.**', 'eat-fish', [['ри́бу', 'This is what you’re eating, so it’s the accusative.'], ['ри́ба', 'That’s the word on the bag.']]),
          ask('**___ ду́же смачна́.**', 'form-fish', [['Ри́ба', 'The fish is the subject, so it keeps its а.'], ['Ри́бу', 'Nobody’s eating the fish in this line. It’s only being praised.']]),
          ask("**Марко́ п'є ___.**", 'form-water', [['во́ду', 'This is what he’s drinking. The stress moves to о.'], ['вода́', 'That’s the dictionary form. After “drinks” it changes.']]),
          ask('**Це ___.**', 'form-this', [['карто́пля', 'After це you simply name the thing.'], ['карто́плю', 'That form needs somebody who’s eating.']]),
          ask('**Ми їмо́ ___.**', 'form-we', [['карто́плю', 'This is what we’re eating, so я becomes ю.'], ['карто́пля', 'That’s the dictionary form. After “eat” it changes.']]),
          ask('**Мені́ подо́бається ___.**', 'form-like', [['ка́ша', 'The porridge does the pleasing, so it’s the subject.'], ['ка́шу', 'That would fit after Я люблю́.']]),
        ],
      } },
      { heading: 'Four favourites: Гре́чка, са́ло, пі́ца, ри́ба' },
      { p: 'What does everybody in this family go back for? The cat has an opinion too.' },
      { pictures: [captioned(buckwheat, 'marko-hrechka'), captioned(onBread, 'likes-salo'), captioned(slicePrint, 'pizza-mushroom'), captioned(catSays, 'cat-says')] },
      { p: 'Buckwheat, {hrechka}, is one of the most common side dishes at home, and with a spoonful of butter it’s a dinner of its own. **Ка́ша** is a wider word than “porridge”. It covers buckwheat and other cooked grains. {salo} is cured pork fat. People slice it thin and eat it on dark bread.' },
    ] },
    { id: 'supper', title: 'Supper at Uncle Petro’s: Чай без цу́кру?', blocks: [
      { p: 'Last night Ostap had supper at Petro and Olha’s. When he came home, he told Hanna that he takes his tea without sugar these days. This morning Denys sent her a photo of the table.' },
      { scene: supper },
      { p: 'What’s in the little blue bowl beside Ostap?' },
      { table: (['supper-ostap', 'supper-petro', 'supper-anna', 'supper-potatoes', 'supper-tea', 'supper-sugar'] as const).map(key => [`{${key}}`, recordings[key].en]) },
      { p: 'Hanna has put the photo on the fridge, where Ostap will see it every time he wants milk.' },
      { p: 'Denys took a few more pictures after supper.' },
      { pictures: [captioned(dessert, 'dessert-all'), captioned(cakePrint, 'dessert-cake')] },
      { p: 'And here’s how a family evening usually ends, at Petro’s and everywhere else.' },
      { pictures: [captioned(sweetsAndCoffee, 'dessert-parents')] },
    ] },
    { id: 'hand', title: 'Your plate by hand: Я їм…', blocks: [
      { p: "Mariia likes to know who had what, so there’s a notepad by the stove. Bohdan wrote his two lines just before the phone rang. *Я їм рибу. Я п'ю воду.* At the time, both were true." },
      { scene: ruled('Я їм рибу.', "Я п'ю воду.") },
      { p: "In *їм* the pen writes the whole word first and adds the two dots at the end. In *п'ю* it lifts after *п*. The apostrophe stands high between the two letters, and then *ю* begins." },
      { p: 'Once you’ve copied both lines, what would the notepad say about you? For the next two, the truth about your own table today is best. If it’s empty, the pictures in the next part will give you ideas.' },
    ] },
    { id: 'call', title: 'Hanna rings you: А що ти п’єш?'.replaceAll('п’', "п'"), blocks: [
      { p: 'Hanna has finished with Bohdan. Now your phone rings.' },
      { scene: hannaCalls },
      { p: `She has poured herself some tea and served herself a big bowl. ${quoted('her-soup')} You’ve got porridge and coffee with milk. She says **ти** to you, and you say **ви** to her.` },
      { exercise: {
        kind: 'talk', name: 'Your turn on the phone', instruction: 'Play the whole call once. Then cover your own lines. Say each one aloud before you play it and compare.',
        exchanges: secondCall.map(([speaker, key]) => ({ speaker, text: uk(key), translationEn: recordings[key].en, audioUrl: sound(key).url })),
      } },
      { p: 'Hanna believes in second opinions. She rings again tomorrow, and the day after, and the day after that.' },
      { exercise: {
        kind: 'quiz', name: 'Three more calls', instruction: 'Cover the conversation. Play Hanna’s question, look at the table and answer aloud with both the food and the drink. Then choose the line that says the same.',
        questions: [
          plateCard('Tomorrow', tables.fish, 'card-fish', 'call-eat', [
            [uk('card-fish'), 'Fish and a glass of water. The cat isn’t invited.'], ["Я їм ри́бу і п'ю чай.", 'The fish is right, but there’s no tea on the table.'], ["Я їм ка́шу і п'ю во́ду.", 'The water is right, but there’s no porridge on the table.'],
          ]),
          plateCard('The day after', tables.soup, 'card-soup', 'call-eat', [
            [uk('card-soup'), 'Neither word changes here, because both are masculine.'], ["Я їм суп і п'ю ка́ву.", 'The soup is right, but there’s a tea bag in the glass.'], ["Я їм сала́т і п'ю чай.", 'The tea is right, but you’d need a spoon for this dish.'],
          ]),
          plateCard('The day after that', tables.chicken, 'card-chicken', 'call-eat', [
            [uk('card-chicken'), 'Only the chicken changes. Rice and juice stay the same.'], ["Я їм ку́рку й сала́т і п'ю сік.", 'The chicken and the juice are right, but there’s nothing green on the plate.'], ["Я їм ри́бу й рис і п'ю сік.", 'The rice and the juice are right, but that’s no fish.'],
          ]),
        ],
      } },
      { p: 'Between two foods you can use **і** or, after a vowel, the shorter **й**.' },
      { heading: 'And what’s really on your plate? Ка́ша, суп, сала́т' },
      { p: 'Now for the truth. What are you having today, or what would you like to have? Any of these is a right answer. The fish has gone, and you know where.' },
      { pictures: [
        captioned(menu.kasha, 'eat-kasha'), captioned(menu.soup, 'eat-soup'), captioned(menu.salad, 'eat-salad'), captioned(menu.chicken, 'eat-chicken'),
        captioned(menu.rice, 'eat-rice'), captioned(menu.potatoes, 'eat-potatoes'), captioned(menu.pasta, 'eat-pasta'), captioned(menu.varenyky, 'eat-varenyky'),
        captioned(menu.ice, 'eat-ice'), captioned(menu.water, 'drink-water'), captioned(menu.tea, 'pyty-ya'), captioned(menu.milk, 'drink-milk'),
      ] },
      { p: `With a partner, one of you can be Hanna and ask about the food, the drink and the cat. On your own, you can play her two questions and answer both. ${quoted('call-eat')} ${quoted('call-drink')}` },
      { p: 'And if you ask a friend the same tonight, you’ll need only those two lines. Friends rarely ask for a full report on the cat.' },
    ] },
    { id: 'words', title: 'Words for the kitchen: Ка́ша, суп, рис', blocks: [
      { heading: 'To use' },
      { list: cards('yisty', 'pyty') },
      { words: (['ryba', 'kasha', 'sup', 'rys', 'kartoplia', 'salat', 'varenyk', 'kurka'] as const).map(key => ({ ...cards(key)[0], image: icons[key] })) },
      { heading: 'To understand' },
      { words: (['salo', 'makarony', 'pitsa', 'hryb', 'hrechka'] as const).map(key => ({ ...cards(key)[0], image: icons[key] })) },
      { heading: 'From earlier lessons' },
      { list: cards('batky', 'batko', 'sestra', 'didus', 'donka', 'diadko', 'titka', 'dytyna', 'dity', 'starshyi', 'yii', 'vony', 'kava', 'chai', 'moloko', 'voda', 'sik', 'tsukor', 'borshch', 'tort', 'shokolad', 'morozyvo', 'tsukerka', 'solodkyi', 'solonyi', 'chudovyi', 'uliublenyi', 'liubyty', 'podobatysia', 'ale', 'chy') },
      { exercise: {
        kind: 'anagram', name: 'Letters in the soup', instruction: 'Cover the word lists. Read the English word, say the Ukrainian one aloud and spell it.',
        items: [anagram('kartoplia', 'п о я к т а л р'), anagram('varenyk', 'н к а р и в е'), anagram('kurka', 'к а у к р')],
      } },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads ${links('anna')}.`,
      `Halia Raptova reads ${links('halia')}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). We trimmed the human recordings and adjusted their volume.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'Learn Ukrainian drew the pictures and the handwriting. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
