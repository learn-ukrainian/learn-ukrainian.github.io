import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { album, cover, endings, folderStory, icon, joinedIn, reading, sharing, speaks } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const shtooka = (uk: string, en: string) => ({ uk, en, voice: 'halia', source: `${commons}Uk-${bare(uk)}.ogg` });
const line = (voice: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${voice}`, source: gemini });
const olena = line('Leda');
const nina = line('Zephyr');
const bohdan = line('Puck');

export const recordings = {
  // The conversation
  'q-dad': nina('Що ро́бить та́то?', 'What’s Dad doing?'),
  'dad-reads-they-listen': olena('Та́то чита́є, а ді́ти слу́хають.', 'Dad’s reading, and the children are listening.'),
  'and-you': nina('А ти? Ти чита́єш?', 'And you? Are you reading?'),
  'no-listen': olena('Ні, я слу́хаю.', 'No, I’m listening.'),
  'here-you': nina('А тут що ви ро́бите?', 'And here, what are you doing?'),
  together: olena('Ми чита́ємо ра́зом.', 'We’re reading together.'),
  // The six forms
  'i-read': olena('Я чита́ю.', 'I’m reading.'),
  'you-read': nina('Ти чита́єш?', 'Are you reading?'),
  'he-reads': nina('Він чита́є.', 'He’s reading.'),
  'we-read': olena('Ми чита́ємо.', 'We’re reading.'),
  'you-all-read': nina('Ви чита́єте?', 'Are you reading?'),
  'you-read-fact': nina('Ти чита́єш.', 'You’re reading.'),
  'you-all-read-fact': nina('Ви чита́єте.', 'You’re reading.'),
  'they-read': nina('Вони́ чита́ють.', 'They’re reading.'),
  // Other whole lines
  'she-reads': nina('Вона́ чита́є.', 'She’s reading.'),
  'dad-reads': olena('Та́то чита́є.', 'Dad’s reading.'),
  'dad-now': olena('Та́то за́раз чита́є.', 'Dad’s reading now.'),
  'dad-slowly': olena('Та́то чита́є пові́льно.', 'Dad’s reading slowly.'),
  'q-you': ohoiko('Що ви ро́бите?', 'What are you doing?'),
  'q-they': nina('Що вони́ ро́блять?', 'What are they doing?'),
  'they-listen': olena('Вони́ слу́хають.', 'They’re listening.'),
  'marko-draws': olena('Марко́ малю́є.', 'Marko’s drawing.'),
  'he-thinks': olena('Він ду́має.', 'He’s thinking.'),
  'we-walk': olena('Ми гуля́ємо.', 'We’re out for a walk.'),
  'asks-answers': olena('Ні́на пита́є, а Оле́на відповіда́є.', 'Nina asks, and Olena answers.'),
  'nina-together': nina('Ми чита́ємо ра́зом.', 'We’re reading together.'),
  'dad-asks': bohdan('Що ви ро́бите?', 'What are you doing?'),
  'dad-together': bohdan('Вони́ чита́ють ра́зом.', 'They’re reading together.'),
  native: ohoiko('Моя́ рі́дна мо́ва — англі́йська.', 'My native language is English.', 'episode21'),
  // The family’s words
  'he-clever': olena('Він розу́мний.', 'He’s clever.'),
  'he-calm': olena('Він спокі́йний.', 'He’s calm.'),
  'he-serious': olena('Він серйо́зний.', 'He’s serious.'),
  'he-young': olena('Він молоди́й.', 'He’s young.'),
  interesting: olena('Ціка́ва люди́на.', 'An interesting person.'),
  'he-sad': olena('Він сумни́й.', 'He’s sad.'),
  'he-cheerful': olena('Він весе́лий.', 'He’s cheerful.'),
  'he-fifty': olena("Йому́ п'ятдеся́т ро́ків.", 'He’s fifty.'),
  'he-twenty': olena('Йому́ два́дцять ро́ків.', 'He’s twenty.'),

  robyty: ohoiko('роби́ти', 'to do'),
  vony: ohoiko('вони́', 'they'),
  my: ohoiko('ми', 'we'),
  maliuvaty: shtooka('малюва́ти', 'to draw, to paint'),
  dumaty: ohoiko('ду́мати', 'to think'),
  huliaty: ohoiko('гуля́ти', 'to go for a walk', 'ph-children'),
  muzyka: ohoiko('му́зика', 'music', 'ph-education'),
  zaraz: shtooka('за́раз', 'now'),
  hazeta: shtooka('газе́та', 'newspaper'),
  pytaty: shtooka('пита́ти', 'to ask'),
  vidpovidaty: shtooka('відповіда́ти', 'to answer'),

  dytyna: ohoiko('дити́на', 'child'),
  dity: ohoiko('ді́ти', 'children'),
  chytaty: shtooka('чита́ти', 'to read'),
  slukhaty: shtooka('слу́хати', 'to listen'),
  povtoryty: ohoiko('повтори́ти', 'to repeat', 'ph-language'),
  zapytaty: shtooka('запита́ти', 'to ask a question'),
  skazaty: shtooka('сказа́ти', 'to say or tell one thing'),
  kazaty: ohoiko('каза́ти', 'to say, to tell'),
  rozumity: ohoiko('розумі́ти', 'to understand'),
  vyvchaty: shtooka('вивча́ти', 'to learn'),
  povilno: shtooka('пові́льно', 'slowly'),
  mova: shtooka('мо́ва', 'language'),
  ridnyi: shtooka('рі́дний', 'native'),
  ukrainskyi: shtooka('украї́нський', 'Ukrainian'),
  anhliiskyi: shtooka('англі́йський', 'English'),
  slovnyk: ohoiko('словни́к', 'dictionary', 'ph-education'),
  rik: ohoiko('рік', 'year'),
  dvadtsiat: ohoiko('два́дцять', 'twenty', 'ph-numbers'),
  piatdesiat: ohoiko("п'ятдеся́т", 'fifty', 'ph-numbers'),
  veselyi: shtooka('весе́лий', 'cheerful'),
  rozumnyi: shtooka('розу́мний', 'clever'),
  spokiinyi: ohoiko('спокі́йний', 'calm', 'ph-feelings'),
  serioznyi: shtooka('серйо́зний', 'serious'),
  tsikavyi: shtooka('ціка́вий', 'interesting'),
  molodyi: ohoiko('молоди́й', 'young'),
};
type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/lesson-24/${key}.mp3` });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
/** Words that people have recorded, but not well enough: the reasons are in edit-notes.md. A whole line says each one. */
const heardIn = (...rows: [text: string, en: string, line: Key][]) => ({ table: rows.map(([text, en, key]) => [`**${text}**`, en, `{${key}}`]) });
const urls = (...items: Key[]) => Object.fromEntries(items.map(key => [uk(key), sound(key).url]));
const quoted = (key: Key) => `{${key}} “${recordings[key].en}”`;
const turn = (speaker: string, key: Key) => [speaker, `{${key}}`, recordings[key].en];

/** The first option is the right one. The whole line plays only after the choice. */
function ask(question: string, reply: Key, options: [text: string, why: string][], image?: LessonPicture) {
  return {
    question, options: options.map(([text], i) => ({ text, correct: !i })), optionWhy: options.map(([, why]) => why),
    sounds: [sound(reply)], ...(image && { image: { src: image.src, alt: image.alt } }),
  };
}
/** An age is heard, not printed. The whole line follows after the choice. */
function age(name: string, key: Key, reply: Key, options: [text: string, why: string][]) {
  return { ...ask(`How old is ${name}?`, reply, options), host: { kind: 'audio', label: `${name}’s age`, url: sound(key).url } };
}
function match(...items: [Key, right: string, why: string][]) {
  return { pairs: items.map(([key, right, why]) => ({ left: uk(key), right, why })), sounds: urls(...items.map(([key]) => key)) };
}
const anagram = (key: Key, scrambled: string) => ({
  scrambled, answer: bare(uk(key)), hint: recordings[key].en, explanation: `${uk(key)} means “${recordings[key].en}”.`, sound: sound(key),
});
const talk: [string, Key][] = [
  ['Nina', 'q-dad'], ['Olena', 'dad-reads'], ['Nina', 'q-they'], ['Olena', 'they-listen'], ['Nina', 'you-read'], ['Olena', 'no-listen'],
];
const captioned = (picture: LessonPicture, key: Key) => ({ ...picture, caption: quoted(key) });

function joined(text: string) {
  const { width, strokes } = layoutHandwriting(text);
  return {
    width, height: HANDWRITING_HEIGHT, alt: `Joined handwriting for ${text}`,
    svg: `<rect width="${width}" height="${HANDWRITING_HEIGHT}" fill="#fffae8"/>
      <path d="M0 36H${width}M0 60H${width}" stroke="#99bbd2"/>
      <g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" fill="none">
      ${strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('')}</g>`,
  };
}
const links = (voice: string) => new Intl.ListFormat('en-GB').format(keys.filter(key => recordings[key].voice === voice).map(key => `[${uk(key)}](${recordings[key].source})`));

export const lesson: Lesson = {
  number: 24,
  title: 'What are they doing?',
  subtitle: 'One book and one empty chair',
  description: 'Say what everybody in a photo is doing, and change one verb as the speaker changes.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: cover,
    lead: 'On Sunday the book came out while Nina was in the kitchen. On Monday Olena shows her the photos, and Nina has one question after another.',
    text: [
      'Who has the book? Who’s only listening? And who is sitting in the chair that’s empty in the second photo?',
      'By the end you’ll be able to say what each person in a photo is doing. You’ll also hear from one short ending whether somebody means “I”, “we” or “they”. A pen and a sheet of paper will be useful.',
    ],
  },
  parts: [
    { id: 'guests', title: 'Who came to tea', blocks: [
      { p: 'Nina already knows the family’s own words for most of the people at Sunday tea. Andrii mends every computer. Bohdan waits for a late bus without a word of complaint. And cousin Denys never smiles in a photo.' },
      { p: 'There was a surprise guest as well. Do you remember the young man in the rain, the one Mariia took under her umbrella? He came to thank her, and she gave him a chair and a cup of tea. His name is Maksym, and he brought a story about his yellow folder.' },
      { pictures: [captioned(folderStory(false), 'he-sad'), captioned(folderStory(true), 'he-cheerful')] },
      { p: 'He’d left it on a tram, with a month’s work inside. Two days later the driver found him at the same stop and handed it back. When Maksym had finished, Hanna wanted to hear the whole story again.' },
      { exercise: {
        kind: 'quiz', name: 'The family’s words', instruction: 'Choose the line that says what the family thinks. For the last two questions, play the recording and choose the age.',
        questions: [
          ask('Andrii can mend anything. Which line calls him clever?', 'he-clever', [
            [uk('he-clever'), 'This means “He’s clever.”'], [uk('he-calm'), 'This means “He’s calm.” That’s what they say about Bohdan.'], [uk('he-young'), 'This means “He’s young.”'],
          ]),
          ask('The bus is late again, and Bohdan doesn’t mind. Which line calls him calm?', 'he-calm', [
            [uk('he-calm'), 'This means “He’s calm.”'], [uk('he-sad'), 'This means “He’s sad.”'], [uk('he-clever'), 'This means “He’s clever.” That’s Andrii.'],
          ]),
          ask('Denys has the same face in every photo. Which line calls him serious?', 'he-serious', [
            [uk('he-serious'), 'This means “He’s serious.”'], [uk('he-cheerful'), 'This means “He’s cheerful.”'], [uk('he-young'), 'This means “He’s young.” He is, but that isn’t what his face says.'],
          ]),
          ask('Maksym is still a student. Which line is about his age?', 'he-young', [
            [uk('he-young'), 'This means “He’s young.”'], [uk('he-serious'), 'This means “He’s serious.”'], [uk('he-clever'), 'This means “He’s clever.”'],
          ]),
          ask('Hanna could listen to Maksym all evening. What does she call him?', 'interesting', [
            [uk('interesting'), 'This means “An interesting person.”'], [uk('he-sad'), 'This means “He’s sad.” He was, until the driver came back.'], [uk('he-calm'), 'This means “He’s calm.”'],
          ]),
          age('Bohdan', 'piatdesiat', 'he-fifty', [['50', 'Olena’s father is fifty.'], ['15', 'Fifteen is cousin Denys’s age.'], ['40', 'Forty is ten years too few.']]),
          age('Maksym', 'dvadtsiat', 'he-twenty', [['20', 'Maksym is twenty.'], ['12', 'Twelve is cousin Anna’s age.'], ['30', 'Thirty is ten years too many.']]),
        ],
      } },
    ] },
    { id: 'main-text', title: 'Who has the book?', blocks: [
      { scene: reading },
      { p: 'After tea Olena put her camera on the shelf, set the timer and ran back to her chair. In this first photo Nina sees Bohdan’s blue book. She also sees a newspaper in front of Marko and Sofiia, so she thinks the children are reading too. In this house Bohdan is simply “Dad”, and that’s what she calls him.' },
      { table: [turn('Nina', 'q-dad'), turn('Olena', 'dad-reads-they-listen'), turn('Nina', 'and-you'), turn('Olena', 'no-listen')] },
      { p: 'So the newspaper is just lying there. One person has the book, and three people are listening to him.' },
      { p: 'A few minutes later Bohdan went to make more tea. Olena turned the camera a little and set the timer again.' },
      { scene: sharing },
      { table: [turn('Nina', 'here-you'), turn('Olena', 'together')] },
      { p: 'Who has the book now? All three of them do. That’s why Olena needs a new form of the verb.' },
      { exercise: {
        kind: 'order', name: 'Four lines about one photo', instruction: 'Cover the conversation. Nina asks about Dad before she asks about Olena. Put the four lines about the first photo in order.',
        items: (['and-you', 'dad-reads-they-listen', 'no-listen', 'q-dad'] as Key[]).map(uk), correct_order: [3, 1, 0, 2],
        sounds: urls('q-dad', 'dad-reads-they-listen', 'and-you', 'no-listen'),
        explanation: 'Nina asks what Dad is doing, and Olena tells her about him and the children. Then Nina asks about Olena herself. Olena doesn’t have the book, so she says no.',
      } },
    ] },
    { id: 'speaker', title: 'The book stays, the speaker changes', blocks: [
      { p: 'In the first photo Olena was only listening. But late that evening she had the book to herself, and there’s a photo of that too.' },
      { pictures: [captioned(speaks('Olena', 'Nina', true), 'you-read'), captioned(speaks('Olena', 'Olena'), 'i-read')] },
      { p: 'The yellow bubble belongs to the person who’s speaking. Both times it’s Olena who has the book. Nina says “you” to her, and Olena says “I” about herself. The verb has a different ending each time.' },
      { p: 'And when three people share the book? Olena is one of them, so she says {my} (“we”). Nina wasn’t there. For her they are {vony} (“they”).' },
      { pictures: [captioned(speaks('three', 'Olena'), 'we-read'), captioned(speaks('three', 'Nina'), 'they-read')] },
      { p: 'The photo is the same. Only the bubble has moved from the inside to the outside.' },
      { p: 'Two forms are still missing. Nina uses one of them for Bohdan. The other is for talking to all three readers at once.' },
      { pictures: [captioned(speaks('Dad', 'Nina'), 'he-reads'), captioned(speaks('three', 'Nina', true), 'you-all-read')] },
      { p: `That last question has a second use. If Nina wanted to ask Bohdan himself, politely, she’d say exactly the same: ${quoted('you-all-read')}` },
      { heading: 'Six present forms of one verb' },
      { head: ['One', 'More than one'], table: [['{i-read}', '{we-read}'], ['{you-read-fact}', '{you-all-read-fact}'], ['{he-reads}', '{they-read}']] },
      { scene: endings },
      { p: `The dictionary has {chytaty} (“to read”). The ending shows who’s reading. A question needs no other form: {you-read} After “she” it’s the same as after “he”: ${quoted('she-reads')}` },
      { p: `English has “is reading” and “reads”. Ukrainian has one form for both, so {dad-reads} can be about this minute or about every Sunday. When you want to make it clear that you mean this minute, you can add {zaraz} (“now”). ${quoted('dad-now')}` },
      { exercise: {
        kind: 'quiz', name: 'The missing form', instruction: 'Cover the six forms above. The bubble shows who’s speaking. Choose the form that completes the line and say the whole line aloud.',
        questions: [
          ask('Olena has the book and talks about herself. Я\u00a0___.', 'i-read', [['чита́ю', 'Olena says “I” about herself.'], ['чита́є', 'This form is for “he” or “she”.'], ['чита́ємо', 'This form is for “we”. Olena is alone with the book.']], speaks('Olena', 'Olena')),
          ask('Nina asks all three of them. Ви\u00a0___?', 'you-all-read', [['чита́єте', 'Nina is asking more than one person.'], ['чита́єш', 'This form is for talking to one friend.'], ['чита́ють', 'This form talks about people. Nina is talking to them.']], speaks('three', 'Nina', true)),
          ask('Nina says what Bohdan is doing. Він\u00a0___.', 'he-reads', [['чита́є', 'Nina is talking about one man.'], ['чита́ю', 'Only Bohdan could say this about himself.'], ['чита́ють', 'This form is for “they”.']], speaks('Dad', 'Nina')),
          ask('Olena talks about herself, Marko and Sofiia. Ми\u00a0___.', 'we-read', [['чита́ємо', 'Olena is one of the three readers.'], ['чита́ють', 'This form leaves the speaker out.'], ['чита́єте', 'This form is for talking to the three of them.']], speaks('three', 'Olena')),
          ask('Nina asks Olena, her friend. Ти\u00a0___?', 'you-read', [['чита́єш', 'Nina is asking one friend.'], ['чита́є', 'This form would be about somebody else.'], ['чита́єте', 'This form is for several people, or for one person you’re polite to.']], speaks('Olena', 'Nina', true)),
          ask('Nina says what the three of them are doing. Вони́\u00a0___.', 'they-read', [['чита́ють', 'Nina is talking about three people, and she isn’t one of them.'], ['чита́ємо', 'With this form Nina would be reading too.'], ['чита́є', 'This form is for one person.']], speaks('three', 'Nina')),
        ],
      } },
      { heading: 'In the photo or outside it?' },
      { p: 'Here every line is good Ukrainian. In the first two pictures it matters whether the speaker is one of the readers. In the last two it matters how many people she’s talking to.' },
      { exercise: {
        kind: 'quiz', name: 'Whose line is it?', instruction: 'Find the bubble and choose the line that belongs in it. Then say it aloud.',
        questions: [
          ask('Olena is one of the readers. What does she say?', 'we-read', [[uk('we-read'), 'Olena is in the photo and has the book too.'], [uk('they-read'), 'That would be somebody outside the photo.']], speaks('three', 'Olena')),
          ask('Nina is looking at the photo. What does she say?', 'they-read', [[uk('they-read'), 'Nina is outside the photo.'], [uk('we-read'), 'Nina isn’t one of the readers.']], speaks('three', 'Nina')),
          ask('Nina wants to ask one friend. What does she say?', 'you-read', [[uk('you-read'), 'It’s a question to Olena alone.'], [uk('you-all-read'), 'That would be for several people, or for one person you’re polite to.']], speaks('Olena', 'Nina', true)),
          ask('Nina wants to ask all three at once. What does she say?', 'you-all-read', [[uk('you-all-read'), 'It’s a question to three people.'], [uk('you-read'), 'That would be for only one of them.']], speaks('three', 'Nina', true)),
        ],
      } },
      { heading: 'Two questions to keep whole' },
      { p: 'The questions themselves use another verb, {robyty} (“to do”). You’ve heard it twice in the conversation already: {q-dad} {here-you}' },
      { p: 'The endings of this verb are a little different, so it’s easiest to learn two more questions as they stand. Nina asks the first one when she talks to people, or politely to one person. The second is for talking about people.' },
      { table: [turn('To people', 'q-you'), turn('About people', 'q-they')] },
      { p: 'In the first photo she could point at Marko and Sofiia. Olena’s answer has an ending you know.' },
      { table: [turn('Nina', 'q-they'), turn('Olena', 'they-listen')] },
      { words: [{ ...cards('dytyna')[0], image: icon.child }, { ...cards('dity')[0], image: icon.children }] },
      { p: 'Sofiia alone is a {dytyna}. Sofiia and Marko together are {dity}.' },
    ] },
    { id: 'notes', title: 'Notes on the back', blocks: [
      { scene: scene('reader-and-cat') },
      { p: 'Olena wants a caption on the back of every photo. Under this print, which hangs above her desk, she’d write {she-reads} On the back of the second photo there’s already a note from her father.' },
      { scene: joined('вони читають') },
      { p: 'Bohdan was in the kitchen when the camera clicked. He isn’t in the photo, so he has written “they”. Olena has written the note for the photo of herself.' },
      { scene: joined('я читаю') },
      { p: 'In italics the two notes are *вони читають* and *я читаю*. The letter **т** looks like *m* there and in handwriting. It comes once in *читаю* and twice in *читають*. Each **ю** begins with a small upright and is joined to its circle by a short bar.' },
      { p: 'After you’ve copied both notes, can you cover them and write two answers? First you’re Olena, alone with the book, and Nina asks {you-read} Then you’re one of the three readers, and she asks {you-all-read}' },
      { p: 'Your two notes should say {i-read} and {we-read}' },
    ] },
    { id: 'album', title: 'Four more photos', blocks: [
      { p: 'Olena kept the camera close by for the rest of the evening. These four photos already have their captions, so you can take each one as it is.' },
      { pictures: [captioned(album.question, 'q-you'), captioned(album.thinking, 'he-thinks'), captioned(album.drawing, 'marko-draws'), captioned(album.walking, 'we-walk')] },
      { p: 'Why has nobody in the living room answered Mariia? Denys has been looking at the same chess piece for ten minutes. Marko is drawing a cat from memory. By the time she got a reply, half the family wanted some fresh air. Olena is on that walk herself, and you can hear it in the ending.' },
      { scene: scene('flower-painter') },
      { p: 'The verb {maliuvaty} is for a pencil and for a brush, so it means both “to draw” and “to paint”. It gets shorter in the caption. The dictionary form has four syllables, and **малю́є** has three.' },
      { exercise: {
        kind: 'match', name: 'Four photos, four verbs', instruction: 'Say each verb aloud and match it to what happened that evening.',
        ...match(
          ['robyty', 'Mariia wonders what everybody is up to', 'Mariia’s question has the verb “to do” in it.'],
          ['dumaty', 'Denys can’t decide on his next move', 'Denys is thinking.'],
          ['maliuvaty', 'Marko has a pencil in his hand', 'Marko is drawing.'],
          ['huliaty', 'Olena and her parents are out in the park', 'The three of them have gone for a walk.'],
        ),
      } },
      { heading: 'The radio on the shelf' },
      { scene: scene('bandura') },
      { p: 'While the book was open, the radio was silent. Now somebody turns it on, and there’s {muzyka} (“music”). It’s a bandura, a Ukrainian instrument with dozens of strings. The {hazeta} (“newspaper”) is still lying on the table.' },
      { words: [{ ...cards('muzyka')[0], image: icon.music }, { ...cards('hazeta')[0], image: icon.newspaper }] },
      { p: 'Every autumn that same radio brings a different sort of evening to thousands of Ukrainians. Somebody reads a text aloud, and people write it down at home, in schools, in libraries and even at the front. Ukrainian Radio began this [dictation of national unity](https://www.kmu.gov.ua/news/u-den-ukrainskoi-pysemnosti-ta-movy-v-ukraini-tradytsiino-provely-radiodyktant-natsionalnoi-iednosti) in 2000. One person reads, and what are all the others doing? {they-listen}' },
    ] },
    { id: 'slowly', title: 'The same page, slowly', blocks: [
      { p: `Sofiia wants the first page again. She’s three, and it’s a long page. ${quoted('dad-slowly')} The word {povilno} goes after the verb here.` },
      { p: 'Nina knows how Sofiia feels. She understands far more Ukrainian when people take their time. The card from her first class is still in her bag.' },
      { table: [turn('The card', 'native')] },
      { p: 'Beside it is her dictionary, {slovnyk}. It’s {ukrainskyi} (“Ukrainian”) and {anhliiskyi} (“English”) in one. She has underlined {vyvchaty} (“to learn”) and {rozumity} (“to understand”), because she uses them every day.' },
      { heading: 'Question and answer' },
      { p: `What have the two friends been doing all this time? ${quoted('asks-answers')}` },
      { words: [{ ...cards('pytaty')[0], image: icon.asks }, { ...cards('vidpovidaty')[0], image: icon.answers }] },
      { p: 'You know {zapytaty} (“to ask a question”) from lesson 16. It’s a close relative of {pytaty} (“to ask”). For now it’s enough to recognise the new one.' },
      { exercise: {
        kind: 'match', name: 'Six moments in class', instruction: 'Say each verb aloud and match it to the line from lesson 16 that goes with it.',
        ...match(
          ['povtoryty', 'You missed a line. “Please say that again!”', 'You want somebody to repeat the line.'],
          ['zapytaty', 'You put your hand up. “May I ask a question?”', 'You want to ask one question.'],
          ['skazaty', 'You point at something. “Please tell me, what’s this?”', 'You want somebody to tell you one thing.'],
          ['kazaty', 'You invite somebody to speak. “Go ahead!”', 'You want somebody to talk while you listen.'],
          ['chytaty', 'You pass the book on. “Please read!”', 'It’s somebody else’s turn to read.'],
          ['slukhaty', 'You’re about to begin a story. “Please listen.”', 'You want people to listen.'],
        ),
      } },
    ] },
    { id: 'words', title: 'Words for a busy evening', blocks: [
      { heading: 'To use' },
      { list: cards('robyty', 'dumaty', 'maliuvaty', 'huliaty', 'my', 'vony', 'muzyka', 'zaraz') },
      heardIn(['ра́зом', 'together', 'together']),
      { heading: 'To recognise' },
      { list: cards('hazeta', 'pytaty', 'vidpovidaty') },
      { heading: 'From the classroom' },
      { list: cards('chytaty', 'slukhaty', 'povtoryty', 'zapytaty', 'skazaty', 'kazaty', 'vyvchaty', 'rozumity', 'povilno', 'slovnyk', 'mova', 'ridnyi', 'ukrainskyi', 'anhliiskyi') },
      { heading: 'About people' },
      { list: cards('dytyna', 'dity', 'veselyi', 'rozumnyi', 'spokiinyi', 'serioznyi', 'tsikavyi', 'molodyi', 'rik', 'dvadtsiat', 'piatdesiat') },
      heardIn(['люди́на', 'person', 'interesting'], ['сумни́й', 'sad', 'he-sad']),
      { exercise: {
        kind: 'anagram', name: 'Four words in pieces', instruction: 'Cover the word lists. Play the word or use the English clue, and put the letters in order.',
        items: [anagram('vony', 'н и в о'), anagram('muzyka', 'з у а м к и'), anagram('dumaty', 'т у и д а м'), anagram('zaraz', 'р з а з а')],
      } },
    ] },
    { id: 'chair', title: 'The empty chair', blocks: [
      { p: 'Four photos have lost their captions. They need them back before Olena puts the prints in the album.' },
      { exercise: {
        kind: 'quiz', name: 'Back to the photos', instruction: 'Look for the bubble first. Who’s speaking, and who has the book? Choose the caption and say it aloud.',
        questions: [
          ask('Nina says what Bohdan is doing.', 'he-reads', [[uk('he-reads'), 'Bohdan is alone with the book, and Nina is talking about him.'], [uk('they-read'), 'Only one person has the book.'], [uk('they-listen'), 'He’s the one who is reading.']], speaks('Dad', 'Nina')),
          ask('Olena says what the two in the ring are doing.', 'they-listen', [[uk('they-listen'), 'Marko and Sofiia don’t have the book. They’re listening to Bohdan.'], [uk('they-read'), 'The book is in Bohdan’s hands.'], [uk('no-listen'), 'With this line Olena would be talking about herself.']], speaks('children', 'Olena')),
          ask('Olena says what she’s doing.', 'i-read', [[uk('i-read'), 'Olena has the book and is talking about herself.'], [uk('no-listen'), 'Nobody is reading to her in this photo.'], [uk('she-reads'), 'Somebody else could say this about Olena.']], speaks('Olena', 'Olena')),
          ask('Olena says what the three of them are doing.', 'together', [[uk('together'), 'Olena is one of the three readers.'], [uk('they-read'), 'Olena is in the photo herself, so she needs “we”.'], [uk('they-listen'), 'All three of them have the book.']], speaks('three', 'Olena')),
        ],
      } },
      { heading: 'Without the captions' },
      { p: 'The two friends are back at the first photo. Bohdan has the book, and Marko and Sofiia are beside him.' },
      { scene: reading },
      { exercise: {
        kind: 'talk', name: 'What’s everybody doing?', instruction: 'Take Olena’s part and cover the words. Play each of Nina’s questions and answer aloud before you play Olena’s reply. Then swap, so that you ask and Olena answers.',
        exchanges: talk.map(([speaker, key]) => ({ speaker, text: uk(key), translationEn: recordings[key].en, audioUrl: sound(key).url })),
      } },
      { heading: 'The last photo' },
      { p: 'One print has been lying face down the whole time. Olena turns it over.' },
      { scene: joinedIn },
      { p: `Nina had come in from the kitchen, and the chair was free. In all the other photos somebody else had the book. This time she’s one of the readers. Bohdan calls from the kitchen: ${quoted('dad-asks')} What does Nina answer for all four?` },
      { p: 'With a partner, one of you is Nina and answers him. The other is Bohdan, who then tells Mariia in the kitchen what the four of them are doing. Which part of the verb changes when the speaker does? On your own, say both lines before you play them here.' },
      { table: [turn('Nina', 'nina-together'), turn('Bohdan', 'dad-together')] },
      { p: 'Somebody around you is doing something right now too. Is that person reading, thinking or drawing? You have a line for each of them.' },
      { p: 'Next time Nina will be at the front door, and Olena will be somewhere inside. What happens to a name when you call it out? That’s lesson 25.' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads ${links('anna')}.`,
      `Halia Raptova reads ${links('halia')}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). The recordings from Wikimedia Commons and Ukrainian Lessons were trimmed and their volume adjusted.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'The reader and the cat follow [an embroidered shirt from Berezna](https://honchar.org.ua/collections/detail/3275), the painted flower [a watercolour](https://honchar.org.ua/collections/detail/2380) by Nadiia Bilokin and the bandura [an instrument from 1922](https://honchar.org.ua/collections/detail/2135). All three are in the Ivan Honchar Museum in Kyiv.',
      'Learn Ukrainian drew the pictures and the handwriting. Our drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
