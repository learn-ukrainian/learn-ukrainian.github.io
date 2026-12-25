# Whole lines for lesson 2, not on the page yet

State: 25 December 2026. Work stopped here on the owner's order until the new lesson workflow exists.
The page, `lesson.md` and the receipt are unchanged. These files are material for the next repair.

**No person has listened to these recordings.** The figures below come from programs.

## The recordings

Computer-made by [`make_lines.py`](make_lines.py), because no free human recording of these lines was found: Anna Ohoiko's
free files and the list of 43,614 Commons recordings have none. Program: HolosTTS (MIT). Voices:
[holos-voices-uk-cc0](https://huggingface.co/datasets/Morkon/holos-voices-uk-cc0) (CC0), made from Mozilla Common Voice.
Each speaker has one voice in the whole lesson, and no file has two speakers.

| Speaker | Voice in the pack |
| --- | --- |
| Olena | Жіноче сопрано · молоде · ясне |
| Nina | Жіноче контральто · доросле · яскраве |
| Dad | Чоловічий тенор · старший · чистий |
| Story | Жіноче сопрано · зріле · дуже високе |

| File | Speaker | Line | Seconds | Loudness, dB | Ukrainian recogniser wrote |
| --- | --- | --- | ---: | ---: | --- |
| `cat` | Story | Це кіт. | 0.91 | -19.0 | це кіт |
| `this-is-mum` | Olena | Це ма́ма, а це та́то. | 1.71 | -19.0 | це мама а це тато |
| `mum-is-here` | Olena | Ма́ма тут, а та́то там. | 2.15 | -19.0 | мама тут а тато там |
| `is-this-oksana` | Dad | Це Окса́на? | 1.26 | -19.4 | це оксана |
| `this-is-oksana` | Dad | Це Окса́на. | 1.22 | -19.4 | це оксана |
| `no-this-is-nina` | Olena | Ні, це не Окса́на. Це Ні́на. | 2.85 | -19.0 | ні це не оксана це ніна |
| `is-this-juice` | Nina | Це сік? | 0.91 | -19.3 | це сік |
| `yes-juice` | Olena | Так, це сік. | 1.17 | -19.3 | так це сік |
| `and-the-cat` | Nina | А кіт? Кіт там? | 2.30 | -19.0 | **а кіт кітав** |
| `no-cat-here` | Olena | Ні, кіт тут. | 1.15 | -18.9 | **ні кіттут** |
| `a-village` | Olena | Це село́. | 1.06 | -19.2 | це село |
| `and-this` | Nina | А це? | 1.10 | -19.0 | а це |
| `a-poppy` | Olena | Це мак. | 0.93 | -19.1 | це мак |
| `olena-and-nina` | Story | Це Оле́на, а це Ні́на. | 2.17 | -18.9 | це олена а це ніна |
| `mum-is-here-story` | Story | Ма́ма тут, а та́то там. | 2.54 | -19.0 | мама тут а тато там |
| `not-juice-cat` | Olena | Це не сік. Це кіт! | 2.42 | -19.2 | це не сік це кіт |

- **Listen first to** `and-the-cat` and `no-cat-here`. A second recogniser, which writes sounds, heard “k i d a m” and
  “k i t u t” there. It also wrote `d` for a final or first т in several files, and `s` for the ц of це, as it does for
  Anna Ohoiko's own це.
- **Melody.** The program reads a question like a statement. The questions here got the melody measured in three
  questions by Anna Ohoiko: 5 to 9 semitones up on the stressed vowel of the word that is asked about. Measured in the
  files: 6 to 7 semitones up in all four question files. In «Це Окса́на.» the voice falls instead.
- **Not measured:** the quality of і, и and е, hard and soft consonants, and how natural the voices sound.
  The sound check of `cto-audioqg` did not exist yet.
- On the page these files need the credit “Computer-made voice”, and `scripts/a1_course/sound.py` must accept the source.

## The teacher's points: what was checked, what was drafted

None of these wordings is in the lesson, and no teacher or reviewer has seen them.

| Point | On the real page | Draft |
| --- | --- | --- |
| No word about articles | true | “Ukrainian has no words for ‘a’ and ‘the’ either: **кіт** can be ‘a cat’ or ‘the cat’.” |
| а is “and, but” | true, in exercise 1 and in the word list | “and (side by side)”. In part 1: “‘Mum and Dad’ as a pair takes another word, which comes in lesson 4.” (`words.tsv`: і, lesson 4) |
| «А кіт?» is not explained | true | “At the start of a question **А** moves on to the next thing: **А кіт?** is ‘And the cat?’” |
| No recording of a question | true | `is-this-oksana` beside `this-is-oksana`; one button for each line. “In speech, the voice rises on the word you’re asking about.” Мариненко 2021, page 29, says that this word is stressed and the voice rises. |
| Exercise 8, item 3 has two right answers | **not true**: the picture is a poppy, so only «Це не кіт.» fits. But nobody says that of a poppy. | Nina asks «Це кіт?». Choices: «Так, це кіт.», «Ні, це не кіт.», «Ні, це не мак.» |
| Credits: “Oksana and and” | true | Put each name in quotation marks. |
| Two recordings of сік | the page of lesson 2 plays one, by Anna Ohoiko; lesson 1 had Halia Raptova's | `cto-a1sound1` reports that lesson 1 gets Anna Ohoiko's too. |
| Е explained by the English reading of Olena | true | “**Л** and **Е** stand side by side in **Оле́на**. Tap her name to hear them.” |
| Hard and soft | the text is true, but does not say what the two words mean | “The same letter can be hard or soft. Before **і**, the letters **Н**, **Л**, **С** and **Ц** are soft; before **е** they’re hard.” Заболотний, grade 5, 2023, printed page 76: before [і] consonants are soft or half-softened. The sentence about а, о and у can go. |
| Exercise 6 | Оле́на begins with a vowel, and learners look at О | “… sort it by its first consonant (in **Оле́на** that’s **Л**).” |
| “The whole evening” | one paragraph of 22 buttons | One line for each turn: Story, Story, Nina, Olena, Nina, Olena. |
