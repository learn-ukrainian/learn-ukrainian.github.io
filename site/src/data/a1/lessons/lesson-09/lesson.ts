import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { cover, doors, loose, looseCard, misplaced, pair, pointing, prints, street, wall, written } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const google = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const ohoiko = (uk: string, en: string, page: string) => ({ uk, en, voice: 'anna', source: anna + page });
const shtooka = (voice: string) => (uk: string, en: string) => ({
  uk, en, voice, source: commons + 'Uk-' + uk.replaceAll('́', '').replace('’', "'") + '.ogg',
});
const halia = shtooka('halia');
const zhenia = shtooka('zhenia');
const computer = (name: string) => (uk: string, en: string) => ({ uk, en, voice: 'computer-' + name, source: google });
const leda = computer('Leda');
const gacrux = computer('Gacrux');
const puck = computer('Puck');

/** The key is the file name in site/public/audio/a1/lesson-09. Of two lines with the same words, a text plays the first. */
const own = {
  tse: ohoiko('це', 'this is, these are', 'ph-language/'),
  shcho: ohoiko('що', 'what', 'ph-essential/'),
  ty: ohoiko('ти', 'you (one friend)', 'ph-essential/'),
  yak: ohoiko('як', 'how', 'ph-essential/'),
  vin: ohoiko('він', 'he', 'ph-essential/'),
  tam: ohoiko('там', 'over there', 'ph-places/'),
  odyn: ohoiko('оди́н', 'one', 'ph-numbers/'),
  odna: halia('одна́', 'one'),
  odne: halia('одне́', 'one'),
  dva: halia('два', 'two'),
  druh: ohoiko('друг', 'friend', 'ph-education/'),
  podruha: ohoiko('по́друга', 'female friend', 'ph-education/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  cholovik: ohoiko('чолові́к', 'man', 'ph-essential/'),
  khlib: ohoiko('хліб', 'bread', 'ph-food/'),
  misto: ohoiko('мі́сто', 'city', 'ph-places/'),
  tualet: ohoiko('туале́т', 'toilet', 'ph-needs/'),
  telefon: ohoiko('телефо́н', 'phone', 'ph-needs/'),
  mii: ohoiko('мій', 'my', 'ph-essential/'),
  velykyi: ohoiko('вели́кий', 'big', 'ph-essential/'),
  harnyi: ohoiko('га́рний', 'beautiful, nice', 'ph-essential/'),
  povtoryty: ohoiko('повтори́ти', 'to repeat', 'ph-language/'),
  dobryi: halia('до́брий', 'good, kind'),
  dobre: halia('до́бре', 'fine, well'),
  zhinka: halia('жі́нка', 'woman'),
  mak: halia('мак', 'poppy'),
  kino: halia('кіно́', 'cinema'),
  kafe: halia('кафе́', 'café'),
  vkhid: halia('вхід', 'entrance'),
  uvaha: halia('ува́га', 'attention'),
  shche: halia('ще', 'still'),
  moia: halia('моя́', 'my'),
  moie: halia('моє́', 'my'),
  moi: halia('мої́', 'my'),
  malenkyi: halia('мале́нький', 'small'),
  pysaty: halia('писа́ти', 'to write'),
  mariia: zhenia('Марі́я', 'Mariia'),
  nina: zhenia('Ні́на', 'Nina'),
  imia: { uk: 'ім’я́', en: 'first name', voice: 'svitlana', source: commons + 'Uk-ім’я.ogg' },
  // Each person keeps one voice: Mariia and the girl are Leda, Nina is Gacrux, Andrii, the boy and the visitor are Puck.
  // Every line of a conversation comes from one take of the whole conversation.
  'mariia-dobryi-den': leda('До́брий день!', 'Hello!'),
  'mene-zvaty-mariia': leda('Мене́ зва́ти Марі́я.', 'My name is Mariia.'),
  'mariia-name-again': leda('Мене́ зва́ти Марі́я.', 'My name is Mariia.'),
  'tak-city': leda('Так. Я живу́ в Ки́єві.', 'Yes. I live in Kyiv.'),
  'tse-moi-druzi': leda('Це мої́ дру́зі.', 'These are my friends.'),
  'mariia-welcome': leda('Будь ла́ска.', 'You’re welcome.'),
  'mariia-goodbye': leda('До поба́чення!', 'Goodbye!'),
  'visitor-hello': leda('До́брий день!', 'Hello!'),
  'visitor-name': leda('Мене́ зва́ти Марі́я.', 'My name is Mariia.'),
  'mariia-thanks': leda('Ду́же дя́кую!', 'Thank you very much!'),
  'visitor-welcome': leda('Будь ла́ска.', 'You’re welcome.'),
  'visitor-goodbye-mariia': leda('До поба́чення!', 'Goodbye!'),
  'dobre-a-ty-yak': leda('До́бре, дя́кую! А ти як?', 'Fine, thanks! And you?'),
  'family-hello': leda('До́брий день! Мене́ зва́ти Марі́я.', 'Hello! My name is Mariia.'),
  'family-repeat': leda('Повторі́ть, будь ла́ска.', 'Could you say that again, please?'),
  'tse-moia-mama': leda('Це моя́ ма́ма.', 'This is my mum.'),
  'de-tato': leda('Де та́то?', 'Where’s Dad?'),
  'a-mama': leda('А ма́ма?', 'And Mum?'),
  'nina-dobryi-den': gacrux('До́брий день!', 'Hello!'),
  'nina-repeat': gacrux('Повторі́ть, будь ла́ска.', 'Could you say that again, please?'),
  'mene-zvaty-nina': gacrux('Мене́ зва́ти Ні́на.', 'My name is Nina.'),
  'is-this-kyiv': gacrux('Це Ки́їв?', 'Is this Kyiv?'),
  'a-khto-tse': gacrux('А хто це?', 'And who are they?'),
  'nina-thanks': gacrux('Ду́же дя́кую!', 'Thank you very much!'),
  'nina-goodbye': gacrux('До поба́чення!', 'Goodbye!'),
  'family-lost': gacrux('До́брий день! Мене́ зва́ти …', 'Hello! My name is …'),
  'family-nina': gacrux('Мене́ зва́ти Ні́на.', 'My name is Nina.'),
  'family-who': gacrux('А хто це?', 'And who’s this?'),
  'nina-borshch': gacrux('Це борщ.', 'It’s beetroot soup.'),
  'ni-tse-ne-kit': gacrux('Ні, це не кіт. Це сік.', 'No, this isn’t a cat. This is juice.'),
  'kit-tam': gacrux('Кіт там.', 'The cat is over there.'),
  'vin-tam': gacrux('Він там.', 'He’s over there.'),
  'vona-tut': gacrux('Вона́ тут.', 'She’s here.'),
  'andrii-how-are-you': puck('Приві́т! Як спра́ви?', 'Hi! How are you?'),
  'andrii-dobre': puck('До́бре!', 'Fine!'),
  'visitor-hello-back': puck('До́брий день!', 'Hello!'),
  'visitor-pen': puck('Будь ла́ска.', 'You’re welcome.'),
  'visitor-thanks': puck('Дя́кую!', 'Thank you!'),
  'visitor-goodbye': puck('До поба́чення!', 'Goodbye!'),
  'boy-what': puck('Що це?', 'What’s this?'),
  'khto-tse': puck('Хто це?', 'Who’s this?'),
  'tse-kit': puck('Це кіт!', 'This is a cat!'),
  'a-de-kit': puck('А де кіт?', 'And where’s the cat?'),
  // Leda also reads words and phrases that no person has recorded well.
  'odyn-kit': leda('оди́н кіт', 'one cat'),
  'odna-shkola': leda('одна́ шко́ла', 'one school'),
  'odne-misto': leda('одне́ мі́сто', 'one city'),
  dobranich: leda('Добра́ніч!', 'Good night!'),
};
const again = {
  mama: first.mama, tato: first.tato, tut: first.tut, tak: first.tak, ni: first.ni, ya: first.ya, khto: first.khto, de: first.de,
  vona: first.vona, try: first.try, kit: first.kit, sik: first.sik, shkola: first.shkola,
  restoran: first.restoran, borshch: { ...first.borshch, en: 'beetroot soup' }, gudzyk: first.gudzyk, andrii: first.andrii, kyiv: first.kyiv,
  ukraina: first.ukraina, pryvit: first.pryvit, 'mene-zvaty': first['mene-zvaty'],
  'vowel-a': { ...first['vowel-a'], en: 'and, but, what about…?' }, 'vowel-i': { ...first['vowel-i'], en: 'and' },
  'vowel-u': { ...first['vowel-u'], en: 'in' },
};
/** Recordings that other lessons keep, with the number of the lesson. */
const shared = {
  'metro-word': { ...leda('метро́', 'metro'), lesson: '01' },
  ne: { ...halia('не', 'not'), lesson: '02' },
  'mahazyn-leda': { ...leda('магази́н', 'shop'), lesson: '04' },
  'friend-how-are-you': { ...leda('Як спра́ви?', 'How are you?'), lesson: '04' },
  duzhe: { ...halia('ду́же', 'very'), lesson: '05' },
  povtorit: { ...leda('Повторі́ть', 'say that again'), lesson: '05' },
  'zhyvu-leda': { ...leda('живу́', 'I live'), lesson: '05' },
  'v-kyievi': { ...leda('в Ки́єві', 'in Kyiv'), lesson: '05' },
  'mariia-city': { ...leda('Я живу́ в Ки́єві.', 'I live in Kyiv.'), lesson: '05' },
  dvi: { ...halia('дві', 'two'), lesson: '06' },
  foto: { ...leda('фо́то', 'photo'), lesson: '06' },
  'this-photo': { ...leda('Це фо́то.', 'It’s a photo.'), lesson: '06' },
  vykhid: { ...ohoiko('ви́хід', 'exit', 'fmu43/'), lesson: '07' },
  vidchyneno: { ...ohoiko('відчи́нено', 'it’s open', 'fmu18/'), lesson: '07' },
  zachyneno: { ...ohoiko('зачи́нено', 'it’s closed', 'fmu18/'), lesson: '07' },
  more: { ...halia('мо́ре', 'sea'), lesson: '08' },
  stolytsia: { ...leda('столи́ця', 'capital city'), lesson: '08' },
  'kyiv-stolytsia': { ...leda('Ки́їв — столи́ця.', 'Kyiv is the capital.'), lesson: '08' },
  'velykyi-mahazyn': { ...leda('вели́кий магази́н', 'a big shop'), lesson: '08' },
  'malenkyi-kit': { ...leda('мале́нький кіт', 'a small cat'), lesson: '08' },
  'harnyi-kit': { ...leda('га́рний кіт', 'a beautiful cat'), lesson: '08' },
  'mii-kit': { ...leda('мій кіт', 'my cat'), lesson: '08' },
  'moia-mama': { ...leda('моя́ ма́ма', 'my mum'), lesson: '08' },
  'moie-misto': { ...leda('моє́ мі́сто', 'my city'), lesson: '08' },
  'moi-druzi': { ...leda('мої́ дру́зі', 'my friends'), lesson: '08' },
};
const clips = { ...again, ...shared, ...own };
type Key = keyof typeof clips;
const url = (key: Key) => {
  const lesson = key in again ? '01' : key in shared ? shared[key as keyof typeof shared].lesson : '09';
  return `/audio/a1/lesson-${lesson}/${key}.mp3`;
};
const sound = (key: Key): ItemSound => ({ text: clips[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: clips[key].en }));
const byText = (...keys: Key[]) => Object.fromEntries(keys.map(key => [clips[key].uk, url(key)]));

/** Each conversation is one take. A string is what somebody does between two lines. */
const talks: Record<string, ([speaker: string, line: Key] | string)[]> = {
  boy: [['Boy', 'tse-kit'], ['Nina', 'ni-tse-ne-kit'], ['Boy', 'a-de-kit'], 'Nina points to print 5.', ['Nina', 'kit-tam']],
  what: ['The boy points to the bowl.', ['Boy', 'boy-what'], ['Nina', 'nina-borshch']],
  girl: [
    ['Girl', 'de-tato'], 'Nina points across the room.', ['Nina', 'vin-tam'],
    ['Girl', 'a-mama'], 'Her mum comes up behind her.', ['Nina', 'vona-tut'],
  ],
  friend: [['Andrii', 'andrii-how-are-you'], ['Mariia', 'dobre-a-ty-yak'], ['Andrii', 'andrii-dobre']],
  visitor: [
    ['Mariia', 'visitor-hello'], ['Visitor', 'visitor-hello-back'], ['Mariia', 'visitor-name'],
    'Mariia drops her pen, and he picks it up.', ['Mariia', 'mariia-thanks'], ['Visitor', 'visitor-pen'],
    'He buys a postcard, and Mariia hands it to him.', ['Visitor', 'visitor-thanks'], ['Mariia', 'visitor-welcome'],
    'He turns to go.', ['Visitor', 'visitor-goodbye'], ['Mariia', 'visitor-goodbye-mariia'],
  ],
  'first-meeting': [
    ['Nina', 'nina-dobryi-den'], ['Mariia', 'mariia-dobryi-den'], ['Mariia', 'mene-zvaty-mariia'], 'The front door bangs.',
    ['Nina', 'nina-repeat'], ['Mariia', 'mariia-name-again'], ['Nina', 'mene-zvaty-nina'],
    'Nina holds up the print of the city.', ['Nina', 'is-this-kyiv'], ['Mariia', 'tak-city'],
    ['Nina', 'a-khto-tse'], ['Mariia', 'tse-moi-druzi'], ['Nina', 'nina-thanks'], ['Nina', 'nina-goodbye'],
    ['Mariia', 'mariia-welcome'], ['Mariia', 'mariia-goodbye'],
  ],
  'family-photo': [
    ['Mariia', 'family-hello'], ['Nina', 'family-lost'], 'A phone rings over her name.', ['Mariia', 'family-repeat'], ['Nina', 'family-nina'],
    'Nina points to the woman in red.', ['Nina', 'family-who'], ['Mariia', 'tse-moia-mama'],
  ],
};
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
    { text: clips['mahazyn-leda'].uk, why: 'The shop is open.' },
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
  ask('A visitor waves and says “До поба́чення!” Which door is she looking for?', 'mariia-goodbye', [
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
  return ask(`Print ${i + 1}. ___ це?`, person ? 'khto-tse' : 'boy-what', [[word, `${clips[key].uk} means “${clips[key].en}”. ${why}`], other]);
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
  spoken('visitor-hello', cue('The visitor is an older man, and Mariia has never met him. How does she greet him?', [
    ['visitor-hello', 'It’s polite, and it suits someone she’s never met.'],
    ['pryvit', 'Приві́т! is for Andrii and her other friends.'], ['mariia-goodbye', 'That’s for the end of the visit.'],
  ])),
  ask('She wants to tell him her name. How does she begin?', 'visitor-name', [
    [clips['mene-zvaty'].uk, 'This begins “My name is …”.'], [clips['mariia-city'].uk, 'That tells him where she lives.'], [clips['friend-how-are-you'].uk, 'That means “How are you?”'],
  ]),
  spoken('mariia-thanks', cue('Mariia drops her pen, and he picks it up for her. What does she say?', [
    ['mariia-thanks', 'Ду́же makes her thanks warmer.'], ['mariia-welcome', 'It can mean “please”. Here she wants to thank him.'], ['friend-how-are-you', 'That asks how he is.'],
  ])),
  spoken('visitor-welcome', cue('He buys a postcard and says “Дя́кую!” What does Mariia answer?', [
    ['visitor-welcome', 'Here будь ла́ска means “You’re welcome.”'], ['family-repeat', 'She heard him, so there’s nothing to repeat.'], ['mariia-dobryi-den', 'They’ve already greeted each other.'],
  ])),
  ask('He’s off to catch his train, and he says goodbye. What does Mariia answer?', 'visitor-goodbye-mariia', [
    [clips['mariia-goodbye'].uk, 'This is a polite goodbye to someone you’ve just met.'],
    ['Добра́ніч!', 'People say that at bedtime, to wish each other a good night’s sleep.'], [clips['mariia-dobryi-den'].uk, 'That’s for when he comes in.'],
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
  ask('What does Nina miss when the door bangs?', 'mene-zvaty-mariia', [
    ['The other woman’s name', 'She hears the greeting, but the name gets lost.'],
    ['The greeting', 'She hears До́брий день! before the door bangs.'], ['The name of the city', 'She asks about the city later.'],
  ]),
  spoken('nina-repeat', cue('How does she get a second chance to hear it?', [
    ['nina-repeat', 'It’s polite, and it works for a name, a price or a whole sentence.'],
    ['nina-thanks', 'She says that near the end.'], ['nina-goodbye', 'The conversation has only just started.'],
  ])),
  spoken('mariia-name-again', cue('Which name does Nina hear when the woman repeats it?', [
    ['mariia', 'It’s the name on the first line of the card.'], ['nina', 'The woman says a different name.'], ['andrii', 'He isn’t in this conversation.'],
  ])),
  spoken('mene-zvaty-nina', cue('Which name does the visitor give?', [
    ['nina', 'She says it straight after Мене́ зва́ти.'], ['mariia', 'That’s the woman at the desk.'], ['andrii', 'Nobody gives that name here.'],
  ])),
];
const part = [
  spoken('nina-dobryi-den', cue('Nina reaches the desk. What does she say first?', [
    ['nina-dobryi-den', 'They’ve never met, so she uses the polite greeting.'], ['nina-thanks', 'There’s nothing to thank anyone for yet.'], ['pryvit', 'That’s for a friend.'],
  ])),
  spoken('nina-repeat', cue('She didn’t catch the name. What does she say?', [
    ['nina-repeat', 'Повторі́ть asks to hear it again. Будь ла́ска makes it polite.'], ['nina-goodbye', 'That would end the conversation.'], ['mariia-welcome', 'By itself it can mean “please”, but it doesn’t say what she needs.'],
  ])),
  ask('How does she begin when she gives her own name?', 'mene-zvaty-nina', [
    [clips['mene-zvaty'].uk, 'Her name comes straight after it.'], [clips['friend-how-are-you'].uk, 'That means “How are you?”'], ['Я живу́ в Ки́єві.', 'That tells people where someone lives.'],
  ]),
  spoken('a-khto-tse', cue('She sees people on the back of the print. Which word goes in “А ___ це?”', [
    ['khto', 'Хто asks about a person or an animal, and she’s pointing at people.'], ['shcho', 'Що asks about things.'], ['de', 'Де asks about a place.'],
  ])),
  spoken('nina-thanks', cue('How does she thank Mariia?', [
    ['nina-thanks', 'It means “Thank you very much!”'], ['mariia-welcome', 'That’s how Mariia answers her thanks.'], ['nina-goodbye', 'That means “Goodbye!”'],
  ])),
];

const spare = ([
  ['druh', 'р г у д', 'Print 1. Andrii and a …', 'друг is “friend”. Two or more are дру́зі.'],
  ['metro-word', 'о р м т е', 'Print 2. Nina’s way here this morning', 'метро́ means “metro”. The stress is on the last vowel.'],
  ['khlib', 'б і л х', 'Print 3. Fresh from the shop', 'хліб means “bread”.'],
  ['misto', 'т о м с і', 'Print 4. A place with many streets', 'мі́сто means “city”.'],
] as const).map(([key, scrambled, hint, explanation]) => ({ scrambled, hint, explanation, answer: clips[key].uk.replace('́', ''), sound: sound(key) }));

const sample = [
  spoken('family-hello', cue('Two people meet beside the family photo. The one at the desk says “До́брий день! Мене́ зва́ти Марі́я.” What’s her name?', [
    ['mariia', 'She gives it right after the greeting.'], ['nina', 'That name hasn’t come up yet.'], ['mama', 'That’s a word for someone in the family.'],
  ])),
  spoken('family-nina', cue('A phone rings while the visitor is speaking. Mariia says “Повторі́ть, будь ла́ска.” This time she hears “Мене́ зва́ти Ні́на.” Who is the visitor?', [
    ['nina', 'It comes straight after Мене́ зва́ти.'], ['mariia', 'She’s the one at the desk.'], ['andrii', 'His name isn’t in the conversation.'],
  ])),
  ask('Nina points and asks “А хто це?” Mariia answers “Це моя́ ма́ма.” Who is Nina pointing to?', 'tse-moia-mama', [
    ['The woman in red', 'Моя́ ма́ма means “my mum”.'], ['The man in green', 'Та́то means “dad”. Mariia says ма́ма.'], ['The ginger cat', 'Кіт means “cat”. Mariia says ма́ма.'],
  ], { image: prints.family }),
];
export const exercises = { signs, route, captions, box, pointed, slips, stress, labels, visit, postcards, interruption, part, spare, sample };

const listed = new Intl.ListFormat('en-GB');
const reads = (voice: string) => listed.format(Object.values(clips).filter(r => r.voice === voice).map(r => `[${r.uk}](${encodeURI(r.source)})`));
const pages: Record<string, string> = {
  'ph-essential/': 'essential words', 'ph-language/': 'language', 'ph-places/': 'places', 'ph-numbers/': 'numbers', 'ph-education/': 'education',
  'ph-food/': 'food', 'ph-needs/': 'basic needs', 'vocabulary-family/': 'family', 'animals-in-ukrainian-with-audio/': 'animals',
  'ukrainian-national-symbols/': 'national symbols', 'fmu18/': 'open and closed', 'fmu43/': 'exit',
};
const fromAnna = listed.format(Object.entries(pages).map(([page, name]) =>
  `[${name}](${anna}${page}) (${Object.values(clips).filter(r => r.source === anna + page).map(r => r.uk.replace(/[.!?…]+$/, '').trim()).join(', ')})`));

export const lesson: Lesson = {
  number: 9,
  title: 'Review: my first conversation',
  subtitle: 'A card without a picture',
  description: 'Bring back the words of the first eight lessons and have your own first conversation in Ukrainian beside a photograph.',
  everyWordAloud: true,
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
        { exercise: { kind: 'sort', name: 'Open or closed?', instruction: 'Use the signs on the doors to sort the seven places into open and closed.', groups: signs, sounds: byText('metro-word', 'mahazyn-leda', 'kafe', 'shkola', 'restoran', 'kino', 'tualet') } },
        { p: 'At the school there’s more than one door, and people keep going in and out.' },
        { exercise: { kind: 'quiz', name: 'Which door?', instruction: 'Read both signs aloud, then choose the door.', questions: route } },
      ],
    },
    {
      id: 'wall', title: 'The wall of pictures',
      blocks: [
        { p: 'Mariia’s дру́зі, her friends, hung the pictures last night. Eight of the pictures have a number and no caption.' },
        { scene: wall },
        { exercise: { kind: 'match', name: 'Eight prints', instruction: 'Match each caption to the number of its print.', pairs: captions, sounds: byText('kit', 'more', 'cholovik', 'mak', 'khlib', 'zhinka', 'sik', 'kino') } },
        { p: 'A small boy has already tried to help. He has put the caption for the cat under the picture of the juice.' },
        { scene: misplaced },
        talk('boy'),
        { scene: scene('reader-and-cat') },
        { p: 'The other captions are in a box, filed by their first letter. Four of them have slipped out.' },
        { exercise: { kind: 'order', name: 'Back in the box', instruction: 'Look at the first letters and tap the captions in the order of the Ukrainian alphabet.', items: box.map(key => clips[key].uk), correct_order: [2, 3, 0, 1],
          explanation: 'The order is Б, Ґ, І, Ш. The last letter of борщ gives two sounds, ш and ч. In ґу́дзик the letters д and з together give one sound. The apostrophe in ім’я́ keeps м hard.',
          sounds: byText(...box) } },
        { p: 'The boy walks along the wall with Nina and points at everything he sees.' },
        { pictures: [prints.soup] },
        talk('what'),
        { p: 'He’s got plenty more questions.' },
        { scene: pointing },
        { exercise: { kind: 'quiz', name: 'The boy’s questions', instruction: 'Work from print 1 to print 4. Choose Хто or Що for each, ask the whole question with це aloud and answer it.', questions: pointed } },
        { p: 'His sister has a question of her own. She can’t see her parents in the crowd. Nina has just seen both of them wave.' },
        talk('girl'),
      ],
    },
    {
      id: 'card', title: 'The loose card',
      blocks: [
        { p: 'At the end of the wall a white card is lying on the floor. There are two prints above it. One shows a city, мі́сто, and the other the sea, мо́ре.' },
        { scene: pair },
        { p: 'The card is written by hand. So are the name in the guest book and the word on the map beside it.' },
        { exercise: { kind: 'quiz', name: 'Four things written by hand', instruction: 'Read the handwriting aloud, then choose the same word or words in print.', questions: slips } },
        { p: 'Now Nina is puzzled. The card has a name and the words “my friends” on it. But there’s nobody on the bridge and nobody in the boat.' },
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
        { p: 'Somebody here must know about the card. Nina goes towards the desk and waits her turn. A friend is talking to the woman there.' },
        talk('friend'),
        { p: 'With a stranger Mariia chooses other words. Earlier this morning, before Nina came in, a visitor walked up to her desk.' },
        { exercise: { kind: 'quiz', name: 'One visitor, five moments', instruction: 'Choose what Mariia says, then say it aloud.', questions: visit } },
        { p: 'Here’s the whole visit.' },
        talk('visitor'),
        { heading: 'Counting postcards' },
        { p: 'There are postcards on the desk. The words for “one” and “two” change with the word you count. It’s easiest to learn “one” in pairs, as with “my cat” and “my city”.' },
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
        { p: 'It’s Nina’s turn. She has brought the card and the print of the city, and she wants to ask about both. The exhibition has prints of several cities, so she isn’t sure which one this is.' },
        { conversation: conversation('first-meeting'), table: rows('first-meeting', 0, 10) },
        { p: 'Mariia turns the print over. On the back there’s a photo of two people.' },
        { pictures: [prints.friends] },
        { table: rows('first-meeting', 10) },
        { p: 'So the name on the card is hers, and the two people on the back are her friends. The card goes under the city.' },
        { exercise: { kind: 'quiz', name: 'The bang of the door', instruction: 'Read the conversation aloud, then answer from memory.', questions: interruption } },
        { exercise: { kind: 'quiz', name: 'Nina’s part', instruction: 'Cover the conversation and speak Nina’s five turns. Greet the woman. Ask to hear her name again. Give your name and ask about the city. Ask who the people are. Say a warm thank you and goodbye. Then answer the questions to check the phrases you used.', questions: part } },
      ],
    },
    {
      id: 'words', title: 'Words to use again',
      blocks: [
        { p: 'These are the words from the first eight lessons, sorted by when you’ll need them.' },
        { heading: 'To meet someone' },
        { table: [
          ...(['mariia-dobryi-den', 'pryvit', 'mene-zvaty', 'friend-how-are-you', 'dobre', 'family-repeat', 'povtoryty'] as const).map(key => [`**${clips[key].uk}**`, clips[key].en]),
          ['**Будь ла́ска.**', 'Please. You’re welcome.'],
          ...(['visitor-thanks', 'mariia-thanks', 'mariia-goodbye', 'dobranich'] as const).map(key => [`**${clips[key].uk}**`, clips[key].en]),
        ] },
        { heading: 'To talk about people' },
        { list: cards('ya', 'ty', 'vin', 'vona', 'khto', 'imia', 'mama', 'tato', 'zhinka', 'cholovik', 'druh', 'podruha', 'druzi', 'zhyvu-leda'), columns: 2 },
        { heading: 'To find your way' },
        { list: cards('de', 'tut', 'tam', 'shkola', 'mahazyn-leda', 'kafe', 'restoran', 'metro-word', 'tualet', 'vkhid', 'uvaha', 'misto', 'ukraina'), columns: 2 },
        { table: [['**ви́хід**', 'exit'], ['**відчи́нено**', 'it’s open'], ['**зачи́нено**', 'it’s closed'], ['**столи́ця**', 'capital city'], ['**Ки́їв — столи́ця.**', 'Kyiv is the capital.']] },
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
        { p: 'Beside the big family portrait there’s room for one more picture. Mariia has brought a photo of her own family, taken in Kyiv.' },
        { pictures: [prints.family] },
        { p: 'This time you’re at the desk, and the visitor is a stranger. You can be Mariia or yourself.' },
        { table: [
          ['1', 'The visitor comes in.', 'You greet them.'],
          ['2', 'The visitor waits.', 'You give your name.'],
          ['3', 'The visitor says a name, but a phone rings and you miss it.', 'You ask to hear it again.'],
          ['4', 'The visitor says the name again and asks if this is Kyiv.', 'You say yes.'],
          ['5', 'The visitor points to someone in the photo.', 'You say who it is.'],
          ['6', 'The visitor thanks you.', 'You answer and say goodbye.'],
        ], head: ['Turn', 'The visitor', 'You'] },
        { exercise: { kind: 'quiz', name: 'Your first conversation', instruction: 'Speak first and leave the questions for later. With a partner, take one part each and then swap, and make sure you both know the other’s name. On your own, read what the visitor does and say your six lines aloud. Did you give your name, ask for the visitor’s again and say who is in the photo? If not, do that turn once more. Then answer three questions about one way it could go.', questions: sample } },
        { p: 'Here’s that conversation from start to finish.' },
        talk('family-photo'),
        { p: 'Now you’ve met someone in Ukrainian too.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and lines from her pages and podcast, ${fromAnna}.`,
      `For the Shtooka Project, Nicolas Vion recorded Halia Raptova reading ${reads('halia')} and Zhenia Muzyka reading ${reads('zhenia')}. Svitlana Churak reads ${reads('svitlana')} for the same project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg reads ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The recordings were trimmed and their volume adjusted.`,
      `The conversations and some words and phrases use three computer-made voices from [Google Gemini](${google}). Leda reads Mariia, the girl and the words and phrases. Gacrux reads Nina. Puck reads Andrii, the boy and the visitor.`,
      'The illustrations and handwriting are by Learn Ukrainian ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The framed portrait draws on [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko in the Ivan Honchar Museum in Kyiv.',
    ],
  },
};
