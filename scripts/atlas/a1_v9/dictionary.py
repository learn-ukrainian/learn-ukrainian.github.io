"""v9 §2.B dictionary allowlist: partitions, senses, government, illustrations, restrictions.

Precedence: official СУМ-20 (unquarantined) → СУМ-20 mirror (served rows, labelled
mirror) → ВТС (`use_role='reference' AND sovietization_risk=0`). Every extracted value
keeps its `table:id [start:end]` locator and the article SHA-256. Nothing is paraphrased:
a definition, frame or illustration is the exact source substring.
"""

from __future__ import annotations

import itertools
import re
from typing import Any

from scripts.atlas.word_card_meanings import (
    MIRROR_HEADER,
    SUPERSCRIPTS,
    grammar_pos,
    mirror_partitions,
    vts_partitions,
    vts_stress,
)

from .sources import ACUTE, plain

SOURCE_LABELS = {
    "sum20_articles": "СУМ-20",
    "sum20_mirror_articles": "СУМ-20 (дзеркало slovnyk.me)",
    "slovnyk_me_entries": "ВТС (slovnyk.me)",
}
FOOTER = re.compile(r"\s+Джерело:.*$", re.DOTALL)
CASE_WORDS = frozenset({"кого", "чого", "кому", "чому", "що", "чим", "ким", "кім", "чім"})
GOV_TOKENS = CASE_WORDS | frozenset(
    {
        "на",
        "в",
        "у",
        "до",
        "з",
        "із",
        "за",
        "від",
        "про",
        "по",
        "при",
        "над",
        "під",
        "перед",
        "між",
        "через",
        "без",
        "для",
        "і",
        "й",
        "або",
        "та",
        "прям",
        "дод",
        "додатка",
        "спол",
        "інфін",
        "чого-небудь",
        "небудь",
    }
)
FRAME_PREPS = (
    "на",
    "в",
    "у",
    "до",
    "з",
    "із",
    "за",
    "від",
    "про",
    "по",
    "при",
    "над",
    "під",
    "перед",
    "між",
    "через",
    "без",
    "для",
)
GOV_START = re.compile(
    r"(?<![\w-])(?:(?:" + "|".join(FRAME_PREPS) + r")\s+)?(?:" + "|".join(sorted(CASE_WORDS)) + r")(?![\w])"
)
PREP_CASES = {"род": "родовим", "дав": "давальним", "знах": "знахідним", "оруд": "орудним", "місц": "місцевим"}
PREP_GOV = re.compile(r"з (род|дав|знах|оруд|місц)\. в\.")
SG_ONLY = re.compile(r"(?:тільки|лише) одн\.")
PL_ONLY = re.compile(r"(?:тільки|лише) мн\.")
# Usage labels of the СУМ-20 and ВТС abbreviation lists that a header may print for the whole homonym
# («КОСА́⁴, и́, ж., діал.»); each is copied verbatim with its locator and shown with the senses.
HEADER_LABEL = re.compile(
    r"(?<![\w-])(?:діал|заст|розм|рідко|книжн|спец|ірон|зневажл|жарт|поет|фольк|уроч|вульг|лайл|арх|іст|офіц"
    r"|канц|фам|пестл|згруб|евф|церк|жарг|прост|бот|зоол|анат|мед|хім|фіз|грам|муз|військ|юр|техн|мор|спорт)\."
)
ATTRIBUTION = re.compile(r"\(([А-ЯІЇЄҐ][^()]{0,70})\)(?=\s*(?:;|\.|//|$))")
WORD = re.compile(r"[А-Яа-яЄєІіЇїҐґ'ʼ’]+")


def _locator(source: dict[str, Any], start: int, end: int) -> str:
    return f"{source['table']}:{source['id']} [{start}:{end}]"


def partitions(source: dict[str, Any], spelling: str) -> list[dict[str, Any]]:
    """Source-local homonym partitions; [] means the article stays unresolved."""
    text = source["article_text"]
    if source["table"] == "sum20_articles":
        footer = FOOTER.search(text)
        return [
            {
                "partition": "article",
                "pos": None,
                "aspect": None,
                "head": "",
                "span": [0, footer.start() if footer else len(text)],
            }
        ]
    if source["table"] == "sum20_mirror_articles":
        return mirror_partitions({"headword": source["headword"], "article_text": text}, spelling, a1_rules=True)
    return vts_partitions(text, spelling, a1_rules=True)


ROMAN = re.compile(r"(?<!\S)([IVX]+)(?=\s)")
ROMAN_ORDER = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")


def explicit_partition(source: dict[str, Any], spelling: str, label: str) -> dict[str, Any] | None:
    """The homonym partition a recorded decision names, read from the store or None.

    A decision names the printed homonym label: a numbered СУМ-20 mirror head («КОСА́¹») or a
    ВТС Roman number («I»). The label must occur exactly once, every header of the page must
    run in order (¹, ², … or I, II, …), and the partition ends at the next header of the
    same spelling. Unnumbered heads after the numbered ones («КО́СА, невідм.») close the
    span and are never read as part of it. Nothing is guessed: any other shape is None.
    """
    text = source["article_text"]
    footer = FOOTER.search(text)
    end = footer.start() if footer else len(text)
    if source["table"] == "sum20_mirror_articles":
        heads = [m for m in MIRROR_HEADER.finditer(text, 0, end) if _head_key(m[1]) == spelling]
        numbered = [m for m in heads if m[2]]
        if [m[2] for m in numbered] != list(SUPERSCRIPTS[: len(numbered)]):
            return None
        hits = [m for m in numbered if m[1] + m[2] == label]
        if len(hits) != 1:
            return None
        hit = hits[0]
        later = [m.start() for m in heads if m.start() > hit.start()]
        span = [hit.start(), later[0] if later else end]
        head = plain(hit[1].lower()) if ACUTE not in hit[1] else hit[1].lower()
    elif source["table"] == "slovnyk_me_entries":
        markers = list(ROMAN.finditer(text, 0, end))
        if [m[1] for m in markers] != list(ROMAN_ORDER[: len(markers)]):
            return None
        hits = [m for m in markers if m[1] == label]
        if len(hits) != 1:
            return None
        hit = hits[0]
        later = [m.start() for m in markers if m.start() > hit.start()]
        span = [hit.start(), later[0] if later else end]
        printed = re.match(r"[IVX]+\s+(" + HEAD_WORD + r")", text[hit.start() : span[1]])
        head = ""
        if printed and _head_key(printed[1].split("-")[0]) == spelling:
            head = _vts_head(printed[1].split("-")[0])
        else:
            # An implicit head («ка́ва I -и, ж. … II -и, ж.»): the stressed spelling printed
            # once before the first number heads every partition.
            lead = re.match(r"\s*\S+\s+(" + HEAD_WORD + r")\s+I\s", text)
            if lead and _head_key(lead[1]) == spelling:
                head = _vts_head(lead[1])
    else:
        return None
    while span[1] > span[0] and text[span[1] - 1].isspace():
        span[1] -= 1
    return {"partition": label, "pos": None, "aspect": None, "head": head, "span": span}


def _vts_head(raw: str) -> str:
    """ВТС prints the stress as a backtick before the vowel; the card keeps U+0301."""
    return plain(raw) if "`" not in raw and ACUTE not in raw else vts_stress(raw).lower()


def partition_pos(source: dict[str, Any], part: dict[str, Any]) -> set[str | None]:
    """Explicit grammar of a partition: its parsed label and the label of its whole header.

    The shared partition parser reads only up to the first full stop, so «ЛЮБИ́ТИ, люблю́,
    лю́биш; мн. лю́блять; недок.» parses as a noun; the whole header before sense 1 also
    carries «недок.». `None` means the dictionary printed no grammar label.
    """
    (h_start, h_end), _ = split_senses(source, part["span"])
    return {part.get("pos"), grammar_pos(source["article_text"][h_start:h_end])}


def sense_markers(source: dict[str, Any]) -> re.Pattern[str]:
    return (
        re.compile(r"(?<!\S)(\d{1,2})》\s*")
        if source["table"] == "slovnyk_me_entries"
        else re.compile(r"(?<![\w.])(\d{1,2})\.\s+")
    )


def split_senses(source: dict[str, Any], span: list[int]) -> tuple[tuple[int, int], list[dict[str, Any]]]:
    """Header span and numbered top-level senses (numbers must run 1, 2, 3 … in order)."""
    text = source["article_text"]
    start, end = span
    footer = FOOTER.search(text, start)
    if footer and footer.start() < end:
        end = footer.start()
    markers, expected = [], 1
    for match in sense_markers(source).finditer(text, start, end):
        if int(match.group(1)) == expected:
            markers.append(match)
            expected += 1
    if not markers:
        header_end = _definition_start(text, start, end)
        return (start, header_end), [{"number": 1, "span": [header_end, end], "body": [header_end, end]}]
    senses = []
    for index, match in enumerate(markers):
        stop = markers[index + 1].start() if index + 1 < len(markers) else end
        senses.append({"number": int(match.group(1)), "span": [match.start(), stop], "body": [match.end(), stop]})
    return (start, markers[0].start()), senses


def _definition_start(text: str, start: int, end: int) -> int:
    """First capitalised word after a lower-case header of labels and frames."""
    # A capital followed by a lower-case letter, or a one-letter word («У сполуч. …»).
    for match in re.finditer(r"(?<![\w'’-])([А-ЯІЇЄҐ](?:['’]?[а-яіїєґ`́]|(?=\s)))", text[:end]):
        if match.start() < start:
            continue
        # A capitalised headword inside the header (e.g. «ПРИЛЕТІ́ТИ») is not a definition.
        if re.search(r"[А-ЯІЇЄҐ]{2,}", text[match.start() : match.start() + 4].replace(ACUTE, "")):
            continue
        return match.start()
    return end


def _end_of_definition(text: str, start: int, end: int) -> int:
    # «і т. ін. (про рослини, тварин).» continues the definition: a parenthesis does not end it.
    for match in re.finditer(r"[.;]?\s*(?://|\|\|)|\.(?=\s+[«–—*А-ЯІЇЄҐ])|\.$", text[:end]):
        if match.start() > start:
            return match.start() + (1 if text[match.start()] == "." else 0)
    return end


def government(text: str, start: int, end: int, locator_of) -> list[dict[str, Any]]:
    """Frames printed before a definition (`кого, що`; `з род. в.`), quoted exactly."""
    out = []
    segment = text[start:end]
    for match in PREP_GOV.finditer(segment):
        a, b = start + match.start(), start + match.end()
        out.append(
            {"frame": text[a:b], "reading": f"з {PREP_CASES[match.group(1)]} відмінком", "locator": locator_of(a, b)}
        )
    # A frame may open with its preposition («на кого, що»); «що» closing «те саме, що» is a
    # cross-reference, not a frame.
    first = None
    for candidate in GOV_START.finditer(segment):
        if not re.search(r"(?:те саме|те ж),\s*$", segment[: candidate.start()]):
            first = candidate
            break
    if first is None:
        return out
    stops = [m.start() for m in re.finditer(r"[.;,](?=\s|$)", segment) if m.start() > first.start()]
    for stop in sorted([*stops, len(segment)], reverse=True):
        frame = segment[first.start() : stop].rstrip(" ,.;")
        words = [w.lower() for w in WORD.findall(frame)]
        if words and all(word in GOV_TOKENS for word in words):
            a = start + first.start()
            frame_end = a + len(frame)
            # Close a trailing abbreviation such as «дод.» that the frame ends with.
            if text[frame_end : frame_end + 1] == "." and re.search(r"(?:прям|дод|спол|інфін)$", frame):
                frame_end += 1
            out.append({"frame": text[a:frame_end], "reading": None, "locator": locator_of(a, frame_end)})
            break
    return out


def illustrations(text: str, start: int, end: int, locator_of) -> list[dict[str, Any]]:
    """Attributed quotations inside one sense, each with exact offsets."""
    out = []
    cursor = start
    for match in ATTRIBUTION.finditer(text, start, end):
        quote_start = cursor
        while quote_start < match.start() and text[quote_start] in " ;.–—*":
            quote_start += 1
        quote = text[quote_start : match.start()].rstrip()
        cursor = match.end()
        if quote.startswith("Образно."):
            continue
        if not quote:
            continue
        out.append(
            {
                "text": quote,
                "attribution": match.group(1),
                "locator": locator_of(quote_start, quote_start + len(quote)),
                "offsets": [quote_start, quote_start + len(quote)],
            }
        )
    return out


def senses(source: dict[str, Any], part: dict[str, Any]) -> dict[str, Any]:
    text = source["article_text"]

    def locator_of(a: int, b: int) -> str:
        return _locator(source, a, b)

    (h_start, h_end), raw = split_senses(source, part["span"])
    header = {
        "text": text[h_start:h_end].strip(),
        "locator": locator_of(h_start, h_end),
        "government": government(text, h_start, h_end, locator_of),
        "singular_only": [
            locator_of(h_start + m.start(), h_start + m.end()) for m in SG_ONLY.finditer(text[h_start:h_end])
        ],
        "labels": [
            {"label": m.group(0), "locator": locator_of(h_start + m.start(), h_start + m.end())}
            for m in HEADER_LABEL.finditer(text[h_start:h_end])
        ],
    }
    out = []
    for sense in raw:
        b_start, b_end = sense["body"]
        sub = re.search(r"\s(?://|\|\|)\s", text[b_start:b_end])
        main_end = b_start + sub.start() if sub else b_end
        definition_at = _definition_start(text, b_start, main_end)
        definition_end = _end_of_definition(text, definition_at, main_end)
        prefix = text[b_start:definition_at]
        qualifier_start = b_start + len(prefix) - len(prefix.lstrip())
        qualifier_end = b_start + len(prefix.rstrip())
        out.append(
            {
                "sense_id": f"s{sense['number']}",
                "number": sense["number"],
                "definition": text[definition_at:definition_end].strip(),
                "definition_locator": locator_of(definition_at, definition_end),
                # The exact source text between the sense number and the definition: usage
                # labels, government and restrictions («ба́чиш (ба́чите, ба́чте), у знач. вставн. сл.»).
                "qualifier": text[qualifier_start:qualifier_end],
                "qualifier_locator": locator_of(qualifier_start, qualifier_end),
                "government": government(text, b_start, definition_at, locator_of),
                "singular_only": [locator_of(b_start + m.start(), b_start + m.end()) for m in SG_ONLY.finditer(prefix)],
                "plural_only": [locator_of(b_start + m.start(), b_start + m.end()) for m in PL_ONLY.finditer(prefix)],
                "illustrations": illustrations(text, definition_end, main_end, locator_of),
            }
        )
    return {
        "source": source["table"],
        "source_label": SOURCE_LABELS[source["table"]],
        "id": source["id"],
        "sha256": source["sha256"],
        "partition": part["partition"],
        "header": header,
        "senses": out,
    }


HEAD_WORD = r"[А-ЯІЇЄҐа-яіїєґ'’`\u0301-]+"
ASPECT_LABEL = re.compile(r"(?<![\w-])(недок|док)\.")
ASPECT_REFERENCE = re.compile(r"(?<![\w-])(?:[Дд]ок|[Нн]едок)\.\s+до\s+(" + HEAD_WORD + r")")
REDIRECT_RAW = re.compile(
    r"^\s*\S+\s+[^\s,]+\s+(?:див\.|те саме, що)\s+(" + HEAD_WORD + r")\.?\s+Джерело:", re.IGNORECASE
)


def _head_key(word: str) -> str:
    return plain(word.replace("`", "").replace("’", "'").lower())


def aspect_heads(source: dict[str, Any], header_span: tuple[int, int]) -> list[dict[str, Any]]:
    """Headwords printed with an aspect label in one article header.

    СУМ-20 prints an aspect pair as «ПРИЛІТА́ТИ, а́ю, а́єш, недок., ПРИЛЕТІ́ТИ, ечу́, ети́ш, док.» and
    ВТС as «дава́ти даю, …; недок., дати, дам, …; док.». The first head is the article head;
    each later head is the word printed right after the previous aspect label.
    """
    text = source["article_text"]
    start, end = header_span
    first = re.match(r"\s*(" + HEAD_WORD + r")", text[start:end])
    labels = list(ASPECT_LABEL.finditer(text, start, end))
    if not first or not labels:
        return []
    out = [
        {
            "head": _head_key(first.group(1)),
            "aspect": "imperf" if labels[0].group(1) == "недок" else "perf",
            "locator": _locator(source, start + first.start(1), labels[0].end()),
        }
    ]
    for previous, label in itertools.pairwise(labels):
        nxt = re.match(r",\s*(" + HEAD_WORD + r")\s*,", text[previous.end() : label.start()])
        if nxt:
            head_start = previous.end() + nxt.start(1)
            out.append(
                {
                    "head": _head_key(nxt.group(1)),
                    "aspect": "imperf" if label.group(1) == "недок" else "perf",
                    "locator": _locator(source, head_start, label.end()),
                }
            )
    return out


def aspect_references(source: dict[str, Any], span: list[int]) -> list[dict[str, Any]]:
    """«Док. до писа́ти» style references inside the selected partition."""
    text = source["article_text"]
    return [
        {"target": _head_key(m.group(1)), "locator": _locator(source, m.start(), m.end())}
        for m in ASPECT_REFERENCE.finditer(text, span[0], span[1])
    ]


def redirect_target(source: dict[str, Any]) -> str | None:
    """A whole article that only says «X див. Y.» names its target Y."""
    match = REDIRECT_RAW.match(source["article_text"])
    return _head_key(match.group(1)) if match else None
