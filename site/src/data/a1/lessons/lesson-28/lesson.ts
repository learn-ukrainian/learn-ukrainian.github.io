import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { atTea, biscuits, chocolate, dessert, drink, favourites, joined, places, portraits } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-food') =>
  ({ uk, en, voice: 'anna', source: anna + page + '/' });
const shtooka = (uk: string, en: string) =>
  ({ uk, en, voice: 'halia', source: 'https://commons.wikimedia.org/wiki/File:Uk-' + bare(uk) + '.ogg' });
const line = (voice: 'Leda' | 'Zephyr' | 'Puck') => (uk: string, en: string) =>
  ({ uk, en, voice: 'computer-' + voice, source: google });
const mariia = line('Leda');
const nina = line('Zephyr');
const bohdan = line('Puck');
const you = line('Puck');
const story = line('Leda');

export const recordings = {
  voda: ohoiko('вода́', 'water'),
  moloko: ohoiko('молоко́', 'milk'),
  kakao: shtooka('кака́о', 'cocoa'),
  kompot: shtooka('компо́т', 'fruit drink'),
  pyvo: shtooka('пи́во', 'beer'),
  vyno: shtooka('вино́', 'wine'),
  chai: ohoiko('чай', 'tea'),
  kava: ohoiko('ка́ва', 'coffee'),
  hariachyi: ohoiko('гаря́чий', 'hot'),
  kholodnyi: ohoiko('холо́дний', 'cold'),
  'bez-tsukru': ohoiko('без цу́кру', 'without sugar'),
  liubyty: shtooka('люби́ти', 'to like'),
  podobatysia: shtooka('подо́батися', 'to be pleasing'),
  ale: shtooka('але́', 'but'),
  shokolad: shtooka('шокола́д', 'chocolate'),
  morozyvo: shtooka('моро́зиво', 'ice cream'),
  tort: ohoiko('торт', 'cake'),
  solodkyi: ohoiko('соло́дкий', 'sweet'),
  uliublenyi: shtooka('улю́блений', 'favourite'),
  tsukerka: shtooka('цуке́рка', 'a sweet'),
  chudovyi: shtooka('чудо́вий', 'wonderful'),
  pechyvo: ohoiko('пе́чиво', 'biscuits'),
  desert: ohoiko('десе́рт', 'dessert'),
  solonyi: ohoiko('соло́ний', 'salty'),
  zovsim: shtooka('зо́всім', 'completely'),
  smak: shtooka('смак', 'taste'),
  meni: ohoiko('Мені́ подо́бається', 'I like', 'ph-essential'),
  tobi: ohoiko('Тобі́ подо́бається', 'you like (a friend)', 'ph-essential'),
  vam: ohoiko('Вам подо́бається', 'you like (polite or plural)', 'ph-essential'),

  joinQuestion: story('І чи але́?', 'And or but?'),
  offer: mariia('Чудо́вий торт, Ні́но! Ти лю́биш ка́ву чи чай?', 'Wonderful cake, Nina! Do you like coffee or tea?'),
  preference: nina('Я люблю́ ка́ву. А ви?', 'I like coffee. And you?'),
  teaOnly: mariia('Я люблю́ чай, але́ не люблю́ ка́ву.', 'I like tea, but I don’t like coffee.'),
  slice: nina('Па́не Богда́не, торт?', 'Mr Bohdan, some cake?'),
  decline: bohdan('Дя́кую, ні. Я не люблю́ соло́дке.', 'No, thank you. I don’t like sweet things.'),
  howIsIt: nina('Вам подо́бається торт?', 'Do you like the cake?'),
  another: bohdan('Мені́ ду́же подо́бається! Він соло́дкий, але́ чудо́вий. Ще, будь ла́ска!', 'I really like it! It’s sweet, but wonderful. More, please!'),
  more: mariia('Ще?', 'More?'),
  yes: bohdan('Звича́йно!', 'Of course!'),
  yourTea: mariia('Ось твій чай.', 'Here’s your tea.'),
  music: mariia('Мені́ подо́бається му́зика.', 'I like the music.'),
  cat: story('Кіт ду́же акти́вний.', 'The cat is very active.'),
  salt: story('Пе́чиво не соло́дке, а соло́не.', 'The biscuits aren’t sweet. They’re salty.'),
  wrapper: story('Чудо́вий смак!', 'Wonderful taste!'),
  ninaLikes: story('Ні́на лю́бить ка́ву.', 'Nina likes coffee.'),
  mariiaLikes: story('Марі́я лю́бить чай.', 'Mariia likes tea.'),
  children: story('Ді́ти лю́блять цуке́рки.', 'The children like sweets.'),
  artist: story('Марко́ малю́є торт.', 'Marko is drawing the cake.'),
  tea: story('Я люблю́ чай.', 'I like tea.'),
  friendCoffee: story('Ти лю́биш ка́ву?', 'Do you like coffee?'),
  politeTea: story('Ви лю́бите чай?', 'Do you like tea?'),
  noCoffee: story('Я не люблю́ ка́ву.', 'I don’t like coffee.'),
  beer: story('Я зо́всім не люблю́ пи́во.', 'I don’t like beer at all.'),
  she: story('Вона́ лю́бить чай.', 'She likes tea.'),
  noSweets: story('Я не люблю́ соло́дке.', 'I don’t like sweet things.'),
  really: story('Мені́ ду́же подо́бається!', 'I really like it!'),
  cake: story('Я люблю́ торт.', 'I like cake.'),
  friendTea: story('Ти лю́биш чай?', 'Do you like tea?'),
  olenaLikes: story('Оле́на лю́бить шокола́д.', 'Olena likes chocolate.'),
  ice: story('Ді́ти лю́блять моро́зиво.', 'The children like ice cream.'),
  both: story('Я люблю́ ка́ву й чай.', 'I like coffee and tea.'),
  twoPeople: story('Я люблю́ чай, і Оле́на теж лю́бить чай.', 'I like tea, and Olena likes tea too.'),
  sideBySide: story('Ні́на лю́бить ка́ву, а Марі́я лю́бить чай.', 'Nina likes coffee, while Mariia likes tea.'),
  surprising: story('Торт соло́дкий, але́ чудо́вий.', 'The cake is sweet, but wonderful.'),
  twoViews: story('Ні́на лю́бить торт, але́ Богда́н не лю́бить соло́дке.', 'Nina likes cake, but Bohdan doesn’t like sweet things.'),
  twoDrinks: story('Я люблю́ чай і компо́т.', 'I like tea and the fruit drink.'),
  oneDessert: story('Я люблю́ торт, але́ не люблю́ шокола́д.', 'I like cake, but I don’t like chocolate.'),
  praise: story('Торт соло́дкий і смачни́й.', 'The cake is sweet and tasty.'),
  twoFans: story('Ні́на лю́бить торт, і Марко́ теж лю́бить торт.', 'Nina likes cake, and Marko likes cake too.'),
  wait: story('Чай смачни́й, але́ ду́же гаря́чий.', 'The tea is tasty, but very hot.'),
  coffee: story('Я люблю́ ка́ву.', 'I like coffee.'),
  pleasingCake: story('Мені́ подо́бається торт.', 'I like the cake.'),
  pleasingCoffee: story('Мені́ подо́бається ка́ва.', 'I like the coffee.'),
  askFriend: story('Тобі́ подо́бається торт?', 'Do you like the cake?'),
  myIce: story('Я люблю́ моро́зиво.', 'I like ice cream.'),
  jug: story('Мій улю́блений напі́й — компо́т.', 'My favourite drink is the fruit drink.'),
  cafe: story('Це його́ улю́блене кафе́.', 'This is his favourite café.'),
  restaurant: mariia('Це мій улю́блений рестора́н.', 'This is my favourite restaurant.'),
  favourite: story('Мій улю́блений десе́рт — торт.', 'My favourite dessert is cake.'),
  sweet: story('моя́ улю́блена цуке́рка', 'my favourite sweet'),
  favouriteIce: story('моє́ улю́блене моро́зиво', 'my favourite ice cream'),
  question: nina('Ти лю́биш шокола́д?', 'Do you like chocolate?'),
  back: you('Так, ду́же люблю́! А ти?', 'Yes, I really do! And you?'),
  instead: nina('Я люблю́ моро́зиво, але́ не люблю́ шокола́д.', 'I like ice cream, but I don’t like chocolate.'),
  mine: you('А мій улю́блений десе́рт — торт.', 'And my favourite dessert is cake.'),
  myCake: nina('Тобі́ подо́бається мій торт?', 'Do you like my cake?'),
  compliment: you('Так, мені́ ду́же подо́бається! Він чудо́вий.', 'Yes, I really like it! It’s wonderful.'),
};

type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/lesson-28/${key}.mp3` });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const turn = (speaker: string, key: Key) => [speaker, `{${key}}`, recordings[key].en];
const caption = (picture: LessonPicture, key: Key) =>
  ({ ...picture, caption: `{${key}} ${recordings[key].en}` });
const credit = (voice: string) => new Intl.ListFormat('en-GB').format(keys.filter(k => recordings[k].voice === voice)
  .map(k => `[${uk(k)}](${recordings[k].source})`));

function match(...items: [Key, string][]) {
  return {
    pairs: items.map(([key, why]) => ({ left: uk(key), right: recordings[key].en, why })),
    sounds: Object.fromEntries(items.map(([key]) => [uk(key), sound(key).url])),
  };
}

// A gap uses Quiz so that the completed line only plays after the learner has chosen.
function ask(question: string, key: Key, ...choices: [string, string][]) {
  return {
    question, options: choices.map(([text], i) => ({ text, correct: i === 0 })),
    optionWhy: choices.map(([, why]) => why), sounds: [sound(key)],
  };
}
const chat: [string, Key][] = [
  ['Nina', 'question'], ['You', 'back'], ['Nina', 'instead'],
  ['You', 'mine'], ['Nina', 'myCake'], ['You', 'compliment'],
];
const drinks = ['voda', 'moloko', 'kakao', 'kompot', 'pyvo', 'vyno'] as const;
const menu = ['chai', 'kava', 'moloko', 'shokolad', 'morozyvo', 'tort'] as const;

export const lesson: Lesson = {
  number: 28,
  title: 'I like it!',
  subtitle: 'Tea with Olena’s parents',
  description: 'Ask a friend or a host what they like, compare favourites and explain what you don’t like.',
  sounds: Object.fromEntries(keys.map(k => [k, sound(k)])),
  cover: {
    scene: atTea(true),
    lead: 'Nina has baked a cake for Olena’s parents. Before she leaves, she’d like to know whether to make it again.',
    text: [
      'How would you ask a friend if they like it? Would you ask an older guest the same way? You’ll try both questions and say what you like yourself.',
      'You’ll need a pen and a sheet of paper. Before each exercise you can slide the earlier examples and answers out of sight, or cover them with the paper. Once you’ve answered, you can have another look.',
    ],
  },
  parts: [
    { id: 'glasses', title: 'What’s in the glasses? Вода́, компо́т, кака́о', blocks: [
      { p: 'Nina is helping Mariia set the table. Which of these drinks did Nina first mistake for tea at the café?' },
      { pictures: drinks.map(k => caption(drink(k), k)) },
      { p: 'The dark red {kompot} is a fruit drink made by boiling fruit in water. Today it’s {kholodnyi} (cold). The tea is {hariachyi} (hot) and {bez-tsukru} (without sugar).' },
      { exercise: {
        kind: 'match', name: 'Six drinks for the table', instruction: 'Cover the captions. Say each drink aloud, tap to hear it and match it to its English name.',
        ...match(['kakao', 'The brown drink in the cup is cocoa.'], ['pyvo', 'The foam sits on top of the beer.'],
          ['voda', 'You can see straight through the water.'], ['vyno', 'The tall bottle holds the wine.'],
          ['moloko', 'The white drink is milk.'], ['kompot', 'The fruit gives this drink its colour.']),
      } },
    ] },
    { id: 'main-text', title: 'A cake for Olena’s parents. Чудо́вий торт!', blocks: [
      { p: 'Mariia cuts into the cake. She calls her daughter’s friend **Ні́но** and uses **ти**. Nina answers with a polite **ви**. What would Mariia pour for herself?' },
      { table: [turn('Mariia', 'offer'), turn('Nina', 'preference'), turn('Mariia', 'teaOnly'),
        turn('Nina', 'slice'), turn('Bohdan', 'decline')] },
      { p: 'Mariia has already put a slice in front of Bohdan. What do you think will be on his plate when Nina next looks over?' },
      { scene: atTea(false) },
      { p: 'Ten minutes later, a few crumbs. Nina has been waiting to ask one question.' },
      { table: [turn('Nina', 'howIsIt'), turn('Bohdan', 'another'), turn('Mariia', 'more'), turn('Bohdan', 'yes')] },
      { p: 'Mariia would pour herself tea. As for Nina, after a cup of coffee she’s ready for tea too.' },
      { table: [turn('Mariia', 'yourTea')] },
      { p: 'Bohdan’s **ще** means “more”. Mariia can turn that one word into a question just by raising her voice.' },
    ] },
    { id: 'tastes', title: 'Who likes what? Шокола́д, цуке́рки, моро́зиво', blocks: [
      { p: 'The music starts up in the kitchen. Mariia stops to listen. {music} “I like the music.” A paw reaches up towards the cream. {cat} “The cat is very active.”' },
      { p: 'What else is there for {desert} (dessert)? A bar of {shokolad} (chocolate), a bowl of {morozyvo} (ice cream) and one last {tsukerka} (sweet). The big words on the wrapper promise {wrapper} “Wonderful taste!” The last word, {smak}, means “taste”.' },
      { pictures: [chocolate, dessert] },
      { p: 'Marko tries the {pechyvo} (biscuits) first. Those white grains on top aren’t sugar.' },
      { pictures: [biscuits] },
      { p: '{salt} “The biscuits aren’t sweet. They’re salty.” Here **а** puts the two tastes side by side to correct a first impression. The dictionary gives {solodkyi} (sweet) and {solonyi} (salty). Both end in **е** with **пе́чиво**, which is one word for the whole lot.' },
      { exercise: {
        kind: 'match', name: 'Under the wrapping', instruction: 'Hide the examples above. Say each word before you match it to its meaning. Which word could describe the whole last course?',
        ...match(['smak', 'The wrapper promises a wonderful taste.'], ['pechyvo', 'These are the biscuits with salt on top.'],
          ['shokolad', 'This is what comes in a bar.'], ['desert', 'Dessert is the whole last course.'],
          ['tsukerka', 'One sweet has a wrapper of its own.'], ['morozyvo', 'The ice cream will melt if you leave it out.']),
      } },
      { heading: 'Four places at the table. Ді́ти і торт' },
      { p: 'One sweet is **цуке́рка**. Several are **цуке́рки**. You’ll see how the pair works in lesson 30. Marko wants his piece of cake to last, at least on paper.' },
      { pictures: [caption(portraits.nina, 'ninaLikes'), caption(portraits.mariia, 'mariiaLikes'),
        caption(portraits.children, 'children'), caption(portraits.marko, 'artist')] },
      { p: 'Which caption has two people doing the liking? You can hear it in the last part of **лю́блять**. With Nina alone or Mariia alone it’s **лю́бить**.' },
      { p: 'Bohdan’s **соло́дке** stood on its own. It means “sweet things”. Can you remember what he said about them before he tried the cake?' },
      { exercise: {
        kind: 'quiz', name: 'Before and after the first slice', instruction: 'Cover the conversation, captions and earlier answers. Choose the line that fits the story. Say it, then check it by ear.',
        questions: [
          ask('Who says “I like coffee” at the table?', 'ninaLikes',
            [uk('ninaLikes'), 'Nina names coffee when Mariia offers a choice.'],
            ['Марі́я лю́бить ка́ву.', 'Mariia says she doesn’t like coffee.'],
            ['Богда́н лю́бить ка́ву.', 'Bohdan gives no opinion on coffee.']),
          ask('Which drink does Mariia say she likes?', 'she',
            [uk('she'), 'Here “she” means Mariia. Tea is her first choice.'],
            ['Вона́ лю́бить ка́ву.', 'Coffee is the drink Mariia rules out.'],
            ['Вона́ лю́бить молоко́.', 'There’s milk on the table, but Mariia doesn’t say she likes it.']),
          ask('What reason does Bohdan give for saying no?', 'noSweets',
            [uk('noSweets'), 'He’s talking about sweet things in general.'],
            ['Я не люблю́ чай.', 'That would rule out tea. Nina has offered him cake.'],
            [uk('noCoffee'), 'It’s Mariia who says this about coffee.']),
          ask('What does Bohdan say when his plate is empty?', 'really',
            [uk('really'), 'He likes the cake enough to ask for more.'],
            ['Я не люблю́ торт.', 'This would mean he doesn’t like cake. He’s reaching for the knife.'],
            ['Дя́кую, ні.', 'He said that before he tried a slice.']),
        ],
      } },
      { heading: 'From me to you. Я і ти' },
      { p: 'The dictionary gives {liubyty} for “to like”. When it’s your turn to speak, the stress moves to the very end. {tea} “I like tea.” In a question to a friend, it moves to the front. {friendCoffee} “Do you like coffee?”' },
      { p: 'What if you’re asking Bohdan, or both parents at once? {politeTea} “Do you like tea?” With **ви**, the word **лю́бите** has an extra syllable compared with **лю́биш**.' },
      { p: 'You can turn down coffee with one small change. {noCoffee} “I don’t like coffee.” The **не** goes right before the verb. **Ка́ву** is the form you used to order coffee in lesson 27. You’ll find out why in the next lesson.' },
      { p: 'Here’s a stronger answer you might hear. {beer} “I don’t like beer at all.” Together, **зо́всім не** mean “not at all”.' },
      { exercise: {
        kind: 'quiz', name: 'Who’s speaking and who’s listening?', instruction: 'Hide the examples and your last answers. Look at the person before the gap. Say the whole line, then choose the missing word.',
        questions: [
          ask('You give your own answer. **Я ___ торт.**', 'cake',
            ['люблю́', 'You’re speaking for yourself. The last syllable takes the stress.'],
            ['лю́бить', 'This would tell us about one other person.'], ['лю́биш', 'This is for speaking to a friend.']),
          ask('You ask just one friend. **Ти ___ чай?**', 'friendTea',
            ['лю́биш', 'The ending in ш goes with the friend you’re asking.'],
            ['люблю́', 'That would go with “I”.'], ['лю́блять', 'This tells us about several other people.']),
          ask('You tell Nina about Olena. **Оле́на ___ шокола́д.**', 'olenaLikes',
            ['лю́бить', 'Olena is the one person you’re talking about.'],
            ['люблю́', 'This is how you speak about yourself.'], ['лю́блять', 'This is for more than one person doing the liking.']),
          ask('Both children agree. **Ді́ти ___ моро́зиво.**', 'ice',
            ['лю́блять', 'Both children like ice cream. Listen for the last syllable.'],
            ['лю́бить', 'This would fit one child.'], ['люблю́', 'That would be your own answer.']),
        ],
      } },
    ] },
    { id: 'join', title: 'Two thoughts in one line. І чи але́?', blocks: [
      { p: '{joinQuestion} “And or but?” Bohdan said the cake was sweet. After his first refusal, what would you have expected him to say next?' },
      { p: '{surprising} “The cake is sweet, but wonderful.” For Bohdan, sweetness was a reason to say no. His {ale} (“but”) is the moment Nina knows the cake was a success.' },
      { p: 'Suppose you’re fond of both drinks. {both} “I like coffee and tea.” Here **й** is a short way of saying **і** (“and”) after a vowel. There’s no comma between the two drinks.' },
      { p: 'A whole second thought can come along too. {twoPeople} “I like tea, and Olena likes tea too.” Each half could stand on its own. Here a comma comes before **і**.' },
      { p: 'What if you’re sorting out whose cup is whose? {sideBySide} “Nina likes coffee, while Mariia likes tea.” The **а** sets one person beside the other. In the line about the biscuits it set two tastes side by side.' },
      { p: 'Here’s the difficulty Nina faced before anyone tried the cake. {twoViews} “Nina likes cake, but Bohdan doesn’t like sweet things.” Now **але́** joins two whole thoughts. In these lines there’s a comma before **а** and before **але́**.' },
      { exercise: {
        kind: 'quiz', name: 'A second helping or a change of mind?', instruction: 'Hide the examples and earlier answers. The gap covers any comma too. Choose the word that gives the meaning in the clue. Then listen and say the line.',
        questions: [
          ask('Both drinks are favourites. **Я люблю́ чай ___ компо́т.**', 'twoDrinks',
            ['і', 'You’re adding a second drink to your list.'], ['але́', 'There’s no change of direction. You like both.']),
          ask('Yes to one dessert, no to the other. **Я люблю́ торт ___ не люблю́ шокола́д.**', 'oneDessert',
            ['але́', 'The second half turns from liking something to disliking it. A comma goes before але́.'],
            ['і', 'That would simply add a fact. You want to bring out the contrast.']),
          ask('You’re praising the cake twice. **Торт соло́дкий ___ смачни́й.**', 'praise',
            ['і', 'Both words are compliments here.'], ['але́', 'That would suggest one of the two qualities came as a surprise.']),
          ask('One more person shares Nina’s taste. **Ні́на лю́бить торт ___ Марко́ теж лю́бить торт.**', 'twoFans',
            ['і', 'You’re adding a whole thought about Marko. This time a comma comes before і.'],
            ['але́', 'That would make Marko’s agreement sound unexpected.']),
          ask('It tastes good. There’s a reason to wait before drinking it. **Чай смачни́й ___ ду́же гаря́чий.**', 'wait',
            ['але́', 'The heat is a drawback here. A comma comes before але́.'],
            ['і', 'This would list two qualities without bringing out the drawback.']),
        ],
      } },
      { heading: 'Two ways to like cake. Я і мені́' },
      { p: 'Nina asked {howIsIt} and Bohdan replied {really} The cake can do the work in this sentence. Word for word, it’s pleasing to him. The dictionary word for “to be pleasing” is {podobatysia}.' },
      { head: ['I do the liking', 'The thing pleases me'], table: [
        ['**Я люблю́ торт.**', '**Мені́ подо́бається торт.**'],
        ['**Я люблю́ ка́ву.**', '**Мені́ подо́бається ка́ва.**'],
      ] },
      { p: 'Both sides tell someone what you like. With cake, the last word stays the same. {cake} {pleasingCake}' },
      { p: 'Coffee lets you hear the difference. {coffee} {pleasingCoffee} On the left **я** is the subject, the one doing the liking, and you say **ка́ву**. On the right the coffee is the subject, so it keeps its dictionary form **ка́ва**. So the coffee is pleasing “to me”.' },
      { p: 'You’ve already used these words for people when giving ages in lesson 21. Here they start three ways of talking about one thing someone likes.' },
      { list: cards('meni', 'tobi', 'vam') },
      { p: 'For a friend you can ask {askFriend} “Do you like the cake?” To an older guest it’s {howIsIt} In both questions one cake is doing the pleasing.' },
      { exercise: {
        kind: 'quiz', name: 'Who does the liking?', instruction: 'Hide the table and your earlier answers. Choose the word that fits this way of saying it. After each choice, say the whole sentence with the recording.',
        questions: [
          ask('You say the coffee is pleasing to you. **Мені́ подо́бається ___.**', 'pleasingCoffee',
            ['ка́ва', 'The coffee does the pleasing, so it keeps its dictionary form.'], ['ка́ву', 'This is the form for coffee when you do the liking.']),
          ask('You’re doing the liking. **Я люблю́ ___.**', 'coffee',
            ['ка́ву', 'With this opening, coffee has the same ending as in your order at the counter.'], ['ка́ва', 'This would fit the other line, where the coffee does the pleasing.']),
          ask('You ask your friend Nina. **___ подо́бається торт?**', 'askFriend',
            ['Тобі́', 'The cake is pleasing to your friend. You need the word for “to you”.'], ['Ти', 'This is for a question where your friend does the liking.']),
          ask('You speak for yourself. **___ люблю́ моро́зиво.**', 'myIce',
            ['Я', 'You’re the one doing the liking. The verb already gives you a clue.'], ['Мені́', 'This means “to me”. Here the sentence needs “I”.']),
        ],
      } },
    ] },
    { id: 'writing', title: 'A line about you. Я люблю́…', blocks: [
      { p: 'Mariia could have saved herself a trip with the coffee pot if everyone had written down a line like hers. Here it is in italics. *Я люблю чай, але не люблю каву.*' },
      { p: 'In **люблю́**, the same two letters sit on either side of **б**. The first **л** starts with a little hook on the line. The second hook joins **л** to the letter before it. Each **ю** has an upright, a short bar across to the right and an oval.' },
      { scene: joined },
      { p: 'As you copy Mariia’s line once, can you feel the same movement twice in each **люблю́**? There’s a comma after the tea. You can check your copy against her voice. {teaOnly}' },
      { p: 'What would you write for your host? You can start with **Я люблю́**, name something you like, then add a comma and **але́ не люблю́** with something you don’t like. For coffee you’ll need **ка́ву** in either place. Tea, milk, cake, chocolate and ice cream keep the forms you’ve seen.' },
    ] },
    { id: 'compare', title: 'You and Nina compare. А ти?', blocks: [
      { p: 'On the shelf are two photos from evenings out. Bohdan always orders the same thing at the café. The restaurant is Mariia’s choice.' },
      { pictures: [places.cafe, places.restaurant] },
      { p: 'The first caption is about Bohdan. {cafe} “This is his favourite café.” Mariia points to the second photo. {restaurant} “This is my favourite restaurant.”' },
      { p: 'Olena has left a note on the red jug. {jug} “My favourite drink is the fruit drink.” In **мій улю́блений напі́й**, the middle word means “favourite”. The dash stands where English has “is”.' },
      { p: 'What would you put on a dessert menu if you had room for just one thing? {favourite} “My favourite dessert is cake.”' },
      { p: 'The endings go together, just as in lesson 22. With **мій** you have **улю́блений**. What happens after **моя́** and **моє́**?' },
      { list: cards('sweet', 'favouriteIce') },
      { p: 'Nina has a question for you now. For the first round, you like chocolate and your favourite dessert is cake. Nina made it herself.' },
      { exercise: {
        kind: 'talk', name: 'A question for the baker', title: 'Over the last crumbs',
        instruction: 'Hide the examples above. Listen to the conversation once. Cover your replies, play each of Nina’s lines and answer aloud. Uncover your reply and play it to compare. With a partner, swap roles for a second round.',
        exchanges: chat.map(([speaker, key]) => ({ speaker, text: uk(key), translationEn: recordings[key].en, audioUrl: sound(key).url })),
      } },
      { heading: 'Your own choices. Твій улю́блений десе́рт' },
      { p: 'Now you can disagree with the part you just played. Which pictures would you choose for yourself?' },
      { pictures: menu.map(k => caption(favourites(k), k)) },
      { p: 'Can you say three true lines without reading your note? In the first, **Я люблю́** goes with one choice. In the second, **але́** introduces something you don’t like. For coffee you’ll say **ка́ву** both times.' },
      { p: 'For the third, you could start with **Мій улю́блений напі́й** or **Мій улю́блений десе́рт**. After the dash you can use the word just as it appears on the card, even **ка́ва**. If none of the six fits, there are six more drinks at the start.' },
      { p: 'With a partner, who can remember the other person’s favourite? On your own, you can turn the screen away and ask Nina about the cake. How would the first word of your question change if you turned to Bohdan instead?' },
      { p: 'For Nina it’s {askFriend} For Bohdan it’s {howIsIt} And if Nina is still wondering whether to bake that cake again, she need only look at the plate.' },
    ] },
    { id: 'words', title: 'Words from the table. Торт і чай', blocks: [
      { scene: scene('apples-and-jug') },
      { heading: 'Ten words to use' },
      { list: cards('liubyty', 'podobatysia', 'ale', 'shokolad', 'morozyvo', 'tort', 'solodkyi', 'uliublenyi', 'tsukerka', 'chudovyi') },
      { heading: 'Five to recognise' },
      { list: cards('pechyvo', 'desert', 'solonyi', 'zovsim', 'smak') },
      { p: 'In a refusal, **зо́всім не** gives you “not at all”. On its own, **соло́дке** means “sweet things”.' },
      { exercise: {
        kind: 'type', name: 'Five words by ear', instruction: 'Hide the lists and earlier answers. Listen and type each word without the stress mark. Then say it with the recording.',
        items: (['tort', 'shokolad', 'tsukerka', 'morozyvo', 'ale'] as const).map((k, i) =>
          ({ prompt: `Word ${i + 1}`, answers: [bare(uk(k))], sound: sound(k) })),
        rows: [['а', 'в', 'д', 'е', 'з'], ['и', 'к', 'л', 'м', 'о'], ['р', 'т', 'у', 'ц', 'ш']],
      } },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads ${credit('anna')}.`,
      `Halia Raptova reads ${credit('halia')}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). We trimmed the recordings and adjusted their volume.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${google}), called Leda, Zephyr and Puck.`,
      'The drawing beside the word list is based on [a jug from Malyi Rozhyn](https://honchar.org.ua/collections/detail/1128) in the Ivan Honchar Museum in Kyiv. Learn Ukrainian drew the pictures and the handwriting. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
