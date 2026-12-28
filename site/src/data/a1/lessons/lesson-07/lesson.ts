import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { beforeAfter, board, doors, maps, street, streetPlan } from './scenes';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:Uk-';
const ohoiko = (uk: string, en: string, page: string, lesson = '07') =>
  ({ uk, en, voice: 'anna', source: anna + page + '/', lesson });
const halia = (uk: string, en: string, lesson = '07') =>
  ({ uk, en, voice: 'halia', source: commons + uk.replace('́', '') + '.ogg', lesson });

const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const line = (voice: 'computer-Leda' | 'computer-Puck', uk: string, en: string, lesson = '07') =>
  ({ uk, en, voice, source: gemini, lesson });

const lines = {
  vykhid: ohoiko('ви́хід', 'exit', 'fmu43'),
  vidchyneno: ohoiko('відчи́нено', 'it’s open', 'fmu18'),
  zachyneno: ohoiko('зачи́нено', 'it’s closed', 'fmu18'),
  'exit-here': line('computer-Leda', 'ВИ́ХІД тут', 'The exit is here.'),
  'exit-there': line('computer-Leda', 'ВИ́ХІД там', 'The exit is there.'),
  'entry-here': line('computer-Leda', 'ВХІД тут', 'The entrance is here.'),
  'cafe-open': line('computer-Leda', 'Кафе́ відчи́нено.', 'The café is open.'),
  'cafe-news': line('computer-Leda', 'Кафе́ відчи́нено!', 'The café’s open!'),
  'no-kuryty': line('computer-Leda', 'Не кури́ти!', 'No smoking!'),
  'no-palyty': line('computer-Leda', 'Не пали́ти!', 'No smoking!'),
  'no-exit': line('computer-Puck', 'Ні, це ви́хід.', 'No, this is the exit.'),
  'door-there': line('computer-Puck', 'Вхід там.', 'The entrance is over there.'),
  'yes-open': line('computer-Puck', 'Так, відчи́нено.', 'Yes, it’s open.'),
  'hello-door': line('computer-Leda', 'До́брий день! Це вхід?', 'Hello! Is this the entrance?'),
  'where-toilet': line('computer-Leda', 'А де тут туале́т?', 'And where’s the toilet here?'),
  'many-thanks': line('computer-Leda', 'Ду́же дя́кую!', 'Thank you very much!'),
  'exit': line('computer-Leda', 'Це ви́хід.', 'This is the exit.'),
  'this-borshch': line('computer-Leda', 'Це борщ.', 'It’s borshch.'),
  'is-entry': line('computer-Leda', 'Це вхід?', 'Is this the entrance?'),
  'wrong-door': line('computer-Puck', 'Ні, це ви́хід. Вхід там.', 'No, this is the exit. The entrance is over there.'),
  'shop-open': line('computer-Leda', 'Магази́н відчи́нено.', 'The shop is open.'),
  'shop-closed': line('computer-Leda', 'Магази́н зачи́нено.', 'The shop is closed.'),
  'thanks-open': line('computer-Leda', 'Дя́кую! Кафе́ відчи́нено?', 'Thank you! Is the café open?'),
  tam: ohoiko('там', 'there', 'ph-places'),
  'over-there': line('computer-Puck', 'Там.', 'Over there.'),
  entry: line('computer-Leda', 'Це вхід.', 'This is the entrance.'),
  'entry-ask': line('computer-Leda', 'Тут вхід?', 'Is the entrance here?'),
  'door-wrong-door': line('computer-Puck', 'Ні, це ви́хід. Вхід там.', 'No, this is the exit. The entrance is over there.'),
  'doors-cafe-open': line('computer-Leda', 'Кафе́ відчи́нено?', 'Is the café open?'),
  'doors-yes-open': line('computer-Puck', 'Так, відчи́нено.', 'Yes, it’s open.'),
  'photo-what': line('computer-Leda', 'Що це?', 'What’s this?'),
  'photo-this': line('computer-Puck', 'Це фо́то.', 'It’s a photo.'),
  'still-closed': line('computer-Leda', 'Ще зачи́нено.', 'Still closed.'),
  kuryty: line('computer-Leda', 'кури́ти', 'to smoke'),
  palyty: line('computer-Leda', 'пали́ти', 'to smoke (also to burn)'),
  'metro-word': line('computer-Leda', 'метро́', 'metro', '01'),
  foto: line('computer-Leda', 'фо́то', 'photo', '06'),
  'mahazyn-leda': line('computer-Leda', 'магази́н', 'shop', '04'),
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
  ne: halia('не', 'not', '02'),
  vkhid: halia('вхід', 'entrance', '08'),
  den: ohoiko('день', 'day', 'ph-essential', '01'),
  tse: ohoiko('це', 'this', 'ph-language'),
  shcho: ohoiko('що', 'what', 'ph-essential'),
  kafe: halia('кафе́', 'café'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential'),
  duzhe: halia('ду́же', 'very', '05'),
  shche: halia('ще', 'still'),
  uvaha: halia('ува́га', 'attention'),
};
type Key = keyof typeof lines;
const sound = (key: Key): ItemSound => ({
  text: lines[key].uk, url: `/audio/a1/lesson-${lines[key].lesson}/${key}.mp3`,
});
const turns = {
  'conversation-lesson-07-wrong-door': ['is-entry', 'door-wrong-door'],
  'conversation-lesson-07-cafe': ['hello-door', 'wrong-door', 'thanks-open', 'yes-open', 'where-toilet', 'over-there', 'many-thanks'],
  'conversation-lesson-07-two-doors': ['entry-ask', 'no-exit', 'door-there', 'doors-cafe-open', 'doors-yes-open'],
  'conversation-lesson-07-photo': ['photo-what', 'photo-this'],
} as const satisfies Record<string, readonly Key[]>;
type Take = keyof typeof turns;
const conversation = (key: Take): ItemSound => ({
  url: `/audio/a1/lesson-07/${key}.mp3`,
  text: turns[key].map(turn => lines[turn].uk).join(' '),
});
export const recordings = {
  ...lines,
  ...Object.fromEntries((Object.keys(turns) as Take[]).map(key => [key, {
    uk: conversation(key).text,
    voice: [...new Set(turns[key].map(turn => lines[turn].voice))].join(' and '),
    source: gemini,
    lesson: '07',
  }])),
};
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: lines[key].en }));
const places = (['kafe', 'mahazyn-leda', 'metro-word', 'restoran'] as const).map(key => ({
  left: lines[key].uk.replace('́', '').toUpperCase(), right: lines[key].en,
  why: `${lines[key].uk} means “${lines[key].en}”.`, url: sound(key).url,
}));

type Choice = [text: string, why: string];
function ask(question: string, [answer, reason]: Choice, others: Choice[], key?: Key) {
  const choices: Choice[] = [[answer, reason], ...others];
  return {
    question, options: choices.map(([text]) => ({ text, correct: text === answer })),
    optionWhy: choices.map(([, why]) => why), sounds: key ? [sound(key)] : undefined,
  };
}

const listen = (key: Key, label: string) => ({ kind: 'audio', url: sound(key).url, label });

// The buttons shuffle. The letters stay with the doors in the drawing.
function doorQuestion(left: 'ВХІД' | 'ВИХІД', key: 'entry' | 'exit') {
  const right = left === 'ВХІД' ? 'ВИХІД' : 'ВХІД';
  const need = key === 'entry' ? 'ВХІД' : 'ВИХІД';
  const side = (word: string): Choice => [
    word === left ? 'Door A' : 'Door B',
    word === 'ВХІД' ? 'Вхід is the entrance. The х comes straight after в.'
      : 'Ви́хід is the exit. Look for the stressed и between в and х.',
  ];
  return {
    ...ask(key === 'entry' ? 'You want to go in. Which door do you use?' : 'You want to leave. Which door do you use?',
      side(need), [side(need === left ? right : left)], key),
    image: doors(left, right),
  };
}
const route = [
  doorQuestion('ВХІД', 'entry'), doorQuestion('ВХІД', 'exit'),
  doorQuestion('ВИХІД', 'exit'), doorQuestion('ВИХІД', 'entry'),
];

// The hint says only the direction. Feedback plays the complete line.
const completed = ['exit-here', 'door-there', 'exit-there', 'entry-here'] as const;
const directions = (['tut', 'tam', 'tam', 'tut'] as const).map((key, index) => {
  const near: Choice = ['тут', 'Тут means “here”, beside the speaker.'];
  const far: Choice = ['там', 'Там means “there”, round the corner on this plan.'];
  const gap = `${index + 1} · ${index % 2 ? 'ВХІД' : 'ВИХІД'} ___`;
  return {
    ...ask(gap, key === 'tut' ? near : far, [key === 'tut' ? far : near], completed[index]),
    host: listen(key, 'Hear the answer'),
  };
});

const open: Choice = ['ВІДЧИНЕНО', 'Відчи́нено means “open”. Customers can go in.'];
const closed: Choice = ['ЗАЧИНЕНО', 'Зачи́нено means “closed”. Customers can’t go in.'];
const hours = [
  ask('At 8:50 the café door says **ЗАЧИНЕНО**. Can you go in for breakfast?',
    ['No', 'Зачи́нено means the café is closed.'], [['Yes', 'Зачи́нено means “closed”. The café opens at nine.']], 'zachyneno'),
  ask('At nine it says **ВІДЧИНЕНО**. Can you go in now?',
    ['Yes', 'Відчи́нено means the café is open.'], [['No', 'Відчи́нено means “open”, so you can go in.']], 'vidchyneno'),
  ask('At nine the shop next door is already serving customers. Which sign is showing?', open, [closed], 'vidchyneno'),
  ask('At six the last customer leaves the shop. The owner locks up for the night. Which sign faces the street?', closed, [open], 'zachyneno'),
];

const report: Choice = ['Кафе́ відчи́нено.', 'Кафе́ відчи́нено. A full stop ends a statement.'];
const question: Choice = ['Кафе́ відчи́нено?', 'Кафе́ відчи́нено? The question mark shows that you want an answer.'];
const news: Choice = ['Кафе́ відчи́нено!', 'Кафе́ відчи́нено! The exclamation mark shows your excitement here.'];
const voice = [
  ask('You can’t see the sign. Ask a friend whether the café is open.', question, [report, news], 'doors-cafe-open'),
  ask('Your friends have waited in the rain for an hour. Call out the good news.', news, [report, question], 'cafe-news'),
  ask('You work at the café. Calmly tell a colleague that it’s open.', report, [question, news], 'cafe-open'),
];

const attention: Choice = ['Pay attention', '⚠ Ува́га! draws your attention to what follows.'];
const noSmoking: Choice = ['No smoking', '🚭 Не кури́ти! and Не пали́ти! both mean “No smoking”.'];
const operating: Choice = ['Open', 'Відчи́нено means “open”.'];
const shut: Choice = ['Closed', 'Зачи́нено means “closed”.'];
const notices = [
  ask('**НЕ ПАЛИТИ!**', noSmoking, [shut, attention], 'no-palyty'),
  ask('**ВІДЧИНЕНО**', operating, [shut, noSmoking], 'vidchyneno'),
  ask('**УВАГА!**', attention, [operating, noSmoking], 'uvaha'),
  ask('**НЕ КУРИТИ!**', noSmoking, [operating, attention], 'no-kuryty'),
  ask('**ЗАЧИНЕНО**', shut, [attention, operating], 'zachyneno'),
];
const actions = [
  ask('Outside a gallery, you see **ВИХІД**. You have a ticket for the exhibition.',
    ['Look for another door', 'Ви́хід is the exit. You need вхід.'], [['Go in here', 'The extra и makes this the way out.']], 'vykhid'),
  ask('At the shop you see **ЗАЧИНЕНО**. You need to buy a phone today.',
    ['Come back later', 'Зачи́нено means the shop is closed.'], [['Go in and ask the price', 'Зачи́нено means “closed”. You’ll have to wait.']], 'zachyneno'),
  ask('On the café terrace there’s a **НЕ КУРИТИ!** sign. A friend takes out a cigarette.',
    ['Tell them they can’t smoke here', '🚭 Не кури́ти! applies on this terrace.'], [['Offer them a light', 'The sign rules out smoking here, even outdoors.']], 'no-kuryty'),
];

const entrance: Choice = ['вхід', 'Вхід is the way in.'];
const exit: Choice = ['ви́хід', 'Ви́хід is the way out.'];
const here: Choice = ['тут', 'Тут is right here, by the speaker.'];
const there: Choice = ['там', 'Там is over there, where the man is pointing.'];
const yes: Choice = ['Так', 'Так confirms that the café is open.'];
const no: Choice = ['Ні', 'Ні means “no”, but the café is open.'];
const exchange = [
  ask('Ask the same question another way. Is the entrance here? **Тут ___?**', entrance, [exit], 'entry-ask'),
  ask('The man tells her this door is for leaving. **Ні, це ___.**', exit, [entrance], 'no-exit'),
  ask('He points round the corner. **Вхід ___.**', there, [here], 'door-there'),
  ask('She asks if the café is open. The sign has just turned to ВІДЧИНЕНО. **___, відчи́нено.**', yes, [no], 'doors-yes-open'),
];
const speak = [
  ask('At door 1, greet the man and ask if this is the entrance. Which word ends your question?',
    ['вхід', 'До́брий день! Це вхід? means “Hello! Is this the entrance?” Try saying the whole line.'], [exit], 'hello-door'),
  ask('At door 2, thank the man for opening the door, then ask if the café is open. Which word comes after кафе́?',
    ['відчи́нено', 'Дя́кую! Кафе́ відчи́нено? means “Thank you! Is the café open?”'], [['зачи́нено', 'That would ask if it’s closed.']], 'thanks-open'),
  ask('Inside, ask where the toilet is. Which word ends the question?',
    ['туале́т', 'А де тут туале́т? means “And where’s the toilet here?”'], [entrance, exit], 'where-toilet'),
  ask('The man points to the door at the back. Thank him warmly. Which word follows ду́же?',
    ['дя́кую', 'Ду́же дя́кую! means “Thank you very much!”'], [['день', 'День means “day”. It belongs in the greeting До́брий день!'], ['там', 'Там tells someone where to look.']], 'many-thanks'),
];
const spelling = [
  { prompt: 'This is the entrance.', answers: ['Це вхід.'], sound: sound('entry') },
  { prompt: 'This is the exit.', answers: ['Це ви́хід.'], sound: sound('exit') },
  { prompt: 'The metro', answers: ['метро'], sound: sound('metro-word') },
  { prompt: 'A restaurant', answers: ['ресторан'], sound: sound('restoran') },
];
const keyboard = ['цкенх', 'іваро', 'дсмит'].map(row => [...row]);

export const lesson: Lesson = {
  number: 7,
  everyWordAloud: true,
  title: 'Read the signs',
  subtitle: 'Two doors and a café round the corner',
  description: 'Find the entrance, check whether a café is open and ask your way inside in Ukrainian.',
  sounds: Object.fromEntries((Object.keys(lines) as Key[]).map(key => [key, sound(key)])),
  cover: {
    scene: street,
    lead: 'Wasn’t the café on this side of the street yesterday?',
    text: [
      'Under the **М** sign for the metro, **метро́**, Mariia stops. She’s come out on the other side of the street. Across the road she spots the striped awning in yesterday’s photo.',
      'Andrii is already inside with the pictures for their exhibition. Mariia is early, and she still has to find the way in.',
    ],
  },
  parts: [
    { id: 'street', title: 'Across the street', blocks: [
      { scene: scene('market-tram') },
      { p: 'A tram goes past the market. Behind it Mariia can see two places to eat. One sign says **РЕСТОРАН**, the other **КАФЕ**. Which one is in the photo?' },
      { p: 'Mariia checks her phone, **телефо́н**. In the photo, **фо́то**, she spots a bowl in the window. **Що це?** What’s this?' },
      { scene: scene('cafe') },
      { p: '**Це борщ.** It’s borshch. There’s the same bowl in the window of the café, **кафе́**, next to the shop, **магази́н**. The restaurant, **рестора́н**, is further along.' },
      { p: 'Back at the metro steps another sign points downstairs. **ТУАЛЕТ** means “toilet”.' },
      { words: cards('kafe', 'telefon', 'metro-word', 'restoran', 'tualet') },
      { p: 'In all five words the stress falls on the last syllable. **Фо́то** is different. The first **о** is stressed. We add stress marks to help you read. You won’t normally see them in everyday writing or on street signs.' },
      { exercise: { kind: 'match', name: 'On the street', instruction: 'Tap each sign to hear it, then tap its meaning.',
        pairs: places.map(({ left, right, why }) => ({ left, right, why })), sounds: Object.fromEntries(places.map(({ left, url }) => [left, url])) } },
      { exercise: { kind: 'stress', name: 'Where is the stress?', instruction: 'Listen and choose the stressed vowel.',
        sounds: [sound('telefon'), sound('restoran'), sound('metro-word'), sound('tualet')] } },
    ] },
    { id: 'doors', title: 'Which door?', blocks: [
      { p: 'A man in an apron comes out. Mariia catches the door.' },
      { conversation: conversation('conversation-lesson-07-wrong-door'), table: [
        ['Mariia', '**Це вхід?**', 'Is this the entrance?'],
        ['', '*The man shakes his head and points round the corner.*', ''],
        ['', '*The man shakes his head and points round the corner.*', ''],
        ['Staff', '{door-wrong-door}', 'No, this is the exit. The entrance is over there.'],
      ] },
      { p: 'The signs are easy to mix up. In **ВХІД** the **х** comes straight after **в**. In **ВИХІД** there’s an extra **и** between them, and it carries the stress. One syllable on the way in, two on the way out.' },
      { exercise: { kind: 'quiz', name: 'Choose the door', instruction: 'Read the signs and choose door A or B. The signs swap places halfway through.', questions: route } },
      { p: 'On the plans, **Я** (the capital form of **я**, “I”) marks where you’re standing. When you’re right beside something, it’s **тут**, “here”. For something further away you can say **там**, “there”. The bottom plan shows the same two doors after you walk round the corner. They’re now numbered 3 and 4.' },
      { scene: maps },
      { exercise: { kind: 'quiz', name: 'Here or there?', instruction: 'Use the top plan for 1 and 2 and the bottom plan for 3 and 4. Say “here” or “there” in Ukrainian, then fill the gap. The play button gives the answer.', questions: directions } },
    ] },
    { id: 'hours', title: 'Opening time', blocks: [
      { p: 'A delivery van pulls up at the entrance. The man holds the door for the driver. Mariia sees Andrii unpacking the pictures, but the sign facing the street says **ЗАЧИНЕНО**.' },
      { p: '**Ще зачи́нено.**' },
      { p: 'Still closed. Here **ще** means “still”.' },
      { scene: beforeAfter },
      { p: 'At nine the man reaches for the sign. **Кафе́ відчи́нено?** Mariia asks. “Is the café open?” He turns the sign round. **ВІДЧИНЕНО**. It’s open.' },
      { exercise: { kind: 'quiz', name: 'Before and after', instruction: 'Read the café sign at each time. Then choose the right sign for the shop.', questions: hours } },
      { p: 'Now read the shop signs aloud as full sentences. **Магази́н відчи́нено.** The shop is open. **Магази́н зачи́нено.** The shop is closed.' },
      { p: 'A friend waiting behind you can’t see the sign. You can tell her **Кафе́ відчи́нено.** “The café is open.” Across the street another friend is just about to give up and go home. This time you call out **Кафе́ відчи́нено!** “The café’s open!”' },
      { table: [
        ['**Кафе́ відчи́нено?**', 'You ask because you’re not sure.'],
        ['**Кафе́ відчи́нено.**', 'You tell someone what you know.'],
        ['**Кафе́ відчи́нено!**', 'You call out the good news.'],
      ] },
      { p: 'The words stay in the same order. In speech, intonation is how your voice rises and falls. In writing, the final mark shows how to read the line. **Відчи́нено** can stand alone on a door or in speech.' },
      { exercise: { kind: 'quiz', name: 'Which final mark?', instruction: 'Look at the final mark. Choose the line that fits each situation and say it aloud.', questions: voice } },
    ] },
    { id: 'inside', title: 'Inside the café', blocks: [
      { p: 'Just inside, Mariia stops at the notice board. A customer beside her puts away a packet of cigarettes.' },
      { scene: board },
      { p: '**Ува́га!** means “Attention!” It tells you something important follows. **Не кури́ти!** means “No smoking”. On other signs you’ll see the same rule written **Не пали́ти!**' },
      { p: 'Here **кури́ти** and **пали́ти** both mean “to smoke”. The word **не** means “not”. On these signs it comes before the verb and the whole notice gives a rule for everyone. You’d use different words to ask a friend to stop. A warning or rule can end in an exclamation mark too.' },
      { exercise: { kind: 'quiz', name: 'Notices', instruction: 'Choose what each sign tells you.', questions: notices } },
      { exercise: { kind: 'quiz', name: 'What now?', instruction: 'Read the sign and decide what to do next.', questions: actions } },
    ] },
    { id: 'main-text', title: 'From the street to the table', blocks: [
      { p: 'Here’s the whole conversation, from the first door to the table.' },
      { heading: 'At the café' },
      { conversation: conversation('conversation-lesson-07-cafe'), table: [
        ['', '*At the exit.*', ''],
        ['Mariia', '**До́брий день! Це вхід?**', 'Hello! Is this the entrance?'],
        ['Staff', '**Ні, це ви́хід. Вхід там.**', 'No, this is the exit. The entrance is over there.'],
        ['', '*At the entrance the man opens the door for her.*', ''],
        ['Mariia', '**Дя́кую! Кафе́ відчи́нено?**', 'Thank you! Is the café open?'],
        ['', '*He turns the sign.*', ''],
        ['Staff', '**Так, відчи́нено.**', 'Yes, it’s open.'],
        ['', '*Inside the café.*', ''],
        ['Mariia', '**А де тут туале́т?**', 'And where’s the toilet here?'],
        ['', '*The man points to the door at the back.*', ''],
        ['Staff', '{over-there}', 'Over there.'],
        ['Mariia', '**Ду́же дя́кую!**', 'Thank you very much!'],
      ] },
      { p: 'The **А** at the start of **А де тут туале́т?** brings up a new question, just as “And…” can in English. Here **тут** covers the whole café. The word **ду́же** means “very”. In **Ду́же дя́кую!** it gives **Дя́кую!** the extra warmth of “Thank you very much!”' },
      { p: 'You can also ask **Тут вхід?** “Is the entrance here?” Compare **Це вхід?** “Is this the entrance?”' },
      { exercise: { kind: 'quiz', name: 'Two doors', instruction: 'Choose the missing word.', questions: exchange } },
      { conversation: conversation('conversation-lesson-07-two-doors'), table: [
        ['Mariia', '**Тут вхід?**', 'Is the entrance here?'],
        ['Staff', '**Ні, це ви́хід.**', 'No, this is the exit.'],
        ['Staff', '{door-there}', 'The entrance is over there.'],
        ['', '*They reach the entrance.*', ''],
        ['Mariia', '{doors-cafe-open}', 'Is the café open?'],
        ['Staff', '{doors-yes-open}', 'Yes, it’s open.'],
      ] },
      { scene: streetPlan },
      { exercise: { kind: 'quiz', name: 'Your turn at the café', instruction: 'Take Mariia’s part without looking back at the conversation. Say each line aloud, then choose the word.', questions: speak } },
      { p: 'Andrii has spread the photos across the table. The first one is the bowl in the window. It still needs a caption.' },
    ] },
    { id: 'words', title: 'Words for the next street', blocks: [
      { heading: 'Signs to use' },
      { list: cards('vkhid', 'entry', 'vykhid', 'vidchyneno', 'zachyneno') },
      { list: cards('metro-word', 'restoran', 'tualet') },
      { heading: 'On the notice board' },
      { list: cards('uvaha') },
      { list: cards('kuryty', 'palyty') },
      { table: [['**Не кури́ти!**', 'No smoking'], ['**Не пали́ти!**', 'No smoking']] },
      { heading: 'Words you’ve met before' },
      { list: cards('mahazyn-leda', 'kafe', 'telefon', 'borshch', 'shcho', 'tse', 'ne', 'ya', 'tut', 'tam', 'de', 'tak', 'ni', 'dobryi-den', 'shche', 'duzhe', 'diakuiu'), columns: 2 },
      { list: cards('foto') },
      { table: [['**а**', 'and… (starting a new question)']] },
      { conversation: conversation('conversation-lesson-07-photo'), table: [
        ['Mariia', '**Що це?**', 'What’s this?'],
        ['Andrii', '**Це фо́то.**', 'It’s a photo.'],
      ] },
      { exercise: { kind: 'type', name: 'A second street', instruction: 'Type the two sentences and the two signs in Ukrainian. Use the English prompts. Leave out stress marks and full stops. Then write three signs on paper for your own café. Use the question below and check your signs against the list above.', items: spelling, rows: keyboard } },
      { p: 'Imagine your own café. Which three signs would you put up to mark the entrance, mark the exit and show that you’re open?' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      'Anna Ohoiko of [Ukrainian Lessons](https://www.ukrainianlessons.com/) reads the words for [places](https://www.ukrainianlessons.com/ph-places/) (restaurant, here and there), [basic needs](https://www.ukrainianlessons.com/ph-needs/) (phone and toilet), [language](https://www.ukrainianlessons.com/ph-language/) (this), [national symbols](https://www.ukrainianlessons.com/ukrainian-national-symbols/) (borshch) and [essential phrases](https://www.ukrainianlessons.com/ph-essential/) (hello, yes, no, I, what, where, day and thank you). Her recordings retain their original terms. Her recordings retain their original terms. She also reads [open and closed](https://www.ukrainianlessons.com/fmu18/) and [exit](https://www.ukrainianlessons.com/fmu43/).',
      `Halia Raptova reads [café](${encodeURI(recordings.kafe.source)}), [still](${encodeURI(recordings.shche.source)}), [attention](${encodeURI(recordings.uvaha.source)}), [entrance](${encodeURI(recordings.vkhid.source)}), [not](${encodeURI(recordings.ne.source)}) and [very](${encodeURI(recordings.duzhe.source)}). Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). The recordings were trimmed and their volume adjusted.`,
      `The conversations and some words and sentences use two computer-made voices from [Google Gemini](${gemini}), called Leda and Puck.`,
      'The fish sign follows [a decorated egg from the Ivano-Frankivsk region](https://honchar.org.ua/collections/detail/1357) and the bowl [a glazed bowl from Opishnia](https://honchar.org.ua/collections/detail/2264), both in the Ivan Honchar Museum. Learn Ukrainian made the drawings ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
