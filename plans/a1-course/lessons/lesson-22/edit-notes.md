# What does he look like?

Questions for the owner: none

## Using the photos

Allow about 50 minutes. The eight parts take about 5, 6, 9, 9, 6, 7, 6 and 2 minutes. That includes the two captions copied by hand and written again from memory, the lines said aloud and the change of roles. Each learner needs a pen and a sheet of paper. In class, one person gives two clues and the other points. Alone, a learner describes Iryna before looking at the two lines that follow. Nobody is asked to describe a person in the room.

The first photo is the situation. The learner sees both men from behind, hears the clue and can choose before Olena corrects Nina. The conversation is the plan’s, word for word. It stands in two tables with the guess between them.

## Decisions from the plan

- Both men wear the same grey raincoat and stand with their backs to the camera. In the plan only the strip is missing, but in the portraits of lesson 18 the father has a moustache and other clothes, so one look at the faces would settle it without any Ukrainian. The next photo shows the faces.
- Olena took the photos on a wet walk round Lutsk Castle. That explains why she, Marko and the cousins aren’t in them, and why nobody could tell the coats apart. The wall and the two entrances are invented, and the credits say so.
- A high and a low entrance replace the two cabinets for **висо́кий** and **низьки́й**. The same man stands beside both as the measure. **Вхід** is glossed and isn’t practised.
- **Невисо́кий** stays out. The learner gets **Він не висо́кий**, which uses words they already have.
- Exercise 4 has the planned gaps and options in a Quiz. The FillIn button would play the whole line while the gap is still empty.
- The sorting task stands last, after the word list, as exercise 8. The numbers are exercise 6 and the three descriptions exercise 7.
- In exercise 2 the two men are seen from the front, so that every wrong line can be checked in the picture. Its wrong lines use only words from the conversation and the paragraphs before it.
- **О́чі те́мні** is added beside **О́чі сві́тлі**, because Bohdan’s eyes are the other half of the clue.
- Marko and Sofiia illustrate **хло́пчик** and **ді́вчинка**. The card of Denys brings back **ро́дич** and **двою́рідний брат**.
- The album cover is the family print from the register. It gives one more try at the hair clue. The museum record names the family, the village and the year. The lens stands at the start of the close-up part.
- The 200-hryvnia note has Lesia Ukrainka on the front and the entrance tower of Lutsk Castle on the back. The 50-hryvnia note has Mykhailo Hrushevsky. Both come from the pages of the National Bank of Ukraine.
- **Краси́вий** stands in a comment about a favourite actor and in no exercise.

## Pictures for lessons 23 to 26

`site/src/data/a1/lessons/lesson-22/pictures.ts` is the source of the people. The portraits of all of them come unchanged from lesson 18, and those of Anna and Denys from lesson 20.

| Person | Fixed features |
| --- | --- |
| Mariia | red-brown curly hair, glasses, wine-red dress |
| Ostap | short grey hair, long pale beard, blue shirt. The older photo has the same face with a black beard |
| Bohdan | black hair to the collar, moustache, dark eyes |
| Andrii | dark brown cropped hair, light eyes. The older photo shows him as a little boy in green |
| Iryna | long fair hair over the shoulders, purple dress, nearly as tall as the men |
| Marko, Olena, Sofiia | the portraits of lesson 18 |
| Anna, Denys | the portraits of lesson 20 |

`parts()` gives each portrait as separate layers (back hair, coat, trim, skin, fringe, eyes, nose, beard, mouth, extras). `looks` holds the coat, the hair and the cut of each person. `backs` has the two men from behind and `standing()` puts any of them on a whole figure. On the contact sheet the front hair of Andrii and Bohdan is a little further apart in shade than in the album portraits, so that a phone shows the difference. The alt text of the first photo describes hair and place and gives no name.

## Voices and language

Anna Ohoiko reads the numbers, **воло́сся**, **о́чі**, **обли́ччя**, **чо́рний** and the returning words she has recorded. Halia Raptova reads nine other words. No word on its own uses synthesis. The conversation and the other whole lines use the donated HolosTTS voices, Olena and Nina as in the earlier lessons of the unit. None of them has a stressed **и**.

**Низьки́й** and **краси́вий** stay in print. In the only recordings we found, the stressed vowel is too close to the speaker’s **і**. The reasons are in `voices.tsv`.

VESUM supplies the forms. ULIF supplies the stress, including **о́чі** under **о́ко**. For **його́** the course keeps its own reading, because ULIF has the stress only for another word with the same letters.
