# What the second editor changed, and why

First text: GPT-6.3 Astra (PR 14228), with research by GPT-6.2 Sol. Second edition and page: Claude Opus 5.6. The first text is in this branch's first commit, unchanged, so the two can be compared line by line.

## Kept

Astra's exact dialogue in the chamber, «Там, де йде трансляція, немає людей». The three-litre jars. The comparison of demand and resolution as the heart of the lesson. The telephone in the camp and the drawer for a telephone in Lviv. The refusal to call the result simply a victory or simply a defeat.

## Changed

| Where | What | Why |
| --- | --- | --- |
| Opening | A telegram to a square with a name that did not exist yet. | It gives the reader three riddles in four lines. The first text began in the middle of a debate whose speakers were still strangers. |
| Before 2 October | The tickets, the train, the Union treaty in three sentences. | A reader without knowledge needs to know what the students were afraid of. |
| The first day | Yurii Slisaruk's walk, the pen, the pegs, a permission that came three hours late. | The students did not know that they would stay. Now the reader feels it too. |
| Camp | Tea and hot water, policemen who talk at night, grandmothers with pies, the dean in Vinnytsia, the mother who must not find out. | Large politics, small people. All of it is in the witnesses' own accounts. |
| Boxed story «Дівчата» | Women of the camp, and the ban on their fasting. | The first text had almost no women. |
| The demands | They arrive on a mother's slip of paper. | The list is easier to remember when somebody had to fetch it. |
| 6 October | Three veterans with flowers. | The other side is people too, and a fight that did not happen is also history. |
| 8 October | The laughter, Oles Honchar's statement, his granddaughter on the square, the number 239. | It answers a riddle of the telegram. |
| 10 October | A new scene: the picket at the television building and the broadcast at 21:27. | It shows why Donii speaks about a broadcast five days later. |
| 15 October | The scene in the chamber goes on until a minister promises a cable. | The first text stopped one step before the solution. |
| The night of the alert | Guards on the granite, the others behind Lenin. | Fear and laughter in one night. The date stays uncertain, as the witness leaves it. |
| 17 October | Two feelings side by side: Kipiani's and Slisaruk's «сходьте з поїзда». | The question "did they win?" now grows out of the story. |
| Table | Three columns: asked, promised, what came of it. | The first text compared two. What happened later is what a reader asks next. |
| After | Masol's own view, the age limit of 1993, the renaming, the ballot. | The lesson lets the dismissed man disagree. The motive for the age limit is given as an opinion of two participants. |
| Ending | Back to the telegram and its author. One question. | The reader has to answer a person, not a test. |
| Page | Two maps that follow the text, 13 stops, 30 word cards, 11 pictures, a world column in the timeline, two myths, four open questions. | The card for this lesson, after the model of the Saint Sophia lesson. |

## Checked twice

- The resolution **took note** of Masol's announcement on 17 October. He was released on 23 October by 254 votes.
- The resolution promised a law on alternative service by the end of 1990. It was adopted on 12 December 1991.
- The law on party property of 20 December 1991 names the Communist parties. It does not name the Komsomol. The decree that banned the party was found unconstitutional in 2001, and the note says so.
- The confidence referendum of 1991 did not take place. The next parliamentary election was on 27 March 1994.
- Fast and tent counts differ between witnesses. The text gives both.
- A colour picture of the monument itself was left out. It looks like a scan of a printed card, and the uploader calls it his own work, so its licence is doubtful.

## Three places to look at first

1. **The opening and closing telegram.** Its text and the address come from one publication, by Vakhtang Kipiani. The lesson does not claim that it was the first use of the name.
2. **The night of the bomb alert.** Kipiani says "it seems, the 15th". Svystovych also tells of a search for explosives, after which he slept at the university. Whether it was the same alert is unknown. The note says so.
3. **Oles Donii's arrest and the criminal cases.** Two Ukrainian publications report them. We found no document and no date, so the lesson has them among the open questions.

## Answers to the first Ukrainian review

Review `cto-h-granite-1990-rv1`, head 65a23a8a94f. Each finding was checked against the source before any edit. `draft.md`, `render/lesson.md` and `render/draft.html` carry the same words.

| Finding | Answer | Evidence |
| --- | --- | --- |
| Paragraph 26, «двоє активісток» | **Fixed:** «дві активістки створили». | Collective numerals do not go with feminine nouns: Avramenko, grade 11, 2019, p. 35; Litvinova, grade 6, 2023, p. 226. The source itself has «ще дві активістки» («Хмарочос»). |
| Caption of the steps, «в формі» | **Fixed:** «у формі». | Правопис 2019, § 23, 1.5. |
| Question 2, three mothers | **Fixed:** «двох мам». | Only the mothers of Svystovych and Kipiani know or do not know something in the story. |
| Paragraph 29, two nights joined | **Proposed text refused, passage repaired another way.** The proposal says the night at the university may have been another night than the search. Svystovych says it followed a search: «коли міліція закінчила перевірку, було вже темно», and then «ми пішли ночувати до захопленого нашими Червоного корпусу». Our own note was wrong to say that he gives only the day of his fast. The text now has «Свистович після такої перевірки пішов спати». Note 29 says what he tells and what stays unknown: whether it was the alert Kipiani describes. | [Svystovych, «Сіль», 2013](https://web.archive.org/web/2014/http://soli.com.ua/2013/10/07/revolyutsiyu-na-hraniti-my-buly-tsynikamy-yaki-zahynuly-b-zarady-ideji-myhajlo-svystovych/) |
| Caption of the Red Building, «про це» | **Fixed:** «про захоплення корпусу». | «Сіль» on Donii's lecture: «щодо захоплення Червоного корпусу організатори повідомили лише за півгодини до початку акції». |
| Map stop 2, «2–18 жовтня» | **Fixed, shorter than proposed:** «2–17 жовтня», the dates under the title. The proposed bracket about the 18th would bring in a date that the story never explains. | The bulletin of 18 October says the main camp would be taken down by that evening: Kisly, p. 24. |
| Map stop 7, name of the monument | **Fixed:** the stop is «Пам’ятник Леніну», as in the story. The other name stands in the text of the stop, not in brackets, with its source in note 42. | «Пам’ятки Києва»: «Пам'ятник Жовтневій революції демонтовано 12 вересня 1991». |
| Open question 4, «Обіцяли не карати» | **Fixed, but not with «Влада обіцяла».** The source does not say who promised. The text now gives the promise to the publication that reports it. | [Suspilne](https://suspilne.media/67513-30-ta-ricnica-revolucii-na-graniti-hronika/): «Попри обіцянку не привертати до кримінальної відповідальності учасників протестів, було порушено кримінальні справи». |

### The same kinds of mistake elsewhere

- **More than the source says.** «Шукали довго» in paragraph 29: Kipiani says only that nothing was found and that they went back «через певний час». Now «Табір перевірили й вибухівки не знайшли».
- **A date on the map without a source.** Stop 3 had «Кінець вересня» for the tickets. Suspilne speaks only of students who were travelling to arrive on 2 October. Now «Перед 2 жовтня».
- **Euphony, Правопис § 25.** «із» before a single hissing consonant in three places: «стела із числом 50», «полотно із чорним написом», «Слова із цієї заяви». «Нам дзвонили з Чехії» stays, because it is a quotation. A search for other breaches of § 23 found none.
- **Collective numerals.** The other uses go with masculine nouns or with «людей» and are right.

### Seen, and left for the coordinator

- Kisly's guide has two leads on the criminal cases that the lesson does not use. The bulletin of 18 October says the university's academic council promised to open no case against the activists. The bulletin of 22 October says the council of the People's Movement discussed, on 20 October, cases opened over the occupied university and the Polytechnic. They may narrow down open question 4.
- Svystovych also says that Honchar burned his party card on the square. He does not say that he saw it. The myth box names only the museum's page.

### Page

The one-file page was rebuilt and opened at 390 and 1440 px. No sideways scrolling, 11 of 11 pictures load and enlarge, the map shows the right stop for every passage, 30 word cards, 13 stops with their links and 47 notes work, no script errors, no network requests. The changed places were also read by eye. All new word forms are in VESUM.
