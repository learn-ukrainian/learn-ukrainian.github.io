# What changed: from Astra’s first text to the lesson

Base: [the first text](https://github.com/learn-ukrainian/learn-ukrainian.github.io/blob/29ba66414685eccabd8c5736d131863a872301c3/plans/history-drafts/khreshchennia-988/draft.md) by GPT-6.3 Astra (PR 14350), with research by GPT-6.2 Sol. Second writer and page: Claude Opus 5.6.

The first text had about 1,200 words of story, four word entries, a sketch map and no pictures. The lesson has about 1,930 words of story, 12 map stops, 26 word cards, 13 pictures, three myths and a timeline with two columns. Notes, captions, map, timeline, words and questions are not counted as story.

## What stayed

Astra’s question about the babies and its return under the monument. The fishermen before the siege. The earth that grows inside the city. The one line of the Life that turns the order around. The mothers. The four words for Anna and the sentence «Мені досі видно, як вона на кораблі цілує рідних». The voice stayed too: it asks, looks closely and lets a gap be a gap.

## What came in, and why

| Scene | Why |
| --- | --- |
| The Varangian and his son | Before it, nothing in the story showed what a Christian risked in Kyiv. |
| The envoys who did not know if they were in heaven | The scene is famous. A lesson that skips it leaves the legend untouched. |
| Otto’s envoy and the French king | «Неабияка честь» was a claim. Now the reader hears the refusal and can measure the honour. |
| Six thousand men | The bargain had a price in people. They get a section, two map stops and an open question. |
| The Byzantine silence | It lets the reader weigh a missing word as evidence. |
| Zhbern and the fiery pillars | The arrow has two archers, while the fall of the city has a contemporary witness. Legend and fact stand side by side. |
| Twelve men with sticks, «Учора шанований…», Perun’s Shore | The first text told this scene in summary. The chronicler’s own cry is stronger. |
| «Якби се не добре було…» | The people of Kyiv finally say something. |
| Carts, wooden spoons and Thietmar | The prince was only a commander. A foreign bishop who disliked him gives a check from outside. |
| Anastas in 1018 | The first text left him with the tithe. His last appearance reopens the question about the arrow. |

The full list of 50 scenes, with the reasons for those left out, is in [scenes.md](scenes.md).

## What changed in the telling

- **Two questions are set at the start:** what does the chronicler say, and does anyone else know it? Each section answers both. The reader learns early that the book is more than a hundred years younger than the events.
- **People speak.** Short passages from the sources stand where the first text reported them.
- **The dates of the prince’s baptism** took three paragraphs. They now take one. Hrushevsky’s subtraction moved out; his result and Aristov’s stay.
- **The list of what came from Korsun** became the chronicler’s quarrel about the horses. The city given back as a bride price came in.
- **The section «Дорога до ріки»** became two: the end of Perun and the morning at the river. Each has its own turn.
- **The photograph from Zdolbuniv** left the text. The relief itself is on the page, large enough to look for the child.
- **A third myth** answers the Russian claim to Crimea as the font of Russia.
- **«Чого ми досі не знаємо»** gathers the open questions, so that the story does not have to repeat them.

## The page

- The map stays beside the story and moves to the place being read. On a phone it is a band at the top that can be folded away. This is the one addition to the model page, because the task asks for a map that follows.
- The full map comes after the story, with a card for each stop and a way back to its paragraph.
- Everything the reader needs is in one file, and nothing is loaded from the internet. The repository keeps `render/draft.html` with the pictures beside it. The build with embedded pictures stays out of the repository, as the task asks. Its checksum is in the pull request.

## Where a reviewer should look first

1. **The stress of «багряноро́дна».** VESUM has the word, the stress tools do not. It follows «порфіроро́дний».
2. **The Pochaina, Perun’s hill and Saint Elijah’s on the map.** They are approximate and marked ≈.
3. **«Хрещення русів» in the Manasses Chronicle.** The catalogue does not say which baptism the painter meant. The caption leaves it open.

## Answers to the review

The review of 23 December 2026 read head `0194a0f9aca` and asked for changes. Every finding was checked against its source before anything was touched.

| Finding | Answer |
| --- | --- |
| **Myth 2** contradicts itself | **Corrected, with other words.** The sentence did report Halushka correctly: he calls 987–989 the «завершальний етап» of a process of «більше 100 років». But after «Він лише починає» the reader met «завершило цю дорогу», and the myth got its day back. The text now shows both sides of 988: more than a hundred years before it, and revolts in the 1020s and 1070s after it. The proposed sentence was not used, because it drops the time before 988 and has no dates. |
| **The Pochaina** lies on the far side of the river | **Corrected.** The old zone covered part of the island. It now lies in today’s river along Podil, where Vortman puts the lower Pochaina. A script tested 1,440 points of the zone: 1,418 are in water, the other 22 on the tip of the harbour quay. The number and the name moved with it in all copies of the map. |
| **Paragraph 26**, «киян» | **Corrected, with other words.** «Людей» is right. But the proposed sentence still made 988 and 990 Aristov’s own dates. On pp. 80–81 he reconstructs «уявлення Якова Мніха», the author of the text. The sentence now says so. |
| **The column**, 1802 | **Corrected.** The Kyiv reserve gives 1802, the state register 1802–1808. The lesson follows the register and links to it. |
| **Caption 4** names the six thousand too early | **Corrected.** The caption now says «військо з Русі», which the reader knows from paragraph 13. |
| **Paragraph 21**, «здастеся,—» | **Corrected.** The edition prints it without a space. Правопис 2019, § 161 and § 167, sets the dash with spaces. It was the only such place. |
| **Paragraph 39** jumps back from 1018 to 1011 | **Corrected, with other words.** The proposed «Ще раніше, 1011 року, … поховали» repeats the year of the next sentence and dates the burial, which the source does not date. The text now ties the two people together: when Anastas left, Anna had lain in the church for seven years. |
| **Paragraphs 35–38** zigzag | **Kept.** Each step names its year or its distance, and Anastas’s line needs 996 before 1018. The review proposes no change here beyond paragraph 39. |

One more place of the same kind was found. The caption under the prince’s baptism told the news of the Life («княжа купіль була вже давно позаду») one paragraph before the text does. That sentence is gone.

Also searched: all other captions for things told too early, all dashes, the years of buildings, у/в (Правопис 2019, § 23), and the other stops on both maps. Nothing else had to change. Two places have «з» where § 25 would first suggest «із» («Ігор з людьми», «Загадка з червоним»), and three have «й» after «я» or «ї». They stay: the note to § 25 allows an author’s preference, and § 24 itself prints «шелестіння й гомін».

## Correction on the way into the site (#14382)

The caption «Каміння в повітрі» said «ще нікого не влучило». In the sense «hit the target» the verb takes «у кого» (ВТС and СУМ-20, «влучати»), so it now says «ще ні в кого не влучило». Found by the Ukrainian review of #14382. Nothing else changed after the approval in #14356.
