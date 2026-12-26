# Computer-made Ukrainian voice for lessons

*State: 25 December 2026.* How this project makes a Ukrainian word or sentence recording when no human recording exists. **Measured** means observed on generated audio; **not verified**, **estimate**, and **guess** mark unconfirmed values.

> **Listening gate:** No Ukrainian speaker has yet approved the livelier settings in section 3. Keep plain reading or have a fluent Ukrainian speaker listen before publishing.

## 1. When it may be used

Human recordings come first. Computer-made audio is allowed only when all four conditions hold:

1. Neither **Anna Ohoiko** nor **Wikimedia Commons** has a good recording for that word or sentence.
2. The page marks the recording as **computer-made** and shows the credit line in section 6.
3. Every stress mark matches **ULIF** and the course word list ([A1 course guide](../../plans/a1-course/README.md)).
4. Every file passes the course sound check in **`scripts/a1_course`** ([A1 course guide](../../plans/a1-course/README.md)). *Note:* `scripts/a1_course/sound.py` currently accepts only Anna Ohoiko and Wikimedia Commons URLs for built lessons, so lesson publication also needs computer-voice sources enabled there; standalone lists already work via `scripts.a1_course.vowels`.

Generate clips offline and serve static MP3s; nothing runs on the website. (For Word Atlas on-device / Piper audio, see [pronunciation-audio.md](pronunciation-audio.md).)

## 2. Software and voice

Versions, links, and licences were verified on public pages on 25 December 2026.

| Component | Version | Public page | Licence | Role |
| --- | --- | --- | --- | --- |
| `holos-tts-onnx` | `0.4` | [PyPI](https://pypi.org/project/holos-tts-onnx/0.4/) · [GitHub](https://github.com/patriotyk/HolosTTS) | MIT | ONNX inference without PyTorch (24 kHz mono float32; Python `>=3.9`) |
| HolosTTS weights | `onnx` / `onnx-int8` | [patriotyk/HolosTTS](https://huggingface.co/patriotyk/HolosTTS) | MIT | Ukrainian-only; avoids Russian drift seen in multilingual TTS models such as [Zyphra/ZONOS3-Mini](https://huggingface.co/Zyphra/ZONOS3-Mini) |
| `ipa-uk` | `0.0.1` | [github.com/patriotyk/ipa-uk](https://github.com/patriotyk/ipa-uk) | MIT | Stressed text to IPA phonemes (not on PyPI; install from GitHub) |
| `onnxruntime` | `1.32.0` | [PyPI](https://pypi.org/project/onnxruntime/1.32.0/) | MIT | CPU execution (`CPUExecutionProvider`), no GPU (`>=1.28` needed; `1.32.0` needs Python `>=3.11`; tested on 3.13) |
| Voice pack | 29 voices (256-D) | [Morkon/holos-voices-uk-cc0](https://huggingface.co/datasets/Morkon/holos-voices-uk-cc0) | CC0-1.0 | 256-float embeddings (`voices.npz`, `names.json`) from 4–9 clips (4–7 adult) per anonymous [Mozilla Common Voice](https://commonvoice.mozilla.org/uk/datasets) Ukrainian reader (Scripted Speech 27.0, `cv-corpus-27.0-2026-09-11/uk`, CC0-1.0) |

- **Never use HolosTTS's built-in presets** (`Speaker_NN`, `voices.pt`, `onnx/voices.npz`): its model card states they were taken without speaker consent.
- **Exclude the pack's 6 teenage voices** (`teens`) and never try to identify Common Voice donors.
- **Tested adult voices (measured):** `male-bass-young-even` is clear (0/32 Russianised unstressed `о`) though plain reading at `0.85` sounded very monotone; `male-bass-adult-lowest` is also smooth and clear. Skip rough voices and test every candidate (`male-baritone-adult-velvet` shifted 7/32 unstressed `о` toward `а`). Averaging several donated adult embeddings also works (under evaluation; not yet chosen).

## 3. Input, speed, and synthesis

- **Stress & apostrophe:** put combining acute `U+0301` after every stressed vowel (`Сім'я́ вдо́ма.`), use straight ASCII `'`, never `’`, then call `ipa(text)`.
- **Sentence-level stress:** stress depends on meaning (`за́мок` castle vs. `замо́к` lock; `сі́м'я` seed vs. `сім'я́` family), form, or preposition (`тебе́` vs. `до те́бе`). For lessons, use ULIF and `plans/a1-course/README.md`. On unmarked text, `ukrainian-word-stress` `2.1.0` ([PyPI](https://pypi.org/project/ukrainian-word-stress/2.1.0/), [GitHub](https://github.com/lang-uk/ukrainian-word-stress), MIT) can do a first pass (expected to cover most modern words — **not measured**). **Query it in lowercase:** capitalised starts gave wrong stresses. Verify every missing or dual-stress word against ULIF or a speaker.
- **Pauses & speed:** splice silence afterwards (`~0.1 s` inside a sentence, `0.35–0.6 s` between sentences). Measured plain speed is `0.85` (`0.82–0.88` for retries); for learners, start at `0.80–0.85` (**guess, not verified**).

```python
import json, numpy as np
from holos_onnx import HolosTTS
from ipa_uk import ipa

meta = json.load(open("names.json", encoding="utf-8"))["voices"]
label = next(v["name"] for v in meta if v["id"] == "male-bass-young-even")
pack = np.load("voices.npz", allow_pickle=False)
voice = pack["values"][list(pack["names"]).index(label)]  # float32 (256,)

tts = HolosTTS("patriotyk/HolosTTS/onnx", providers=["CPUExecutionProvider"])
audio = tts.generate(ipa("Сім'я́ вдо́ма."), voice=voice, speed=0.85)  # 24000 Hz mono float32
```

**Less monotone sentences (optional, unapproved for lessons):** synthesise whole sentences rather than fragments. Between `encoder_session`, `prosody_session`, and `decoder_session`, scaling voiced pitch (`f0 > 30 Hz`) by `f0 = exp(mean + (log(f0) - mean) * width) * 2**(shift / 12)` (`58–330 Hz`, smoothed over `~0.15 s`) and lengthening stressed vowels `~12%` (`+0.7` semitones) moved measured test passages (`width` `1.4–1.9`) closer to human readers: pitch spread `1.9` → `4.1–4.2` semitones (human `4.0–6.1`), phrase-height contrast `0.6` → `1.7–1.8` (`1.7–4.5`), loudness variation `0.7` → `1.4–1.7` dB (`0.9–3.1`). An external report noted a sing-song tone above `width` `~1.4` (**not verified**). For lessons, try `width` `1.2–1.3`, shift `±1` semitone (**guess, not verified**).

## 4. Failures and repairs

- **Wrong stress:** HolosTTS obeys `U+0301` most of the time, not always. In three measured batches, `288/317`, `182/202`, and `283/310` lines passed in some take, leaving `1–2` words per `30` lines doubtful. *Repair:* retry across speeds `0.82–0.88`, lengthen the stressed vowel, and calm the pitch curve.
- **Strained audio:** never keep a take solely because stress passed; measure roughness and pick the smoothest passing take.
- **Russian-accented sounds:** watch for hard `ґ` for `г`, `є` for `е`, soft consonants before `е`/`и`, unstressed `о` as `а`, and `і`/`и` confusion. Rare overall, but voice-dependent (`male-baritone-adult-velvet` 7/32 vs. `male-bass-young-even` 0/32). Ordinary ASR (Whisper) misses these faults.

## 5. Checks and cautions

1. **Course sound check (required):** `.venv/bin/python -m scripts.a1_course.vowels list.tsv --page doubts.html` (or `npm --prefix site run build:shell && .venv/bin/python -m scripts.a1_course.check <N> --receipts --page doubts.html`). Uses pinned Apache-2.0 CPU models ([Yehor/w2v-xls-r-uk](https://huggingface.co/Yehor/w2v-xls-r-uk) for CTC + Bark `и`/`і` formants; [mouseyy/uk_wav2vec2_with_stress_mark](https://huggingface.co/mouseyy/uk_wav2vec2_with_stress_mark) for stress).
2. **Phoneme alignment (optional during generation):** [facebook/wav2vec2-lv-60-espeak-cv-ft](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft) (Apache-2.0, 16 kHz) catches the Russian-accented sounds above.
3. **Internal stress flagger (checking only — never ship):** a small model on hidden layers plus vowel length, pitch, and loudness scored `~92%` on an unseen speaker (**measured**; flags doubts only, proves nothing). **Never ship or redistribute it:** trained partly on [speech-uk/opentts-oleksa](https://huggingface.co/datasets/speech-uk/opentts-oleksa) (card tags Apache-2.0 and cites `Yehor/opentts-uk`, but speaker consent and licence provenance are unclear).
4. **Whisper (optional coarse check):** checks intelligibility only.
5. **Human listening (required before publication):** no model hears unnatural intonation or subtle accent drift.

## 6. Runtime, licences, and credit

- **Runtime:** measured on 2 CPU cores: `23.6 s` of speech in `6.8 s` (`~17 s`/min + model load); budget a few minutes per finished minute with retries and checks (**estimate**).
- **Licences (not legal advice):** HolosTTS, `holos-tts-onnx`, `ipa-uk`, `onnxruntime`, and `ukrainian-word-stress` are **MIT** (finished audio carries no duty; include the MIT text if redistributing code or weights). `Morkon/holos-voices-uk-cc0` and Common Voice Ukrainian 27.0 are **CC0-1.0** (no legal obligation).
- **Credit line:** mark clips as computer-made on the page and show:

  > Computer-made voice: HolosTTS (MIT), voice from holos-voices-uk-cc0, made from Mozilla Common Voice Ukrainian (CC0).
