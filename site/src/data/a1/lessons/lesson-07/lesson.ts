import type { FillInQuestionProps } from '../../../../components/FillIn';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { beforeAfter, board, doors, maps, street } from './scenes';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:Uk-';
const ohoiko = (uk: string, en: string, page: string, lesson = '07') =>
  ({ uk, en, voice: 'anna', source: anna + page + '/', lesson });
const halia = (uk: string, en: string) =>
  ({ uk, en, voice: 'halia', source: commons + uk.replace('́', '') + '.ogg', lesson: '07' });

export const recordings = {
  metro: ohoiko('метро́', 'metro', 'ph-places', '01'),
  restoran: ohoiko('рестора́н', 'restaurant', 'ph-places', '01'),
  borshch: ohoiko('борщ', 'borshch', 'ukrainian-national-symbols', '01'),
  'dobryi-den': ohoiko('До́брий день!', 'Hello!', 'ph-essential', '01'),
  de: ohoiko('де', 'where', 'ph-essential', '01'),
  ni: ohoiko('ні', 'no', 'ph-essential', '01'),
  tak: ohoiko('так', 'yes', 'ph-essential', '01'),
  ya: ohoiko('я', 'I', 'ph-essential', '01'),
  tut: ohoiko('тут', 'here', 'ph-places', '01'),
  telefon: ohoiko('телефо́н', 'phone', 'ph-needs'),
  tualet: ohoiko('туале́т', 'toilet', 'ph-needs'),
  mahazyn: ohoiko('магази́н', 'shop', 'ph-places'),
  tam: ohoiko('там', 'there', 'ph-places'),
  ne: ohoiko('не', 'not', 'ph-places'),
  tse: ohoiko('це', 'this', 'ph-language'),
  shcho: ohoiko('що', 'what', 'ph-essential'),
  kafe: halia('кафе́', 'café'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential'),
  duzhe: ohoiko('ду́же', 'very much', 'ph-essential'),
  shche: halia('ще', 'still'),
  uvaha: halia('ува́га', 'attention'),
};
type Key = keyof typeof recordings;
const sound = (key: Key): ItemSound => ({
  text: recordings[key].uk, url: `/audio/a1/lesson-${recordings[key].lesson}/${key}.mp3`,
});
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: recordings[key].en }));
const places = (['kafe', 'mahazyn', 'metro', 'restoran'] as const).map(key => ({
  left: recordings[key].uk.replace('́', '').toUpperCase(), right: recordings[key].en,
  why: `${recordings[key].uk} means “${recordings[key].en}”.`, url: sound(key).url,
}));

type Choice = [text: string, why: string];
function ask(question: string, [answer, reason]: Choice, others: Choice[], key?: Key) {
  const choices: Choice[] = [[answer, reason], ...others];
  return {
    question, options: choices.map(([text]) => ({ text, correct: text === answer })),
    optionWhy: choices.map(([, why]) => why), sounds: key ? [sound(key)] : [],
  };
}

// A reader can use the two maps independently of the listening pair.
function doorQuestion(left: 'ВХІД' | 'ВИХІД', entering: boolean) {
  const right = left === 'ВХІД' ? 'ВИХІД' : 'ВХІД';
  const need = entering ? 'ВХІД' : 'ВИХІД';
  const meaning = (word: string) => word === 'ВХІД' ? 'Вхід is the entrance. The х comes straight after в.'
    : 'Ви́хід is the exit. The extra vowel is и, between в and х.';
  const side = (word: string): Choice => [word === left ? 'Left' : 'Right', meaning(word)];
  return {
    ...ask(entering ? 'You’re outside. Which door takes you in?' : 'You’re inside. Which door takes you out?',
      side(need), [side(need === left ? right : left)]),
    image: doors(left, right),
  };
}
const route = [
  doorQuestion('ВХІД', true), doorQuestion('ВИХІД', true),
  doorQuestion('ВИХІД', false), doorQuestion('ВХІД', false),
];
const directions = (['tut', 'tam', 'tam', 'tut'] as const).map((key, index): FillInQuestionProps => ({
  mode: 'form-choice', sentence: '___', answer: recordings[key].uk, options: ['тут', 'там'], sound: sound(key),
  explanation: `Door ${index + 1} is ${key === 'tut' ? 'beside you, тут.' : 'round the corner, там.'}`,
}));

const open: Choice = ['ВІДЧИНЕНО', 'Відчи́нено means “open”. Customers can go in.'];
const closed: Choice = ['ЗАЧИНЕНО', 'Зачи́нено means “closed”. Customers have to wait.'];
const hours = [
  ask('At 8.50 the café door says **ЗАЧИНЕНО**. Can you go in for breakfast?',
    ['No', 'Зачи́нено means the café is closed.'], [['Yes', 'For breakfast now you’d need the other side of the sign.']]),
  ask('At nine it says **ВІДЧИНЕНО**. Can you go in now?',
    ['Yes', 'Відчи́нено means the café is open.'], [['No', 'The sign has changed since 8.50.']]),
  ask('At nine the shop next door is already serving customers. Which sign is showing?', open, [closed]),
  ask('At six the last customer leaves the shop. The owner locks up for the night. Which sign faces the street?', closed, [open]),
];

const report: Choice = ['A statement', 'Відчи́нено. A full stop ends a simple report.'];
const question: Choice = ['A question', 'Відчи́нено? The speaker wants an answer.'];
const news: Choice = ['An exclamation', 'Відчи́нено! The speaker is excited about the news.'];
const voice = [
  ask('You can’t see the sign from the queue. You want someone to tell you whether it’s open.', question, [report, news]),
  ask('Your friends have waited in the rain for an hour. At last you can call out the good news!', news, [report, question]),
  ask('You’re leaving a matter-of-fact message about the café for the next person on duty.', report, [question, news]),
];

const attention: Choice = ['Pay attention', '⚠ Ува́га! draws your attention to what follows.'];
const noSmoking: Choice = ['No smoking', '🚭 Не кури́ти! and Не пали́ти! both mean “No smoking”.'];
const operating: Choice = ['Open for business', 'Відчи́нено means “open”.'];
const shut: Choice = ['Closed for business', 'Зачи́нено means “closed”.'];
const notices = [
  ask('**НЕ ПАЛИТИ!**', noSmoking, [shut, attention]),
  ask('**ВІДЧИНЕНО**', operating, [shut, noSmoking]),
  ask('**УВАГА!**', attention, [operating, shut], 'uvaha'),
  ask('**НЕ КУРИТИ!**', noSmoking, [operating, attention]),
  ask('**ЗАЧИНЕНО**', shut, [attention, operating]),
];
const actions = [
  ask('Outside a gallery, you see **ВИХІД**. You have a ticket for the exhibition.',
    ['Look for another door', 'Ви́хід is the exit. You need вхід.'], [['Go in here', 'The extra и makes this the way out.']]),
  ask('At the shop you see **ЗАЧИНЕНО**. You need to buy a phone today.',
    ['Come back later', 'Зачи́нено means the shop is closed.'], [['Go in and ask the price', 'You could do that if the sign read ВІДЧИНЕНО.']]),
  ask('On the café terrace there’s a **НЕ КУРИТИ!** sign. A friend takes out a cigarette.',
    ['Tell them they can’t smoke here', '🚭 Не кури́ти! applies on this terrace.'], [['Offer them a light', 'The sign rules out smoking here, even outdoors.']]),
];

const entrance: Choice = ['вхід', 'Вхід is the way in.'];
const exit: Choice = ['ви́хід', 'Ви́хід is the way out.'];
const here: Choice = ['тут', 'Тут is right here, by the speaker.'];
const there: Choice = ['там', 'Там is over there, where the man is pointing.'];
const yes: Choice = ['так', 'Так confirms that the café is open.'];
const no: Choice = ['ні', 'Ні would mean “no”.'];
const exchange = [
  ask('Mariia wants to know if she can get in here. **Це ___?**', entrance, [exit]),
  ask('The man tells her this door is for leaving. **Ні, це ___.**', exit, [entrance]),
  ask('He points round the corner. **Вхід ___.**', there, [here], 'tam'),
  ask('The sign has just turned to ВІДЧИНЕНО. **Кафе́ відчи́нено? — ___, відчи́нено.**', yes, [no], 'tak'),
];
const speak = [
  ask('At door 1, greet the man and ask if this is the entrance. Which word ends your question?', entrance, [exit]),
  ask('At door 2, ask if the café is open. Which word comes after кафе́?',
    ['відчи́нено', 'Кафе́ відчи́нено? asks if it’s open.'], [['зачи́нено', 'That would ask if it’s closed.']]),
  ask('Inside, ask where the toilet is. Which word ends the question?',
    ['туале́т', 'А де тут туале́т? means “And where’s the toilet here?”'], [entrance, exit], 'tualet'),
  ask('The man points it out. Thank him warmly. Which word follows ду́же?',
    ['дя́кую', 'Ду́же дя́кую! means “Thank you very much!”'], [['день', 'День means “day” in your greeting.'], ['там', 'Там tells someone where to look.']], 'diakuiu'),
];
const spelling = [
  { prompt: 'The way in', answers: ['вхід'] },
  { prompt: 'The way out', answers: ['вихід'] },
  { prompt: 'The underground railway', answers: ['метро'], sound: sound('metro') },
  { prompt: 'A restaurant', answers: ['ресторан'], sound: sound('restoran') },
];
const keyboard = ['кенх', 'іваро', 'дсмит'].map(row => [...row]);

export const lesson: Lesson = {
  number: 7,
  title: 'Read the signs',
  subtitle: 'Two doors and a café round the corner',
  description: 'Find the entrance, check whether a café is open and ask your way inside in Ukrainian.',
  sounds: Object.fromEntries((Object.keys(recordings) as Key[]).map(key => [key, sound(key)])),
  cover: {
    scene: street,
    lead: 'Wasn’t the café on this side of the street yesterday?',
    text: [
      'Mariia has come up a different set of steps from the metro, {metro}. Across the road she spots the striped awning in yesterday’s photo.',
      'Andrii is already inside with the pictures for their exhibition. Mariia is early. She’s found the right building, but the door won’t open.',
    ],
  },
  parts: [
    { id: 'street', title: 'Across the street', blocks: [
      { scene: scene('market-tram') },
      { p: 'A tram goes past the market. Behind it Mariia can see two places to eat. One sign says **РЕСТОРАН**, the other **КАФЕ**. Which one is in the photo?' },
      { p: 'On her {telefon} (“phone”), Mariia has a **фо́то** (“photo”) of a bowl in a window. **Що це?** What’s this?' },
      { scene: scene('cafe') },
      { p: '**Це борщ.** It’s borshch. There’s the same bowl in the window of the café, {kafe}, next to the shop, {mahazyn}. The restaurant, {restoran}, is further along.' },
      { p: 'The café window also has a little sign for the people coming up from the metro. **ТУАЛЕТ** means “toilet”.' },
      { words: cards('kafe', 'telefon', 'metro', 'restoran', 'tualet') },
      { p: 'In all five words the stress falls on the last syllable. **Фо́то** is different. The first **о** is stressed. Street signs usually leave the stress mark off.' },
      { exercise: { kind: 'match', name: 'On the street', instruction: 'Tap each sign to hear it, then choose its meaning.',
        pairs: places.map(({ left, right, why }) => ({ left, right, why })), sounds: Object.fromEntries(places.map(({ left, url }) => [left, url])) } },
      { exercise: { kind: 'stress', name: 'Where is the stress?', instruction: 'Say each word as you would read it on a sign. Listen and choose the stressed vowel.',
        sounds: [sound('telefon'), sound('restoran'), sound('metro'), sound('tualet')] } },
    ] },
    { id: 'doors', title: 'Which door?', blocks: [
      { p: 'A man in an apron comes out. Mariia catches the door and asks **Це вхід?** “Is this the entrance?” He shakes his head. **Ні, це ви́хід. Вхід там.** “No, this is the exit. The entrance is over there.”' },
      { p: 'The signs are easy to mix up. In **ВХІД** the **х** comes straight after **в**. In **ВИХІД** there’s an extra **и** between them, and it carries the stress. One syllable on the way in, two on the way out.' },
      { exercise: { kind: 'quiz', name: 'Through the right door', instruction: 'Read both signs and choose a door. The signs change places.', questions: route } },
      { p: 'On the plans, **Я** (“I”) marks where you’re standing. When you’re right beside something, it’s {tut}, “here”. For something further away you can say {tam}, “there”. The doors stay put as you walk round the corner.' },
      { scene: maps },
      { exercise: { kind: 'fill-in', name: 'Directions', instruction: 'Take the doors in order, 1 and 2 on the top plan, then 3 and 4 below. For each one, say “here” or “there” in Ukrainian and choose the word. The play button gives you a hint.', items: directions } },
    ] },
    { id: 'hours', title: 'Opening time', blocks: [
      { p: 'A delivery van pulls up at the entrance. The man holds the door for the driver. Mariia sees Andrii unpacking the pictures, but the sign facing the street says **ЗАЧИНЕНО**. **Ще зачи́нено.** Still closed. The word {shche} means “still”.' },
      { scene: beforeAfter },
      { p: 'At nine the man reaches for the sign. **Кафе́ відчи́нено?** Mariia asks. “Is the café open?” He turns the sign round. **ВІДЧИНЕНО**. It’s open.' },
      { exercise: { kind: 'quiz', name: 'Before and after', instruction: 'Read the café sign at each time. Then choose the right sign for the shop.', questions: hours } },
      { p: 'A friend waiting behind you can’t see the sign. You can tell her **Кафе́ відчи́нено.** “The café is open.” Across the street another friend is just about to give up and go home. This time you call out **Кафе́ відчи́нено!** “The café’s open!”' },
      { table: [
        ['**Кафе́ відчи́нено?**', 'You ask because you’re not sure.'],
        ['**Кафе́ відчи́нено.**', 'You tell someone what you know.'],
        ['**Кафе́ відчи́нено!**', 'You call out the good news.'],
      ] },
      { p: 'The words stay in the same order. Your voice tells the listener whether you’re asking a question, making a statement or exclaiming. In writing, the mark at the end helps the reader. On a door, **Відчи́нено** can stand alone.' },
      { exercise: { kind: 'quiz', name: 'The voice', instruction: 'Say Відчи́нено aloud for each situation. Which intention did you give it? Then say the whole line with кафе́.', questions: voice } },
    ] },
    { id: 'inside', title: 'Inside the café', blocks: [
      { p: 'Just inside, Mariia stops at the notice board. A customer beside her puts away a packet of cigarettes.' },
      { scene: board },
      { p: '**Ува́га!** means “Attention!” It tells you something important follows. **Не кури́ти!** means “No smoking”. On the terrace the same rule is written **Не пали́ти!**' },
      { p: 'Here **кури́ти** and **пали́ти** both mean “to smoke”. The little word {ne} in front of them tells you what you mustn’t do.' },
      { exercise: { kind: 'quiz', name: 'Notices', instruction: 'Choose what each sign tells you.', questions: notices } },
      { exercise: { kind: 'quiz', name: 'What now?', instruction: 'Read the sign and decide what to do next.', questions: actions } },
    ] },
    { id: 'main-text', title: 'From the street to the table', blocks: [
      { p: 'The man in the apron walks round to the entrance. Mariia has one more question for him once she’s inside.' },
      { table: [
        ['Mariia', '**До́брий день! Це вхід?**', 'Hello! Is this the entrance?'],
        ['Staff', '**Ні, це ви́хід. Вхід там.**', 'No, this is the exit. The entrance is over there.'],
        ['Mariia', '**Дя́кую! Кафе́ відчи́нено?**', 'Thank you! Is the café open?'],
        ['Staff', '**Так, відчи́нено.**', 'Yes, it’s open.'],
        ['Mariia', '**А де тут туале́т?**', 'And where’s the toilet here?'],
        ['Staff', '**Там.**', 'Over there.'],
        ['Mariia', '**Ду́же дя́кую!**', 'Thank you very much!'],
      ] },
      { p: 'The **А** at the start of **А де тут туале́т?** brings up a new question, just as “And…” can in English. With {duzhe} (“very much”), a simple {diakuiu} becomes “Thank you very much!”' },
      { exercise: { kind: 'quiz', name: 'Two doors', instruction: 'Read the exchange aloud, pausing at each gap. Choose the word that fits.', questions: exchange } },
      { scene: maps },
      { exercise: { kind: 'quiz', name: 'Ask inside', instruction: 'Keep the conversation out of sight. Use the top plan. Say Mariia’s three questions and her thanks aloud before checking one word in each line.', questions: speak } },
      { p: 'Andrii has spread the photos across the table. The first one is the bowl in the window. It still needs a caption.' },
    ] },
    { id: 'words', title: 'Words for the next street', blocks: [
      { heading: 'Seven words to use' },
      { table: [['**вхід**', 'entrance'], ['**ви́хід**', 'exit'], ['**відчи́нено**', 'open for business'], ['**зачи́нено**', 'closed']] },
      { list: cards('metro', 'restoran', 'tualet') },
      { heading: 'On the notice board' },
      { list: cards('uvaha') },
      { table: [['**кури́ти**', 'to smoke'], ['**пали́ти**', 'to smoke, here on a sign']] },
      { heading: 'Words you’ve met before' },
      { list: cards('mahazyn', 'kafe', 'telefon', 'borshch', 'shcho', 'tse', 'ne', 'ya', 'tut', 'tam', 'de', 'tak', 'ni', 'dobryi-den', 'shche', 'duzhe', 'diakuiu'), columns: 2 },
      { table: [['**фо́то**', 'photo'], ['**а**', 'and']] },
      { exercise: { kind: 'type', name: 'A second street', instruction: 'Type the four signs without stress marks. Then make three signs on paper for your own café. Label the way in and the way out, and write the sign that welcomes your first customers. Check them against the seven words above.', items: spelling, rows: keyboard } },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      'Anna Ohoiko of [Ukrainian Lessons](https://www.ukrainianlessons.com/) reads the words for [places](https://www.ukrainianlessons.com/ph-places/) (metro, restaurant, shop, here, there and “not”), [basic needs](https://www.ukrainianlessons.com/ph-needs/) (phone and toilet), [language](https://www.ukrainianlessons.com/ph-language/) (this), [national symbols](https://www.ukrainianlessons.com/ukrainian-national-symbols/) (borshch) and [essential phrases](https://www.ukrainianlessons.com/ph-essential/) (hello, yes, no, I, what, where, very much and thank you).',
      `Halia Raptova reads [café](${encodeURI(recordings.kafe.source)}), [still](${encodeURI(recordings.shche.source)}) and [attention](${encodeURI(recordings.uvaha.source)}). Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). The recordings were trimmed and their volume adjusted.`,
      'The fish sign follows [a decorated egg from the Ivano-Frankivsk region](https://honchar.org.ua/collections/detail/1357) and the bowl [a glazed bowl from Opishnia](https://honchar.org.ua/collections/detail/2264), both in the Ivan Honchar Museum. Learn Ukrainian made the drawings ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
