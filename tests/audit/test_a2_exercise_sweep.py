"""Tests for scripts/audit/a2_exercise_sweep.py (#12272 AC-01..AC-06).

Every finding kind is tested with both a planted defect (must be reported) and a
clean counterpart (must not be reported), using an isolated SQLite VESUM fixture
and deterministic stress stubs so the suite runs offline in CI without large DBs.
"""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts.audit import a2_exercise_sweep as sweep
from scripts.audit import check_no_internal_ids
from scripts.verification import vesum as vesum_mod

# Small deterministic VESUM fixture rows covering every grammatical check in tests.
VESUM_FIXTURE_ROWS: list[tuple[str, str, str, str]] = [
    ("книга", "книга", "noun", "noun:inanim:f:v_naz"),
    ("книги", "книга", "noun", "noun:inanim:f:v_rod"),
    ("книги", "книга", "noun", "noun:inanim:p:v_naz"),
    ("книгу", "книга", "noun", "noun:inanim:f:v_zna"),
    ("книг", "книга", "noun", "noun:inanim:p:v_rod"),
    ("книгам", "книга", "noun", "noun:inanim:p:v_dav"),
    ("книжки", "книжка", "noun", "noun:inanim:f:v_rod"),
    ("стіл", "стіл", "noun", "noun:inanim:m:v_naz"),
    ("столу", "стіл", "noun", "noun:inanim:m:v_rod"),
    ("новий", "новий", "adj", "adj:m:v_naz"),
    ("нова", "новий", "adj", "adj:f:v_naz"),
    ("нову", "новий", "adj", "adj:f:v_zna"),
    ("брату", "брат", "noun", "noun:anim:m:v_dav"),
    ("братові", "брат", "noun", "noun:anim:m:v_dav"),
    ("брата", "брат", "noun", "noun:anim:m:v_rod"),
    ("Києва", "Київ", "noun", "noun:inanim:m:v_rod:prop:geo"),
    ("Києву", "Київ", "noun", "noun:inanim:m:v_dav:prop:geo"),
    ("Києву", "Київ", "noun", "noun:inanim:m:v_mis:prop:geo"),
    ("Тарас", "Тарас", "noun", "noun:anim:m:v_naz:prop:fname"),
    ("читав", "читати", "verb", "verb:imperf:past:m"),
    ("читаю", "читати", "verb", "verb:imperf:pres:s:1"),
    ("прочитав", "прочитати", "verb", "verb:perf:past:m"),
    ("студентка", "студентка", "noun", "noun:anim:f:v_naz"),
    ("замок", "замок", "noun", "noun:inanim:m:v_naz"),
    ("діалог", "діалог", "noun", "noun:inanim:m:v_naz"),
    ("джерело", "джерело", "noun", "noun:inanim:n:v_naz"),
    ("школа", "школа", "noun", "noun:inanim:f:v_naz"),
    ("школі", "школа", "noun", "noun:inanim:f:v_mis"),
    ("року", "рік", "noun", "noun:inanim:m:v_rod"),
    ("зелений", "зелений", "adj", "adj:m:v_naz"),
    ("я", "я", "noun", "noun:anim:s:v_naz:pron:pers:1"),
    ("у", "у", "prep", "prep"),
    ("в", "в", "prep", "prep"),
    ("без", "без", "prep", "prep"),
    ("до", "до", "prep", "prep"),
    ("на", "на", "prep", "prep"),
    ("і", "і", "conj", "conj:coord"),
    ("й", "й", "conj", "conj:coord"),
    ("та", "та", "conj", "conj:coord"),
    ("це", "це", "part", "part"),
    ("мене", "я", "noun", "noun:anim:s:v_rod:pron:pers:1"),
    ("обід", "обід", "noun", "noun:inanim:m:v_naz"),
    ("вона", "вона", "noun", "noun:anim:f:v_naz:pron:pers:3"),
    ("зайнята", "зайнятий", "adj", "adj:f:v_naz"),
    ("шостої", "шостий", "adj", "adj:f:v_rod:numr"),
    ("котрої", "котрий", "adj", "adj:f:v_rod:pron:int"),
    ("напрямку", "напрямок", "noun", "noun:inanim:m:v_rod"),
    ("знахідний", "знахідний", "adj", "adj:m:v_naz"),
    ("відмінок", "відмінок", "noun", "noun:inanim:m:v_naz"),
    ("не", "не", "part", "part"),
    ("пишіть", "писати", "verb", "verb:imperf:impr:p:2"),
    ("багато", "багато", "adv", "adv"),
    ("вдома", "вдома", "adv", "adv"),
    ("учора", "учора", "adv", "adv"),
    ("презентацію", "презентація", "noun", "noun:inanim:f:v_zna"),
    ("називний", "називний", "adj", "adj:m:v_naz"),
    ("відповідає", "відповідати", "verb", "verb:imperf:pres:s:3"),
    ("питання", "питання", "noun", "noun:inanim:n:v_zna"),
    ("хто", "хто", "noun", "noun:anim:m:v_naz:pron:int"),
    ("що", "що", "noun", "noun:inanim:n:v_naz:pron:int"),
    ("оберіть", "обрати", "verb", "verb:perf:impr:p:2"),
    ("відповідь", "відповідь", "noun", "noun:inanim:f:v_zna"),
    ("ви", "ви", "noun", "noun:anim:p:v_naz:pron:pers:2"),
    ("робили", "робити", "verb", "verb:imperf:past:p"),
    ("мама", "мама", "noun", "noun:anim:f:v_naz"),
    ("пішов", "піти", "verb", "verb:perf:past:m"),
    ("тест", "тест", "noun", "noun:inanim:m:v_naz"),
    ("слово", "слово", "noun", "noun:inanim:n:v_naz"),
    ("переносьте", "переносити", "verb", "verb:imperf:impr:p:2"),
    ("друзям", "друг", "noun", "noun:anim:p:v_dav"),
    ("чисто", "чисто", "adv", "adv"),
    ("речення", "речення", "noun", "noun:inanim:n:v_naz"),
    ("правило", "правило", "noun", "noun:inanim:n:v_zna"),
    ("слова", "слово", "noun", "noun:inanim:p:v_naz"),
    ("хибна", "хибний", "adj", "adj:f:v_naz"),
    ("форма", "форма", "noun", "noun:inanim:f:v_naz"),
    ("сьогодні", "сьогодні", "adv", "adv"),
    ("читає", "читати", "verb", "verb:imperf:pres:s:3"),
    ("міст", "міст", "noun", "noun:inanim:m:v_naz"),
    ("міст", "місто", "noun", "noun:inanim:p:v_rod"),
    ("склади", "склад", "noun", "noun:inanim:p:v_naz"),
]


@pytest.fixture()
def vesum_db(tmp_path: Path) -> Iterator[Path]:
    """Create a tiny read-only-compatible VESUM SQLite fixture."""
    db = tmp_path / "vesum.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE forms (word_form TEXT, lemma TEXT, pos TEXT, tags TEXT)")
    conn.executemany("INSERT INTO forms VALUES (?, ?, ?, ?)", VESUM_FIXTURE_ROWS)
    conn.commit()
    conn.close()
    yield db
    vesum_mod.close_vesum_conn()


def _write_module(
    root: Path,
    slug: str,
    activities: dict[str, Any],
    *,
    module_md: str = "# Тест\n\nЯ читаю нову книгу.\n",
    plan: dict[str, Any] | None = None,
) -> None:
    mod_dir = root / "a2" / slug
    mod_dir.mkdir(parents=True, exist_ok=True)
    (mod_dir / "activities.yaml").write_text(yaml.safe_dump(activities, allow_unicode=True, sort_keys=False), encoding="utf-8")
    if module_md is not None:
        (mod_dir / "module.md").write_text(module_md, encoding="utf-8")
    if plan is not None:
        plan_dir = root / "plans" / "a2"
        plan_dir.mkdir(parents=True, exist_ok=True)
        (plan_dir / f"{slug}.yaml").write_text(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _stub_stress(monkeypatch: pytest.MonkeyPatch) -> None:
    """Deterministic ULIF-like stress stub so stress tests run offline in CI."""
    table = {
        "студентка": {"status": "ok", "stress_source": "ulif", "matches": [{"stressed_form": "студе́нтка", "vowel_indices": [4]}]},
        "замок": {
            "status": "ambiguous",
            "stress_source": "ulif",
            "matches": [
                {"stressed_form": "за́мок", "vowel_indices": [1]},
                {"stressed_form": "замо́к", "vowel_indices": [3]},
            ],
        },
        "обід": {
            "status": "ambiguous",
            "stress_source": "ulif",
            "matches": [
                {"stressed_form": "о́бід", "vowel_indices": [0]},
                {"stressed_form": "обі́д", "vowel_indices": [2]},
            ],
        },
    }

    def fake_verify_stress(word: str, *_args: Any, **_kwargs: Any) -> dict[str, Any]:
        bare = sweep._strip_stress(word).lower()
        return table.get(bare, {"status": "pending", "stress_source": "pending", "matches": []})

    monkeypatch.setattr(sweep, "verify_stress", fake_verify_stress)


# ---------------------------------------------------------------------------
# AC-03: Planted mistake + clean control for every finding kind
# ---------------------------------------------------------------------------


def test_answer_not_in_choices_planted_and_clean(tmp_path: Path, vesum_db: Path) -> None:
    """Fails when missing/unselectable answers in fill-in, quiz, EC, MTW, unjumble, order, or odd-one-out are missed or falsely flagged."""
    _write_module(
        tmp_path,
        "dirty",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Пропуск",
                    "items": [{"sentence": "Я читаю ___.", "answer": "книгу", "options": ["книга", "книги"]}],
                },
                {
                    "type": "quiz",
                    "title": "Тест",
                    "items": [{"question": "Яке слово?", "options": ["книга", "стіл"], "correct": 5}],
                },
                {
                    "type": "error-correction",
                    "title": "Виправ",
                    "items": [
                        {
                            "sentence": "Я читаю книга.",
                            "error": "немає коми",
                            "correction": "книгу",
                            "options": ["книгу", "книги"],
                        },
                        {
                            "sentence": "Я читаю книга.",
                            "error": "книга",
                            "correction": "книгу",
                            "options": ["стіл", "книги"],
                        },
                    ],
                },
                {
                    "type": "mark-the-words",
                    "title": "Познач",
                    "text": "Я читаю книгу.",
                    "targets": ["стіл"],
                },
                {
                    "type": "unjumble",
                    "title": "Склади",
                    "items": [{"words": ["Я", "читаю", "стіл"], "answer": "Я читаю книгу."}],
                },
                {
                    "type": "order",
                    "title": "Порядок",
                    "items": ["Я читаю книгу.", "Вона читаю книгу."],
                    "correct_order": [0, 2],
                },
                {
                    "type": "odd-one-out",
                    "title": "Зайве",
                    "items": [{"words": ["книга", "стіл"], "correct": 9}],
                },
                {
                    "type": "true-false",
                    "title": "Правда",
                    "items": [{"statement": "Я читаю книгу.", "correct": "yes"}],
                },
            ]
        },
        plan={"title": "Тест"},
    )
    _write_module(
        tmp_path,
        "clean",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Пропуск",
                    "items": [{"sentence": "Я читаю ___.", "answer": "книгу", "options": ["книгу", "книги"]}],
                },
                {
                    "type": "quiz",
                    "title": "Тест",
                    "items": [{"question": "Яке слово?", "options": ["книга", "стіл"], "correct": 0}],
                },
                {
                    "type": "error-correction",
                    "title": "Виправ",
                    "items": [
                        {
                            "sentence": "Я читаю книга.",
                            "error": "книга",
                            "correction": "книгу",
                            "options": ["Я читаю книгу.", "Я читаю книги."],
                        }
                    ],
                },
                {
                    "type": "mark-the-words",
                    "title": "Познач",
                    "text": "Я читаю книгу.",
                    "targets": ["книгу"],
                },
                {
                    "type": "unjumble",
                    "title": "Склади",
                    "items": [{"words": ["Я", "читаю", "книгу"], "answer": "Я читаю книгу."}],
                },
                {
                    "type": "order",
                    "title": "Порядок",
                    "items": ["Я читаю книгу.", "Я читаю стіл."],
                    "correct_order": [0, 1],
                },
                {
                    "type": "odd-one-out",
                    "title": "Зайве",
                    "items": [{"words": ["книга", "стіл"], "correct": 1}],
                },
                {
                    "type": "true-false",
                    "title": "Правда",
                    "items": [{"statement": "Я читаю книгу.", "correct": True}],
                },
            ]
        },
        plan={"title": "Тест"},
    )

    res = sweep.run_sweep(tmp_path, vesum_db=vesum_db, enable_stress=False)
    dirty_hits = [f for f in res.findings if f.module == "dirty" and f.kind == "answer_not_in_choices"]
    clean_hits = [f for f in res.findings if f.module == "clean" and f.kind == "answer_not_in_choices"]
    assert len(dirty_hits) == 9
    assert clean_hits == []


def test_multiple_correct_answers_planted_and_clean(tmp_path: Path, vesum_db: Path) -> None:
    """Fails when two-right-answer defects (2 correct quiz opts, duplicate opts, ambiguous duplicate-left match-up, cross-group item, or dual-valid VESUM case variants) are missed, or when solvable repeated-right match-up pairs false-alarm."""
    _write_module(
        tmp_path,
        "dirty",
        {
            "inline": [
                {
                    "type": "quiz",
                    "title": "Дві відповіді",
                    "items": [
                        {
                            "prompt": "Оберіть слово.",
                            "options": [
                                {"text": "книга", "correct": True},
                                {"text": "стіл", "correct": True},
                            ],
                        }
                    ],
                },
                {
                    "type": "fill-in",
                    "title": "Давальний відмінок",
                    "instruction": "Оберіть форму давального відмінка.",
                    "items": [
                        {"sentence": "Я читаю ___.", "answer": "братові", "options": ["братові", "брату", "брата"]},
                        {"sentence": "Це ___.", "answer": "книга", "options": ["книга", "книга"]},
                    ],
                },
                {
                    "type": "match-up",
                    "title": "Пари",
                    "pairs": [
                        {"left": "книга", "right": "нова"},
                        {"left": "книга", "right": "новий"},
                    ],
                },
                {
                    "type": "group-sort",
                    "title": "Групи",
                    "groups": [
                        {"label": "Група 1", "items": ["книга"]},
                        {"label": "Група 2", "items": ["книга"]},
                    ],
                },
            ]
        },
        plan={"title": "Тест"},
    )
    _write_module(
        tmp_path,
        "clean",
        {
            "inline": [
                {
                    "type": "quiz",
                    "title": "Одна відповідь",
                    "items": [
                        {
                            "prompt": "Оберіть слово.",
                            "options": [
                                {"text": "книга", "correct": True},
                                {"text": "стіл", "correct": False},
                            ],
                        }
                    ],
                },
                {
                    "type": "fill-in",
                    "title": "Давальний відмінок",
                    "instruction": "Оберіть форму давального відмінка.",
                    "items": [{"sentence": "Я читаю ___.", "answer": "братові", "options": ["братові", "брата"]}],
                },
                {
                    "type": "match-up",
                    "title": "Пари (повтор праворуч валідний у MatchUp.tsx)",
                    "pairs": [
                        {"left": "книга", "right": "що"},
                        {"left": "стіл", "right": "що"},
                    ],
                },
                {
                    "type": "group-sort",
                    "title": "Групи",
                    "groups": [
                        {"label": "Група 1", "items": ["книга"]},
                        {"label": "Група 2", "items": ["стіл"]},
                    ],
                },
            ]
        },
        plan={"title": "Тест"},
    )

    res = sweep.run_sweep(tmp_path, vesum_db=vesum_db, enable_stress=False)
    dirty_hits = [f for f in res.findings if f.module == "dirty" and f.kind == "multiple_correct_answers"]
    clean_hits = [f for f in res.findings if f.module == "clean" and f.kind == "multiple_correct_answers"]
    assert len(dirty_hits) == 5
    assert clean_hits == []


def test_task_contradiction_planted_and_clean(tmp_path: Path, vesum_db: Path) -> None:
    """Fails when case, number, gender, or aspect contradictions against VESUM (including plan examples like Києву as genitive) are missed or falsely flagged."""
    _write_module(
        tmp_path,
        "dirty",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Речення",
                    "items": [
                        {"sentence": "Я без ___.", "answer": "книга", "options": ["книга", "книги"]},
                        {"sentence": "Це ___ книга.", "answer": "новий", "options": ["новий", "нова"]},
                    ],
                },
                {
                    "type": "fill-in",
                    "title": "Множина",
                    "instruction": "Оберіть форму множини.",
                    "items": [{"sentence": "Це ___.", "answer": "стіл", "options": ["стіл", "книги"]}],
                },
                {
                    "type": "fill-in",
                    "title": "Жіночий рід",
                    "instruction": "Оберіть слово жіночого роду.",
                    "items": [{"sentence": "Це ___.", "answer": "стіл", "options": ["стіл", "книга"]}],
                },
                {
                    "type": "quiz",
                    "title": "Число і рід",
                    "items": [
                        {"question": "Оберіть форму множини.", "options": ["стіл", "книги"], "correct": 0},
                        {"question": "Оберіть слово жіночого роду.", "options": ["стіл", "книга"], "correct": 0},
                        {"question": "Яке число має «стіл»?", "options": ["множина", "однина"], "correct": 0},
                    ],
                },
                {
                    "type": "group-sort",
                    "title": "Сортування",
                    "groups": [
                        {"label": "доконаний вид", "items": ["читав"]},
                        {"label": "чоловічий рід", "items": ["книга"]},
                        {"label": "множина", "items": ["стіл"]},
                    ],
                },
            ]
        },
        plan={
            "title": "Родовий",
            "content_outline": [{"section": "Родовий", "points": ["Приклад: Києву (родовий відмінок)."]}],
        },
    )
    _write_module(
        tmp_path,
        "clean",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Речення",
                    "items": [
                        {"sentence": "Я без ___.", "answer": "книги", "options": ["книга", "книги"]},
                        {"sentence": "Це ___ книга.", "answer": "нова", "options": ["новий", "нова"]},
                    ],
                },
                {
                    "type": "fill-in",
                    "title": "Множина",
                    "instruction": "Оберіть форму множини.",
                    "items": [{"sentence": "Це ___.", "answer": "книги", "options": ["стіл", "книги"]}],
                },
                {
                    "type": "fill-in",
                    "title": "Жіночий і середній рід",
                    "instruction": "Оберіть родовий множини.",
                    "items": [{"sentence": "багато ___", "answer": "міст", "options": ["міст", "книга"]}],
                },
                {
                    "type": "quiz",
                    "title": "Число і рід",
                    "items": [
                        {"question": "Оберіть форму множини.", "options": ["стіл", "книги"], "correct": 1},
                        {"question": "Оберіть слово жіночого роду.", "options": ["стіл", "книга"], "correct": 1},
                        {"question": "Яке число має «стіл»?", "options": ["множина", "однина"], "correct": 1},
                    ],
                },
                {
                    "type": "group-sort",
                    "title": "Сортування",
                    "groups": [
                        {"label": "доконаний вид", "items": ["прочитав"]},
                        {"label": "чоловічий рід", "items": ["стіл"]},
                        {"label": "множина", "items": ["книги"]},
                    ],
                },
            ]
        },
        plan={
            "title": "Родовий",
            "content_outline": [
                {
                    "section": "Родовий",
                    "points": [
                        "Приклад: Києва (родовий відмінок).",
                        "Формула напрямку (в/на + знахідний відмінок).",
                    ],
                }
            ],
        },
    )

    res = sweep.run_sweep(tmp_path, vesum_db=vesum_db, enable_stress=False)
    dirty_hits = [f for f in res.findings if f.module == "dirty" and f.kind == "task_contradiction"]
    clean_hits = [f for f in res.findings if f.module == "clean" and f.kind == "task_contradiction"]
    assert len(dirty_hits) >= 11
    assert clean_hits == []


def test_unknown_word_and_distractor_planted_and_clean(tmp_path: Path, vesum_db: Path) -> None:
    """Fails when non-VESUM words (including Pravopys §35 hyphenated міні- and invented distractors) are missed, or when names/syllables/deliberate negatives false-alarm."""
    _write_module(
        tmp_path,
        "dirty",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Слова",
                    "items": [
                        {"sentence": "Не ___ правило.", "answer": "переносіть", "options": ["переносіть", "книгів"]},
                    ],
                }
            ]
        },
        module_md="# Міні-діалог\n\nЯ читаю книгу.\n",
        plan={"title": "Тест", "objectives": ["Учень знає форму пю."]},
    )
    _write_module(
        tmp_path,
        "clean",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Слова",
                    "items": [
                        {"sentence": "Не ___ правило.", "answer": "переносьте", "options": ["переносьте", "книг"]},
                    ],
                },
                {
                    "type": "true-false",
                    "title": "Хибна форма",
                    "items": [{"statement": "багато книгів", "correct": False}],
                },
            ]
        },
        module_md=(
            "# Мінідіалог\n\n"
            "Сьогодні Доріан читає книгу. Склади: дже-ре-ло.\n"
            "Не пишіть `їздю`. Помилка: ~~книгів~~.\n"
        ),
        plan={"title": "Тест", "objectives": ["Я читаю нову книгу."]},
    )

    res = sweep.run_sweep(tmp_path, vesum_db=vesum_db, enable_stress=False)
    dirty_unk = [f for f in res.findings if f.module == "dirty" and f.kind == "unknown_word"]
    dirty_dist = [f for f in res.findings if f.module == "dirty" and f.kind == "unknown_distractor_word"]
    clean_unk = [f for f in res.findings if f.module == "clean" and f.kind in ("unknown_word", "unknown_distractor_word")]
    assert any("переносіть" in f.text for f in dirty_unk)
    assert any("Міні-діалог" in f.text for f in dirty_unk)
    assert any("пю" in f.text for f in dirty_unk)
    assert any("книгів" in f.text for f in dirty_dist)
    assert clean_unk == []


def test_stress_error_planted_and_clean(tmp_path: Path, vesum_db: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Fails when wrong stress, consonant stress, double stress, sentence shift, or missing contrast stress is missed or falsely flagged."""
    _stub_stress(monkeypatch)
    _write_module(
        tmp_path,
        "dirty",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Наголос",
                    "items": [
                        {"sentence": "Це ___.", "answer": "за́мок", "options": ["за́мок", "замок"]},
                    ],
                }
            ]
        },
        module_md=(
            "Слово студентка\u0301 має помилку.\n"
            "Подвійний наголос: сту\u0301де\u0301нтка.\n"
            "У мене\u0301 є книга.\n"
            "Наголос: о\u0301бід та обід.\n"
        ),
        plan={"title": "Наголос"},
    )
    _write_module(
        tmp_path,
        "clean",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Наголос",
                    "items": [
                        {"sentence": "Це ___.", "answer": "за́мок", "options": ["за́мок", "замо́к"]},
                    ],
                }
            ]
        },
        module_md="Слово студе\u0301нтка правильне. У ме\u0301не є книга. О\u0301бід та обі\u0301д.\n",
        plan={"title": "Наголос"},
    )

    res = sweep.run_sweep(tmp_path, vesum_db=vesum_db, enable_stress=True)
    dirty_hits = [f for f in res.findings if f.module == "dirty" and f.kind == "stress_error"]
    clean_hits = [f for f in res.findings if f.module == "clean" and f.kind == "stress_error"]
    assert len(dirty_hits) >= 5
    assert clean_hits == []


def test_broken_gap_sentence_planted_and_clean(tmp_path: Path, vesum_db: Path) -> None:
    """Fails when multi-blank truncation, duplicated gap words, doubled punctuation, meta-prompts, or unjumble run-ons are missed or falsely flagged."""
    _write_module(
        tmp_path,
        "dirty",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Пропуски",
                    "items": [
                        {
                            "sentence": "Учора я ___ вдома і ___ презентацію.",
                            "answer": "читав / прочитав",
                            "options": ["читав / прочитав"],
                        },
                        {
                            "sentence": "Я в ___ школі.",
                            "answer": "в школі",
                            "options": ["в школі", "школі"],
                        },
                        {
                            "sentence": "Називний відмінок відповідає на питання ___?",
                            "answer": "хто? що?",
                            "options": ["хто? що?", "книга"],
                        },
                        {
                            "sentence": "Що ви робили? Оберіть відповідь -> ___",
                            "answer": "Я читав книгу.",
                            "options": ["Я читав книгу."],
                        },
                    ],
                },
                {
                    "type": "unjumble",
                    "title": "Речення",
                    "items": [
                        {"words": ["Я", "читаю", "Книга", "нова"], "answer": "Я читаю Книга нова."},
                    ],
                },
            ]
        },
        plan={"title": "Тест"},
    )
    _write_module(
        tmp_path,
        "clean",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Пропуски",
                    "items": [
                        {"sentence": "Я читаю ___ книгу.", "answer": "нову", "options": ["нову", "нова"]},
                        {
                            "sentence": "До котрої вона зайнята? Вона зайнята до ___.",
                            "answer": "шостої",
                            "options": ["шостої", "книги"],
                        },
                        {
                            "sentence": "Я читаю ___",
                            "answer": "книгу...",
                            "options": ["книгу...", "стіл"],
                        },
                        {
                            "sentence": "Що це за ___?!",
                            "answer": "книга",
                            "options": ["книга", "стіл"],
                        },
                    ],
                },
                {
                    "type": "unjumble",
                    "title": "Речення",
                    "items": [
                        {"words": ["Мама", "й", "Тарас", "вдома"], "answer": "Мама й Тарас вдома."},
                    ],
                },
            ]
        },
        plan={"title": "Тест"},
    )

    res = sweep.run_sweep(tmp_path, vesum_db=vesum_db, enable_stress=False)
    dirty_hits = [f for f in res.findings if f.module == "dirty" and f.kind == "broken_gap_sentence"]
    clean_hits = [f for f in res.findings if f.module == "clean" and f.kind == "broken_gap_sentence"]
    assert len(dirty_hits) == 5
    assert clean_hits == []


def test_duplicate_item_planted_and_clean(tmp_path: Path, vesum_db: Path) -> None:
    """Fails when intra-activity or cross-activity duplicate items in a module are missed, or when distinct items false-alarm."""
    _write_module(
        tmp_path,
        "dirty",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Вправа 1",
                    "items": [
                        {"sentence": "Я читаю ___ книгу.", "answer": "нову", "options": ["нову", "нова"]},
                        {"sentence": "Я читаю ___ книгу.", "answer": "нову", "options": ["нову", "нова"]},
                    ],
                }
            ],
            "workbook": [
                {
                    "type": "fill-in",
                    "title": "Вправа 2",
                    "items": [
                        {"sentence": "Я читаю ___ книгу.", "answer": "нову", "options": ["нову", "нова"]},
                    ],
                }
            ],
        },
        plan={"title": "Тест"},
    )
    _write_module(
        tmp_path,
        "clean",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Вправа 1",
                    "items": [
                        {"sentence": "багато ___", "answer": "книг", "options": ["книг", "книга"]},
                        {"sentence": "багато ___", "answer": "столу", "options": ["столу", "стіл"]},
                    ],
                }
            ]
        },
        plan={"title": "Тест"},
    )

    res = sweep.run_sweep(tmp_path, vesum_db=vesum_db, enable_stress=False)
    dirty_hits = [f for f in res.findings if f.module == "dirty" and f.kind == "duplicate_item"]
    clean_hits = [f for f in res.findings if f.module == "clean" and f.kind == "duplicate_item"]
    assert len(dirty_hits) == 2
    assert clean_hits == []


def test_latin_in_ukrainian_planted_and_clean(tmp_path: Path, vesum_db: Path) -> None:
    """Fails when ASCII Latin lookalikes, precomposed Latin-1 accents, split letters, or invisible chars inside Ukrainian words are missed or falsely flagged."""
    _write_module(
        tmp_path,
        "dirty",
        {"inline": []},
        module_md="Слово pоку має латинку.\nСлово зел\u00e9ний має Latin-1.\nНевидимий: кни\u00adга.\n",
        plan={"title": "Тест"},
    )
    _write_module(
        tmp_path,
        "clean",
        {"inline": []},
        module_md="Слово року чисте. Слово зеле\u0301ний чисте. Книга чиста.\n",
        plan={"title": "Тест"},
    )

    res = sweep.run_sweep(tmp_path, vesum_db=vesum_db, enable_stress=False)
    dirty_hits = [f for f in res.findings if f.module == "dirty" and f.kind == "latin_in_ukrainian"]
    clean_hits = [f for f in res.findings if f.module == "clean" and f.kind == "latin_in_ukrainian"]
    assert len(dirty_hits) == 3
    assert clean_hits == []


# ---------------------------------------------------------------------------
# AC-01, AC-05, AC-06 & graceful degradation tests
# ---------------------------------------------------------------------------


def test_counts_report_tsv_json_and_repair_order(tmp_path: Path, vesum_db: Path) -> None:
    """Fails when counts, module-by-kind table, TSV/JSON outputs, clean modules, or worst-first repair order are wrong."""
    _write_module(
        tmp_path,
        "mod-clean",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Чисто",
                    "items": [{"sentence": "Я читаю ___.", "answer": "книгу", "options": ["книгу", "книга"]}],
                }
            ]
        },
        plan={"title": "Чисто"},
    )
    _write_module(
        tmp_path,
        "mod-broken",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Зламано",
                    "items": [
                        {"sentence": "Я читаю ___.", "answer": "книгу", "options": ["книга", "стіл"]},
                        {"sentence": "Я ___ і ___.", "answer": "читав / прочитав", "options": ["читав / прочитав"]},
                    ],
                },
                {"type": "essay-response", "title": "Есе", "prompt": "Я читаю книгу."},
            ]
        },
        plan={"title": "Зламано"},
    )

    report_md = tmp_path / "out" / "report.md"
    findings_tsv = tmp_path / "out" / "findings.tsv"
    findings_json = tmp_path / "out" / "findings.json"
    rc = sweep.main(
        [
            "--curriculum-root",
            str(tmp_path),
            "--vesum-db",
            str(vesum_db),
            "--no-stress",
            "--report-md",
            str(report_md),
            "--findings-tsv",
            str(findings_tsv),
            "--findings-json",
            str(findings_json),
            "--fail-on-certain",
        ]
    )
    assert rc == 1
    md = report_md.read_text(encoding="utf-8")
    assert "**Modules checked:** 2" in md
    assert "**Total activities:** 3" in md
    assert "**Total items:** 4" in md
    assert "## Clean Modules (1/2)" in md
    assert "`mod-clean`" in md
    assert "## Proposed Repair Order (Worst First, 1 Modules)" in md
    assert "| 1 | `mod-broken` |" in md

    rows = list(csv.DictReader(io.StringIO(findings_tsv.read_text(encoding="utf-8")), delimiter="\t"))
    assert len(rows) >= 2
    assert set(rows[0].keys()) == {"module", "kind", "tier", "place", "text", "reason", "source"}

    payload = json.loads(findings_json.read_text(encoding="utf-8"))
    assert payload["counts"]["total_activities"] == 3
    assert payload["counts"]["total_items"] == 4
    assert payload["clean_modules"] == ["mod-clean"]
    assert payload["repair_order"][0]["module"] == "mod-broken"


def test_missing_sources_are_reported_honestly(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Fails when missing/corrupt VESUM DB or missing module.md/plan crashes, emits VESUM-dependent false positives, or silently claims clean coverage."""
    _write_module(
        tmp_path,
        "partial",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Пропуск",
                    "items": [{"sentence": "Я читаю ___.", "answer": "книгу", "options": ["книгу", "книга"]}],
                },
                {
                    "type": "unjumble",
                    "title": "Власна назва без ВЕСУМ",
                    "items": [{"words": ["Мама", "й", "Тарас", "вдома"], "answer": "Мама й Тарас вдома."}],
                },
            ]
        },
        module_md=None,  # type: ignore[arg-type]
        plan=None,
    )
    missing_db = tmp_path / "no-such-vesum.db"
    res = sweep.run_sweep(tmp_path, vesum_db=missing_db, enable_stress=False)
    assert not res.vesum_available
    assert res.findings == []
    assert any("VESUM-dependent checks skipped" in line for line in res.not_checked)
    assert any("missing module.md" in line for line in res.not_checked)
    assert any("missing plans/a2/*.yaml" in line for line in res.not_checked)

    # Corrupt non-SQLite VESUM DB must also mark VESUM unavailable cleanly (no sqlite3 traceback).
    corrupt_db = tmp_path / "corrupt-vesum.db"
    corrupt_db.write_bytes(b"not a sqlite database")
    res_corrupt = sweep.run_sweep(tmp_path, vesum_db=corrupt_db, enable_stress=False)
    assert not res_corrupt.vesum_available
    assert res_corrupt.findings == []

    # With --require-dictionaries, missing or corrupt VESUM must fail closed with exit 2.
    rc = sweep.main(["--curriculum-root", str(tmp_path), "--vesum-db", str(missing_db), "--no-stress", "--require-dictionaries"])
    assert rc == 2
    assert "VESUM" in capsys.readouterr().err
    rc_corrupt = sweep.main(["--curriculum-root", str(tmp_path), "--vesum-db", str(corrupt_db), "--no-stress", "--require-dictionaries"])
    assert rc_corrupt == 2
    assert "VESUM" in capsys.readouterr().err

    # Missing curriculum root must fail closed with exit 2.
    rc2 = sweep.main(["--curriculum-root", str(tmp_path / "nonexistent"), "--no-stress"])
    assert rc2 == 2


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo,
        check=True,
        timeout=30,
        capture_output=True,
    )


def test_changed_vs_base_checks_only_modified_a2_modules(
    tmp_path: Path, vesum_db: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Fails when CI --changed-vs-base mode scans untouched modules, misses changed ones, or succeeds on an invalid git ref."""
    curr = tmp_path / "curriculum" / "l2-uk-en"
    _write_module(
        curr,
        "untouched-dirty",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Стара помилка",
                    "items": [{"sentence": "Я читаю ___.", "answer": "книгу", "options": ["книга"]}],
                }
            ]
        },
        plan={"title": "Стара"},
    )
    _write_module(
        curr,
        "edited-clean",
        {
            "inline": [
                {
                    "type": "fill-in",
                    "title": "Чисто",
                    "items": [{"sentence": "Я читаю ___.", "answer": "книгу", "options": ["книгу", "книга"]}],
                }
            ]
        },
        plan={"title": "Чисто"},
    )
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "baseline")

    monkeypatch.setattr(check_no_internal_ids, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(sweep, "PROJECT_ROOT", tmp_path)

    # Nothing changed -> 0 modules checked, exit 0 even though untouched-dirty has an error.
    assert sweep.main(["--curriculum-root", str(curr), "--vesum-db", str(vesum_db), "--no-stress", "--changed-vs-base", "main", "--fail-on-certain"]) == 0
    assert "0 modules checked" in capsys.readouterr().out

    # Modify edited-clean cleanly -> checks only edited-clean, exits 0.
    (curr / "a2" / "edited-clean" / "module.md").write_text("# Тест\n\nЯ читаю книгу.\n", encoding="utf-8")
    assert sweep.main(["--curriculum-root", str(curr), "--vesum-db", str(vesum_db), "--no-stress", "--changed-vs-base", "main", "--fail-on-certain"]) == 0
    out = capsys.readouterr().out
    assert "**Modules checked:** 1" in out
    assert "`edited-clean`" in out
    assert "`untouched-dirty`" not in out

    # Invalid git ref fails closed with exit 2.
    assert sweep.main(["--curriculum-root", str(curr), "--changed-vs-base", "no-such-ref-12272"]) == 2


def test_cli_help_runs_cleanly_as_script() -> None:
    """Fails when scripts/audit/a2_exercise_sweep.py --help fails to import or print CLI help."""
    proc = subprocess.run(
        [sys.executable, str(sweep.PROJECT_ROOT / "scripts/audit/a2_exercise_sweep.py"), "--help"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0
    assert "--changed-vs-base" in proc.stdout
    assert "Exit codes:" in proc.stdout
