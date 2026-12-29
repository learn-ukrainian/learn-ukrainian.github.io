"""Override files must be loaded by IPA generation after the scripts refactor."""

import sys
from types import SimpleNamespace

import pytest

from scripts.generate_mdx import generate_ipa as ipa_module
from scripts.verification.stress import STRESS_OVERRIDES_PATH, pending_stress_reason


@pytest.mark.usefixtures("empty_vesum_db")
def test_ipa_loader_uses_both_scripts_data_files(monkeypatch):
    assert STRESS_OVERRIDES_PATH.parent == ipa_module.DATA_DIR
    assert ipa_module._load_overrides("stress_overrides.yaml")["любов"] == "любо́в"
    assert "нього" not in ipa_module._load_overrides("stress_overrides.yaml")
    assert pending_stress_reason("нього")
    assert isinstance(ipa_module._load_overrides("ipa_overrides.yaml"), dict)

    monkeypatch.setattr(ipa_module, "_ipa_overrides", None)
    received = []
    monkeypatch.setitem(
        sys.modules, "ipa_uk", SimpleNamespace(ipa=lambda stressed: received.append(stressed) or "joˈɦo")
    )
    assert ipa_module.generate_ipa("любов") == "[jɔˈɦɔ]"
    assert received == ["любо́в"]


@pytest.mark.parametrize("form", ["нього", "переді", "піді"])
def test_pending_form_never_reaches_ipa_or_stressifier(form, monkeypatch):
    monkeypatch.setattr(ipa_module, "_ipa_overrides", {form: "[invalid]"})
    monkeypatch.setitem(sys.modules, "ipa_uk", SimpleNamespace(ipa=lambda _: pytest.fail("pending reached ipa_uk")))
    assert pending_stress_reason(form)
    assert ipa_module.generate_ipa(form) is None


def test_missing_ipa_override_file_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(ipa_module, "DATA_DIR", tmp_path)
    with pytest.raises(FileNotFoundError):
        ipa_module._load_overrides("stress_overrides.yaml")


@pytest.mark.parametrize("form", ["його", "Його", "йому", "Йому", "кому", "Кому", "кого", "Кого"])
@pytest.mark.usefixtures("empty_vesum_db")
def test_scoped_override_stays_pending_without_vesum_across_oracle_ipa_and_annotator(form, monkeypatch):
    """Defect class: scoped stress override falls through to unscoped trie when VESUM morphology is unavailable."""
    from scripts.pipeline import stress_annotator
    from scripts.verification import stress

    monkeypatch.setattr(stress_annotator, "_get_stressifier", lambda: SimpleNamespace(nlp=None))

    result = stress.verify_stress(form)
    assert result["status"] == "pending"
    assert result["stress_source"] == "pending"
    assert result["matches"] == []
    assert "VESUM" in result.get("reason", "")

    batch = stress.verify_stresses([form])
    assert batch["words"][0]["status"] == "pending"
    assert batch["words"][0]["readings"] == []

    assert ipa_module.generate_ipa(form) is None

    annotated, _ = stress_annotator.annotate_stress(f"{form} звати Коля.")
    assert annotated.startswith(f"{form} ")


@pytest.mark.parametrize("form", ["його", "Його"])
def test_scoped_override_stays_pending_when_vesum_store_missing(form, monkeypatch):
    """Defect class: scoped stress override falls through to unscoped trie on VesumStoreMissing."""
    from scripts.verification import stress, vesum

    def _raise_missing(_word: str):
        raise vesum.VesumStoreMissing("missing")

    monkeypatch.setattr(vesum, "verify_word", _raise_missing)
    result = stress.verify_stress(form)
    assert result["status"] == "pending"
    assert result["stress_source"] == "pending"
    assert result["matches"] == []
    assert ipa_module.generate_ipa(form) is None
