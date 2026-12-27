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
    ? `${uk(key)} is ${n}. That’s the number on this print.`
    : `Print ${v} would be ${uk(teens[v - 11])}. Anna says ${uk(key)}.`]);
  return {
    ...ask('Which print does Anna want?', key, choices),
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
    return [verb, `${verb} goes with ${pronoun} here. ${recordings[readForms[n]].en}`];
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
  description: 'Read a conversation about two family photos. Write the ages on the back and introduce the family from memory.',
  sounds: Object.fromEntries(keys.map(key => [key, sound(key)])),
  cover: {
    scene: scene('family-photo'),
    lead: '“Which one is me?” Sofiia will ask one day. Olena has a better question. “What will she want to know about the rest of us?”',
    text: [
      'The old photo on the album cover has no names. On the back of the new one Olena wants to leave her niece a little story.',
      'You’ll help her choose a print, write two captions by hand and tell the story yourself. You’ll need a pen and paper. A photo of your own can come in handy too.',
    ],
  },
  parts: [
    { id: 'timer', title: 'One more turn of the timer', blocks: [
      { p: 'The neighbours have their picture. Before anyone goes inside, Andrii and Iryna arrive with Sofiia. This time the family can fill the frame on their own.' },
      { p: 'A moment ago Olena was calling her father. {dadCall} “Dad, where are you?” She called to the neighbour too. {neighbourCall} “Mr Taras!” His card says {pan} (“Mr”). When she calls him, both words change.' },
      { exercise: {
        kind: 'match', name: 'The last few seconds', instruction: 'Match the words to the guest cards and the calls to the moment when you’d use them.',
        ...match(
          ['pan', 'Title before Taras', 'Mr goes before a man’s name.'],
          ['pani', 'Title before Oksana', 'Ms goes before a woman’s name.'],
          ['susid', 'The man next door', 'He’s a neighbour. This tells you where he lives.'],
          ['os', 'Showing a print', 'Here is the print. You can point to it.'],
          ['here', 'Waving Dad over', 'Over here! You want him to come to you.'],
          ['vdoma', 'Still in the house', 'Someone who hasn’t gone out is at home.'],
          ['quick', 'One second left', 'Quickly! The camera won’t wait.'],
          ['zvychaino', 'A very sure yes', 'Of course. You have no doubts.'],
          ['quiet', 'The baby is asleep', 'Quiet! You don’t want to wake anyone.'],
        ),
      } },
      { p: 'The timer takes two photos a few seconds apart. This is print A.' },
      { scene: shot(false) },
      { p: 'And here’s B. What changed between the two clicks?' },
      { scene: shot(true) },
    ] },
    { id: 'main-text', title: 'Which moment does Nina want to keep?', blocks: [
      { p: 'Nina has a print in her hand. She knows the family, so she plays the part of someone opening the album years from now. Before each reply, can you ask her question aloud? First she checks a family tie, then an age. Her finger moves to another face and finally to a group.' },
      { p: 'On paper, make room for two people. Who gets an age and a detail you can see? What does Olena tell you about the other person that a camera can’t show? Which words settle the choice of print?' },
      { table: readingTurns.map((key, i) => [speakers[i % 2], `{${key}}`]) },
      { p: 'With the lines out of sight, can you point to both people in order and give Olena’s last reply? The English and the name strip are at the end.' },
    ] },
    { id: 'ties', title: 'A seat beside Andrii', blocks: [
      { p: 'Olena opens the album for Nina. {family} “Here is my family.” One finger rests on the line between the two faces at the top. {both} “These are my parents.”' },
      { scene: tree },
      { p: 'From Olena’s seat, who is the man in green? And from Sofiia’s? The same person is a {brat} to one of them and a {father} to the other.' },
      { p: 'Andrii points to Iryna. {myWife} “This is my wife.” Olena follows the line down from the couple. {daughter} “This is their daughter.” The word for “their” takes the form **ї́хня** before the word for daughter. Which form goes with the word for son?' },
      { p: 'On the facing page are Olena’s uncle Petro, her aunt Olha and their children Denys and Anna. Iryna has brought a print of her own. She took it herself.' },
      { exercise: {
        kind: 'quiz', name: 'Who has the album now?', instruction: 'Cover the examples. Choose the word that fits the speaker’s point of view. Say the complete line before you check.',
        questions: [
          ask('Nina asks her friend Olena alone. **Оле́но, це ___ брат?**', 'brotherQ', [
            ['твій', 'Nina uses the familiar “your” with one friend.'], ['наш', 'That would make him Nina’s brother too.'], ['ї́хній', 'That asks about a brother of other people.'],
          ]),
          ask('Olena speaks for herself and Andrii. Both are pointing to Petro. **Це ___ дя́дько.**', 'uncle', [
            ['наш', 'The two of them share an uncle. Olena can say “our”.'], ['ваш', 'That would mean the uncle of the people she’s talking to.'], ['його́', 'That gives one man’s connection to Petro and leaves Olena out.'],
          ]),
          ask('Nina points to Marko and asks both his parents directly. **Це ___ син?**', 'yourSon', [
            ['ваш', 'She’s speaking to two people. Both are his parents.'], ['твій', 'This addresses one person informally.'], ['ї́хній', 'That would ask about two people instead of addressing them.'],
          ]),
          ask('Olena points from Petro and Olha to Denys. She means both parents. **Це ___ син.**', 'theirSon', [
            ['ї́хній', 'Both parents are in the picture. With “son”, “their” ends in й.'], ['її́', 'That would name only the mother’s connection.'], ['наш', 'That would make Olena one of his parents.'],
          ]),
          ask('Olena has just named Andrii. How does she introduce Iryna as Andrii’s wife? **Це ___ дружи́на.**', 'hisWife', [
            ['його́', 'The link is to Andrii, so she says “his”.'], ['її́', 'That would mean “her”. The person just named was Andrii.'], ['моя́', 'Andrii could say “my wife” himself. Olena is speaking.'],
          ]),
          ask('Whose print is it? Olena tells Nina it belongs to Iryna. **Це ___ фо́то.**', 'herPhoto', [
            ['її́', 'Iryna owns it. This says “her photo”.'], ['його́', 'This says the print belongs to a man.'],
          ]),
        ],
      } },
      { heading: 'Two brothers, one question left' },
      { p: 'Nina can see the younger brother in front. Olena adds {older} “I have an older brother.” Nina still has a question. {sisterQ} “And a sister?” A shake of the head goes with {no} “No, I don’t.”' },
      { p: 'What can Olena show someone who missed the whole afternoon? {have} “I have a photo.” This time she starts with “I”.' },
      { exercise: {
        kind: 'quiz', name: 'Olena’s three replies', instruction: 'Hide the examples. Fill each gap with the word that makes the reply true.',
        questions: [
          ask('Yes, Andrii is older. **У ме́не ___ ста́рший брат.**', 'older', [
            ['є', 'With this opening, “there is” tells us she has one.'], ['нема́є', 'This denies it and would need a different ending on “brother”.'], ['ма́ю', 'The verb “have” here takes the opening that means “I”.'],
          ]),
          ask('A sister? Olena shakes her head. **Ні, ___.**', 'no', [
            ['нема́є', 'She can leave “sister” out of this short negative reply.'], ['є', 'This would say she has one.'], ['ма́ю', 'This also says she has one.'],
          ]),
          ask('Yes, she has a photo to show. **Я ___ фо́то.**', 'have', [
            ['ма́ю', 'The subject is “I”, so the verb ends in ю.'], ['є', 'To talk about having a photo this way, the opening would need two words.'], ['нема́є', 'This is a negative reply. Olena has the photo.'],
          ]),
        ],
      } },
    ] },
    { id: 'numbers', title: 'Print numbers and birthdays', blocks: [
      { p: 'The photo shop puts a number in the corner of each print. Nina reads 18 on the back of a picture of herself as a baby. A good reason to put the ages in words!' },
      { exercise: {
        kind: 'quiz', name: 'Nine prints at the counter', instruction: 'Listen to Anna and choose the number to pull from the box.',
        questions: [[16, 17, 18], [11, 12, 14], [19, 17, 15], [14, 13, 12], [17, 16, 19],
          [13, 14, 18], [15, 19, 16], [18, 11, 17], [12, 11, 13]].map(([n, a, b]) => printNumber(n, a, b)),
      } },
      { exercise: {
        kind: 'type', name: 'The next four orders', instruction: 'Keep the captions out of sight. Type each number you hear as one word, without a stress mark. The apostrophe has its own key.',
        items: tens.map((key, i) => ({ prompt: `Order ${i + 1}`, answers: [bare(uk(key))], sound: sound(key) })),
        rows: [["'", 'а', 'в', 'д', 'е'], ['и', 'к', 'о', 'п', 'р'], ['с', 'т', 'ц', 'ь', 'я']],
      } },
      { heading: 'A line for the back of the print' },
      { p: 'For Marko, the number comes from his sister’s reply. For Dad, Olena adds {fifty} “He’s fifty.” Both ages take **ро́ків**. In the first one, the last digit is 1, but the whole number is eleven.' },
      { p: `In italics the two numbers look like this. *одинадцять* ends with a soft sign. *п'ятдесят* has an apostrophe after the first letter. Where will you lift your pen?` },
      { scene: joined('одинадцять') },
      { scene: joined("п'ятдесят") },
      { p: 'Your two handwritten captions need a name in English, a dash, the age in Ukrainian words and **ро́ків**. After copying the two numbers once, hide the models and finish both captions. Can you read them back as complete sentences starting with **йому́**? You can check both after your story.' },
    ] },
    { id: 'portraits', title: 'What would you leave in ink?', blocks: [
      { p: 'Olena has room for one more line. She could write {tall} “He’s tall.” Or {black} “His hair is black.” Both describe Bohdan. Which detail might be hard to see in a faded print?' },
      { pictures: [{ src: head('Bohdan'), alt: 'The man with the moustache.' }, { src: head('Mariia'), alt: 'The woman with glasses.' }] },
      { p: 'For a comparison of height, here’s Andrii beside two entrances in Lutsk. The man stays the same height. A word for the second doorway would sound unkind if you used it about him.' },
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
      { p: 'Olena’s comments from the walk in the rain are still in the album. {mum} {calm} Which parent does she call kind? And which word tells you how kind? A smile in a photo won’t answer either question.' },
      { exercise: {
        kind: 'match', name: 'Six words in the margin', instruction: 'Match each description to its meaning. Then choose one that fits someone you know.',
        ...match(
          ['veselyi', 'cheerful', 'This describes someone often in good spirits.'],
          ['sad', 'sad', 'This could describe Marko when he thought his kite was gone.'],
          ['rozumnyi', 'clever', 'This fits someone who works out a difficult problem.'],
          ['spokiinyi', 'calm', 'This fits Bohdan waiting patiently for the bus.'],
          ['serioznyi', 'serious', 'This could describe Denys concentrating on a game.'],
          ['tsikavyi', 'interesting', 'This is someone you’d like to know more about.'],
        ),
      } },
      { p: 'Olena decides on the line about her father’s character. She wants Sofiia to know what it was like to sit beside him.' },
    ] },
    { id: 'book', title: 'Whose turn is it to read?', blocks: [
      { scene: scene('reader-and-cat') },
      { p: 'The reader in this picture has an audience of one. Bohdan had two. In the photo, Olena can speak for the family. {together} “We’re together now.” Later, looking at the print, she points to the children. {listening} “They’re listening.”' },
      { p: 'The next photos are from an evening indoors. A yellow bubble belongs to the speaker. One person can say “we” on behalf of the others. When Nina is outside the picture, she can speak to the readers or tell you about them.' },
      { exercise: {
        kind: 'quiz', name: 'Six views of the book', instruction: 'Follow the bubble and the first word. Choose the missing form of “read”. Say the sentence, then check it against the whole recording.',
        questions: [
          readingGap(3, 5, 4, speaks('three', 'Olena')),
          readingGap(1, 4, 0, speaks('Olena', 'Nina')),
          readingGap(5, 3, 2, speaks('three', 'Nina')),
          readingGap(0, 3, 1, speaks('Olena', 'Olena')),
          readingGap(4, 1, 5, speaks('three', 'Nina')),
          readingGap(2, 0, 5, speaks('Dad', 'Nina')),
        ],
      } },
      { p: 'With the first word covered, which ending tells you that the speaker is reading too, along with someone else?' },
    ] },
    { id: 'words', title: 'A dictionary for the album', blocks: [
      { p: 'If you needed a second try, the heading for each group tells you which earlier lesson has more examples. For an extra round, hide the English and give a name or point to a picture for each word you can.' },
      { heading: '18 and 19. People and their ties' },
      { list: cards('simia', 'parents', 'father', 'grandmother', 'grandfather', 'brat', 'sister', 'wife', 'syn', 'donka', 'child', 'children', 'diadko', 'titka'), columns: 2 },
      { list: cards('tvii', 'nash', 'vash', 'yikhnii', 'yoho', 'yii'), columns: 2 },
      { heading: '20. Who and how many' },
      { list: cards('buty', 'ye', 'nemaie', 'maty', 'maiu', 'starshyi', 'molodshyi', 'divchyna', 'khlopets', 'mashyna', 'tilky', 'malo', 'bahato') },
      { scene: envelopes },
      { p: 'The envelopes read {onlyOne}, {malo} and {bahato} from left to right. Only the first gives an exact count. Would three be a lot if you had just one space left?' },
      { heading: '21. Numbers for the back' },
      { list: cards(...teens, 'dvadtsiat', 'trydtsiat', 'sorok', 'piatdesiat', 'rik') },
      { heading: '22 and 23. A portrait and a memory' },
      { words: [{ ...cards('oko')[0], image: close('eye') }, { ...cards('ochi')[0], image: close('eyes') }] },
      { list: cards('volossia', 'vysokyi', 'chornyi', 'temnyi', 'svitlyi', 'dovhyi', 'korotkyi'), columns: 2 },
      { p: 'For the height of the second entrance, **низьки́й** means “low”. The opposite of “cheerful” is **сумни́й** (“sad”).' },
      { list: cards('veselyi', 'rozumnyi', 'spokiinyi', 'serioznyi', 'tsikavyi', 'molodyi', 'staryi', 'person') },
      { p: 'In {person}, **люди́на** means “person”. The same two words can describe either of the people below.' },
      { pictures: [
        { src: head('Andrii'), alt: 'Andrii with short dark hair.', caption: '{young}' },
        { src: head('Ostap'), alt: 'Ostap with a grey beard.', caption: '{old}' },
      ] },
      { heading: '24. A moment in the picture' },
      { list: cards('my', 'vony', 'robyty', 'maliuvaty', 'dumaty', 'huliaty', 'muzyka', 'zaraz'), columns: 2 },
      { p: 'In {together} the last word, **ра́зом**, means “together”.' },
      { heading: '25. At the door' },
      { list: cards('pan', 'pani', 'susid', 'os', 'here', 'vdoma', 'quick', 'zvychaino', 'quiet'), columns: 2 },
    ] },
    { id: 'strip', title: 'The rest of the roll', blocks: [
      { p: 'Nina has five spaces left under the little prints. Can you supply each caption before you see the choices?' },
      { exercise: {
        kind: 'quiz', name: 'Four pictures and a question', instruction: 'Choose the line or label that fits. For the last picture, ask Nina’s question about the people inside the photo.',
        questions: [
          ask('What is Marko doing?', 'draws', [
            [uk('draws'), 'The pencil and the outline of a cat tell you he’s drawing.'], [uk('heReads'), 'He’d need something to read. His pencil is moving.'], [uk('walk'), 'This would be a group on a walk.'],
          ], album.drawing),
          ask('Denys is planning his next move. What’s the caption?', 'thinks', [
            [uk('thinks'), 'He’s thinking about the game.'], [uk('draws'), 'That’s a caption for Marko with a pencil.'], [uk('theyRead'), 'There’s just one player in view and no book.'],
          ], album.thinking),
          ask('Olena speaks for the group. What does she say?', 'walk', [
            [uk('walk'), 'She includes herself in the walk.'], [uk('weRead'), 'She’d be reading with the others.'], [uk('iRead'), 'She’d be speaking only for herself about a book.'],
          ], album.walking),
          ask('What do the two notes stand for?', 'muzyka', [
            [uk('muzyka'), 'They show music coming from the radio.'], [uk('volossia'), 'This is hair, a detail in a portrait.'], [uk('mashyna'), 'This belongs on the road. The notes here come from a radio.'],
          ], music),
          ask('Nina asks about the activity of the three people in the photo.', 'activityQ', [
            [uk('activityQ'), 'She asks what they’re doing.'], [uk('ageQ'), 'This asks the age of one person.'], [uk('nextQ'), 'This asks who someone is.'],
          ], speaks('three', 'Nina', true)),
        ],
      } },
      { p: 'And here’s the outing. Behind the cousins stand Petro and Olha. The two nearest the camera are Olena and Andrii. There are five labels, including one for the way they all got there.' },
      { scene: outing },
      { exercise: {
        kind: 'match', name: 'Beside the road', instruction: 'From Olena’s point of view, match each word to a letter. Use the two words for young adults for the people in front.',
        ...match(
          ['divchyna', 'D', 'Olena is the young woman in red.'],
          ['khlopets', 'E', 'Andrii is the young man in green.'],
          ['mashyna', 'C', 'The yellow car is behind the two young adults.'],
          ['diadko', 'A', 'Petro, in blue, is Olena’s uncle.'],
          ['titka', 'B', 'Olha, beside Petro, is Olena’s aunt.'],
        ),
      } },
    ] },
    { id: 'show', title: 'A story for Sofiia', blocks: [
      { p: 'Here are A and B again, in order. With the script and your notes put away, can you tell the story of the print Nina chose? Your listener should be able to pick it out without hearing its letter.' },
      { scene: shot(false) },
      { scene: shot(true) },
      { heading: 'Your turn as Olena' },
      { p: 'First, call Nina by name. Introduce the two people she asked about, in the same order. How is each related to you? Can you mention one more member of the family?' },
      { p: 'Can you give the age and the visible detail from the conversation? How did you describe the other person’s character? Finish with the action that tells the two prints apart. Your listener points to each person and chooses a print.' },
      { heading: 'A question from the listener' },
      { p: 'Your partner can point to either person and ask who it is, or ask how old Marko is. On your own, you can toss a coin. Heads gives you the first question below, tails the second. Either way, Nina is pointing to Marko. Answer aloud before you move on.' },
      { row: [sound('whoQ'), sound('ageQ')] },
      { p: 'For the album, write one caption from memory. With just that line to help, introduce the photo once more. You can do the same with a photo of your own or make up a family.' },
    ] },
    { id: 'key', title: 'The back of the print', blocks: [
      { p: 'Nina wants B. Both children are turned towards the book. It’s Olena who tells us they’re listening. She gives her younger brother’s age and hair colour, then tells us how calm her father is.' },
      { heading: 'The name strip' },
      { p: 'A sheet of paper over the strip hides every name. Can you name all seven before you uncover it?' },
      { scene: shot(true) },
      { scene: strip },
      { scene: ageCards },
      { p: 'Marko’s caption ends with **одина́дцять ро́ків** and Bohdan’s with **п\'ятдеся́т ро́ків**. For Marko you can say {eleven} For Bohdan it’s {fifty}' },
      { heading: 'Olena’s turn with a listener' },
      { p: 'Olena opens with {address} She adds {older} Then Nina points to the boy.' },
      { table: readingTurns.map((key, i) => [speakers[i % 2], `{${key}}`, recordings[key].en]) },
      { p: 'For the question about Marko’s identity, the name and family tie in Olena’s first reply to Nina are enough. For his age, you can stop after **одина́дцять**.' },
      { p: 'One more detail. Olena calls Mariia cheerful and very kind. In that line **ду́же** strengthens **до́бра**. And the ending that includes the speaker among the readers is in {weRead}' },
      { p: 'Olena slides the print into the album face down. When Sofiia opens it, she’ll get to guess who’s in it too.' },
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
