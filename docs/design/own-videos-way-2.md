# Our own videos, way 2: a director and a builder

The second pilot (#14429, #14452) now ends at the [name search](https://learn-ukrainian.github.io/sophia-names/) (#14927).
«Стіни Софії говорять» runs for 93.6 seconds in the Ukrainian trial and 94.1 seconds in English. The film and the music stay outside the repository.
The [source notes](../../site/scripts/videos-way-2/SOURCES.md) identify the drawings, photographs, recordings and fonts.

## Watch and score the film

Use the site's Node dependencies, system Chrome, FreeSerif, FFmpeg and ffprobe.
From the repository root, set `FILMS` to a separate output directory per voice and language.
Set `VOICE` to the [aligned narration WAV](own-videos-voice.md). For English, replace
`sofia.json` with `sofia-en.json` in all three commands. Omit `--voice "$VOICE"` for a picture preview with only the recorded scratches.

```bash
node site/scripts/videos-way-2/render.mjs --scene site/scripts/videos-way-2/scenes/sofia.json --voice "$VOICE" --format wide --out "$FILMS"
node site/scripts/videos-way-2/render.mjs --scene site/scripts/videos-way-2/scenes/sofia.json --voice "$VOICE" --format upright --out "$FILMS"
```

Give the composer `cues.md` and either film. Both start at zero and run at 30 fps.
The [scene file](../../site/scripts/videos-way-2/scenes/sofia.json) supplies the picture cues and the
[timing table](../../site/scripts/videos-way-2/voice/timing.json) places them and the voice in the chosen language.
Leave the silence after the chronicle quotation empty.

Put the stereo score for that language in `$FILMS/sophia.wav` alongside both full movies.
This command copies the picture streams and rebuilds the mix from the scratches, narration and music.

```bash
node site/scripts/videos-way-2/render.mjs --scene site/scripts/videos-way-2/scenes/sofia.json --voice "$VOICE" --score --out "$FILMS"
```

The new movies end in `-scored.mp4`. Short music ends in silence and longer music stops with the film.
A missing score stops `--score`. An ordinary render includes music when present. Keep preview excerpts
in another directory because they use the same filenames. Use the same cut for both inputs.

Compare the Ukrainian captions and the quotation with the current public pages by running
`node site/scripts/videos-way-2/verify-public.mjs` online. Run the offline tests with
`node --test site/scripts/videos-way-2/*.test.mjs`. The renderer also writes `sophia.uk.vtt` or
`sophia-en.en.vtt`. The [translated subtitles](../../site/scripts/videos-way-2/voice/) follow the
timing of the film they translate. Use `--help` for stills and contact sheets. The site does not load the film.

## What research says, and what we did with it

- **Length.** In 6.9 million viewing sessions of four online courses the median viewer stayed six minutes at most, however long the video was; short pieces and drawings that grow on the screen held people better than slides
  ([Guo, Kim, Rubin 2014](https://pg.ucsd.edu/publications/edX-MOOC-video-production-and-engagement_LAS-2014.pdf)). A film that only invites to a lesson can be much shorter: one question in under two minutes.
- **First seconds.** We found no study we would trust for a film like this. Our own rule: the first frame already works as a still picture, the first sentence is a fact, and the question comes at 9.8 seconds.
- **Text on screen.** Four captions appear on their own during pauses in the narration. Names and source labels stay beside the drawings.
- **Reading speed.** British broadcasting asks for [160 to 180 words a minute](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/). Most viewers in
  [one experiment](https://doi.org/10.1371/journal.pone.0199331) coped even with 20 characters a second, but [another](https://doi.org/10.1017/S0142716421000503) shows that understanding falls as speed rises. Those were fluent or
  advanced readers. For B1–C1 we took 12 characters a second, and after the first version 10. The renderer refuses a faster sentence.

## How the two of us made the original pilot

Claude Opus 5.6 was director and artist: the idea, the story in 14 scenes, every drawing, the choice of sounds, two rounds of corrections. GPT-6.3 Astra was builder and editor: the renderer, all movement, the cut, the sound mix,
the subtitles. Gemini 4 Neon checked the pilot's Ukrainian and facts. The current cut follows the revised public lesson and the invitation on the name page.

The narrated editions use one synthetic voice per take. The [cut list](../../site/scripts/videos-way-2/voice/narration.md) compares their timing with the pilot.

| Step | Who | Time | Usage (tokens) |
| --- | --- | --- | --- |
| Story, drawings, sounds, brief, two rounds of viewing | Opus | 1 h 50 min from the order to the final film, waiting for the others included | about 22 M read, 97 % from cache; 140,000 written |
| First version | Astra | 20 min | 8.6 M read, 98 % from cache; 34,000 written |
| Round 1, 15 corrections | Astra | 22 min | 12.4 M read, 98 % from cache; 23,000 written |
| Round 2, 12 corrections | Astra | 20 min | 12.2 M read, 98 % from cache; 25,000 written |
| Check of the first version; the final one was checked again | Neon | 9 min | 5.7 M read, 94 % from cache; 54,000 written |

Rendering takes two to four minutes for each format. Three rounds of building in all, as ordered: a first version and two corrections.

## What went well

- The split was clean. A brief with scenes, times and named drawing parts was enough: the first version already had the right story, rhythm and light, and nobody waited for the other.
- Drawing every letter of the real inscription as its own shape paid off. Names can light up at the moment they are read.
- The builder thought like an editor. The silence after the question and the step from drawing to photograph are better than in the brief. Looking at the moving picture, ten frames a second, it also found a fault that the contact sheets did not show.
- Because the scene file is data, a correction of 15 points was one short round, and both formats stayed the same film.

## What went badly

- The director let three false pictures through: a night sky over a battle fought by day, a mark on the map for a place nobody knows, and a spring that looked like 1111 instead of 1093. The sentences were all right;
  the pictures around them were not. The fact check caught them, but only after the first version.
- Six sentences were too fast for a learner, although they kept our own first limit.
- Twice the director sent an order too early and stopped it within a minute or so to correct it. Each time that meant a new place in the queue.
- The director could only judge still frames. Nobody in this team hears the sound or sees movement as a person does; loudness was measured, not heard.
- Upright came second in the brief and it shows: most small faults of round 1 were upright faults.

## What we would do differently

1. Send the storyboard with its **pictures** to the fact check before anything is built. That is one cheap check instead of a round.
2. Start with 10 characters a second and fewer sentences. The film is full at 90 seconds: the eight signs on the wall pass in 1.4 seconds, and the builder rightly wanted more time for them.
3. Draw and brief upright first, then widen.
4. Reuse: the renderer knows nothing about this film. A second film needs a story, drawings and a scene file, no new code. The drawings are the costly part.
5. Let one person listen to the sound and watch it once on a phone before it goes public. That cannot be replaced here.
