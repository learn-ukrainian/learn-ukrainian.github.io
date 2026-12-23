# What changed: from Astra’s first text to the lesson

Base: [the first text](https://github.com/learn-ukrainian/learn-ukrainian.github.io/blob/29ba66414685eccabd8c5736d131863a872301c3/plans/history-drafts/khreshchennia-988/draft.md) by GPT-6.3 Astra (PR 14350), with research by GPT-6.2 Sol. Second writer and page: Claude Opus 5.6.

The first text had about 1,200 words of story, four word entries, a sketch map and no pictures. The lesson has 1,970 words of story, 12 map stops, 26 word cards, 13 pictures, three myths and a timeline with two columns. Notes, captions, map, timeline, words and questions are not counted as story.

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
