"""Tests for scripts/atlas/ulif_idioms (#14568)."""

from __future__ import annotations

import pytest

from scripts.atlas.ulif_idioms.clean import (
    FRAZ_2003_SOURCE_ID,
    RESIDUAL_CONTROL_RE,
    ULIF_SOURCE_ID,
    clean_frazeolohichnyi_definition,
    clean_frazeolohichnyi_headwords,
    clean_ulif_pcl_html,
    parse_idiom_article,
    validate_no_forbidden_sources,
)
from scripts.atlas.ulif_idioms.extract import (
    UlifFirstEntryText,
    UlifIdiomLink,
    UlifPhraseologyCorpus,
    UlifWordEntry,
    normalize_idiom_key,
    parse_phraseology_page_html,
    resolve_homonym_links,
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


def test_resolve_homonym_links_disambiguates_by_stress_and_marks_ambiguous() -> None:
    """Defect class: homonym links silently drop one reading or fail to mark unresolved ambiguity."""
    homonyms = {
        "викликати": [
            UlifWordEntry("викликати", 1, "викликати#1", "ви\u0301кликати", "дієслово доконаного виду", ""),
            UlifWordEntry("викликати", 2, "викликати#2", "виклика\u0301ти", "дієслово недоконаного виду", ""),
        ],
        "ключ": [
            UlifWordEntry("ключ", 1, "ключ#1", "ключ", "іменник", "(знаряддя)"),
            UlifWordEntry("ключ", 2, "ключ#2", "ключ", "іменник", "(джерело)"),
        ],
    }
    raw_links = [
        # Clearly stressed as виклика́ти (#2)
        UlifIdiomLink("викликати", 1, "викликати#1", 1, "виклика\u0301ти вого\u0301нь на се\u0301бе", normalize_idiom_key("викликати вогонь на себе")),
        UlifIdiomLink("викликати", 2, "викликати#2", 1, "виклика\u0301ти вого\u0301нь на се\u0301бе", normalize_idiom_key("викликати вогонь на себе")),
        # Identical spelling and stress across both ключ homonyms -> must keep both and mark ambiguous
        UlifIdiomLink("ключ", 1, "ключ#1", 1, "би\u0301ти ключе\u0301м", normalize_idiom_key("бити ключем")),
        UlifIdiomLink("ключ", 2, "ключ#2", 1, "би\u0301ти ключе\u0301м", normalize_idiom_key("бити ключем")),
    ]
    resolved, stats = resolve_homonym_links(raw_links, homonyms_by_spelling=homonyms)
    assert stats["resolved_by_reading"] == 1
    assert stats["ambiguous_kept_both"] == 2
    by_sp = {lk.entry_key: lk for lk in resolved}
    assert "викликати#2" in by_sp and "викликати#1" not in by_sp
    assert by_sp["викликати#2"].homonym_ambiguous is False
    assert by_sp["ключ#1"].homonym_ambiguous is True
    assert by_sp["ключ#2"].homonym_ambiguous is True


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
    """Defect class: variant matching skips formula/euphony/ULIF-saved tiers or misclassifies open items."""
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
    proof = prove_ulif_2003_equivalence(corpus, fraz, sample_size=1)
    assert proof.verified is True
    assert proof.same_work_count == 1
    records, tiers = match_all_ulif_idioms(corpus, fraz, proof=proof)
    assert records["аж за вухами лящить"].match_tier == "1_exact_2003_word"
    assert records["аж поза вухами лящить"].match_tier == "4_formula_variant"
    assert records["тільки в уліф"].match_tier == "8_ulif_saved_first_entry"
    assert records["тільки в уліф"].source_id == ULIF_SOURCE_ID
    assert records["зовсім невідомий"].match_tier == "open"
    assert records["зовсім невідомий"].open_reason is not None
    assert tiers["open"] == 1
