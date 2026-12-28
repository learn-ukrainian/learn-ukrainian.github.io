"""What a recording really says, sound by sound.

A speech recogniser writes the likely word, so “дим” passes even when its vowel is nearly “і”. Here a model that knows
letters and no words compares the recording with the word and with every spelling that is one sound away from it. For
“и” and “і” the vowel is also measured, and judged against the “і” of the same speaker.

The facts go into the receipt of the lesson. The rules (``judge``, ``judge_pair``) run on them in CI, without a model.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import math
import re
import statistics
import sys
from collections.abc import Iterable, Iterator
from html import escape
from pathlib import Path
from typing import Any

from scripts.a1_course import measured

ACUTE = "\u0301"
VOWELS = "аеиіоуяюєї"
RATE = 16_000
# Letters only, without a language model; Apache 2.0, trained on Common Voice. It runs without a graphics card.
MODEL, REVISION = "Yehor/w2v-xls-r-uk", "e3ced4def0d70be3aab0f2db598a59961fe9ab3b"
# The same kind of model, which also writes “+” before the stressed vowel; Apache 2.0.
STRESS_MODEL, STRESS_REVISION = "mouseyy/uk_wav2vec2_with_stress_mark", "f3cb18b03acfeb9f8311961cd9f4af329d996158"
QUIET = 0.2  # seconds of silence put around the recording
STEP = 0.02  # seconds from one answer of the model to the next

# What a learner must not hear for a letter. “і” for “и” is also what a soft consonant before “и” sounds like.
NEAR = {"и": "іе", "і": "и", "е": "иє", "о": "а", "а": "о", "г": "ґх", "ґ": "г"}
VOICELESS = "кпстфхцчшщ"
VOICED = {a: b for pair in ("бп", "дт", "зс", "жш") for a, b in (tuple(pair), tuple(pair[::-1]))}  # “гриб”, “грип”
WEAK = {"и": "е", "е": "и"}  # these two come close to each other in every unstressed syllable; that is correct
SOFT = "дтзсцлн"  # a “ь” makes another sound of these: “рис”, “рись”

# The limits were set on recordings with known words; the numbers are in `plans/a1-course/README.md`.
WRONG, UNSURE = 4.0, 0.0  # another spelling explains the recording exp(4) times better
OTHER_WORD, ODD = 3.0, 0.7  # the same for quite another word, for each letter
OTHER_STRESS = 2.0  # the same for the word with its stress on another vowel; never sure enough to stop a lesson
SAME, CLOSE = 0.6, 1.0  # Bark: “и” within the speaker's own “і”, and so near that a learner may take it for “і”
# The middle of the stressed “і” of the people whose recordings the course uses: 28, 44, 8, 4, 8 and 4 words. Then the
# three Google voices measured in lessons 10 to 14: 24, 18 and 16 words. Gacrux and Sulafat: 13 and 6 stressed і
# in individual lines recorded on 28 December 2026.
Centre = tuple[float, float]
VOICES = {
    "halia": (3.02, 15.02),
    "anna": (3.36, 14.64),
    "zhenia": (2.64, 13.26),
    "tohaomg": (2.78, 13.50),
    "Bicolino34": (3.06, 14.48),
    "UnconcernedCape": (3.04, 14.08),
    "computer-Leda": (2.96, 15.78),
    "computer-Zephyr": (3.51, 15.83),
    "computer-Puck": (2.92, 15.08),
    "computer-Gacrux": (3.21, 15.26),
    "computer-Sulafat": (3.60, 15.49),
}
# Keep the older readings too. The new takes (49 and 13 stressed і) place Puck more than a Bark from his old і.
CONVERSATION_VOICES = {"computer-Leda": (3.29, 15.43), "computer-Puck": (3.03, 14.03)}
FAST, REST = 40, 150  # ms: the last sound ends as fast as a cut one; the quiet room after it that shows it is whole
ENOUGH = 3  # words with a stressed “і” that tell how another speaker says it
# Recordings that are right although the stress model hears another stress: SHA-256 of the file, the word as printed, the
# word as heard. A new cut of the same recording is another file and needs its own line. The proof of each stands in the
# table “Recordings the stress model mishears” of `plans/a1-course/README.md`.
MISHEARD = {
    "e4aff973c3c9b695f5e205d26fc39c6c655629a6d9404c4ca8e7f6e00ab1ae3b": ("дя́кую", "дяку́ю"),
    "937cf731e43d1587e8d2047869899110c61f32b431ed65752f5d406ddbeb05a1": ("дя́кую", "дяку́ю"),
    "6ade1bd0acae85e2a7a570b0f43b453f08734b040168ed5ab1333100be210a08": ("дя́кую", "дяку́ю"),
    "976c5e41883ccbdc7a26651d1cd3092a9a844ae7dad4b1242a4fa66c0bef6808": ("дя́кую", "дяку́ю"),
    "f59b168a8ac55707cfb3441431ed21797796cf3e5dc5f80259ca1e00d6902636": ("дя́кую", "дяку́ю"),
    "98687dea7b15dca4a0988d239e1850f043f472f092d0d1659792ef32919ee671": ("дя́кую", "дяку́ю"),
    "35bac9190e2ff6545ea93cb3c10fa470a0dfeafe8130c0829dd35be831fffbfe": ("яка́", "я́ка"),
    "64804dc0b0b07944e9df2130711a57d599a6da36c74d5fcb5f76334191fc66c5": ("яка́", "я́ка"),
    "233c983cfd6bf0868f720c9bd65ee643ca81a6403d78b775930ade1636e485a0": ("зо́шит", "зоши́т"),
    "59130733e7f655f98fb1c76aebf22e9e51e20e0d5ac28af757f795a4d1fa44c0": ("зо́шит", "зоши́т"),
    "fd971241a8c9caa6324cb28d1282520c511e682cde85a845c4c0d2bdb32feada": ("сім'я́", "сі́м'я"),
    "1efc67153af0b86ad5ddd07d762f8225faa10135c211a55274e526f7349488e2": ("те́бе", "тебе́"),
    "c39df689610168c1b69ad2ff07edb8c412130043968a9a2900f3a0dbaff537f8": ("те́бе", "тебе́"),
    "36277912a27c63db4741df1ad6cc961e6ecccae8cdc7a8dc8c2d2f3fc7bf35f7": ("те́бе", "тебе́"),
    "dc3719180aa5036df2469d97a9b6aafebf7d16f4fe668306b71c85b5e22c1341": ("те́бе", "тебе́"),
    "9f1ac95ae43996c828a59cbc640f3a4511d0ffe908b6b4267e9f3c9f18511a0a": ("те́бе", "тебе́"),
    "9f8651131494c4a55c4767819f4427d9986e936e058983fb74d1d0bdf75f415f": ("те́бе", "тебе́"),
    "8588a8a95428b5d6acb3e54c127cacde104d545b862dedb37e22028bed03b6a5": ("те́бе", "тебе́"),
    "b3122774768065c1e87886617be8c41cca60a08deca286fabfcd24579139cbf4": ("те́бе", "тебе́"),
    "e15baeebe63e1ae869c8d4dc6d19e37251bb0a72ec3665c3d9769c34a7d35462": ("ме́не", "мене́"),
    "a79aa582dcfad7da49d4bdc2e3dffac40b16b822055d64f8ff2c301af155809a": ("ме́не", "мене́"),
    "205abbe411cd93f1bfa8027e937ee26696c3f18637b8d2a5b68d8890da16dee9": ("ме́не", "мене́"),
    "8e1c2366f79664b2c04c7f1c0ce884555e6b7bce9815d302684295b48b12c631": ("ме́не", "мене́"),
    "83b169cdba7b574f14e2bb1d5c59e8d282617a74dc2980e35f5266aef28dd77a": ("ме́не", "мене́"),
    "76f312b36c05dc3857553762b98251277f616120f6d9a22c37fecd396f0147a6": ("де́в'ять", "дев'я́ть"),
    "f7e48932f6c15d6150c804aa21193095faed755a475106e961e6866f3928d2cb": ("де́в'ять", "дев'я́ть"),
    "109c05259a39a692c4f920c1dd972f914fc84ed74419f7d9406e0afb02fcc613": ("йому́", "йо́му"),
    "b252d6cb76b1a1995f245f6bb4d06ff43ed51244e31f4008d70b1223502c48b4": ("дя́кую", "дяку́ю"),
    "778a38e312f4b921ae8e20cf66e30570081c8a04fdbf5e3e827823ea6501f165": ("дя́кую", "дяку́ю"),
    "7796c4721ca2cc0abda691d0a9465a7ee401de1252f0061abec0a550f21d049f": ("дя́кую", "дяку́ю"),
    "3005f18d0feb62aa908a764d7ce6bca25bd62c94dbf55b2d703df073ad36115f": ("дя́кую", "дяку́ю"),
    "bbf80fc543061e9c4c1c96a4134b64a12ac0a9d70bf537b7ee6f9502421106a6": ("дя́кую", "дяку́ю"),
    "bc5bc87372246aec3456fa3c31c6f846b948c3b34ca881cbe87efda210833096": ("ки́їв", "киї́в"),
    "eca8b149c7ab88026a5462034b62dd6673536d58c13acbca411fd72461b3966f": ("добра́ніч", "до́браніч"),
    "06b71be9723a7b09d0ebcf9f0bc3a401c041cc77ce981adc0744f972493eb983": ("добра́ніч", "до́браніч"),
    "33c2b84ab27ffd33284c330b6452dfc937254e0be46547ef91acb6d4dfd75e89": ("добра́ніч", "до́браніч"),
    "fb04b592ca31620318ec1bdbf7ef4205b4ec4e324de3930f424f5209561d725a": ("дя́кую", "дяку́ю"),
    "bba3b6b068a33c77f3560a7b3249ffccc5b6965ce358422d4a5448d481fc1e88": ("дя́кую", "дяку́ю"),
    "02fa9d192ebefb642805fe6d851d032a26d7d8dcde430af1228b8170f79d9ec7": ("ки́їв", "киї́в"),
    "f3054dffed7cc7ef7ceacafa3d47dab3cb5bcb19bccd7c2bc20024df532a64fc": ("дя́кую", "дяку́ю"),
    "851941cc9903a4cc0a1938d4fae40b3dd6a4e9343d970d3f1c8066113893c87c": ("зо́шит", "зоши́т"),
    "36745219e0c202e6a305515b807d23ec5e02a22e6627d5175d68d6dcd899d169": ("зо́шит", "зоши́т"),
    "f6a129da3c3ca273a9863ab8a2c9b68f8a40a00cd7bcff61eec4b1863f65f1b0": ("зо́шит", "зоши́т"),
    "460280e78a73198f4deba64d618868561cf883cb7fbadadc166d5214dc6a20a0": ("дя́кую", "дяку́ю"),
    "41bcfe9d6aa61a707455566e64e32048102d720ff78b6b9b6de3ff62d7daf439": ("дя́кую", "дяку́ю"),
    # Lesson 7, thanks-open.mp3: first vowel −14.3 dB, 308 Hz, 240 ms; second −18.4 dB, 174 Hz, 160 ms.
    "11bf68d069acebceed49297f6f4fb808017ae453a972fcc036e8ab565f202bb4": ("дя́кую", "дяку́ю"),
    "ec7831af34fe10d80fa2d76884d9c8711e1b48f16ce49c117fb51df4e3b44dc3": ("дя́кую", "дяку́ю"),
    "67e85e89596c728ec7cedfe471165e17e5cf789521efeeb7750799911dda14e9": ("дя́кую", "дяку́ю"),
}
# Recordings that are right although the letter model hears another sound in them: SHA-256 of the file, all its words
# as printed, the same as heard. The proof of each stands in the table “Recordings the letter model mishears” there.
MISHEARD_SOUND = {
    "178c8f0d6f3bbe0b708f91c2f944f12b8341ebce9b3d3f5a033b328c8ec461d0": ("чи це мій зошит", "чи це мій зошид"),
    "80c89afe01932a2694027cf27186e221548a81b4d301e3ba3c49064972164f97": ("ні це не зошит", "ні це не зошид"),
    "851941cc9903a4cc0a1938d4fae40b3dd6a4e9343d970d3f1c8066113893c87c": ("це зошит", "це зошид"),
    "5cf2eaba886bda9b786a03b9dc55d24e07c71d757425ef11060612c06d99c129": ("де зошит", "де зошид"),
    "70d24c3aebbe68a5d39f45a39e5a0ba6d8a11f56ae77b6939a4139dd80acff12": ("де фото", "де фота"),
    "bda53eec8555121018e898a990d46293162479ba956d1d74169f3507342a3db9": ("привіт", "прівіт"),
    "64b4cedc53898adebe7b31e3f6739e34e01d933adf4d3a0a495d346c6e32325e": ("як вас звати", "і як вас звати"),
}
# Recordings that are right although an “и” beside “й” measures near “і”: SHA-256 of the file and all its words. The
# proof stands below the same table.
NEAR_Y = {
    "64804dc0b0b07944e9df2130711a57d599a6da36c74d5fcb5f76334191fc66c5": "який яка яке які",
    "bbf80fc543061e9c4c1c96a4134b64a12ac0a9d70bf537b7ee6f9502421106a6": "добре дякую а ти як",
    "4a1968d1d305bb908a257cde78094eef5815ba7eb242f67025cf3035e3ef26ec": "я живу в києві",
    "055e752c5af0aa0aea1454e22ee0a8cc976b89b4f6c0fd77e114f62b51125c8b": "я з канади я живу в києві",
    "826d02ebdcff6888f31f2d3086260835bb648c37225533fcea33fb6d6c6c8cb7": "я з україни я живу в києві",
    "8b63719cbc34458aae9dca3e085d40f2b7574f014694a6b9f8f860da8b307d3b": "я з києва",
    "a46499caecc676a730c4985e54bef480b04a367a32f53bea2109abd554f4479c": "привіт добре а ти як",
}


def letters(text: str) -> str:
    """The Ukrainian of a label as the model writes it: small letters, no stress marks, one space between words."""
    return " ".join(re.findall(r"[а-щьюяєіїґ'-]+", re.sub("[’ʼ]", "'", text.replace(ACUTE, "").lower())))


def stressed(text: str) -> set[int]:
    """Places in ``letters(text)`` that carry the stress; the only vowel of a word carries it without a mark."""
    found, place = set(), 0
    for word in re.findall(rf"[а-щьюяєіїґ'{ACUTE}-]+", re.sub("[’ʼ]", "'", text.lower())):
        bare = word.replace(ACUTE, "")
        marks = {len(word[: m.start()].replace(ACUTE, "")) - 1 for m in re.finditer(ACUTE, word)}
        only = [i for i, letter in enumerate(bare) if letter in VOWELS]
        found |= {place + i for i in marks or (only if len(only) == 1 else [])}
        place += len(bare) + 1
    return found


def sayable(text: str) -> bool:
    """Whether the text can be heard as written; the name of a consonant, “бе” for “б”, cannot."""
    return any(letter in VOWELS for letter in letters(text))


def bark(hertz: float) -> float:
    """Equal steps on this scale are equal steps to the ear (Traunmüller 1990)."""
    return 26.81 * hertz / (1960 + hertz) - 0.53


# ---------- Listening: needs the model ----------


def _score(answers: Any, places: list[int], blank: int) -> float:
    """How well a spelling explains the recording: the logarithm of its probability (CTC)."""
    import numpy

    line = numpy.array([blank] + [x for place in places for x in (place, blank)])
    skip = numpy.zeros(len(line), bool)
    skip[2:] = (line[2:] != blank) & (line[2:] != line[:-2])
    state = numpy.full(len(line), -numpy.inf)
    state[:2] = answers[0, line[:2]]
    for moment in answers[1:]:
        one = numpy.r_[-numpy.inf, state[:-1]]
        two = numpy.where(skip, numpy.r_[-numpy.inf, -numpy.inf, state[:-2]][: len(line)], -numpy.inf)
        state = numpy.logaddexp(numpy.logaddexp(state, one), two) + moment[line]
    return max(float(numpy.logaddexp(state[-1], state[-2])), -1e6)  # a recording shorter than the spelling


def _places(answers: Any, places: list[int], blank: int) -> list[float]:
    """The moment of each letter in seconds, on the best path; empty when the recording is too short for the letters."""
    import numpy

    line = numpy.array([blank] + [x for place in places for x in (place, blank)])
    n, minus = len(line), -numpy.inf
    skip = numpy.zeros(n, bool)
    skip[2:] = (line[2:] != blank) & (line[2:] != line[:-2])
    state, back = numpy.full(n, minus), numpy.zeros((len(answers), n), int)
    state[:2] = answers[0, line[:2]]
    for t in range(1, len(answers)):
        two = numpy.where(skip, numpy.r_[minus, minus, state[:-2]][:n], minus)
        ways = numpy.stack([state, numpy.r_[minus, state[:-1]], two])
        back[t] = ways.argmax(0)
        state = ways.max(0) + answers[t, line]
    if max(state[-1], state[-2]) == minus:
        return []
    at = n - 1 if state[-1] > state[-2] else n - 2
    when: list[list[int]] = [[] for _ in places]
    for t in range(len(answers) - 1, -1, -1):
        if at % 2:
            when[at // 2].append(t)
        at -= back[t, at]
    return [float(numpy.mean(moments)) * STEP + 0.0125 - QUIET for moments in when]


def one_sound_away(word: str, strong: set[int]) -> list[str]:
    """Each spelling with one wrong sound, and the word without its first or last sound."""
    found = []
    for i, letter in enumerate(word):
        for other in NEAR.get(letter, ""):
            if letter == "а" and i in strong:
                continue  # nobody says “о” for a stressed “а”
            if i not in strong and WEAK.get(letter) == other:
                continue
            found.append(word[:i] + other + word[i + 1 :])
        # Beside a consonant the voice may change by rule. The preposition “з” leans on the next word: “з Канади” with “с”.
        leans = f" {word}"[i : i + 3] == " з " and word[i + 2 : i + 3] in VOICELESS
        if letter in VOICED and not leans and not {*word[max(i - 1, 0) : i], *word[i + 1 : i + 2]} - {*VOWELS, " "}:
            found.append(word[:i] + VOICED[letter] + word[i + 1 :])
        if letter == "ь":
            found.append(word[:i] + word[i + 1 :])
        elif letter in SOFT and word[i + 1 : i + 2] in ("", " "):
            found.append(word[: i + 1] + "ь" + word[i + 1 :])
    if len(word) > 1:
        found += [word[1:].strip(), word[: -2 if word.endswith("ь") else -1].strip()]
    return [other for other in found if other]


def _formants(samples: Any, start: float, end: float) -> tuple[float, float] | None:
    """The two resonances that make a vowel, in Bark, between two moments; None when it is unclear."""
    import numpy
    from scipy.signal import resample_poly

    if not len(samples):
        return None
    found = []
    for top in (5000, 5400, 5800):  # voices differ in size, so three settings must agree
        sound = resample_poly(samples, top // 100, 80)
        sound = numpy.append(sound[0], sound[1:] - 0.94 * sound[:-1])
        half = int(0.0125 * 2 * top)
        middles = (numpy.arange(start, end, 0.005) * 2 * top).astype(int)
        middles = middles[(middles >= half) & (middles < len(sound) - half)]
        if len(middles) < 4:
            return None
        frames = numpy.stack([sound[m - half : m + half] for m in middles])
        loud = (frames**2).mean(1)
        frames = frames[loud > 0.25 * loud.max()] * numpy.hamming(2 * half)
        ahead, behind, filters = frames[:, 1:], frames[:, :-1], numpy.ones((len(frames), 1))
        for _ in range(10):  # linear prediction after Burg
            k = -2 * (ahead * behind).sum(1) / ((ahead**2).sum(1) + (behind**2).sum(1) + 1e-12)
            filters = numpy.pad(filters, ((0, 0), (0, 1)))
            filters = filters + k[:, None] * filters[:, ::-1]
            ahead, behind = (ahead + k[:, None] * behind)[:, 1:], (behind + k[:, None] * ahead)[:, :-1]
        companion = numpy.zeros((len(frames), 10, 10))
        companion[:, 0] = -filters[:, 1:]
        companion[:, numpy.arange(1, 10), numpy.arange(9)] = 1
        pairs = []
        for roots in numpy.linalg.eigvals(companion):
            roots = roots[(roots.imag > 0) & (-numpy.log(abs(roots) + 1e-9) * 2 * top / numpy.pi < 700)]
            hertz = numpy.sort(numpy.angle(roots) * top / numpy.pi)
            low, high = hertz[(hertz > 150) & (hertz < 700)], hertz[(hertz > 1300) & (hertz < 3400)]
            if len(low) and len(high):
                pairs.append((bark(low[0]), bark(high[0])))
        if len(pairs) < 3:
            return None
        found.append(numpy.median(pairs, axis=0))
    if numpy.ptp([second for _, second in found]) > 1:
        return None
    first, second = numpy.median(found, axis=0)
    return round(float(first), 2), round(float(second), 2)


def hear(answers: Any, samples: Any, text: str, vocabulary: dict[str, int], blank: int) -> dict[str, Any]:
    """The facts about one recording: what the model writes, which wrong spelling comes nearest and by how much
    (above zero it fits better than the word), and the measured vowels with their places in the word.
    For a phrase only “и” and “і” are measured."""
    word, strong = letters(text), stressed(text)

    def fit(spelling: str) -> float:
        line = [vocabulary["|" if letter == " " else letter] for letter in spelling]
        return max(_score(answers, line, blank), _score(answers, [*line, vocabulary["|"]], blank))

    names, said, last = {number: letter for letter, number in vocabulary.items()}, "", blank
    for number in answers.argmax(1):
        if number not in (last, blank):
            said += names[int(number)]
        last = number
    said, own = letters(said.replace("|", " ")), fit(word)  # one space, also after a pause
    by, instead = max((fit(other) - own, other) for other in one_sound_away(word, strong) or [word])
    when = _places(answers, [vocabulary["|" if letter == " " else letter] for letter in word], blank)
    vowels = []
    for i, letter in enumerate(word):
        if when and (letter in "иі" or (" " not in word and letter in VOWELS)):
            start = max(when[i] - 0.08, when[i - 1] + STEP if i else 0, 0)
            end = min(when[i] + 0.14, when[i + 1] if i + 1 < len(word) else 1e9)
            if measured := _formants(samples, start, end):
                vowels.append([i, *measured])
    away = (fit(said) - own) / len(word) if said else 0.0
    return {
        "said": said,
        "instead": instead,
        "by": round(by, 1),
        "away": round(away, 2),
        "vowels": vowels,
    }


def hear_stress(answers: Any, text: str, vocabulary: dict[str, int], blank: int) -> list[list[float]]:
    """For each word of two syllables or more: where its stress is, the likeliest other place for it, and by how much
    that explains the recording better. ``answers`` come from the model that writes “+” before the stressed vowel."""
    whole, strong, found, start = letters(text), stressed(text), [], 0

    def fit(places: set[int]) -> float:
        spelling = "".join("+" * (i in places) + ("|" if letter == " " else letter) for i, letter in enumerate(whole))
        line = [vocabulary[sign] for sign in spelling.replace("'", "’") if sign in vocabulary]  # it knows no hyphen
        return _score(answers, line, blank)

    for word in whole.split():
        vowels = {start + i for i, letter in enumerate(word) if letter in VOWELS}
        start += len(word) + 1
        own = vowels & strong
        if len(vowels) > 1 and len(own) == 1:
            by, other = max((fit(strong - own | {place}), place) for place in vowels - own)
            found.append([*own, other, round(by - fit(strong), 1)])
    return found


def hear_all(recordings: Iterable[tuple[Path, str]]) -> Iterator[dict[str, Any]]:
    """Facts for each recording with its text. Runs on the processor; about two seconds for a word."""
    import numpy
    import torch
    from av import FFmpegError
    from faster_whisper import decode_audio
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2ForCTC

    torch.set_num_threads(min(4, torch.get_num_threads()))  # the machine has other work
    models = []
    for name, revision in ((MODEL, REVISION), (STRESS_MODEL, STRESS_REVISION)):
        signs = json.loads(Path(hf_hub_download(name, "vocab.json", revision=revision)).read_text(encoding="utf-8"))
        models.append((Wav2Vec2ForCTC.from_pretrained(name, revision=revision).eval(), signs, signs["[PAD]"]))
    for path, text in recordings:
        try:
            samples = numpy.asarray(decode_audio(str(path), sampling_rate=RATE))
        except FFmpegError:  # not a sound file; a long list goes on without it
            samples = numpy.zeros(0, numpy.float32)
        padded = numpy.pad(samples, int(QUIET * RATE))
        padded = (padded - padded.mean()) / numpy.sqrt(padded.var() + 1e-7)
        sound = torch.tensor(padded, dtype=torch.float32)[None]
        with torch.inference_mode():  # one model after the other
            sounds, stress = (model(sound).logits[0].log_softmax(-1).numpy() for model, *_ in models)
        heard = hear(sounds, samples, text, *models[0][1:])
        yield {**heard, "stress": hear_stress(stress, text, *models[1][1:])}


# ---------- The rules: they run on the facts, in CI too ----------


def _distance(one: Iterable[float], other: Iterable[float]) -> float:
    return math.dist([*one], [*other])


def _strong_i(text: str, fact: dict[str, Any]) -> list[list[float]]:
    word, strong = letters(text), stressed(text)
    return [vowel for i, *vowel in fact["vowels"] if word[i] == "і" and i in strong]


def centres(heard: Iterable[tuple[str | None, str, dict[str, Any]]]) -> dict[str | None, Centre | list[Centre]]:
    """Learn stressed і only from individual voices. A conversation needs a reference for every speaker."""
    found: dict[str, list[list[float]]] = {}
    conversations = set()
    for speaker, text, fact in heard:
        if speaker and " and " in speaker:
            conversations.add(speaker)
        elif speaker:
            found.setdefault(speaker, []).extend(_strong_i(text, fact))
    own = {
        speaker: (statistics.median(v[0] for v in vowels), statistics.median(v[1] for v in vowels))
        for speaker, vowels in found.items()
        if len(vowels) >= ENOUGH
    }
    single = own | VOICES
    result: dict[str | None, Centre | list[Centre]] = {name: point for name, point in single.items()}
    for group in conversations:
        names = group.split(" and ")
        if all(name in single for name in names):
            result[group] = [single[name] for name in names] + [
                CONVERSATION_VOICES[name] for name in names if name in CONVERSATION_VOICES
            ]
    return result


def stress_doubts(text: str, fact: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Each word whose stress the model hears on another vowel: the word as printed, the word as heard, the reason."""
    word, found = letters(text), []
    for own, other, by in fact["stress"]:
        if by <= OTHER_STRESS:
            continue
        heard, right = (f"{word[: i + 1]}{ACUTE}{word[i + 1 :]}" for i in (int(other), int(own)))
        start, end = word.rfind(" ", 0, int(own)) + 1, word.find(" ", int(own))
        printed, said = (whole[start : end + 1 if end > 0 else None].strip() for whole in (right, heard))
        found.append((printed, said, f"the stress sounds like “{heard}”, not “{right}”"))
    return found


def known_near_y(word: str, fact: dict[str, Any]) -> bool:
    return NEAR_Y.get(fact.get("sha256", "")) == word


def sounds_like(fact: dict[str, Any]) -> str:
    """The words that the letter model hears instead of the printed ones."""
    return str(fact["said"] if fact["away"] > ODD else fact["instead"])


def sure(fact: dict[str, Any]) -> bool:
    """Whether the letter model is sure that the recording says something else."""
    return bool(fact["by"] > WRONG or fact["away"] > OTHER_WORD)


def misheard_sound(word: str, fact: dict[str, Any]) -> bool:
    """Whether the only doubt about the sounds is the proven mistake of the letter model in this very file. A verdict
    that is sure, or another sound, still counts."""
    known = MISHEARD_SOUND.get(fact.get("sha256", "")) == (word, sounds_like(fact))
    return known and (fact["by"] > UNSURE or fact["away"] > ODD) and not sure(fact)


def fast_end(text: str, fact: dict[str, Any], computer: bool) -> bool:
    """Older receipts without a fade measurement keep their original verdict."""
    ending = letters(text).rstrip("ь")[-1:]
    whole = computer and fact.get("rest_ms", 0) >= REST
    return bool("fall_ms" in fact and fact["fall_ms"] <= FAST and not whole and ending and ending in VOWELS + "вйлмнр")


def judge(
    text: str, fact: dict[str, Any], centre: Centre | list[Centre] | None, computer: bool = False, *,
    speaker: str | None = None, raw: str | None = None, notes: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """What is wrong with a recording, and what a person must listen to. ``MISHEARD`` settles a doubt about the stress,
    ``MISHEARD_SOUND`` one about a sound, ``NEAR_Y`` one about an “и” beside “й”. A ``computer`` voice often ends fast,
    and is whole when a quiet room follows."""
    word, strong = letters(text), stressed(text)
    wrong: list[str] = []
    doubtful: list[str] = []
    if fast_end(text, fact, computer):
        proof = measured.end_note(fact.get("raw_end"), raw) if computer else None
        if not proof:
            doubtful.append(f"the end of “{word}” may be cut off (fades in {fact['fall_ms']} ms)")
        elif notes is not None:
            notes.append(f"“{word}” fades in {fact['fall_ms']} ms, but {proof}")
    if not fact["said"]:
        wrong.append(f"says nothing, not “{word}”")
    elif (fact["by"] > UNSURE or fact["away"] > ODD) and not misheard_sound(word, fact):
        (wrong if sure(fact) else doubtful).append(f"says “{sounds_like(fact)}”, not “{word}”")
    if centre is None and not wrong and not doubtful and "и" in word:
        doubtful.append(f"no measured і for {speaker or 'the speaker'} of “{word}”")
    references = [centre] if isinstance(centre, tuple) else centre or []
    for i, *vowel in fact["vowels"] if references else []:
        if word[i] != "и" or (distance := min(_distance(vowel, ref) for ref in references)) >= CLOSE:
            continue
        whose = "the same speaker" if len(references) == 1 else "one of the speakers"
        reason = f"the и of “{word}” sounds like і: {distance:.1f} Bark from the і of {whose}"
        beside_y = {*word[:i].rstrip()[-1:], *word[i + 1 :].lstrip()[:1]} & {*"йєїюя"}  # “и” comes near “і” by itself
        if i in strong and distance < SAME and not beside_y and " " not in word:  # a phrase blurs its vowels
            wrong.append(reason)
        elif (i in strong and not (beside_y and known_near_y(word, fact))) or (distance < SAME and not beside_y):
            doubtful.append(reason)
    doubtful += [
        reason
        for printed, heard, reason in stress_doubts(text, fact)
        if MISHEARD.get(fact.get("sha256", "")) != (printed, heard)
    ]
    return wrong, doubtful


def told_apart(one: str, other: str) -> int | None:
    """The place where two words differ, if the ear must tell them apart by one near sound: “дім”, “дим”; “рис”, “рись”."""
    one, other = sorted((letters(one), letters(other)), key=len)
    if one + "ь" == other:
        return len(one)
    places = [i for i, pair in enumerate(zip(one, other, strict=False)) if pair[0] != pair[1]]
    if len(one) != len(other) or len(places) != 1:
        return None
    a, b = (word[places[0]] for word in (one, other))
    near = {a, b} <= {*VOWELS} or b in NEAR.get(a, "") or a in NEAR.get(b, "") or VOICED.get(a) == b
    return places[0] if near else None


def judge_pair(
    one: tuple[str | None, str, dict[str, Any]], other: tuple[str | None, str, dict[str, Any]]
) -> tuple[list[str], list[str]]:
    """The same for two recordings, (speaker, text, facts), which an exercise asks the learner to tell apart."""
    place = told_apart(one[1], other[1])
    if place is None:
        return [], []
    names = f"“{letters(one[1])}” and “{letters(other[1])}”"
    if not one[0] or one[0] != other[0]:
        return [f"{names} must be told apart by ear, but one speaker does not say both"], []
    if {letters(text)[place : place + 1] for _, text, _ in (one, other)} == {"е", "и"} and all(
        place not in stressed(text) for _, text, _ in (one, other)
    ):
        return [], [f"{names} differ only in unstressed е and и"]
    sounds = [next((vowel for i, *vowel in fact["vowels"] if i == place), None) for _, _, fact in (one, other)]
    if {letters(text)[place : place + 1] for _, text, _ in (one, other)} != {"и", "і"}:
        return [], []  # the spellings were compared for each recording
    if None in sounds:
        return [], [f"{names} must be told apart by ear, but a vowel could not be measured"]
    distance = _distance(*(sound or [] for sound in sounds))
    reason = f"{names} must be told apart by ear, but their vowels are only {distance:.1f} Bark apart"
    return ([reason], []) if distance < SAME else ([], [reason] if distance < CLOSE else [])


# ---------- For a person, and for a plain list ----------


def listening_page(rows: Iterable[tuple[str, Path, str]]) -> str:
    """One file that plays each doubtful recording: (word, file, what to listen for)."""
    kinds = {".mp3": "mpeg", ".ogg": "ogg", ".oga": "ogg", ".opus": "ogg", ".wav": "wav", ".m4a": "mp4"}
    items = "".join(
        f'<li><p lang="uk"><b>{escape(word)}</b> <small>{escape(path.name)}</small></p><p>{escape(reason)}</p>'
        f'<audio controls src="data:audio/{kinds.get(path.suffix.lower(), "mpeg")};base64,'
        f'{base64.b64encode(path.read_bytes()).decode()}"></audio></li>'
        for word, path, reason in rows
    )
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        "<title>Recordings to listen to</title><style>body{font:18px sans-serif;max-width:40em;margin:2em auto;"
        "padding:0 1em}li{margin:1.5em 0}b{font-size:1.4em}</style><h1>Recordings to listen to</h1>"
        f"<p>Does the recording clearly say the word?</p><ol>{items}</ol></html>\n"
    )


def _rank(source: str) -> int:
    """Anna Ohoiko comes first, then the people of Wikimedia Commons, then any other voice."""
    from scripts.a1_course.sound import ANNA, COMMONS

    return next((n for n, start in enumerate((ANNA, COMMONS)) if source.startswith(start)), 2)


def main(argv: list[str] | None = None) -> int:
    from scripts.a1_course.sound import COMPUTER_SOURCES, measure, median_loudness, recording_faults

    parser = argparse.ArgumentParser(
        description="Listen to a plain list of recordings and say which do not clearly say their word.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.a1_course.vowels words.tsv --facts heard.jsonl --page doubts.html\n"
        "The list has one recording on a line, with tabs: file, word with its stress mark, speaker, source address.\n"
        "Speaker and source may be empty. Without a measured “і” for that speaker, “и” needs a listener.\n"
        "Outputs: for each recording “good”, “doubtful” or “wrong”, the word, the file and the reason. “use” marks the\n"
        "recording to take for a word: the best result, then Anna Ohoiko before Wikimedia Commons before others.\n"
        "With --facts a run that was stopped goes on where it was: a file that did not change is not heard again.\n"
        "Exit codes: 0 nothing wrong, 1 at least one wrong recording, 2 wrong use.\n"
        "Related: scripts/a1_course/check.py (whole lessons), plans/a1-course/README.md",
    )
    parser.add_argument("list", type=Path, help="the list; files are looked up beside it")
    parser.add_argument("--facts", type=Path, help="keep what was heard in this file, one JSON object on a line")
    parser.add_argument("--page", type=Path, help="write a page that plays each doubtful recording")
    args = parser.parse_args(argv)
    if not args.list.is_file():
        print(f"vowels: no list {args.list}", file=sys.stderr)
        return 2
    with args.list.open(encoding="utf-8", newline="") as lines:
        table = [[*row, "", "", ""][:4] for row in csv.reader(lines, delimiter="\t", quoting=csv.QUOTE_NONE) if row]
    rows = [(args.list.parent / name, text, speaker or None, source) for name, text, speaker, source in table]
    for path, text, *_ in rows:
        if not path.is_file() or not sayable(text):
            print(f"vowels: no such file or no Ukrainian word: {path} “{text}”", file=sys.stderr)
            return 2
    keys = [f"{hashlib.sha256(path.read_bytes()).hexdigest()} {text}" for path, text, *_ in rows]
    known: dict[str, dict[str, Any]] = {}
    if args.facts and args.facts.is_file():
        with args.facts.open(encoding="utf-8") as lines:
            for line in lines:
                entry = json.loads(line)
                if "stress" in entry:  # else it is from before the stress was heard
                    known[entry.pop("key")] = entry
    new = {key: (path, text) for key, (path, text, *_) in zip(keys, rows, strict=True) if key not in known}
    for key, fact in zip(new, hear_all(new.values()) if new else [], strict=True):
        known[key] = fact
        if args.facts:
            with args.facts.open("a", encoding="utf-8") as out:
                out.write(json.dumps({"key": key, **fact}, ensure_ascii=False) + "\n")
    # The cache holds model answers. Measure even cached takes so older lists get today's checks.
    facts = [known[key] | measure(path) for key, (path, *_) in zip(keys, rows, strict=True)]
    loudness = median_loudness(facts)
    middle = centres((speaker, text, fact) for (_, text, speaker, _), fact in zip(rows, facts, strict=True))
    results = []
    for (path, text, speaker, source), fact in zip(rows, facts, strict=True):
        wrong, doubtful = judge(text, fact, middle.get(speaker), source in COMPUTER_SOURCES, speaker=speaker)
        wrong.extend(recording_faults(fact, loudness))
        results.append((2 if wrong else 1 if doubtful else 0, _rank(source), path, text, "; ".join(wrong + doubtful)))
    best: dict[str, tuple[int, int, Path, str, str]] = {}
    for result in results:
        best[result[3]] = min(best.get(result[3], result), result, key=lambda r: r[:2])
    for result in results:
        state, _, path, text, reason = result
        use = "use" if state < 2 and best[text] is result else ""
        print("\t".join((("good", "doubtful", "wrong")[state], text, str(path), use, reason)))
    if args.page:
        args.page.write_text(listening_page((r[3], r[2], r[4]) for r in results if r[0] == 1), encoding="utf-8")
    return 1 if any(result[0] == 2 for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
