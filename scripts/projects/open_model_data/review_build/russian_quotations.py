"""Russian-quotation span marking for authentic Ukrainian sources in review_build.

Russian quotations embedded inside authentic Ukrainian texts are preserved
byte-for-byte intact and marked with exact Unicode character offsets and
text-free provenance metadata so downstream components (such as C9) can keep
the Ukrainian source while withholding or masking Ukrainian-norm teaching spans
that overlap a ``quoted_russian`` span.

Terminology aligns with ``scripts/projects/open_model_data/language_contact_detector.py``:
- category: ``russian_quotation``
- role: ``quoted_russian``
- policy: ``mask_from_modern_ukrainian_loss``
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from .contract import digest

RUSSIAN_QUOTATION_CATEGORY = "russian_quotation"
QUOTED_RUSSIAN_ROLE = "quoted_russian"
MASK_MODERN_UKRAINIAN_POLICY = "mask_from_modern_ukrainian_loss"

QUOTE_PAIRS: dict[str, str] = {
    "«": "»",
    "„": "“",
    '"': '"',
    "“": "”",
}

_UKRAINIAN_SPECIFIC_RE = re.compile(r"[іїєґ]", re.IGNORECASE)
_HISTORICAL_CYRILLIC_RE = re.compile(r"[ѣѥѧѩѫѭѳѵѯѱѡѕѿѹꙋ]", re.IGNORECASE)
_CYRILLIC_WORD_RE = re.compile(r"[\u0400-\u052f]+")

# Unambiguous modern Russian function/adverbial forms absent from VESUM and
# Ukrainian heritage headwords; at least two distinct forms are required when
# no Russian-only Cyrillic letter (ы/э/ё/medial ъ) appears inside the quote.
_RUSSIAN_ONLY_LEXICAL_MARKERS: frozenset[str] = frozenset(
    {
        "больше",
        "если",
        "здесь",
        "ничего",
        "очень",
        "почему",
        "сегодня",
        "сейчас",
        "теперь",
        "только",
        "хорошо",
        "что",
        "чтобы",
    }
)


@dataclass(frozen=True)
class RussianQuotationSpan:
    """Exact character span and policy metadata for one quoted Russian segment."""

    start: int
    end: int
    delimiter: str
    role: str = QUOTED_RUSSIAN_ROLE
    policy: str = MASK_MODERN_UKRAINIAN_POLICY
    markers: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if type(self.start) is not int or type(self.end) is not int or not (0 <= self.start < self.end):
            raise ValueError(f"invalid quotation span offsets: ({self.start!r}, {self.end!r})")


def _extract_quote_spans(text: str) -> list[tuple[int, int, str]]:
    """Extract matched quote spans in O(len(text)) time without backtracking.

    Returned offsets ``(start, end)`` cover the entire quoted span including its
    opening and closing delimiter characters.  Unmatched openers or closers are
    ignored safely.
    """
    stack: list[tuple[str, str, int]] = []
    closer_counts: dict[str, int] = {}
    spans: list[tuple[int, int, str]] = []

    for index, char in enumerate(text):
        if closer_counts.get(char, 0) > 0:
            while stack:
                opener, closer, open_index = stack.pop()
                closer_counts[closer] -= 1
                if closer == char:
                    spans.append((open_index, index + 1, opener + closer))
                    break
            continue
        expected_closer = QUOTE_PAIRS.get(char)
        if expected_closer is not None:
            stack.append((char, expected_closer, index))
            closer_counts[expected_closer] = closer_counts.get(expected_closer, 0) + 1

    spans.sort(key=lambda item: (item[0], -item[1]))
    return spans


def _is_proper_name_token(word: str) -> bool:
    """Return True for a Titlecase proper-name token or single uppercase initial."""
    if len(word) == 1:
        return word.isupper()
    return word[0].isupper() and any(ch.islower() for ch in word[1:])


def _positive_russian_markers(words: Sequence[str]) -> set[str]:
    """Collect symbolic ASCII marker codes for positive Russian orthographic evidence."""
    markers: set[str] = set()
    lexical_hits: set[str] = set()

    for word in words:
        lowered = word.casefold()
        if "ы" in lowered:
            markers.add("ru_letter_yery")
        if "э" in lowered:
            markers.add("ru_letter_e")
        if "ё" in lowered:
            markers.add("ru_letter_io")
        # Modern Russian uses ъ only word-medially; word-final ъ marks
        # pre-1918 / Old East Slavic orthography and must not trigger alone.
        if "ъ" in lowered[1:-1]:
            markers.add("ru_letter_hard_sign")
        if lowered in _RUSSIAN_ONLY_LEXICAL_MARKERS:
            lexical_hits.add(lowered)

    if len(lexical_hits) >= 2:
        markers.add("ru_corroborated_orthography")
    return markers


def _own_inner_text(text: str, start: int, end: int, children: Sequence[tuple[int, int]]) -> str:
    """Return quote interior text excluding nested child quote spans."""
    cursor = start + 1
    inner_end = end - 1
    if not children:
        return text[cursor:inner_end]
    parts: list[str] = []
    for child_start, child_end in children:
        if child_start > cursor:
            parts.append(text[cursor:child_start])
        parts.append(" ")
        cursor = max(cursor, child_end)
    if cursor < inner_end:
        parts.append(text[cursor:inner_end])
    return "".join(parts)


def find_russian_quotations(text: str) -> tuple[RussianQuotationSpan, ...]:
    """Find non-overlapping, sorted ``quoted_russian`` spans in ``text``.

    ``text`` is never modified, stripped, or rewritten.  Each returned span has
    exact Unicode character offsets ``(start, end)`` covering the quoted span
    (including delimiters) and carries positive ASCII orthographic markers.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, got {type(text).__name__}")
    if not text:
        return ()

    raw_spans = _extract_quote_spans(text)
    if not raw_spans:
        return ()

    # Raw spans form a laminar tree ordered by (start, -end). Build direct
    # child links in O(K) so every source character is classified once.
    child_indices: list[list[int]] = [[] for _ in raw_spans]
    ancestors: list[int] = []
    for idx, (start, _end, _delimiter) in enumerate(raw_spans):
        while ancestors and raw_spans[ancestors[-1]][1] <= start:
            ancestors.pop()
        if ancestors:
            child_indices[ancestors[-1]].append(idx)
        ancestors.append(idx)

    count = len(raw_spans)
    has_uk = [False] * count
    has_hist = [False] * count
    has_word_ge2 = [False] * count
    all_proper = [True] * count
    all_markers: list[set[str]] = [set() for _ in range(count)]
    candidates: list[RussianQuotationSpan] = []

    for idx in range(count - 1, -1, -1):
        start, end, delimiter = raw_spans[idx]
        children = child_indices[idx]
        child_bounds = [(raw_spans[c][0], raw_spans[c][1]) for c in children]
        own_inner = _own_inner_text(text, start, end, child_bounds)
        own_nfc = unicodedata.normalize("NFC", own_inner)

        uk_here = bool(_UKRAINIAN_SPECIFIC_RE.search(own_nfc)) or any(has_uk[c] for c in children)
        hist_here = bool(_HISTORICAL_CYRILLIC_RE.search(own_nfc)) or any(has_hist[c] for c in children)
        has_uk[idx] = uk_here
        has_hist[idx] = hist_here

        own_words = _CYRILLIC_WORD_RE.findall(own_nfc)
        own_ge2 = any(len(word) >= 2 for word in own_words)
        has_word_ge2[idx] = own_ge2 or any(has_word_ge2[c] for c in children)

        own_proper = all(_is_proper_name_token(word) for word in own_words)
        proper_here = own_proper and all(all_proper[c] for c in children)
        all_proper[idx] = proper_here

        own_markers = _positive_russian_markers(own_words) if own_ge2 else set()
        merged_markers = set(own_markers)
        for child in children:
            merged_markers.update(all_markers[child])
        all_markers[idx] = merged_markers

        if uk_here or hist_here or not own_markers or proper_here:
            continue

        candidates.append(
            RussianQuotationSpan(
                start=start,
                end=end,
                delimiter=delimiter,
                role=QUOTED_RUSSIAN_ROLE,
                policy=MASK_MODERN_UKRAINIAN_POLICY,
                markers=tuple(sorted(merged_markers)),
            )
        )

    candidates.sort(key=lambda span: (span.start, -span.end))
    kept: list[RussianQuotationSpan] = []
    for span in candidates:
        if not kept or span.start >= kept[-1].end:
            kept.append(span)
    return tuple(kept)


def mark_russian_quotations(text: str) -> list[dict[str, object]]:
    """Return canonical, provenance-ready, text-free metadata dicts for ``text``.

    Zero raw source text is copied into the returned metadata; each marked span
    is fingerprinted with ``review_build.contract.digest`` over its UTF-8 slice.
    """
    return [
        {
            "delimiter": span.delimiter,
            "end": span.end,
            "markers": list(span.markers),
            "policy": span.policy,
            "role": span.role,
            "span_sha256": digest(text[span.start : span.end].encode("utf-8")),
            "start": span.start,
        }
        for span in find_russian_quotations(text)
    ]


def overlaps_russian_quotation(span: tuple[int, int], marks: Sequence[RussianQuotationSpan]) -> bool:
    """Return True iff ``span`` overlaps any ``quoted_russian`` mark in ``marks``.

    Validates that ``span`` is a ``(start, end)`` integer pair with
    ``0 <= start < end``.
    """
    if not isinstance(span, tuple) or len(span) != 2:
        raise ValueError(f"span must be a (start, end) tuple, got {span!r}")
    start, end = span
    if type(start) is not int or type(end) is not int or not (0 <= start < end):
        raise ValueError(f"invalid span offsets: ({start!r}, {end!r}); require 0 <= start < end")
    return any(mark.role == QUOTED_RUSSIAN_ROLE and start < mark.end and mark.start < end for mark in marks)
