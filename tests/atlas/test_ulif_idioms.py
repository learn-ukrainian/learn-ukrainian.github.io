"""Tests for scripts/atlas/ulif_idioms (#14568)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.atlas.ulif_idioms.build import build_idioms_dataset
from scripts.atlas.ulif_idioms.clean import (
    FRAZ_2003_SOURCE_ID,
    RESIDUAL_CONTROL_RE,
    ULIF_SOURCE_ID,
    clean_frazeolohichnyi_definition,
    clean_frazeolohichnyi_headwords,
    clean_ulif_pcl_html,
    meaning_is_damaged,
    parse_idiom_article,
    validate_no_forbidden_sources,
)
from scripts.atlas.ulif_idioms.corpus_freq import build_fts5_phrase_query, score_idioms_in_corpus
from scripts.atlas.ulif_idioms.extract import (
    UlifFirstEntryText,
    UlifIdiomLink,
    UlifPhraseologyCorpus,
    load_ulif_word_entries,
    normalize_idiom_key,
    parse_phraseology_page_html,
    place_links,
)
from scripts.atlas.ulif_idioms.fetch import (
    LEDGER_FILENAME,
    IdiomFetchLedger,
    OpenFetchTarget,
    build_open_fetch_list,
    fetch_open_idioms,
)
from scripts.atlas.ulif_idioms.match import (
    EquivalenceProof,
    Fraz2003Article,
    Fraz2003Index,
    expand_headword_formula,
    match_all_ulif_idioms,
    norm_euphony,
    norm_punct,
    prove_ulif_2003_equivalence,
)
from scripts.lexicon import ulif_raw_cache
from scripts.lexicon.runner import fetch_ulif_homonyms as fuh


def test_clean_frazeolohichnyi_headwords_strips_lingvo_xml_and_braces() -> None:
    """Defect class: Lingvo XML/brace control markup leaks into idiom headwords."""
    raw = "<ID>1</ID>|<fna>Робінзон на безлюдному острові</fna>|<fras>}}|Робінзон на безлюдному острові {{</fras>}}"
    assert clean_frazeolohichnyi_headwords(raw) == ["Робінзон на безлюдному острові"]


def test_clean_frazeolohichnyi_definition_converts_stress_brackets_and_splits_merged_homonyms() -> None:
    """Defect class: Lingvo DSL stress/bracket marks remain or merged homonym entries stay concatenated."""
    raw = (
        "1 зат[']я[/']гується петл[']я[/'] (з[']а[/']шморг і т.ін.). "
        "Стає все гіршим. — Значить, затягується петля (А. Шиян). "
        "{{зат{[']}я{[/']}гується з{[']}а{[/']}шморг}} "
        "2 затяг[']а[/']ти ≤туго≥ петл[']ю[/']. Душити."
    )
    articles = clean_frazeolohichnyi_definition(raw)
    assert len(articles) == 2
    # Three articles of the store lack the separator between the two homonyms.
    assert clean_frazeolohichnyi_definition(raw.replace(raw[raw.index("{{") : raw.index("}}") + 3], "")) == articles
    assert articles[0].startswith("1 затя\u0301гується петля\u0301 (за\u0301шморг і т.ін.).")
    assert articles[1] == "2 затяга\u0301ти [туго] петлю\u0301. Душити."
    for art in articles:
        assert not RESIDUAL_CONTROL_RE.search(art)


def test_clean_ulif_pcl_html_collapses_double_acute_and_strips_tags() -> None:
    """Defect class: ULIF double combining acute or HTML tags survive into cleaned idiom text."""
    raw_html = (
        '<P><B><A onclick="href=\'dictua.aspx?uid=8095\'">би\u0301\u0301ти</A> '
        '<A onclick="href=\'dictua.aspx?uid=63310\'">ключе\u0301\u0301м</A>.</B> '
        "Виявлятися на всю силу. Життя ключем б’є! (<A>Панас</A>&nbsp;<A>Мирний</A>).</P>"
    )
    cleaned = clean_ulif_pcl_html(raw_html)
    assert "\u0301\u0301" not in cleaned
    assert "<" not in cleaned
    assert cleaned == "би\u0301ти ключе\u0301м. Виявлятися на всю силу. Життя ключем б’є! (Панас Мирний)."


def test_clean_frazeolohichnyi_definition_repairs_misprinted_full_stops() -> None:
    """Defect class: a misprint of the store puts a quotation or the rest of the idiom into the meaning."""
    mamai = "як (мов, наче і т.ін.). Мам[']а[/']й пройш[']о[/']в (погул[']я[/']в і т.ін.), несхв. Нічого не лишилося."
    burns = "гор[']и[/']ти у рук[']а[/']х у кого. Виконується швидко й успішно\u05b4 Тепер усе горіло в його руках."
    senses = []
    for raw in (mamai, burns):
        (article,) = clean_frazeolohichnyi_definition(raw)
        senses += [s.sense for s in parse_idiom_article(article, source_id=FRAZ_2003_SOURCE_ID).senses]
    assert senses == ["Нічого не лишилося.", "Виконується швидко й успішно."]


def test_parse_idiom_article_separates_headword_grammar_numbered_senses_and_authors() -> None:
    """Defect class: senses, grammar notes, examples, and authors are collapsed or truncated."""
    text = (
        "аби день до ве\u0301чора. "
        "1. зі сл. роби\u0301ти, працюва\u0301ти і под. Недбало, абияк, мляво. "
        "— Роблять аби день до вечора (В. Минко); — І ти вже махаєш косою аби день до вечора (М. Стельмах). "
        "2. зі сл. жи\u0301ти. Безрадісно, без перспектив. Живе аби день до вечора (З газети)."
    )
    parsed = parse_idiom_article(text, source_id=FRAZ_2003_SOURCE_ID)
    assert parsed.headword_formula == "аби день до ве\u0301чора"
    assert parsed.grammar_note == ""
    assert len(parsed.senses) == 2
    assert parsed.senses[0].number == 1
    assert parsed.senses[0].grammar_note == "зі сл. роби\u0301ти, працюва\u0301ти і под"
    assert parsed.senses[0].sense == "Недбало, абияк, мляво."
    assert [(e.text, e.author) for e in parsed.senses[0].examples] == [
        ("— Роблять аби день до вечора", "В. Минко"),
        ("— І ти вже махаєш косою аби день до вечора", "М. Стельмах"),
    ]
    assert parsed.senses[1].number == 2
    assert parsed.senses[1].grammar_note == "зі сл. жи\u0301ти"
    assert parsed.senses[1].sense == "Безрадісно, без перспектив."
    assert [(e.text, e.author) for e in parsed.senses[1].examples] == [
        ("Живе аби день до вечора", "З газети"),
    ]
    assert parsed.clean_text == text


def test_parse_idiom_article_rejects_forbidden_sources_and_uncleaned_markup() -> None:
    """Defect class: СУМ-11, old Atlas articles, Russian sources, or uncleaned DSL bypass guard."""
    with pytest.raises(ValueError, match="forbidden"):
        validate_no_forbidden_sources("sum11")
    with pytest.raises(ValueError, match="forbidden"):
        parse_idiom_article("слово. Значення (СУМ-11).", source_id=ULIF_SOURCE_ID)
    with pytest.raises(ValueError, match="uncleaned control marks"):
        parse_idiom_article("сл[']о[/']во. Значення.", source_id=FRAZ_2003_SOURCE_ID)


def test_parse_phraseology_page_html_extracts_all_options_and_pcl() -> None:
    """Defect class: phras_lb options or div.p_cl text missed from ULIF HTML."""
    page_html = (
        '<div class="p_cl"><p><b>би\u0301ти ключе\u0301м.</b> Виявлятися сильно.</p></div>'
        '<select name="ctl00$ContentPlaceHolder1$phras_lb" id="ContentPlaceHolder1_phras_lb">'
        '<option value="би\u0301ти ключе\u0301м">би\u0301ти ключе\u0301м</option>'
        '<option value="дава\u0301ти ключ">дава\u0301ти ключ </option>'
        "</select>"
    )
    options, pcl = parse_phraseology_page_html(page_html)
    assert options == [("би\u0301ти ключе\u0301м", False), ("дава\u0301ти ключ", False)]
    assert pcl == "би\u0301ти ключе\u0301м. Виявлятися сильно."


def _add_word_forms(sources_db: Path, vesum_db: Path, entries: dict[str, str], vesum: str) -> None:
    """Store ULIF entries as ``{"замок#2": "за\u0301мок за\u0301мки"}`` (headword first) and VESUM as ``lemma`` or ``lemma=form``."""
    with sqlite3.connect(sources_db) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS ulif_dictua_entries (
                id INTEGER PRIMARY KEY, normalized_query TEXT, homonym_index INTEGER,
                canonical_headword TEXT, grammatical_label TEXT, sense_gloss TEXT
            );
            CREATE TABLE ulif_forms (entry_id INTEGER, form_unstressed TEXT, form_stressed TEXT);
            """
        )
        for entry_id, (key, forms) in enumerate(entries.items(), start=1):
            spelling, homonym = key.split("#")
            row = (entry_id, spelling, int(homonym), forms.split()[0], "", "")
            conn.execute("INSERT INTO ulif_dictua_entries VALUES (?, ?, ?, ?, ?, ?)", row)
            rows = [(entry_id, form.replace("\u0301", ""), form) for form in forms.split()]
            conn.executemany("INSERT INTO ulif_forms VALUES (?, ?, ?)", rows)
    with sqlite3.connect(vesum_db) as conn:
        conn.execute("CREATE TABLE forms_all (word_form TEXT, lemma_folded TEXT)")
        rows = [(form or lemma, lemma) for lemma, _, form in (item.partition("=") for item in vesum.split())]
        conn.executemany("INSERT INTO forms_all VALUES (?, ?)", rows)


def test_place_links_compares_the_stress_of_all_forms_and_never_moves_a_link(tmp_path: Path) -> None:
    """Defect class: a link goes on the card of a homonym or of another word that owns the form in the idiom."""
    stores = (tmp_path / "sources.db", tmp_path / "vesum.db")
    _add_word_forms(
        *stores,
        {
            "доходити#1": "дохо\u0301дити дохо\u0301дить",
            "доходити#2": "доходи\u0301ти дохо\u0301дить",
            "замок#2": "за\u0301мок за\u0301мки",
            "замок#3": "замо\u0301к замки\u0301 замко\u0301м",
            "розсипатися#1": "розси\u0301патися",
            "розсипатися#2": "розси\u0301патися",
            "розсипатися#4": "розсипа\u0301тися",
            "викликати#1": "ви\u0301кликати",
            "викликати#2": "виклика\u0301ти",
            "голова#1": "голова\u0301 го\u0301ловами",
            "голови#1": "Го\u0301лови Го\u0301ловами",
            "цінити#1": "ціни\u0301ти ціни\u0301",
            "ціна#1": "ціна\u0301 ціни\u0301 ці\u0301ни",
            "чути#1": "чу\u0301ти",
            "чуть#1": "чуть",
            "вона#1": "вона\u0301 її\u0301",
            "перекидом#1": "пере\u0301кидом",
        },
        "доходити замок розсипатися викликати голова голови цінити ціна чути=чуть вона",
    )
    expected = [
        ("доходити#2", "дохо\u0301дити до вух", "several_entries"),
        ("замок#2", "будува\u0301ти пові\u0301тря\u0301ні за\u0301мки", None),
        ("замок#3", "держа\u0301ти під замко\u0301м", None),
        ("розсипатися#1", "розси\u0301патися горо\u0301хом", "several_entries"),
        ("розсипатися#4", "розсипа\u0301тися горо\u0301хом", None),
        ("викликати#1", "ви\u0301кликати вого\u0301нь на се\u0301бе", None),
        ("викликати#2", "виклика\u0301ти вого\u0301нь на се\u0301бе", None),
        ("цінити#1", "і ціни\u0301 нема\u0301", "form_of_another_word"),
        ("чути#1", "чуть світ", "form_of_another_word"),  # ULIF lacks this form of «чути», VESUM has it
        ("голова#1", "над го\u0301ловами", None),
        ("вона#1", "неха\u0301й воно\u0301 гори\u0301ть", "word_not_in_idiom"),
        ("перекидом#1", "аж світ заверті\u0301вся пере\u0301кидом", "word_not_in_vesum"),
    ]
    raw_links = [
        UlifIdiomLink(key[:-2], int(key[-1]), key, order, idiom, normalize_idiom_key(idiom))
        for order, (key, idiom, _reason) in enumerate(expected, start=1)
    ]
    _, homonyms = load_ulif_word_entries(stores[0])
    placed = place_links(raw_links, homonyms_by_spelling=homonyms, sources_db=stores[0], vesum_db=stores[1])
    assert [(lk.entry_key, lk.option_value, lk.wait_reason) for lk in placed] == expected
    assert all((lk.place == "card") == (lk.wait_reason is None) for lk in placed)


def test_expand_headword_formula_handles_brackets_parens_slashes_and_valency() -> None:
    """Defect class: formula expander drops optional brackets, parens, aspect slashes, or leaves valency pronouns."""
    variants = expand_headword_formula(
        "[аж] за (поза) ву\u0301хами (рідше уша\u0301ми) лящи\u0301ть / заляща\u0301ло у кого і без додатка"
    )
    normed = {norm_punct(v) for v in variants}
    assert "аж поза вухами лящить" in normed
    assert "аж поза ушами лящить" in normed
    assert "за вухами залящало" in normed
    assert "аж за вухами лящить" in normed
    assert not any("кого" in v for v in normed)


@pytest.mark.parametrize(
    "call",
    [
        "from scripts.atlas.ulif_idioms.match import expand_headword_formula as f; f(clause)",
        # The unclosed bracket keeps the register splitter from cutting the tail off first.
        "from scripts.atlas.ulif_idioms.clean import parse_idiom_article as f; "
        "f(clause.replace('кого', 'кого (', 1) + '. Значення.', source_id='ulif')",
    ],
    ids=["match", "clean"],
)
def test_repeated_valency_tail_with_foreign_ending_does_not_backtrack_exponentially(call: str) -> None:
    """Defect class: a valency pattern that reads «і без додатка» in two ways needs 2**n steps to reject a tail."""
    # 60 repetitions mean 2**60 steps on an ambiguous pattern, so the generous limit only ends a hung child.
    code = f"clause = 'бити кого' + ' і без додатка' * 60 + 'x'; {call}"
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr


def test_match_all_ulif_idioms_refuses_unverified_proof() -> None:
    """Defect class: 2003 text joined without a passing 200-name equivalence proof."""
    corpus = UlifPhraseologyCorpus(
        page_count=1,
        missing_raw_count=0,
        total_links=1,
        idiom_display_names={"бити ключем": "би\u0301ти ключе\u0301м"},
        idiom_all_display_variants={"бити ключем": ["би\u0301ти ключе\u0301м"]},
        first_entry_texts={},
        raw_links=[],
        word_entries={},
        homonyms_by_spelling={},
    )
    empty_fraz = Fraz2003Index(
        articles={},
        by_exact_word={},
        by_punct_word={},
        by_euph_word={},
        by_bow_word={},
        by_formula_punct={},
        by_formula_euph={},
        by_formula_bow={},
        row_count=0,
    )
    failed_proof = EquivalenceProof(
        sample_size=200,
        total_dual_attested=200,
        same_work_count=100,
        same_work_rate=0.5,
        verified=False,
        mean_full_similarity=0.5,
        median_full_similarity=0.5,
        mean_core_similarity=0.5,
        median_core_similarity=0.5,
        category_counts={"substantive_difference": 100},
        cases=[],
    )
    with pytest.raises(RuntimeError, match="equivalence proof failed"):
        match_all_ulif_idioms(corpus, empty_fraz, proof=failed_proof)


def test_prove_and_match_cascades_exact_formula_euphony_ulif_first_and_open() -> None:
    """Defect class: 2003 text replaces a saved ULIF text, or variant matching skips a tier or misclassifies open items."""
    text_2003 = (
        "[аж] за (поза) ву\u0301хами лящи\u0301ть, жарт. "
        "Жадібно, з великим апетитом. Їсть, аж за вухами лящить (З газети)."
    )
    parsed_2003 = parse_idiom_article(text_2003, source_id=FRAZ_2003_SOURCE_ID)
    art = Fraz2003Article(
        article_id=1,
        row_ids=(10,),
        headwords=("аж за вухами лящить",),
        clean_text=text_2003,
        parsed=parsed_2003,
    )
    fraz = Fraz2003Index(
        articles={1: art},
        by_exact_word={"аж за вухами лящить": [1]},
        by_punct_word={norm_punct("аж за вухами лящить"): [1]},
        by_euph_word={norm_euphony("аж за вухами лящить"): [1]},
        by_bow_word={},
        by_formula_punct={norm_punct(v): [1] for v in expand_headword_formula(parsed_2003.headword_formula)},
        by_formula_euph={norm_euphony(v): [1] for v in expand_headword_formula(parsed_2003.headword_formula)},
        by_formula_bow={},
        row_count=1,
    )
    corpus = UlifPhraseologyCorpus(
        page_count=2,
        missing_raw_count=0,
        total_links=4,
        idiom_display_names={
            "аж за вухами лящить": "аж за ву\u0301хами лящи\u0301ть",
            "аж поза вухами лящить": "аж по\u0301за ву\u0301хами лящи\u0301ть",
            "тільки в уліф": "ті\u0301льки в улі\u0301ф",
            "зовсім невідомий": "зо\u0301всім невідо\u0301мий",
        },
        idiom_all_display_variants={},
        first_entry_texts={
            "аж за вухами лящить": UlifFirstEntryText(
                "аж за вухами лящить", "аж за ву\u0301хами лящи\u0301ть", "вухо", 1, "a" * 64, text_2003
            ),
            "тільки в уліф": UlifFirstEntryText(
                "тільки в уліф",
                "ті\u0301льки в улі\u0301ф",
                "уліф",
                1,
                "b" * 64,
                "ті\u0301льки в улі\u0301ф. Значення з УМІФ.",
            ),
        },
        raw_links=[],
        word_entries={},
        homonyms_by_spelling={},
    )
    proof = prove_ulif_2003_equivalence(corpus, fraz, sample_size=1, min_sample_size=1)
    assert proof.verified is True
    assert proof.same_work_count == 1
    records, tiers = match_all_ulif_idioms(corpus, fraz, proof=proof)
    assert records["аж за вухами лящить"].match_tier == "8_ulif_saved_first_entry"
    assert records["аж за вухами лящить"].source_id == records["аж за вухами лящить"].articles[0].source_id == ULIF_SOURCE_ID
    assert records["аж поза вухами лящить"].match_tier == "4_formula_variant"
    assert records["аж поза вухами лящить"].source_id == FRAZ_2003_SOURCE_ID
    assert records["тільки в уліф"].match_tier == "8_ulif_saved_first_entry"
    assert records["тільки в уліф"].source_id == ULIF_SOURCE_ID
    assert records["зовсім невідомий"].match_tier == "open"
    assert records["зовсім невідомий"].open_reason is not None
    assert tiers["open"] == 1


def test_score_idioms_in_corpus_counts_exact_fts5_chunks_across_present_tables(tmp_path: Path) -> None:
    """Defect class: corpus frequency counter drops FTS tables, mis-quotes apostrophes, or fails on partial fixtures."""
    db_path = tmp_path / "sources.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE VIRTUAL TABLE literary_fts USING fts5(title, text, tokenize='unicode61');
        CREATE VIRTUAL TABLE textbooks_fts USING fts5(title, text, tokenize='unicode61');
        INSERT INTO literary_fts(title, text) VALUES ('t1', 'Вони жили під рукою біля річки.');
        INSERT INTO literary_fts(title, text) VALUES ('t2', 'Усе було під рукою, і робота кипіла.');
        INSERT INTO textbooks_fts(title, text) VALUES ('tb1', 'Фразеологізм під рукою означає близько.');
        INSERT INTO textbooks_fts(title, text) VALUES ('tb2', 'Це ні риба ні м’ясо у реченні.');
        """
    )
    conn.commit()
    conn.close()

    assert build_fts5_phrase_query("під руко\u0301ю") == '"під рукою"'
    scores = score_idioms_in_corpus(
        {
            "під рукою": "під руко\u0301ю",
            "ні риба ні м'ясо": "ні ри\u0301ба ні м'я\u0301со",
            "невідомий зворот": "невідо\u0301мий зворо\u0301т",
        },
        sources_db=db_path,
    )
    assert scores["під рукою"].total_chunks == 3
    assert scores["під рукою"].breakdown == {"literary": 2, "textbooks": 1}
    assert scores["ні риба ні м'ясо"].total_chunks == 1
    assert scores["невідомий зворот"].total_chunks == 0


def _fake_viewstate(tag: str) -> str:
    return (
        f'<input type="hidden" name="__VIEWSTATE" value="VS_{tag}" />'
        f'<input type="hidden" name="__EVENTVALIDATION" value="EV_{tag}" />'
        f'<input type="hidden" name="__VIEWSTATEGENERATOR" value="GEN1" />'
    )


def test_fetch_open_idioms_enforces_rate_limit_cap_resumability_and_403_stop(tmp_path: Path) -> None:
    """Defect class: fetcher bypasses >=1s delay, runs unbounded without opt-in, fails to resume, or ignores HTTP 403."""
    target1 = OpenFetchTarget(
        idiom_key="новий зворот",
        display_name="нови\u0301й зворо\u0301т",
        spelling="зворот",
        homonym_index=1,
        entry_key="зворот#1",
        option_order=2,
        option_value="нови\u0301й зворо\u0301т ",
        reason="open",
    )
    with pytest.raises(ValueError, match="delay_seconds"):
        fetch_open_idioms([target1], state_dir=tmp_path / "bad_delay", delay_seconds=0.5, scanner=lambda: False)
    with pytest.raises(ValueError, match="unbounded fetch refused"):
        fetch_open_idioms([target1], state_dir=tmp_path / "bad_limit", limit=None, scanner=lambda: False)

    # Virtual register mock transport
    calls: list[tuple[str, dict[str, str] | None]] = []

    def fake_transport(method: str, fields: dict[str, str] | None) -> fuh.HttpResult:
        calls.append((method, dict(fields) if fields is not None else None))
        if method == "GET" and fields is None:
            html_body = (
                f"<form>{_fake_viewstate('seed')}"
                f'<input type="submit" name="{fuh.SEARCH_BUTTON}" value="Search" /></form>'
            )
            return fuh.HttpResult(200, html_body, {})
        if method == "GET" and fields and "start" in fields:
            payload = json.dumps({"total": 100, "items": [{"order": 10, "uid": 42, "word": "зворот"}]})
            return fuh.HttpResult(200, payload, {})
        assert fields is not None
        if fuh.SEARCH_BUTTON in fields:
            html_body = (
                f"<form>{_fake_viewstate('search')}"
                f'<input id="ContentPlaceHolder1_registryCenterOrder" value="10" /></form>'
            )
            return fuh.HttpResult(200, html_body, {})
        if fields.get("__EVENTTARGET") == fuh.REGISTRY_SELECT:
            html_body = f"<form>{_fake_viewstate('entry')}<a id='ContentPlaceHolder1_phras'></a></form>"
            return fuh.HttpResult(200, html_body, {})
        if fields.get("__EVENTTARGET") == "ctl00$ContentPlaceHolder1$phras":
            html_body = (
                f"<form>{_fake_viewstate('phras')}"
                '<div class="p_cl"><p><b>пе\u0301рший зворо\u0301т.</b> Перше значення.</p></div>'
                '<select id="ContentPlaceHolder1_phras_lb" name="ctl00$ContentPlaceHolder1$phras_lb">'
                '<option value="пе\u0301рший зворо\u0301т">пе\u0301рший зворо\u0301т</option>'
                '<option value="нови\u0301й зворо\u0301т ">нови\u0301й зворо\u0301т</option>'
                "</select></form>"
            )
            return fuh.HttpResult(200, html_body, {})
        if fields.get("__EVENTTARGET") == "ctl00$ContentPlaceHolder1$phras_lb":
            assert fields.get("ctl00$ContentPlaceHolder1$phras_lb") == "нови\u0301й зворо\u0301т "
            html_body = (
                f"<form>{_fake_viewstate('phras2')}"
                '<div class="p_cl"><p><b>нови\u0301й зворо\u0301т.</b> Свіже значення. '
                "Приклад у тексті (І. Франко).</p></div>"
                '<select id="ContentPlaceHolder1_phras_lb" name="ctl00$ContentPlaceHolder1$phras_lb">'
                '<option value="нови\u0301й зворо\u0301т ">нови\u0301й зворо\u0301т</option>'
                "</select></form>"
            )
            return fuh.HttpResult(200, html_body, {})
        raise AssertionError(f"unexpected request: {method} {fields}")

    now = [100.0]
    sleeps: list[float] = []

    def fake_clock() -> float:
        return now[0]

    def fake_sleep(sec: float) -> None:
        sleeps.append(sec)
        now[0] += sec

    state_dir = tmp_path / "fetch_state"
    summary1 = fetch_open_idioms(
        [target1],
        state_dir=state_dir,
        delay_seconds=1.1,
        limit=20,
        transport=fake_transport,
        sleep=fake_sleep,
        clock=fake_clock,
        scanner=lambda: False,
    )
    assert summary1["stop_reason"] == "completed"
    assert summary1["stored"] == 1
    assert summary1["requests_made"] == 6
    assert all(s >= 1.1 for s in sleeps)

    # Verify resumability: second run skips already-stored idiom with 0 HTTP requests!
    calls_before = len(calls)
    summary2 = fetch_open_idioms(
        [target1],
        state_dir=state_dir,
        delay_seconds=1.1,
        limit=20,
        transport=fake_transport,
        sleep=fake_sleep,
        clock=fake_clock,
        scanner=lambda: False,
    )
    assert summary2["skipped_already_stored"] == 1
    assert summary2["requests_made"] == 0
    assert len(calls) == calls_before

    # Verify HTTP 403 stops immediately
    target2 = OpenFetchTarget("інший", "і\u0301нший", "інший", 1, "інший#1", 1, "і\u0301нший", "open")
    summary_403 = fetch_open_idioms(
        [target2],
        state_dir=tmp_path / "fetch_403",
        delay_seconds=1.0,
        limit=5,
        transport=lambda _m, _f: fuh.HttpResult(403, "Forbidden", {}),
        sleep=fake_sleep,
        clock=fake_clock,
        scanner=lambda: False,
    )
    assert summary_403["stop_reason"] == "http_403_forbidden"


def test_build_idioms_dataset_end_to_end_with_ordering_and_fetch_merge(tmp_path: Path) -> None:
    """Defect class: builder drops open targets or links, misorders idioms, puts a doubtful text on a card, or breaks the manifest."""
    sources_db = tmp_path / "sources.db"
    vesum_db = tmp_path / "vesum.db"
    raw_cache_db = tmp_path / "ulif_raw.sqlite"
    ledger_db = tmp_path / "ledger.sqlite"
    fetch_state_dir = tmp_path / "fetch_state"
    out_dir = tmp_path / "out"

    # Seed sources.db
    scon = sqlite3.connect(sources_db)
    scon.executescript(
        """
        CREATE TABLE frazeolohichnyi (
            id INTEGER PRIMARY KEY, word TEXT, definition TEXT, text TEXT, source TEXT
        );
        CREATE VIRTUAL TABLE literary_fts USING fts5(title, text, tokenize='unicode61');
        INSERT INTO literary_fts(title, text) VALUES ('a', 'У нього золоті руки, каже кожен.');
        INSERT INTO literary_fts(title, text) VALUES ('b', 'Золоті руки творять дива.');
        INSERT INTO literary_fts(title, text) VALUES ('c', 'Тримав інструмент під рукою.');
        """
    )
    scon.executemany(
        "INSERT INTO frazeolohichnyi VALUES (?, ?, ?, ?, ?)",
        [
            (
                1,
                "під рукою {{</fras>}}",
                "під рук[']о[/']ю. Зовсім близько. Усе було під рукою (М. Стельмах).",
                "",
                "Фразеологічний словник",
            ),
            (
                2,
                "золоті руки {{</fras>}}",
                "золот[']і[/'] р[']у[/']ки. Умілий майстер. У нього золоті руки (З газети).",
                "",
                "Фразеологічний словник",
            ),
        ],
    )
    scon.execute(
        "INSERT INTO frazeolohichnyi VALUES (3, 'держати в руках', ?, '', '')",
        ("держ[']а[/']ти (трим[']а[/']ти) в рук[']а[/']х. Утримувати в залежності.",),
    )
    scon.commit()
    scon.close()
    _add_word_forms(sources_db, vesum_db, {"рука#1": "рука\u0301 руко\u0301ю ру\u0301ки рука\u0301х"}, "рука")

    # Seed ULIF raw cache + ledger
    page_html = (
        '<div class="p_cl"><p><b>під руко\u0301ю.</b> Зовсім близько. Усе було під рукою (М. Стельмах).</p></div>'
        '<select id="ContentPlaceHolder1_phras_lb" name="ctl00$ContentPlaceHolder1$phras_lb">'
        '<option value="під руко\u0301ю">під руко\u0301ю</option>'
        '<option value="трима\u0301ти в рука\u0301х">трима\u0301ти в рука\u0301х</option>'
        '<option value="золоті\u0301 ру\u0301ки">золоті\u0301 ру\u0301ки </option>'
        '<option value="золоті\u0301 ру\u0301ки">золоті\u0301 ру\u0301ки</option>'
        '<option value="рідкі\u0301сна рука\u0301">рідкі\u0301сна рука\u0301</option>'
        '<option value="відкри\u0301та рука\u0301">відкри\u0301та рука\u0301</option>'
        "</select>"
    ).encode("utf-8")
    page_sha = hashlib.sha256(page_html).hexdigest()
    ulif_raw_cache.put(page_sha, page_html, stored_at="2026-12-25T00:00:00Z", path=raw_cache_db)

    lcon = sqlite3.connect(ledger_db)
    lcon.execute(
        "CREATE TABLE responses (id INTEGER PRIMARY KEY, spelling TEXT, homonym_index INTEGER, tab_kind TEXT, response_sha256 TEXT)"
    )
    lcon.execute("INSERT INTO responses VALUES (1, 'рука', 1, 'phraseology', ?)", (page_sha,))
    lcon.commit()
    lcon.close()

    # Seed one fetched ULIF idiom in fetch_state_dir
    fl = IdiomFetchLedger(fetch_state_dir / LEDGER_FILENAME)
    fl.record(
        OpenFetchTarget("рідкісна рука", "рідкі\u0301сна рука\u0301", "рука", 1, "рука#1", 3, "рідкі\u0301сна рука\u0301", "open"),
        state="stored",
        response_sha256="c" * 64,
        clean_text="рідкі\u0301сна рука\u0301. Особливий вираз (З газети).",
    )
    fl.close()

    # Verify build_open_fetch_list orders targets cleanly
    open_list = build_open_fetch_list(
        {"відкрита рука": ("відкри\u0301та рука\u0301", "open")},
        [UlifIdiomLink("рука", 1, "рука#1", 4, "відкри\u0301та рука\u0301", "відкрита рука")],
    )
    assert len(open_list) == 1 and open_list[0].spelling == "рука"

    summary = build_idioms_dataset(
        sources_db=sources_db,
        vesum_db=vesum_db,
        raw_cache_db=raw_cache_db,
        ledger_db=ledger_db,
        output_dir=out_dir,
        fetch_state_dir=fetch_state_dir,
        proof_sample_size=1,
        min_proof_sample_size=1,
    )
    assert summary["counts"]["distinct_ulif_idioms"] == 5
    assert summary["counts"]["resolved_idioms"] == 4
    assert summary["counts"]["open_idioms"] == 1
    assert summary["counts"]["match_tiers"]["9_ulif_fetched"] == 1

    idioms_file = out_dir / "ulif_idioms.json"
    sha_line = (out_dir / "ulif_idioms.sha256").read_text(encoding="utf-8").strip()
    assert sha_line.startswith(summary["idioms_sha256"])

    data = json.loads(idioms_file.read_text(encoding="utf-8"))
    ruka_idioms = data["words"]["рука#1"]["idioms"]
    # "золоті руки" has 2 corpus chunks > "під рукою" (1) > rest (0)
    assert [it["idiom_key"] for it in ruka_idioms[:2]] == ["золоті руки", "під рукою"]
    assert ruka_idioms[0]["corpus_chunks"] == 2
    assert ruka_idioms[1]["corpus_chunks"] == 1
    assert len(data["open_idioms"]) == 1
    assert data["open_idioms"][0]["idiom_key"] == "відкрита рука"
    # Every link answers, also the doubled one, and the word list shows the same answer once
    # The fetched article of «рідкісна рука» has an author inside its only sentence, so its meaning is not whole.
    waiting = {"відкрита рука": "no_text", "тримати в руках": "doubtful_text", "рідкісна рука": "meaning_damaged"}
    links = [link for idiom in data["idioms"].values() for link in idiom["words"]]
    assert len(links) == 6 and data["counts"]["links_for_card"] == 3
    for item in [*links, *ruka_idioms]:
        reason = waiting.get(item["idiom_key"])
        assert (item["place"], item["wait_reason"]) == ("wait" if reason else "card", reason)
    assert len(ruka_idioms) == 5


def test_parse_idiom_article_handles_sense_grammar_ending_in_i_t_in() -> None:
    """Defect class (F1): sense grammar note ending in 'і т.ін.' is misparsed as the definition."""
    text = (
        "на чо\u0301му світ стої\u0301ть. "
        "1. зі сл. ла\u0301яти, кля\u0301сти, проклина\u0301ти і т.ін. Не стримуючись, не соромлячись у виразах; дуже. "
        "Лає [Олекса] на чому світ стоїть (Панас Мирний). "
        "2. зі сл. крича\u0301ти, репетува\u0301ти і т.ін. Дуже голосно. "
        "Кричав на чому світ стоїть (І. Франко)."
    )
    parsed = parse_idiom_article(text, source_id=FRAZ_2003_SOURCE_ID, known_headwords=("на чому світ стоїть",))
    assert len(parsed.senses) == 2
    assert parsed.senses[0].grammar_note == "зі сл. ла\u0301яти, кля\u0301сти, проклина\u0301ти і т.ін"
    assert parsed.senses[0].sense == "Не стримуючись, не соромлячись у виразах; дуже."
    assert parsed.senses[0].examples[0].text == "Лає [Олекса] на чому світ стоїть"
    assert parsed.senses[0].examples[0].author == "Панас Мирний"
    assert parsed.senses[1].grammar_note == "зі сл. крича\u0301ти, репетува\u0301ти і т.ін"
    assert parsed.senses[1].sense == "Дуже голосно."


@pytest.mark.parametrize(
    ("source_id", "article", "senses", "variants", "damaged"),
    [
        pytest.param(
            FRAZ_2003_SOURCE_ID,
            "куди́ метну́в! 1. Уживається для вираження здивування, сумніву щодо здійснення якихось намірів, досягнення "
            "успіху і т.ін. [Староста:] Всіх чортів зібрать, щоб помогли мені причарувати до себе Бондарівну! [Герцель:] Ой, "
            "ой, ой! Куди метнув! (І. Карпенко-Карий); 2. Уживається для вираження захоплення чиїми-небудь намірами або "
            "вчинками. Таку посаду посів! Чи бач куди метнув! (З газети).",
            [
                "1 Уживається для вираження здивування, сумніву щодо здійснення якихось намірів, досягнення успіху і т.ін.",
                "2 Уживається для вираження захоплення чиїми-небудь намірами або вчинками.",
            ],
            [],
            False,
            id="senses_after_a_semicolon",
        ),
        pytest.param(
            FRAZ_2003_SOURCE_ID,
            "як (мов, нена́че і т.ін.) у лихома́нці. 1. Хто-небудь тремтить, здригається і т.ін. Сама як у лихоманці, так і "
            "труситься (Г. Квітка-Основ'яненко). 2. зі сл. труси́тися, тремті́ти, і т.ін. (перев. у препозиції). Дуже, сильно. "
            "Староста тіпався як у лихоманці (Я. Баш). 2. зі сл. жи́ти, бу́ти і т.ін. У постійній тривозі; неспокійно. Жили, як "
            "у лихоманці (З газети).",
            [
                "1 Хто-небудь тремтить, здригається і т.ін.",
                "2 (зі сл. труси́тися, тремті́ти, і т.ін. (перев. у препозиції)) Дуже, сильно.",
                "3 (зі сл. жи́ти, бу́ти і т.ін) У постійній тривозі; неспокійно.",
            ],
            [],
            False,
            id="sense_with_a_repeated_number",
        ),
        pytest.param(
            FRAZ_2003_SOURCE_ID,
            "ні (а́ні) кро́ку. 1. чого. Зовсім, нітрохи. Пані їх [кріпосних] держала у якихсь приятелів своїх, бо в неї, окрім "
            "свого двору, не було ні садиби, ані кроку землі своєї (Марко Вовчок).",
            ["1 (чого) Зовсім, нітрохи."],
            [],
            False,
            id="article_with_the_number_1_only",
        ),
        pytest.param(
            ULIF_SOURCE_ID,
            "ку́пить і прода́сть, зі словоспол. таки́й, що.Підступний, ненадійний, лицемірний. Лушня такий чоловік, що купить "
            "і продасть (Панас Мирний).",
            ["Підступний, ненадійний, лицемірний."],
            [],
            False,
            id="meaning_glued_to_the_note",
        ),
        pytest.param(
            ULIF_SOURCE_ID,
            "би́ти кли́нці́ куди. Натякати на щось, спрямовувати розмову до певної теми. “Куди він клинці б’є?..” — подумав дід "
            "Пилип, потерпаючи, щоб Проць якоюсь штукою не покоробив релігійні почуття віруючих (В. Бабляк).",
            ["Натякати на щось, спрямовувати розмову до певної теми."],
            [],
            False,
            id="quotation_behind_the_meaning",
        ),
        pytest.param(
            FRAZ_2003_SOURCE_ID,
            "над голово́ю чиєю, перев. зі сл. ско́їтися, тра́питися і т.ін. З ким-небудь (про нещастя, біду). над голова́ми. "
            "Цілий день тупцювалися та толкувалися одрадяни, не знаючи, як виплутатися з тії [тієї] біди, що "
            "негадано-несподівано скоїлася над їх головами (Панас Мирний).",
            ["З ким-небудь (про нещастя, біду)."],
            ["над голова́ми"],
            False,
            id="variant_behind_the_meaning",
        ),
        pytest.param(
            ULIF_SOURCE_ID,
            "у квадра́ті. Подвійно. Справді можна почувати себе якось в квадраті одиноким.., коли навколо всі давні друзі "
            "позамуровуються в своїх родинних твердинях (Леся Українка); // Значно більший, подвійний. Формалізм — велике "
            "зло.. Але це — зло в квадраті, якщо йдеться про роботу з молоддю (З газети).",
            ["Подвійно. // Значно більший, подвійний."],
            [],
            False,
            id="shade_of_meaning_in_ulif",
        ),
        pytest.param(
            FRAZ_2003_SOURCE_ID,
            "ні (і) на копі́йку, перев. із запереч. Зовсім, абсолютно. — Фашистам і на копійку вірити не треба,— промовив "
            "Віктор (П. Автомонов); — Ех, Денисе, Денисе! Нема в тебе розуму і на копійку (Григорій Тютюнник); Зовсім немає. В "
            "нього ні на копійку авторитету (Д. Бедзик).",
            ["Зовсім, абсолютно. // Зовсім немає."],
            [],
            False,
            id="shade_of_meaning_without_its_sign",
        ),
        pytest.param(
            FRAZ_2003_SOURCE_ID,
            "сиді́ти / засі́сти у па́м'яті. : Останні сумні події надовго засіли в його пам'яті і не дають спокою (З журналу).",
            [],
            [],
            True,
            id="article_without_a_meaning",
        ),
    ],
)
def test_parse_idiom_article_takes_whole_meanings_out_of_real_articles(
    source_id: str, article: str, senses: list[str], variants: list[str], damaged: bool
) -> None:
    """Defect class: a sense or shade is lost, a meaning holds a note, quotation or variant, or damage is not reported."""
    parsed = parse_idiom_article(article, source_id=source_id)
    shown = [f"{s.number or ''} {f'({s.grammar_note}) ' if s.grammar_note else ''}{s.sense}".strip() for s in parsed.senses]
    assert shown == senses
    assert [variant["variant_headword"] for s in parsed.senses for variant in s.sub_variants] == variants
    assert meaning_is_damaged(parsed) is damaged


def test_parse_idiom_article_preserves_internal_pronouns_in_headword() -> None:
    """Defect class (F2): pronouns inside an idiom headword ('ні з чим', 'ні з чим не розминеться') are truncated as valency."""
    art1 = parse_idiom_article(
        "ні з чим, зі сл. іти\u0301, залиша\u0301тися і т.ін. Без нічого, без результату. Пішов ні з чим (З газети).",
        source_id=FRAZ_2003_SOURCE_ID,
        known_headwords=("ні з чим",),
    )
    assert art1.headword_formula == "ні з чим"
    assert art1.grammar_note == "зі сл. іти\u0301, залиша\u0301тися і т.ін"

    art2 = parse_idiom_article(
        "НІ З ЧИМ НЕ РОЗМИНЕ\u0301ТЬСЯ. Усе підряд забирає. Він ні з чим не розминеться (Панас Мирний).",
        source_id=FRAZ_2003_SOURCE_ID,
        known_headwords=("ні з чим не розминеться",),
    )
    assert art2.headword_formula == "НІ З ЧИМ НЕ РОЗМИНЕ\u0301ТЬСЯ"
    assert art2.grammar_note == ""


def test_score_idioms_in_corpus_excludes_russian_literary_works_and_superseded_textbooks(tmp_path: Path) -> None:
    """Defect class (F3): Russian literary works or superseded textbook transcriptions inflate Ukrainian corpus frequency."""
    db_path = tmp_path / "sources.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE literary_texts (id INTEGER PRIMARY KEY, work_id TEXT, chunk_id TEXT, title TEXT, text TEXT);
        CREATE VIRTUAL TABLE literary_fts USING fts5(title, text, content='literary_texts', content_rowid='id', tokenize='unicode61');
        CREATE TABLE textbooks (id INTEGER PRIMARY KEY, transcription_status TEXT, title TEXT, text TEXT);
        CREATE VIRTUAL TABLE textbooks_fts USING fts5(title, text, content='textbooks', content_rowid='id', tokenize='unicode61');

        INSERT INTO literary_texts VALUES (1, 'ivan_franko_rovta', 'ru_chunk_1', 'Russian work', 'И подал ему на руку перстень свой');
        INSERT INTO literary_texts VALUES (2, 'ukrainian_work_ok', 'uk_chunk_1', 'Ukrainian work', 'Це було йому на руку.');
        INSERT INTO literary_fts(rowid, title, text) SELECT id, title, text FROM literary_texts;

        INSERT INTO textbooks VALUES (1, 'superseded', 'Old', 'Це йому на руку.');
        INSERT INTO textbooks VALUES (2, 'current', 'New', 'Це йому на руку.');
        INSERT INTO textbooks_fts(rowid, title, text) SELECT id, title, text FROM textbooks;
        """
    )
    conn.commit()
    conn.close()

    scores = score_idioms_in_corpus({"на руку": "на ру\u0301ку"}, sources_db=db_path)
    assert scores["на руку"].breakdown == {"literary": 1, "textbooks": 1}
    assert scores["на руку"].total_chunks == 2


def test_fetch_open_idioms_stops_on_retry_storm_and_avoids_stale_first_option_shortcut(tmp_path: Path) -> None:
    """Defect class (F5, F7): retry storm keeps hitting failing server or stale initial-page shortcut stores wrong article."""
    now = [100.0]

    def fake_clock() -> float:
        return now[0]

    def fake_sleep(sec: float) -> None:
        now[0] += sec

    # F5: always 503 across 6 pages -> must stop at CONSECUTIVE_RETRY_STOP (3) with stop_reason='retry_storm'
    targets_503 = [
        OpenFetchTarget(f"ідіома {i}", f"ідіо\u0301ма {i}", f"слово{i}", 1, f"слово{i}#1", 1, f"ідіо\u0301ма {i}", "open")
        for i in range(6)
    ]
    summary_503 = fetch_open_idioms(
        targets_503,
        state_dir=tmp_path / "storm",
        delay_seconds=1.0,
        limit=20,
        transport=lambda _m, _f: fuh.HttpResult(503, "Unavailable", {}),
        sleep=fake_sleep,
        clock=fake_clock,
        scanner=lambda: False,
    )
    assert summary_503["stop_reason"] == "retry_storm"
    assert summary_503["errors"] == fuh.CONSECUTIVE_RETRY_STOP
    assert summary_503["stored"] == 0

    # F7: targets on same page in order (second, first) -> 'перший' must NOT reuse 'другий' text
    t_second = OpenFetchTarget("другий", "дру\u0301гий", "слово", 1, "слово#1", 2, "дру\u0301гий", "open")
    t_first = OpenFetchTarget("перший", "пе\u0301рший", "слово", 1, "слово#1", 1, "пе\u0301рший", "open")

    def ordered_transport(method: str, fields: dict[str, str] | None) -> fuh.HttpResult:
        if method == "GET" and fields is None:
            return fuh.HttpResult(200, f"<form>{_fake_viewstate('s')}<input type='submit' name='{fuh.SEARCH_BUTTON}' value='Go'/></form>", {})
        if method == "GET" and fields and "start" in fields:
            return fuh.HttpResult(200, json.dumps({"total": 10, "items": [{"order": 1, "uid": 7, "word": "слово"}]}), {})
        assert fields is not None
        if fuh.SEARCH_BUTTON in fields:
            return fuh.HttpResult(200, f"<form>{_fake_viewstate('sr')}<input id='ContentPlaceHolder1_registryCenterOrder' value='1'/></form>", {})
        if fields.get("__EVENTTARGET") == fuh.REGISTRY_SELECT:
            return fuh.HttpResult(200, f"<form>{_fake_viewstate('e')}<a id='ContentPlaceHolder1_phras'></a></form>", {})
        opts_html = (
            '<select id="ContentPlaceHolder1_phras_lb" name="ctl00$ContentPlaceHolder1$phras_lb">'
            '<option value="пе\u0301рший">пе\u0301рший</option>'
            '<option value="дру\u0301гий">дру\u0301гий</option>'
            "</select>"
        )
        if fields.get("__EVENTTARGET") == "ctl00$ContentPlaceHolder1$phras":
            return fuh.HttpResult(200, f"<form>{_fake_viewstate('p')}<div class='p_cl'><p><b>пе\u0301рший.</b> Значення першого.</p></div>{opts_html}</form>", {})
        if fields.get("__EVENTTARGET") == "ctl00$ContentPlaceHolder1$phras_lb":
            chosen = fields.get("ctl00$ContentPlaceHolder1$phras_lb", "")
            if chosen == "дру\u0301гий":
                return fuh.HttpResult(200, f"<form>{_fake_viewstate('p2')}<div class='p_cl'><p><b>дру\u0301гий.</b> Значення другого.</p></div>{opts_html}</form>", {})
            if chosen == "пе\u0301рший":
                return fuh.HttpResult(200, f"<form>{_fake_viewstate('p3')}<div class='p_cl'><p><b>пе\u0301рший.</b> Значення першого.</p></div>{opts_html}</form>", {})
        raise AssertionError(f"unexpected request: {method} {fields}")

    state_dir = tmp_path / "order_state"
    summary_ord = fetch_open_idioms(
        [t_second, t_first],
        state_dir=state_dir,
        delay_seconds=1.0,
        limit=10,
        transport=ordered_transport,
        sleep=fake_sleep,
        clock=fake_clock,
        scanner=lambda: False,
    )
    assert summary_ord["stored"] == 2
    loaded = IdiomFetchLedger(state_dir / LEDGER_FILENAME).load_fetched_texts()
    assert loaded["другий"][0].startswith("дру\u0301гий. Значення другого.")
    assert loaded["перший"][0].startswith("пе\u0301рший. Значення першого.")


def test_build_fails_on_missing_raw_pages_and_enforces_min_proof_sample_size(tmp_path: Path) -> None:
    """Defect class (F6, F8): missing raw bodies are silently omitted or sub-200 proof sample passes default gate."""
    sources_db = tmp_path / "sources.db"
    vesum_db = tmp_path / "vesum.db"
    raw_cache_db = tmp_path / "ulif_raw.sqlite"
    ledger_db = tmp_path / "ledger.sqlite"

    scon = sqlite3.connect(sources_db)
    scon.executescript(
        """
        CREATE TABLE frazeolohichnyi (id INTEGER PRIMARY KEY, word TEXT, definition TEXT, text TEXT, source TEXT);
        """
    )
    scon.execute(
        "INSERT INTO frazeolohichnyi VALUES (?, ?, ?, ?, ?)",
        (1, "під рукою {{</fras>}}", "під рук[']о[/']ю. Близько.", "", "Фразеологічний словник"),
    )
    scon.commit()
    scon.close()
    _add_word_forms(sources_db, vesum_db, {"рука#1": "рука\u0301 руко\u0301ю"}, "рука")

    page_html = (
        '<div class="p_cl"><p><b>під руко\u0301ю.</b> Близько.</p></div>'
        '<select id="ContentPlaceHolder1_phras_lb"><option value="під руко\u0301ю">під руко\u0301ю</option></select>'
    ).encode("utf-8")
    page_sha = hashlib.sha256(page_html).hexdigest()
    ulif_raw_cache.put(page_sha, page_html, stored_at="2026-12-25T00:00:00Z", path=raw_cache_db)

    lcon = sqlite3.connect(ledger_db)
    lcon.execute("CREATE TABLE responses (id INTEGER PRIMARY KEY, spelling TEXT, homonym_index INTEGER, tab_kind TEXT, response_sha256 TEXT)")
    lcon.execute("INSERT INTO responses VALUES (1, 'рука', 1, 'phraseology', ?)", (page_sha,))
    lcon.execute("INSERT INTO responses VALUES (2, 'око', 1, 'phraseology', ?)", ("f" * 64,))
    lcon.commit()
    lcon.close()

    # F6: missing raw body must fail closed by default
    with pytest.raises(RuntimeError, match="missing or empty raw ULIF phraseology pages"):
        build_idioms_dataset(
            sources_db=sources_db,
            vesum_db=vesum_db,
            raw_cache_db=raw_cache_db,
            ledger_db=ledger_db,
            output_dir=tmp_path / "out_fail",
            proof_sample_size=1,
            min_proof_sample_size=1,
        )

    # F8: default min_proof_sample_size=200 must refuse a 1-item sample even with 100% match rate
    with pytest.raises(RuntimeError, match="equivalence proof failed"):
        build_idioms_dataset(
            sources_db=sources_db,
            vesum_db=vesum_db,
            raw_cache_db=raw_cache_db,
            ledger_db=ledger_db,
            output_dir=tmp_path / "out_f8",
            allow_missing_raw=True,
            proof_sample_size=1,
        )

    # With allow_missing_raw=True and explicit min_proof_sample_size=1, missing page is explicitly reported
    summary = build_idioms_dataset(
        sources_db=sources_db,
        vesum_db=vesum_db,
        raw_cache_db=raw_cache_db,
        ledger_db=ledger_db,
        output_dir=tmp_path / "out_ok",
        allow_missing_raw=True,
        proof_sample_size=1,
        min_proof_sample_size=1,
    )
    assert summary["counts"]["ulif_phraseology_pages"] == 1
    assert summary["counts"]["ulif_missing_raw_pages"] == 1
    assert summary["counts"]["ulif_missing_raw_entries"] == ["око#1"]


def test_parse_idiom_article_splits_koho_shcho_valency_and_expands_variants() -> None:
    """Defect class (F9): 'кого, що' valency stays attached to headword_formula and breaks formula variant lookup."""
    art_619 = parse_idiom_article(
        "бра\u0301ти (підніма\u0301ти) / взя\u0301ти (підня\u0301ти) на глум (на глу\u0301зи, на сміх) кого, що і без додатка. "
        "Насміхатися, кепкувати з кого-, чого-небудь. Язикатий подоляк бере на глум романи (З газети).",
        source_id=FRAZ_2003_SOURCE_ID,
        known_headwords=("брати на глум",),
    )
    assert art_619.headword_formula == "бра\u0301ти (підніма\u0301ти) / взя\u0301ти (підня\u0301ти) на глум (на глу\u0301зи, на сміх)"
    assert art_619.grammar_note == "кого, що і без додатка"
    expanded_619 = {norm_punct(v) for v in expand_headword_formula(art_619.headword_formula, known_headwords=("брати на глум",))}
    assert "підняти на глузи" in expanded_619
    assert "брати на сміх" in expanded_619

    art_22353 = parse_idiom_article(
        "змести\u0301 (сте\u0301рти) з лиця\u0301 землі\u0301 кого, що. Знищити, розгромити, знешкодити.",
        source_id=FRAZ_2003_SOURCE_ID,
        known_headwords=("стерти з лиця землі",),
    )
    assert art_22353.headword_formula == "змести\u0301 (сте\u0301рти) з лиця\u0301 землі\u0301"
    assert art_22353.grammar_note == "кого, що"
    expanded_22353 = {norm_punct(v) for v in expand_headword_formula(art_22353.headword_formula, known_headwords=("стерти з лиця землі",))}
    assert "змести з лиця землі" in expanded_22353


def test_parse_idiom_article_handles_shcho_and_z_infin_sense_notes() -> None:
    """Defect class (F10): sense notes 'що.' and 'з інфін.' are stored as sense text instead of grammar_note."""
    art_19003 = parse_idiom_article(
        "держа\u0301ти (трима\u0301ти) в рука\u0301х. "
        "1. кого. Утримувати в залежності. Старий держав у руках село (І. Франко). "
        "2. що. Контролювати що-небудь, керувати чимсь. Він держить у руках справу (З газети).",
        source_id=FRAZ_2003_SOURCE_ID,
        known_headwords=("тримати в руках",),
    )
    assert art_19003.senses[1].grammar_note == "що"
    assert art_19003.senses[1].sense == "Контролювати що-небудь, керувати чимсь."
    assert art_19003.senses[1].examples[0].text == "Він держить у руках справу"

    art_16692 = parse_idiom_article(
        "ма\u0301ти на ува\u0301зі. "
        "1. кого, що. Думати, знати. Чи мав на увазі село (З газети). "
        "2. що. Говорити, намагаючись уточнити що-небудь. Я маю на увазі закон (З газети). "
        "3. Зважати на що-небудь. Май на увазі це (З газети). "
        "4. з інфін. Виявляти намір, збиратися зробити що-небудь. Має на увазі скористатися (З газети).",
        source_id=FRAZ_2003_SOURCE_ID,
        known_headwords=("мати на увазі",),
    )
    assert art_16692.senses[1].grammar_note == "що"
    assert art_16692.senses[1].sense == "Говорити, намагаючись уточнити що-небудь."
    assert art_16692.senses[3].grammar_note == "з інфін"
    assert art_16692.senses[3].sense == "Виявляти намір, збиратися зробити що-небудь."


def test_idiom_fetch_ledger_recovers_from_torn_final_line_but_rejects_midfile_corruption(tmp_path: Path) -> None:
    """Defect class (F11): torn final JSONL line blocks resume, or mid-file corruption is silently ignored."""
    ledger_path = tmp_path / LEDGER_FILENAME
    good_row = json.dumps({"idiom_key": "один", "state": "stored", "clean_text": "оди\u0301н. Текст.", "response_sha256": "a" * 64})
    # Torn final line: recovers and truncates cleanly
    ledger_path.write_text(good_row + '\n{"idiom_key": "два", "sta', encoding="utf-8")
    ledger = IdiomFetchLedger(ledger_path)
    assert ledger.state_of("один") == "stored"
    assert ledger.state_of("два") is None
    assert ledger_path.read_text(encoding="utf-8") == good_row + "\n"

    # Mid-file corruption: still raises JSONDecodeError
    bad_mid = tmp_path / "bad_mid.jsonl"
    bad_mid.write_text('{"corrupt\n' + good_row + "\n", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        IdiomFetchLedger(bad_mid)
