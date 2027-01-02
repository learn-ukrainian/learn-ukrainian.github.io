import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { almost, arrival, cats, complete, cover, envelope, icon, neighbours, oldBack, oldPrint, rooms, ruled, school, talk } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const by = (voice: string) => (uk: string, en: string) => ({ uk, en, voice, source: `${commons}Uk-${bare(uk)}.ogg` });
const shtooka = by('halia');
const line = (voice: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${voice}`, source: gemini });
// One voice for each person. The three men speak in separate scenes.
const olena = line('Leda');
const story = line('Leda');
const oksana = line('Leda');
const nina = line('Zephyr');
const mariia = line('Zephyr');
const friend = line('Zephyr');
const bohdan = line('Puck');
const taras = line('Puck');
const pavlo = line('Puck');

export const recordings = {
  // Where everybody is
  'q-they': mariia('Що вони́ ро́блять?', 'What are they doing?'),
  'they-listen': olena('Вони́ слу́хають.', 'They’re listening.'),
  'they-read': mariia('Вони́ чита́ють.', 'They’re reading.'),
  'phone-taras': taras('Слу́хаю!', 'I’m listening!'),
  'q-you': olena('Що ви ро́бите?', 'What are you doing?'),
  'we-walk': taras('Ми гуля́ємо ра́зом.', 'We’re out for a walk together.'),
  'he-thinks': olena('Він за́раз ду́має.', 'He’s thinking now.'),
  // The conversation
  'hi-olena-dad': nina('Оле́но, приві́т! Та́то вдо́ма?', 'Olena, hi! Is your dad at home?'),
  'yes-dad': olena('Так. Та́ту, ти де?', 'Yes. Dad, where are you?'),
  'dad-im-here': bohdan('Я тут!', 'I’m here!'),
  'my-neighbour': olena('Ось мій сусі́д, пан Тара́с.', 'Here’s my neighbour, Mr Taras.'),
  'hello-taras': nina('До́брий день, па́не Тара́се!', 'Hello, Mr Taras!'),
  'taras-hello': taras('До́брий день!', 'Hello!'),
  'mum-over': olena('Ма́мо, сюди́!', 'Mum, over here!'),
  // Calling somebody, or talking about them
  'hi-olena': nina('Оле́но, приві́т!', 'Olena, hi!'),
  'dad-where': olena('Та́ту, ти де?', 'Dad, where are you?'),
  'is-dad': olena('Це мій та́то.', 'This is my dad.'),
  'nina-over': olena('Ні́но, сюди́!', 'Nina, over here!'),
  'mum-home': story('Ма́ма вдо́ма.', 'Mum’s at home.'),
  'mum-home-q': story('Ма́мо, ти вдо́ма?', 'Mum, are you at home?'),
  'dad-here': story('Та́то тут.', 'Dad’s here.'),
  'dad-here-q': story('Та́ту, ти тут?', 'Dad, are you here?'),
  'olena-there': nina('Оле́на там.', 'Olena’s there.'),
  'olena-there-q': nina('Оле́но, ти там?', 'Olena, are you there?'),
  // The neighbours
  'is-taras': olena('Це мій сусі́д, пан Тара́с.', 'This is my neighbour, Mr Taras.'),
  'is-oksana': olena('Це моя́ сусі́дка, па́ні Окса́на.', 'This is my neighbour, Ms Oksana.'),
  'hello-oksana': nina('Добри́день, па́ні Окса́но!', 'Hello, Ms Oksana!'),
  'excuse-taras': nina('Перепро́шую, па́не Тара́се!', 'Excuse me, Mr Taras!'),
  'nina-kyiv': nina('Я Ні́на. Я живу́ в Ки́єві.', 'I’m Nina. I live in Kyiv.'),
  'nice-nina': oksana('Ду́же приє́мно, Ні́но!', 'Pleased to meet you, Nina!'),
  'bike-hi': friend('Оле́но, приві́т! Як ти?', 'Olena, hi! How are you?'),
  'fine-you': olena('Норма́льно! А ти?', 'Fine! And you?'),
  'bike-bye': friend('Норма́льно! Бува́й!', 'Fine! Bye!'),
  // Four envelopes
  'to-taras': story('Добри́день, па́не Тара́се!', 'Hello, Mr Taras!'),
  'to-olena': story('Приві́т, Оле́но!', 'Hi, Olena!'),
  'to-oksana': story('До́брий день, па́ні Окса́но!', 'Hello, Ms Oksana!'),
  'to-dad': story('Та́ту, приві́т!', 'Dad, hi!'),
  // Prints from the shelf
  'which-cat': nina('Яки́й кіт?', 'Which cat?'),
  'old-one': olena('Стари́й.', 'The old one.'),
  'friend-boy': story('Це мій това́риш.', 'This is my friend.'),
  'friend-girl': story('Це моя́ това́ришка.', 'This is my friend.'),
  // In front of the camera
  'our-photo': bohdan('Ось на́ше фо́то!', 'Here’s our photo!'),
  'oksana-home': nina('Па́ні Окса́но, ви вдо́ма?', 'Ms Oksana, are you at home?'),
  'of-course': oksana('Звича́йно!', 'Of course!'),
  'over-please': nina('Сюди́, будь ла́ска!', 'Over here, please!'),
  'quiet-kids': bohdan('Ти́хо, ді́ти!', 'Quiet, children!'),
  'your-name': nina('Ви́бачте! Як вас зва́ти?', 'Excuse me! What’s your name?'),
  'im-pavlo': pavlo('Мене́ зва́ти Павло́.', 'My name is Pavlo.'),
  'nice-pavlo': nina('Ду́же приє́мно!', 'Pleased to meet you!'),
  'dad-quick': olena('Та́ту, сюди́! Шви́дко!', 'Dad, over here! Quickly!'),
  'moment-you': bohdan('За́раз! Оле́но, а ти де?', 'Coming now! Olena, where are you?'),
  'olena-im-here': olena('Я тут!', 'I’m here!'),
  'olena-quick': nina('Оле́но, сюди́! Шви́дко!', 'Olena, over here! Quickly!'),

  pan: shtooka('пан', 'Mr'),
  pani: shtooka('па́ні', 'Ms'),
  susid: shtooka('сусі́д', 'neighbour (a man)'),
  susidka: shtooka('сусі́дка', 'neighbour (a woman)'),
  os: shtooka('ось', 'here is'),
  siudy: story('Сюди́!', 'Over here!'),
  vdoma: shtooka('вдо́ма', 'at home'),
  udoma: shtooka('удо́ма', 'at home'),
  shvydko: story('Шви́дко!', 'Quickly!'),
  zvychaino: ohoiko('звича́йно', 'of course'),
  tykho: story('Ти́хо!', 'Quiet!'),
  pereproshuvaty: shtooka('перепро́шувати', 'to apologise'),
  tovarysh: shtooka('това́риш', 'male friend'),
  tovaryshka: shtooka('това́ришка', 'female friend'),
  dobryden: story('Добри́день!', 'Hello!'),
  uchen: story('Це у́чень.', 'This is a pupil (a boy).'),
  uchenytsia: story('Це учени́ця.', 'This is a pupil (a girl).'),

  tato: ohoiko('та́то', 'dad', 'vocabulary-family'),
  mama: ohoiko('ма́ма', 'mum', 'vocabulary-family'),
  olenaName: by('zhenia')('Оле́на', 'Olena'),
  tut: ohoiko('тут', 'here', 'ph-places'),
  tam: ohoiko('там', 'there', 'ph-places'),
  de: ohoiko('де', 'where'),
  shcho: ohoiko('що', 'what'),
  ty: ohoiko('ти', 'you (one person, informal)'),
  vy: ohoiko('ви', 'you (polite, or several people)'),
  my: ohoiko('ми', 'we'),
  vony: ohoiko('вони́', 'they'),
  mii: ohoiko('мій', 'my'),
  zhinka: shtooka('жі́нка', 'woman'),
  cholovik: ohoiko('чолові́к', 'man'),
  prizvyshche: shtooka('прі́звище', 'surname'),
  staryi: ohoiko('стари́й', 'old'),
  robyty: ohoiko('роби́ти', 'to do'),
  slukhaty: shtooka('слу́хати', 'to listen'),
  dumaty: ohoiko('ду́мати', 'to think'),
  huliaty: ohoiko('гуля́ти', 'to go for a walk', 'ph-children'),
  vybachyty: shtooka('ви́бачити', 'to excuse'),
  zaraz: shtooka('за́раз', 'now'),
  pryvit: ohoiko('приві́т', 'hi'),
  buvai: by('svitlana')('бува́й', 'bye'),
};
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/lesson-25/${key}.mp3` });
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
const anagram = (key: Key, scrambled: string) => ({
  scrambled, answer: bare(uk(key)), hint: recordings[key].en, explanation: `${uk(key)} means “${recordings[key].en}”.`, sound: sound(key),
});
const cues: [Key, right: string, why: string][] = [
  ['tut', 'You answer from the step. You’re already in the right place.', 'Nobody has to move. You’re in this place now.'],
  ['tam', 'You point to a house at the far end of the street.', 'The house is in that place, a long way from you.'],
  ['siudy', 'You wave somebody over from the garden gate.', 'The other person has to come to you.'],
  ['os', 'You hold up the photo that everybody’s been looking for.', 'You’re showing people the thing itself.'],
  ['shvydko', 'There are only three seconds left on the timer.', 'Nobody has time to stroll.'],
  ['tykho', 'You’re on the phone, and the children are singing.', 'You want less noise.'],
];
const lastCalls: [string, Key][] = [['Olena', 'dad-where'], ['Bohdan', 'dad-im-here'], ['Olena', 'dad-quick'], ['Bohdan', 'moment-you'], ['Olena', 'olena-im-here']];
const links = (voice: string) => new Intl.ListFormat('en-GB').format(keys.filter(key => recordings[key].voice === voice).map(key => `[${uk(key)}](${recordings[key].source})`));

export const lesson: Lesson = {
  number: 25,
  title: 'Olena! Dad!',
  subtitle: 'Ten seconds to get everybody in',
  description: 'Call a friend or a relative, introduce a neighbour and greet that neighbour politely by name.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'Olena’s parents have a favourite photo. It shows four friends standing at this very door twenty-five years ago. Today Olena wants to take it again.',
    text: [
      'The camera is ready, with ten seconds on the timer. But whenever one person turns up, another has gone. What can you call out to get the right person to turn round?',
      'By the end of the lesson, you’ll be able to call out to a friend or relative, introduce a neighbour and greet them politely by name. You’ll also practise writing greetings, so a pen and paper will come in handy.',
    ],
  },
  parts: [
    { id: 'rooms', title: 'Where is everybody?', blocks: [
      { p: 'It’s half past two, and the front step is still empty. Olena has looked into every room. Then she rings Taras, who lives next door and belongs in the photo too.' },
      { pictures: [{ ...rooms.listeners, caption: 'In the living room' }, { ...rooms.thinking, caption: 'Between the boxes' }, { ...rooms.walking, caption: 'On the phone with Olena' }] },
      { p: 'The old photo is in one of those boxes. Bohdan packed it away himself, and now he’s trying to remember which box it was.' },
      { p: `Mariia has just talked to Grandmother Hanna. She and Ostap are staying at home with a new book. ${quoted('they-read')} But where are the children? Mariia calls from the kitchen. ${quoted('q-they')}` },
      { p: `Taras answers the phone with one short word, as many Ukrainians do. ${quoted('phone-taras')} Olena asks about him and his wife Oksana. ${quoted('q-you')}` },
      { exercise: {
        kind: 'quiz', name: 'Three answers', instruction: 'Look at the three pictures again. Choose the answer that fits and say it aloud.',
        questions: [
          ask('What does Olena tell Mariia about Marko and Sofiia?', 'they-listen', [
            [uk('they-listen'), 'Both of them have headphones on.'], [uk('they-read'), 'That was about Hanna and Ostap. There’s no book on this sofa.'], ['Я слу́хаю.', 'With this line she’d be talking about herself.'],
          ]),
          ask('What does Taras say about himself and Oksana?', 'we-walk', [
            [uk('we-walk'), 'He’s one of the two, so he says “we”.'], ['Я слу́хаю.', 'This is about one person only, and there are two of them.'], [uk('they-read'), 'This leaves Taras out, and he hasn’t taken a book to the park.'],
          ]),
          ask('How does Olena explain that Bohdan can’t come yet?', 'he-thinks', [
            [uk('he-thinks'), 'There are six boxes, and he can’t remember the right one.'], [uk('they-listen'), 'This is about more than one person. Bohdan is alone with his boxes.'], ['Я слу́хаю.', 'With this line she’d be talking about herself.'],
          ]),
        ],
      } },
      { p: 'You know all four verbs from lesson 24. The dictionary has them as {robyty}, {slukhaty}, {huliaty} and {dumaty}.' },
    ] },
    { id: 'main-text', title: 'Nina at the front door', blocks: [
      { scene: arrival },
      { p: 'At three o’clock Nina rings the bell. Olena has asked her to come because somebody has to keep eight people in one place.' },
      { table: [turn('Nina', 'hi-olena-dad'), turn('Olena', 'yes-dad'), turn('Bohdan', 'dad-im-here')] },
      { p: 'Nina doesn’t need a word for “your” here. She’s asking Olena, so it’s clear whose dad she means. The photo was in the fifth box, and Bohdan stays indoors to polish the frame.' },
      { heading: 'Ten minutes later, out on the step' },
      { scene: neighbours },
      { p: 'Now the two friends are outside, and the neighbours have come through the garden. Taras has known Olena since she was born. Nina has never met him.' },
      { table: [turn('Olena', 'my-neighbour'), turn('Nina', 'hello-taras'), turn('Taras', 'taras-hello'), turn('Olena', 'mum-over')] },
      { p: 'So the neighbours are here, and now Mum is missing. Did you notice the neighbour’s name? Olena and Nina don’t say it in quite the same way, and neither of them has made a mistake.' },
    ] },
    { id: 'calls', title: 'Who turns round?', blocks: [
      { scene: scene('bird-whistles') },
      { p: 'A print of two clay bird whistles from the Carpathians hangs in Olena’s hall. One bird calls and the other answers. Her family does much the same, from room to room.' },
      { p: 'You use one form of a name to talk about someone and another to call out to them. Which letter changes in each pair?' },
      { head: ['Talking about someone', 'Speaking to them'], table: [['{olenaName}', '{hi-olena}'], ['{mama}', '{mum-over}'], ['{tato}', '{dad-where}']] },
      { p: 'It’s the last letter each time. The form you use to address someone is called the vocative. **Оле́на** and **ма́ма** end in **а**, and in a call that becomes **о**. Dad has an ending of his own, from **та́то** to **та́ту**.' },
      { p: `The vocative is only for the person you’re speaking to. ${quoted('is-dad')} Olena says that to Nina, and Dad doesn’t need to turn round. ${quoted('dad-where')} That one is for Dad himself.` },
      { p: `What would Olena call out if she needed Nina? Nina’s name ends in **а** as well. ${quoted('nina-over')}` },
      { p: 'In writing, a comma separates the call from the rest of the line. In everyday speech you may also hear people call somebody with the plain form of the name. The vocative is the standard form, and it’s always a good choice.' },
      { exercise: {
        kind: 'sort', name: 'Calling or talking about?', instruction: 'Look at the first word of each line. Is somebody calling this person, or talking about them?',
        groups: {
          'Calling the person': [
            { text: uk('mum-home-q'), why: 'This says “Mum, are you at home?” The first word ends in о, and Mum should answer.' },
            { text: uk('dad-here-q'), why: 'This says “Dad, are you here?” The first word ends in у, and Dad should answer.' },
            { text: uk('olena-there-q'), why: 'This says “Olena, are you there?” The first word ends in о, and Olena should answer.' },
          ],
          'Talking about the person': [
            { text: uk('mum-home'), why: 'This says “Mum’s at home.” The first word ends in а. You’re talking about Mum.' },
            { text: uk('dad-here'), why: 'This says “Dad’s here.” The first word ends in о. You’re talking about Dad.' },
            { text: uk('olena-there'), why: 'This says “Olena’s there.” The first word ends in а. You’re saying where she is.' },
          ],
        },
        sounds: urls('mum-home-q', 'dad-here-q', 'olena-there-q', 'mum-home', 'dad-here', 'olena-there'),
      } },
      { exercise: {
        kind: 'quiz', name: 'Three calls', instruction: 'Cover the table above. Choose the missing word. Then say the whole line aloud, as if the person were in the next room.',
        questions: [
          ask('The door opens, and Nina sees her friend. **___, приві́т!**', 'hi-olena', [
            ['Оле́но', 'Nina is greeting Olena.'], ['Ма́мо', 'Only her own children would call Mariia this.'], ['Та́ту', 'This is for Dad. He’s still indoors.'],
          ]),
          ask('Olena can’t see her father anywhere. **___, ти де?**', 'dad-where', [
            ['Та́ту', 'Olena is calling her father.'], ['Ма́мо', 'This is for her mother.'], ['Оле́но', 'With this one she’d be calling herself.'],
          ]),
          ask('The neighbours are on the step, but Mariia is still in the kitchen. **___, сюди́!**', 'mum-over', [
            ['Ма́мо', 'Olena is calling her mother.'], ['Та́ту', 'This is for her father.'], ['Оле́но', 'With this one she’d be calling herself.'],
          ]),
        ],
      } },
    ] },
    { id: 'neighbours', title: 'The couple next door', blocks: [
      { scene: scene('meeting-at-the-fence') },
      { p: 'In this print two neighbours say hello over the fence. A man who lives next door is a {susid}. A woman who lives next door is a {susidka}.' },
      { p: 'Olena would never call these two by their first names alone. Before a man’s name she puts {pan} (“Mr”), and before a woman’s {pani} (“Ms”). “Mr Taras” sounds odd in English. In Ukrainian it’s both polite and friendly, and it’s normal with a first name.' },
      { pictures: [captioned(talk('about', 'Taras'), 'is-taras'), captioned(talk('to', 'Taras'), 'hello-taras')] },
      { p: 'On the left Olena is talking about him. On the right Nina is talking to him, and both words change. **Пан** becomes **па́не**, and **Тара́с** becomes **Тара́се**. Each of them gets an extra **е**.' },
      { pictures: [captioned(talk('about', 'Oksana'), 'is-oksana'), captioned(talk('to', 'Oksana'), 'hello-oksana')] },
      { p: '**Па́ні** always stays the same. Only the name after it changes, from **Окса́на** to **Окса́но**, just as with Olena. {dobryden} is the same greeting as **До́брий день**, written as one word, without the **й** and with the stress on **и**.' },
      { exercise: {
        kind: 'quiz', name: 'Introduce or greet?', instruction: 'Cover the pictures above. Who’s talking, and to whom? Choose the line and say it aloud.',
        questions: [
          ask('Olena tells Nina who Taras is.', 'is-taras', [
            [uk('is-taras'), 'She’s talking about Taras, so both words keep their plain form.'], [uk('hello-taras'), 'With this line she’d be greeting Taras himself.'], [uk('is-oksana'), 'This is how she introduces his wife.'],
          ]),
          ask('Nina says hello to Oksana, whom she’s only just met.', 'hello-oksana', [
            [uk('hello-oksana'), 'The line has a polite greeting, “Ms” and the name in the vocative.'], ['Окса́но, приві́т!', 'This is how you greet a friend. Nina has only just met her.'], [uk('is-oksana'), 'This line is about Oksana. It doesn’t greet her.'],
          ]),
          ask('Olena tells Nina who Oksana is.', 'is-oksana', [
            [uk('is-oksana'), 'She’s talking about Oksana, so the name keeps its plain form.'], [uk('hello-oksana'), 'With this line she’d be greeting Oksana herself.'], [uk('is-taras'), 'This is how she introduces Oksana’s husband.'],
          ]),
          ask('Nina says hello to Taras, whom she’s only just met.', 'hello-taras', [
            [uk('hello-taras'), 'Both the title and the name are in the vocative.'], ['Тара́се, приві́т!', 'This is how you greet a friend. Nina has only just met him.'], [uk('is-taras'), 'This line is about Taras. It doesn’t greet him.'],
          ]),
        ],
      } },
      { heading: 'Five seconds or five minutes' },
      { p: 'An old friend of Olena’s cycles past the gate. She’s late for work and doesn’t get off her bike.' },
      { table: [turn('The friend', 'bike-hi'), turn('Olena', 'fine-you'), turn('The friend', 'bike-bye')] },
      { p: 'Friends say {ty} to each other, and so do Olena and her dad. Olena and Nina both use {vy} with the neighbours. Oksana has time for a proper chat, and she’d like to know who Nina is and where she lives.' },
      { table: [turn('Nina', 'nina-kyiv'), turn('Oksana', 'nice-nina')] },
      { p: 'Oksana has just used the vocative too. In the dictionary you’ll find Nina’s verb as **жи́ти** (“to live”).' },
      { p: `Meanwhile Taras is telling Olena about his roses, right in front of the camera. How can Nina interrupt him politely? ${quoted('excuse-taras')} The dictionary form of that first word is {pereproshuvaty} (“to apologise”).` },
    ] },
    { id: 'envelopes', title: 'Four envelopes', blocks: [
      { p: 'Four people will get a print of the new photo. While Bohdan looks for his good shoes, Nina and Olena write a greeting on each envelope. The greeting tells you who the envelope is for.' },
      { scene: ruled('Олено, привіт!') },
      { scene: ruled('Добрий день,', 'пане Тарасе!') },
      { p: 'In italics these greetings are *Олено, привіт!* and *Добрий день, пане Тарасе!* In the first one the comma follows the call. In the second it comes before the call. There’s no space before the comma and one space after it.' },
      { p: 'Once you’ve copied both greetings by hand, can you write a third from memory? It could be for Mum or Dad, using **ма́мо** or **та́ту**.' },
      { exercise: {
        kind: 'quiz', name: 'Whose envelope is it?', instruction: 'Read the handwriting and choose the person who gets the envelope.',
        questions: ([
          ['first', 'to-taras', ['Добридень,', 'пане Тарасе!'], 'Taras', { Taras: 'The envelope says “Mr” and his name.', Oksana: 'Her envelope would say “Ms”.', Bohdan: 'Olena doesn’t call her dad “Mr”.', Olena: 'Nina wouldn’t be so formal with a friend.' }],
          ['second', 'to-olena', ['Привіт, Олено!'], 'Olena', { Olena: 'This is how you greet a friend, with her name in the vocative.', Oksana: 'The second letter of this name is л. In Oksana’s it’s к.', Taras: 'This is a woman’s name.', Bohdan: 'His envelope would say “Dad”.' }],
          ['third', 'to-oksana', ['Добрий день,', 'пані Оксано!'], 'Oksana', { Oksana: 'The envelope says “Ms” and her name.', Olena: 'The second letter of this name is к. In Olena’s it’s л.', Taras: 'His envelope would say “Mr”.', Bohdan: 'His envelope would say “Dad”.' }],
          ['fourth', 'to-dad', ['Тату, привіт!'], 'Bohdan', { Bohdan: 'Olena has written “Dad” on it.', Taras: 'His envelope would say “Mr” and his name.', Olena: 'She’s the one who has written it.', Oksana: 'Her envelope would say “Ms”.' }],
        ] as [string, Key, string[], string, Record<string, string>][]).map(([nth, key, texts, right, why]) =>
          ask(`Who gets the ${nth} envelope?`, key, [[right, why[right]], ...Object.entries(why).filter(([name]) => name !== right)], envelope(...texts))),
      } },
    ] },
    { id: 'shelf', title: 'Prints from the hall shelf', blocks: [
      { p: 'Here’s the photo that all this is about. You know all four friends by now. Can you find Taras without his cap?' },
      { scene: oldPrint },
      { p: 'But who are the two at the edges? Nina turns the photo over.' },
      { scene: oldBack },
      { p: 'Nobody knew them. They just happened to walk past. So the back says only {cholovik} (“man”) and {zhinka} (“woman”). For each of them there’s a line for the first name, **ім\'я́**, and one for the {prizvyshche} (“surname”). After twenty-five years all four lines are still empty.' },
      { heading: 'Which cat?' },
      { p: 'Sofiia would like a cat in the new photo. There are photos of two cats on the shelf.' },
      { pictures: [{ ...cats(false), caption: 'The neighbours’ kitten' }, { ...cats(true), caption: 'Grandmother Hanna’s cat' }] },
      { table: [turn('Nina', 'which-cat'), turn('Olena', 'old-one')] },
      { p: 'The word for a cat is masculine, so “which” is **яки́й** here. Hanna’s cat is asleep at home on his cushion, and Sofiia will hold up the print instead.' },
      { heading: 'Marko’s school photos' },
      { pictures: [captioned(school.friend, 'friend-boy'), captioned(school.girl, 'friend-girl')] },
      { p: 'Marko has written the captions himself. He can use {tovarysh} and {tovaryshka} when he talks about his friends. Nobody calls out to a person with these words, though. Under Soviet rule **това́риш** was the official form of address. Today people say **пан** and **па́ні**.' },
      { words: [{ ...cards('uchen')[0], image: icon.pupil }, { ...cards('uchenytsia')[0], image: icon.girlPupil }] },
    ] },
    { id: 'cues', title: 'Over here, quickly!', blocks: [
      { p: `At last Bohdan comes out with the frame. ${quoted('our-photo')} You can use {os} to show someone a photo or introduce a person, as Olena did with her neighbour.` },
      { p: 'All three lines use “here” in English. What does it mean in each one?' },
      { table: [['{dad-im-here}', '“I’m here!” He’s saying where he is.'], ['{mum-over}', '“Mum, over here!” The speaker wants Mum to come closer.'], ['{our-photo}', '“Here’s our photo!” He’s showing everyone the photo.']] },
      { p: 'With {tut} you say where somebody is, and the opposite is {tam} (“there”). With **сюди́** you ask somebody to come.' },
      { words: [{ ...cards('os')[0], image: icon.here }, { ...cards('siudy')[0], image: icon.over }, { ...cards('shvydko')[0], image: icon.quick }, { ...cards('tykho')[0], image: icon.quiet }] },
      { heading: 'Seven out of eight' },
      { p: 'Oksana went home to fetch her glasses and hasn’t come back. Olena gives Nina the number.' },
      { table: [turn('Nina', 'oksana-home'), turn('Oksana', 'of-course')] },
      { p: `A minute later Oksana comes out of her front door with her glasses on. Nina waves to her across the garden. ${quoted('over-please')}` },
      { p: `Marko and Sofiia have started to sing. Bohdan puts a finger to his lips. ${quoted('quiet-kids')} When you call several people, the form is the usual plural, so **ді́ти** doesn’t change.` },
      { p: 'The word for “at home” has two forms, {vdoma} and {udoma}. The meaning is the same, and the choice depends on the sounds around it. After a vowel you’ll meet **вдо́ма**, as in **ви вдо́ма**. **Удо́ма** often starts a sentence or follows a consonant.' },
      { exercise: {
        kind: 'match', name: 'Six short words', instruction: 'Say each word aloud and match it to the situation where you’d use it.',
        pairs: cues.map(([key, right, why]) => ({ left: uk(key), right, why })), sounds: urls(...cues.map(([key]) => key)),
      } },
    ] },
    { id: 'words', title: 'Words for the front step', blocks: [
      { heading: 'To use' },
      { list: cards('pan', 'pani', 'susid', 'susidka', 'os', 'siudy', 'vdoma', 'udoma', 'shvydko', 'zvychaino', 'tykho') },
      { heading: 'To recognise' },
      { list: cards('excuse-taras', 'tovarysh', 'tovaryshka', 'dobryden', 'uchen', 'uchenytsia') },
      { heading: 'From earlier lessons' },
      { list: cards('tato', 'mama', 'tut', 'tam', 'de', 'shcho', 'which-cat', 'ty', 'vy', 'my', 'vony', 'mii', 'pryvit', 'buvai', 'zhinka', 'cholovik', 'prizvyshche', 'staryi', 'robyty', 'slukhaty', 'dumaty', 'huliaty', 'vybachyty', 'zaraz') },
      { exercise: {
        kind: 'anagram', name: 'Jumbled letters', instruction: 'Cover the word lists. Read the English clue and say the Ukrainian word aloud. You can listen first if you like. Then spell the word.',
        items: [anagram('susid', 'д у с і с'), anagram('susidka', 'к і с а у д с'), anagram('vdoma', 'м а о в д'), anagram('zvychaino', 'й з о и а в н ч')],
      } },
    ] },
    { id: 'timer', title: 'Ten seconds', blocks: [
      { p: 'Olena looks through the camera one last time. What happened when the doorbell rang?' },
      { exercise: {
        kind: 'order', name: 'From the bell to the neighbour', instruction: 'Cover the conversation at the front door. Put the four lines in the order in which people said them.',
        items: (['dad-im-here', 'my-neighbour', 'hi-olena-dad', 'yes-dad'] as Key[]).map(uk), correct_order: [2, 3, 0, 1],
        sounds: urls('hi-olena-dad', 'yes-dad', 'dad-im-here', 'my-neighbour'),
        explanation: 'Nina greets Olena and asks about Dad. Olena says yes and calls him, and he answers. Outside, Olena introduces Taras.',
      } },
      { heading: 'This time somebody asks' },
      { p: 'A man with a ginger beard is walking past the house, just like the man in the old photo. Back then nobody asked. Nina runs after him.' },
      { table: [turn('Nina', 'your-name'), turn('Pavlo', 'im-pavlo'), turn('Nina', 'nice-pavlo')] },
      { p: 'Pavlo would love to be in the photo. There’ll be a name on the back this time.' },
      { heading: 'Where’s Dad?' },
      { p: 'Olena is ready to press the button when she sees that Dad has gone again. His shoes are the wrong colour, it seems.' },
      { exercise: {
        kind: 'talk', name: 'One more call', instruction: 'Play the whole conversation once. Then you’re Olena. Cover her lines. Say each one aloud and play Dad’s reply. Then play Olena’s lines and compare. After that, swap and answer as Bohdan.',
        exchanges: lastCalls.map(([speaker, key]) => ({ speaker, text: uk(key), translationEn: recordings[key].en, audioUrl: sound(key).url })),
      } },
      { p: 'You know {zaraz} as “now”. When Dad calls it out from the other room, he means “Coming now!” But why does Dad ask where Olena is?' },
      { scene: almost },
      { p: 'Everybody’s in place except the person behind the camera. Four seconds are left. What would you call out to her?' },
      { p: quoted('olena-quick') },
      { scene: complete },
      { heading: 'Your own photo' },
      { p: 'Who would stand at your own front door? How about a friend, a relative and a neighbour you’d greet formally? For the relative you have **ма́ма** and **та́то**. Olena can be the friend, and Oksana or Taras the neighbour. How would you call each of them over to the camera?' },
      { p: 'The endings of other names come later in the course. A partner can be all three and answer each call. If you’re on your own, can you say all three aloud and hear how each name ends?' },
      { p: 'The camera clicks, and a few minutes later it clicks once more. By then Bohdan has found something to read. Both photos are waiting for you in lesson 26.' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads ${links('anna')}.`,
      `Halia Raptova reads ${links('halia')}; Zhenia Muzyka reads ${links('zhenia')} and Svitlana Churak reads ${links('svitlana')}. All three recorded for the Shtooka Project, and their recordings are [CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/). Nicolas Vion made the recordings with Halia Raptova and Zhenia Muzyka. The recordings from Wikimedia Commons and Ukrainian Lessons were trimmed and their volume adjusted.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'The whistles follow [a toy by Yurii Iliuk](https://honchar.org.ua/collections/detail/1121) from Kosiv, and the neighbours at the fence follow [a painting by Mariian Pryimak](https://honchar.org.ua/collections/detail/2359). Both are in the Ivan Honchar Museum in Kyiv.',
      'Learn Ukrainian drew the pictures and the handwriting. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
