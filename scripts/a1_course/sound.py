"""Sound of an A1 lesson: every Ukrainian word has a recording with a source, and the recording is whole and as loud
as its neighbours. A speech recogniser listens once to each recording; what it doubts goes to a person.
"""

from __future__ import annotations

import hashlib
import json
import re
import statistics
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from scripts.a1_course.page import Fault, Page, plain
from scripts.a1_course.ukrainian import page_words, words

RATE = 16_000
LONGEST_WAIT = 0.35  # seconds before the word starts
LOUDER = 5.0  # dB from the middle of the lesson
CUT = -25.0  # dB: a whole recording begins and ends much quieter than its loudest moment
SOUND_FILE = re.compile(r"\.(?:mp3|m4a|og[ag]|opus|wav)$")
TWO = " | "
RECOGNISER = "small"  # faster-whisper; free, runs on this machine
SOURCES = {
    "https://www.ukrainianlessons.com/": "Anna Ohoiko",
    "https://commons.wikimedia.org/wiki/File:": "creativecommons.org",
}  # where a recording may come from, and what the page must then name


def recordings(page: Page) -> dict[str, str]:
    """Address of each recording on the page, with the Ukrainian text it is given for; two texts are joined by TWO."""
    found: dict[str, dict[str, str]] = {}

    def add(address: str, text: str) -> None:
        found.setdefault(address, {}).setdefault(" ".join(plain(word) for word in words(text)), text)

    def walk(value: Any) -> None:
        for key, item in value.items() if isinstance(value, dict) else enumerate(value):
            if isinstance(item, str) and SOUND_FILE.search(item):
                said = value.get("text") or value.get("key_word") if isinstance(value, dict) else None
                add(item, said or str(key))  # a list of sounds is written as {text: address}
            elif isinstance(item, dict | list):
                walk(item)

    for button in page.soup.select("main button[data-say]"):
        label = " ".join(button.get_text().split())
        add(str(button["data-say"]), label if words(label) else str(button.get("aria-label") or label))
    for part in page.components:
        walk(part.props)
    return {
        address: TWO.join([text for said, text in texts.items() if said] or [*texts.values()][:1])
        for address, texts in found.items()
    }


def measure(path: Path) -> dict[str, float]:
    """Length, silence before the word, loudness of the speech, and how loud the first and last moments are."""
    import numpy
    from av import FFmpegError
    from faster_whisper import decode_audio

    try:
        samples = numpy.asarray(decode_audio(str(path), sampling_rate=RATE))
    except FFmpegError:  # not a sound file
        samples = numpy.zeros(0)
    if len(samples) < RATE / 100:
        return {"seconds": 0.0, "wait": 0.0, "loudness": -180.0, "edge": -180.0}
    frames = samples[: len(samples) // 160 * 160].reshape(-1, 160)  # 10 ms each
    level = 20 * numpy.log10(numpy.sqrt((frames**2).mean(axis=1)) + 1e-9)
    speech = numpy.flatnonzero(level > level.max() - 30)
    return {
        "seconds": round(len(samples) / RATE, 2),
        "wait": round(float(speech[0]) / 100, 2),
        "loudness": round(float(10 * numpy.log10((10 ** (level[speech] / 10)).mean())), 1),
        "edge": round(float(max(level[0], level[-1]) - level.max()), 1),
    }


def _hear(paths: list[Path]) -> list[str]:
    """What the recogniser hears. It may write only Cyrillic letters: “сто”, not “100”."""
    from faster_whisper import WhisperModel

    model = WhisperModel(RECOGNISER, device="cpu", compute_type="int8", cpu_threads=8)
    vocabulary = model.hf_tokenizer.get_vocab().items()
    latin = [number for token, number in vocabulary if number < 50257 and re.search("[A-Za-z0-9]", token)]
    settings: dict[str, Any] = {"language": "uk", "beam_size": 5, "temperature": 0, "chunk_length": 10}
    heard = []
    for path in paths:
        parts, _ = model.transcribe(
            str(path),
            suppress_tokens=[-1, *latin],
            condition_on_previous_text=False,
            without_timestamps=True,
            **settings,
        )
        heard.append(" ".join(part.text.strip() for part in parts))
    return heard


def _sources(lesson_data: Path, site: Path) -> dict[str, str]:
    """Where each recording comes from: the ``recordings`` of the lesson's data, file name -> address."""
    bundle = [
        str(site / "node_modules/.bin/esbuild"),
        str(lesson_data),
        "--bundle",
        "--format=esm",
        "--log-level=error",
        *(f"--loader:.{kind}=empty" for kind in ("webp", "png", "jpg", "svg")),
    ]
    code = subprocess.run(bundle, capture_output=True, check=True, timeout=60, text=True).stdout
    code += "\nconsole.log(JSON.stringify(Object.entries(recordings).map(([key, item]) => [key, item.source])));"
    node = ["node", "--input-type=module", "-"]
    return dict(
        json.loads(subprocess.run(node, input=code, capture_output=True, check=True, timeout=60, text=True).stdout)
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def listen(page: Page, dist: Path, lesson_data: Path, site: Path, known: dict[str, Any]) -> dict[str, Any]:
    """Facts about each recording. ``known`` is the receipt so far; a recording already heard is not heard again."""
    found = {address: text for address, text in recordings(page).items() if (dist / address[1:]).is_file()}
    sources = _sources(lesson_data, site) if found else {}
    new = [a for a in found if known.get(a, {}).get("sha256") != _sha256(dist / a[1:]) or known[a]["text"] != found[a]]
    measured = {address: measure(dist / address[1:]) for address in new}
    spoken = [address for address in new if words(found[address]) and measured[address]["seconds"]]
    heard = dict(zip(spoken, _hear([dist / address[1:] for address in spoken]) if spoken else [], strict=True))
    facts = {}
    for address, text in sorted(found.items()):
        if address in new:
            path = dist / address[1:]
            facts[address] = {
                "text": text,
                "sha256": _sha256(path),
                **measured[address],
                "heard": heard.get(address, ""),
            }
        else:
            facts[address] = dict(known[address])
        facts[address]["source"] = sources.get(Path(address).stem, "")
    return facts


def _letters(text: str) -> str:
    return " ".join(re.findall(r"[\w']+", plain(text).replace("’", "'")))


def sound_doubts(facts: dict[str, Any]) -> list[str]:
    """Recordings in which the recogniser hears something else. A person listens and sets "listened": true."""
    return [
        f"{address} should say “{fact['text']}”, the recogniser hears “{fact['heard']}”"
        for address, fact in facts.items()
        if words(fact["text"]) and _letters(fact["heard"]) != _letters(fact["text"]) and not fact.get("listened")
    ]


def sound_faults(page: Page, dist: Path, facts: dict[str, Any]) -> list[Fault]:
    found: list[tuple[str, str]] = []
    on_page = recordings(page)
    said = {plain(word) for text in on_page.values() for word in words(text)}
    silent = {plain(word): place for word, place in reversed(page_words(page).items()) if plain(word) not in said}
    found += [(place, f"“{word}” has no recording") for word, place in silent.items()]
    middle = statistics.median([fact["loudness"] for fact in facts.values()] or [0])
    links = " ".join(str(link["href"]) for link in page.soup.select("main a[href]"))
    text = page.soup.get_text() + links
    for address in on_page:
        path, fact = dist / address[1:], facts.get(address)
        if TWO in on_page[address]:
            found.append((address, f"one recording for different words: “{on_page[address]}”"))
        if not path.is_file():
            found.append((address, "the file is not on the site"))
        elif not fact or fact["sha256"] != _sha256(path) or fact["text"] != on_page[address]:
            found.append((address, "nobody has checked this recording; run the check with --receipts"))
        else:
            if fact["loudness"] < -60 or fact["seconds"] < 0.15:
                found.append((address, "is silent or empty"))
            elif abs(fact["loudness"] - middle) > LOUDER:
                found.append((address, f"is {fact['loudness'] - middle:+.0f} dB beside the other recordings"))
            if fact["wait"] > LONGEST_WAIT:
                found.append((address, f"starts with {fact['wait']} seconds of silence"))
            if fact["edge"] > CUT:
                found.append((address, "is cut: it begins or ends in the middle of the sound"))
            named = next((name for start, name in SOURCES.items() if fact["source"].startswith(start)), None)
            if named is None:
                found.append((address, f"has no source we may use: “{fact['source']}”"))
            elif named not in text or (
                named != "Anna Ohoiko" and fact["source"].split("File:")[1] not in unquote(links)
            ):
                found.append((address, "its source or licence is not named on the page"))
    unused = {f"/{path.relative_to(dist)}" for path in (dist / f"audio/a1/lesson-{page.lesson:02d}").glob("*")} - {
        *on_page
    }
    found += [(address, "is on the site, but nothing on the page plays it") for address in sorted(unused)]
    return [Fault(page.lesson, place, reason) for place, reason in found]
