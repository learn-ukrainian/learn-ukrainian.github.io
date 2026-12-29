"""From one take of a conversation to the sound files of an A1 lesson.

    python -m scripts.a1_course.takes JOBS.json FOLDER OUT [--take NAME=2] [--listen DIR] [--check-cuts]

JOBS.json is a list of conversations: name, lesson, voices {speaker: voice}, scene, and lines with file, speaker, text and
style. A job with one line is a phrase. FOLDER holds NAME-1.wav, NAME-2.wav … and, if it was kept, recorded.jsonl.
OUT/lesson-NN/ gets conversation-NAME.mp3 and FILE.mp3 for each line.

The letter model of ``vowels`` says when each letter of the known text is spoken. A cut lies in the longest quiet between
the last letter of a line and the first letter of the next one, so a pause inside a line is never a place to cut. A take
that does not hold exactly its lines is refused: record it again. One in which a man may speak for a woman, or a woman for
a man, is used only when a person has listened and chosen it with --take. Each take is one JSON line, also in
OUT/takes.jsonl.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import re
import shutil
import sys
import tempfile
import wave
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from itertools import combinations, pairwise
from pathlib import Path
from typing import Any

from lu_machinery.common.scratch import ensure_scratch_root

from scripts.a1_course.conversation import pitch
from scripts.a1_course.sound import MADE_VOICES, measure, recording_faults
from scripts.a1_course.vowels import MODEL, QUIET, REVISION, STEP, _places, letters

AT_ONCE = 6
RATE = 24_000  # of the takes, and of the course's newest recordings
HEARING = 16_000  # what the model hears
FRAME = 0.01  # seconds
LOUDNESS = -19.0  # dB, the middle of the recordings of lessons 1 to 10 as ``sound.measure`` gives it
PEAK = 0.97
SILENT = -40.0  # dB below the loudest moment of the take
SHORTEST_PAUSE, SAFE_PAUSE = 10, 0.25  # quiet between two lines: no fewer frames, and seconds enough to be sure
LEAD, TAIL, MARGIN = 0.06, 0.20, 0.02  # seconds of the take's own quiet kept around a line; never up to the next sound

# How well a text explains the sound is the logarithm of its probability. Set on 47 drafts of 27 December 2026; the numbers
# are in plans/a1-course/README.md.
BETTER = 8.0  # the text with one word more, or one line or word less, explains the sound exp(8) times better
UNLIKE = -3.0  # for each letter: this is another text
ODD = -0.5  # for each letter: a listener should hear this line
FASTEST, SLOWEST = 0.035, 0.30  # seconds for each letter of a line
CHILDREN = {"Boy", "Girl"}  # a man who plays a boy sounds like a woman, so only a listener can tell
MEN = {"Puck", "Achird", "Umbriel"}
WOMEN = {"Achernar", "Laomedeia", "Leda", "Zephyr", "Sulafat", "Gacrux", "Aoede", "Autonoe", "Despina", *MADE_VOICES}
# Weights of the pitch and of the 20 numbers of ``colour``: above zero a man speaks, below it a woman. Found by linear
# discriminant analysis of 407 lines, 139 of them from the lessons, where Puck often reads as high as a woman.
MANLY = (
    -0.382, 0.010, -0.608, -0.023, 0.579, -0.554, 0.498, 0.012, -1.640, 0.405, 1.126,
    0.639, -1.566, 1.668, 0.079, -0.712, 0.781, 1.022, -2.338, 3.389, -0.754,
)  # fmt: skip
# A line this far on the wrong side is refused; for one that is not even this far on its own side a person must listen.
MANLY_START, WRONG_SIDE, OWN_SIDE = 6.26, -4.0, 1.0
BETWEEN_THEM = 165  # Hz, for a line too short to have a pitch: neither a man's nor a woman's, so the colour decides

LONGEST_FILE, MOST_FILES, BETWEEN = 9, 7, 2.0  # conversations in a file, files in a pack, seconds between conversations
ROWS = 10  # conversations on one picture
FONTS = ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "NotoSans-Regular.ttf", "FreeSans.ttf")  # with Ukrainian letters

Hear = Callable[[Any], tuple[Any, dict[str, int], int]]


@dataclass
class Take:
    job: dict[str, Any]
    number: int
    path: Path
    faults: list[str] = field(default_factory=list)
    unclear: list[str] = field(default_factory=list)  # who speaks: only a person can say, so the program does not choose it
    doubts: list[str] = field(default_factory=list)
    samples: Any = None
    sound: Any = None  # the same samples for the model
    answers: Any = None  # of the model: the letters over time, its signs and the sign for nothing
    pauses: list[tuple[float, float]] = field(default_factory=list)  # the quiet between two lines
    bounds: list[tuple[float, float]] = field(default_factory=list)  # first and last sound of each line
    fits: list[float] = field(default_factory=list)
    heard: list[str] = field(default_factory=list)
    pitches: list[float | None] = field(default_factory=list)
    colours: list[Any] = field(default_factory=list)
    why: str = ""
    chosen: bool = False

    @property
    def texts(self) -> list[str]:
        return [letters(line["text"]) for line in self.job["lines"]]

    @property
    def cuts(self) -> list[float]:
        return [(start + end) / 2 for start, end in self.pauses]

    @property
    def sure(self) -> list[float]:
        """For each cut, from 0 to 1: how long the quiet is, and how well the lines on both sides fit their texts. A
        phrase has no cut; its own fit stands here."""
        if not self.pauses:
            return [math.exp(fit) for fit in self.fits]
        return [
            min(1, (end - start) / SAFE_PAUSE) * math.exp(min(self.fits[i : i + 2]))
            for i, (start, end) in enumerate(self.pauses)
            if len(self.fits) > i + 1
        ]

    def report(self) -> dict[str, Any]:
        return {
            "name": self.job["name"],
            "take": self.number,
            "result": "refused" if self.faults else "unclear" if self.unclear else "ok",
            "chosen": self.chosen,
            "why": self.faults or [self.why],
            "listen": self.unclear + self.doubts,
            "cuts": [round(cut, 2) for cut in self.cuts],
            "pauses_ms": [round(1000 * (end - start)) for start, end in self.pauses],
            "sure": [round(value, 2) for value in self.sure],
            "pitch_hz": [hz and round(hz) for hz in self.pitches],
            "heard": self.heard,
        }


# ---------- Listening ----------


def model() -> Hear:
    """The letter model from the cache of this machine; it is never downloaded. Whole numbers of 8 bits make it almost
    twice as fast, and it writes the same letters."""
    import numpy
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2ForCTC

    torch.set_num_threads(1)  # each take has its own thread
    names = Path(hf_hub_download(MODEL, "vocab.json", revision=REVISION, local_files_only=True))
    signs = json.loads(names.read_text(encoding="utf-8"))
    whole = Wav2Vec2ForCTC.from_pretrained(MODEL, revision=REVISION, local_files_only=True).eval()
    small = torch.ao.quantization.quantize_dynamic(whole, {torch.nn.Linear}, dtype=torch.qint8)
    # ``decode_audio`` collects garbage at each call. Without this it looks through the whole model every time, 0.3 seconds
    # in which all other threads wait.
    gc.freeze()

    def hear(samples: Any) -> tuple[Any, dict[str, int], int]:
        padded = numpy.pad(samples, int(QUIET * HEARING))
        padded = (padded - padded.mean()) / numpy.sqrt(padded.var() + 1e-7)
        with torch.inference_mode():
            answers = small(torch.tensor(padded, dtype=torch.float32)[None]).logits[0].log_softmax(-1).numpy()
        return answers, signs, signs["[PAD]"]

    return hear


def levels(samples: Any, rate: int) -> Any:
    """The level of each 10 ms in dB."""
    import numpy

    size = int(rate * FRAME)
    frames = samples[: len(samples) // size * size].reshape(-1, size)
    return 20 * numpy.log10(numpy.sqrt((frames**2).mean(axis=1)) + 1e-9)


def longest_quiet(quiet: Any, start: float, end: float) -> tuple[float, float]:
    """The longest run of quiet frames between two moments; an empty one when there is none."""
    first, last = round(start / FRAME), round(end / FRAME)
    best, began = (first, first), None
    for i in range(first, last + 1):
        if i < last and i < len(quiet) and quiet[i]:
            began = i if began is None else began
        elif began is not None:
            best, began = max(best, (began, i), key=lambda run: run[1] - run[0]), None
    return best[0] * FRAME, best[1] * FRAME


def _fits(answers: Any, texts: list[str], signs: dict[str, int], blank: int) -> list[float]:
    """How well each text explains the sound, as ``vowels._score`` counts it, but all texts in one pass."""
    import numpy

    ends = [[signs["|" if letter == " " else letter] for letter in text] for text in texts]
    ends += [[*line, signs["|"]] for line in ends]  # the model may write a space at the end
    lines = numpy.full((len(ends), 2 * max(map(len, ends)) + 1), blank)
    for row, line in zip(lines, ends, strict=True):
        row[1 : 2 * len(line) : 2] = line
    minus = -numpy.inf
    skip = numpy.where((lines[:, 2:] != blank) & (lines[:, 2:] != lines[:, :-2]), 0.0, minus)
    state = numpy.full(lines.shape, minus)
    state[:, :2] = answers[0][lines[:, :2]]
    for moment in answers[1:]:
        new = state.copy()
        numpy.logaddexp(new[:, 1:], state[:, :-1], out=new[:, 1:])
        numpy.logaddexp(new[:, 2:], state[:, :-2] + skip, out=new[:, 2:])
        state = new + moment[lines]
    # A text ends with its last letter or the blank after it. A sound shorter than its text gets the worst number.
    fits = [
        max(float(numpy.logaddexp(row[2 * len(line) - 1], row[2 * len(line)])), -1e6)
        for row, line in zip(state, ends, strict=True)
    ]
    return [max(pair) for pair in zip(fits[: len(texts)], fits[len(texts) :], strict=True)]


def _written(answers: Any, signs: dict[str, int], blank: int) -> str:
    names, said, last = {number: letter for letter, number in signs.items()}, "", blank
    for number in answers.argmax(1):
        if number not in (last, blank):
            said += names[int(number)]
        last = number
    return letters(said.replace("|", " "))


def _without(words: list[str], start: int, end: int) -> str:
    return " ".join(words[:start] + words[end:])


def line_faults(
    answers: Any, texts: list[str], i: int, signs: dict[str, int], blank: int
) -> tuple[list[str], float, str]:
    """What is wrong with the words of line ``i``, how well its text fits (for each letter), and what the model writes."""
    text, said = texts[i], _written(answers, signs, blank)
    words = text.split()
    # Words that are not there, and letters that the model writes besides the text. It often writes two letters for one,
    # so letters in the place of others count only when there are many.
    runs = [(a, b) for a, b in combinations(range(len(words) + 1), 2) if b - a < len(words)]
    more = [
        (said[first:last].strip(), letters(text[:start] + said[first:last] + text[end:]))
        for kind, start, end, first, last in SequenceMatcher(None, text, said, autojunk=False).get_opcodes()
        if said[first:last].strip() and (kind == "insert" or (last - first) - (end - start) >= 3)
    ]
    own, *others = _fits(answers, [text, *(_without(words, *run) for run in runs), *(whole for _, whole in more)], signs, blank)
    found = []
    fit, (start, end) = max(zip(others, runs, strict=False), default=(own, (0, 0)))
    if fit - own > BETTER:
        found.append(f"line {i + 1} lacks «{' '.join(words[start:end])}»")
    for (extra, _), fit in zip(more, others[len(runs) :], strict=True):
        if fit - own > BETTER:
            # A line said twice may stand on the other side of the cut.
            like = [SequenceMatcher(None, extra, other, autojunk=False).ratio() for other in texts]
            near = max(range(len(texts)), key=lambda k: (like[k], k == i))
            twice = like[near] > 0.6
            found.append(f"line {near + 1} is there twice" if twice else f"line {i + 1} has more than its text: «{extra}»")
    if own / len(text) < UNLIKE and not found:
        found.append(f"line {i + 1} is another text")
    return found, own / len(text), said


def listen(take: Take, hear: Hear) -> None:
    """Read a take and let the model hear it."""
    from av import FFmpegError
    from faster_whisper import decode_audio

    try:
        take.samples = decode_audio(str(take.path), sampling_rate=RATE)
        take.sound = decode_audio(str(take.path), sampling_rate=HEARING)
    except (FFmpegError, IndexError):
        take.faults.append("is not a sound file")
        return
    if len(take.sound) < HEARING / 10 or not take.sound.any():
        take.faults.append("is empty")
        return
    take.answers = hear(take.sound)


def find_lines(take: Take, work: Path) -> None:
    """Find the lines in a take and say what is wrong with them."""
    samples, (answers, signs, blank) = take.sound, take.answers
    texts, count = take.texts, len(take.job["lines"])
    when = _places(answers, [signs["|" if letter == " " else letter] for letter in " ".join(texts)], blank)
    if not when:
        said = _written(answers, signs, blank)
        take.faults.append(f"too few lines: {len(samples) / HEARING:.1f} seconds for {count} lines, with only «{said}»")
        take.heard = [said]
        return
    whole, *others = _fits(answers, [" ".join(texts), *(_without(texts, i, i + 1) for i in range(count) if count > 1)], signs, blank)
    level = levels(samples, HEARING)
    quiet = level < level.max() + SILENT
    spans, place = [], 0
    for text in texts:
        spans.append((when[place], when[place + len(text) - 1]))
        place += len(text) + 1
    take.pauses = [longest_quiet(quiet, one[1], other[0]) for one, other in pairwise(spans)]
    edges = [0.0, *take.cuts, len(quiet) * FRAME]
    for i, (text, (start, end)) in enumerate(zip(texts, pairwise(edges), strict=True)):
        part = answers[round((start + QUIET) / STEP) if i else 0 : round((end + QUIET) / STEP) if i < count - 1 else None]
        found, fit, said = line_faults(part, texts, i, signs, blank)
        if count > 1 and others[i] - whole > BETTER and SequenceMatcher(None, said, text, autojunk=False).ratio() < 0.5:
            found = [f"line {i + 1} «{text}» is missing"]
        take.fits.append(fit)
        take.heard.append(said)
        loud = [k for k in range(round(start / FRAME), min(round(end / FRAME), len(quiet))) if not quiet[k]]
        take.bounds.append((loud[0] * FRAME, (loud[-1] + 1) * FRAME) if loud else (start, start))
        pace = (take.bounds[-1][1] - take.bounds[-1][0]) / len(text)
        if not found and not FASTEST <= pace <= SLOWEST:
            found.append(f"line {i + 1} is much too {'short' if pace < FASTEST else 'long'}: {pace * len(text):.1f} seconds")
        take.faults += found
        if fit < ODD and not found:
            take.doubts.append(f"line {i + 1}: the model hears «{said}»")
    for i, (start, end) in enumerate(take.pauses, 1):
        if round((end - start) / FRAME) < SHORTEST_PAUSE:
            take.faults.append(f"no real quiet between lines {i} and {i + 1}: {1000 * (end - start):.0f} ms")
    for i, (start, end) in enumerate(take.bounds):
        if end - start >= FRAME * 5:
            part = samples[round(start * HEARING) : round(end * HEARING)]
            take.pitches.append(_pitch(part, work / f"{take.path.stem}-{i}.wav"))
            take.colours.append(colour(part))
        else:
            take.pitches.append(None)
            take.colours.append(None)
            take.faults.append(f"line {i + 1} has no sound")
    check_voices(take)


# ---------- Voices ----------


def _pitch(samples: Any, path: Path) -> float | None:
    """The middle pitch, by way of a file, because ``pitch`` reads one."""
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(HEARING)
        file.writeframes((samples.clip(-1, 1) * 32767).astype("<i2").tobytes())
    return pitch(path)


def colour(samples: Any) -> Any:
    """The colour of a voice: the middle of the 20 first cepstral numbers of its loud moments, on the mel scale."""
    import numpy
    from scipy.fft import dct

    samples = numpy.pad(samples, (0, max(0, 400 - len(samples))))
    windows = numpy.lib.stride_tricks.sliding_window_view(samples, 400)[::160] * numpy.hamming(400)
    power = (windows**2).mean(axis=1)
    spectrum = numpy.abs(numpy.fft.rfft(windows[power > power.max() * 10**-2.5], 512)) ** 2
    mels = numpy.linspace(2595 * math.log10(1 + 80 / 700), 2595 * math.log10(1 + 7600 / 700), 42)
    edges, hertz = 700 * (10 ** (mels / 2595) - 1), numpy.arange(257) * HEARING / 512
    low, mid, high = edges[:-2, None], edges[1:-1, None], edges[2:, None]
    bank = numpy.minimum((hertz - low) / (mid - low), (high - hertz) / (high - mid)).clip(0)
    return dct(numpy.log(spectrum @ bank.T + 1e-10), norm="ortho", axis=1)[:, 1:21].mean(axis=0)


def manly(hertz: float, colour: Any) -> float:
    return MANLY_START + float(sum(w * x for w, x in zip(MANLY, (12 * math.log2(hertz / 100), *colour), strict=True)))


def check_voices(take: Take) -> None:
    """A line of the man that the woman says, or the reverse. It needs no other take. A high voice of a man is close to a
    woman's, so between a clear yes and a clear no a person decides."""
    voices = [take.job["voices"].get(line["speaker"], "") for line in take.job["lines"]]
    if new := {*voices} - MEN - WOMEN:
        take.unclear.append(f"no line was checked for its speaker: write {', '.join(sorted(new))} under MEN or WOMEN")
        return
    if not {*voices} & MEN or not {*voices} & WOMEN:
        return
    for i, (line, voice, hertz, tone) in enumerate(
        zip(take.job["lines"], voices, take.pitches, take.colours, strict=True), 1
    ):
        if tone is None:  # a line without a sound is a fault already
            continue
        who, other = f"line {i} of {line['speaker']} ({voice})", "woman" if voice in MEN else "man"
        hertz = hertz or BETWEEN_THEM
        side = manly(hertz, tone) if voice in MEN else -manly(hertz, tone)
        if side >= OWN_SIDE:
            continue
        if line["speaker"] in CHILDREN:
            take.doubts.append(f"{who} may be a {other}")
        elif side < WRONG_SIDE:
            take.faults.append(f"{who} sounds like a {other}")
        else:
            take.unclear.append(f"{who} may be a {other}")


# ---------- Choosing ----------


def choose(takes: list[Take], by_hand: int | None) -> None:
    """Mark the take to use, and say why. A refused take is never used, an unclear one only by hand."""
    good = [take for take in takes if not take.faults]
    if by_hand is not None:
        good = [take for take in good if take.number == by_hand]
    else:
        good = [take for take in good if not take.unclear]
    if not good:
        for take in takes:
            take.why = f"take {by_hand}, chosen by hand, is refused"
            if by_hand is None:
                take.why = f"listen to it; --take {take.job['name']}={take.number} uses it, else record it again"
        return

    def rank(take: Take) -> tuple[int, float, float]:
        return -len(take.doubts), round(min(take.sure), 2), min(take.fits)

    best = max(good, key=rank)
    best.chosen = True
    for take in takes:
        if by_hand is not None:
            take.why = "chosen by hand" if take is best else f"take {by_hand} was chosen by hand"
        elif len(takes) == 1:
            take.why = "the only take"
        elif len(good) == 1:
            take.why = "every other take is refused or unclear"
        else:
            told = [
                f"take {other.number}: {len(other.doubts)} doubts, least sure cut {min(other.sure):.2f}, "
                f"least fit {min(other.fits):.2f}"
                for other in sorted(good, key=rank, reverse=True)
            ]
            take.why = f"take {best.number} is better; " + "; ".join(told)


# ---------- Files ----------


def _part(samples: Any, start: float, end: float) -> Any:
    return samples[max(round(start * RATE), 0) : round(end * RATE)]


def pieces(take: Take) -> tuple[Any, list[Any]]:
    """The whole take and its lines, each one unbroken piece of the take with one gain for all. The quiet of a pause
    may stand both after one line and before the next."""
    import numpy

    level = levels(take.samples, RATE)
    speech = level[level > level.max() - 30]
    gain = 10 ** ((LOUDNESS - 10 * numpy.log10((10 ** (speech / 10)).mean())) / 20)
    samples = take.samples * min(gain, PEAK / numpy.abs(take.samples).max())
    ends = [start for start, _ in take.pauses], [end for _, end in take.pauses]
    firsts = [take.bounds[0][0] - LEAD, *(max(end - LEAD, start + MARGIN) for start, end in take.pauses)]
    lasts = [
        *(min(start + TAIL, end - MARGIN) for start, end in zip(*ends, strict=True)),
        take.bounds[-1][1] + TAIL,
    ]
    lines = [_part(samples, first, last) for first, last in zip(firsts, lasts, strict=True)]
    return _part(samples, firsts[0], lasts[-1]), lines


def encode(samples: Any, path: Path) -> None:
    import av

    with av.open(str(path), "w", format="mp3") as file:
        stream = file.add_stream("libmp3lame", rate=RATE, layout="mono")
        stream.bit_rate = 96_000
        frame = av.AudioFrame.from_ndarray(samples.astype("<f4")[None], format="fltp", layout="mono")
        frame.sample_rate = RATE
        for part in (frame, None):
            file.mux(stream.encode(part))


def write(take: Take, out: Path, work: Path) -> None:
    """Write the files of a take, all or none: a file that the course check would call cut refuses the take."""
    whole, lines = pieces(take)
    files = {f"{line['file']}.mp3": part for line, part in zip(take.job["lines"], lines, strict=True)}
    if len(lines) > 1:
        files[f"conversation-{take.job['name']}.mp3"] = whole
    home = out / f"lesson-{int(take.job['lesson']):02d}"
    new = work / take.path.stem
    new.mkdir()
    for name, samples in files.items():
        encode(samples, new / name)
        digest = hashlib.sha256((new / name).read_bytes()).hexdigest()
        for fault in recording_faults(measure(new / name) | {"sha256": digest}, LOUDNESS):
            (take.doubts if " dB beside " in fault else take.faults).append(f"{name} {fault}")
    if take.faults:
        take.chosen = False
        return
    home.mkdir(parents=True, exist_ok=True)
    for name in files:
        shutil.move(new / name, home / name)


def packs(takes: list[Take], folder: Path) -> None:
    """Files for a listener: several conversations in each, and what they should hold."""
    import numpy

    groups: list[list[Take]] = []
    for take in sorted(takes, key=lambda take: int(take.job["lesson"])):
        if not groups or len(groups[-1]) == LONGEST_FILE or groups[-1][0].job["lesson"] != take.job["lesson"]:
            groups.append([])
        groups[-1].append(take)
    seen: Counter[str] = Counter()
    for first in range(0, len(groups), MOST_FILES):
        home = folder / f"pack-{first // MOST_FILES + 1}"
        home.mkdir(parents=True, exist_ok=True)
        text = [
            "# What the files hold",
            "",
            f"Between two conversations of a file there are {BETWEEN:.0f} seconds of quiet. The direction says what the person "
            "does or feels; it is not spoken. The program that cut the takes cannot tell two women apart: say so when a line "
            "is in the voice of the other person.",
            "",
        ]
        for group in groups[first : first + MOST_FILES]:
            lesson = f"{int(group[0].job['lesson']):02d}"
            seen[lesson] += 1
            name = f"l{lesson}-{seen[lesson]}.mp3"
            text += [f"## {name}", ""]
            sound = []
            for k, take in enumerate(group, 1):
                sound += [numpy.zeros(round(BETWEEN * RATE) if k > 1 else 0), pieces(take)[0]]
                scene = take.job.get("scene", "").split(" Standard Ukrainian.")[0]
                text += [f"### Conversation {k} of {name}: {take.job['name']}", "", f"Scene: {scene}", ""]
                if doubts := take.unclear + take.doubts:
                    text += [f"Listen closely: {'; '.join(doubts)}.", ""]
                for i, line in enumerate(take.job["lines"], 1):
                    text.append(f"{i}. {line['speaker']}: {line['text']} ({line.get('style', '')})")
                text.append("")
            encode(numpy.concatenate(sound), home / name)
        (home / "lines.md").write_text("\n".join(text), encoding="utf-8")


def draw(takes: list[Take], folder: Path) -> list[Path]:
    """The loudness of each conversation over time, with its cuts and texts, some on each picture."""
    from PIL import Image, ImageDraw, ImageFont

    def letter_form(size: int) -> Any:
        for name in FONTS:
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        raise SystemExit(f"no picture of the cuts: this machine has none of the fonts {', '.join(FONTS)}")

    font, small = letter_form(17), letter_form(14)
    wide, high, left, tall = 1800, 200, 20, 90
    files = []
    for page in range(0, len(takes), ROWS):
        rows = takes[page : page + ROWS]
        image = Image.new("RGB", (wide, high * len(rows)), "white")
        pen = ImageDraw.Draw(image)
        for row, take in enumerate(rows):
            top = row * high + 30
            wrong = take.faults or take.unclear
            state = f"{take.report()['result']}: {'; '.join(wrong)}" if wrong else f"ok, least sure cut {min(take.sure):.2f}"
            pen.text((left, top - 26), f"{take.job['name']}, take {take.number}: {state}"[:190], "#b00020" if wrong else "black", font)
            if take.samples is None or not len(take.samples):
                continue
            level = levels(take.samples, RATE)
            level = (level - level.max()).clip(-60, 0)
            scale = (wide - 2 * left) / len(level)
            for i, value in enumerate(level):
                x = left + i * scale
                pen.rectangle((x, top + tall * -value / 60, x + max(scale - 0.2, 0), top + tall), "#5b7fa6")
            for cut in take.cuts:
                x = left + cut / FRAME * scale
                pen.line((x, top - 4, x, top + tall + 62), "#d62828", 2)
            for i, (start, _) in enumerate(take.bounds):
                line, x = take.job["lines"][i], left + start / FRAME * scale
                pen.text((x, top + tall + 4 + 20 * (i % 3)), f"{line['speaker']}: {line['text']}", "black", small)
        files.append(folder / f"cuts-{page // ROWS + 1}.png")
        image.save(files[-1])
    return files


# ---------- The run ----------


def read_jobs(path: Path) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    names = Counter(job["name"] for job in jobs)
    names.update(f"lesson {int(job['lesson'])}, {line['file']}" for job in jobs for line in job["lines"])
    twice = [name for name, count in names.items() if count > 1]
    unsafe = [name for job in jobs for name in (job["name"], *(line["file"] for line in job["lines"])) if not re.fullmatch(r"[\w-]+", name)]
    empty = [job["name"] for job in jobs if not job["lines"] or not all(letters(line["text"]) for line in job["lines"])]
    for what, found in (("stands twice", twice), ("is no file name", unsafe), ("has a line without a text", empty)):
        if found:
            raise SystemExit(f"{path.name}: {', '.join(found)} {what}")
    return jobs


def find_takes(job: dict[str, Any], folder: Path, recorded: dict[str, dict[str, Any]]) -> list[Take]:
    """The takes of a conversation. One that was recorded with another text or voice than the job has is refused."""
    found = []
    for path in folder.glob(f"{job['name']}-*.wav"):
        number = path.stem.removeprefix(f"{job['name']}-")
        if not number.isdecimal():
            continue
        take = Take(job, int(number), path)
        if receipt := recorded.get(path.name):
            wanted, had = ([(line["speaker"], line["text"]) for line in source["lines"]] for source in (job, receipt))
            if wanted != had:
                take.faults.append("was recorded with other lines than the job has now")
            if (voices := receipt.get("voices", job["voices"])) != job["voices"]:
                take.faults.append(f"was recorded with the voices {', '.join(voices.values())}, not {', '.join(job['voices'].values())}")
        found.append(take)
    return sorted(found, key=lambda take: take.number)


def run(jobs: list[dict[str, Any]], folder: Path, out: Path, hear: Hear, by_hand: dict[str, int]) -> list[Take]:
    receipt = folder / "recorded.jsonl"
    lines = receipt.read_text(encoding="utf-8").splitlines() if receipt.is_file() else []
    recorded = {row["file"]: row for row in map(json.loads, filter(None, lines))}
    takes = [take for job in jobs for take in find_takes(job, folder, recorded)]
    out.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory(prefix="takes-", dir=ensure_scratch_root()) as made,
        ThreadPoolExecutor(AT_ONCE) as pool,
    ):
        work = Path(made)
        # First only the model: between its steps it would wait for the Python of the other work.
        list(pool.map(lambda take: listen(take, hear), [take for take in takes if not take.faults]))
        list(pool.map(lambda take: find_lines(take, work), [take for take in takes if take.answers]))
        groups = [[take for take in takes if take.job is job] for job in jobs]

        def finish(group: list[Take]) -> None:
            choose(group, by_hand.get(group[0].job["name"]) if group else None)
            while best := next((take for take in group if take.chosen), None):
                write(best, out, work)
                if not best.faults:
                    return
                choose(group, by_hand.get(best.job["name"]))

        list(pool.map(finish, filter(None, groups)))
    return takes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m scripts.a1_course.takes", description="Cut takes of whole conversations into the files of a lesson.")
    parser.add_argument("jobs", type=Path, help="the conversations: name, lesson, voices, scene, lines")
    parser.add_argument("folder", type=Path, help="the takes, NAME-1.wav, NAME-2.wav …")
    parser.add_argument("out", type=Path, help="where lesson-NN/ and takes.jsonl go")
    parser.add_argument("--take", action="append", default=[], metavar="NAME=2", help="use this take of a conversation")
    parser.add_argument("--listen", type=Path, metavar="DIR", help="also write packs for a listener")
    parser.add_argument("--check-cuts", action="store_true", help="also draw OUT/cuts-1.png …, all cuts for one look")
    args = parser.parse_args(argv)
    jobs = read_jobs(args.jobs)
    if args.listen and any(args.listen.glob("pack-*")):
        parser.error("--listen: this folder has packs already; name a new one")
    by_hand = {}
    for choice in args.take:
        name, _, number = choice.rpartition("=")
        if name not in {job["name"] for job in jobs} or not number.isdecimal():
            parser.error(f"--take {choice}: write the name of a conversation, = and the number of a take")
        if not (args.folder / f"{name}-{number}.wav").is_file():
            parser.error(f"--take {choice}: there is no such take")
        by_hand[name] = int(number)
    takes = run(jobs, args.folder, args.out, model(), by_hand)
    rows = [take.report() for take in takes]
    there = {take.job["name"] for take in takes}
    rows += [{"name": job["name"], "result": "refused", "why": ["there is no take"]} for job in jobs if job["name"] not in there]
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    (args.out / "takes.jsonl").write_text(text, encoding="utf-8")
    print(text, end="")
    used = [take for take in takes if take.chosen]
    if args.listen and used:
        packs(used, args.listen)
    if args.check_cuts:
        # One take of each conversation: the one in use, else the last one.
        shown = {take.job["name"]: take for take in sorted(takes, key=lambda take: take.chosen) if len(take.job["lines"]) > 1}
        draw([shown[job["name"]] for job in jobs if job["name"] in shown], args.out)
    again = [job["name"] for job in jobs if job["name"] not in {take.job["name"] for take in used}]
    print(f"{len(used)} of {len(jobs)} are ready" + (f"; listen or record again: {', '.join(again)}" if again else ""), file=sys.stderr)
    for name in again:
        job = next(job for job in jobs if job["name"] == name)
        home = args.out / f"lesson-{int(job['lesson']):02d}"
        if old := [line["file"] for line in job["lines"] if (home / f"{line['file']}.mp3").is_file()]:
            print(f"{name}: older files still stand in {home.name}: {', '.join(old)}", file=sys.stderr)
    return 1 if again else 0


if __name__ == "__main__":
    sys.exit(main())
