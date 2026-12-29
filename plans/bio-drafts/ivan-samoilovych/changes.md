# Ivan Samoilovych: what the second editor changed

First version: GPT-6.3 Astra (PR #14564). Source pack: PR #14551. Second editor and page: Claude Opus 5.6.

Writer: gpt-6.3-astra
Editor: claude-opus-5-6

`draft.md` and the page are generated from the same text, so they say the same. Every changed fact stands beside the exact words of its source in `additions.md`. The scene list is unchanged. The new word notes follow the original check in `fact-check.md`.

## Share of the first version kept

| Measure | Result |
| --- | ---: |
| Astra's words kept, in order | 79 % of 2,950 |
| Astra's words as a share of the new story | 70 % of 3,299 |
| Paragraphs that stand unchanged | 16 of 85 |
| Paragraphs | 86 in 9 parts (was 85 in 9) |
| Changed sentences with a changed or added fact | 111 |

A script compares the two texts in order.

The plan of the story is Astra's: the nine parts and their titles, the opening with the hetman under a hide, the two carts, the river that people cross by will and then by order, the word «незвідь» left open, and the hand in the church. The new sentences mostly say why something happened and who tells it.

## The weak places

| Place | What the text does now | Why |
| --- | --- | --- |
| Two dates for the election of the metropolitan (63) | The story says «Улітку 1685 року». Both days stand in the timeline source and in «Де розходяться свідчення». | The Encyclopedia of the History of Ukraine gives 18 (8) July. Doroshenko gives the feast of Peter and Paul, 29 June. The two calendars do not explain the gap, and the day changes nothing in the scene. |
| Who burned the steppe, and why the army turned back (83) | Three voices stand one after another. Velychko says that the khan sent a detachment. The Eyewitness repeats what «they say» about the hetman. Contemporaries quoted by Ohloblyn and Polonska-Vasylenko say that there was fodder enough. The story gives no verdict and says that Ohloblyn calls the reasons unclear. | The first text gave the rumour and the doubt but left out the burned bridges on the Samara. Velychko says that the suspicion was born there, and that «незвідь-хто» burned them. |
| The day of the arrest (86) | The story keeps the Saturday, on which Velychko and the Eyewitness agree. The map and the timeline say «22 або 23 липня». All sides stand in «Де розходяться свідчення». | Velychko writes Saturday, 22 July, but that Saturday was 23 July in the old style. Ohloblyn and Kryvosheia give 23 July. |

## The story, by part

| Part | Changed or added | Why |
| --- | --- | --- |
| I. Під шкурою | Why the first hetman was taken in secret, and what Moscow did with him: the executioner, the spitting, Siberia with his wife and brothers. The bad times that sent people across the river. | It is the same road that the hero will travel in the last part. |
| II. Кому передати грамоту | What Doroshenko wanted and what Moscow wanted. Who Khanenko was. The two sieges of Chyhyryn in 1674, in February and in July. | The first text ran the two sieges together, and a reader could not see why the two hetmans fought. |
| III. Через Тясмин | The night march of the relief force. The mine under the Lower Town. Gordon's demand for a written order. | The burning bridge now has a cause. |
| IV. Хто б не захотів іти | The full words of the order, with «для спільної одностайності». The permission to burn homes. The empty strip along the river. | The first text had cut the hetman's own reason out of his sentence. |
| V. Палицю лишити за двором | Priests waiting for days with bare heads. How Mazepa came to Baturyn. Why the colonel of Pereiaslav was arrested, and his name. The new title for the sons of officers. | The colonel comes back at the end, and the reader has to know him. |
| VI. Придане | His own words about the clergy, «обріталося аки в розтерзанії ума». | The hetman passes judgement on his own work. |
| VII. Лихо за свої гроші | What the Holy League was. What he wrote and what he said aloud are two separate things now. | — |
| VIII. Чи було чим годувати коней | The poet with the icon near Poltava. The dry summer. The bridges on the Samara. How the denunciation was written. | The wish for a long quiet life now stands in the year of the arrest. The first text only mentioned the poem in another part. |
| IX. За руку | The night with two regiments around the tent, the prayer, the bell and the psalm. Who the man at the church door was. The council of two thousand. Hryhorii's question and his black clothes. Where the hetman's wife was sent. The last scene at Khodorkiv. | All from the chapter of Velychko that the pack cites, and told as his account. The first text had the hand but not the night before it. |

## Around the story

These went from the story to «Де розходяться свідчення», where each side has its source: his first posts and his patron, and how many officers came to Pereiaslav. The same section is new for the birth year, the day Doroshenko gave up the mace, how far the army got in 1687, the fodder, the secret contacts with Crimea, and the two accounts of the exile.

## Left out on purpose

Three names of the conspirators of 1672 that never come back, the three blows of the executioner, the march to Smolensk in 1665, the number of articles from Kolomak. Each asked for another name or number and moved nothing.

## Faults in the source pack

- **The hetman's wife.** The pack lists her fate after 1687 among the things nobody knows. The Eyewitness Chronicle, on the page the pack cites, says that she was sent to Sedniv «на мешканя убого». The story and the family list say so.
- **The picture of Chyhyryn.** The pack calls it Castle Hill. Its Commons page says that it is the view from Castle Hill.
- **The church at Hustynia.** The picture shows the inside of the church, with later painting.

## The page

Nine chapters, 86 paragraphs, 3,299 words, 24 map stops on three maps, 55 word cards, 27 dates, 9 pictures with the cover, 6 events in the world, 11 disputed points and 6 open questions. There are more than twelve stops because the army went to Chyhyryn five times, and because the road ends in Tobolsk.

The first draft was hidden. The publication branch includes it in `series.json`.

## 29 December 2026

Paragraphs 21 and 32 now open word cards. The quoted «протопоп» appears only in the family list, so its card opens there. The two city names are linked in paragraph 56. The notes on the carts and the steppe explain the chronicler’s words. The date of the accusation follows paragraph 69.

GPT-6.2 Sol compared the sixteen new, changed or moved sentences with their sources (hist19-src-mnsa, 02:29:37–02:38:56 UTC). Twelve held and three state no fact to compare. For «возников» it found no explanation. Claude Opus 5.6 then opened p. 145 of the [Eyewitness Chronicle](http://litopys.org.ua/samovyd/sam04.htm). The word stands there without an explanation, and note 4 says that Bodianskyi’s edition and the Sudiienko copy lack it. The page therefore still calls the meaning probable. Gemini 4 Neon High read the changed passages (hist19-teach-samo, 03:03:30–03:10:47 UTC) and raised no points. The record pairs the first reading and its plan with this one.
