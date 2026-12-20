# A1 lesson 1 audio sources: Anna Ohoiko and Yabluko (2026-12-20)

Facts for the lesson 1 author. Nothing was cut or listened to. Timings are the candidate boundaries from [the media map](../../../plans/a1-plan-v5/media-map.md) and the [sound index](../../../plans/a1-sound-index.json), not verified voice edges. Checks ran 2026-12-20 UTC.

## Counts

- **Lesson 1 items:** 14 (6 letters, 3 syllables, 5 words). Anna source found for 11. Gap for 3 syllables (ма, та, то).
- **Anna URLs checked:** 6 YouTube watch pages (all 200), 5 direct MP3 files (all 206 on a byte-range request), 6 publisher pages for episodes 6 and 7 and the ph-/alphabet pages (all 200).
- **403 among lesson 1 candidates:** 2. The raw Buzzsprout MP3s behind the episode 6 and 7 family clips return 403 after redirect. Use the publisher episode pages, which answer 200. The media map gives only the count of 36 forbidden raw podcast URLs. That list is not in the repository, so it cannot be checked whether these two are among the 36.
- **Local copies of Anna audio:** 0. No audio files exist under `data/`, `curriculum/` or `site/public/`.
- **Yabluko Elementary:** 13 SoundCloud playlists (introduction and modules 1–12), 119 tracks, 215.3 minutes. Track titles are "Запис N" ("Recording N"), some with a date suffix, and descriptions are empty. Metadata cannot match any track to a lesson 1 letter or word, so alphabet coverage is unknown in all 13 playlists. The introduction is the first to audition.
- **Lesson 1 clip backup:** Halia Raptova, The Shtooka Project, CC BY 3.0 US. Credit is in `FirstReading.astro` on the PR #14116 branch. PR #14116 is open and on hold.

## Sources table

Times are seconds from the start of the file or episode. "Unlistened" means the clip data records "nobody has listened yet". I searched the 1,288-entry sound index for every item. Only files named in `a1-plan-v4-clips.json` were speech-checked.

| Item | Source | Locator | URL check | Local copy | Track durations (s) | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| а (letter) | Anna, YouTube "How to pronounce А in Ukrainian" (`hvB3VpcR3ZE`) | Whole video; no cut point (onset only) | oEmbed 200; watch 200 | None | — | Cue pending in media map |
| о (letter) | Anna, YouTube (`gJFxRIPRZbI`) | Whole video; onset only | oEmbed 200; watch 200 | None | — | Cue pending |
| у (letter) | Anna, YouTube (`VB1O6PmtYRU`) | Whole video; onset only | oEmbed 200; watch 200 | None | — | Cue pending |
| м (letter) | Anna, YouTube (`Ez95H4ibuJo`) | Whole video; onset only | oEmbed 200; watch 200 | None | — | Cue pending |
| к (letter) | Anna, YouTube (`J7sGEI4-xJo`) | Whole video; onset only | oEmbed 200; watch 200 | None | — | Cue pending |
| т (letter) | Anna, YouTube (`m-jcLR_gK0k`) | Whole video; onset only | oEmbed 200; watch 200 | None | — | Cue pending |
| ma (ма) | None as a bare syllable | No bare-syllable clip in the media map, clip data or sound index | — | — | — | **Gap.** It occurs only inside longer words and phrases, such as ма́ма (clips 12-w03, 11-C, 12-B2). Record or find a source |
| ta (та) | None as a bare syllable | No bare-syllable clip. The index has та only inside the phrase "Захоплююся вашою сміливістю та самовідданістю" (a conjunction, not the syllable) | — | — | — | **Gap** |
| to (то) | None as a bare syllable | Not in media map, clip data or sound index as a standalone entry | — | — | — | **Gap.** It occurs only inside longer words, such as та́то (clip 12-w04) |
| mom (мама) | Anna, episode 6, single word "ма́ма" (clip 12-w03); episode 7, phrase "моя́ ма́ма" (clip 12-B2) | Episode 6: 292.75–293.43 (single word). Episode 7: 250.74–251.89 (phrase). Media map lists the phrase under L11 | Episodes 6 and 7 pages: 200. Raw MP3s: 403 | None | — | Single word is unlistened. Longer passages also contain the word (clips 11-C and 15-C, episode 7; 16-A and 16-B). Use the publisher episode page, not the raw MP3 |
| dad (тато) | Anna, episode 6, single word "та́то" (clip 12-w04); episode 7, phrase "мій та́то" (clip 12-B1) | Episode 6: 303.50–304.08 (single word). Episode 7: 248.66–249.73 (phrase). Media map lists the phrase under L11 | Episodes 6 and 7 pages: 200. Raw MP3s: 403 | None | — | Single word is unlistened. Longer passages contain the word (clips 15-C, 16-A, 16-B). Use the publisher episode page, not the raw MP3 |
| here (тут) | Anna, ph-needs `21_tut.mp3`, labelled "тут …" | 0.00–0.94 (whole file) | MP3 206 | None | — | Unlistened. Standalone alternative: ph-places `33_tut.mp3` "тут" (MP3 206), not in media map |
| there (там) | Anna, ph-needs `22_tam.mp3`, labelled "там …" | 0.00–1.00 (whole file) | MP3 206 | None | — | Unlistened. Standalone alternative: ph-places `34_tam.mp3` "там" (MP3 206), not in media map |
| yes (так) | Anna, ph-essential `5_tak.mp3`, "Так" | 0.00–0.60 (v4 clip 11-w04; media map says whole file) | MP3 206 | None | — | Unlistened |
| Yabluko · Introduction | Mariana Burak, UCU School of Ukrainian Language and Culture | Playlist 120121575; 24 tracks, 26.6 min | oEmbed 200 | None | 141, 85, 57, 46, 73, 115, 170, 19, 46, 20, 43, 31, 47, 53, 28, 30, 29, 62, 72, 35, 122, 97, 41, 135 | First playlist to audition. Titles and descriptions give no topic, so alphabet coverage is unknown; audition tracks 1–24 |
| Yabluko · Module 1 | Same | Playlist 120121897; 13 tracks, 22.1 min | oEmbed 200 | None | 50, 135, 212, 174, 136, 133, 68, 91, 78, 85, 85, 39, 39 | Not mapped to L01 in media map |
| Yabluko · Module 2 | Same | Playlist 120122139; 9 tracks, 13.0 min | oEmbed 200 | None | 22, 59, 161, 41, 35, 224, 93, 59, 87 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 3 | Same | Playlist 120122346; 8 tracks, 12.9 min | oEmbed 200 | None | 116, 46, 26, 206, 67, 60, 47, 210 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 4 | Same | Playlist 120122563; 8 tracks, 11.8 min | oEmbed 200 | None | 94, 77, 72, 104, 104, 46, 51, 162 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 5 | Same | Playlist 120123108; 9 tracks, 18.1 min | oEmbed 200 | None | 51, 132, 89, 90, 84, 241, 42, 134, 224 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 6 | Same | Playlist 120124166; 7 tracks, 18.3 min | oEmbed 200 | None | 195, 122, 54, 266, 158, 99, 203 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 7 | Same | Playlist 120158607; 7 tracks, 22.7 min | oEmbed 200 | None | 181, 81, 63, 61, 136, 346, 497 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 8 | Same | Playlist 120158752; 6 tracks, 9.9 min | oEmbed 200 | None | 32, 109, 214, 51, 77, 110 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 9 | Same | Playlist 120158936; 8 tracks, 16.9 min | oEmbed 200 | None | 233, 166, 66, 182, 97, 71, 75, 125 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 10 | Same | Playlist 120159337; 4 tracks, 12.6 min | oEmbed 200 | None | 246, 72, 310, 130 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 11 | Same | Playlist 120159676; 9 tracks, 16.2 min | oEmbed 200 | None | 51, 157, 61, 116, 52, 157, 205, 74, 98 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |
| Yabluko · Module 12 | Same | Playlist 120159882; 7 tracks, 14.1 min | oEmbed 200 | None | 282, 132, 99, 77, 40, 181, 37 | Not mapped to L01; topic unknown from metadata; alphabet coverage not excluded |

## Next

- Audition Yabluko tracks for alphabet sounds, starting with the introduction (tracks 1–24). Metadata cannot settle coverage in any of the 13 playlists.
- Find or record a bare syllable source for ма, та, то. None is in the repository; the syllables occur only inside longer words or phrases.
- Listen before choosing: тут and там on ph-needs (labelled frames) or ph-places (standalone); так on ph-essential.
- Mom and dad: the single-word clips are on episode 6 (12-w03, 12-w04). Episode 7 has phrases only. Use the publisher episode pages, not the raw MP3s, which return 403.
- Track durations come from yt-dlp on the SoundCloud API. The publisher page returned 429 to a GET once; its HEAD returned 200.
