"""Sentence-start regressions using synthetic paradigms in the real VESUM schema."""

import asyncio
import bz2
import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from lu_machinery.storage.topology import ENV_VESUM_DB

from scripts.audit.practice_quality_gate import audit_card_ambiguity, check_word_in_vesum, ground_with_sources
from scripts.rag import config
from scripts.rag.vesum_reingest import build_shadow_database
from scripts.verification import vesum


@pytest.fixture
def dictionary(tmp_path, monkeypatch):
    asset = tmp_path / "forms.bz2"
    asset.write_bytes(bz2.compress("""\
сестра noun
банк noun
новий adj
  нова adj
Львів noun:prop
Малий noun:prop
малий adj
теперішній adj:bad
теперішній adj
усе adv:arch
усе adv
жжжа noun:bad
Жжжб noun:bad
жжжб noun
""".encode()))
    path = tmp_path / "vesum.db"
    build_shadow_database(asset, path)
    monkeypatch.setenv(ENV_VESUM_DB, str(path))
    monkeypatch.setattr(config, "VESUM_DB_PATH", path)
    vesum.close_vesum_conn()
    yield path
    vesum.close_vesum_conn()


@pytest.fixture
def server(dictionary, monkeypatch):
    from learn_ukrainian_v4_runtime import sources_handlers

    path = Path(__file__).resolve().parents[1] / ".mcp/servers/sources/server.py"
    spec = importlib.util.spec_from_file_location("sources_server", path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    monkeypatch.setattr(sources_handlers, "_backend", None)
    spec.loader.exec_module(module)
    return module


def test_single_retry_respects_pos_and_leaves_raw_evidence_exact(server):
    with patch.object(vesum, "verify_word", wraps=vesum.verify_word) as lookup:
        content, result = asyncio.run(server.handle_verify_word({"word": "Нова", "pos_filter": "adj"}))
    assert [call.args for call in lookup.call_args_list] == [("Нова", "adj"), ("нова", "adj")]
    assert result["success"] and result["hits"][0]["lemma"] == "новий"
    assert result["query"]["word"] == "Нова" and "нова" in content[0].text
    assert not asyncio.run(server.handle_verify_word({"word": "Нова", "pos_filter": "noun"}))[1]["success"]
    assert not asyncio.run(server.handle_verify_lemma({"lemma": "Сестра"}))[1]["success"]
    assert "NOT_FOUND" in asyncio.run(server.handle_inspect_word({"word": "Сестра"}))[0].text
    raw = asyncio.run(server.handle_inspect_words({"words": ["Сестра"]}))[0].text
    assert json.loads(raw.split("Raw payload:")[1])["words"]["Сестра"]["status"] == "NOT_FOUND"


def test_batch_retries_only_initial_capital_misses_once_and_preserves_input_keys(server):
    words = ["Сестра", "Львів", "Малий", "Банк", "Сестра", "Жжжп", "бАнк", "банк"]
    with patch.object(vesum, "verify_words", wraps=vesum.verify_words) as lookup:
        content, result = asyncio.run(server.handle_verify_words({"words": words}))
    assert [call.args[0] for call in lookup.call_args_list] == [words, ["сестра", "жжжп"]]
    assert result["result"]["found"] == 6 and result["disposition"] == "partial"
    matches = result["result"]["matches"]
    assert set(matches) == set(words)
    assert matches["Львів"][0]["lemma"] == "Львів" and matches["Малий"][0]["pos"] == "noun"
    assert matches["Банк"] == matches["банк"] and not matches["Жжжп"] and not matches["бАнк"]
    assert "сестра" in content[0].text and result["result"]["lowercase_forms"] == {"Сестра": "сестра", "Банк": "банк"}


def test_marked_only_cannot_become_unknown_or_be_rescued_by_different_case(server, dictionary):
    words = ["жжжа", "Жжжа", "Жжжб"]
    _, batch = asyncio.run(server.handle_verify_words({"words": words}))
    assert batch["marked_bad"] == 3 and batch["not_found"] == 0
    for word in words:
        _, single = asyncio.run(server.handle_verify_word({"word": word}))
        assert single["bad_matches"] == batch["bad_matches"][word] and not single["success"]
        modern = asyncio.run(server.handle_check_modern_form({"word": word}))[1]
        assert not modern["success"] and modern["bad_matches"] == single["bad_matches"]
        target = ground_with_sources(word, vesum_db_path=dictionary)["target"]
        assert target["status"] == "KNOWN_INVALID" and not target["in_vesum"]
        assert not check_word_in_vesum(word, db_path=dictionary)


@pytest.mark.parametrize("word", ["Теперішній", "Усе"])
def test_clean_reading_survives_marked_sibling_and_case_retry(server, dictionary, word):
    for form in (word, word.lower()):
        _, single = asyncio.run(server.handle_verify_word({"word": form}))
        _, batch = asyncio.run(server.handle_verify_words({"words": [form]}))
        content, modern = asyncio.run(server.handle_check_modern_form({"word": form}))
        assert single["success"] and batch["success"] and modern["success"]
        assert modern["result"]["is_modern_codified"]
        if form == word:
            assert json.loads(content[0].text)["lowercase_form"] == word.lower()
        if word == "Теперішній":
            assert single["bad_matches"] == batch["bad_matches"][form]
        else:
            assert modern["result"]["has_archaic_form"]
        assert ground_with_sources(form, vesum_db_path=dictionary)["target"]["in_vesum"]


def test_vetting_reports_lowercase_surface_separately_from_lemma(server):
    with (
        patch("wiki.sources_db.query_cefr_levels", return_value={"новий": [{"level": "A1"}]}),
        patch("scripts.verification.check_ru_morph.check_russian_patterns_batch", return_value={}),
    ):
        result = asyncio.run(server.handle_vet_vocabulary({"words": ["Нова", "Жжжа", "Жжжб"]}))
    valid, marked, exact_bad = result[0].text.splitlines()
    assert "Нова" in valid and "нова" in valid and "новий" in valid and "A1" in valid
    assert "MARKED BAD" in marked and "MARKED BAD" in exact_bad


def test_practice_retries_each_missing_token_without_hiding_broken_cards(dictionary, tmp_path):
    targets = ["Сестра", "Нова сестра", "Сестра Жжжп", "Жжжа"]
    cards = [{"id": t, "prompt": "____", "answer": t, "options": [t, "банк"]} for t in targets]
    (tmp_path / "practice-cloze.A1.json").write_text(json.dumps({"cloze": cards}))
    verdicts, violations = audit_card_ambiguity(tmp_path, vesum_db=dictionary)
    assert [v["item"] for v in violations if v["type"] == "CARD_BROKEN"] == targets[2:]
    assert "нова" in str(verdicts[1]["findings"])
    target = ground_with_sources(targets[1], vesum_db_path=dictionary)["target"]
    assert target["word"] == targets[1] and target["lowercase_forms"] == {"Нова": "нова"}
    assert [a["lemma"] for a in target["analyses"]] == ["новий", "сестра"]


def test_hramatka_attests_sentence_start_without_replacing_proper_name_or_pos(dictionary, monkeypatch):
    from scripts.project_api import hramatka_router as router

    monkeypatch.setattr(router, "VESUM_DB_PATH", dictionary)
    request = router.VerifyFormsRequest(forms=["Нова", "Малий", "Жжжб", "Жжжп", "Львів"])
    result = router.verify_linguistics(request)
    assert result["attested_count"] == 3
    first, name, marked, unknown, city = result["results"]
    assert first["form"] == "Нова" and first["matches"][0]["lowercase_form"] == "нова"
    assert name["matches"][0]["pos"] == "noun" and city["attested"]
    assert not marked["attested"] and not unknown["attested"]
    assert not router.verify_linguistics(router.VerifyFormsRequest(forms=["Нова"], pos="noun"))["attested_count"]
