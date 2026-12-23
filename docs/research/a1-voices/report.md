# Synthetic voices for whole A1 sentences: listening test (2026-12-22)

For [#4696](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/4696). Do the listening test before reading this page: it names the engines.

## Result

- Four voices on the page each say the same 12 sentences: the two best free ones, Gemini and OpenAI. The owner hears them as letters A to D and picks one, or none.
- **HolosTTS cannot be used with the voices recorded here.** Its author says they were taken without the consent of the people they belong to. The engine could be used only with the voice of a reader who agrees.
- The licences and terms of Gemini, OpenAI, ukrainian-tts and Piper allow use in a free public course. The dearest costs about 22 dollars for the whole course.
- **Stress is the main risk.** When we moved the stress mark to another syllable, ukrainian-tts and Piper moved the stress every time and HolosTTS 9 times out of 10. Gemini and the larger OpenAI model did so 16 times out of 20.
- **Recommendation:** choose by ear. If a cloud voice wins, a Ukrainian speaker must hear every clip before learners do, because in about one test word in five the stress did not follow the mark. Human recordings stay the first choice.
- No tool here can judge whether a voice sounds natural.

Nothing was added to a lesson or to the site. The audio, the page and the key stay outside Git.

## The candidates

"Stress moved" counts words recorded twice, with the mark on a different syllable each time; half would be chance. "Letter errors" are out of 242 characters, spaces included, from a small speech recogniser that has faults of its own, so compare the rows and do not read them as real mistakes. Cost is for 114 lessons of 25 sentences (2,850 clips).

| Engine | On the page | Licence or terms | How it takes stress marks | Stress moved | Letter errors | Cost for the course |
| --- | --- | --- | --- | ---: | ---: | ---: |
| ukrainian-tts 6.0.0 (robinhad) | yes | [MIT](https://github.com/robinhad/ukrainian-tts/blob/main/LICENSE) | Acute accent (U+0301) after the vowel, or `+` before it | 10 of 10 | 6 | 0 |
| HolosTTS 0.4 (extra) | yes | [MIT](https://huggingface.co/patriotyk/HolosTTS/blob/main/LICENSE) for code and model; **no consent for the voices**, see below | Acute accent | 9 of 10 | 12 | 0 |
| Gemini `gemini-3.8-flash-tts` | yes | [Google claims no ownership](https://aistudio.google.com/docs/terms) | Accepts the accent; not documented | 16 of 20 | 14 | $1.39 in 2026, $2.77 from 2027 |
| OpenAI `gpt-realtime-2.1` | yes | [Customer owns the output](https://openai.com/policies/services-agreement/) (4.1) | Accepts the accent when told what it means | 16 of 20 | 19 | $21.85 |
| Piper `uk_UA-ukrainian_tts-medium`, pinned | no | [MIT](https://huggingface.co/rhasspy/piper-voices); training data [CC0](https://huggingface.co/rhasspy/piper-voices/blob/1162a9173d0ce503555aed757976b7a9912eae4c/uk/uk_UA/ukrainian_tts/medium/MODEL_CARD) | Acute accent; text must be in small letters | 10 of 10 | 27 | 0 |
| StyleTTS2 Ukrainian, multispeaker | no | [MIT](https://huggingface.co/patriotyk/styletts2_ukrainian_multispeaker); consent for the voices not stated | Acute accent | 8 of 10 | 10 | 0 |
| Microsoft Azure `uk-UA-PolinaNeural`, `uk-UA-OstapNeural` | not recorded | [Paid tier only](https://www.microsoft.com/licensing/terms/productoffering/MicrosoftAzure/MCA), see below | No Ukrainian sound set is documented | not tested | not tested | about $1 |

Cloud costs come from the tokens these 12 sentences used, at the [OpenAI](https://developers.openai.com/api/docs/models/gpt-realtime-2.1.md) and [Gemini](https://aistudio.google.com/docs/pricing) prices on the day. Later sentences are longer, so expect more. The four free engines ran on an ordinary processor. The whole test used about 0.70 dollars of existing monthly credits.

**Why two free voices are not on the page.** All 12 sentences exist for both. Piper had the most letter errors. The [StyleTTS2 demo page](https://huggingface.co/spaces/patriotyk/styletts2-ukrainian) calls that model outdated and sends people to HolosTTS, by the same author; that is why we added HolosTTS.

### What to know before choosing

- **Azure.** There is no account, so there is no audio. The [voice list](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts) has two Ukrainian voices, one woman and one man, and no newer "HD" one. The [sound-set page](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-ssml-phonetic-sets) has no Ukrainian section, so there is no documented way to set stress; an accent in the text would have to be tried. The free tier gives [0.5 million characters a month](https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/), and the course needs roughly 63,000. But the terms grant use of the audio "for customers of the paid tier" only, so use the paid tier. The price page showed no figure to us; about 1 dollar comes from the 15 dollars per million characters used as an example on the [limits page](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits). Learners must be told the voice is synthetic.
- **OpenAI.** Its speech-only models [shut down on 6 January 2027](https://developers.openai.com/api/docs/guides/text-to-speech.md). That page names `gpt-realtime-2.1-mini` as the replacement, but it moved the stress in only 11 of 20 words, about chance. The larger `gpt-realtime-2.1` did better, so we used it. Both are conversation models told to read aloud. Learners must be told the voice is made by AI.
- **Gemini.** Its [speech page](https://aistudio.google.com/docs/speech-generation) says "over 130 languages", but its language table does not list Ukrainian. The terms forbid products that call the service and are aimed at under-18s. Publishing finished sound files is, in our reading, a different thing; that is not legal advice.
- **Real people behind the voices.** The [HolosTTS page](https://huggingface.co/patriotyk/HolosTTS#license) says: "I took the preset voices without the consent of their owners." For commercial use it asks people to get that consent, to copy a voice from a recording they may use, or to mix voices until nobody can be recognised. Our course is not commercial, but we should not publish a person's voice without their agreement. If this voice wins, record a reader who agrees and build the voice from that. The StyleTTS2 presets carry the names of real readers, and its page does not say whether they agreed. The ukrainian-tts recordings were published as an [open dataset](https://github.com/egorsmkv/ukrainian-tts-datasets) (Apache-2.0), and its Dmytro voice is credited to a named contributor.
- **Piper drops capital letters.** The pinned voice knows only small letters and skips capitals, so «Тато» loses its first sound. The existing word generator already sends small letters.

## Errors found

Two transcription services each wrote down every clip, and we compared the words.

| Engine | OpenAI `gpt-transcribe` | Gemini `gemini-3.8-flash` | Sentences heard differently |
| --- | ---: | ---: | --- |
| ukrainian-tts | 12 of 12 | 10 of 12 | 2, 12 |
| HolosTTS | 12 of 12 | 11 of 12 | 12 |
| Gemini | 12 of 12 | 12 of 12 | none |
| OpenAI `gpt-realtime-2.1` | 10 of 12 | 12 of 12 | 6, 7 |
| Piper | 12 of 12 | 12 of 12 | none |
| StyleTTS2 | 10 of 12 | 11 of 12 | 2, 7, 11 |

No clip was heard wrongly by both services. One clip still needs a careful listen: sentence 7 of the OpenAI voice. `gpt-transcribe` and the small speech recogniser both heard «Като» instead of «Тату»; `gemini-3.8-flash` heard it correctly.

### Stress: what we could and could not check

- We scored loudness, length and pitch on the same word in the same voice, with the mark on each of two syllables, and counted how often they moved the right way. There are 10 such words. The cloud voices change from run to run, so we recorded them twice. The samples are small, so treat a gap of one or two words as no difference.
- Other ways to mark stress did not help enough to use. Gemini with a capital vowel, which its page suggests for emphasis, moved 6 of 10. `gpt-audio-1.5` moved 6 of 10. The small OpenAI model with capital vowels moved 8 of 10 in a single run; we did not repeat that.
- We dropped two other checks because they failed on clips we had stressed wrongly on purpose. A model trained on the sound of single words found only 16 of 32. A listening model (`gemini-3.8-flash`) was right on 27 of 48 test words and tended to repeat the dictionary stress.
- So no tool confirmed the stress of each word in the clips. Naturalness, the tune of questions, and accent were not judged either. These need a person.

## The sentences

The words and phrases come from units 1 to 3 of the A1 outline of 22 December. Sentences 1 to 8 use a woman's voice; the dialogue alternates man and woman.

| No. | Sentence | Lesson | Type |
| ---: | --- | ---: | --- |
| 1 | Моя́ рі́дна мо́ва — англі́йська. | 12 | statement |
| 2 | Я живу́ в Ки́єві. | 5 | statement |
| 3 | Це його́ син, а це її́ до́нька. | 19 | statement |
| 4 | Та́то чита́є, а ді́ти слу́хають. | 24 | statement |
| 5 | Мені́ два́дцять п’ять ро́ків. | 21 | statement |
| 6 | Чи це зо́шит? | 15 | question |
| 7 | Та́ту, ти де? | 25 | question |
| 8 | Оле́но, приві́т! | 25 | exclamation |
| 9 | — Приві́т! Як тебе́ зва́ти? | 3 | dialogue, man |
| 10 | — Мене́ зва́ти Марі́я. Зві́дки ти? | 4, 11 | dialogue, woman |
| 11 | — Я з Кана́ди. У те́бе є брат? | 11, 20 | dialogue, man |
| 12 | — Так, є. Його́ зва́ти Андрі́й. | 20, 10 | dialogue, woman |

Every form is in VESUM. Stress is from ULIF, with these notes:

- Words of one syllable carry no mark.
- «його́» and «її́» come from the project's checked stress overrides, not from ULIF directly.
- «ро́ків» has two correct stresses in ULIF (ро́ків, рокі́в). We used the first.
- «тебе́» changes to «те́бе» after a preposition. ULIF shows this in «до те́бе»; we applied it to «у те́бе».

## The page

One HTML file with all the audio inside, well under the 8 MB limit. Loudness is matched across the voices. The letters were assigned at random, and no engine name appears on the page or in its source.

It was checked in Chromium with an iPhone 13 screen (390 pixels wide): all 48 clips played to the end, with no error, no network request and no sideways scrolling. It was not tried on a real phone or in Safari.
