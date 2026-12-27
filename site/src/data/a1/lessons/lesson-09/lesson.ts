import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { recordings as first } from '../lesson-01/lesson';
import { cover, doors, loose, looseCard, pair, pointing, prints, street, wall, written } from './pictures';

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
const zephyr = computer('Zephyr');
const puck = computer('Puck');

/** The key is the file name in site/public/audio/a1/lesson-09. */
const own = {
  tse: ohoiko('це', 'this is, these are', 'ph-language/'),
  shcho: ohoiko('що', 'what', 'ph-essential/'),
  ty: ohoiko('ти', 'you (one friend)', 'ph-essential/'),
  yak: ohoiko('як', 'how', 'ph-essential/'),
  vin: ohoiko('він', 'he', 'ph-essential/'),
  tam: ohoiko('там', 'over there', 'ph-places/'),
  ne: ohoiko('не', 'not', 'ph-places/'),
  odyn: ohoiko('оди́н', 'one', 'ph-numbers/'),
  odna: ohoiko('одна́', 'one', 'ph-numbers/'),
  odne: ohoiko('одне́', 'one', 'ph-numbers/'),
  dva: ohoiko('два', 'two', 'ph-numbers/'),
  dvi: ohoiko('дві', 'two', 'ph-numbers/'),
  druh: ohoiko('друг', 'friend', 'ph-education/'),
  podruha: ohoiko('по́друга', 'female friend', 'ph-education/'),
  druzi: ohoiko('дру́зі', 'friends', 'ph-education/'),
  cholovik: ohoiko('чолові́к', 'man', 'ph-essential/'),
  khlib: ohoiko('хліб', 'bread', 'ph-food/'),
  misto: ohoiko('мі́сто', 'city', 'ph-places/'),
  mahazyn: ohoiko('магази́н', 'shop', 'ph-places/'),
  tualet: ohoiko('туале́т', 'toilet', 'ph-needs/'),
  telefon: ohoiko('телефо́н', 'phone', 'ph-needs/'),
  ukraina: ohoiko('Украї́на', 'Ukraine', 'express-support-to-ukrainians/'),
  mii: ohoiko('мій', 'my', 'ph-essential/'),
  velykyi: ohoiko('вели́кий', 'big', 'ph-essential/'),
  harnyi: ohoiko('га́рний', 'beautiful, nice', 'ph-essential/'),
  duzhe: ohoiko('ду́же', 'very', 'ph-essential/'),
  povtoryty: ohoiko('повтори́ти', 'to repeat', 'ph-language/'),
  diakuiu: ohoiko('Дя́кую!', 'Thank you!', 'ph-essential/'),
  thanks: ohoiko('Ду́же дя́кую!', 'Thank you very much!', 'ph-essential/'),
  welcome: ohoiko('Будь ла́ска.', 'Please. You’re welcome.', 'ph-essential/'),
  goodbye: ohoiko('До поба́чення!', 'Goodbye!', 'ph-essential/'),
  // From her podcast lessons 1, 4 and 11.
  'yak-spravy': ohoiko('Як спра́ви?', 'How are you?', 'episode1/'),
  zhyvu: ohoiko('живу́', 'I live', 'episode4/'),
  repeat: ohoiko('Повторі́ть, будь ла́ска.', 'Could you say that again, please?', 'episode11/'),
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
  more: { uk: 'мо́ре', en: 'sea', voice: 'tohaomg', source: commons + 'LL-Q8798_(ukr)-Tohaomg-Жовте_море.wav' },
  // Each person keeps one voice: Nina is Zephyr, Mariia and the girl are Leda, Andrii, the boy and the visitor are Puck.
  photo: puck('Що це? Це фо́то.', 'What’s this? It’s a photo.'),
  'shcho-tse': puck('Що це?', 'What’s this?'),
  'khto-tse': puck('Хто це?', 'Who’s this?'),
  'tse-kit': puck('Це кіт!', 'This is a cat!'),
  'ni-tse-ne-kit': zephyr('Ні, це не кіт. Це сік.', 'No, this isn’t a cat. This is juice.'),
  'a-de-kit': puck('А де кіт?', 'And where’s the cat?'),
  'kit-tam': zephyr('Кіт там.', 'The cat is over there.'),
  'de-tato': leda('Де та́то?', 'Where’s Dad?'),
  'vin-tam': zephyr('Він там.', 'He’s over there.'),
  'a-mama': leda('А ма́ма?', 'And Mum?'),
  'vona-tut': zephyr('Вона́ тут.', 'She’s here.'),
  'pryvit-yak-spravy': puck('Приві́т! Як спра́ви?', 'Hi! How are you?'),
  'dobre-a-ty-yak': leda('До́бре, дя́кую! А ти як?', 'Fine, thanks! And you?'),
  'nina-dobryi-den': zephyr('До́брий день!', 'Hello!'),
  'mariia-dobryi-den': leda('До́брий день!', 'Hello!'),
  'mene-zvaty-mariia': leda('Мене́ зва́ти Марі́я.', 'My name is Mariia.'),
  'nina-repeat': zephyr('Повторі́ть, будь ла́ска.', 'Could you say that again, please?'),
  'mene-zvaty-nina': zephyr('Мене́ зва́ти Ні́на.', 'My name is Nina.'),
  'tse-kyiv': zephyr('Це Ки́їв?', 'Is this Kyiv?'),
  'tak-city': leda('Так. Я живу́ в Ки́єві.', 'Yes. I live in Kyiv.'),
  'a-khto-tse': zephyr('А хто це?', 'And who are they?'),
  'tse-moi-druzi': leda('Це мої́ дру́зі.', 'These are my friends.'),
  'nina-thanks': zephyr('Ду́же дя́кую!', 'Thank you very much!'),
  'mariia-thanks': leda('Ду́же дя́кую!', 'Thank you very much!'),
  'mariia-welcome': leda('Будь ла́ска.', 'You’re welcome.'),
  'mariia-goodbye': leda('До поба́чення!', 'Goodbye!'),
  'visitor-goodbye': puck('До поба́чення!', 'Goodbye!'),
  'tse-moia-mama': leda('Це моя́ ма́ма.', 'This is my mum.'),
  'moi-druzi': leda('мої́ дру́зі', 'my friends'),
  'kyiv-stolytsia': leda('Ки́їв — столи́ця.', 'Kyiv is the capital.'),
  dobranich: leda('Добра́ніч!', 'Good night!'),
};
const again = {
  mama: first.mama, tato: first.tato, tut: first.tut, tak: first.tak, ni: first.ni, ya: first.ya, khto: first.khto, de: first.de,
  vona: first.vona, den: first.den, try: first.try, kit: first.kit, sik: first.sik, shkola: first.shkola, metro: first.metro,
  restoran: first.restoran, borshch: { ...first.borshch, en: 'beetroot soup' }, gudzyk: first.gudzyk, andrii: first.andrii, kyiv: first.kyiv,
  pryvit: first.pryvit, 'dobryi-den': { ...first['dobryi-den'], en: 'Hello!' }, 'mene-zvaty': first['mene-zvaty'],
  'vowel-a': { ...first['vowel-a'], en: 'and, but, what about…?' }, 'vowel-i': { ...first['vowel-i'], en: 'and' },
  'vowel-u': { ...first['vowel-u'], en: 'in' },
};
export const recordings = { ...again, ...own };
type Key = keyof typeof recordings;
const url = (key: Key) => `/audio/a1/lesson-${key in again ? '01' : '09'}/${key}.mp3`;
const sound = (key: Key): ItemSound => ({ text: recordings[key].uk, url: url(key) });
const cards = (...keys: Key[]) => keys.map(key => ({ ...sound(key), en: recordings[key].en }));
const byText = (...keys: Key[]) => Object.fromEntries(keys.map(key => [recordings[key].uk, url(key)]));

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
  ask(question, choices[0][0], choices.map(([key, why]) => [recordings[key].uk, why]), extra);
/** The learner hears the line of the person who speaks in this scene, whole and in that person's voice. */
const spoken = (line: Key, question: ReturnType<typeof ask>) => ({ ...question, sounds: [sound(line)] });

const signs = {
  'відчи́нено': [
    { text: recordings.metro.uk, why: 'The metro is open.' },
    { text: recordings.mahazyn.uk, why: 'The shop is open.' },
    { text: recordings.kafe.uk, why: 'The café is open, so Nina gets her coffee.' },
    { text: recordings.shkola.uk, why: 'The school is open for the exhibition.' },
  ],
  'зачи́нено': [
    { text: recordings.restoran.uk, why: 'The restaurant is closed.' },
    { text: recordings.kino.uk, why: 'The cinema is closed.' },
    { text: recordings.tualet.uk, why: 'The toilet by the metro is closed.' },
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
  ask('A visitor waves and says “До поба́чення!” Which door is he looking for?', 'visitor-goodbye', [
    ['Door B', 'He’s saying goodbye, so he needs ви́хід, the way out.'], ['Door A', 'Вхід is the way in, and he’s leaving.'],
  ], { image: doors('ВХІД', 'ВИХІД') }),
];

const captions = ([
  ['kit', 5], ['more', 4], ['cholovik', 2], ['mak', 1], ['khlib', 8], ['zhinka', 6], ['sik', 3], ['kino', 7],
] as const).map(([key, number]) => ({
  left: recordings[key].uk, right: `Print ${number}`, why: `${recordings[key].uk} means “${recordings[key].en}”.`,
}));
const box: Key[] = ['imia', 'shkola', 'borshch', 'gudzyk'];

const pointed = (['borshch', 'zhinka', 'telefon', 'cholovik'] as const).map((key, i) => {
  const who: Choice = ['Хто', 'Хто asks about a person or an animal.'];
  const what: Choice = ['Що', 'Що asks about a thing.'];
  const person = key === 'zhinka' || key === 'cholovik';
  const [[word, why], other] = person ? [who, what] : [what, who];
  return ask(`Print ${i + 1}. ___ це?`, person ? 'khto-tse' : 'shcho-tse', [[word, `${recordings[key].uk} means “${recordings[key].en}”. ${why}`], other]);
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
] as const).map(([key, image, prompt]) => ({ prompt, answers: [recordings[key].uk.replace('́', '')], sound: sound(key), image: prints[image] }));

const visit = [
  spoken('mariia-dobryi-den', cue('The visitor is an older man, and Mariia has never met him. How does she greet him?', [
    ['dobryi-den', 'It’s polite, and it suits someone she’s never met.'],
    ['pryvit', 'Приві́т! is for Andrii and her other friends.'], ['goodbye', 'That’s for the end of the visit.'],
  ])),
  ask('She wants to tell him her name. How does she begin?', 'mene-zvaty-mariia', [
    [recordings['mene-zvaty'].uk, 'This begins “My name is …”.'], ['Я живу́ в Ки́єві.', 'That tells him where she lives.'], [recordings['yak-spravy'].uk, 'That means “How are you?”'],
  ]),
  spoken('mariia-thanks', cue('Mariia drops her pen, and he picks it up for her. What does she say?', [
    ['thanks', 'Ду́же makes her thanks warmer.'], ['welcome', 'It can mean “please”. Here she wants to thank him.'], ['yak-spravy', 'That asks how he is.'],
  ])),
  spoken('mariia-welcome', cue('He buys a postcard and says “Дя́кую!” What does Mariia answer?', [
    ['welcome', 'Here будь ла́ска means “You’re welcome.”'], ['repeat', 'She heard him, so there’s nothing to repeat.'], ['dobryi-den', 'They’ve already greeted each other.'],
  ])),
  ask('He’s off to catch his train. What does Mariia say?', 'mariia-goodbye', [
    [recordings.goodbye.uk, 'This is a polite goodbye to someone you’ve just met.'],
    ['Добра́ніч!', 'People say that at bedtime, to wish each other a good night’s sleep.'], [recordings['dobryi-den'].uk, 'That’s for when he comes in.'],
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
    ['repeat', 'It’s polite, and it works for a name, a price or a whole sentence.'],
    ['thanks', 'She says that near the end.'], ['goodbye', 'The conversation has only just started.'],
  ])),
  spoken('mene-zvaty-mariia', cue('Which name does Nina hear when the woman repeats it?', [
    ['mariia', 'It’s the name on the first line of the card.'], ['nina', 'The woman says a different name.'], ['andrii', 'He isn’t in this conversation.'],
  ])),
  spoken('mene-zvaty-nina', cue('Which name does the visitor give?', [
    ['nina', 'She says it straight after Мене́ зва́ти.'], ['mariia', 'That’s the woman at the desk.'], ['andrii', 'Nobody gives that name here.'],
  ])),
];
const part = [
  spoken('nina-dobryi-den', cue('Nina reaches the desk. What does she say first?', [
    ['dobryi-den', 'They’ve never met, so she uses the polite greeting.'], ['thanks', 'There’s nothing to thank anyone for yet.'], ['pryvit', 'That’s for a friend.'],
  ])),
  spoken('nina-repeat', cue('She didn’t catch the name. What does she say?', [
    ['repeat', 'Повторі́ть asks to hear it again. Будь ла́ска makes it polite.'], ['goodbye', 'That would end the conversation.'], ['welcome', 'By itself it can mean “please”, but it doesn’t say what she needs.'],
  ])),
  ask('How does she begin when she gives her own name?', 'mene-zvaty-nina', [
    [recordings['mene-zvaty'].uk, 'Her name comes straight after it.'], [recordings['yak-spravy'].uk, 'That means “How are you?”'], ['Я живу́ в Ки́єві.', 'That tells people where someone lives.'],
  ]),
  spoken('a-khto-tse', cue('She sees people on the back of the print. Which word goes in “А ___ це?”', [
    ['khto', 'Хто asks about a person or an animal, and she’s pointing at people.'], ['shcho', 'Що asks about things.'], ['de', 'Де asks about a place.'],
  ])),
  spoken('nina-thanks', cue('How does she thank Mariia?', [
    ['thanks', 'It means “Thank you very much!”'], ['welcome', 'That’s how Mariia answers her thanks.'], ['goodbye', 'That means “Goodbye!”'],
  ])),
];

const spare = ([
  ['druh', 'р г у д', 'Print 1. Andrii and a …', 'друг is “friend”. Two or more are дру́зі.'],
  ['metro', 'о р м т е', 'Print 2. Nina’s way here this morning', 'метро́ means “metro”. The stress is on the last vowel.'],
  ['khlib', 'б і л х', 'Print 3. Fresh from the shop', 'хліб means “bread”.'],
  ['misto', 'т о м с і', 'Print 4. A place with many streets', 'мі́сто means “city”.'],
] as const).map(([key, scrambled, hint, explanation]) => ({ scrambled, hint, explanation, answer: recordings[key].uk.replace('́', ''), sound: sound(key) }));

const sample = [
  spoken('mene-zvaty-mariia', cue('Two people meet beside the family photo. The one at the desk says “До́брий день! Мене́ зва́ти Марі́я.” What’s her name?', [
    ['mariia', 'She gives it right after the greeting.'], ['nina', 'That name hasn’t come up yet.'], ['mama', 'That’s a word for someone in the family.'],
  ])),
  spoken('mene-zvaty-nina', cue('A phone rings while the visitor is speaking. Mariia says “Повторі́ть, будь ла́ска.” This time she hears “Мене́ зва́ти Ні́на.” Who is the visitor?', [
    ['nina', 'It comes straight after Мене́ зва́ти.'], ['mariia', 'She’s the one at the desk.'], ['andrii', 'His name isn’t in the conversation.'],
  ])),
  ask('Nina points and asks “А хто це?” Mariia answers “Це моя́ ма́ма.” Who is Nina pointing to?', 'tse-moia-mama', [
    ['The woman in red', 'Моя́ ма́ма means “my mum”.'], ['The man in green', 'Та́то means “dad”. Mariia says ма́ма.'], ['The ginger cat', 'Кіт means “cat”. Mariia says ма́ма.'],
  ], { image: prints.family }),
];
export const exercises = { signs, route, captions, box, pointed, slips, stress, labels, visit, postcards, interruption, part, spare, sample };

const listed = new Intl.ListFormat('en-GB');
const reads = (voice: string) => listed.format(Object.values(recordings).filter(r => r.voice === voice).map(r => `[${r.uk}](${encodeURI(r.source)})`));
const pages: Record<string, string> = {
  'ph-essential/': 'essential words', 'ph-language/': 'language', 'ph-places/': 'places', 'ph-numbers/': 'numbers', 'ph-education/': 'education',
  'ph-food/': 'food', 'ph-needs/': 'basic needs', 'vocabulary-family/': 'family', 'animals-in-ukrainian-with-audio/': 'animals',
  'ukrainian-national-symbols/': 'national symbols', 'express-support-to-ukrainians/': 'support for Ukraine',
  'episode1/': 'podcast lesson 1', 'episode4/': 'podcast lesson 4', 'episode11/': 'podcast lesson 11',
};
const fromAnna = listed.format(Object.entries(pages).map(([page, name]) =>
  `[${name}](${anna}${page}) (${Object.values(recordings).filter(r => r.source === anna + page).map(r => r.uk.replace(/[.!?…]+$/, '').trim()).join(', ')})`));

export const lesson: Lesson = {
  number: 9,
  title: 'Review: my first conversation',
  subtitle: 'A card without a picture',
  description: 'Bring back the words of the first eight lessons and have your own first conversation in Ukrainian beside a photograph.',
  sounds: Object.fromEntries((Object.keys(recordings) as Key[]).map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'A small white card is lying on the floor. Which picture does it belong to?',
    text: [
      'There’s a photo exhibition at the school today. {mariia} is at the desk when {nina} comes in. They’ve never met.',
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
        { exercise: { kind: 'sort', name: 'Open or closed?', instruction: 'Use the signs on the doors to sort the seven places into open and closed.', groups: signs, sounds: byText('metro', 'mahazyn', 'kafe', 'shkola', 'restoran', 'kino', 'tualet') } },
        { p: 'At the school there’s more than one door, and people keep going in and out.' },
        { exercise: { kind: 'quiz', name: 'Which door?', instruction: 'Read both signs aloud, then choose the door.', questions: route } },
      ],
    },
    {
      id: 'wall', title: 'The wall of pictures',
      blocks: [
        { p: 'Mariia’s {druzi}, her friends, hung the pictures last night. Eight of the pictures have a number and no caption.' },
        { scene: wall },
        { exercise: { kind: 'match', name: 'Eight prints', instruction: 'Match each caption to the number of its print.', pairs: captions, sounds: byText('kit', 'more', 'cholovik', 'mak', 'khlib', 'zhinka', 'sik', 'kino') } },
        { p: 'A small boy has already tried to help. He has put the caption for the cat under the picture of the juice.' },
        { table: [
          ['Boy', '{tse-kit}', 'This is a cat!'], ['Nina', '{ni-tse-ne-kit}', 'No, this isn’t a cat. This is juice.'],
          ['Boy', '{a-de-kit}', 'And where’s the cat?'], ['Nina', '{kit-tam}', 'The cat is over there.'],
        ] },
        { scene: scene('reader-and-cat') },
        { p: 'The other captions are in a box, filed by their first letter. Four of them have slipped out.' },
        { exercise: { kind: 'order', name: 'Back in the box', instruction: 'Look at the first letters and tap the captions in the order of the Ukrainian alphabet.', items: box.map(key => recordings[key].uk), correct_order: [2, 3, 0, 1],
          explanation: 'The order is Б, Ґ, І, Ш. The last letter of борщ gives two sounds, ш and ч. In ґу́дзик the letters д and з together give one sound. The apostrophe in ім’я́ keeps м hard.',
          sounds: byText(...box) } },
        { p: 'The boy walks along the wall with Nina and points at everything he sees. {photo} “What’s this? It’s a photo.” He’s got plenty more questions.' },
        { scene: pointing },
        { exercise: { kind: 'quiz', name: 'The boy’s questions', instruction: 'Work from print 1 to print 4. Choose Хто or Що for each, ask the whole question with це aloud and answer it.', questions: pointed } },
        { p: 'His sister has a question of her own. She can’t see her parents.' },
        { table: [
          ['Girl', '{de-tato}', 'Where’s Dad?'], ['Nina', '{vin-tam}', 'He’s over there.'],
          ['Girl', '{a-mama}', 'And Mum?'], ['Nina', '{vona-tut}', 'She’s here.'],
        ] },
      ],
    },
    {
      id: 'card', title: 'The loose card',
      blocks: [
        { p: 'At the end of the wall a white card is lying on the floor. There are two prints above it. One shows a {misto} and the other the {more}.' },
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
        { table: [
          ['Andrii', '{pryvit-yak-spravy}', 'Hi! How are you?'], ['Mariia', '{dobre-a-ty-yak}', 'Fine, thanks! And you?'],
        ] },
        { p: 'With a stranger Mariia chooses other words. Earlier this morning, before Nina came in, a visitor walked up to her desk.' },
        { exercise: { kind: 'quiz', name: 'One visitor, five moments', instruction: 'Choose what Mariia says, then say it aloud.', questions: visit } },
        { heading: 'Counting postcards' },
        { p: 'There are postcards on the desk. The words for “one” and “two” change with the word you count. It’s easiest to learn “one” in pairs, as with “my cat” and “my city”.' },
        { table: [
          ['{odyn} {kit}', 'one cat'], ['{odna} {shkola}', 'one school'], ['{odne} {misto}', 'one city'],
        ] },
        { p: '“Two” is {dva} for cats and cities and {dvi} for schools. “Three” is {try} for all of them. After “two” and “three” the words **кіт**, **мі́сто** and **шко́ла** get other endings. Those come much later in the course. For now the numbers are enough.' },
        { exercise: { kind: 'quiz', name: 'Numbers by ear', instruction: 'Mariia counts six piles of postcards. Listen and choose the word you hear.', questions: postcards } },
      ],
    },
    {
      id: 'main-text', title: 'The first meeting',
      blocks: [
        { p: 'It’s Nina’s turn. She has brought the card and the print of the city, and she wants to ask about both. The front door bangs just as the woman says her name.' },
        { table: [
          ['Nina', '{nina-dobryi-den}', 'Hello!'],
          ['Mariia', '{mariia-dobryi-den} {mene-zvaty-mariia}', 'Hello! My name is Mariia.'],
          ['Nina', '{nina-repeat}', 'Could you say that again, please?'],
          ['Mariia', '{mene-zvaty-mariia}', 'My name is Mariia.'],
          ['Nina', '{mene-zvaty-nina} {tse-kyiv}', 'My name is Nina. Is this Kyiv?'],
          ['Mariia', '{tak-city}', 'Yes. I live in Kyiv.'],
        ] },
        { p: 'Mariia turns the print over. On the back there’s a photo of two people.' },
        { pictures: [prints.friends] },
        { table: [
          ['Nina', '{a-khto-tse}', 'And who are they?'],
          ['Mariia', '{tse-moi-druzi}', 'These are my friends.'],
          ['Nina', '{nina-thanks}', 'Thank you very much!'],
          ['Mariia', '{mariia-welcome} {mariia-goodbye}', 'You’re welcome. Goodbye!'],
        ] },
        { p: 'So the name on the card is hers, and the two people on the back are her friends. The card goes under the city.' },
        { exercise: { kind: 'quiz', name: 'The bang of the door', instruction: 'Read the conversation aloud, then answer from memory.', questions: interruption } },
        { exercise: { kind: 'quiz', name: 'Nina’s part', instruction: 'Cover the conversation and speak Nina’s five turns. Greet the woman. Ask to hear her name again. Give your name and ask about the city. Ask who the people are. Say a warm thank you. Then answer the questions to check the phrases you used.', questions: part } },
      ],
    },
    {
      id: 'words', title: 'Words to use again',
      blocks: [
        { p: 'These are the words from the first eight lessons, sorted by when you’ll need them.' },
        { heading: 'To meet someone' },
        { table: [
          ...(['dobryi-den', 'pryvit', 'mene-zvaty', 'yak-spravy', 'dobre', 'repeat', 'povtoryty', 'welcome', 'diakuiu', 'thanks', 'goodbye'] as const).map(key => [`{${key}}`, recordings[key].en]),
          ['{dobranich}', 'Good night!'],
        ] },
        { heading: 'To talk about people' },
        { list: cards('ya', 'ty', 'vin', 'vona', 'khto', 'imia', 'mama', 'tato', 'zhinka', 'cholovik', 'druh', 'podruha', 'druzi', 'zhyvu'), columns: 2 },
        { heading: 'To find your way' },
        { list: cards('de', 'tut', 'tam', 'shkola', 'mahazyn', 'kafe', 'restoran', 'metro', 'tualet', 'vkhid', 'uvaha', 'misto', 'ukraina'), columns: 2 },
        { table: [['**ви́хід**', 'exit'], ['**відчи́нено**', 'it’s open'], ['**зачи́нено**', 'it’s closed'], ['**столи́ця**', 'capital city'], ['{kyiv-stolytsia}', 'Kyiv is the capital.']] },
        { heading: 'To talk about a picture' },
        { list: cards('shcho', 'tse', 'kit', 'sik', 'khlib', 'borshch', 'mak', 'kino', 'more', 'telefon', 'gudzyk', 'dobryi', 'velykyi', 'malenkyi', 'harnyi', 'pysaty'), columns: 2 },
        { p: 'The word for “photo” is **фо́то**, as in {photo}' },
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
        { p: 'Now you’ve met someone in Ukrainian too.' },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads words and lines from her pages and podcast, ${fromAnna}.`,
      `For the Shtooka Project, Nicolas Vion recorded Halia Raptova reading ${reads('halia')} and Zhenia Muzyka reading ${reads('zhenia')}. Svitlana Churak reads ${reads('svitlana')} for the same project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)).`,
      `Tohaomg reads ${reads('tohaomg')} for Lingua Libre ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The word for “sea” is the end of a two-word recording. The recordings were trimmed and their volume adjusted.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${google}), called Leda, Zephyr and Puck.`,
      'The illustrations and handwriting are by Learn Ukrainian ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The framed portrait draws on [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180) by Panas Yarmolenko in the Ivan Honchar Museum in Kyiv.',
    ],
  },
};
