import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { cityCard, cover, delivery, doors, guestDesk, loose, looseCard, pair, pointing, postcard, prints, street, together, wall, written } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const computer = (name: string) => (uk: string, en: string) => ({ uk, en, voice: 'computer-' + name, source: google });
const achernar = computer('Achernar');
const leda = computer('Leda');
const gacrux = computer('Gacrux');
const puck = computer('Puck');
const sulafat = computer('Sulafat');

/** The key is the file name in site/public/audio/a1/lesson-09. */
const own = {
  repeat: ohoiko('Повторі́ть, будь ла́ска.', 'Could you say that again, please?', 'episode11/'),
  warm: ohoiko('Ду́же дя́кую!', 'Thank you very much!', 'ph-essential/'),
  tse: ohoiko('це', 'this is, these are', 'ph-language/'),
  shcho: ohoiko('що', 'what', 'ph-essential/'),
  ty: ohoiko('ти', 'you (one friend)', 'ph-essential/'),
  yak: ohoiko('як', 'how', 'ph-essential/'),
  vin: ohoiko('він', 'he', 'ph-essential/'),
  tam: ohoiko('там', 'over there', 'ph-places/'),
  odyn: ohoiko('оди́н', 'one', 'ph-numbers/'),
  druh: ohoiko('друг', 'friend', 'ph-education/'),
  podruha: ohoiko('по́друга', 'female friend', 'ph-education/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  cholovik: ohoiko('чолові́к', 'man', 'ph-essential/'),
  zhinka: ohoiko('жі́нка', 'woman', 'ph-legal/'),
  khlib: ohoiko('хліб', 'bread', 'ph-food/'),
  misto: ohoiko('мі́сто', 'city', 'ph-places/'),
  mahazyn: ohoiko('магази́н', 'shop', 'vocabulary-town/'),
  tualet: ohoiko('туале́т', 'toilet', 'ph-needs/'),
  telefon: ohoiko('телефо́н', 'phone', 'ph-needs/'),
  mii: ohoiko('мій', 'my', 'ph-essential/'),
  velykyi: ohoiko('вели́кий', 'big', 'ph-essential/'),
  harnyi: ohoiko('га́рний', 'beautiful, nice', 'ph-essential/'),
  povtoryty: ohoiko('повтори́ти', 'to repeat', 'ph-language/'),
  dobryi: ohoiko('до́брий', 'good, kind', 'adjectives-and-adverbs/'),
  dobre: ohoiko('до́бре', 'fine, well', 'adjectives-and-adverbs/'),
  imia: ohoiko('ім’я́', 'first name', 'plural-of-ukrainian-nouns-special-forms/'),
  pysaty: ohoiko('писа́ти', 'to write', 'vocabulary-verbs/'),
  // Leda reads the words and phrases that Anna Ohoiko hasn’t recorded.
  'vowel-a': leda('а', 'and, but, what about…?'),
  'vowel-i': leda('і', 'and'),
  'vowel-u': leda('у', 'in'),
  ne: leda('не', 'not'),
  duzhe: leda('ду́же', 'very'),
  shche: leda('ще', 'still'),
  odna: leda('одна́', 'one'),
  odne: leda('одне́', 'one'),
  dva: leda('два', 'two'),
  dvi: leda('дві', 'two'),
  mak: leda('мак', 'poppy'),
  gudzyk: leda('ґу́дзик', 'button'),
  foto: leda('фо́то', 'photo'),
  kino: leda('кіно́', 'cinema'),
  kafe: leda('кафе́', 'café'),
  'metro-word': leda('метро́', 'metro'),
  vkhid: leda('вхід', 'entrance'),
  uvaha: leda('ува́га', 'attention'),
  more: leda('мо́ре', 'sea'),
  stolytsia: leda('столи́ця', 'capital city'),
  ukraina: leda('Украї́на', 'Ukraine'),
  kyiv: leda('Ки́їв', 'Kyiv'),
  andrii: leda('Андрі́й', 'Andrii'),
  mariia: leda('Марі́я', 'Mariia'),
  nina: leda('Ні́на', 'Nina'),
  moia: leda('моя́', 'my'),
  moie: leda('моє́', 'my'),
  moi: leda('мої́', 'my'),
  malenkyi: leda('мале́нький', 'small'),
  povtorit: leda('Повторі́ть', 'say that again'),
  'zhyvu-leda': leda('живу́', 'I live'),
  'v-kyievi': leda('в Ки́єві', 'in Kyiv'),
  'mariia-city': leda('Я живу́ в Ки́єві.', 'I live in Kyiv.'),
  'this-photo': leda('Це фо́то.', 'It’s a photo.'),
  'kyiv-stolytsia': leda('Ки́їв — столи́ця.', 'Kyiv is the capital.'),
  'velykyi-mahazyn': leda('вели́кий магази́н', 'a big shop'),
  'malenkyi-kit': leda('мале́нький кіт', 'a small cat'),
  'harnyi-kit': leda('га́рний кіт', 'a beautiful cat'),
  'mii-kit': leda('мій кіт', 'my cat'),
  'moia-mama': leda('моя́ ма́ма', 'my mum'),
  'moie-misto': leda('моє́ мі́сто', 'my city'),
  'moi-druzi': leda('мої́ дру́зі', 'my friends'),
  'odyn-kit': leda('оди́н кіт', 'one cat'),
  'odna-shkola': leda('одна́ шко́ла', 'one school'),
  'odne-misto': leda('одне́ мі́сто', 'one city'),
  dobranich: leda('Добра́ніч!', 'Good night!'),
  // Exercise 5. The boy’s other question there is his line in the talk about the soup.
  'khto-tse-boy': sulafat('Хто це?', 'Who’s this?'),
};
/** Anna Ohoiko’s recordings that other lessons keep, with the number of the lesson. A text plays the first of two with the same words. */
const from = <T extends object>(lesson: string, clip: T) => ({ ...clip, lesson });
const shared = {
  mama: from('01', first.mama), tato: from('01', first.tato), tut: from('01', first.tut), tak: from('01', first.tak), ni: from('01', first.ni),
  ya: from('01', first.ya), khto: from('01', first.khto), de: from('01', first.de), vona: from('01', first.vona), try: from('01', first.try),
  kit: from('01', first.kit), sik: from('01', first.sik), shkola: from('01', first.shkola), restoran: from('01', first.restoran),
  borshch: from('01', first.borshch), pryvit: from('01', first.pryvit), 'mene-zvaty': from('01', first['mene-zvaty']),
  'dobryi-den': from('01', { ...first['dobryi-den'], en: 'Hello!' }),
  'yak-vas-zvaty': from('01', { ...first['yak-vas-zvaty'], en: 'What’s your name?' }),
  'duzhe-pryiemno': from('01', first['duzhe-pryiemno']),
  diakuiu: from('02', ohoiko('Дя́кую!', 'Thank you!', 'ph-essential/')),
  'you-are-welcome': from('02', ohoiko('Будь ла́ска!', 'You’re welcome!', 'ph-essential/')),
  'do-pobachennia': from('04', ohoiko('До поба́чення!', 'Goodbye!', 'ph-essential/')),
  'yak-spravy': from('04', ohoiko('Як спра́ви?', 'How are you?', 'episode1/')),
  vykhid: from('07', ohoiko('ви́хід', 'exit', 'fmu43/')),
  vidchyneno: from('07', ohoiko('відчи́нено', 'it’s open', 'fmu18/')),
  zachyneno: from('07', ohoiko('зачи́нено', 'it’s closed', 'fmu18/')),
};
/** The lines of the conversations. All lines of one conversation come from one take, and each person keeps one voice. */
const lines = {
  'cat-boy-cat': sulafat('А де кіт?', 'Where’s the cat?'),
  'cat-nina-point': gacrux('Він там!', 'He’s over there!'),
  'bowl-boy-bowl': sulafat('Що це?', 'What’s that?'),
  'bowl-nina-borshch': gacrux('Це борщ.', 'It’s borshch.'),
  'de-tato': leda('Де та́то?', 'Where’s Dad?'),
  'vin-tam': gacrux('Він там.', 'He’s over there.'),
  'a-mama': leda('А ма́ма?', 'And Mum?'),
  'vona-tut': gacrux('Вона́ тут.', 'She’s here.'),
  'desk-andrii-check': puck('Як спра́ви?', 'How’s it going?'),
  'desk-mariia-return': achernar('До́бре! А ти як?', 'Good! How about you?'),
  'delivery-mariia-hello': achernar('До́брий день!', 'Hello!'),
  'delivery-visitor-name': puck('До́брий день! Як вас зва́ти?', 'Hello! Can I take your name?'),
  'delivery-mariia-name': achernar('Мене́ зва́ти Марі́я.', 'I’m Mariia.'),
  'delivery-visitor-parcel': puck('Ось, будь ла́ска.', 'Here you are.'),
  'delivery-mariia-thanks': achernar('Ду́же дя́кую!', 'Thank you very much!'),
  'delivery-visitor-leave': puck('Будь ла́ска. До поба́чення!', 'You’re welcome. Goodbye!'),
  'delivery-mariia-goodbye': achernar('До поба́чення!', 'Goodbye!'),
  'loose-card-nina-introduce': gacrux('До́брий день! Мене́ зва́ти Ні́на.', 'Hello! I’m Nina.'),
  'loose-card-mariia-introduce': achernar('До́брий день! Мене́ зва́ти …', 'Hello! My name’s …'),
  'loose-card-nina-repeat': gacrux('Повторі́ть, будь ла́ска.', 'Could you say that again, please?'),
  'loose-card-mariia-repeat-name': achernar('Марі́я.', 'Mariia.'),
  'loose-card-nina-pleased': gacrux('Ду́же приє́мно!', 'Nice to meet you!'),
  'loose-card-nina-city': gacrux('Це Ки́їв?', 'Is this Kyiv?'),
  'loose-card-mariia-yes': achernar('Так.', 'Yes.'),
  'loose-card-nina-people': gacrux('А хто це?', 'And who are they?'),
  'loose-card-mariia-friends': achernar('Це мої́ дру́зі.', 'They’re my friends.'),
  'loose-card-mariia-thanks': achernar('Ду́же дя́кую!', 'Thank you very much!'),
  'loose-card-nina-welcome': gacrux('Будь ла́ска.', 'You’re welcome.'),
  'guest-book-mariia-introduce': achernar('До́брий день! Мене́ зва́ти Марі́я. Як вас зва́ти?', 'Hello! I’m Mariia. What’s your name?'),
  'guest-book-nina-first-answer': gacrux('До́брий день!', 'Hello!'),
  'guest-book-mariia-repeat': achernar('Повторі́ть, будь ла́ска.', 'Could you say that again, please?'),
  'guest-book-nina-second-answer': gacrux('Мене́ зва́ти Ні́на.', 'I’m Nina.'),
  'guest-book-mariia-pleased': achernar('Ду́же приє́мно!', 'Nice to meet you!'),
  'guest-book-nina-kyiv': gacrux('Це Ки́їв?', 'Is this Kyiv?'),
  'guest-book-mariia-kyiv': achernar('Так, це Ки́їв.', 'Yes, it’s Kyiv.'),
  'guest-book-nina-woman': gacrux('А хто це?', 'And who’s this?'),
  'guest-book-mariia-mum': achernar('Це моя́ ма́ма.', 'That’s my mum.'),
  'guest-book-nina-bus': gacrux('Дя́кую! До поба́чення!', 'Thanks! Goodbye!'),
  'guest-book-mariia-goodbye': achernar('До поба́чення!', 'Goodbye!'),
};
const clips = { ...shared, ...own, ...lines };
type Key = keyof typeof clips;
const url = (key: Key) => `/audio/a1/lesson-${key in shared ? shared[key as keyof typeof shared].lesson : '09'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: clips[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: clips[key].en }));
const byText = (...keys: Key[]) => Object.fromEntries(keys.map(key => [clips[key].uk, url(key)]));

/** Each conversation is one take. A string is what somebody does between two lines. */
const talks: Record<string, ([speaker: string, line: Key] | string)[]> = {
  cat: [['Boy', 'cat-boy-cat'], ['Nina', 'cat-nina-point']],
  bowl: [['Boy', 'bowl-boy-bowl'], ['Nina', 'bowl-nina-borshch']],
  girl: [
    ['Girl', 'de-tato'], 'Nina points across the room.', ['Nina', 'vin-tam'],
    ['Girl', 'a-mama'], 'Her mum comes up behind her.', ['Nina', 'vona-tut'],
  ],
  desk: [['Andrii', 'desk-andrii-check'], ['Mariia', 'desk-mariia-return'], 'Andrii gives her a thumbs-up.'],
  delivery: [
    ['Mariia', 'delivery-mariia-hello'], ['Visitor', 'delivery-visitor-name'], ['Mariia', 'delivery-mariia-name'],
    'He writes her name on his slip and hands over the parcel.', ['Visitor', 'delivery-visitor-parcel'],
    ['Mariia', 'delivery-mariia-thanks'], ['Visitor', 'delivery-visitor-leave'], ['Mariia', 'delivery-mariia-goodbye'],
  ],
  'loose-card': [
    ['Nina', 'loose-card-nina-introduce'], ['Mariia', 'loose-card-mariia-introduce'], ['Nina', 'loose-card-nina-repeat'],
    ['Mariia', 'loose-card-mariia-repeat-name'], ['Nina', 'loose-card-nina-pleased'],
    'Nina shows her the loose card and the picture of the bridge.', ['Nina', 'loose-card-nina-city'], ['Mariia', 'loose-card-mariia-yes'],
    'Mariia opens the folded picture. Inside are two people on the bridge.',
    ['Nina', 'loose-card-nina-people'], ['Mariia', 'loose-card-mariia-friends'], 'Nina has found where the card belongs.',
    ['Mariia', 'loose-card-mariia-thanks'], ['Nina', 'loose-card-nina-welcome'],
  ],
  'guest-book': [
    ['Mariia', 'guest-book-mariia-introduce'], ['Nina', 'guest-book-nina-first-answer'],
    'A phone rings throughout Nina’s answer. Mariia misses everything after the greeting.',
    ['Mariia', 'guest-book-mariia-repeat'], ['Nina', 'guest-book-nina-second-answer'], ['Mariia', 'guest-book-mariia-pleased'],
    'Nina points to the river behind the family.', ['Nina', 'guest-book-nina-kyiv'], ['Mariia', 'guest-book-mariia-kyiv'],
    ['Nina', 'guest-book-nina-woman'], ['Mariia', 'guest-book-mariia-mum'],
    'Through the window Nina sees her bus pull up.', ['Nina', 'guest-book-nina-bus'], ['Mariia', 'guest-book-mariia-goodbye'],
  ],
};
/** The first table of the first meeting ends where the folded picture opens. */
const opened = talks['loose-card'].findIndex(turn => typeof turn === 'string' && turn.startsWith('Mariia opens')) + 1;
const linesOf = (name: string) => talks[name].filter(turn => typeof turn !== 'string');
const conversation = (name: string): ItemSound => ({
  url: `/audio/a1/lesson-09/conversation-lesson-09-${name}.mp3`, text: linesOf(name).map(([, key]) => clips[key].uk).join(' '),
});
/** The rows name the recording, because two people may say the same words. */
const rows = (name: string, from = 0, to?: number) => talks[name].slice(from, to).map(turn => (
  typeof turn === 'string' ? ['', `*${turn}*`, ''] : [turn[0], `{${turn[1]}}`, clips[turn[1]].en]
));
const talk = (name: string) => ({ conversation: conversation(name), table: rows(name) });
export const recordings = {
  ...clips,
  ...Object.fromEntries(Object.keys(talks).map(name => [`conversation-lesson-09-${name}`, {
    uk: conversation(name).text, voice: [...new Set(linesOf(name).map(([, key]) => clips[key].voice))].join(' and '), source: google,
  }])),
};

type Choice = [text: string, why: string];
interface Extra { image?: LessonPicture; host?: { kind: 'audio'; url: string; label: string }; sounds?: ItemSound[] }
/** The first choice is the key. The page shuffles the choices together with their reasons. */
function ask(question: string, key: Key, choices: Choice[], extra: Extra = {}) {
  return {
    question, sounds: [sound(key)], options: choices.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: choices.map(([, why]) => why), ...extra,
  };
}
/** The same, when the choices are recorded words or lines. */
const cue = (question: string, choices: [Key, string][], extra: Extra = {}) =>
  ask(question, choices[0][0], choices.map(([key, why]) => [clips[key].uk, why]), extra);
/** The learner hears the line of the person who speaks in this scene, whole and in that person's voice. */
const spoken = (line: Key, question: ReturnType<typeof ask>) => ({ ...question, sounds: [sound(line)] });

const signs = {
  'відчи́нено': [
    { text: clips['metro-word'].uk, why: 'The metro is open.' },
    { text: clips.mahazyn.uk, why: 'The shop is open.' },
    { text: clips.kafe.uk, why: 'The café is open, so Nina gets her coffee.' },
    { text: clips.shkola.uk, why: 'The school is open for the exhibition.' },
  ],
  'зачи́нено': [
    { text: clips.restoran.uk, why: 'The restaurant is closed.' },
    { text: clips.kino.uk, why: 'The cinema is closed.' },
    { text: clips.tualet.uk, why: 'The toilet by the metro is closed.' },
  ],
};
const route = [
  ask('Nina has come to see the exhibition. Which door should she use?', 'vkhid', [
    ['Door B', 'Вхід is the way in.'], ['Door A', 'Ви́хід is the way out. The way in is вхід.'],
  ], { image: doors('ВИХІД', 'ВХІД') }),
  ask('Before she looks at the pictures, she wants to wash her hands. Which door?', 'tualet', [
    ['Door A', 'Туале́т means “toilet”.'], ['Door B', 'Ви́хід would take her back out to the street.'],
  ], { image: doors('ТУАЛЕТ', 'ВИХІД') }),
  ask('One of these doors has just been painted, so there’s a warning on it. Which door is it?', 'uvaha', [
    ['Door A', 'Ува́га! tells her to watch out.'], ['Door B', 'Відчи́нено only tells her that the door is open.'],
  ], { image: doors('УВАГА!', 'ВІДЧИНЕНО') }),
  ask('A visitor waves and says “До поба́чення!” Which door is she looking for?', 'do-pobachennia', [
    ['Door B', 'She’s saying goodbye, so she needs ви́хід, the way out.'], ['Door A', 'Вхід is the way in, and she’s leaving.'],
  ], { image: doors('ВХІД', 'ВИХІД') }),
];

const captions = ([
  ['kit', 5], ['more', 4], ['cholovik', 2], ['mak', 1], ['khlib', 8], ['zhinka', 6], ['sik', 3], ['kino', 7],
] as const).map(([key, number]) => ({
  left: clips[key].uk, right: `Print ${number}`, why: `${clips[key].uk} means “${clips[key].en}”.`,
}));
const box: Key[] = ['imia', 'shkola', 'borshch', 'gudzyk'];

const pointed = (['khlib', 'zhinka', 'telefon', 'cholovik'] as const).map((key, i) => {
  const who: Choice = ['Хто', 'Хто asks about a person or an animal.'];
  const what: Choice = ['Що', 'Що asks about a thing.'];
  const person = key === 'zhinka' || key === 'cholovik';
  const [[word, why], other] = person ? [who, what] : [what, who];
  return ask(`Picture ${'ABCD'[i]}. ___ це?`, person ? 'khto-tse-boy' : 'bowl-boy-bowl', [[word, `${clips[key].uk} means “${clips[key].en}”. ${why}`], other]);
});

const slips = [
  ask('Someone has already signed the guest book. Which name is it?', 'andrii', [
    ['Андрі́й', 'The name starts with А, and the last letter has the short mark of й above it.'],
    ['Марі́я', 'The first letter would have two high points.'], ['Ні́на', 'That name has only four letters.'],
  ], { image: written('Андрій', 'A name of six letters with a mark above the last one') }),
  ask('Beside the guest book lies a map. Which word is written on it?', 'kyiv', [
    ['Ки́їв', 'It has four letters, and the third is ї.'], ['Украї́на', 'That’s the country. It has seven letters.'], ['кіно́', 'That word starts with a small letter and has no ї.'],
  ], { image: written('Київ', 'Four letters. There are two dots over the third.') }),
  ask('Now the card from the floor. What’s on the first line?', 'mariia', [
    ['Марі́я', 'The capital М has two high points, and the р goes below the line.'],
    ['Ні́на', 'That name is shorter, and nothing in it goes below the line.'], ['ма́ма', 'That word has a small м at the start and another in the middle.'],
  ], { image: looseCard }),
  ask('And on the second line?', 'moi-druzi', [
    ['мої́ дру́зі', 'The second word begins with д. Its loop goes below the line.'],
    ['моє́ мі́сто', 'There’s no loop below the line in мі́сто.'], ['моя́ ма́ма', 'Every letter in ма́ма stands on the line.'],
  ], { image: looseCard }),
];
const stress = (['telefon', 'ukraina', 'misto', 'velykyi'] as const).map(key => sound(key));
const labels = ([
  ['shkola', 'school', 'Which caption goes under the building with the flags?'],
  ['kafe', 'cafe', 'Which caption goes under the cup and the striped awning?'],
  ['kit', 'cat', 'Which caption goes under the animal with the red bow?'],
  ['more', 'sea', 'Which caption goes under the sailing boat?'],
] as const).map(([key, image, prompt]) => ({ prompt, answers: [clips[key].uk.replace('́', '')], sound: sound(key), image: prints[image] }));

const visit = [
  spoken('delivery-mariia-hello', cue('Mariia greets an older man she has never met.', [
    ['dobryi-den', 'It’s polite, and it suits someone she’s never met.'],
    ['pryvit', 'Приві́т! is for Andrii and her other friends.'], ['do-pobachennia', 'That’s for the end of the visit.'],
  ])),
  ask('The man needs a name for his delivery slip. How does Mariia begin?', 'delivery-mariia-name', [
    [clips['mene-zvaty'].uk, 'This begins “My name is …”.'], [clips['mariia-city'].uk, 'That tells him where she lives.'], [clips['yak-spravy'].uk, 'That means “How are you?”'],
  ]),
  spoken('delivery-mariia-thanks', cue('He hands Mariia the parcel of postcards. She thanks him warmly.', [
    ['warm', 'Ду́же makes her thanks warmer.'], ['loose-card-nina-welcome', 'That’s what you say when somebody thanks you.'], ['yak-spravy', 'That asks how he is.'],
  ])),
  // His whole line ends with the goodbye that the next question asks for, so Anna Ohoiko says the first half here.
  spoken('you-are-welcome', cue('The visitor answers Mariia’s thanks before leaving.', [
    ['loose-card-nina-welcome', 'Here будь ла́ска means “You’re welcome.”'], ['repeat', 'He heard her, so there’s nothing to repeat.'], ['dobryi-den', 'They’ve already greeted each other.'],
  ])),
  ask('The visitor says goodbye. Mariia answers.', 'delivery-mariia-goodbye', [
    [clips['do-pobachennia'].uk, 'This is a polite goodbye to someone you’ve just met.'],
    ['Добра́ніч!', 'People say that at bedtime, to wish each other a good night’s sleep.'], [clips['dobryi-den'].uk, 'That was right when he came in.'],
  ]),
];

const pile = (n: number, key: Key, choices: Choice[]) => ask(`Pile ${n}. Which word does Mariia say?`, key, choices, { host: { kind: 'audio', url: url(key), label: `Pile ${n}` } });
const postcards = [
  pile(1, 'odna', [['одна́', 'It ends in а, as in одна́ шко́ла.'], ['оди́н', 'Оди́н ends in н, as in оди́н кіт.'], ['одне́', 'Одне́ ends in е, as in одне́ мі́сто.']]),
  pile(2, 'odyn', [['оди́н', 'It ends in н, as in оди́н кіт.'], ['одна́', 'Одна́ ends in а, as in одна́ шко́ла.'], ['одне́', 'Одне́ ends in е, as in одне́ мі́сто.']]),
  pile(3, 'dva', [['два', 'It ends in а. That’s “two” for cats and cities.'], ['дві', 'Дві ends in і. That’s “two” for schools.'], ['три', 'Три is “three”.']]),
  pile(4, 'odne', [['одне́', 'It ends in е, as in одне́ мі́сто.'], ['одна́', 'Одна́ ends in а, as in одна́ шко́ла.'], ['оди́н', 'Оди́н ends in н, as in оди́н кіт.']]),
  pile(5, 'try', [['три', 'It means “three”, for cats, cities and schools.'], ['два', 'Два is “two”.'], ['дві', 'Дві is “two” as well.']]),
  pile(6, 'dvi', [['дві', 'It ends in і. That’s “two” for schools.'], ['два', 'Два ends in а. That’s “two” for cats and cities.'], ['три', 'Три is “three”.']]),
];

const interruption = [
  ask('What does Nina miss when the door bangs?', 'loose-card-mariia-introduce', [
    ['The other woman’s name', 'She hears До́брий день! and Мене́ зва́ти, but the name gets lost.'],
    ['The greeting', 'She hears До́брий день! before the door bangs.'], ['The name of the city', 'She asks about the city later.'],
  ]),
  spoken('loose-card-nina-repeat', cue('How does she get a second chance to hear it?', [
    ['repeat', 'It’s polite, and it works for a name, a price or a whole sentence.'],
    ['warm', 'Mariia says that near the end.'], ['do-pobachennia', 'The conversation has only just started.'],
  ])),
  spoken('loose-card-mariia-repeat-name', cue('Which name does Nina hear when the woman repeats it?', [
    ['mariia', 'It’s the name on the first line of the card.'], ['nina', 'The woman says a different name.'], ['andrii', 'He isn’t in this conversation.'],
  ])),
  spoken('loose-card-nina-introduce', cue('Which name does the woman with the loose card give?', [
    ['nina', 'She says it straight after Мене́ зва́ти.'], ['mariia', 'That’s the woman at the desk.'], ['andrii', 'Nobody gives that name here.'],
  ])),
];
const part = [
  // The whole line would give away the answer to question 3.
  cue('Nina reaches the desk. What does she say first?', [
    ['dobryi-den', 'They’ve never met, so she uses the polite greeting.'], ['warm', 'There’s nothing to thank anyone for yet.'], ['pryvit', 'That’s for a friend.'],
  ]),
  spoken('loose-card-nina-repeat', cue('She didn’t catch the name. What does she say?', [
    ['repeat', 'Повторі́ть asks to hear it again. Будь ла́ска makes it polite.'], ['do-pobachennia', 'That would end the conversation.'], ['loose-card-nina-welcome', 'By itself it can mean “please”, but it doesn’t say what she needs.'],
  ])),
  ask('She gives her own name straight after the greeting. How does she begin?', 'loose-card-nina-introduce', [
    [clips['mene-zvaty'].uk, 'Her name comes straight after it.'], [clips['yak-spravy'].uk, 'That means “How are you?”'], [clips['mariia-city'].uk, 'That tells people where someone lives.'],
  ]),
  spoken('loose-card-nina-people', cue('The picture is open, and she sees two people inside. Which word goes in “А ___ це?”', [
    ['khto', 'Хто asks about a person or an animal, and she’s pointing at people.'], ['shcho', 'Що asks about things.'], ['de', 'Де asks about a place.'],
  ])),
  spoken('loose-card-mariia-thanks', cue('Now Nina listens. How does Mariia thank her for her help?', [
    ['warm', 'It means “Thank you very much!”'], ['loose-card-nina-welcome', 'That’s how Nina answers her thanks.'], ['do-pobachennia', 'Nobody is leaving yet.'],
  ])),
];

const spare = ([
  ['druh', 'р г у д', 'Print 1. Andrii and a …', 'друг is “friend”. Two or more are дру́зі.'],
  ['metro-word', 'о р м т е', 'Print 2. Nina’s way here this morning', 'метро́ means “metro”. The stress is on the last vowel.'],
  ['khlib', 'б і л х', 'Print 3. Fresh from the shop', 'хліб means “bread”.'],
  ['misto', 'т о м с і', 'Print 4. A place with many streets', 'мі́сто means “city”.'],
] as const).map(([key, scrambled, hint, explanation]) => ({ scrambled, hint, explanation, answer: clips[key].uk.replace('́', ''), sound: sound(key) }));

const sample = [
  spoken('guest-book-mariia-introduce', cue('The woman at the desk says “До́брий день! Мене́ зва́ти Марі́я. Як вас зва́ти?” What’s her name?', [
    ['mariia', 'She gives it right after Мене́ зва́ти.'], ['nina', 'That name hasn’t come up yet.'], ['mama', 'That’s a word for someone in the family.'],
  ])),
  spoken('guest-book-nina-second-answer', cue('The visitor says hello. Then a phone rings over the rest of her answer. Mariia says “Повторі́ть, будь ла́ска.” This time she hears “Мене́ зва́ти Ні́на.” Who is the visitor?', [
    ['nina', 'It comes straight after Мене́ зва́ти.'], ['mariia', 'She’s the one at the desk.'], ['andrii', 'His name isn’t in the conversation.'],
  ])),
  ask('Nina points and asks “А хто це?” Mariia answers “Це моя́ ма́ма.” Who is Nina pointing to?', 'guest-book-mariia-mum', [
    ['The woman in red', 'Моя́ ма́ма means “my mum”.'], ['The man in green', 'Та́то means “dad”. Mariia says ма́ма.'], ['The ginger cat', 'Кіт means “cat”. Mariia says ма́ма.'],
  ], { image: prints.family }),
];
export const exercises = { signs, route, captions, box, pointed, slips, stress, labels, visit, postcards, interruption, part, spare, sample };

const pages: Record<string, string> = {
  'ph-essential/': 'essential words', 'ph-language/': 'language', 'ph-places/': 'places', 'ph-numbers/': 'numbers', 'ph-education/': 'education',
  'ph-food/': 'food', 'ph-needs/': 'basic needs', 'ph-legal/': 'legal words', 'vocabulary-family/': 'family', 'vocabulary-town/': 'the town',
  'vocabulary-verbs/': 'verbs', 'adjectives-and-adverbs/': 'adjectives and adverbs', 'plural-of-ukrainian-nouns-special-forms/': 'plurals',
  'animals-in-ukrainian-with-audio/': 'animals', 'ukrainian-national-symbols/': 'national symbols', 'fmu18/': 'open and closed', 'fmu43/': 'exit',
  'episode1/': 'podcast episode 1', 'episode11/': 'podcast episode 11',
};
const fromAnna = new Intl.ListFormat('en-GB').format(Object.entries(pages).map(([page, name]) =>
  `[${name}](${anna}${page}) (${Object.values(clips).filter(r => r.source === anna + page).map(r => r.uk.replace(/[.!?…]+$/, '').trim()).join(', ')})`));

export const lesson: Lesson = {
  number: 9,
  title: 'Review: my first conversation',
  subtitle: 'A card without a picture',
  description: 'Bring back the words of the first eight lessons and have your own first conversation in Ukrainian beside a photograph.',
  everyWordAloud: true,
  linesFirst: true,
  sounds: Object.fromEntries((Object.keys(clips) as Key[]).map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'A small white card is lying on the floor. Which picture does it belong to?',
    text: [
      'There’s a photo exhibition at the school today. Марі́я is at the desk when Ні́на comes in. They’ve never met.',
      'The card has fallen off the wall. It could belong to a view of a city or to a picture of the sea. To put it back, Nina will have to talk to a stranger in Ukrainian.',
      'You know all the words she needs. At the end you’ll have a first conversation of your own, with a different picture and no lines to read from.',
    ],
  },
  parts: [
    {
      id: 'street', title: 'Getting there',
      blocks: [
        { p: 'It’s Sunday morning. Nina comes up from the metro with her phone in her hand. A friend has sent her a photo of a notice about the exhibition.' },
        { p: 'Half the street is still asleep. Each door has a sign that says either **відчи́нено** or **зачи́нено**. Nina would love a coffee on the way.' },
        { scene: street },
        { exercise: { kind: 'sort', name: 'Open or closed?', instruction: 'Use the signs on the doors to sort the seven places into open and closed.', groups: signs, sounds: byText('metro-word', 'mahazyn', 'kafe', 'shkola', 'restoran', 'kino', 'tualet') } },
        { p: 'At the school there’s more than one door, and people keep going in and out.' },
        { exercise: { kind: 'quiz', name: 'Which door?', instruction: 'Read both signs aloud, then choose the door.', questions: route } },
      ],
    },
    {
      id: 'wall', title: 'The wall of pictures',
      blocks: [
        { p: 'Mariia’s дру́зі, her friends, hung the pictures last night. Андрі́й is one of them, and this morning he’s still straightening the frames. Not all the captions are up yet, so Nina has offered to help with the cards.' },
        { p: 'Eight of the pictures have a number and no caption.' },
        { scene: wall },
        { exercise: { kind: 'match', name: 'Eight prints', instruction: 'Match each caption to the number of its print.', pairs: captions, sounds: byText('kit', 'more', 'cholovik', 'mak', 'khlib', 'zhinka', 'sik', 'kino') } },
        { p: 'A little boy has found the postcard of the cat. He wants to see the big picture too. Nina points along the wall.' },
        { scene: postcard },
        talk('cat'),
        { p: 'The other captions are in a box, filed by their first letter. Four of them have slipped out.' },
        { exercise: { kind: 'order', name: 'Back in the box', instruction: 'Look at the first letters and tap the captions in the order of the Ukrainian alphabet.', items: box.map(key => clips[key].uk), correct_order: [2, 3, 0, 1],
          explanation: 'The order is Б, Ґ, І, Ш. The last letter of борщ gives two sounds, ш and ч. In ґу́дзик the letters д and з together give one sound. The apostrophe in ім’я́ keeps м hard.',
          sounds: byText(...box) } },
        { p: 'The boy stops at a photograph taken from above. All he can see is a red circle with a white swirl in the middle.' },
        { pictures: [prints.swirl] },
        talk('bowl'),
        { p: 'Nina shows him the whole photograph.' },
        { pictures: [prints.soup] },
        { p: 'He’s got plenty more questions.' },
        { scene: pointing },
        { exercise: { kind: 'quiz', name: 'The boy’s questions', instruction: 'Work from picture A to picture D. Choose Хто or Що for each, ask the whole question with це aloud and answer it.', questions: pointed } },
        { p: 'His sister has a question of her own. She can’t see her parents in the crowd. Nina has just seen both of them wave.' },
        talk('girl'),
      ],
    },
    {
      id: 'card', title: 'The loose card',
      blocks: [
        { p: 'At the end of the wall a white card is lying on the floor. There are two prints above it. One shows a city, мі́сто, and the other the sea, мо́ре. The city is on the front of a folded sheet, like a birthday card, and it’s closed.' },
        { scene: pair },
        { p: 'The card is written by hand. So are the name in the guest book and the word on the map beside it.' },
        { exercise: { kind: 'quiz', name: 'Four things written by hand', instruction: 'Read the handwriting aloud, then choose the same word or words in print.', questions: slips } },
        { p: 'Now Nina is puzzled. The card has a name and the words “my friends” on it. But there’s nobody on the bridge and nobody in the boat. And who could Марі́я be?' },
        { p: 'Some prints still have their captions.' },
        { pictures: [
          { ...prints.shop, caption: '**вели́кий магази́н** — a big shop' }, { ...prints.small, caption: '**мале́нький кіт** — a small cat' },
          { ...prints.grey, caption: '**га́рний кіт** — a beautiful cat' },
        ] },
        { exercise: { kind: 'stress', name: 'Four familiar words', instruction: 'Listen and choose the stressed vowel. Then say the word aloud.', sounds: stress } },
        { p: 'Four prints have an empty card under them.' },
        { exercise: { kind: 'type', name: 'Empty cards', instruction: 'Listen and type each caption. Then take the card you wrote in lesson 8, or a new piece of paper, and sign it with your first name in Ukrainian letters.', items: labels,
          rows: [['а', 'е', 'и', 'і', 'о', 'у'], ['к', 'л', 'м', 'р', 'с'], ['т', 'ф', 'ш']] } },
      ],
    },
    {
      id: 'desk', title: 'At the desk',
      blocks: [
        { p: 'Somebody here must know about the card. Nina goes towards the desk and waits her turn.' },
        { p: 'Andrii and Mariia have been working in the same room all morning. He comes over to see how she’s getting on.' },
        talk('desk'),
        { p: 'Then he goes back to his frames. That’s how two friends talk.' },
        { p: 'With a stranger Mariia chooses other words. Earlier that morning, an older man brought the postcards from the printer. He needs the name of the person taking delivery.' },
        { scene: delivery },
        { exercise: { kind: 'quiz', name: 'One visitor, five moments', instruction: 'Choose what the named person says at each point. Then say it aloud.', questions: visit } },
        { p: 'Here’s the whole visit.' },
        talk('delivery'),
        { heading: 'Counting postcards' },
        { p: 'Mariia opens the parcel and sorts the postcards into piles. The words for “one” and “two” change with the word you count. It’s easiest to learn “one” in pairs, as with “my cat” and “my city”.' },
        { table: [
          ['**оди́н кіт**', 'one cat'], ['**одна́ шко́ла**', 'one school'], ['**одне́ мі́сто**', 'one city'],
        ] },
        { p: '“Two” is **два** for cats and cities and **дві** for schools. “Three” is **три** for all of them. After “two” and “three” the words **кіт**, **мі́сто** and **шко́ла** get other endings. Those come much later in the course. For now the numbers are enough.' },
        { exercise: { kind: 'quiz', name: 'Numbers by ear', instruction: 'Mariia counts six piles of postcards. Listen and choose the word you hear.', questions: postcards } },
      ],
    },
    {
      id: 'main-text', title: 'The first meeting',
      blocks: [
        { p: 'Now it’s Nina’s turn. She has the loose card and the folded picture of the city with her. The exhibition has pictures of several cities, so she isn’t sure which one this is.' },
        { p: 'Nina has offered to help put the cards back. She introduces herself to the woman at the desk. A door bangs just as the woman says her name.' },
        { table: rows('loose-card', 0, opened) },
        { pictures: [prints.inside] },
        { table: rows('loose-card', opened), conversation: conversation('loose-card') },
        { p: 'So the name on the card is hers, and the two people inside are her friends. The card goes beside the open picture.' },
        { scene: together },
        { exercise: { kind: 'quiz', name: 'The bang of the door', instruction: 'Read the conversation aloud, then answer from memory.', questions: interruption } },
        { exercise: { kind: 'quiz', name: 'Nina’s part', instruction: 'Cover the conversation and speak Nina’s part. Greet the woman and give your name. Ask to hear hers again. Say you’re pleased to meet her. Show the picture and ask if it’s Kyiv. Ask who the people inside are. Answer her thanks. Then answer the questions to check the phrases.', questions: part } },
      ],
    },
    {
      id: 'words', title: 'Words to use again',
      blocks: [
        { p: 'These are the words from the first eight lessons, sorted by when you’ll need them.' },
        { heading: 'To meet someone' },
        { table: [
          ...(['dobryi-den', 'pryvit', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno', 'yak-spravy', 'dobre', 'repeat', 'povtoryty'] as const).map(key => [`**${clips[key].uk}**`, clips[key].en]),
          ['**Будь ла́ска.**', 'Please. You’re welcome.'],
          ...(['diakuiu', 'warm', 'do-pobachennia', 'dobranich'] as const).map(key => [`**${clips[key].uk}**`, clips[key].en]),
        ] },
        { heading: 'To talk about people' },
        { list: cards('ya', 'ty', 'vin', 'vona', 'khto', 'imia', 'mama', 'tato', 'zhinka', 'cholovik', 'druh', 'podruha', 'druzi', 'zhyvu-leda'), columns: 2 },
        { heading: 'To find your way' },
        { list: cards('de', 'tut', 'tam', 'shkola', 'mahazyn', 'kafe', 'restoran', 'metro-word', 'tualet', 'vkhid', 'uvaha', 'misto', 'ukraina'), columns: 2 },
        { table: [['**ви́хід**', 'exit'], ['**відчи́нено**', 'it’s open'], ['**зачи́нено**', 'it’s closed'], ['**столи́ця**', 'capital city'], ['**Ки́їв — столи́ця.**', 'Kyiv is the capital.']] },
        { p: 'A handwritten card beside the guest book says where Mariia lives.' },
        { pictures: [cityCard] },
        { heading: 'To talk about a picture' },
        { list: cards('shcho', 'tse', 'kit', 'sik', 'khlib', 'borshch', 'mak', 'kino', 'more', 'telefon', 'gudzyk', 'dobryi', 'velykyi', 'malenkyi', 'harnyi', 'pysaty'), columns: 2 },
        { p: 'The word for “photo” is **фо́то**, as in **Це фо́то.**' },
        { heading: 'To count' },
        { list: [
          { ...sound('odyn'), en: 'one · оди́н кіт' }, { ...sound('odna'), en: 'one · одна́ шко́ла' }, { ...sound('odne'), en: 'one · одне́ мі́сто' },
          { ...sound('dva'), en: 'two · for cats and cities' }, { ...sound('dvi'), en: 'two · for schools' }, ...cards('try'),
        ], columns: 2 },
        { heading: 'Small words that do a lot' },
        { list: [
          ...cards('tak', 'ni', 'ne', 'vowel-a'), { ...sound('vowel-i'), en: 'and · sometimes й' }, { ...sound('vowel-u'), en: 'in · also в, as in в Ки́єві' },
          { ...sound('yak'), en: 'how' }, ...cards('shche', 'duzhe'),
          { ...sound('mii'), en: 'my · мій кіт' }, { ...sound('moia'), en: 'my · моя́ ма́ма' }, { ...sound('moie'), en: 'my · моє́ мі́сто' }, { ...sound('moi'), en: 'my · мої́ дру́зі' },
        ], columns: 2 },
        { p: 'Mariia has four more prints in a drawer, all without captions.' },
        { scene: loose },
        { exercise: { kind: 'anagram', name: 'Prints from the drawer', instruction: 'Look at the numbered print and put the letters of its caption in order.', items: spare } },
      ],
    },
    {
      id: 'photo', title: 'A different picture',
      blocks: [
        { scene: scene('family-photo') },
        { p: 'Beside the big family portrait there’s room for one more picture. Mariia has brought a photo of her own family, taken by the river in Kyiv.' },
        { pictures: [prints.family] },
        { p: 'The two women could have met another way.' },
        { p: 'Start again. You’re Mariia, taking names for the guest book. Nina has come to ask about the family photograph before she catches her bus.' },
        { scene: guestDesk },
        { table: [
          ['1', 'A visitor approaches the guest book.', 'You greet her, introduce yourself and ask her name.'],
          ['2', 'She greets you. A phone rings throughout her answer.', 'You ask her to say it again.'],
          ['3', 'She gives her name again.', 'You say you’re pleased to meet her.'],
          ['4', 'She points to the river and asks whether this is Kyiv.', 'You confirm that it is.'],
          ['5', 'She points to the woman in red.', 'You say who it is.'],
          ['6', 'Her bus arrives. She thanks you and says goodbye.', 'You say goodbye.'],
        ], head: ['Turn', 'The visitor', 'You at the desk'] },
        { exercise: { kind: 'quiz', name: 'Your first conversation', instruction: 'Speak first and leave the questions for later. With a partner, take one part each and then swap. Use your own names, and make sure you both know the other’s. On your own, read what the visitor does and say your six turns aloud. Did you give your name and ask for hers, ask to hear it again, say you’re pleased to meet her, confirm the city, say who is in the photo and say goodbye? If not, do that turn once more. Then answer three questions about one way it could go.', questions: sample } },
        { p: 'Here’s that conversation from start to finish.' },
        talk('guest-book'),
        { p: 'Now you’ve met someone in Ukrainian too.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and phrases from her pages and podcast, ${fromAnna}. Some of her recordings were trimmed and their volume adjusted.`,
      `The conversations and some words and phrases use five computer-made voices from [Google Gemini](${google}). Achernar reads Mariia. Leda reads the girl and the words and phrases. Gacrux reads Nina. Puck reads Andrii and the visitor. Sulafat reads the boy.`,
      'The illustrations and handwriting are by Learn Ukrainian ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The framed portrait draws on [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko in the Ivan Honchar Museum in Kyiv.',
    ],
  },
};
