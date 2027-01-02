import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson } from '../../../../trail-post/lesson/lesson';
import { beforeAfter, board, bowlPhoto, doors, maps, street, streetPlan } from './scenes';

const anna = 'https://www.ukrainianlessons.com/';
const ohoiko = (uk: string, en: string, page: string, lesson = '07') =>
  ({ uk, en, voice: 'anna', source: anna + page + '/', lesson });
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const line = (voice: 'computer-Achernar' | 'computer-Leda' | 'computer-Puck', uk: string, en: string, lesson = '07') =>
  ({ uk, en, voice, source: gemini, lesson });

/** The key is the file name. The first recording of a line plays wherever the line returns. */
const lines = {
  vykhid: ohoiko('ви́хід', 'exit', 'fmu43'),
  vidchyneno: ohoiko('відчи́нено', 'open', 'fmu18'),
  zachyneno: ohoiko('зачи́нено', 'closed', 'fmu18'),
  tam: ohoiko('там', 'there', 'ph-places'),
  telefon: ohoiko('телефо́н', 'phone', 'ph-needs'),
  tualet: ohoiko('туале́т', 'toilet', 'ph-needs'),
  tse: ohoiko('це', 'this', 'ph-language'),
  shcho: ohoiko('що', 'what', 'ph-essential'),
  'shcho-tse': ohoiko('Що це?', 'What’s this?', 'useful-ukrainian-questions'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential'),
  mahazyn: ohoiko('магази́н', 'shop', 'vocabulary-town'),
  restoran: ohoiko('рестора́н', 'restaurant', 'ph-places', '01'),
  borshch: ohoiko('борщ', 'borshch', 'ukrainian-national-symbols', '01'),
  'dobryi-den': ohoiko('До́брий день!', 'Hello!', 'ph-essential', '01'),
  de: ohoiko('де', 'where', 'ph-essential', '01'),
  ni: ohoiko('ні', 'no', 'ph-essential', '01'),
  tak: ohoiko('так', 'yes', 'ph-essential', '01'),
  ya: ohoiko('я', 'I', 'ph-essential', '01'),
  tut: ohoiko('тут', 'here', 'ph-places', '01'),
  // The lines of each conversation come from one take. Achernar is Mariia, Puck is the man in the apron.
  'cafe-mariia-entrance': line('computer-Achernar', 'До́брий день! Це вхід?', 'Hello! Is this the entrance?'),
  'cafe-staff-directions': line('computer-Puck', 'До́брий день! Ні, це ви́хід. Вхід там. Ще зачи́нено.', 'Hello! No, this is the exit. The entrance is over there. We’re still closed.'),
  'cafe-mariia-directions-thanks': line('computer-Achernar', 'Дя́кую!', 'Thanks!'),
  'cafe-staff-invite': line('computer-Puck', 'Будь ла́ска!', 'Come on in!'),
  'cafe-mariia-door-thanks': line('computer-Achernar', 'Дя́кую!', 'Thank you!'),
  'two-doors-mariia-here': line('computer-Achernar', 'Тут вхід?', 'Is this the entrance?'),
  'two-doors-staff-exit': line('computer-Puck', 'Ні, це ви́хід. Вхід там.', 'No, this is the exit. The entrance is over there.'),
  'two-doors-mariia-open': line('computer-Achernar', 'Кафе́ відчи́нено?', 'Is the café open?'),
  'two-doors-staff-open': line('computer-Puck', 'Так, відчи́нено.', 'Yes, it’s open.'),
  'two-doors-mariia-thanks': line('computer-Achernar', 'Дя́кую!', 'Thanks!'),
  'still-closed': line('computer-Leda', 'Ще зачи́нено.', 'Still closed.'),
  'is-entry': line('computer-Leda', 'Це вхід?', 'Is this the entrance?'),
  'door-there': line('computer-Puck', 'Вхід там.', 'The entrance is over there.'),
  'exit-here': line('computer-Leda', 'ВИ́ХІД тут', 'The exit is here.'),
  'exit-there': line('computer-Leda', 'ВИ́ХІД там', 'The exit is there.'),
  'entry-here': line('computer-Leda', 'ВХІД тут', 'The entrance is here.'),
  entry: line('computer-Leda', 'Це вхід.', 'This is the entrance.'),
  exit: line('computer-Leda', 'Це ви́хід.', 'This is the exit.'),
  'cafe-open': line('computer-Leda', 'Кафе́ відчи́нено.', 'The café is open.'),
  'cafe-news': line('computer-Leda', 'Кафе́ відчи́нено!', 'The café’s open!'),
  'shop-open': line('computer-Leda', 'Магази́н відчи́нено.', 'The shop is open.'),
  'shop-closed': line('computer-Leda', 'Магази́н зачи́нено.', 'The shop is closed.'),
  'no-kuryty': line('computer-Leda', 'Не кури́ти!', 'No smoking!'),
  'no-palyty': line('computer-Leda', 'Не пали́ти!', 'No smoking!'),
  'this-borshch': line('computer-Leda', 'Це борщ.', 'It’s borshch.'),
  // Words that Anna Ohoiko has not recorded alone.
  a: line('computer-Leda', 'а', 'and'),
  duzhe: line('computer-Leda', 'ду́же', 'very'),
  foto: line('computer-Leda', 'фо́то', 'photo'),
  kafe: line('computer-Leda', 'кафе́', 'café'),
  kuryty: line('computer-Leda', 'кури́ти', 'to smoke'),
  'metro-word': line('computer-Leda', 'метро́', 'metro'),
  ne: line('computer-Leda', 'не', 'not'),
  palyty: line('computer-Leda', 'пали́ти', 'to smoke (also to burn)'),
  shche: line('computer-Leda', 'ще', 'still'),
  uvaha: line('computer-Leda', 'ува́га', 'attention'),
  vkhid: line('computer-Leda', 'вхід', 'entrance'),
};
type Key = keyof typeof lines;
const sound = (key: Key): ItemSound => ({
  text: lines[key].uk, url: `/audio/a1/lesson-${lines[key].lesson}/${key}.mp3`,
});
const turns = {
  'conversation-lesson-07-cafe': ['cafe-mariia-entrance', 'cafe-staff-directions', 'cafe-mariia-directions-thanks', 'cafe-staff-invite', 'cafe-mariia-door-thanks'],
  'conversation-lesson-07-two-doors': ['two-doors-mariia-here', 'two-doors-staff-exit', 'two-doors-mariia-open', 'two-doors-staff-open', 'two-doors-mariia-thanks'],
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
const places = (['kafe', 'mahazyn', 'metro-word', 'restoran'] as const).map(key => ({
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
  ask('At 10:50 the café door says **ЗАЧИНЕНО**. Can you go in for coffee?',
    ['No', 'Зачи́нено means the café is closed.'], [['Yes', 'Зачи́нено means “closed”. The café opens at eleven.']], 'zachyneno'),
  ask('At eleven it says **ВІДЧИНЕНО**. Can you go in now?',
    ['Yes', 'Відчи́нено means the café is open.'], [['No', 'Відчи́нено means “open”, so you can go in.']], 'vidchyneno'),
  ask('At eleven the shop next door is already serving customers. Which sign is showing?', open, [closed], 'vidchyneno'),
  ask('At six the last customer leaves the shop. The owner locks up for the night. Which sign faces the street?', closed, [open], 'zachyneno'),
];

const report: Choice = ['Кафе́ відчи́нено.', 'Кафе́ відчи́нено. A full stop ends a statement.'];
const question: Choice = ['Кафе́ відчи́нено?', 'Кафе́ відчи́нено? The question mark shows that you want an answer.'];
const news: Choice = ['Кафе́ відчи́нено!', 'Кафе́ відчи́нено! The exclamation mark shows your excitement here.'];
const voice = [
  ask('You can’t see the sign. Ask a friend whether the café is open.', question, [report, news], 'two-doors-mariia-open'),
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
  ask('Mariia asks if this is the entrance. **Тут ___?**', entrance, [exit], 'two-doors-mariia-here'),
  // The whole answer would give the next question away.
  ask('The man tells her this door is for leaving. **Ні, це ___.**', exit, [entrance], 'vykhid'),
  ask('He points round the corner. **Вхід ___.**', there, [here], 'door-there'),
  ask('The man has already turned the sign round the corner. Mariia can’t see it. She asks if the café is open. He answers: **___, відчи́нено.**', yes, [no], 'two-doors-staff-open'),
];
const speak = [
  ask('Greet the man at door 1 and ask whether this is the entrance. Which word ends your question?',
    ['вхід', 'До́брий день! Це вхід? means “Hello! Is this the entrance?” Try saying the whole line.'], [exit], 'cafe-mariia-entrance'),
  ask('He tells you this is the exit. Which word did he use for the exit?',
    ['ви́хід', 'Це ви́хід. means “This is the exit.”'], [['вхід', 'Вхід is the entrance. That’s round the corner, at door 2.']], 'vykhid'),
  ask('He points to the entrance and says they’re still closed. Which word did he use for “closed”?',
    ['зачи́нено', 'Ще зачи́нено. means “Still closed.” Listen to everything he tells you.'], [['відчи́нено', 'Відчи́нено means “open”. The café opens at eleven.']], 'cafe-staff-directions'),
  ask('At eleven he holds the door open for you. What do you say as you go in?',
    ['Дя́кую!', 'Дя́кую! thanks him for holding the door.'], [
      ['Будь ла́ска!', 'Будь ла́ска! is his line. It invites you in.'],
      ['До́брий день!', 'До́брий день! is a greeting. You said hello to him at door 1.'],
    ], 'cafe-mariia-door-thanks'),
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
  linesFirst: true,
  title: 'Read the signs',
  subtitle: 'Two doors and a café round the corner',
  description: 'Find the entrance, check whether a café is open and ask your way inside in Ukrainian.',
  sounds: Object.fromEntries((Object.keys(lines) as Key[]).map(key => [key, sound(key)])),
  cover: {
    scene: street,
    lead: 'Wasn’t the café on this side of the street yesterday?',
    text: [
      'Under the **М** sign for the metro, **метро́**, Mariia stops. She’s come out on the other side of the street. Across the road she spots the striped awning in yesterday’s photo.',
      'The café opens at eleven. Andrii has arranged to go in early with the van that’s bringing the pictures for their exhibition. Mariia is coming on her own, and she still has to find the way in.',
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
      { p: 'The café has one door for going in and another for coming out. Each has its own sign.' },
      { words: cards('vkhid', 'vykhid') },
      { p: 'The signs are easy to mix up. In **ВХІД** the **х** comes straight after **в**. In **ВИХІД** there’s an extra **и** between them, and it carries the stress. One syllable on the way in, two on the way out.' },
      { exercise: { kind: 'quiz', name: 'Choose the door', instruction: 'Read the signs and choose door A or B. The signs swap places halfway through.', questions: route } },
      { p: 'At ten to eleven the café isn’t open yet. **Зачи́нено** means “closed”, and here **ще** means “still”. Together they make **Ще зачи́нено.** “Still closed.”' },
      { p: 'A man in an apron comes out through a side door. The door is wide open, so Mariia can’t see the sign on it. She asks him.' },
      { table: [
        ['Mariia', '{cafe-mariia-entrance}', 'Hello! Is this the entrance?'],
        ['Staff', '{cafe-staff-directions}', 'Hello! No, this is the exit. The entrance is over there. We’re still closed.'],
        ['Mariia', '{cafe-mariia-directions-thanks}', 'Thanks!'],
      ] },
      { p: 'The man says hello too. He points her round the corner and tells her straight away that the café isn’t open yet.' },
      { p: 'On the plans, **Я** (the capital form of **я**, “I”) marks where you’re standing. When you’re right beside something, it’s **тут**, “here”. For something further away you can say **там**, “there”. The bottom plan shows the same two doors after you walk round the corner. They’re now numbered 3 and 4.' },
      { scene: maps },
      { exercise: { kind: 'quiz', name: 'Here or there?', instruction: 'Use the top plan for 1 and 2 and the bottom plan for 3 and 4. Say “here” or “there” in Ukrainian, then fill the gap. The play button gives the answer.', questions: directions } },
    ] },
    { id: 'hours', title: 'Opening time', blocks: [
      { p: 'Round the corner a van is unloading at the entrance. Mariia can see Andrii through the window, but the sign facing the street still says **ЗАЧИНЕНО**.' },
      { scene: beforeAfter },
      { p: 'At eleven the man in the apron turns the sign round. **ВІДЧИНЕНО** means “open”.' },
      { exercise: { kind: 'quiz', name: 'Before and after', instruction: 'Read the café sign at each time. Then choose the right sign for the shop.', questions: hours } },
      { p: 'Now read the shop signs aloud as full sentences. **Магази́н відчи́нено.** The shop is open. **Магази́н зачи́нено.** The shop is closed.' },
      { p: 'If you can’t see the sign, you can ask **Кафе́ відчи́нено?** “Is the café open?”' },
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
    { id: 'main-text', title: 'From the street to the entrance', blocks: [
      { p: 'Here’s the whole conversation, from the side door to the entrance. One line is new. You know **Будь ла́ска!** as “please” and “you’re welcome”. When someone holds a door open for you, it’s an invitation, “Come on in!”' },
      { heading: 'The way into the café' },
      { p: 'It’s ten to eleven. Mariia catches a man in an apron coming out of a side door. She wants to get in and help Andrii put up the pictures.' },
      { conversation: conversation('conversation-lesson-07-cafe'), table: [
        ['Mariia', '{cafe-mariia-entrance}', 'Hello! Is this the entrance?'],
        ['Staff', '{cafe-staff-directions}', 'Hello! No, this is the exit. The entrance is over there. We’re still closed.'],
        ['Mariia', '{cafe-mariia-directions-thanks}', 'Thanks!'],
        ['', '*At eleven he turns the sign and holds the door open for her.*', ''],
        ['Staff', '{cafe-staff-invite}', 'Come on in!'],
        ['Mariia', '{cafe-mariia-door-thanks}', 'Thank you!'],
      ] },
      { heading: 'Another way to ask' },
      { p: '**Це вхід?** and **Тут вхід?** both ask “Is this the entrance?” The first asks what this door is. The second asks about the place. Word for word it’s “Here entrance?”, so you’re asking if the way in is here.' },
      { p: 'This time Mariia arrives just after eleven. She’s already greeted the man at the side door. From here she can’t see the sign round the corner.' },
      { exercise: { kind: 'quiz', name: 'Two doors', instruction: 'Choose the missing word.', questions: exchange } },
      { conversation: conversation('conversation-lesson-07-two-doors'), table: [
        ['Mariia', '{two-doors-mariia-here}', 'Is this the entrance?'],
        ['Staff', '{two-doors-staff-exit}', 'No, this is the exit. The entrance is over there.'],
        ['Mariia', '{two-doors-mariia-open}', 'Is the café open?'],
        ['Staff', '{two-doors-staff-open}', 'Yes, it’s open.'],
        ['Mariia', '{two-doors-mariia-thanks}', 'Thanks!'],
      ] },
      { scene: streetPlan },
      { exercise: { kind: 'quiz', name: 'Your turn at the café', instruction: 'Go back to ten to eleven. Recall the conversation at both doors. Say Mariia’s lines aloud and listen for the man’s directions.', questions: speak } },
      { p: 'Inside, Andrii has spread the photos across the table. The first one is the bowl in the window. A proper caption can wait.' },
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
      { list: cards('mahazyn', 'kafe', 'telefon', 'foto', 'borshch', 'shcho', 'tse', 'ne', 'ya', 'tut', 'tam', 'de', 'a', 'tak', 'ni', 'dobryi-den', 'shche', 'duzhe', 'diakuiu'), columns: 2 },
      { p: 'A photograph of the bowl by the café window lies on the table.' },
      { pictures: [bowlPhoto] },
      { exercise: { kind: 'type', name: 'A second street', instruction: 'Type the two sentences and the two signs in Ukrainian. Use the English prompts. Leave out stress marks and full stops. Then write three signs on paper for your own café. Use the question below and check your signs against the list above.', items: spelling, rows: keyboard } },
      { p: 'Imagine your own café. Which three signs would you put up to mark the entrance, mark the exit and show that you’re open?' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      'Anna Ohoiko of [Ukrainian Lessons](https://www.ukrainianlessons.com/) reads the words for [places](https://www.ukrainianlessons.com/ph-places/) (restaurant, here and there), [basic needs](https://www.ukrainianlessons.com/ph-needs/) (phone and toilet), [language](https://www.ukrainianlessons.com/ph-language/) (this), [the town](https://www.ukrainianlessons.com/vocabulary-town/) (shop), [national symbols](https://www.ukrainianlessons.com/ukrainian-national-symbols/) (borshch) and [essential phrases](https://www.ukrainianlessons.com/ph-essential/) (hello, yes, no, I, what, where and thank you). She also reads [the question “What’s this?”](https://www.ukrainianlessons.com/useful-ukrainian-questions/), [open and closed](https://www.ukrainianlessons.com/fmu18/) and [exit](https://www.ukrainianlessons.com/fmu43/). Her free recordings are used with credit.',
      `The conversations, the other sentences and the other words are read by three computer-made voices from [Google Gemini](${gemini}), called Achernar, Leda and Puck. Achernar reads Mariia. Leda reads the signs and the other single words. Puck reads the man at the café.`,
      'The fish sign follows [a decorated egg from the Ivano-Frankivsk region](https://honchar.org.ua/collections/detail/1357) and the bowl [a glazed bowl from Opishnia](https://honchar.org.ua/collections/detail/2264), both in the Ivan Honchar Museum. Learn Ukrainian made the drawings ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).',
    ],
  },
};
