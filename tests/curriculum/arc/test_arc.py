"""Tests for the A1 arc generator, generated YAML, and loader (issue #8411).

The arc document docs/epics/fresh-build-a1-arc.md is the reviewed source of
truth; curriculum/l2-uk-en/lesson-plans/a1/_arc.yaml must stay byte-identical
to a fresh run of scripts/curriculum/arc/generate_arc.py. Mutation tests run
the generator against temporary copies of the document — the real document
and the committed YAML are never touched.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
import yaml

from scripts.curriculum.arc import generate_arc, loader

pytestmark = [pytest.mark.reads_content]

REPO_ROOT = Path(__file__).resolve().parents[3]
ARC_DOC = REPO_ROOT / "docs/epics/fresh-build-a1-arc.md"
ARC_YAML = REPO_ROOT / "curriculum/l2-uk-en/lesson-plans/a1/_arc.yaml"


POS1_ROW_FRAGMENT = "**9 letters**: А М О Т К Л И І П"
POS42_ROW = "| 42 | `hey-friend` | A1.7 | Address people by name: vocative | — | 2 |"
POS3_ROW = next(line for line in ARC_DOC.read_text().splitlines() if line.startswith("| 3 |"))
POS3_SKILLS = "| Li, S, R, W (`:571-572`, `:574-575`) | 3 |"
POS2_SKILLS = "| Li, S, R, W (`:571-572`) | 8 |"
STATED_TOTAL_SENTENCE = "The later navigation placeholders use earlier estimates for\norientation only and total 165 with A1.1."


def _records(doc_path: Path = ARC_DOC) -> list[dict]:
    return generate_arc.parse_positions(doc_path.read_text(encoding="utf-8"))


def _mutated_doc(tmp_path: Path, old: str, new: str) -> Path:
    text = ARC_DOC.read_text(encoding="utf-8")
    assert old in text, f"mutation target not found in the arc document: {old!r}"
    assert text.count(old) == 1, f"mutation target is not unique in the arc document: {old!r}"
    mutated = tmp_path / "arc.md"
    mutated.write_text(text.replace(old, new), encoding="utf-8")
    return mutated


def test_check_passes_on_committed_file() -> None:
    assert generate_arc.main(["--level", "a1", "--check"]) == 0


def test_a1_has_55_contiguous_positions_with_unique_slugs() -> None:
    records = _records()
    assert [r["position"] for r in records] == list(range(1, 56))
    slugs = [r["slug"] for r in records]
    assert len(set(slugs)) == 55


def test_literacy_positions_letters_and_lessons() -> None:
    records = _records()
    assert [r["slug"] for r in records[:7]] == [
        "sounds-letters-and-hello", "reading-ukrainian", "special-signs", "stress-and-melody",
        "who-am-i", "my-family", "checkpoint-first-contact",
    ]
    assert records[0]["letters"] == list("АМОТКЛИІП")
    assert [r["est_lessons"] for r in records[:7]] == [6, 8, 3, 2, 4, 3, 2]
    letters = [letter for record in records[:3] for letter in record["letters"]]
    assert len(letters) == len(set(letters)) == 33
    assert set(letters) == set("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ")


def test_standard_line_refs_parsing() -> None:
    records = {r["position"]: r for r in _records()}
    assert records[2]["standard_line_refs"] == [[571, 572]]
    assert records[3]["standard_line_refs"] == [[571, 572], [574, 575]]
    assert records[5]["standard_line_refs"] == [[485, 485]]
    assert records[34]["standard_line_refs"] == [[523, 525], [345, 346], [352, 352], [361, 361], [377, 377]]
    assert records[28]["standard_line_refs"] == []


def test_mutation_one_slug_breaks_check(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, "`euphony`", "`euphony-x`")
    assert generate_arc.main(["--level", "a1", "--check", "--doc", str(mutated)]) == 1


def test_mutation_one_lesson_count_fails_stated_total_check(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS42_ROW, POS42_ROW.replace("| — | 2 |", "| — | 5 |"))
    with pytest.raises(generate_arc.ArcGenerationError, match="stated lesson total"):
        generate_arc.generate_yaml(mutated)


def test_bolded_count_mismatch_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS1_ROW_FRAGMENT, POS1_ROW_FRAGMENT.replace("**9 letters**", "**8 letters**"))
    with pytest.raises(generate_arc.ArcGenerationError):
        generate_arc.generate_yaml(mutated)


def test_literacy_row_missing_cell_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS3_ROW, POS3_ROW.rsplit("|", 2)[0] + "|")
    with pytest.raises(generate_arc.ArcGenerationError, match="cells"):
        generate_arc.generate_yaml(mutated)


def test_est_lessons_total_emitted_and_matches_stated_total() -> None:
    data = yaml.safe_load(generate_arc.generate_yaml(ARC_DOC))
    assert data["est_lessons_total"] == 165
    assert data["est_lessons_total"] == sum(r["est_lessons"] for r in data["positions"])


def test_stated_total_sentence_removed_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, STATED_TOTAL_SENTENCE + " ", "")
    with pytest.raises(generate_arc.ArcGenerationError, match="no stated lesson total"):
        generate_arc.generate_yaml(mutated)


def test_unknown_skills_code_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS3_ROW, POS3_ROW.replace(POS3_SKILLS, "| X | 3 |"))
    with pytest.raises(generate_arc.ArcGenerationError):
        generate_arc.generate_yaml(mutated)


def test_skills_trailing_comma_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS3_ROW, POS3_ROW.replace(POS3_SKILLS, "| Li, | 3 |"))
    with pytest.raises(generate_arc.ArcGenerationError, match="empty skill token"):
        generate_arc.generate_yaml(mutated)


def test_skills_duplicate_code_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS3_ROW, POS3_ROW.replace(POS3_SKILLS, "| Li, Li | 3 |"))
    with pytest.raises(generate_arc.ArcGenerationError, match="repeats skill code"):
        generate_arc.generate_yaml(mutated)


def test_unbackticked_line_ref_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, "(`:485`)", "(:485)")
    with pytest.raises(generate_arc.ArcGenerationError, match="must be backticked"):
        generate_arc.generate_yaml(mutated)


def test_backticked_ref_en_dash_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS2_SKILLS, POS2_SKILLS.replace(":571-572", ":571–572"))
    with pytest.raises(generate_arc.ArcGenerationError, match="ASCII hyphen"):
        generate_arc.generate_yaml(mutated)


def test_inverted_line_ref_range_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS2_SKILLS, POS2_SKILLS.replace(":571-572", ":572-571"))
    with pytest.raises(generate_arc.ArcGenerationError, match="inverted range"):
        generate_arc.generate_yaml(mutated)


def test_non_range_position_row_range_fails(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS42_ROW, POS42_ROW.replace("| 42 |", "| 42–43 |"))
    with pytest.raises(generate_arc.ArcGenerationError):
        generate_arc.generate_yaml(mutated)


def test_loader_roundtrip() -> None:
    positions = loader.load_arc("a1")
    assert len(positions) == 55
    first = positions[0]
    assert first.slug == "sounds-letters-and-hello"
    assert first.letters == list("АМОТКЛИІП")
    assert positions[27].slug == "euphony"
    assert positions[27].skills == []
    assert positions[27].letters is None
    assert positions[44].standard_line_refs == [(294, 311), (358, 360), (489, 493)]


def test_generated_a1_orientation_loads_all_55_positions(tmp_path: Path) -> None:
    generated = tmp_path / "_arc.yaml"
    generated.write_text(generate_arc.generate_yaml(ARC_DOC), encoding="utf-8")
    positions = loader.load_arc("a1", arc_path=generated)
    assert [p.position for p in positions] == list(range(1, 56))
    assert [(p.position, p.band_key) for p in positions if p.band_key is not None] == [(1, "a1-orientation")]
    assert len([p for p in positions if p.band_key is None]) == 54
    assert sum(p.est_lessons for p in positions) == 165


@pytest.mark.parametrize(
    "position, band_key",
    [(1, "a1-m01-03"), (1, "unknown"), (1, ""), (2, "a1-orientation"), (2, "a1-m01-03"), (55, "a1-orientation")],
)
def test_loader_rejects_invalid_a1_band_declarations(tmp_path: Path, position: int, band_key: str) -> None:
    data = yaml.safe_load(generate_arc.generate_yaml(ARC_DOC))
    data["positions"][position - 1]["band_key"] = band_key
    invalid = tmp_path / "_arc.yaml"
    invalid.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match=re.escape("fails schemas/arc.schema.json")):
        loader.load_arc("a1", arc_path=invalid)


def test_loader_raises_on_stale_source_sha256(tmp_path: Path) -> None:
    stale = tmp_path / "_arc.yaml"
    text = ARC_YAML.read_text(encoding="utf-8")
    text = re.sub(r"sha256: [0-9a-f]{64}", "sha256: " + "ab" * 32, text, count=1)
    stale.write_text(text, encoding="utf-8")
    with pytest.raises(loader.ArcStaleError, match="not regenerated"):
        loader.load_arc("a1", arc_path=stale)


def test_loader_raises_on_schema_invalid_yaml(tmp_path: Path) -> None:
    data = yaml.safe_load(ARC_YAML.read_text(encoding="utf-8"))
    data["bogus_key"] = 1
    invalid = tmp_path / "_arc.yaml"
    invalid.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="bogus_key"):
        loader.load_arc("a1", arc_path=invalid)


def test_loader_raises_on_inverted_line_ref_range(tmp_path: Path) -> None:
    """The schema cannot express start <= end with prefixItems; the loader checks it."""
    data = yaml.safe_load(ARC_YAML.read_text(encoding="utf-8"))
    refs = data["positions"][1]["standard_line_refs"]
    assert refs == [[571, 572]]
    refs[0] = [572, 571]
    inverted = tmp_path / "_arc.yaml"
    inverted.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="inverted standard_line_refs range"):
        loader.load_arc("a1", arc_path=inverted)


def test_loader_refuses_arc_path_under_plans() -> None:
    with pytest.raises(ValueError, match="lesson-plans/"):
        loader.load_arc("a1", arc_path=REPO_ROOT / "curriculum/l2-uk-en/plans/a1/_arc.yaml")


def test_loader_never_reads_plans_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An _arc.yaml under plans/<level>/ is invisible to load_arc.

    Scoping rule (fresh-build-plan-schema.md §1): load_arc resolves only
    curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml and never searches or
    falls back to plans/. With a repo root that has the arc only under
    plans/a1/, load_arc must fail with FileNotFoundError.
    """
    root = tmp_path / "repo"
    (root / "schemas").mkdir(parents=True)
    shutil.copy(REPO_ROOT / "schemas/arc.schema.json", root / "schemas/arc.schema.json")
    plans_dir = root / "curriculum/l2-uk-en/plans/a1"
    plans_dir.mkdir(parents=True)
    shutil.copy(ARC_YAML, plans_dir / "_arc.yaml")
    monkeypatch.setattr(loader, "REPO_ROOT", root)
    with pytest.raises(FileNotFoundError):
        loader.load_arc("a1")
