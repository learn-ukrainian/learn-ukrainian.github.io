"""Check the recordings shipped with lessons and listening practice in the built site."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from scripts.review.teacher_read import BAD_RECORDING_HASHES, SOUND_FILE_RE, _decode_astro_prop, sha256_file

# A question's audio choices compete with each other. Spoken text can recur anywhere
# on the page, including in the answer shown only after a learner makes a choice.
type Bounds = tuple[float | None, float | None]
type Line = tuple[str, str, str, Bounds]
WHOLE = (None, None)

# Each number word as it is said, with its stress in ULIF: «со́рок» is 40, «соро́к» are magpies.
_ONES = ("нуль", "оди́н", "два", "три", "чоти́ри", "п ять", "шість", "сім", "ві́сім", "де́в ять")
_TEENS = (
    "де́сять", "одина́дцять", "двана́дцять", "трина́дцять", "чотирна́дцять",
    "п ятна́дцять", "шістна́дцять", "сімна́дцять", "вісімна́дцять", "дев ятна́дцять",
)
_TENS = ("два́дцять", "три́дцять", "со́рок", "п ятдеся́т", "шістдеся́т", "сімдеся́т", "вісімдеся́т", "дев яно́сто")

# Punctuation around a figure is silent. A sign is spoken: “−10” and “5%” aren't «десять» and «п'ять».
_FIGURE = re.compile(r"[\s«“„(]*([0-9]|[1-9][0-9])[\s»”).,:;!?…]*")


def _label(text: str) -> str:
    """The spoken words without punctuation or apostrophes. A figure up to 99 counts as the words it is read as."""
    figure = _FIGURE.fullmatch(text)
    if not figure:
        # \w includes the apostrophe ʼ (U+02BC), but not ' and ’.
        return re.sub(r"(?:[^\w\u0301]|ʼ)+", " ", unicodedata.normalize("NFC", text).casefold()).strip()
    ten, one = divmod(int(figure[1]), 10)
    if ten < 2:
        return (_ONES, _TEENS)[ten][one]
    return f"{_TENS[ten - 2]} {_ONES[one] if one else ''}".strip()


def _practice(value: Any, place: str) -> Iterator[Line]:
    if isinstance(value, list):
        for index, item in enumerate(value):
            yield from _practice(item, f"{place}[{index}]")
    if not isinstance(value, dict):
        return
    examples, practice = value.get("examples"), value.get("practice")
    if isinstance(examples, list) and isinstance(practice, list):
        closing = all(row.get("closingRead") and row.get("afterCheck") for row in practice)
        for example, row in zip(examples, practice, strict=False):
            if audio := row.get("audio"):
                bounds = (audio.get("audioStart"), audio.get("audioEnd")) if closing else WHOLE
                yield place, example, audio["src"], bounds
    for index, media in enumerate(value.get("option_media") or []):
        if media and media.get("kind") == "audio":
            yield place, f"option {index + 1}", media["src"], (media.get("audioStart"), media.get("audioEnd"))
    # One dialogue can answer several different questions. For a repeated
    # prompt, use the spoken line when known: the same number can describe
    # several pictures. Without a transcript, compare the correct choices.
    for question in value.get("questions") or []:
        if not isinstance(question, dict):
            continue
        host = question.get("host")
        if isinstance(host, dict) and host.get("kind") in ("audio", "video") and host.get("url"):
            group = f"{place}: {question['question']}"
            bounds = (host.get("audioStart"), host.get("audioEnd"))
            sounds = question.get("sounds") or []
            if (
                isinstance(sounds, list)
                and len(sounds) == 1
                and isinstance(sounds[0], dict)
                and sounds[0].get("url") == host["url"]
                and sounds[0].get("text")
            ):
                yield group, sounds[0]["text"], host["url"], bounds
                continue
            for option in question.get("options") or []:
                if isinstance(option, dict) and option.get("correct"):
                    yield group, option["text"], host["url"], bounds
    for key, item in value.items():
        if isinstance(item, dict | list):
            yield from _practice(item, f"{place}.{key}")
        elif isinstance(item, str):
            if key in {"url", "audioUrl"} and value.get("text"):
                yield "text", value["text"], item, (value.get("audioStart"), value.get("audioEnd"))
            elif key == "sound" and value.get("key_word"):
                yield "text", value["key_word"], item, WHOLE
            elif place.endswith(".sounds"):
                yield "text", key, item, WHOLE


def _lines(html: str, page: Path, faults: list[str]) -> Iterator[Line]:
    soup = BeautifulSoup(html, "lxml")
    for hidden in soup.select("button[data-say] [aria-hidden=true]"):
        hidden.decompose()
    for button in soup.select("button[data-say]"):
        text = button.get_text().strip()
        if not text:
            text = str(button.get("aria-label", "")).removeprefix("Play ")
        if text and not button.find_parent("astro-island"):
            yield "text", text, str(button["data-say"]), WHOLE
    for index, island in enumerate(soup.select("astro-island[props]")):
        place = f"activity {index + 1}"
        try:
            raw = json.loads(str(island["props"]))
            if not isinstance(raw, dict):
                raise ValueError("expected an object")
            props = {key: _decode_astro_prop(item) for key, item in raw.items()}
            for group, text, url, bounds in _practice(props, place):
                if not isinstance(text, str) or not isinstance(url, str):
                    raise ValueError("expected text and a recording URL")
                if any(bound is not None and not isinstance(bound, int | float) for bound in bounds):
                    raise ValueError("expected numeric clip times")
                yield group, text, url, bounds
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            faults.append(f"{page}: {place}: fix invalid audio properties ({exc})")


def check(dist: Path) -> list[str]:
    """Group whole files or equal time slices by their actual bytes, never by file name."""
    faults: list[str] = []
    hashes: dict[Path, str] = {}
    dist = dist.resolve()
    pages = sorted(dist.rglob("*.html"))
    if not pages:
        return ["No built pages found. Build the site first."]
    for page in pages:
        html = page.read_text(encoding="utf-8")
        if "data-say" not in html and "astro-island" not in html:
            continue
        if not re.search(r"\.(?:mp3|m4a|og[ag]|opus|wav)\b", html, re.IGNORECASE):
            continue
        seen: dict[tuple[str, str, Bounds], tuple[str, str]] = {}
        for group, text, url, bounds in _lines(html, page.relative_to(dist), faults):
            path = urlsplit(url).path
            if not url.startswith("/") or url.startswith("//") or not SOUND_FILE_RE.search(path):
                continue  # remote podcasts aren't part of the build
            file = (dist / path.lstrip("/")).resolve()
            if not file.is_relative_to(dist) or not file.is_file():
                faults.append(f"{page.relative_to(dist)}: restore missing local recording {path}")
                continue
            if file not in hashes:
                hashes[file] = sha256_file(file)
            if reason := BAD_RECORDING_HASHES.get(hashes[file]):
                faults.append(f"{page.relative_to(dist)}: replace {path}: {reason}")
            label = _label(text)
            key = (group, hashes[file], bounds)
            previous, address = seen.setdefault(key, (label, path))
            if label in (previous, previous.replace("\u0301", "")):
                continue
            if previous == label.replace("\u0301", ""):
                # A form without stress marks is the same word. Keep the marked one to compare later forms with.
                seen[key] = (label, path)
                continue
            faults.append(
                f"{page.relative_to(dist)}: {group}: {previous!r} ({address}) and {label!r} ({path}) "
                "play identical audio. Supply distinct recordings."
            )
    return list(dict.fromkeys(faults))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check local sound contrasts in lessons and practice after the site build.\n"
        "Use for duplicate playback, not to judge pronunciation or remote podcasts.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Example: .venv/bin/python -m scripts.lint.sound_contrast
Outputs: faults on stderr. Writes no files.
Exit codes: 0 clean, 1 sound or input fault, 2 invalid arguments.
Related: scripts.a1_course.check, scripts.review.teacher_read""",
    )
    parser.add_argument("--dist", type=Path, default=Path("site/dist"), help="Built site root (default: site/dist).")
    args = parser.parse_args()
    faults = check(args.dist)
    for fault in faults:
        print(fault, file=sys.stderr)
    return int(bool(faults))


if __name__ == "__main__":
    sys.exit(main())
