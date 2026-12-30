from pathlib import Path

from scripts.a1_course.text import text_faults, unit_faults
from tests.a1_course.test_teaching import page_at


def test_only_the_published_editions_have_a_passage_maximum(tmp_path: Path) -> None:
    """Defect class: a new edition retains the passage maximum or loses the passage minimum."""

    def length_faults(lesson: int, words: int) -> list[str]:
        page = page_at(tmp_path, lesson, f'<p id="main-text">{"я " * words}</p>')
        return [fault.reason for fault in unit_faults(page, 2)]

    assert length_faults(10, 41)
    assert not length_faults(11, 41)
    assert length_faults(11, 14)


def test_the_reader_judges_familiar_ukrainian_directions_in_new_editions(tmp_path: Path) -> None:
    """Defect class: the English-only direction rule blocks a Ukrainian direction in a new edition."""
    body = '<p class="task">Слу́хайте.</p>'
    assert text_faults(page_at(tmp_path, 10, body), 2)
    assert not text_faults(page_at(tmp_path, 16, body), 2)
