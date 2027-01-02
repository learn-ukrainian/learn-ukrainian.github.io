import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { ItemSound } from '../../../../components/SayWord';
import { scene } from '../../../../trail-post/art/scenes';
import type { Lesson, LessonPicture } from '../../../../trail-post/lesson/lesson';
import { ageCards, album, close, doorway, envelopes, head, music, outing, shot, speaks, strip, tree } from './pictures';

const anna = 'https://www.ukrainianlessons.com/';
const commons = 'https://commons.wikimedia.org/wiki/File:';
const gemini = 'https://ai.google.dev/gemini-api/docs/speech-generation';
const bare = (text: string) => text.replaceAll('\u0301', '');
const ohoiko = (uk: string, en: string, page = 'ph-essential') => ({ uk, en, voice: 'anna', source: anna + page + '/' });
const shtooka = (uk: string, en: string) => ({ uk, en, voice: 'halia', source: `${commons}Uk-${bare(uk)}.ogg` });
const line = (voice: string) => (uk: string, en: string) => ({ uk, en, voice: `computer-${voice}`, source: gemini });
const olena = line('Leda');
const nina = line('Zephyr');
const andrii = line('Puck');
const story = line('Leda');
export const recordings = {
  // Lesson 18
  simia: ohoiko("сім'я́", 'family'),
  parents: ohoiko('батьки́', 'parents', 'ph-children'),
  brat: ohoiko('брат', 'brother'),
  sister: ohoiko('сестра́', 'sister'),
  syn: ohoiko('син', 'son'),
  father: ohoiko('ба́тько', 'father'),
  grandmother: ohoiko('бабу́ся', 'grandmother'),
  grandfather: ohoiko('діду́сь', 'grandfather'),
  wife: ohoiko('дружи́на', 'wife'),
  child: ohoiko('дити́на', 'child'),
  children: ohoiko('ді́ти', 'children'),
  // Lesson 19
  tvii: ohoiko('твій', 'your (informal, one person)'),
  nash: ohoiko('наш', 'our'),
  vash: ohoiko('ваш', 'your (polite or plural)'),
  yikhnii: ohoiko('ї́хній', 'their'),
  yoho: ohoiko('його́', 'his'),
  yii: ohoiko('її́', 'her'),
  donka: shtooka('до́нька', 'daughter'),
  diadko: ohoiko('дя́дько', 'uncle'),
  titka: ohoiko('ті́тка', 'aunt'),
  // Lesson 20
  buty: ohoiko('бу́ти', 'to be'),
  ye: shtooka('є', 'there is'),
  nemaie: shtooka('нема́є', 'there isn’t'),
  starshyi: shtooka('ста́рший', 'older'),
  molodshyi: shtooka('моло́дший', 'younger'),
  tilky: shtooka('ті́льки', 'only'),
  bahato: shtooka('бага́то', 'a lot'),
  divchyna: shtooka('ді́вчина', 'young woman'),
  khlopets: shtooka('хло́пець', 'young man'),
  mashyna: ohoiko('маши́на', 'car', 'ph-places'),
  maty: ohoiko('ма́ти', 'to have'),
  maiu: ohoiko('Я ма́ю', 'I have'),
  malo: shtooka('ма́ло', 'few'),
  // Lesson 21
  odynadtsiat: ohoiko('одина́дцять', 'eleven', 'ph-numbers'),
  dvanadtsiat: ohoiko('двана́дцять', 'twelve', 'ph-numbers'),
  trynadtsiat: ohoiko('трина́дцять', 'thirteen', 'ph-numbers'),
  chotyrnadtsiat: ohoiko('чотирна́дцять', 'fourteen', 'ph-numbers'),
  piatnadtsiat: ohoiko("п'ятна́дцять", 'fifteen', 'ph-numbers'),
  shistnadtsiat: ohoiko('шістна́дцять', 'sixteen', 'ph-numbers'),
  simnadtsiat: ohoiko('сімна́дцять', 'seventeen', 'ph-numbers'),
  visimnadtsiat: ohoiko('вісімна́дцять', 'eighteen', 'ph-numbers'),
  deviatnadtsiat: ohoiko("дев'ятна́дцять", 'nineteen', 'ph-numbers'),
  dvadtsiat: ohoiko('два́дцять', 'twenty', 'ph-numbers'),
  trydtsiat: ohoiko('три́дцять', 'thirty', 'ph-numbers'),
  sorok: ohoiko('со́рок', 'forty', 'ph-numbers'),
  piatdesiat: ohoiko("п'ятдеся́т", 'fifty', 'ph-numbers'),
  rik: ohoiko('рік', 'year'),
  // Lesson 22
  volossia: ohoiko('воло́сся', 'hair', 'ph-health'),
  oko: shtooka('о́ко', 'eye'),
  ochi: ohoiko('о́чі', 'eyes', 'ph-health'),
  vysokyi: shtooka('висо́кий', 'tall, high'),
  chornyi: ohoiko('чо́рний', 'black'),
  temnyi: shtooka('те́мний', 'dark'),
  svitlyi: shtooka('сві́тлий', 'light, fair'),
  dovhyi: shtooka('до́вгий', 'long'),
  korotkyi: shtooka('коро́ткий', 'short (not long)'),
  // Lesson 23
  veselyi: shtooka('весе́лий', 'cheerful'),
  rozumnyi: shtooka('розу́мний', 'clever'),
  spokiinyi: ohoiko('спокі́йний', 'calm', 'ph-feelings'),
  serioznyi: shtooka('серйо́зний', 'serious'),
  tsikavyi: shtooka('ціка́вий', 'interesting'),
  molodyi: ohoiko('молоди́й', 'young'),
  staryi: ohoiko('стари́й', 'old'),
  // Lesson 24
  robyty: ohoiko('роби́ти', 'to do'),
  vony: ohoiko('вони́', 'they'),
  my: ohoiko('ми', 'we'),
  maliuvaty: shtooka('малюва́ти', 'to draw, to paint'),
  dumaty: ohoiko('ду́мати', 'to think'),
  huliaty: ohoiko('гуля́ти', 'to go for a walk', 'ph-children'),
  muzyka: ohoiko('му́зика', 'music', 'ph-education'),
  zaraz: shtooka('за́раз', 'now'),
  // Lesson 25
  pan: shtooka('пан', 'Mr'),
  pani: shtooka('па́ні', 'Ms'),
  susid: shtooka('сусі́д', 'neighbour (a man)'),
  os: shtooka('ось', 'here is'),
  vdoma: shtooka('вдо́ма', 'at home'),
  zvychaino: ohoiko('звича́йно', 'of course'),

  // The calls and the reading
  dadCall: olena('Та́ту, ти де?', 'Dad, where are you?'),
  neighbourCall: olena('Па́не Тара́се!', 'Mr Taras!'),
  here: story('Сюди́!', 'Over here!'),
  quick: story('Шви́дко!', 'Quickly!'),
  quiet: story('Ти́хо!', 'Quiet!'),
  brotherQ: nina('Оле́но, це твій брат?', 'Olena, is this your brother?'),
  marko: olena('Так, це Марко́, мій моло́дший брат.', 'Yes, this is Marko, my younger brother.'),
  ageQ: nina('Скі́льки йому́ ро́ків?', 'How old is he?'),
  markoAge: olena('Йому́ одина́дцять. Його́ воло́сся сві́тле.', 'He’s eleven. His hair is fair.'),
  nextQ: nina('А хто це?', 'And who’s this?'),
  dad: olena('Це мій та́то. Він ду́же спокі́йний.', 'This is my dad. He’s very calm.'),
  activityQ: nina('Що вони́ ро́блять?', 'What are they doing?'),
  reading: olena('Та́то чита́є, а ді́ти слу́хають.', 'Dad’s reading and the children are listening.'),

  // Around the table
  family: olena("Ось моя́ сім'я́.", 'Here is my family.'),
  both: olena('Це мої́ батьки́.', 'These are my parents.'),
  myWife: andrii('Це моя́ дружи́на.', 'This is my wife.'),
  daughter: olena('Це ї́хня до́нька.', 'This is their daughter.'),
  uncle: olena('Це наш дя́дько.', 'This is our uncle.'),
  yourSon: nina('Це ваш син?', 'Is this your son?'),
  theirSon: olena('Це ї́хній син.', 'This is their son.'),
  hisWife: olena('Це його́ дружи́на.', 'This is his wife.'),
  herPhoto: olena('Це її́ фо́то.', 'This is her photo.'),
  older: olena('У ме́не є ста́рший брат.', 'I have an older brother.'),
  sisterQ: nina('А сестра́?', 'And a sister?'),
  no: olena('Ні, нема́є.', 'No, I don’t.'),
  have: olena('Я ма́ю фо́то.', 'I have a photo.'),
  eleven: olena('Йому́ одина́дцять ро́ків.', 'He’s eleven.'),
  fifty: olena("Йому́ п'ятдеся́т ро́ків.", 'He’s fifty.'),
  tall: olena('Він висо́кий.', 'He’s tall.'),
  black: olena('Його́ воло́сся чо́рне.', 'His hair is black.'),
  mum: olena('Вона́ весе́ла й ду́же до́бра.', 'She’s cheerful and very kind.'),
  calm: olena('Він ду́же спокі́йний.', 'He’s very calm.'),
  young: olena('Він молоди́й.', 'He’s young.'),
  old: olena('Він стари́й.', 'He’s old.'),
  person: story('до́бра люди́на', 'a kind person'),
  together: olena('Ми за́раз ра́зом.', 'We’re together now.'),
  listening: olena('Вони́ слу́хають.', 'They’re listening.'),
  iRead: olena('Я чита́ю.', 'I’m reading.'),
  youRead: nina('Ти чита́єш.', 'You’re reading.'),
  heReads: nina('Він чита́є.', 'He’s reading.'),
  weRead: olena('Ми чита́ємо.', 'We’re reading.'),
  allRead: nina('Ви чита́єте.', 'You’re reading.'),
  theyRead: nina('Вони́ чита́ють.', 'They’re reading.'),
  draws: olena('Марко́ малю́є.', 'Marko’s drawing.'),
  thinks: olena('Він ду́має.', 'He’s thinking.'),
  walk: olena('Ми гуля́ємо.', 'We’re out for a walk.'),
  onlyOne: story('ті́льки одне́', 'only one'),
  whoQ: nina('Хто це?', 'Who’s this?'),
  address: olena("Ні́но, ось моя́ сім'я́.", 'Nina, here is my family.'),
};

type Key = keyof typeof recordings;
const keys = Object.keys(recordings) as Key[];
const uk = (key: Key) => recordings[key].uk;
const sound = (key: Key): ItemSound => ({ text: uk(key), url: `/audio/a1/lesson-26/${key}.mp3` });
const cards = (...items: Key[]) => items.map(key => ({ ...sound(key), en: recordings[key].en }));
const urls = (...items: Key[]) => Object.fromEntries(items.map(key => [uk(key), sound(key).url]));
const links = (voice: string) => new Intl.ListFormat('en-GB').format(keys.filter(key => recordings[key].voice === voice)
  .map(key => `[${uk(key)}](${recordings[key].source})`));

const low = 'низьки́й';
const sad = 'сумни́й';
function match(...items: [Key | 'sad', string, string][]) {
  return {
    pairs: items.map(([key, right, why]) => ({ left: key === 'sad' ? sad : uk(key), right, why })),
    sounds: urls(...items.flatMap(([key]) => key === 'sad' ? [] : [key])),
  };
}

// Quiz shuffles the options. Its answer button comes after the choice, even for a gap.
function ask(question: string, answer: Key, choices: [string, string][], image?: LessonPicture) {
  return {
    question, options: choices.map(([text], i) => ({ text, correct: i === 0 })),
    optionWhy: choices.map(([, why]) => why), sounds: [sound(answer)], image,
  };
}
const teens = ['odynadtsiat', 'dvanadtsiat', 'trynadtsiat', 'chotyrnadtsiat', 'piatnadtsiat',
  'shistnadtsiat', 'simnadtsiat', 'visimnadtsiat', 'deviatnadtsiat'] as const;
const tens = ['trydtsiat', 'piatdesiat', 'dvadtsiat', 'sorok'] as const;
function printNumber(n: number, other: number, last: number) {
  const key = teens[n - 11];
  const choices: [string, string][] = [n, other, last].map(v => [String(v), v === n
    ? `${uk(key)} is ${n}.`
    : `${v} is ${uk(teens[v - 11])}. The recording says ${uk(key)}.`]);
  return {
    ...ask('Which print is it?', key, choices),
    host: { kind: 'audio' as const, label: 'Print number', url: sound(key).url },
  };
}

const readingTurns = ['brotherQ', 'marko', 'ageQ', 'markoAge', 'nextQ', 'dad', 'activityQ', 'reading'] as const;
const speakers = ['Nina', 'Olena'];
const readForms = ['iRead', 'youRead', 'heReads', 'weRead', 'allRead', 'theyRead'] as const;
const views = ['Olena alone', 'Nina to Olena', 'Nina about Dad', 'Olena with the children', 'Nina to all three', 'Nina about all three'];
function readingGap(i: number, j: number, k: number, image: LessonPicture) {
  const [subject] = uk(readForms[i]).split(' ');
  return ask(`${views[i]}. **${subject} ___.**`, readForms[i], [i, j, k].map(n => {
    const [pronoun, verb] = uk(readForms[n]).slice(0, -1).split(' ');
    return [verb, `${verb} goes with ${pronoun}. That means “${recordings[readForms[n]].en}”`];
  }), image);
}

// The course alphabet has no punctuation glyph for an apostrophe. Lift the pen here.
function joined(text: string) {
  const [first, rest] = text.split("'");
  const { width, strokes } = layoutHandwriting(first);
  const tail = rest && layoutHandwriting(rest);
  if (tail) strokes.push({ x: width - 5, d: 'M6 22q2 5 -3 9' },
    ...tail.strokes.map(({ d, x }) => ({ d, x: x + width - 21 })));
  const total = tail ? width + tail.width - 21 : width;
  return {
    width: total, height: HANDWRITING_HEIGHT, alt: `Joined handwriting for ${text}`,
    svg: `<rect width="${total}" height="${HANDWRITING_HEIGHT}" fill="#fffae8"/>
      <path d="M0 36H${total}M0 60H${total}" stroke="#99bbd2"/>
      <g transform="${HANDWRITING_SLANT}" stroke="#193757" stroke-width="2.6" stroke-linecap="round" fill="none">
      ${strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('')}</g>`,
  };
}

export const lesson: Lesson = {
  number: 26,
  title: 'Review: a family photo',
  subtitle: 'Seven people and two prints',
  description: 'Read a conversation about a family photo, write two ages in words and introduce the family from memory.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: scene('family-photo'),
    lead: 'One day Sofiia will open the album and ask, “Which one is me?” After that she’ll want to know about everybody else.',
    text: [
      'So Olena wants to leave her niece a few lines on the back of the new family photo.',
      'This time you’ll introduce the family from memory and answer a question about somebody in the photo. You’ll need something to write with. A family photo of your own would be useful too.',
    ],
  },
  parts: [
    { id: 'timer', title: 'One more turn of the timer', blocks: [
      { p: 'The neighbours have gone home. Andrii and Iryna have come to fetch Sofiia, so this time the photo is just for the family.' },
      { p: 'Do you remember how Olena called Dad and the neighbour in lesson 25? {dadCall} “Dad, where are you?” {neighbourCall} “Mr Taras!” The word {pan} means “Mr”. When you speak to him, both that word and the name go into the vocative.' },
      { exercise: {
        kind: 'match', name: 'The last few seconds', instruction: 'Match each word to the person or the moment it fits.',
        ...match(
          ['pan', 'Before the name Taras', '“Mr” goes before a man’s name.'],
          ['pani', 'Before the name Oksana', '“Ms” goes before a woman’s name. In the vocative this word stays the same, and only the name changes.'],
          ['susid', 'The man next door', 'He’s a neighbour.'],
          ['os', 'Showing a print', 'This word means “here is”. You’re showing somebody the print.'],
          ['here', 'Waving Dad over', 'Over here! You want him to come to you.'],
          ['vdoma', 'Still in the house', 'Someone who hasn’t gone out is at home.'],
          ['quick', 'One second left', 'Quickly! The camera won’t wait.'],
          ['zvychaino', 'A very sure yes', 'Of course. You have no doubts.'],
          ['quiet', 'The baby is asleep', 'Quiet! You don’t want to wake anyone.'],
        ),
      } },
      { p: 'The camera clicks twice, a few minutes apart. This is print A.' },
      { scene: shot(false) },
      { p: 'And here’s print B. What has changed?' },
      { scene: shot(true) },
    ] },
    { id: 'main-text', title: 'Which moment does Nina want to keep?', blocks: [
      { p: 'Nina has one of the two prints in her hand. She already knows everybody in it, but she asks what a stranger to the family might ask. Halfway through, her finger moves to another face. Can you ask each of her questions aloud before you play the reply?' },
      { p: 'A short note about each of the two people will help you later. For which one does Olena give an age and something you can see? What does she say about the other one that you can’t see in the print? And which line tells you whether Nina is holding A or B?' },
      { table: readingTurns.map((key, i) => [speakers[i % 2], `{${key}}`]) },
      { p: 'With the conversation covered, can you find the two people in the print and say Olena’s last reply? The English is in part 10.' },
    ] },
    { id: 'ties', title: 'The family tree', blocks: [
      { p: 'Olena has drawn a family tree in the album. {family} “Here is my family.” She points to the two faces at the top. {both} “These are my parents.”' },
      { scene: tree },
      { p: 'Who is the man in green to Olena? And who is he to Sofiia? You need {brat} for one answer and {father} for the other.' },
      { p: 'Andrii points to Iryna. {myWife} “This is my wife.” Olena follows the line down to Sofiia. {daughter} “This is their daughter.” Before the word for “daughter”, “their” is **ї́хня**. What is it before the word for “son”?' },
      { p: 'The next exercise also has some people who aren’t on this tree. Petro and Olha are Olena’s uncle and aunt, and Denys and Anna are their children. Iryna has brought a photo that she took herself.' },
      { exercise: {
        kind: 'quiz', name: 'Who has the album now?', instruction: 'Cover the examples. Choose the word that fits the speaker’s point of view. Say the complete line before you check.',
        questions: [
          ask('Nina asks her friend Olena alone. **Оле́но, це ___ брат?**', 'brotherQ', [
            ['твій', 'Nina uses the familiar “your” with one friend.'], ['наш', 'That would make him Nina’s brother too.'], ['ї́хній', 'That asks about a brother of other people.'],
          ]),
          ask('Olena speaks for herself and Andrii. Both are pointing to Petro. **Це ___ дя́дько.**', 'uncle', [
            ['наш', 'Petro is Andrii’s uncle too, so Olena says “our”.'], ['ваш', 'That would mean the uncle of the people she’s talking to.'], ['його́', 'That means “his uncle”. It leaves Olena out.'],
          ]),
          ask('Nina points to Marko and asks both his parents directly. **Це ___ син?**', 'yourSon', [
            ['ваш', 'She’s speaking to two people. Both are his parents.'], ['твій', 'This addresses one person informally.'], ['ї́хній', 'That would be a question about the parents. Nina is asking them directly.'],
          ]),
          ask('Olena points from Petro and Olha to Denys. She means both parents. **Це ___ син.**', 'theirSon', [
            ['ї́хній', 'Denys has two parents, so it’s “their”. Before the word for “son” it ends in й.'], ['її́', 'That means “her son” and leaves Petro out.'], ['наш', 'That would make Olena one of his parents.'],
          ]),
          ask('Olena has been talking about Andrii. Now she introduces Iryna. **Це ___ дружи́на.**', 'hisWife', [
            ['його́', 'Iryna is Andrii’s wife, so Olena says “his”.'], ['її́', 'That means “her”. Olena has been talking about Andrii.'], ['моя́', 'Only Andrii could say “my wife” here.'],
          ]),
          ask('Olena holds up the photo that Iryna took. **Це ___ фо́то.**', 'herPhoto', [
            ['її́', 'It’s Iryna’s, so Olena says “her photo”.'], ['його́', 'That means “his photo”.'],
          ]),
        ],
      } },
      { heading: 'Two brothers, one question left' },
      { p: 'Marko is Olena’s younger brother. She has another one. {older} “I have an older brother.” Nina asks {sisterQ} “And a sister?” Olena shakes her head. {no} “No, I don’t.”' },
      { p: 'Olena’s grandparents Hanna and Ostap missed the whole afternoon, but Olena can tell them {have} “I have a photo.” This line starts with the word for “I”.' },
      { exercise: {
        kind: 'quiz', name: 'Olena’s three replies', instruction: 'Hide the examples. Fill each gap with the word that makes the reply true.',
        questions: [
          ask('Yes, Andrii is older. **У ме́не ___ ста́рший брат.**', 'older', [
            ['є', 'Word for word, the line says “with me there is an older brother”.'], ['нема́є', 'This would mean that she hasn’t got one, and the two words after it would need different endings.'], ['ма́ю', 'This verb doesn’t go with this opening.'],
          ]),
          ask('A sister? Olena shakes her head. **Ні, ___.**', 'no', [
            ['нема́є', 'The short answer is complete without the word for “sister”.'], ['є', 'This would mean that she has one.'], ['ма́ю', 'This would mean that she has one too.'],
          ]),
          ask('Yes, she has a photo to show. **Я ___ фо́то.**', 'have', [
            ['ма́ю', 'The line starts with the word for “I”, so the verb ends in ю.'], ['є', 'This word goes with the longer opening from the first line.'], ['нема́є', 'This word means that something isn’t there, and it can’t follow “I”.'],
          ]),
        ],
      } },
    ] },
    { id: 'numbers', title: 'Numbers and ages on the prints', blocks: [
      { p: 'The photo shop stamps a number on every print. There’s an 18 on a picture of Nina as a baby. That’s why Olena would rather write the ages in words.' },
      { exercise: {
        kind: 'quiz', name: 'Nine prints at the counter', instruction: 'The shop is calling out nine prints. Listen to each number and choose the print.',
        questions: [[16, 17, 18], [11, 12, 14], [19, 17, 15], [14, 13, 12], [17, 16, 19],
          [13, 14, 18], [15, 19, 16], [18, 11, 17], [12, 11, 13]].map(([n, a, b]) => printNumber(n, a, b)),
      } },
      { exercise: {
        kind: 'type', name: 'The next four orders', instruction: 'Now the shop calls out four bigger numbers. Listen and type each one as a word. You don’t need the stress mark.',
        items: tens.map((key, i) => ({ prompt: `Order ${i + 1}`, answers: [bare(uk(key))], sound: sound(key) })),
        rows: [["'", 'а', 'в', 'д', 'е'], ['и', 'к', 'о', 'п', 'р'], ['с', 'т', 'ц', 'ь', 'я']],
      } },
      { heading: 'Two ages in words' },
      { p: 'Marko’s age was in the conversation. Dad’s is new here. {fifty} “He’s fifty.” Both captions end with **ро́ків** (“years”), even though 11 has a 1 at the end.' },
      { p: `These are the two numbers in italics, *одинадцять* and *п'ятдесят*. The first one ends in a soft sign. The second has an apostrophe after the first letter, and that’s where you lift your pen.` },
      { scene: joined('одинадцять') },
      { scene: joined("п'ятдесят") },
      { p: 'Once you’ve copied each number, can you cover the models and write a caption for Marko and one for Bohdan from memory? Each has the name in English, a dash, the age in Ukrainian words and **ро́ків**. To read a caption aloud as a sentence, you start with **йому́** instead of the name. You can check both in part 10.' },
    ] },
    { id: 'portraits', title: 'What a print can’t show', blocks: [
      { p: 'Olena wants to add a line about her father. She could write {tall} “He’s tall.” Or {black} “His hair is black.” But will Sofiia need to be told that?' },
      { pictures: [{ src: head('Bohdan'), alt: 'The man with the moustache.' }, { src: head('Mariia'), alt: 'The woman with glasses.' }] },
      { p: 'Here’s Andrii again beside the two entrances in Lutsk. One word fits both him and the first entrance. The word for the second entrance is best kept for things. About a person it can sound insulting, because it also means “dishonest”.' },
      { pictures: [doorway(false), doorway(true)] },
      { exercise: {
        kind: 'sort', name: 'A measuring tape or a colour chart?', instruction: 'Sort the seven words. Is each one about height, shade or length?',
        groups: {
          Height: [{ text: uk('vysokyi'), why: 'Think of the high arch above Andrii.' }, { text: low, why: 'He’d have to duck at the low door.' }],
          Shade: [{ text: uk('chornyi'), why: 'Black is the colour of Bohdan’s hair.' }, { text: uk('temnyi'), why: 'Dark hair can be brown too.' },
            { text: uk('svitlyi'), why: 'Fair hair is light in colour.' }],
          Length: [{ text: uk('dovhyi'), why: 'Long hair can reach your shoulders.' }, { text: uk('korotkyi'), why: 'Short hair ends well above them.' }],
        },
        sounds: urls('vysokyi', 'chornyi', 'temnyi', 'svitlyi', 'dovhyi', 'korotkyi'),
      } },
      { p: 'In lesson 23 Olena told Nina what her parents are like. {mum} {calm} Which parent does she call kind? And which word makes that stronger?' },
      { exercise: {
        kind: 'match', name: 'Six words for a person', instruction: 'Match each description to its meaning. Then choose one that fits someone you know.',
        ...match(
          ['veselyi', 'cheerful', 'This is somebody who laughs a lot.'],
          ['sad', 'sad', 'This was Marko when his kite was stuck in the tree.'],
          ['rozumnyi', 'clever', 'This is Andrii, who can mend any computer.'],
          ['spokiinyi', 'calm', 'This is Bohdan, even when the bus is late.'],
          ['serioznyi', 'serious', 'This is Denys at his chessboard.'],
          ['tsikavyi', 'interesting', 'This is Hanna with all her stories.'],
        ),
      } },
      { p: 'Olena decides to write that her father is very calm. Sofiia can’t see that in the print.' },
    ] },
    { id: 'book', title: 'Who’s reading now?', blocks: [
      { scene: scene('reader-and-cat') },
      { p: 'The reader in this picture has one listener. Bohdan had two. As the camera clicked, Olena could say {together} “We’re together now.” Now she’s looking at the print and talking about Marko and Sofiia. {listening} “They’re listening.”' },
      { p: 'You know the next photos from lesson 24. Olena is in them, so her words are about herself or about the whole group. Nina is outside. She can talk to the readers or about them.' },
      { exercise: {
        kind: 'quiz', name: 'Six views of the book', instruction: 'Find the yellow bubble to see who’s talking, and read the first word. Choose the form of “read” that goes with it and say the whole sentence.',
        questions: [
          readingGap(3, 5, 4, speaks('three', 'Olena')),
          readingGap(1, 4, 0, speaks('Olena', 'Nina')),
          readingGap(5, 3, 2, speaks('three', 'Nina')),
          readingGap(0, 3, 1, speaks('Olena', 'Olena')),
          readingGap(4, 1, 5, speaks('three', 'Nina')),
          readingGap(2, 0, 5, speaks('Dad', 'Nina')),
        ],
      } },
      { p: 'If you cover the first word of each sentence, which ending still tells you that the speaker is one of several readers?' },
    ] },
    { id: 'words', title: 'A dictionary for the album', blocks: [
      { p: 'The numbers in the headings are the lessons these words come from. To practise, you can cover the English and find somebody or something in the album for each word.' },
      { heading: '18 and 19. The family' },
      { list: cards('simia', 'parents', 'father', 'grandmother', 'grandfather', 'brat', 'sister', 'wife', 'syn', 'donka', 'child', 'children', 'diadko', 'titka'), columns: 2 },
      { list: cards('tvii', 'nash', 'vash', 'yikhnii', 'yoho', 'yii'), columns: 2 },
      { heading: '20. Who and how many' },
      { list: cards('buty', 'ye', 'nemaie', 'maty', 'maiu', 'starshyi', 'molodshyi', 'divchyna', 'khlopets', 'mashyna', 'tilky', 'malo', 'bahato') },
      { scene: envelopes },
      { p: 'From left to right, you could label these envelopes of photos {onlyOne} (“only one”), {malo} and {bahato}. Only the first label gives an exact number.' },
      { heading: '21. Numbers for the back' },
      { list: cards(...teens, 'dvadtsiat', 'trydtsiat', 'sorok', 'piatdesiat', 'rik') },
      { heading: '22 and 23. A portrait and a memory' },
      { words: [{ ...cards('oko')[0], image: close('eye') }, { ...cards('ochi')[0], image: close('eyes') }] },
      { list: cards('volossia', 'vysokyi', 'chornyi', 'temnyi', 'svitlyi', 'dovhyi', 'korotkyi'), columns: 2 },
      { p: 'Two more words belong here. The second entrance is **низьки́й** (“low”), and the opposite of “cheerful” is **сумни́й** (“sad”).' },
      { list: cards('veselyi', 'rozumnyi', 'spokiinyi', 'serioznyi', 'tsikavyi', 'molodyi', 'staryi', 'person') },
      { p: 'The word **люди́на** means “person”. You could use {person} for either of these men. The noun is feminine, so “kind” has a feminine ending even here.' },
      { pictures: [
        { src: head('Andrii'), alt: 'Andrii with short dark hair.', caption: '{young}' },
        { src: head('Ostap'), alt: 'Ostap with a grey beard.', caption: '{old}' },
      ] },
      { heading: '24. A moment in the picture' },
      { list: cards('my', 'vony', 'robyty', 'maliuvaty', 'dumaty', 'huliaty', 'muzyka', 'zaraz'), columns: 2 },
      { p: '{together} The last word, **ра́зом**, means “together”.' },
      { heading: '25. At the door' },
      { list: cards('pan', 'pani', 'susid', 'os', 'here', 'vdoma', 'quick', 'zvychaino', 'quiet'), columns: 2 },
    ] },
    { id: 'strip', title: 'The rest of the roll', blocks: [
      { p: 'Four small prints still need captions, and Nina has one more question. Can you say each line yourself before you look at the choices?' },
      { exercise: {
        kind: 'quiz', name: 'Four captions and a question', instruction: 'Choose the line or word that fits the picture. For the last one, choose Nina’s question.',
        questions: [
          ask('What is Marko doing?', 'draws', [
            [uk('draws'), 'The pencil and the outline of a cat tell you he’s drawing.'], [uk('heReads'), 'This means “He’s reading.” But Marko is holding a pencil.'], [uk('walk'), 'This means “We’re out for a walk.” Marko is at a table on his own.'],
          ], album.drawing),
          ask('Denys is planning his next move. What’s the caption?', 'thinks', [
            [uk('thinks'), 'He’s thinking about the game.'], [uk('draws'), 'That’s a caption for Marko with a pencil.'], [uk('theyRead'), 'This means “They’re reading.” Denys is alone, and he has no book.'],
          ], album.thinking),
          ask('Olena speaks for the group. What does she say?', 'walk', [
            [uk('walk'), 'Olena is on the walk too, so she says “we”.'], [uk('weRead'), 'This means “We’re reading.” Nobody has a book here.'], [uk('iRead'), 'This means “I’m reading.” Olena is out in the park.'],
          ], album.walking),
          ask('What do the two notes stand for?', 'muzyka', [
            [uk('muzyka'), 'They show music coming from the radio.'], [uk('volossia'), 'This means “hair”.'], [uk('mashyna'), 'This means “car”.'],
          ], music),
          ask('Nina wants to know what these three people are doing. What does she ask?', 'activityQ', [
            [uk('activityQ'), 'This means “What are they doing?”'], [uk('ageQ'), 'This means “How old is he?”'], [uk('nextQ'), 'This means “And who’s this?”'],
          ], speaks('three', 'Nina', true)),
        ],
      } },
      { p: 'The last print is from a day out. Petro and Olha are standing behind their children, Denys and Anna. Olena and Andrii are closest to the camera.' },
      { scene: outing },
      { exercise: {
        kind: 'match', name: 'Beside the road', instruction: 'Match each word to a letter in the picture. Who are Petro and Olha to Olena? For her and Andrii, use the words for a young woman and a young man.',
        ...match(
          ['divchyna', 'D', 'Olena is the young woman in red.'],
          ['khlopets', 'E', 'Andrii is the young man in green.'],
          ['mashyna', 'C', 'The yellow car is behind Olena and Andrii.'],
          ['diadko', 'A', 'Petro, in blue, is Olena’s uncle.'],
          ['titka', 'B', 'Olha, beside Petro, is Olena’s aunt.'],
        ),
      } },
    ] },
    { id: 'show', title: 'A story for Sofiia', blocks: [
      { p: 'Here’s print A again, with print B below it. Without your notes or the conversation, can you introduce the people in Nina’s print so clearly that your listener knows which of the two it is?' },
      { scene: shot(false) },
      { scene: shot(true) },
      { heading: 'Two people and one clue' },
      { p: 'You’re Olena now, so you start with Nina’s name in the vocative. Who are the two people she asked about? Can you mention one more member of the family?' },
      { p: 'The first person needs an age and something you can see. What is the second one like? At the end you say what people are doing, because that’s the clue to the right print. Your listener points to each person and then to print A or B.' },
      { heading: 'Your listener wants to know more' },
      { p: 'Your partner points to one of the two people and asks who it is, or asks how old Marko is. On your own, you can toss a coin. Heads is the first question below, tails is the second, and both are about Marko. What’s your answer?' },
      { row: [sound('whoQ'), sound('ageQ')] },
      { p: 'Can you write one caption for the album from memory and introduce the photo again with only that line in front of you? After that you could do the same with your own photo or with a family you’ve made up.' },
    ] },
    { id: 'key', title: 'The back of the print', blocks: [
      { p: 'Nina is holding print B. Dad has a book there, and both children have turned towards it. Olena gives you Marko’s age and the colour of his hair. She also says that her father is very calm, and that’s what you can’t see in the print.' },
      { heading: 'Names and ages' },
      { p: 'With the strip below the print covered, can you name all seven people?' },
      { scene: shot(true) },
      { scene: strip },
      { scene: ageCards },
      { p: 'Marko is 11, as on his card from lesson 22. After the dash, his caption says **одина́дцять ро́ків** and Bohdan’s says **п\'ятдеся́т ро́ків**. These are the whole sentences. {eleven} {fifty}' },
      { heading: 'One way to tell it' },
      { p: 'You could begin like this. {address} “Nina, here is my family.” The extra person could be Andrii. {older} “I have an older brother.” For the rest, Olena’s answers to Nina are your model.' },
      { table: readingTurns.map((key, i) => [speakers[i % 2], `{${key}}`, recordings[key].en]) },
      { p: 'If your listener asked who Marko is, Olena’s first answer works without the word for “yes”. If the question was about his age, you can stop after **одина́дцять**.' },
      { p: 'Two answers are still missing. It’s her mother that Olena calls kind, and **ду́же** makes that stronger. The ending that puts the speaker among the readers is the last three letters of {weRead}' },
      { p: 'Olena slides the print into the album with the names at the back. One day Sofiia can guess who’s who before she turns it over.' },
    ] },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      `Anna Ohoiko of [Ukrainian Lessons](${anna}) reads ${links('anna')}.`,
      `Halia Raptova reads ${links('halia')}. Nicolas Vion recorded her for the Shtooka Project ([CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)). We trimmed the human recordings and adjusted their volume.`,
      `Some of the sentences are read by three computer-made voices from [Google Gemini](${gemini}), called Leda, Zephyr and Puck.`,
      'The cover draws on [The Family of Pavlo Petrenko](https://honchar.org.ua/collections/detail/1180), painted by Panas Yarmolenko in 1941. The reader wears [an embroidered shirt from Berezna](https://honchar.org.ua/collections/detail/3275). Both works are in the Ivan Honchar Museum in Kyiv.',
      'Learn Ukrainian drew the album pictures and the handwriting. The drawings are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).',
    ],
  },
};
