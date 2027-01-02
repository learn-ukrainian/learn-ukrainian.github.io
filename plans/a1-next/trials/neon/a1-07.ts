/** Private Trial A1 Lesson 7. Only site/src/data/a1/lessons/.../lesson.ts is selected by the public route. */
import './a1-07.css';
import { letterImage } from '@site/src/components/letterStrokes';
import type { Lesson, LessonExercise, LessonWord } from '@site/src/trail-post/lesson/lesson';

// Only the private entry point imports these assets. Keep playable local URLs even for short clips.
const files = import.meta.glob<string>('./a1-07/*.{mp3,webp}', { eager: true, import: 'default', query: '?url&no-inline' });
function asset(name: string) {
  const url = files['./a1-07/' + name];
  if (!url) throw new Error(`Missing lesson 7 trial file: ${name}`);
  return url;
}

const clip = (name: string, text: string, en = ''): LessonWord => ({ text, en, url: asset(name + '.mp3') });
const anna = (lesson: string, name: string, text: string, en = ''): LessonWord => ({
  text, en, url: `/audio/a1/lesson-${lesson}/${name}.mp3`,
});
const scene = (name: string, alt: string) => ({
  day: { src: asset(name + '-day.webp'), alt },
  night: { src: asset(name + '-night.webp'), alt },
});

const words = {
  // Existing verified Anna Ohoiko recordings reused across A1.
  ya: anna('01', 'ya', 'я', 'I'),
  ty: anna('03', 'ty', 'ти', 'you (one friend)'),
  vin: anna('03', 'vin', 'він', 'he'),
  vona: anna('01', 'vona', 'вона́', 'she'),
  vy: anna('10', 'vy', 'ви', 'you (polite, or more than one person)'),
  khto: anna('01', 'khto', 'хто', 'who'),
  shcho: anna('06', 'shcho', 'що', 'what'),
  tut: anna('01', 'tut', 'тут', 'here'),
  tam: anna('02', 'tam', 'там', 'there'),
  tak: anna('01', 'tak', 'так', 'yes'),
  ni: anna('01', 'ni', 'ні', 'no'),
  pryvit: anna('01', 'pryvit', 'Приві́т!', 'Hi!'),
  dobryiDen: anna('01', 'dobryi-den', 'До́брий день!', 'Good afternoon!'),
  diakuiu: anna('02', 'diakuiu', 'Дя́кую!', 'Thank you!'),
  budLaska: anna('02', 'bud-laska', 'Будь ла́ска!', 'Please'),
  repeat: anna('09', 'repeat', 'Повторі́ть, будь ла́ска.', 'Please repeat that.'),
  tato: anna('01', 'tato', 'та́то', 'dad'),

  // Lesson 7 core words, verb forms, and fixed question frames (Leda).
  zaraz: clip('zaraz', 'за́раз', 'right now'),
  vdoma: clip('vdoma', 'вдо́ма', 'at home'),
  aTy: clip('a-ty', 'А ти?', 'And you? (to a friend)'),
  aVy: clip('a-vy', 'А ви?', 'And you? (polite)'),
  pereproshuiu: clip('pereproshuiu', 'Перепро́шую.', 'Excuse me.'),

  chytaty: clip('chytaty', 'чита́ти', 'to read'),
  chytaiu: clip('chytaiu', 'чита́ю', 'I am reading'),
  chytaiuReply: clip('chytaiu', 'Чита́ю.', 'I am reading.'),
  chytaiesh: clip('chytaiesh', 'чита́єш', 'you (friend) are reading'),
  chytaie: clip('chytaie', 'чита́є', 'he / she is reading'),
  chytaiete: clip('chytaiete', 'чита́єте', 'you (polite) are reading'),

  vidpochyvaty: clip('vidpochyvaty', 'відпочива́ти', 'to rest'),
  vidpochyvaiu: clip('vidpochyvaiu', 'відпочива́ю', 'I am resting'),
  vidpochyvaiesh: clip('vidpochyvaiesh', 'відпочива́єш', 'you (friend) are resting'),
  vidpochyvaie: clip('vidpochyvaie', 'відпочива́є', 'he / she is resting'),
  vidpochyvaiete: clip('vidpochyvaiete', 'відпочива́єте', 'you (polite) are resting'),

  obidaty: clip('obidaty', 'обі́дати', 'to have lunch'),
  obidaiu: clip('obidaiu', 'обі́даю', 'I am having lunch'),
  obidaiesh: clip('obidaiesh', 'обі́даєш', 'you (friend) are having lunch'),
  obidaie: clip('obidaie', 'обі́дає', 'he / she is having lunch'),
  obidaiete: clip('obidaiete', 'обі́даєте', 'you (polite) are having lunch'),

  chekaty: clip('chekaty', 'чека́ти', 'to wait'),
  chekaiu: clip('chekaiu', 'чека́ю', 'I am waiting'),
  chekaiesh: clip('chekaiesh', 'чека́єш', 'you (friend) are waiting'),
  chekaie: clip('chekaie', 'чека́є', 'he / she is waiting'),
  chekaiete: clip('chekaiete', 'чека́єте', 'you (polite) are waiting'),

  shchoTyRobysh: clip('shcho-ty-robysh', 'Що ти ро́биш?', 'What are you doing? (to a friend)'),
  shchoVyRobyte: clip('shcho-vy-robyte', 'Що ви ро́бите?', 'What are you doing? (polite)'),
  shchoVinRobyt: clip('shcho-vin-robyt', 'Що він ро́бить?', 'What is he doing?'),
  shchoVonaRobyt: clip('shcho-vona-robyt', 'Що вона́ ро́бить?', 'What is she doing?'),

  khtoZarazChytaie: clip('khto-zaraz-chytaie', 'Хто за́раз чита́є?', 'Who is reading right now?'),
  vonaVdomaVidpochyvaie: clip('vona-vdoma-vidpochyvaie', 'Вона́ вдо́ма, відпочива́є.', 'She’s at home, resting.'),
  yaChekaiuTut: clip('ya-chekaiu-tut', 'Я чека́ю тут.', 'I’m waiting here.'),
  vinChekaieTam: clip('vin-chekaie-tam', 'Він чека́є там.', 'He’s waiting there.'),

  // Call 1 (familiar ти between siblings — Leda & Puck).
  ty1: clip('ty-1', 'Приві́т! Що ти за́раз ро́биш?', 'Hi! What are you doing right now?'),
  ty2: clip('ty-2', 'Приві́т! Я вдо́ма, чита́ю. А ти?', 'Hi! I’m at home, reading. And you?'),
  ty3: clip('ty-3', 'Я відпочива́ю. А що ро́бить та́то?', 'I’m resting. And what is Dad doing?'),
  ty4: clip('ty-4', 'Він за́раз обі́дає.', 'He’s having lunch right now.'),

  // Call 2 (polite ви — Achird & Autonoe).
  vy1: clip('vy-1', 'До́брий день! Що ви за́раз ро́бите?', 'Good afternoon! What are you doing right now?'),
  vy2: clip('vy-2', 'Перепро́шую, повторі́ть, будь ла́ска.', 'Excuse me, please repeat that.'),
  vy3: clip('vy-3', 'Що ви за́раз ро́бите?', 'What are you doing right now?'),
  vy4: clip('vy-4', 'Я обі́даю. А ви?', 'I’m having lunch. And you?'),
  vy5: clip('vy-5', 'Я відпочива́ю.', 'I’m resting.'),
};

const conversationTy = clip(
  'conversation-ty',
  'Приві́т! Що ти за́раз ро́биш? Приві́т! Я вдо́ма, чита́ю. А ти? Я відпочива́ю. А що ро́бить та́то? Він за́раз обі́дає.',
);
const conversationVy = clip(
  'conversation-vy',
  'До́брий день! Що ви за́раз ро́бите? Перепро́шую, повторі́ть, будь ла́ска. Що ви за́раз ро́бите? Я обі́даю. А ви? Я відпочива́ю.',
);

const {
  ya, ty, vin, vona, vy, khto, shcho, tut, tam, tak, ni,
  pryvit, dobryiDen, diakuiu, budLaska, repeat, tato,
  zaraz, vdoma, aTy, aVy, pereproshuiu,
  chytaty, chytaiu, chytaiuReply, chytaiesh, chytaie, chytaiete,
  vidpochyvaty, vidpochyvaiu, vidpochyvaiesh, vidpochyvaie, vidpochyvaiete,
  obidaty, obidaiu, obidaiesh, obidaie, obidaiete,
  chekaty, chekaiu, chekaiesh, chekaie, chekaiete,
  shchoTyRobysh, shchoVyRobyte, shchoVinRobyt, shchoVonaRobyt,
  khtoZarazChytaie, vonaVdomaVidpochyvaie, yaChekaiuTut, vinChekaieTam,
  ty1, ty2, ty3, ty4, vy1, vy2, vy3, vy4, vy5,
} = words;

const plain = (word: LessonWord) => word.text.replaceAll('\u0301', '');
const hear = ({ url }: LessonWord, label: string) => ({ kind: 'audio' as const, url, label });
type Question = NonNullable<Extract<LessonExercise, { kind: 'quiz' }>['questions']>[number];
type Answer = [text: string, reason: string];

function ask(question: string, right: Answer, others: Answer[], media: Partial<Question>): Question {
  const choices = [right, ...others];
  return {
    question,
    options: choices.map(([text], index) => ({ text, correct: index === 0 })),
    optionWhy: choices.map(([, why]) => why),
    ...media,
  };
}

function note(word: LessonWord, alt: string, why: string, others: Answer[]) {
  return ask('What does the handwriting say?', [word.text, why], others, {
    image: { src: letterImage(plain(word)), alt },
    sounds: [word],
  });
}

function reply(question: string, right: LessonWord, other: LessonWord, why: string, whyNot: string) {
  return ask(question, ['Clip 1', why], [['Clip 2', whyNot]], {
    option_media: [right, other].map(({ url }) => ({ kind: 'audio', src: url })),
    sounds: [right],
  });
}

const typingRows = [
  ['а', 'б', 'в', 'д', 'е', 'є'],
  ['з', 'и', 'і', 'к', 'м'],
  ['о', 'р', 'т', 'ч', 'ю'],
];

export const lesson: Lesson = {
  number: 7,
  title: 'Who does what?',
  subtitle: 'я · ти · він · вона́ · ви',
  description: 'Ask what someone is doing, answer for yourself, talk about a third person, and switch between familiar ти and polite ви.',
  everyWordAloud: true,
  linesFirst: true,
  sounds: words,
  cover: {
    scene: scene('reading', 'A smiling woman in a green cardigan reads a book by a sunlit window at home.'),
    lead: '{shchoTyRobysh} {chytaiuReply}',
    text: [
      'With all 33 letters in hand, you can move from single words into live conversation. In this lesson you ask what someone is doing, answer for yourself, and say what another person is doing right now.',
      'You also switch smoothly between familiar **ти** for family and friends and polite **ви** for an older neighbour or colleague — and ask someone to repeat if a phone line dips.',
    ],
  },
  parts: [
    {
      id: 'return',
      title: 'Лі́тери · Reading return',
      blocks: [
        { p: 'Before the calls begin, warm up your eye on three high-frequency words in ordinary print, italics, and joined handwriting. Notice how italic **т** and **д** shift shape.' },
        {
          head: ['Print', 'Italics', 'Meaning'],
          table: [
            ['**та́то**', '*та́то*', 'dad'],
            ['**вдо́ма**', '*вдо́ма*', 'at home'],
            ['**за́раз**', '*за́раз*', 'right now'],
          ],
        },
        {
          byHand: ['тато', 'вдома', 'зараз'].map((letter) => ({
            letter,
            image: letterImage(letter),
          })),
        },
        {
          exercise: {
            kind: 'quiz',
            name: 'Прочита́йте · Read',
            instruction: 'Cover the handwritten models above, then match each handwritten word to the print.',
            questions: [
              note(
                vdoma,
                'Five joined letters starting with a tall loop and a descending tail on the second letter.',
                'The tall loop is в, followed by д with its lower loop: вдо́ма (“at home”).',
                [
                  ['за́раз', 'That starts with з and repeats з at the end.'],
                  ['та́то', 'That has four letters and two twin-arched т shapes.'],
                ],
              ),
              note(
                zaraz,
                'Five joined letters with matching lower loops on the first and last letters.',
                'The same з appears at both ends around а-р-а: за́раз (“right now”).',
                [
                  ['вдо́ма', 'That starts with a tall upper loop for в, not з.'],
                  ['та́то', 'Look at the matching lower loops at the start and end: both are з, not the two arched т shapes of та́то.'],
                ],
              ),
              note(
                tato,
                'Four joined letters with two arched shapes and two ovals.',
                'Both arched letters are т, framing а and ending on о: та́то (“dad”).',
                [
                  ['вдо́ма', 'That has five letters and a tall loop at the start.'],
                  ['за́раз', 'Look for two twin arches, not the lower loops of з.'],
                ],
              ),
            ],
          },
        },
      ],
    },
    {
      id: 'talks',
      title: 'Діало́г · Two phone calls',
      blocks: [
        { heading: 'Call 1 · Between siblings (ти)' },
        { p: 'A sister and brother catch up by phone. Play each line first, then play the whole call.' },
        {
          table: [
            ['A', '{ty1}', 'Hi! What are you doing right now?'],
            ['B', '{ty2}', 'Hi! I’m at home, reading. And you?'],
            ['A', '{ty3}', 'I’m resting. And what is Dad doing?'],
            ['B', '{ty4}', 'He’s having lunch right now.'],
          ],
          conversation: conversationTy,
        },
        { p: 'Notice three quick helpers in this call: {aTy} turns the question back to a sibling or friend (“And you?”), {zaraz} means “right now”, and {vdoma} means “at home” — one word with no preposition.' },

        { heading: 'Call 2 · Polite address (ви) and asking to repeat' },
        {
          scene: scene('polite-call', 'A smiling young man speaks on his phone on the left; an older woman answers hers warmly on the right.'),
        },
        { p: 'When calling an older neighbour, a relative you address politely, or a colleague, switch to **ви**. Here the line drops briefly, so she asks him to repeat.' },
        {
          table: [
            ['A', '{vy1}', 'Good afternoon! What are you doing right now?'],
            ['B', '{vy2}', 'Excuse me, please repeat that.'],
            ['A', '{vy3}', 'What are you doing right now?'],
            ['B', '{vy4}', 'I’m having lunch. And you?'],
            ['A', '{vy5}', 'I’m resting.'],
          ],
          conversation: conversationVy,
        },
        { p: 'Combine {pereproshuiu} (“Excuse me.”) with {repeat} (“Please repeat that.”) whenever you miss a line. In dialogue, you normally write polite **ви** with a small letter inside a sentence. To turn a question back politely, say {aVy}.' },

        {
          exercise: {
            kind: 'sort',
            name: 'Ти чи ви? · Familiar or polite?',
            instruction: 'Tap each phrase to hear it, then sort it by who you are talking to.',
            sounds: {
              [pryvit.text]: pryvit.url,
              [shchoTyRobysh.text]: shchoTyRobysh.url,
              [aTy.text]: aTy.url,
              [dobryiDen.text]: dobryiDen.url,
              [shchoVyRobyte.text]: shchoVyRobyte.url,
              [aVy.text]: aVy.url,
            },
            groups: {
              'ти — family / friend': [
                { text: pryvit.text, why: 'Приві́т! is an informal greeting for family or a friend.' },
                { text: shchoTyRobysh.text, why: 'ти and the ending -иш in ро́биш address someone informally.' },
                { text: aTy.text, why: 'А ти? turns the question back informally.' },
              ],
              'ви — polite': [
                { text: dobryiDen.text, why: 'До́брий день! is the standard polite daytime greeting.' },
                { text: shchoVyRobyte.text, why: 'ви and the ending -ите in ро́бите address someone politely.' },
                { text: aVy.text, why: 'А ви? turns the question back politely.' },
              ],
            },
          },
        },
        {
          exercise: {
            kind: 'quiz',
            name: 'Послу́хайте · Who is doing what?',
            instruction: 'Listen to each clip from the calls and choose the answer that matches.',
            questions: [
              ask(
                'Where is the brother and what is he doing?',
                ['At home, reading', 'He says Я вдо́ма, чита́ю (“I’m at home, reading”).'],
                [
                  ['At home, having lunch', 'Listen for чита́ю (“reading”), not обі́даю (“having lunch”).'],
                  ['Out waiting for Dad', 'He says вдо́ма (“at home”) and чита́ю (“reading”).'],
                ],
                { host: hear(ty2, 'Call 1, line 2'), sounds: [ty2] },
              ),
              ask(
                'What is Dad doing right now?',
                ['Having lunch', 'Він за́раз обі́дає means “He’s having lunch right now.”'],
                [
                  ['Resting', 'Resting is відпочива́є; here you hear обі́дає (“having lunch”).'],
                  ['Reading', 'Reading is чита́є; here you hear обі́дає (“having lunch”).'],
                ],
                { host: hear(ty4, 'Call 1, line 4'), sounds: [ty4] },
              ),
              ask(
                'Why does the woman say this?',
                ['She didn’t catch the question and asks him to repeat', 'Перепро́шую, повторі́ть, будь ла́ска means “Excuse me, please repeat that.”'],
                [
                  ['She says goodbye and hangs up', 'Повторі́ть, будь ла́ска asks the speaker to say the line again.'],
                  ['She asks what he is doing right now', 'She hasn’t heard his question yet, so she asks him to repeat it first.'],
                ],
                { host: hear(vy2, 'Call 2, line 2'), sounds: [vy2] },
              ),
            ],
          },
        },
      ],
    },
    {
      id: 'pattern',
      title: 'Слова́ · Changing the verb',
      blocks: [
        { p: 'First, check the five pronouns for people in this lesson. Here **він** and **вона́** refer to people (“he” and “she”).' },
        {
          head: ['Ukrainian', 'Meaning', 'When to use'],
          table: [
            ['{ya}', 'I', 'yourself'],
            ['{ty}', 'you', 'one friend or close relative'],
            ['{vin}', 'he', 'a man or boy (e.g. та́то)'],
            ['{vona}', 'she', 'a woman or girl'],
            ['{vy}', 'you', 'one person politely, or more than one person'],
          ],
        },
        { p: 'Because the verb ending already tells you who is acting, Ukrainian can keep or drop the pronoun once the person is clear: **Я вдо́ма, чита́ю.**' },
        {
          pictures: [
            {
              src: asset('reading-day.webp'),
              alt: 'A woman reads a book by a sunny window.',
              caption: '{chytaty} · to read',
            },
            {
              src: asset('resting-day.webp'),
              alt: 'A person relaxes comfortably at home.',
              caption: '{vidpochyvaty} · to rest',
            },
            {
              src: asset('lunch-day.webp'),
              alt: 'A man enjoys lunch at a kitchen table.',
              caption: '{obidaty} · to have lunch',
            },
          ],
        },
        { heading: 'One regular ending pattern' },
        { p: 'All three verbs end in **-ати**. For **these regular -ати verbs**, drop **-ти** and add the ending for the person who is acting. The stress stays on the same vowel in every form. Slide the table sideways if your screen is narrow.' },
        {
          head: ['Person', 'чита́ти · read', 'відпочива́ти · rest', 'обі́дати · have lunch'],
          table: [
            ['{ya} → **-ю**', '{chytaiu}', '{vidpochyvaiu}', '{obidaiu}'],
            ['{ty} → **-єш**', '{chytaiesh}', '{vidpochyvaiesh}', '{obidaiesh}'],
            ['{vin} / {vona} → **-є**', '{chytaie}', '{vidpochyvaie}', '{obidaie}'],
            ['{vy} → **-єте**', '{chytaiete}', '{vidpochyvaiete}', '{obidaiete}'],
          ],
        },
        { heading: 'In joined handwriting' },
        { p: 'Now that you know **чита́є**, look at how it flows in joined handwriting — notice the cup of **ч** at the start and the open curve of **є** at the end.' },
        {
          byHand: [{ letter: 'читає', image: letterImage('читає') }],
        },
        { heading: 'Watch out: the question frame' },
        { p: 'The questions **Що ти ро́биш?**, **Що ви ро́бите?**, and **Що він / вона́ ро́бить?** come from a different verb pattern (taught in a later lesson). For now, use them as ready-made question frames, and notice that **він** and **вона́** share the exact same verb form.' },
        { row: [shchoTyRobysh, shchoVyRobyte, shchoVinRobyt, shchoVonaRobyt] },
      ],
    },
    {
      id: 'practice',
      title: 'Впра́ва · Stepped practice',
      blocks: [
        {
          exercise: {
            kind: 'match',
            name: 'Послу́хайте і з’єдна́йте · Match sound to person',
            instruction: 'Tap each Ukrainian verb to hear it, then match it to who is acting.',
            sounds: {
              [chytaiu.text]: chytaiu.url,
              [chytaiesh.text]: chytaiesh.url,
              [chytaie.text]: chytaie.url,
              [chytaiete.text]: chytaiete.url,
              [obidaie.text]: obidaie.url,
            },
            pairs: [
              { left: chytaiu.text, right: 'I am reading', why: 'Ending -ю goes with я (“I”).' },
              { left: chytaiesh.text, right: 'you (friend) are reading', why: 'Ending -єш goes with familiar ти.' },
              { left: chytaie.text, right: 'he / she is reading', why: 'Ending -є goes with він or вона́.' },
              { left: chytaiete.text, right: 'you (polite) are reading', why: 'Ending -єте goes with polite ви.' },
              { left: obidaie.text, right: 'he / she is having lunch', why: 'обі́дає ends in -є for він or вона́.' },
            ],
          },
        },
        {
          exercise: {
            kind: 'fill-in',
            name: 'Ви́беріть фо́рму · Choose the right ending',
            instruction: 'Match each verb ending — or pronoun — to the person in the sentence.',
            items: [
              {
                sentence: 'Я за́раз ___.',
                answer: chytaiu.text,
                options: [chytaiu.text, chytaiesh.text, chytaie.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: я takes -ю → чита́ю.',
                  'чита́єш goes with ти, not я.',
                  'чита́є goes with він or вона́, not я.',
                ],
              },
              {
                sentence: 'Ти вдо́ма, ___?',
                answer: vidpochyvaiesh.text,
                options: [vidpochyvaiesh.text, vidpochyvaiu.text, vidpochyvaiete.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: ти takes -єш → відпочива́єш.',
                  'відпочива́ю goes with я, not ти.',
                  'відпочива́єте goes with polite ви, not familiar ти.',
                ],
              },
              {
                sentence: 'Та́то за́раз ___.',
                answer: obidaie.text,
                options: [obidaie.text, obidaiu.text, obidaiesh.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: та́то is він (“he”), which takes -є → обі́дає.',
                  'обі́даю is for я (“I”), not та́то.',
                  'обі́даєш is for ти (“you”), not та́то.',
                ],
              },
              {
                sentence: 'Ви за́раз ___?',
                answer: vidpochyvaiete.text,
                options: [vidpochyvaiete.text, vidpochyvaiesh.text, vidpochyvaie.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: ви takes -єте → відпочива́єте.',
                  'відпочива́єш goes with familiar ти, not ви.',
                  'відпочива́є goes with він or вона́, not ви.',
                ],
              },
              {
                sentence: 'Вона́ вдо́ма, ___.',
                answer: chytaie.text,
                options: [chytaie.text, chytaiu.text, chytaiete.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: вона́ takes -є → чита́є.',
                  'чита́ю goes with я, not вона́.',
                  'чита́єте goes with ви, not вона́.',
                ],
              },
              {
                sentence: 'Що ___ за́раз ро́бите?',
                answer: vy.text,
                options: [vy.text, ty.text, vin.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: ро́бите matches polite ви.',
                  'ти goes with ро́биш, not ро́бите.',
                  'він goes with ро́бить, not ро́бите.',
                ],
              },
            ],
          },
        },
        {
          exercise: {
            kind: 'order',
            name: 'Діало́г · Put the polite call in order',
            instruction: 'Arrange the five lines of the polite phone call from greeting to final reply.',
            items: [vy1.text, vy2.text, vy3.text, vy4.text, vy5.text],
            correct_order: [0, 1, 2, 3, 4],
            sounds: {
              [vy1.text]: vy1.url,
              [vy2.text]: vy2.url,
              [vy3.text]: vy3.url,
              [vy4.text]: vy4.url,
              [vy5.text]: vy5.url,
            },
            conversation: conversationVy,
            explanation: 'He greets and asks → she asks him to repeat → he repeats the question → she answers and asks А ви? → he answers.',
          },
        },
        {
          exercise: {
            kind: 'unjumble',
            name: 'Складі́ть ре́чення · Build the sentence',
            instruction: 'Build each sentence using the starting word and pattern in the hint, then listen to the recording. (Other Ukrainian word orders can also work for emphasis; this check matches the lesson’s model order.)',
            items: [
              {
                words: 'чита́є / за́раз / хто',
                answer: khtoZarazChytaie.text,
                hint: 'Who is reading right now? (Start with хто: question word → time → verb.)',
                sound: khtoZarazChytaie,
                explanation: 'Model order — question word → time → verb: Хто за́раз чита́є?',
              },
              {
                words: 'відпочива́є / вона́ / вдо́ма',
                answer: vonaVdomaVidpochyvaie.text,
                hint: 'She’s at home, resting. (Start with вона́: person → place → verb.)',
                sound: vonaVdomaVidpochyvaie,
                explanation: 'Model order — person → place → verb: Вона́ вдо́ма, відпочива́є.',
              },
              {
                words: 'ро́бите / ви / за́раз / що',
                answer: vy3.text,
                hint: 'What are you (polite) doing right now? (Start with що: question word → person → time → verb.)',
                sound: vy3,
                explanation: 'Model order — question word → person → time → verb: Що ви за́раз ро́бите?',
              },
              {
                words: 'обі́дає / він / за́раз',
                answer: ty4.text,
                hint: 'He’s having lunch right now. (Start with він: person → time → verb.)',
                sound: ty4,
                explanation: 'Model order — person → time → verb: Він за́раз обі́дає.',
              },
            ],
          },
        },
      ],
    },
    {
      id: 'transfer',
      title: 'Нове́ сло́во · Try a new verb',
      blocks: [
        {
          pictures: [
            {
              src: asset('waiting-day.webp'),
              alt: 'A smiling man in a brown jacket and scarf stands by a wooden bus stop checking his watch.',
              caption: '{chekaty} · to wait',
            },
          ],
        },
        { p: 'Here is a brand-new regular **-ати** verb: {chekaty} (“to wait”). Before you check the recordings below, say all four forms aloud yourself using the same endings (**-ю, -єш, -є, -єте**) and keeping the stress on **а́**.' },
        {
          exercise: {
            kind: 'fill-in',
            name: 'Нове́ сло́во · Use чека́ти',
            instruction: 'Apply the -ати pattern to чека́ти in four short sentences.',
            items: [
              {
                sentence: 'Я ___ тут.',
                answer: chekaiu.text,
                options: [chekaiu.text, chekaiesh.text, chekaie.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: drop -ти and add -ю for я → чека́ю.',
                  'чека́єш goes with ти, not я.',
                  'чека́є goes with він or вона́, not я.',
                ],
              },
              {
                sentence: 'Ти за́раз ___?',
                answer: chekaiesh.text,
                options: [chekaiesh.text, chekaiu.text, chekaiete.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: drop -ти and add -єш for ти → чека́єш.',
                  'чека́ю goes with я, not ти.',
                  'чека́єте goes with polite ви, not familiar ти.',
                ],
              },
              {
                sentence: 'Він ___ там.',
                answer: chekaie.text,
                options: [chekaie.text, chekaiu.text, chekaiesh.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: drop -ти and add -є for він → чека́є.',
                  'чека́ю goes with я, not він.',
                  'чека́єш goes with ти, not він.',
                ],
              },
              {
                sentence: 'Ви за́раз ___?',
                answer: chekaiete.text,
                options: [chekaiete.text, chekaiesh.text, chekaie.text],
                mode: 'form-choice',
                optionWhy: [
                  'Right: drop -ти and add -єте for ви → чека́єте.',
                  'чека́єш goes with familiar ти, not ви.',
                  'чека́є goes with він or вона́, not ви.',
                ],
              },
            ],
          },
        },
        { p: 'Listen and check all four forms and two full sentences with {tut} (“here”) and {tam} (“there”):' },
        { row: [chekaiu, chekaiesh, chekaie, chekaiete] },
        { row: [yaChekaiuTut, vinChekaieTam] },
        {
          exercise: {
            kind: 'type',
            name: 'Напиші́ть · Type what you hear',
            rows: typingRows,
            instruction: 'Listen to each word and type it without the stress mark. Switch to “Use my own keyboard” if you already have Ukrainian set up.',
            items: [chytaiu, vdoma, zaraz, chekaiu, obidaie].map((word, index) => ({
              prompt: `Word ${index + 1}`,
              sound: word,
              answers: [plain(word)],
            })),
          },
        },
        {
          exercise: {
            kind: 'handwriting',
            name: 'Напиші́ть руко́ю · Write by hand',
            instruction: 'First, cover the screen and try writing чита́ю on paper from memory (play the sound below if you need a cue). Then trace the four joined models here and write чита́ю on the blank pad to compare your joins.',
            lines: ['зараз', 'вдома', 'читаю', 'чекаю'],
            copy: 'читаю',
            sounds: [zaraz, vdoma, chytaiu, chekaiu],
          },
        },
        {
          exercise: {
            kind: 'quiz',
            name: 'Ва́ша че́рга · Your turn on the phone',
            instruction: 'Play the caller’s line, say your reply aloud first, then play both choices and pick the reply that fits.',
            questions: [
              {
                ...reply(
                  'Your sister calls. Answer aloud first, then pick the reply that fits.',
                  ty2,
                  ty4,
                  'You greeted your sister back, said what you are doing, and asked А ти?',
                  'Your sister asked what you are doing, not what Dad is doing.',
                ),
                host: hear(ty1, 'your sister'),
              },
              {
                ...reply(
                  'The line crackles and you miss the question. Ask politely to repeat.',
                  vy2,
                  vy4,
                  'Перепро́шую, повторі́ть, будь ла́ска politely asks the caller to repeat.',
                  'That answers the question instead of asking to repeat.',
                ),
                host: hear(vy1, 'your neighbour'),
              },
              {
                ...reply(
                  'Now you hear clearly. Answer and ask back politely.',
                  vy4,
                  vy2,
                  'You answered with Я обі́даю and asked back politely with А ви?',
                  'You already heard clearly — now answer and ask back.',
                ),
                host: hear(vy3, 'your neighbour'),
              },
            ],
          },
        },
        { heading: 'Speak for yourself' },
        { p: 'Close the recordings for a moment and say two true sentences aloud — one about yourself (**Я…**) and one about someone you know (**Він…** or **Вона́…**).' },
        { p: '**Self-check:** Did your verb ending fit the person (**-ю** for **я**, **-є** for **він / вона́**)? Check your form in the Part 3 table, then try again with a different activity.' },
        { p: 'Next, cover the check line below and ask both questions aloud from memory: first as if calling a sibling or friend, then as if calling an older neighbour.' },
        { p: 'Check your two questions against the recordings:' },
        { row: [shchoTyRobysh, shchoVyRobyte] },
      ],
    },
    {
      id: 'recap',
      title: 'Словни́к · Word list',
      blocks: [
        { p: 'Tap any word or phrase to hear it again. Review the pronouns, adverbs, four regular **-ати** verbs, and polite phone phrases from this sitting.' },
        {
          list: [
            ya, ty, vin, vona, vy,
            zaraz, vdoma, tut, tam,
            chytaty, vidpochyvaty, obidaty, chekaty,
            shchoTyRobysh, shchoVyRobyte,
            aTy, aVy,
            pereproshuiu, repeat,
            pryvit, dobryiDen, diakuiu, budLaska,
            khto, shcho, tak, ni, tato,
          ],
          columns: 2,
        },
      ],
    },
  ],
  credits: {
    title: 'Voices and pictures',
    text: [
      'Anna Ohoiko of [Ukrainian Lessons](https://www.ukrainianlessons.com/) recorded the individual words and phrases for pronouns, question words, greetings, family, places, and asking to repeat ([essential phrases](https://www.ukrainianlessons.com/ph-essential/), [places](https://www.ukrainianlessons.com/ph-places/), [family](https://www.ukrainianlessons.com/vocabulary-family/), and [episode 11](https://www.ukrainianlessons.com/episode11/)).',
      'Lesson 7 verbs, example sentences, and phone calls use synthetic voices from Gemini 3.8 Flash TTS: Leda reads the standalone words and plays Sister A in Call 1; Puck plays Brother B in Call 1; Achird plays Caller A in Call 2; Autonoe plays B in Call 2.',
      'The lesson scenes and action pictures (reading, lunch, resting, waiting, and polite phone call) were illustrated with Gemini. Typography uses Noto Sans under the SIL Open Font License.',
    ],
  },
};
