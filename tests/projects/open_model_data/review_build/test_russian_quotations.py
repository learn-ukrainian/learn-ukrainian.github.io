"""Tests for review_build Russian-quotation span marking and overlap filtering."""

from __future__ import annotations

import json
import re

import pytest

from scripts.projects.open_model_data.review_build.contract import canonical, digest
from scripts.projects.open_model_data.review_build.russian_quotations import (
    MASK_MODERN_UKRAINIAN_POLICY,
    QUOTED_RUSSIAN_ROLE,
    RussianQuotationSpan,
    find_russian_quotations,
    mark_russian_quotations,
    overlaps_russian_quotation,
)


@pytest.mark.parametrize(
    ("open_q", "close_q", "delimiter"),
    [
        ("«", "»", "«»"),
        ('"', '"', '""'),
        ("„", "“", "„“"),
        ("“", "”", "“”"),
    ],
)
def test_mixed_ukrainian_passage_marks_exact_russian_quotation_offsets_without_text_leak(
    open_q: str,
    close_q: str,
    delimiter: str,
) -> None:
    """Defect: wrong offsets, missing policy/role, or raw quote text leaking into provenance metadata."""
    prefix = "У підручнику наведено цитату: "
    quoted = f"{open_q}Это был прямой ответ{close_q}"
    suffix = ", а далі пояснено український контекст."
    text = prefix + quoted + suffix
    original_snapshot = str(text)

    spans = find_russian_quotations(text)
    assert text == original_snapshot
    assert len(spans) == 1
    span = spans[0]
    assert (span.start, span.end) == (len(prefix), len(prefix) + len(quoted))
    assert text[span.start : span.end] == quoted
    assert span.delimiter == delimiter
    assert span.role == QUOTED_RUSSIAN_ROLE == "quoted_russian"
    assert span.policy == MASK_MODERN_UKRAINIAN_POLICY == "mask_from_modern_ukrainian_loss"
    assert {"ru_letter_e", "ru_letter_yery"} <= set(span.markers)

    metadata = mark_russian_quotations(text)
    assert len(metadata) == 1
    entry = metadata[0]
    assert set(entry) == {"start", "end", "delimiter", "role", "policy", "markers", "span_sha256"}
    assert entry["start"] == span.start
    assert entry["end"] == span.end
    assert entry["delimiter"] == delimiter
    assert entry["role"] == "quoted_russian"
    assert entry["policy"] == "mask_from_modern_ukrainian_loss"
    assert entry["span_sha256"] == digest(quoted.encode("utf-8"))

    serialized = canonical(metadata).decode("utf-8")
    assert "Это" not in serialized
    assert "ответ" not in serialized
    assert not re.search(r"[\u0400-\u052f]", serialized)
    assert json.loads(serialized) == metadata


def test_pure_ukrainian_quotations_produce_zero_false_positives() -> None:
    """Defect: authentic Ukrainian quotes with і/ї/є/ґ or apostrophes are misclassified as quoted Russian."""
    text = (
        "Автор пише: «Українська сім'я береже рідну мову і з'їзд єднає громаду». "
        'У примітці зазначено: "Ґанок, їжак, єдність і м\'ята — питомі слова". '
        "Далі цитата: „Слава нашому народу, мамо!“ і “Пам'ять поколінь живе”."
    )
    assert find_russian_quotations(text) == ()
    assert mark_russian_quotations(text) == []


def test_historical_oes_disclaimers_and_proper_names_are_not_misclassified() -> None:
    """Defect: Old East Slavic spelling, single-letter mentions, or quoted proper names trigger false positives."""
    text = (
        "У хроніці читаємо: «Повѣсть временныхъ лѣтъ» та «Се градъ великий». "
        "У розділі про графіку пояснено знак «ъ» і літеру «ы». "
        "В огляді згадано імена «Гёте», «Фёдор Достоевский», «С. Фёдоров» і «Эрмитаж». "
        "Також згадано змішане пояснення: «Українське слово сыр має інакше написання»."
    )
    assert find_russian_quotations(text) == ()


def test_corroborated_russian_markers_without_russian_only_letters_are_detected() -> None:
    """Defect: Russian quotation lacking ы/э/ё/ъ is missed despite corroborated Russian-only orthography."""
    text = "У документі зафіксовано фразу: «Если здесь ничего больше не сказали, почему сегодня тихо»."
    spans = find_russian_quotations(text)
    assert len(spans) == 1
    assert text[spans[0].start : spans[0].end] == "«Если здесь ничего больше не сказали, почему сегодня тихо»"
    assert spans[0].markers == ("ru_corroborated_orthography",)


def test_overlaps_russian_quotation_distinguishes_inside_partial_and_surrounding_ukrainian_spans() -> None:
    """Defect: overlap predicate either fails to mask overlapping spans or wrongly masks adjacent Ukrainian text."""
    prefix = "Український вступ: "
    quoted = "«Это не был ответ»"
    suffix = " — так коментує автор."
    text = prefix + quoted + suffix
    marks = find_russian_quotations(text)
    assert len(marks) == 1
    q_start, q_end = marks[0].start, marks[0].end

    # Surrounding Ukrainian spans before and after (including exact touching boundaries) do not overlap.
    assert overlaps_russian_quotation((0, q_start), marks) is False
    assert overlaps_russian_quotation((0, q_start - 1), marks) is False
    assert overlaps_russian_quotation((q_end, len(text)), marks) is False
    assert overlaps_russian_quotation((q_end + 1, len(text)), marks) is False

    # Spans inside, equal to, containing, or partially overlapping the quoted Russian span return True.
    assert overlaps_russian_quotation((q_start, q_end), marks) is True
    assert overlaps_russian_quotation((q_start + 1, q_end - 1), marks) is True
    assert overlaps_russian_quotation((q_start - 3, q_start + 1), marks) is True
    assert overlaps_russian_quotation((q_end - 1, q_end + 3), marks) is True
    assert overlaps_russian_quotation((0, len(text)), marks) is True

    # Non-quoted_russian role marks do not trigger overlap.
    other_mark = (RussianQuotationSpan(start=q_start, end=q_end, delimiter="«»", role="other_language"),)
    assert overlaps_russian_quotation((q_start, q_end), other_mark) is False


@pytest.mark.parametrize(
    "bad_span",
    [
        (-1, 5),
        (5, 5),
        (6, 5),
        (True, 5),
        (0, False),
        (0, 1, 2),
    ],
)
def test_overlaps_russian_quotation_rejects_invalid_span_offsets(bad_span: object) -> None:
    """Defect: invalid or inverted span offsets silently bypass validation instead of raising ValueError."""
    marks = (RussianQuotationSpan(start=0, end=5, delimiter="«»"),)
    with pytest.raises(ValueError):
        overlaps_russian_quotation(bad_span, marks)  # type: ignore[arg-type]


def test_multi_quote_nested_empty_and_uppercase_cyrillic_edge_cases() -> None:
    """Defect: nested quotes overlap, uppercase Ы/Э/Ё/Ъ are missed, or empty/multi-quote passages break sorting."""
    text = (
        'Порожні лапки «» "" „“ “”. '
        "Вкладена українська рамка: «Він сказав: „Это был ответ“». "
        "Вкладена російська рамка: «Это был «объект» в тексте». "
        'Верхній регістр: "МЫ ПОЁМ ЭТО ОБЪЯВЛЕНИЕ".'
    )
    spans = find_russian_quotations(text)
    extracted = [text[s.start : s.end] for s in spans]
    assert extracted == [
        "„Это был ответ“",
        "«Это был «объект» в тексте»",
        '"МЫ ПОЁМ ЭТО ОБЪЯВЛЕНИЕ"',
    ]
    # Returned spans are strictly sorted and non-overlapping.
    assert all(spans[i].end <= spans[i + 1].start for i in range(len(spans) - 1))
    # Uppercase Ы/Э/Ё/Ъ all register their exact symbolic markers.
    assert spans[2].markers == (
        "ru_letter_e",
        "ru_letter_hard_sign",
        "ru_letter_io",
        "ru_letter_yery",
    )


def test_unmatched_and_pathological_quotes_complete_linearly_without_backtracking() -> None:
    """Defect: unmatched or deeply repeated quotes cause catastrophic backtracking or lose valid later quotes."""
    unmatched = 'Незакрита « лапка і ще " одна, а далі «Это был ответ» та зайва » і “ без пари.'
    spans = find_russian_quotations(unmatched)
    assert [unmatched[s.start : s.end] for s in spans] == ["«Это был ответ»"]

    pathological = ("«" * 4000) + "Это был ответ" + ("»" * 4000) + ('"' * 4000)
    deep_spans = find_russian_quotations(pathological)
    assert len(deep_spans) == 1
    assert pathological[deep_spans[0].start : deep_spans[0].end] == "«Это был ответ»"


def test_nfd_decomposed_io_preserves_original_offsets_without_rewriting() -> None:
    """Defect: NFD combining diaeresis misses ё detection or shifts returned Unicode offsets."""
    prefix = "Цитата: "
    quoted = "«Он пое\u0308т тихо»"
    text = prefix + quoted + "."
    spans = find_russian_quotations(text)
    assert len(spans) == 1
    assert (spans[0].start, spans[0].end) == (len(prefix), len(prefix) + len(quoted))
    assert text[spans[0].start : spans[0].end] == quoted
    assert spans[0].markers == ("ru_letter_io",)
