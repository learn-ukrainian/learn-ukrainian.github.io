"""Defect-class tests for design v9 §6.A example admission (2026-12-16 rule, synthetic fixtures only)."""

from __future__ import annotations

import sqlite3
from typing import Any

import pytest

from scripts.atlas.a1_v9 import examples, sources

CARD_ID = "wc_py0epqn7swtw"
LINK = "1" * 64
REVIEW_SHA = "a" * 64
SENSE = {"sense_id": "s1", "definition": "Чиста рідина або знайомий предмет."}


class _FakeCursor:
    def __init__(self, row: tuple[Any, ...] | None) -> None:
        self._row = row

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._row


class _FakeReaders:
    """In-memory stand-in for `SourceReaders` supporting all five admitted tables and VESUM/PULS."""

    def __init__(
        self,
        *,
        rows: dict[tuple[str, int], tuple[Any, ...]] | None = None,
        vesum: dict[str, list[dict[str, str]]] | None = None,
        puls: dict[str, str] | None = None,
    ) -> None:
        self._rows = rows or {}
        self._vesum = vesum or {}
        self._puls = puls or {}
        self.sources = self

    def execute(self, sql: str, params: tuple[Any, ...]) -> _FakeCursor:
        row_id = params[0]
        for table in ("textbooks", "sum20_articles", "sum20_mirror_articles", "slovnyk_me_entries", "literary_texts"):
            if f"FROM {table} " in sql:
                return _FakeCursor(self._rows.get((table, row_id)))
        return _FakeCursor(None)

    def analyses(self, word: str) -> list[dict[str, str]]:
        if word in self._vesum:
            return self._vesum[word]
        return [{"lemma": word, "tags": "noun:inanim:m:v_naz"}]

    def puls_level(self, lemma: str) -> str | None:
        return self._puls.get(lemma, "A1")


def _textbook_row(
    row_id: int,
    text: str,
    *,
    grade: str = "2",
    source_file: str = "2-klas-test",
    chunk_id: str = "chunk_1",
) -> tuple[Any, ...]:
    return (row_id, chunk_id, source_file, grade, "Заголовок", "Автор", "Автор", text)


def _approved_pick(
    sentence: str,
    passage: dict[str, Any],
    *,
    sense: dict[str, Any] = SENSE,
    contributor: dict[str, str] | None = None,
    reviewer_model: str = "gpt-6.2-sol",
    pinned_head: str | None = "0" * 40,
    review_sha256: str | None = None,
) -> dict[str, Any]:
    value = examples.review_value(CARD_ID, sentence, passage, sense, LINK)
    review: dict[str, Any] = {
        "id": "review-1",
        "reviewer_model": reviewer_model,
        "verdict": "APPROVE",
        "value_sha256": value,
        "recorded_at": "2026-12-16T00:00:00Z",
    }
    if pinned_head is not None:
        review["pinned_head"] = pinned_head
    if review_sha256 is not None:
        review["review_sha256"] = review_sha256
    return {
        "text": sentence,
        "passage": passage,
        "sense_id": sense["sense_id"],
        "contributor": contributor or {"model": "claude-opus-5-5", "family": "anthropic"},
        "review": review,
    }


def _textbook_passage(row_id: int, chunk: str, sentence: str, *, chunk_id: str = "chunk_1") -> dict[str, Any]:
    start = chunk.index(sentence)
    return {
        "table": "textbooks",
        "id": row_id,
        "chunk_id": chunk_id,
        "source_file": "2-klas-test",
        "chunk_sha256": examples.text_sha256(chunk),
        "span": [start, start + len(sentence)],
    }


def test_ordinary_textbook_page_with_numbered_task_admits_prose_but_refuses_instruction():
    """Defect class: whole-page rejection of ordinary textbook pages that open with a numbered reading instruction."""
    sentence = "У саду ростуть яблуні."
    instruction = "Прочитай текст."
    chunk = f"215. {instruction}\n{sentence}\n"
    readers = _FakeReaders(
        rows={("textbooks", 101): _textbook_row(101, chunk)},
        vesum={
            "прочитай": [{"lemma": "прочитати", "tags": "verb:perf:impr:s:2"}],
            "у": [{"lemma": "у", "tags": "prep"}],
            "саду": [{"lemma": "сад", "tags": "noun:inanim:m:v_mis"}],
            "ростуть": [{"lemma": "рости", "tags": "verb:imperf:pres:p:3"}],
            "яблуні": [{"lemma": "яблуня", "tags": "noun:inanim:p:v_naz"}],
        },
    )
    assert examples.defective_page_marks(chunk) == []
    admitted = examples.admit(
        readers,
        _approved_pick(sentence, _textbook_passage(101, chunk, sentence)),
        CARD_ID,
        [SENSE],
        {"яблуні"},
        LINK,
    )
    assert admitted["state"] == "admitted"

    refused = examples.admit(
        readers,
        _approved_pick(instruction, _textbook_passage(101, chunk, instruction)),
        CARD_ID,
        [SENSE],
        {"текст"},
        LINK,
    )
    assert refused["state"] == "pending_admission"
    assert "pupil_prompt" in refused["excluded_scope"]


@pytest.mark.parametrize(
    ("page_id", "snippet", "expected_kind"),
    [
        (
            80388,
            "2\nДоповни речення так, щоб воно виражало закінчену думку.\n"
            "У парку посадили … .\n"
            "4\nСпиши речення, установлюючи їх межі. Став роз-\nділові знаки . ! ?\n"
            "5\nСклади речення зі слів.\nУ лісі квітнуть підсніжники.\n",
            "punctuation_or_boundary_restoration",
        ),
        (
            72468,
            "§ 3 Проблема екології української мови. «Мовний суржик»\n"
            "20 Прочитайте. З’ясуйте, які норми літературної мови порушено.\n"
            "У лісі квітнуть підсніжники.\n",
            "error_correction",
        ),
        (
            87360,
            "3. Прочитайте речення та виконайте завдання (розділові знаки пропущено).\nУ лісі квітнуть підсніжники.\n",
            "punctuation_or_boundary_restoration",
        ),
        (
            93557,
            "А. Б. Перепишіть речення та розставте, де потрібно, розділові знаки.\nУ лісі квітнуть підсніжники.\n",
            "punctuation_or_boundary_restoration",
        ),
        (
            80527,
            "23| Установіть межі речень і прочитайте текст.\nУ лісі квітнуть підсніжники.\n",
            "punctuation_or_boundary_restoration",
        ),
        (
            85118,
            "435 Зберіть «розсипані» прислів’я, запишіть їх.\n"
            "1. Хто, той, багато, знає, багато, читає.\n"
            "У лісі квітнуть підсніжники.\n",
            "jumbled_words",
        ),
        (
            80275,
            "дописуючи пропущені буквоспо-\nлучення йо та ьо.\nРа...н, га...к, т...хкають.\n"
            "Спиши текст, замінюючи пояснення в дужках на слова із завдання 2.\n"
            "У лісі квітнуть підсніжники.\n",
            "bracket_substitution",
        ),
        (
            51589,
            "6. зелений / зелена / зелене / зелені борщ\n"
            "7. синій / синя / синє / сині лінія\n"
            "Скі́льки ... ро́ків?\n"
            "У лісі квітнуть підсніжники.\n",
            "form_choice_or_gap_drill",
        ),
        (
            51590,
            "1. пишу / пише\nУ лісі квітнуть підсніжники.\n",
            "form_choice_or_gap_drill",
        ),
        (
            51591,
            "1. пишу/пише\nУ лісі квітнуть підсніжники.\n",
            "form_choice_or_gap_drill",
        ),
    ],
)
def test_appendix_defective_pages_excluded_as_a_whole(page_id: int, snippet: str, expected_kind: str):
    """Defect class: a clean sentence on a defective-text textbook page slips past whole-page Rule 1 exclusion."""
    sentence = "У лісі квітнуть підсніжники."
    readers = _FakeReaders(rows={("textbooks", page_id): _textbook_row(page_id, snippet)})
    result = examples.admit(
        readers,
        _approved_pick(sentence, _textbook_passage(page_id, snippet, sentence)),
        CARD_ID,
        [SENSE],
        {"підсніжники"},
        LINK,
    )
    assert result["state"] == "pending_admission"
    assert expected_kind in result["excluded_scope"]
    if page_id == 51590:
        for clean_page in (
            "Ми йдемо додому / на прогулянку.\nУ лісі квітнуть підсніжники.\n",
            "1. 01/09/2025 почався новий навчальний рік.\nУ лісі квітнуть підсніжники.\n",
            "Правило: займенники він/вона позначають особу.\nУ лісі квітнуть підсніжники.\n",
        ):
            assert examples.defective_page_marks(clean_page) == []
    if page_id == 51591:
        assert (
            examples.defective_page_marks("1. Займенники він/вона позначають особу.\nУ лісі квітнуть підсніжники.\n")
            == []
        )


def test_appendix_52726_page_stays_but_answer_key_and_worked_answer_are_refused():
    """Defect class: an answer-key item or worked answer is admitted, or a trailing ellipsis drops the whole page."""
    clean_sentence = "Тре́ба ще приготува́ти собі́ сніда́нок."
    answer_sentence = "Христина виспалась і почувається добре."
    chunk = (
        "подо́бається це відчуття́...\n\n"
        f"{clean_sentence}\n\n"
        "                                                 Відповіді\n\n"
        f"1.   {answer_sentence}\n"
    )
    readers = _FakeReaders(
        rows={("textbooks", 52726): _textbook_row(52726, chunk, grade="", source_file="ulp-3-00-lesson-notes")}
    )
    assert examples.defective_page_marks(chunk) == []

    admitted = examples.admit(
        readers,
        _approved_pick(clean_sentence, _textbook_passage(52726, chunk, clean_sentence)),
        CARD_ID,
        [SENSE],
        {"сніданок"},
        LINK,
    )
    assert admitted["state"] == "admitted"

    refused = examples.admit(
        readers,
        _approved_pick(answer_sentence, _textbook_passage(52726, chunk, answer_sentence)),
        CARD_ID,
        [SENSE],
        {"добре"},
        LINK,
    )
    assert refused["state"] == "pending_admission"
    assert "answer_key" in refused["excluded_scope"]

    worked_sentence = "У лісі ростуть дерева."
    worked_chunk = f"Зразок.\n{worked_sentence}\n\nМама читає нову книжку.\n"
    readers_w = _FakeReaders(rows={("textbooks", 52727): _textbook_row(52727, worked_chunk)})
    refused_w = examples.admit(
        readers_w,
        _approved_pick(worked_sentence, _textbook_passage(52727, worked_chunk, worked_sentence)),
        CARD_ID,
        [SENSE],
        {"дерева"},
        LINK,
    )
    assert refused_w["state"] == "pending_admission"
    assert "answer_key" in refused_w["excluded_scope"]


def test_appendix_80624_page_stays_but_pupil_question_outside_dialogue_is_refused():
    """Defect class: a comprehension question to the pupil without 2nd-person pronouns is admitted outside dialogue."""
    question = "Для чого люди вивчають мови інших народів?"
    dialogue_q = "Ти любиш теплу каву?"
    chunk = f"Обговоріть! {question}\n\n— {dialogue_q} — спитав друг.\n"
    readers = _FakeReaders(
        rows={("textbooks", 80624): _textbook_row(80624, chunk)},
        vesum={
            "обговоріть": [{"lemma": "обговорити", "tags": "verb:perf:impr:p:2"}],
            "ти": [{"lemma": "ти", "tags": "noun:anim:s:v_naz:pron:pers:2"}],
            "любиш": [{"lemma": "любити", "tags": "verb:imperf:pres:s:2"}],
        },
    )
    assert examples.defective_page_marks(chunk) == []

    refused = examples.admit(
        readers,
        _approved_pick(question, _textbook_passage(80624, chunk, question)),
        CARD_ID,
        [SENSE],
        {"мови"},
        LINK,
    )
    assert refused["state"] == "pending_admission"
    assert "pupil_prompt" in refused["excluded_scope"]

    admitted_dialogue = examples.admit(
        readers,
        _approved_pick(dialogue_q, _textbook_passage(80624, chunk, dialogue_q)),
        CARD_ID,
        [SENSE],
        {"каву"},
        LINK,
    )
    assert admitted_dialogue["state"] == "admitted"


def test_appendix_79904_page_stays_but_lesson_title_is_refused():
    """Defect class: a lesson title line right after a Lesson/Урок header is admitted as an example."""
    title_q = "Чия це іграшка?"
    chunk_q = f"Unit 5 Unit 5\nWHOSE TOY IS IT?\nLesson 4.\n{title_q}\n1 Listen, repeat and act out.\n"
    readers_q = _FakeReaders(rows={("textbooks", 79904): _textbook_row(79904, chunk_q)})
    assert examples.defective_page_marks(chunk_q) == []
    refused_q = examples.admit(
        readers_q,
        _approved_pick(title_q, _textbook_passage(79904, chunk_q, title_q)),
        CARD_ID,
        [SENSE],
        {"іграшка"},
        LINK,
    )
    assert refused_q["state"] == "pending_admission"
    assert "heading" in refused_q["excluded_scope"]

    # Also verify a declarative lesson title (no question mark) after a bare Ukrainian header.
    title_decl = "Моя велика родина."
    prose = "Мама готує смачний борщ."
    chunk_decl = f"Урок 4.\n{title_decl}\n\n{prose}\n"
    readers_d = _FakeReaders(rows={("textbooks", 79905): _textbook_row(79905, chunk_decl)})
    refused_d = examples.admit(
        readers_d,
        _approved_pick(title_decl, _textbook_passage(79905, chunk_decl, title_decl)),
        CARD_ID,
        [SENSE],
        {"родина"},
        LINK,
    )
    assert refused_d["state"] == "pending_admission"
    assert "heading" in refused_d["excluded_scope"]

    admitted_prose = examples.admit(
        readers_d,
        _approved_pick(prose, _textbook_passage(79905, chunk_decl, prose)),
        CARD_ID,
        [SENSE],
        {"борщ"},
        LINK,
    )
    assert admitted_prose["state"] == "admitted"


def test_rule2_sentence_word_bounds_and_noise_filters():
    """Defect class: too-short, too-long, bracketed, slash-choice, Latin-lookalike or OCR-mangled sentences admitted."""
    readers = _FakeReaders()
    assert examples.sentence_problem(readers, "Тепла вода.", {"вода"}) == "sentence_too_short"
    eleven = "Осінній вітер тихо несе жовте листя через широкий старий міський парк."
    assert examples.sentence_problem(readers, eleven, {"парк"}) == "sentence_too_long"
    assert examples.sentence_problem(readers, "Тепла вода [тече] швидко.", {"вода"}) == "sentence_mixed_or_gapped"
    assert examples.sentence_problem(readers, "Тепла / холодна вода тече.", {"вода"}) == "sentence_mixed_or_gapped"
    assert (
        examples.sentence_problem(readers, "Тепла вoда тече швидко.", {"вода"}) == "sentence_mixed_or_gapped"
    )  # Latin o
    assert examples.sentence_problem(readers, "Тепла УкрАЇНА чекає нас.", {"чекає"}) == "sentence_mixed_or_gapped"


@pytest.mark.parametrize("hidden", ["", "\u00ad", "\ue088", "\u200b", "\x85"])
def test_hidden_scan_characters_are_refused_from_a_book_and_from_a_dictionary(hidden: str):
    """Defect class: a soft hyphen or a private-use character of a scan reaches the learner's page unseen."""
    readers, text = _FakeReaders(), f"Тепла во{hidden}да тече швидко."
    row = {"text": f"ВОДА. {text} (І. Франко).", "table": "sum20_articles"}
    expected = "sentence_mixed_or_gapped" if hidden else None
    assert examples.sentence_problem(readers, text, {"вода", "да"}) == expected
    assert examples._dictionary_check(readers, row, text, 6, 6 + len(text), {"вода", "да"})[0] == expected


def test_rule3_dictionary_tables_admit_authored_literal_quotes_and_label_mirror():
    """Defect class: valid СУМ-20 / mirror / ВТС authored quotations refused, or mirror/work labels lost."""
    quote = "Чиста вода тече в річці"
    article_work = f"ВОДА́, и́, ж. 1. Рідина. {quote} (О. Гончар, Прапороносці, 1948, 21)."
    article_no_work = f"ВОДА́, и́, ж. 1. Рідина. {quote} (І. Франко, II, 1950, 45)."
    vts_text = f"вода вод`а -и, ж. 1》 Рідина. {quote} (Леся Українка)."
    readers = _FakeReaders(
        rows={
            ("sum20_articles", 10): (10, "вода", article_work, ""),
            ("sum20_mirror_articles", 20): (20, "вода", article_no_work),
            ("slovnyk_me_entries", 30): (30, "вода", "vts", "reference", 0, vts_text),
        }
    )

    for table, row_id, full_text, expect_work, expect_mirror in (
        ("sum20_articles", 10, article_work, "Прапороносці", False),
        ("sum20_mirror_articles", 20, article_no_work, None, True),
        ("slovnyk_me_entries", 30, vts_text, None, False),
    ):
        start = full_text.index(quote)
        passage = {
            "table": table,
            "id": row_id,
            "chunk_sha256": examples.text_sha256(full_text),
            "span": [start, start + len(quote)],
        }
        res = examples.admit(readers, _approved_pick(quote, passage), CARD_ID, [SENSE], {"вода"}, LINK)
        assert res["state"] == "admitted", (table, res)
        assert res["work"] == expect_work
        assert bool(res.get("mirror")) is expect_mirror
        if expect_mirror:
            assert "дзеркало" in res["attribution"]


@pytest.mark.parametrize(
    ("article", "quote", "expected_reason"),
    [
        (
            "ВОДА́, и́, ж. 1. Рідина. // Відтінок. Чиста вода тече в річці (І. Франко).",
            "Чиста вода тече в річці",
            "dictionary_excluded_marker",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. || Відтінок. Чиста вода тече в річці (І. Франко).",
            "Чиста вода тече в річці",
            "dictionary_excluded_marker",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. ◇ Води в рот набрати. Чиста вода тече в річці (І. Франко).",
            "Чиста вода тече в річці",
            "dictionary_excluded_marker",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Образно. Чиста вода тече в річці (І. Франко).",
            "Чиста вода тече в річці",
            "dictionary_excluded_marker",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. У порівн. Чиста вода тече в річці (І. Франко).",
            "Чиста вода тече в річці",
            "dictionary_excluded_marker",
        ),
        (
            "ВОДА́, и́, ж. 1. діал. Рідина. Чиста вода тече в річці (І. Франко).",
            "Чиста вода тече в річці",
            "dictionary_archaic_or_dialect",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече.. в річці (І. Франко).",
            "Чиста вода тече.. в річці",
            "sentence_mixed_or_gapped",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода [тихо] тече в річці (І. Франко).",
            "Чиста вода [тихо] тече в річці",
            "sentence_mixed_or_gapped",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Садок вишневий коло хати, Хрущі над вишнями гудуть (Т. Шевченко).",
            "Садок вишневий коло хати, Хрущі над вишнями гудуть",
            "dictionary_verse_line_break",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці (пер. з тв. О. Пушкіна).",
            "Чиста вода тече в річці",
            "dictionary_russian_translation",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці (О. Пушкін).",
            "Чиста вода тече в річці",
            "dictionary_russian_or_soviet_author",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці (з газ.).",
            "Чиста вода тече в річці",
            "dictionary_anonymous_source",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці (прислів'я).",
            "Чиста вода тече в річці",
            "dictionary_anonymous_source",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці.",
            "Чиста вода тече в річці",
            "dictionary_author_missing",
        ),
    ],
)
def test_rule3_dictionary_exclusions_refuse_disallowed_quotations(article: str, quote: str, expected_reason: str):
    """Defect class: disallowed dictionary quotation (shade, idiom, figurative, verse, anonymous, Russian) admitted."""
    readers = _FakeReaders(rows={("sum20_articles", 50): (50, "вода", article, "")})
    start = article.index(quote)
    passage = {
        "table": "sum20_articles",
        "id": 50,
        "chunk_sha256": examples.text_sha256(article),
        "span": [start, start + len(quote)],
    }
    res = examples.admit(readers, _approved_pick(quote, passage), CARD_ID, [SENSE], {"вода", "садок"}, LINK)
    assert res["state"] == "pending_admission"
    assert res["reason"] == expected_reason


def test_rule3_sum11_and_sovietized_vts_and_quarantined_sum20_are_refused():
    """Defect class: СУМ-11, quarantined СУМ-20 or Sovietized/non-reference ВТС row admitted as an example."""
    quote = "Чиста вода тече в річці"
    article = f"ВОДА́, и́, ж. 1. Рідина. {quote} (І. Франко)."
    readers = _FakeReaders(
        rows={
            ("sum20_articles", 1): (1, "вода", article, "html_parse_error"),
            ("slovnyk_me_entries", 2): (2, "вода", "vts", "reference", 1, article),
            ("slovnyk_me_entries", 3): (3, "вода", "vts", "candidate", 0, article),
        }
    )
    start = article.index(quote)
    sum11_passage = {
        "table": "sum11",
        "id": 9,
        "chunk_sha256": examples.text_sha256(article),
        "span": [start, start + len(quote)],
    }
    assert (
        examples.admit(readers, _approved_pick(quote, sum11_passage), CARD_ID, [SENSE], {"вода"}, LINK)["reason"]
        == "admission_passage_table_unsupported"
    )
    for table, row_id in (("sum20_articles", 1), ("slovnyk_me_entries", 2), ("slovnyk_me_entries", 3)):
        passage = {
            "table": table,
            "id": row_id,
            "chunk_sha256": examples.text_sha256(article),
            "span": [start, start + len(quote)],
        }
        res = examples.admit(readers, _approved_pick(quote, passage), CARD_ID, [SENSE], {"вода"}, LINK)
        assert res["state"] == "pending_admission"
        assert res["reason"] == "example_outside_corpus"


def test_rule3_sense2_quotation_not_blocked_by_shade_in_sense1():
    """Defect class: a `//` shade inside sense 1 falsely blocks a clean literal quotation in sense 2."""
    quote = "Тепла вода стоїть у чашці"
    article = f"ВОДА́, и́, ж. 1. Перше значення. // Відтінок першого. 2. Друге значення. {quote} (Леся Українка)."
    readers = _FakeReaders(rows={("sum20_articles", 60): (60, "вода", article, "")})
    start = article.index(quote)
    passage = {
        "table": "sum20_articles",
        "id": 60,
        "chunk_sha256": examples.text_sha256(article),
        "span": [start, start + len(quote)],
    }
    res = examples.admit(readers, _approved_pick(quote, passage), CARD_ID, [SENSE], {"вода"}, LINK)
    assert res["state"] == "admitted"


def test_rule3_and_rule4_literary_texts_corpus_and_second_example_gating():
    """Defect class: non-modern/non-prose literature admitted, or harder literature admitted without a readable first example."""
    easy_sentence = "Чиста вода тече в річці."
    hard_sentence = "Кришталева вода струмує поміж скелями."
    readers = _FakeReaders(
        rows={
            ("literary_texts", 1): (
                1,
                "lit_1",
                "ukrlib-kots",
                "М. Коцюбинський",
                "Тіні забутих предків",
                "prose",
                "modern",
                easy_sentence,
            ),
            ("literary_texts", 2): (
                2,
                "lit_2",
                "ukrlib-kots",
                "М. Коцюбинський",
                "Тіні забутих предків",
                "prose",
                "modern",
                hard_sentence,
            ),
            ("literary_texts", 3): (
                3,
                "lit_3",
                "ukrlib-poetry",
                "Т. Шевченко",
                "Кобзар",
                "poetry",
                "modern",
                easy_sentence,
            ),
            ("literary_texts", 4): (
                4,
                "lit_4",
                "oes-chronicle",
                "Нестор",
                "Повість",
                "prose",
                "old_east_slavic",
                easy_sentence,
            ),
            ("literary_texts", 5): (5, "lit_5", "ukrlib-anon", "М. Коцюбинський", "", "prose", "modern", easy_sentence),
        },
        vesum={
            "кришталева": [{"lemma": "кришталевий", "tags": "adj:f:v_naz"}],
            "струмує": [{"lemma": "струмувати", "tags": "verb:imperf:pres:s:3"}],
            "скелями": [{"lemma": "скеля", "tags": "noun:inanim:p:v_oru"}],
            "поміж": [{"lemma": "поміж", "tags": "prep"}],
        },
        puls={"кришталевий": "B2", "струмувати": "C1", "скеля": "B1"},
    )

    def lit_passage(row_id: int, text: str) -> dict[str, Any]:
        return {
            "table": "literary_texts",
            "id": row_id,
            "chunk_id": f"lit_{row_id}",
            "source_file": "ukrlib-kots",
            "chunk_sha256": examples.text_sha256(text),
            "span": [0, len(text)],
        }

    # Readable modern prose is admitted as a first example.
    ok_first = examples.admit(
        readers, _approved_pick(easy_sentence, lit_passage(1, easy_sentence)), CARD_ID, [SENSE], {"вода"}, LINK
    )
    assert ok_first["state"] == "admitted"
    assert ok_first["author"] == "М. Коцюбинський"
    assert ok_first["work"] == "Тіні забутих предків"
    assert "label" not in ok_first

    # Harder literature is refused alone, and admitted labelled `literature` beside a readable first example.
    hard_pick = _approved_pick(hard_sentence, lit_passage(2, hard_sentence))
    refused_alone = examples.admit(readers, hard_pick, CARD_ID, [SENSE], {"вода"}, LINK, has_readable_first=False)
    assert refused_alone["state"] == "pending_admission"
    assert refused_alone["reason"] == "literature_example_requires_readable_first"

    admitted_second = examples.admit(readers, hard_pick, CARD_ID, [SENSE], {"вода"}, LINK, has_readable_first=True)
    assert admitted_second["state"] == "admitted"
    assert admitted_second["label"] == "literature"

    # Poetry, non-modern language period, and missing work title stay outside the corpus.
    for bad_id in (3, 4, 5):
        res = examples.admit(
            readers, _approved_pick(easy_sentence, lit_passage(bad_id, easy_sentence)), CARD_ID, [SENSE], {"вода"}, LINK
        )
        assert res["state"] == "pending_admission"
        assert res["reason"] == "example_outside_corpus"


def test_rule4_archaic_word_and_hard_textbook_remain_refused_even_with_readable_first():
    """Defect class: archaic nonstandard spelling or harder textbook sentence bypasses level rules via has_readable_first."""
    sentence = "Давня вода тече швидко."
    readers = _FakeReaders(
        rows={
            ("literary_texts", 7): (7, "lit_7", "ukrlib-x", "І. Франко", "Борислав", "prose", "modern", sentence),
            ("textbooks", 8): _textbook_row(8, sentence),
        },
        vesum={"давня": [{"lemma": "давній", "tags": "adj:f:v_naz:arch"}]},
        puls={"давній": "B2"},
    )
    lit_p = {
        "table": "literary_texts",
        "id": 7,
        "chunk_id": "lit_7",
        "source_file": "ukrlib-x",
        "chunk_sha256": examples.text_sha256(sentence),
        "span": [0, len(sentence)],
    }
    res_arch = examples.admit(
        readers, _approved_pick(sentence, lit_p), CARD_ID, [SENSE], {"вода"}, LINK, has_readable_first=True
    )
    assert res_arch["state"] == "pending_admission"
    assert res_arch["reason"] == "sentence_not_standard_ukrainian"

    readers_hard_tb = _FakeReaders(
        rows={("textbooks", 8): _textbook_row(8, sentence)},
        vesum={"давня": [{"lemma": "давній", "tags": "adj:f:v_naz"}]},
        puls={"давній": "B2"},
    )
    res_tb = examples.admit(
        readers_hard_tb,
        _approved_pick(sentence, _textbook_passage(8, sentence, sentence)),
        CARD_ID,
        [SENSE],
        {"вода"},
        LINK,
        has_readable_first=True,
    )
    assert res_tb["state"] == "pending_admission"
    assert res_tb["reason"] == "sentence_not_a1_readable"


def test_rule5_review_sha256_accepted_without_git_head_and_malformed_digest_refused():
    """Defect class: approval with review_sha256 (no Git head) rejected or crashes, or malformed review_sha256 admitted."""
    sentence = "Чиста вода тече в річці."
    readers = _FakeReaders(rows={("textbooks", 200): _textbook_row(200, sentence)})
    passage = _textbook_passage(200, sentence, sentence)

    # Valid review_sha256 without pinned_head.
    pick_sha = _approved_pick(sentence, passage, pinned_head=None, review_sha256=REVIEW_SHA)
    res_sha = examples.admit(readers, pick_sha, CARD_ID, [SENSE], {"вода"}, LINK)
    assert res_sha["state"] == "admitted"
    assert res_sha["review"]["review_sha256"] == REVIEW_SHA
    assert "pinned_head" not in res_sha["review"]

    # Existing pinned_head form without review_sha256 stays valid.
    pick_head = _approved_pick(sentence, passage, pinned_head="b" * 40, review_sha256=None)
    res_head = examples.admit(readers, pick_head, CARD_ID, [SENSE], {"вода"}, LINK)
    assert res_head["state"] == "admitted"
    assert res_head["review"]["pinned_head"] == "b" * 40
    assert "review_sha256" not in res_head["review"]

    # Malformed review_sha256 or missing both pins is refused.
    pick_bad = _approved_pick(sentence, passage, pinned_head=None, review_sha256="not-a-sha256")
    assert examples.admit(readers, pick_bad, CARD_ID, [SENSE], {"вода"}, LINK)["reason"] == "admission_review_missing"

    pick_none = _approved_pick(sentence, passage, pinned_head=None, review_sha256=None)
    assert examples.admit(readers, pick_none, CARD_ID, [SENSE], {"вода"}, LINK)["reason"] == "admission_review_missing"

    # Same-family reviewer refused.
    pick_same_family = _approved_pick(
        sentence,
        passage,
        contributor={"model": "gpt-6.3-astra", "family": "openai"},
        reviewer_model="gpt-6.2-sol",
        pinned_head=None,
        review_sha256=REVIEW_SHA,
    )
    assert (
        examples.admit(readers, pick_same_family, CARD_ID, [SENSE], {"вода"}, LINK)["reason"]
        == "admission_review_not_independent"
    )


def _learner_passage(
    row_id: int, source_file: str, chunk: str, sentence: str, *, chunk_id: str = "chunk_1"
) -> dict[str, Any]:
    start = chunk.index(sentence)
    return {
        "table": "textbooks",
        "id": row_id,
        "chunk_id": chunk_id,
        "source_file": source_file,
        "chunk_sha256": examples.text_sha256(chunk),
        "span": [start, start + len(sentence)],
    }


@pytest.mark.parametrize(
    ("kind", "row_id", "source_file", "chunk", "sentence", "forms", "vesum", "expected_prefix"),
    [
        # 1. Gap or choice of forms (two real passages)
        (
            "gap_ulp4",
            52942,
            "ulp-4-00-lesson-notes",
            "Коли мені було сімнадцять років, я вирішив не йти вчитися в університет. Я ніколи не був\n"
            "    ___________________________________ , вчився на «четвірки», у школі мені було просто нудно.\n"
            "А що мене цікавило? У школі вчаться діти.\n",
            "У школі вчаться діти.",
            {"школі"},
            {},
            "example_in_excluded_scope:",
        ),
        (
            "choice_oho",
            115103,
            "owned-oho-a1-workbook",
            "24\n05\nВправи\nдам / там\nґа́ва / ка́ва\n............ем\nдо........\nгру........ка\n"
            "У школі вчаться діти.\n",
            "У школі вчаться діти.",
            {"школі"},
            {},
            "example_in_excluded_scope:",
        ),
        # 2. Jumbled words
        (
            "jumbled_ulp4_a",
            53331,
            "ulp-4-00-lesson-notes",
            "Поставте слова у правильному порядку:\n\n"
            "будуть | діти | здорові | нехай | усі\n\n"
            "Нехай усі діти будуть здорові.\n",
            "Нехай усі діти будуть здорові.",
            {"діти"},
            {},
            "example_in_excluded_scope:",
        ),
        # 3. Answer key (extended header and numbered exercise headers)
        (
            "answer_key_ulp6",
            54623,
            "ulp-6-00-lesson-notes",
            "Відповіді на запитання\n\n1.   Ми любимо читати книжки.\n",
            "Ми любимо читати книжки.",
            {"книжки"},
            {},
            "example_in_excluded_scope:",
        ),
        (
            "answer_key_with_exercise_numbers",
            54624,
            "ulp-6-00-lesson-notes",
            "Відповіді до вправ 1–2\n\n1.   Ми любимо читати книжки.\n",
            "Ми любимо читати книжки.",
            {"книжки"},
            {},
            "example_in_excluded_scope:",
        ),
        (
            "answer_key_with_number_sign",
            54625,
            "ulp-6-00-lesson-notes",
            "Відповіді до вправи № 3\n\n1.   Ми любимо читати книжки.\n",
            "Ми любимо читати книжки.",
            {"книжки"},
            {},
            "example_in_excluded_scope:",
        ),
        # 4. Instruction to the learner
        (
            "instruction_ulp5",
            53687,
            "ulp-5-00-lesson-notes",
            "Повторіть ці прості слова.\n\nСьогодні дуже гарний день.\n",
            "Повторіть ці прості слова.",
            {"слова"},
            {"повторіть": [{"lemma": "повторити", "tags": "verb:perf:impr:p:2"}]},
            "example_in_excluded_scope:",
        ),
        # 5. Line with an English gloss inside
        (
            "english_gloss_oho",
            115088,
            "owned-oho-a1-workbook",
            "Вступ\nМене звати Анна Огойко, and I am the author of this book.\n",
            "Мене звати Анна Огойко, and I am the author of this book.",
            {"звати"},
            {},
            "sentence_mixed_or_gapped",
        ),
        # 6. Heading or word list
        (
            "heading_ulp6",
            54611,
            "ulp-6-00-lesson-notes",
            "Lesson 201: Про шостий сезон подкасту.\n\nСьогодні гарний теплий день.\n",
            "Lesson 201: Про шостий сезон подкасту.",
            {"сезон"},
            {},
            "example_in_excluded_scope:",
        ),
        (
            "word_list_ulp6",
            54613,
            "ulp-6-00-lesson-notes",
            "Словничок\nповномасшта́бний                               full-scale\n"
            "відповіда́льність                              responsibility\n",
            "повномасшта́бний                               full-scale",
            {"повномасштабний"},
            {},
            "sentence_mixed_or_gapped",
        ),
        # 7. Sentence with a word cut short
        (
            "cut_short_1000words",
            56098,
            "anna-ohoiko-1000-words-2nd-ed",
            "388. ку́рка  1) hen; 2) chicken\nЦя ку́рка несе́ бага́то яєц.\n",
            "Ця ку́рка несе́ бага́то яєц.",
            {"курка"},
            {"яєц": []},
            "sentence_",
        ),
        # 8. Two speakers run together (two real passages)
        (
            "two_speakers_inline",
            53216,
            "ulp-4-00-lesson-notes",
            "— Привіт! Як справи? — Добре, дякую!\n",
            "Привіт! Як справи? — Добре, дякую!",
            {"добре"},
            {},
            "sentence_",
        ),
        (
            "two_speakers_newline",
            115268,
            "owned-oho-a1-workbook",
            "― Там ванна чи душ?\n― Там душ.\n",
            "Там ванна чи душ?\n― Там душ.",
            {"душ"},
            {},
            "sentence_",
        ),
        # 9. Sentence from a passage that shows a mistake (two real passages)
        (
            "mistake_ulp5",
            53801,
            "ulp-5-00-lesson-notes",
            "Тобто взагалі це неправильно казати «людини», бо множина від слова «людина» — «люди».\n"
            "Це цікавий український серіал.\n",
            "Це цікавий український серіал.",
            {"цікавий"},
            {},
            "example_in_excluded_scope:",
        ),
        (
            "mistake_ulp4",
            52937,
            "ulp-4-00-lesson-notes",
            "Українською мовою, якщо перекласти слово в слово, буде:\n"
            "Я була запрошена.\n"
            "Але це звучить неприродно. Неприродно — тобто ми так не говоримо.\n",
            "Я була запрошена.",
            {"була"},
            {},
            "example_in_excluded_scope:",
        ),
        # 10. Private teacher notes (made-up neutral sentences, never real private text) & damaged FMU
        (
            "private_teacher_notes",
            990001,
            "private-teacher-lessons-a",
            "Мама готує теплий сніданок.\n",
            "Мама готує теплий сніданок.",
            {"мама"},
            {},
            "example_outside_corpus",
        ),
        (
            "owned_teacher_slides",
            990002,
            "owned-teacher-a-slides",
            "Ми читаємо нову книжку.\n",
            "Ми читаємо нову книжку.",
            {"книжку"},
            {},
            "example_outside_corpus",
        ),
        (
            "damaged_fmu_excluded",
            990003,
            "owned-fmu-1-premium",
            "Я люблю теплу каву.\n",
            "Я люблю теплу каву.",
            {"каву"},
            {},
            "example_outside_corpus",
        ),
    ],
)
def test_learner_books_refusal_set(
    kind: str,
    row_id: int,
    source_file: str,
    chunk: str,
    sentence: str,
    forms: set[str],
    vesum: dict[str, list[dict[str, str]]],
    expected_prefix: str,
) -> None:
    """Defect class: disallowed passages from newly added Anna Ohoiko learner books, damaged FMU, or
    private teacher notes slip through the example admission gate."""
    readers = _FakeReaders(
        rows={("textbooks", row_id): _textbook_row(row_id, chunk, grade="", source_file=source_file)},
        vesum=vesum,
    )
    passage = _learner_passage(row_id, source_file, chunk, sentence)
    res = examples.admit(readers, _approved_pick(sentence, passage), CARD_ID, [SENSE], forms, LINK)
    assert res["state"] == "pending_admission", (kind, res)
    assert res["reason"].startswith(expected_prefix), (kind, res)
    if kind == "answer_key_with_exercise_numbers":
        for hdr in ("Відповіді: вправа 3", "Відповіді 2-57"):
            c_hdr = f"{hdr}\n\n1.   {sentence}\n"
            r_hdr = _FakeReaders(
                rows={("textbooks", row_id): _textbook_row(row_id, c_hdr, grade="", source_file=source_file)}
            )
            res_hdr = examples.admit(
                r_hdr,
                _approved_pick(sentence, _learner_passage(row_id, source_file, c_hdr, sentence)),
                CARD_ID,
                [SENSE],
                forms,
                LINK,
            )
            assert res_hdr["state"] == "pending_admission", (hdr, res_hdr)
            assert "answer_key" in res_hdr["excluded_scope"], (hdr, res_hdr)
        prose_sent = "Відповідь була дуже проста."
        prose_chunk = f"{prose_sent}\n"
        r_prose = _FakeReaders(
            rows={("textbooks", row_id): _textbook_row(row_id, prose_chunk, grade="", source_file=source_file)}
        )
        res_prose = examples.admit(
            r_prose,
            _approved_pick(prose_sent, _learner_passage(row_id, source_file, prose_chunk, prose_sent)),
            CARD_ID,
            [SENSE],
            {"проста"},
            LINK,
        )
        assert res_prose["state"] == "admitted", res_prose
    if kind == "answer_key_with_number_sign":
        assert "answer_key" in res["excluded_scope"], res
        c_hdr = f"Відповіді: вправа №3\n\n1.   {sentence}\n"
        r_hdr = _FakeReaders(
            rows={("textbooks", row_id): _textbook_row(row_id, c_hdr, grade="", source_file=source_file)}
        )
        res_hdr = examples.admit(
            r_hdr,
            _approved_pick(sentence, _learner_passage(row_id, source_file, c_hdr, sentence)),
            CARD_ID,
            [SENSE],
            forms,
            LINK,
        )
        assert res_hdr["state"] == "pending_admission", res_hdr
        assert "answer_key" in res_hdr["excluded_scope"], res_hdr


def test_approved_learner_books_admit_clean_first_example_and_refuse_unknown_source() -> None:
    """Defect class: clean A1 sentence from newly approved Anna Ohoiko learner books is refused, or
    an unlisted source_file slips in."""
    sentence = "У нас є нова цікава книжка."
    chunk = f"Вступ\n\n{sentence}                               We have a new interesting book.\n"
    for idx, sf in enumerate(
        (
            "ulp-4-00-lesson-notes",
            "ulp-5-00-lesson-notes",
            "ulp-6-00-lesson-notes",
            "anna-ohoiko-1000-words-2nd-ed",
            "anna-ohoiko-500-verbs",
            "owned-oho-a1-workbook",
        ),
        start=600,
    ):
        readers = _FakeReaders(rows={("textbooks", idx): _textbook_row(idx, chunk, grade="", source_file=sf)})
        res = examples.admit(
            readers,
            _approved_pick(sentence, _learner_passage(idx, sf, chunk, sentence)),
            CARD_ID,
            [SENSE],
            {"книжка"},
            LINK,
        )
        assert res["state"] == "admitted", (sf, res)

    readers_bad = _FakeReaders(
        rows={("textbooks", 700): _textbook_row(700, chunk, grade="", source_file="unlisted-book")}
    )
    res_bad = examples.admit(
        readers_bad,
        _approved_pick(sentence, _learner_passage(700, "unlisted-book", chunk, sentence)),
        CARD_ID,
        [SENSE],
        {"книжка"},
        LINK,
    )
    assert res_bad["state"] == "pending_admission"
    assert res_bad["reason"] == "example_outside_corpus"


def test_fault3_fault4_fault5_and_truncated_dictionary_quote() -> None:
    """Defect class: false-positive rule_table/pupil_prompt/gap/bracket refusals on clean passages,
    digits counted as words, wrapped two-line sentences rejected, or cut dictionary quotations admitted."""
    # Two-column ULP dialogue with speaker name and твій + digits + tab after task number + wrapped line
    ulp_chunk = (
        "   Тарас: До́бре! Ви́бач, мені́ тре́ба йти.                     Taras: Okay! Sorry, I have to go.\n"
        "        У ме́не є твій но́мер.                                      I have your number.\n"
    )
    ulp_sent = "У ме́не є твій но́мер."
    readers_ulp = _FakeReaders(
        rows={("textbooks", 51880): _textbook_row(51880, ulp_chunk, grade="", source_file="ulp-2-00-lesson-notes")},
        vesum={"твій": [{"lemma": "твій", "tags": "adj:m:v_naz:pron:pos"}]},
    )
    res_ulp = examples.admit(
        readers_ulp,
        _approved_pick(ulp_sent, _learner_passage(51880, "ulp-2-00-lesson-notes", ulp_chunk, ulp_sent)),
        CARD_ID,
        [SENSE],
        {"номер"},
        LINK,
    )
    assert res_ulp["state"] == "admitted", res_ulp

    # Math page with horizontal rule divider, digits, and arithmetic parentheses (not grammar brackets)
    math_chunk = (
        "РОЗДІЛ 3\n________________________________________________________________\n"
        "6. Використовуючи знаки арифметичних дій (а в разі потреби і дужки), обчисли.\n"
        "1506*.\tУ коробці 8 синіх і 2 червоних олівці.\n"
    )
    math_sent = "У коробці 8 синіх і 2 червоних олівці."
    readers_math = _FakeReaders(rows={("textbooks", 73783): _textbook_row(73783, math_chunk, grade="11")})
    res_math = examples.admit(
        readers_math,
        _approved_pick(math_sent, _textbook_passage(73783, math_chunk, math_sent)),
        CARD_ID,
        [SENSE],
        {"синіх"},
        LINK,
    )
    assert res_math["state"] == "admitted", res_math

    # Wrapped two-line sentence stored verbatim as printed
    wrap_chunk = "Ранок.\n\nМоя сестра живе\nу великому місті.\n"
    wrap_sent = "Моя сестра живе\nу великому місті."
    readers_wrap = _FakeReaders(rows={("textbooks", 900): _textbook_row(900, wrap_chunk)})
    res_wrap = examples.admit(
        readers_wrap,
        _approved_pick(wrap_sent, _textbook_passage(900, wrap_chunk, wrap_sent)),
        CARD_ID,
        [SENSE],
        {"місті"},
        LINK,
    )
    assert res_wrap["state"] == "admitted", res_wrap
    assert res_wrap["text"] == wrap_sent

    # Dictionary quotation cut in the middle (second sentence of a two-sentence quotation) is refused
    article = (
        "АПТЕ́КА, и, ж. Медичний заклад. Перша цитата (М. Коцюбинський); "
        "Ніколи досі в нас не було аптеки. А тепер – дивіться – є (Ірина Вільде)."
    )
    cut_quote = "А тепер – дивіться – є"
    start = article.index(cut_quote)
    readers_dict = _FakeReaders(rows={("sum20_articles", 1579): (1579, "аптека", article, "")})
    passage_dict = {
        "table": "sum20_articles",
        "id": 1579,
        "chunk_sha256": examples.text_sha256(article),
        "span": [start, start + len(cut_quote)],
    }
    res_cut = examples.admit(readers_dict, _approved_pick(cut_quote, passage_dict), CARD_ID, [SENSE], {"тепер"}, LINK)
    assert res_cut["state"] == "pending_admission", res_cut
    assert res_cut["reason"] == "sentence_fragment"


def test_learner_book_line_filling_sentence_after_headword_or_english_admitted_and_fragments_refused() -> None:
    """Defect class: line-filling A1 examples in closed-list learner books after a headword or English
    line without end punctuation are falsely refused as `sentence_fragment`, OR wrapped prose fragments,
    non-learner-book pages, or non-A1 words slip past the boundary/level gates."""
    learner_cases = [
        # Two-column Ukrainian/English line after a headword line with English gloss.
        (
            56072,
            "anna-ohoiko-1000-words-2nd-ed",
            "362. комп’ю́тер  computer\nУ ме́не тепе́р нови́й комп’ю́тер.              I have a new computer now.\n",
            "У ме́не тепе́р нови́й комп’ю́тер.",
            {"комп'ютер"},
        ),
        # Single-column line after a Ukrainian-only headword line (no Latin on previous line).
        (
            56395,
            "anna-ohoiko-500-verbs",
            "685. проєкт\nНаш нови́й проєкт ду́же ціка́вий.\n",
            "Наш нови́й проєкт ду́же ціка́вий.",
            {"проєкт"},
        ),
        # Single-column line after an English explanation line.
        (
            51428,
            "ulp-1-00-lesson-notes",
            "In the dialogues, we used теж, but we could have\n  Я люблю́ чай, а він лю́бить ка́ву.\n",
            "Я люблю́ чай, а він лю́бить ка́ву.",
            {"люблю"},
        ),
        # Wrapped two-line sentence after a headword line.
        (
            56073,
            "anna-ohoiko-1000-words-2nd-ed",
            "363. кни́жка  book\nМоя́ сестра́ чита́є\nціка́ву нову́ кни́жку.\n",
            "Моя́ сестра́ чита́є\nціка́ву нову́ кни́жку.",
            {"книжку"},
        ),
    ]
    for row_id, sf, chunk, sentence, forms in learner_cases:
        readers = _FakeReaders(rows={("textbooks", row_id): _textbook_row(row_id, chunk, grade="", source_file=sf)})
        res = examples.admit(
            readers,
            _approved_pick(sentence, _learner_passage(row_id, sf, chunk, sentence)),
            CARD_ID,
            [SENSE],
            forms,
            LINK,
        )
        assert res["state"] == "admitted", (row_id, sf, res)

    # 1. Outside the closed list (school textbook), a sentence after an unpunctuated line stays refused.
    school_chunk = "362. комп’ю́тер  computer\nУ ме́не тепе́р нови́й комп’ю́тер.\n"
    school_sent = "У ме́не тепе́р нови́й комп’ю́тер."
    readers_school = _FakeReaders(
        rows={("textbooks", 801): _textbook_row(801, school_chunk, grade="3", source_file="3-klas-test")}
    )
    res_school = examples.admit(
        readers_school,
        _approved_pick(school_sent, _textbook_passage(801, school_chunk, school_sent)),
        CARD_ID,
        [SENSE],
        {"комп'ютер"},
        LINK,
    )
    assert res_school["state"] == "pending_admission"
    assert res_school["reason"] == "sentence_fragment"

    # 2. A wrapped Ukrainian prose fragment inside a learner book STILL fails as sentence_fragment.
    frag_chunk = "У суботу підемо в театр і будемо гуляти на\nХрещатику ввечері з друзями.\n"
    frag_sent = "Хрещатику ввечері з друзями."
    readers_frag = _FakeReaders(
        rows={("textbooks", 51937): _textbook_row(51937, frag_chunk, grade="", source_file="ulp-2-00-lesson-notes")}
    )
    res_frag = examples.admit(
        readers_frag,
        _approved_pick(frag_sent, _learner_passage(51937, "ulp-2-00-lesson-notes", frag_chunk, frag_sent)),
        CARD_ID,
        [SENSE],
        {"друзями"},
        LINK,
    )
    assert res_frag["state"] == "pending_admission"
    assert res_frag["reason"] == "sentence_fragment"

    # 3. Level check stays unchanged: a B2 word in a learner book line-filling sentence stays refused.
    b2_chunk = "909. фіоле́товий  purple\nУ не́ї надзвича́йне фіоле́тове воло́сся.\n"
    b2_sent = "У не́ї надзвича́йне фіоле́тове воло́сся."
    readers_b2 = _FakeReaders(
        rows={
            ("textbooks", 56620): _textbook_row(56620, b2_chunk, grade="", source_file="anna-ohoiko-1000-words-2nd-ed")
        },
        vesum={"надзвичайне": [{"lemma": "надзвичайний", "tags": "adj:n:v_naz"}]},
        puls={"надзвичайний": "B2"},
    )
    res_b2 = examples.admit(
        readers_b2,
        _approved_pick(b2_sent, _learner_passage(56620, "anna-ohoiko-1000-words-2nd-ed", b2_chunk, b2_sent)),
        CARD_ID,
        [SENSE],
        {"фіолетове"},
        LINK,
    )
    assert res_b2["state"] == "pending_admission"
    assert res_b2["reason"] == "sentence_not_a1_readable"


def test_f5_broad_translator_credits_and_store_russian_authors_refused_without_blocking_ukrainian() -> None:
    """Defect class (F5): dictionary quotations carrying translator credits (пер., перекл., Переклад)
    or Russian-language authors found in СУМ-20/ВТС slip past the filter, or Ukrainian homonymous
    surnames are falsely blocked."""
    quote = "Чиста вода тече в річці"
    for attr, expected in (
        ("Гоголь, Тарас Бульба, пер.", "dictionary_russian_translation"),
        ("Переклад М. Лукаша", "dictionary_russian_translation"),
        ("перекл. І. Франка", "dictionary_russian_translation"),
        ("М. Островський", "dictionary_russian_or_soviet_author"),
        ("Фурманов, Чапаєв", "dictionary_russian_or_soviet_author"),
        ("Ф. Достоєвський", "dictionary_russian_or_soviet_author"),
        ("В. Лихоносов", "dictionary_russian_or_soviet_author"),
        ("Є. Драбкіна", "dictionary_russian_or_soviet_author"),
        ("М. Богучаров", "dictionary_russian_or_soviet_author"),
        ("В. Добровольський", "dictionary_russian_or_soviet_author"),
        ("В. Воскобойников", "dictionary_russian_or_soviet_author"),
        ("С. Іванов", "dictionary_russian_or_soviet_author"),
        ("Б. Камов", "dictionary_russian_or_soviet_author"),
        ("М. Колесников", "dictionary_russian_or_soviet_author"),
        ("І. Стаднюк", "dictionary_russian_or_soviet_author"),
        ("В. Попов", "dictionary_russian_or_soviet_author"),
        ("Ф. Панфьоров", "dictionary_russian_or_soviet_author"),
    ):
        article = f"ВОДА́, и́, ж. 1. Рідина. {quote} ({attr})."
        start = article.index(quote)
        readers = _FakeReaders(rows={("sum20_articles", 55): (55, "вода", article, "")})
        passage = {
            "table": "sum20_articles",
            "id": 55,
            "chunk_sha256": examples.text_sha256(article),
            "span": [start, start + len(quote)],
        }
        res = examples.admit(readers, _approved_pick(quote, passage), CARD_ID, [SENSE], {"вода"}, LINK)
        assert res["state"] == "pending_admission", (attr, res)
        assert res["reason"] == expected, (attr, res)

    # Ukrainian authors with similar surnames stay admitted.
    for uk_author in ("С. Добровольський", "В. Іванович", "П. Колесник", "О. Гончар"):
        article = f"ВОДА́, и́, ж. 1. Рідина. {quote} ({uk_author})."
        start = article.index(quote)
        readers = _FakeReaders(rows={("sum20_articles", 56): (56, "вода", article, "")})
        passage = {
            "table": "sum20_articles",
            "id": 56,
            "chunk_sha256": examples.text_sha256(article),
            "span": [start, start + len(quote)],
        }
        res = examples.admit(readers, _approved_pick(quote, passage), CARD_ID, [SENSE], {"вода"}, LINK)
        assert res["state"] == "admitted", (uk_author, res)


def test_tatoeba_refuses_missing_native_declaration_unknown_or_russian_hop_and_changed_bytes(tmp_path):
    import json
    from pathlib import Path

    from scripts.atlas.a1_v9 import sources

    path = tmp_path / "source.jsonl"
    committed_rows = Path(__file__).resolve().parents[2] / sources.TATOEBA_FILE
    with committed_rows.open(encoding="utf-8", newline="\n") as stream:
        raw = next(line for line in stream if json.loads(line)["id"] == 11105487)
    row = json.loads(raw)
    assert row["text"] == "Кіт побіг під стіл."
    assert row["chunk_sha256"] == "340b81f39caa29263a368d2c59988e92715f7b45288e98cedee905231d136aa3"
    assert row["trail"] == [{"id": 11105487, "lang": "ukr"}, {"id": 11105353, "lang": "eng", "original": True}]
    path.write_text(raw)
    assert sources.load_tatoeba(path)[11105487] == {"table": "tatoeba", **row}
    # A Unicode line separator after a record is invalid JSON, not a JSONL terminator.
    path.write_text(raw.rstrip("\n") + "\u2028")
    with pytest.raises(sources.Refusal, match="tatoeba_file_malformed"):
        sources.load_tatoeba(path)
    start, end = row["trail"]
    # Any native contributor, a longer chain and a Ukrainian original are fine.
    longer = {**row, "id": 11105488, "contributor": "another"}
    longer["trail"] = [{"id": 11105488, "lang": "ukr"}, {"id": 12, "lang": "epo"}, end]
    own = {**row, "id": 11105489, "origin": "original", "trail": [{"id": 11105489, "lang": "ukr", "original": True}]}
    lines = [json.dumps(r) + "\n" for r in (row, longer, own)]
    path.write_text("".join(lines))
    assert list(sources.load_tatoeba(path)) == [11105487, 11105488, 11105489]
    path.write_text("".join(reversed(lines)))
    with pytest.raises(sources.Refusal, match="tatoeba_not_sorted_by_id"):
        sources.load_tatoeba(path)
    unmarked = {k: v for k, v in end.items() if k != "original"}
    for change in (
        {"origin": "unknown"},
        {"origin": "original"},
        {"contributor": ""},
        {"contributor": None},
        {"license": "CC0"},
        {"native_language": None},
        {"native_language": "rus"},
        {"trail": []},
        {"trail": None},
        {"trail": [start]},
        {"trail": [{**start, "original": True}]},
        {"trail": [start, unmarked]},
        {"trail": [start, {**end, "original": False}]},
        {"trail": [start, {**end, "lang": "rus"}]},
        {"trail": [start, {**end, "lang": "und"}]},
        {"trail": [start, {**end, "lang": None}]},
        {"trail": [start, {"id": 12, "lang": "rus"}, end]},
        {"trail": [start, {"id": 12}, end]},
        {"trail": [start, {**start, "lang": "eng"}, end]},
        {"trail": [{**start, "lang": "bel"}, end]},
        {"trail": [end, start]},
        {"trail": [start, "eng"]},
        {"note": "approved"},
        {"text": row["text"] + " "},
        {"chunk_sha256": "0" * 64},
        {"id": True},
    ):
        path.write_text(json.dumps({**row, **change}))
        with pytest.raises(sources.Refusal, match="tatoeba_source_mismatch"):
            sources.load_tatoeba(path)
    for malformed in (
        b"",
        b"{}",
        b"null",
        b"{",
        b"\xff",
        (raw + raw).encode(),
        (raw + "\n").encode(),
        b'{"id":1,"id":2}',
    ):
        path.write_bytes(malformed)
        with pytest.raises(sources.Refusal, match="tatoeba_"):
            sources.load_tatoeba(path)


def test_tatoeba_whole_passage_and_independent_approval_cannot_move_to_another_sense_or_link():
    from pathlib import Path

    from scripts.atlas.a1_v9 import sources

    cid = "wc_taa4wktn255b"
    readers = _FakeReaders()
    readers.tatoeba = sources.load_tatoeba(Path(__file__).resolve().parents[2] / sources.TATOEBA_FILE)
    row = readers.tatoeba[11105487]
    text = row["text"]
    passage = examples.passage_ref(row, [0, len(text)])
    sense = {"sense_id": "s1", "definition": "Нижче якого спрямована дія."}
    pick = _approved_pick(text, passage, sense=sense)
    pick["review"]["value_sha256"] = examples.review_value(cid, text, passage, sense, LINK)

    def check(admission=pick, *, card=cid, selected=sense, link=LINK, book=False):
        return examples.admit(readers, admission, card, [selected], {"під"}, link, has_approved_book=book)

    approved = check()
    assert approved["state"] == "admitted"
    assert approved["attribution"] == "Tatoeba, речення 11105487, deniko, CC BY 2.0 FR"
    assert approved["tatoeba"]["trail"] == row["trail"]
    assert check(book=True)["reason"] == "tatoeba_not_needed_approved_book"
    assert check({**pick, "pair": True})["reason"] == "tatoeba_whole_sentence_required"
    assert (
        check({**pick, "text": text[:-1], "passage": {**passage, "span": [0, len(text) - 1]}})["reason"]
        == "tatoeba_whole_sentence_required"
    )
    assert check({**pick, "passage": {**passage, "chunk_sha256": "0" * 64}})["reason"] == "admission_passage_changed"
    assert check({**pick, "passage": {**passage, "id": 11105353}})["reason"] == "admission_passage_missing"
    assert check({**pick, "review": {}})["reason"] == "admission_review_missing"
    assert check({**pick, "contributor": {"model": "gpt-6.3-astra"}})["reason"] == "admission_review_not_independent"
    # Any card may use a sentence, but only with an approval of its own.
    other = {**pick, "review": {**pick["review"]}}
    other["review"]["value_sha256"] = examples.review_value(CARD_ID, text, passage, sense, LINK)
    assert check(other, card=CARD_ID)["state"] == "admitted"
    assert check(card=CARD_ID)["reason"] == "admission_review_reopened"
    moved = check({**pick, "sense_id": "s2"}, selected={**sense, "sense_id": "s2"})
    assert moved["reason"] == "admission_review_reopened"
    assert check(link="f" * 64)["reason"] == "admission_review_reopened"
    assert check(selected=SENSE)["reason"] == "admission_review_reopened"
    row["native_language"] = None
    assert check()["reason"] == "example_outside_corpus"


def test_name_examples_require_the_capitalized_target_and_do_not_excuse_unknown_non_targets():
    readers = _FakeReaders(puls={"максим": "C1", "кімнаті": "A1"})
    for text, form in (("Макси́м у свої́й кімна́ті.", "Максим"), ("У ме́не є кварти́ра у Льво́ві.", "Львові")):
        assert examples.sentence_problem(readers, text, {form}, require_vesum_all=True) is None
        assert examples.sentence_problem(readers, text.lower(), {form}) is not None
        assert examples.sentence_problem(readers, text, {"Львову"}) == "sentence_without_lexeme_form"
    assert examples.sentence_problem(readers, "Макси́м у свої́й кімна́ті.", {"кімнаті"}) == "sentence_not_a1_readable"


VESUM_NAMES = {
    "Києві": [{"lemma": "Київ", "tags": "noun:inanim:m:v_mis:prop:geo"}],
    "києві": [],
    "Мері": [{"lemma": "Мері", "tags": "noun:anim:f:v_naz:nv:prop:fname"}],
    "мері": [{"lemma": "мер", "tags": "noun:anim:m:v_mis"}, {"lemma": "меря", "tags": "noun:anim:p:v_naz:xp1"}],
    "Том": [{"lemma": "Том", "tags": "noun:anim:m:v_naz:prop:fname"}],
    "том": [{"lemma": "том", "tags": "noun:inanim:m:v_naz"}],
    "Кей": [{"lemma": "Кей", "tags": "noun:anim:f:v_naz:nv:prop:fname"}],
    "Франка": [{"lemma": "Франко", "tags": "noun:anim:m:v_rod:prop:lname"}],
    "Роман": [{"lemma": "Роман", "tags": "noun:anim:m:v_naz:prop:fname"}],
    "роман": [{"lemma": "роман", "tags": "noun:inanim:m:v_naz"}],
    "поезій": [{"lemma": "поезія", "tags": "noun:inanim:p:v_rod"}],
    "Слава": [{"lemma": "Слава", "tags": "noun:anim:f:v_naz:prop:fname"}],
    "слава": [{"lemma": "слава", "tags": "noun:inanim:f:v_naz"}],
    "Україні": [{"lemma": "Україна", "tags": "noun:inanim:f:v_dav:prop:geo"}],
    "Зоряна": [{"lemma": "Зоряна", "tags": "noun:anim:f:v_naz:prop:fname"}],
    "зоряна": [{"lemma": "зоряний", "tags": "adj:f:v_naz"}],
    "Книга": [],
    "книга": [{"lemma": "книга", "tags": "noun:inanim:f:v_naz"}],
    "купив": [{"lemma": "купити", "tags": "verb:perf:past:m"}],
    "купила": [{"lemma": "купити", "tags": "verb:perf:past:f"}],
    "купили": [{"lemma": "купити", "tags": "verb:perf:past:p"}],
    "Адамі": [{"lemma": "Адамі", "tags": "noun:anim:m:v_naz:nv:prop:lname"}],
    "адамі": [{"lemma": "адам", "tags": "noun:inanim:m:v_mis"}],
    "Н": [],
    "н": [],
    "НЯМ": [],
    "Гц": [],
    "гц": [],
    "ням": [],
    "Риби": [{"lemma": "Риби", "tags": "noun:inanim:p:v_naz:prop:geo"}],
    "риби": [{"lemma": "риба", "tags": "noun:inanim:p:v_naz"}],
    "Віри": [{"lemma": "Віра", "tags": "noun:anim:f:v_rod:prop:fname"}],
    "віри": [{"lemma": "віра", "tags": "noun:inanim:f:v_rod"}],
    "Егон": [],
    "егон": [],
    "Українець": [],
    "кг": [{"lemma": "кг", "tags": "noun:inanim:m:v_naz:nv:abbr"}],
    "ц": [{"lemma": "ц", "tags": "noun:inanim:m:v_naz:nv:abbr"}],
}


@pytest.mark.parametrize(
    ("sentence", "readable"),
    [
        ("Ми купили хліб у Києві.", True),
        ("Адамі купила хліб.", True),  # адам stands only in an oblique case; Адамі is the name's own form
        ("Мері Кей купила хліб.", True),  # меря has a nominative, but the next name settles it
        ("Мері купила хліб.", True),  # first name in nominative citation form before singular verb
        ("Том купив хліб.", True),  # first name in nominative citation form (not a numbered volume)
        ("Роман Франка купили.", False),  # a book by Франко, not a person: the next noun is oblique
        ("Том поезій купили.", False),  # a volume of poetry: oblique noun follows
        ("Том 2 купили.", False),  # a numbered volume: digit follows
        ("Том II купили.", False),  # a numbered volume: Roman numeral follows
        ("Роман купили.", False),  # plural verb cannot have singular animate first name as subject
        ("Слава Україні.", False),  # oblique dative noun follows
        ("Зоряна купила хліб.", False),  # ordinary reading includes an adjective
        ("Книга купила хліб.", False),  # common noun at sentence start that is no name
        ("Пан Егон купив хліб.", True),  # VESUM has the word in neither case
        ("Ми купили 2 кг хліба.", True),
        ("Ми купили 2 ц хліба.", False),  # a sign outside the closed list
        ("Ми купили 800 Н хліба.", False),  # the same, unknown to VESUM in either case
        ("Ми купили 800 Гц хліба.", False),
        ("Ми купили НЯМ хліба.", False),
        ("Риби купили хліб.", False),  # an ordinary word with a capital only because it opens the sentence
        ("Віри купили хліб.", False),
        ("Мама сказала: «Риби купили хліб».", False),
        ("Тут Українець купив хліб.", False),  # an ordinary word written with a capital
        ("Егон купив хліб.", False),  # an unknown word at the start may be a damaged one
    ],
)
def test_names_and_measure_signs_are_known_words_but_an_ordinary_word_is_not_a_name(sentence: str, readable: bool):
    """Defect class: sentence-initial first names (Том, Мері) are misread as common nouns, or common nouns / volume phrases at sentence start slip through as names."""
    hard = {"мер": "C1", "риба": "C1", "віра": "C1", "українець": "B1", "егон": "C1", "ц": "C1"}
    hard |= dict.fromkeys(
        ("меря", "адам", "роман", "том", "поезія", "слава", "зоряний", "книга", "н", "гц", "ням"), "B2"
    )
    readers = _FakeReaders(vesum=VESUM_NAMES, puls=hard)
    words = examples._words_to_know(readers, sentence, {"хліб", "хліба"})
    assert (examples.level_problem(readers, words) is None) is readable


def test_unknown_capitalised_word_stays_refused_in_a_learner_book_that_can_be_damaged():
    readers = _FakeReaders(vesum=VESUM_NAMES)
    assert examples.sentence_problem(readers, "Пан Егон купив хліб.", {"хліб"}) is None
    assert (
        examples.sentence_problem(readers, "Пан Егон купив хліб.", {"хліб"}, require_vesum_all=True)
        == "sentence_unknown_vesum_word"
    )


ARTICLE = "ДЖМІЛЬ, я, ч. Комаха родини бджолиних."
GLOSS = "Комаха родини бджолиних."


def _marked(word: str = "джміль", *, recognisable: bool = False, **meaning: str) -> dict[str, Any]:
    start = ARTICLE.index(GLOSS)
    return {
        "word": word,
        "recognisable": recognisable,
        "meaning": {
            "lemma": "джміль",
            "locator": f"sum20_articles:7 [{start}:{start + len(GLOSS)}]",
            "definition_sha256": examples.text_sha256(GLOSS),
            **meaning,
        },
    }


POINTERS = {
    1: ("ДЖМІЛЬ", "ДЖМІЛЬ див. чмі́ль."),
    2: ("ЧМІЛЬ", f"ЧМІЛЬ, я, ч. {GLOSS}"),
    3: ("ЧМІЛЬ", "ЧМІЛЬ, я, ч. Те саме, що комаха."),
    4: ("СТІЛ", f"СТІЛ, а, ч. {GLOSS}"),
    5: ("ДЖМІЛЬ", "ДЖМІЛЬ, я, ч. Волохатий чміль."),
    6: ("ДЖМІЛЬ", "ДЖМІЛЬ, я, ч. Підсил. до чміль; волохатий чміль."),
}


def _place(row_id: int, text: str) -> dict[str, str]:
    start = POINTERS[row_id][1].index(text)
    return {
        "locator": f"sum20_articles:{row_id} [{start}:{start + len(text)}]",
        "definition_sha256": examples.text_sha256(text),
    }


@pytest.mark.parametrize(
    ("definition", "pointer", "explained"),
    [
        (_place(2, GLOSS), _place(1, "див. чмі́ль."), True),
        (_place(2, GLOSS), None, False),  # another word, and no article that points there
        (_place(4, GLOSS), _place(1, "див. чмі́ль."), False),  # not the word the article names
        (_place(2, GLOSS), _place(5, "Волохатий чміль."), False),  # an article that explains and does not point
        (_place(2, GLOSS), {**_place(1, "див. чмі́ль."), "definition_sha256": "0" * 64}, False),
        (_place(1, "див. чмі́ль."), None, False),  # a bare pointer explains nothing
        (_place(3, "Те саме, що комаха."), _place(1, "див. чмі́ль."), False),  # a pointer to a pointer
        (_place(6, "Підсил. до чміль; волохатий чміль."), None, True),  # it points and then explains
    ],
)
def test_marked_word_takes_the_meaning_of_another_word_only_where_its_own_article_points(
    definition, pointer, explained
):
    readers = _FakeReaders(rows={("sum20_articles", n): (n, *row, "") for n, row in POINTERS.items()})
    meaning = {"lemma": "джміль", **definition, **({"pointer": pointer} if pointer else {})}
    above = {"word": "джміль", "recognisable": True, "meaning": meaning}
    assert examples.above_level_flag(above) == above
    gloss = examples.marked_word_gloss(readers, above)
    assert (gloss is not None) is explained
    if explained and pointer:
        assert (gloss["definition"], gloss["pointer"]["text"], gloss["pointer"]["target"]) == (
            GLOSS,
            "див. чмі́ль.",
            "чміль",
        )
        for broken in ({}, {"locator": "x"}, {**pointer, "definition_sha256": ""}, "див."):
            assert examples.above_level_flag({**above, "meaning": {**meaning, "pointer": broken}}) is None


def test_level_of_a_marked_word_is_that_of_the_approved_meaning_not_of_a_twin_form():
    """Defect class: «діє» passes as дія (B1) although the readers approved діяти (B2)."""
    twins = [{"lemma": "дія", "tags": "noun:inanim:f:v_dav"}, {"lemma": "діяти", "tags": "verb:imperf:pres:s:3"}]
    readers = _FakeReaders(vesum={"діє": twins}, puls={"діє": "B2", "дія": "B1", "діяти": "B2"})
    assert examples.level_problem(readers, ["діє"], _marked("діє", lemma="діяти")) == "above_level_too_hard"
    assert examples.level_problem(readers, ["діє"], _marked("діє", lemma="дія")) is None
    assert examples.level_problem(readers, ["діє"], _marked("діє", lemma="діяти", recognisable=True)) is None


@pytest.mark.parametrize(
    ("sentence", "level", "above", "reason"),
    [
        ("У хаті сидить джміль.", "B1", _marked(), None),
        ("У хаті сидить джміль.", "C1", _marked(recognisable=True), None),
        ("У хаті сидить джміль.", "C1", _marked(), "above_level_too_hard"),
        ("У хаті сидить джміль.", "B1", None, "sentence_not_a1_readable"),
        ("У хаті сидить старезний джміль.", "B1", _marked(), "above_level_word_mismatch"),
        ("У хаті сидить стіл.", "B1", _marked(), "above_level_word_mismatch"),
        ("У хаті сидить джміль.", "B1", _marked("старезний"), "above_level_word_mismatch"),
        ("У хаті сидить джміль.", "B1", {"word": "джміль"}, "above_level_malformed"),
        (
            "У хаті сидить джміль.",
            "B1",
            {"word": "джміль", "recognisable": False},
            "marked_word_meaning_missing",
        ),
        ("У хаті сидить джміль.", "B1", _marked(definition_sha256="0" * 64), "marked_word_meaning_changed"),
        ("У хаті сидить джміль.", "B1", _marked(lemma="стіл"), "marked_word_meaning_changed"),
        ("У хаті сидить джміль.", "B1", _marked(locator="sum20_articles:8 [14:38]"), "marked_word_meaning_changed"),
    ],
)
def test_exactly_one_marked_word_above_a1_with_its_dictionary_meaning(sentence, level, above, reason):
    readers = _FakeReaders(
        rows={
            ("textbooks", 1): _textbook_row(1, sentence),
            ("sum20_articles", 7): (7, "ДЖМІЛЬ", ARTICLE, ""),
            ("sum20_articles", 8): (8, "СТІЛ", ARTICLE, ""),
        },
        puls={"джміль": level, "старезний": "B1"},
    )
    passage = _textbook_passage(1, sentence, sentence)
    pick = _approved_pick(sentence, passage)
    if above is not None:
        pick["above_level"] = above
        pick["review"]["value_sha256"] = examples.review_value(CARD_ID, sentence, passage, SENSE, LINK, above)
    got = examples.admit(readers, pick, CARD_ID, [SENSE], {"хаті"}, LINK)
    assert got["reason"] == reason
    if reason is None:
        assert got["above_level"]["gloss"]["definition"] == GLOSS
        beside = examples.admit(readers, pick, CARD_ID, [SENSE], {"хаті"}, LINK, has_readable_first=True)
        assert beside["reason"] == "above_level_not_needed"
        # The approval covers the marked word: it cannot be added to, or taken from, an approved sentence.
        other = {**pick, "above_level": _marked(recognisable=not above["recognisable"])}
        if level == "B1":
            assert examples.admit(readers, other, CARD_ID, [SENSE], {"хаті"}, LINK)["reason"] == (
                "admission_review_reopened"
            )


@pytest.fixture
def puls_reader() -> sources.SourceReaders:
    """Real lookup over rows spelled exactly as the downloaded PULS table stores them."""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE puls_cefr (word TEXT, level TEXT, pos TEXT DEFAULT '')")
    conn.executemany(
        "INSERT INTO puls_cefr VALUES (?, ?, ?)",
        [
            ("вже, уже", "A1", "прислівник"),
            ("іти, йти", "A1", "дієслово (недок.)"),
            ("і, й", "B1", "сполучник"),
            ("і, й", "A1", "сполучник"),
            ("п&#39;ять", "A1", "числівник"),
            ("Привіт!", "A1", "вигук"),
            ("люкс", "A2", "іменник"),
            ("Люкс!", "B2", "вигук"),
            ("ітися, йтися", "A1", "дієслово"),
            ("йтися", "B1", "дієслово"),
            ("перед тим, як", "B1", "сполучник"),
            ("камера схову", "B1", "іменник"),
            ("рука", "B1", "іменник"),
            ("рука", "A1", "іменник"),
            ("рука", "B2", "іменник"),
            ("Європа", "A1", "іменник"),
            ("Cпасибі!", "A2", "вигук"),  # Latin C (U+0043) stored in puls_cefr
            ("спасибі", "B2", "іменник"),
            ("OK!", "A1", "вигук"),  # pure Latin must not be transliterated into Cyrillic
        ],
    )
    reader = sources.SourceReaders.__new__(sources.SourceReaders)
    reader.sources = conn
    return reader


@pytest.mark.parametrize(
    ("word", "level"),
    [
        *((word, "A1") for word in ("вже", "уже", "іти", "йти", "й", "п'ять", "п’ять", "пʼять", "привіт")),
        ("спасибі", "A2"),
        # A word with its own row keeps that level over a shared variant row; several own rows give the lowest one.
        ("йтися", "B1"),
        ("люкс", "A2"),
        ("рука", "A1"),
        ("Європа", "A1"),
        ("камера схову", "B1"),
        # Only inside a phrase, only the beginning of a variant, or pure Latin: no level.
        *((word, None) for word in ("камера", "схову", "як", "перед", "перед тим", "вж", "йт", "п", "європа", "ок")),
    ],
)
def test_puls_level_reads_stored_spellings(puls_reader: sources.SourceReaders, word: str, level: str | None) -> None:
    """Defect class: a word stored as a variant, with a coded apostrophe or with its mark has no level,
    or a word gets a level that PULS does not print for it."""
    assert puls_reader.puls_level(word) == level


def test_puls_level_respects_word_class_on_multiple_own_rows(puls_reader: sources.SourceReaders) -> None:
    """Defect class: a word with noun and interjection own rows ignores the caller's word class."""
    assert puls_reader.puls_level("спасибі") == "A2"
    assert puls_reader.puls_level("спасибі", pos="вигук") == "A2"
    assert puls_reader.puls_level("спасибі", pos="іменник") == "B2"
    assert puls_reader.puls_level("люкс") == "A2"
    assert puls_reader.puls_level("люкс", pos="іменник") == "A2"
    assert puls_reader.puls_level("люкс", pos="вигук") == "B2"


def test_sentence_with_variant_and_apostrophe_words_is_readable(puls_reader: sources.SourceReaders) -> None:
    """Defect class: an A1 sentence is refused because PULS stores its words as variants or in code."""
    readers = _FakeReaders()
    readers.puls_level = puls_reader.puls_level  # type: ignore[method-assign]
    assert examples.a1_readable(readers, ["вже", "п'ять"])
    assert not examples.a1_readable(readers, ["вже", "камера"])
