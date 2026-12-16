"""Defect-class tests for design v9 §6.A example admission (2026-12-16 rule, synthetic fixtures only)."""

from __future__ import annotations

from typing import Any

import pytest

from scripts.atlas.a1_v9 import examples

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
            98261,
            "4. Прочитайте текст і виконайте завдання (деякі розділові знаки пропущено).\n"
            "Б. Розставте розділові знаки й прокоментуйте їх.\n"
            "У лісі квітнуть підсніжники.\n",
            "punctuation_or_boundary_restoration",
        ),
        (
            98379,
            "1. Перепишіть речення й розставте розділові знаки.\nУ лісі квітнуть підсніжники.\n",
            "punctuation_or_boundary_restoration",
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
            79009,
            "257. Перепишіть речення, розставляючи розділові знаки.\n"
            "8. Ти засмієшся я заплачу.\n"
            "У лісі квітнуть підсніжники.\n",
            "punctuation_or_boundary_restoration",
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
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці (із журн.).",
            "Чиста вода тече в річці",
            "dictionary_anonymous_source",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці (з навч. літ.).",
            "Чиста вода тече в річці",
            "dictionary_anonymous_source",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці (з наук. літ.).",
            "Чиста вода тече в річці",
            "dictionary_anonymous_source",
        ),
        (
            "ВОДА́, и́, ж. 1. Рідина. Чиста вода тече в річці (з усн. мови).",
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
