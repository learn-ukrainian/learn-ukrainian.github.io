"""Computer-made recordings of the whole lines of lesson 2: make_lines.py <folder for the MP3 files>.

HolosTTS (MIT) with voices from Morkon/holos-voices-uk-cc0 (CC0). Needs holos-tts-onnx 0.4, ipa-uk (GitHub, 3faf05e),
onnxruntime 1.32, numpy and ffmpeg; none of them is a dependency of this project.

HolosTTS reads a question like a statement. So a question gets the melody measured in questions by Anna Ohoiko («Ти
розумієш мене?», «Тобі подобається?», «Вам потрібен одяг?»: 5 to 9 semitones up on the stressed vowel of the word that
is asked about, then down). In LINES that word stands in *stars*, and ' follows a stressed vowel.
"""

import subprocess
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from holos_onnx import HolosTTS
from holos_onnx.inference import _Encoded
from huggingface_hub import hf_hub_download
from ipa_uk import ipa

RATE = 24_000
VOWELS = "aɐeɛiɪɔouʊ"
UP, DOWN, WIDTH = 7.0, -4.0, 1.2  # semitones; the tune of a statement is widened a little
CARRIER = "tɐk. "  # said first and cut off: the voice swallows a consonant that begins a recording
VOICES = {
    "Olena": "Жіноче сопрано · молоде · ясне",
    "Nina": "Жіноче контральто · доросле · яскраве",
    "Dad": "Чоловічий тенор · старший · чистий",
    "Story": "Жіноче сопрано · зріле · дуже високе",
}
LINES = {  # file name: who speaks, speed, sentences
    "cat": ("Story", 0.85, ["Це кіт."]),
    "this-is-mum": ("Olena", 0.85, ["Це ма'ма, а це та'то."]),
    "mum-is-here": ("Olena", 0.81, ["Ма'ма тут, а та'то там."]),
    "is-this-oksana": ("Dad", 0.85, ["Це *Окса'на*?"]),
    "this-is-oksana": ("Dad", 0.81, ["Це Окса'на."]),
    "no-this-is-nina": ("Olena", 0.85, ["Ні, це не Окса'на.", "Це Ні'на."]),
    "is-this-juice": ("Nina", 0.85, ["Це *сік*?"]),
    "yes-juice": ("Olena", 0.85, ["Так, це сік."]),
    "and-the-cat": ("Nina", 0.81, ["А *кіт*?", "Кіт *там*?"]),
    "no-cat-here": ("Olena", 0.85, ["Ні, кіт тут."]),
    "a-village": ("Olena", 0.81, ["Це село'."]),
    "and-this": ("Nina", 0.81, ["А *це*?"]),
    "a-poppy": ("Olena", 0.81, ["Це мак."]),
    "olena-and-nina": ("Story", 0.85, ["Це Оле'на, а це Ні'на."]),
    "mum-is-here-story": ("Story", 0.81, ["Ма'ма тут, а та'то там."]),
    "not-juice-cat": ("Olena", 0.85, ["Це не сік.", "Це кіт!"]),
}


def load():
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    pack = np.load(hf_hub_download("Morkon/holos-voices-uk-cc0", "onnx/voices.npz", repo_type="dataset"))
    voices = {str(name): value for name, value in zip(pack["names"], pack["values"], strict=True)}
    return HolosTTS(providers=["CPUExecutionProvider"], session_options=options), voices


def phones(text, carrier):
    """The sounds, and for each *word* the place of its stressed vowel and its end."""
    sounds = ipa(text.replace("*", "").replace("'", "\u0301"))
    asked, at = [], len(carrier)
    for word, said in zip(text.split(" "), sounds.split(" "), strict=True):
        if "*" in word:
            vowel = said.index("ˈ") + 1 if "ˈ" in said else 0
            while said[vowel] not in VOWELS:
                vowel += 1
            asked.append((at + vowel, at + len(said)))
        at += len(said) + 1
    return carrier + sounds, asked


def encode(tts, sounds, voice, speed, asked):
    tokens = np.ascontiguousarray(tts.tokenizer.encode_with_boundaries(sounds)[None, :])
    voice = tts._voice_array(voice)
    acoustic, prosodic, lengths = tts.encoder_session.run(
        ["acoustic_tokens", "prosodic_tokens", "durations"],
        {"tokens": tokens, "voice": voice, "speed": np.asarray([speed], np.float32)},
    )
    lengths = np.asarray(lengths, np.int64).copy()
    for vowel, end in asked:  # room for the voice to rise, most of all in a word of one syllable
        lengths[0, vowel + 1] = round(lengths[0, vowel + 1] * (1.15 if has_vowel(sounds, vowel, end) else 1.6))
    frames = tts._build_frame_to_token(lengths)
    f0, energy = tts.prosody_session.run(
        ["f0", "energy"],
        {"prosodic_tokens": np.asarray(prosodic, np.float32), "frame_to_token": frames, "voice": voice},
    )
    return _Encoded(
        voice,
        np.asarray(acoustic, np.float32),
        frames,
        np.asarray(f0, np.float32),
        np.asarray(energy, np.float32),
        lengths[0],
    )


def has_vowel(sounds, vowel, end):
    return any(sound in VOWELS for sound in sounds[vowel + 1 : end])


def melody(f0, token, sounds, asked, first):
    voiced = f0 > 30
    tone = 12 * np.log2(np.where(voiced, f0, 1))
    middle = np.median(tone[voiced & (token >= first)])
    lower = (tone - middle) * WIDTH
    # a voice that sinks more than 5 semitones creaks and loses the last vowel
    tone = np.where(voiced, middle + np.maximum(lower, -5 - 1.5 * np.log1p(np.maximum(0, -lower - 5))), tone)
    start = first
    for vowel, end in asked:
        rise = np.flatnonzero(token == vowel)
        before = np.flatnonzero((token >= start) & (token < vowel))
        after = np.flatnonzero((token > vowel) & (token < end))
        tail = has_vowel(sounds, vowel, end)
        voiced[rise] = True
        step = np.minimum(1, np.arange(1, len(rise) + 1) / (len(rise) * (0.75 if tail else 0.7)))
        curve = np.full(len(f0), np.nan)
        curve[before] = 1 - 1.5 * np.arange(len(before)) / max(1, len(before))
        curve[rise] = -0.5 + (UP + 0.5) * np.sin(step * np.pi / 2) ** 1.5
        fall = np.exp(-3.2 * np.arange(1, len(after) + 1) / max(1, len(after) * 0.6))
        curve[after] = DOWN + (UP - DOWN) * fall if tail else UP
        tone = np.where(voiced & ~np.isnan(curve), middle + np.nan_to_num(curve), tone)
        start = end + 1
    if asked:
        places = np.flatnonzero(voiced)
        for run in np.split(places, np.flatnonzero(np.diff(places) > 1) + 1):
            if len(run) > 5:
                tone[run] = np.convolve(np.pad(tone[run], 2, "edge"), np.ones(5) / 5, "valid")
    return np.where(voiced, 2 ** (tone / 12), f0).clip(0, 480).astype(np.float32)


def sentence(tts, text, voice, speed):
    carrier = "" if text[0] in "АМ" else CARRIER  # only the first consonant of Це, Ні, Кіт and Так needs it
    sounds, asked = phones(text, carrier)
    first = len(carrier)
    encoded = encode(tts, sounds, voice, speed, asked)
    token = np.repeat(encoded.frame_to_token.ravel(), 2)[: encoded.f0.size] - 1
    f0 = melody(encoded.f0.ravel().copy(), token, sounds, asked, first)
    object.__setattr__(encoded, "f0", np.ascontiguousarray(f0.reshape(encoded.f0.shape)))
    sound = tts._decode_exact(encoded)
    if carrier:  # cut in the quiet between the carrier and the sentence
        begin = int(np.flatnonzero(encoded.frame_to_token.ravel() - 1 >= first)[0]) * tts.samples_per_frame
        low = max(0, begin - 4800)
        level = np.array([np.sqrt((sound[i : i + 240] ** 2).mean()) for i in range(low, begin + 1200, 120)])
        quiet = np.flatnonzero(level < max(2 * level.min(), 0.004 * np.abs(sound).max()))
        sound = sound[low + 120 * int(quiet[-1]) :]
    loud = np.flatnonzero(np.abs(sound) > 0.012 * np.abs(sound).max())
    sound = sound[max(0, loud[0] - 600) : loud[-1] + 1200].copy()
    sound[:200] *= np.linspace(0, 1, 200)
    sound[-900:] *= np.linspace(1, 0, 900)
    return sound


def main(folder):
    tts, voices = load()
    folder.mkdir(parents=True, exist_ok=True)
    for name, (who, speed, sentences) in LINES.items():
        said = [np.zeros(int(0.04 * RATE), np.float32)]
        for number, text in enumerate(sentences):
            said += [np.zeros(int(0.38 * RATE), np.float32)] * bool(number)
            said.append(sentence(tts, text, voices[VOICES[who]], speed))
        sound = np.concatenate(said)
        frames = sound[: len(sound) // 240 * 240].reshape(-1, 240)
        power = (frames**2).mean(axis=1)
        speech = power[power > power.max() / 1000].mean()
        sound *= 10 ** (-18.5 / 20) / np.sqrt(speech)  # as loud as the other recordings of the lesson
        sound *= min(1, 0.97 / np.abs(sound).max())
        command = ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-"]
        command += ["-ar", "44100", "-b:a", "64k", "-map_metadata", "-1", str(folder / f"{name}.mp3")]
        subprocess.run(command, input=sound.astype(np.float32).tobytes(), check=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
