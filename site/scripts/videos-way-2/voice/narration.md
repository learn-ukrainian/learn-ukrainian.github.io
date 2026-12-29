# Saint Sophia, narrated

Read [the evidence](facts.md) alongside the [script](lines.json). The text is the one of 28 December 2026 with thirteen lines:
one princess, one son, no second Vsevolod explained at length. “Perhaps” in line 7 governs the identification to the end.

The film has no captions to read in silence. Short labels put a modern name beside the old letters: the witnesses,
«Всеволодова», the two princes, 1093, «мати його» and the names in the prayers.

Leave at least 0.8 seconds between lines. Keep the river on screen for the quotation and at least two seconds
of complete silence afterwards. The next sentence (line 11) has voice alone. End on the search field with at least
five silent seconds after the last question.

## One timing table

Edit [timing.json](timing.json) for both aspect ratios. Each picture row gives reference seconds from the scene file,
Ukrainian seconds and English seconds, in that order. Keep the reference column fixed. A change to one language moves its shots,
keyframes, labels, effects and score cues together. Keep the rows in increasing order.

Each speech row belongs to the line with the same number in [the script](lines.json) and to the paragraph with the same number in
[the request](sophia-voices.json). It gives the second in the film where the line begins and the second where it ends.
The marks include the soft edges of the cuts from the Achernar and Charon takes of `sophia6`.

To lay a recorded take under the film:

1. Cut the take at the pauses between the paragraphs into thirteen pieces.
2. Place piece *n* at the start of row *n* in a silent track as long as the film.
3. Write the real end into the row. If the pause is too short, move the later picture rows and starts of that language.
   Run `node --test site/scripts/videos-way-2/narration.test.mjs` from the repository root to check all three minimum pauses.
4. Pass the track to the renderer with `--voice`.

## Pictures

| Lines | Picture | Ukrainian | English |
| --- | --- | --- | --- |
| 1–3 | A stylus cuts the deed. Witnesses light up. Back to the buyer's line | 0–13 | 0–13 |
| 4 | The cathedral, the evening sun goes down | 13–18.6 | 13–18.6 |
| 5–8 | Her word on the wall, the couple, the two princes, the son. The prince disappears | 18.6–39.2 | 18.6–39.2 |
| 9 | The map: the flight to the river in flood. Then the flooded meadow with the shield | 39.2–47 | 39.2–47 |
| 10 | The river, then two seconds of silence | 47–54.6 | 47–54.6 |
| 11 | The chronicle page, «мати його», then her word on the wall | 54.6–63 | 54.6–63 |
| 12 | A signed prayer, then other names on the wall | 63–74.4 | 63–73.4 |
| 13 | The search field with an empty cursor. A light looks along the wall for the name | 74.4–83 | 73.4–82 |
