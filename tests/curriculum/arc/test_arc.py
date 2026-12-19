"""Tests for the A1 arc generator, generated YAML, and loader (issues #8411, #13975).

Active A1 order comes from the approved package. The separate published order
is retained for landing pages.
Mutation tests run against temporary copies — committed files are never touched.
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
PLAN = REPO_ROOT / generate_arc.PLAN
ARC_DOC = REPO_ROOT / "docs/epics/fresh-build-a1-arc.md"



POS1_ROW_FRAGMENT = "**12 letters**: А Е И І О М Н В П Р Т Я"
POS42_ROW = "| 42 | `hey-friend` | A1.7 | Address people by name: vocative | — | 2 |"
POS5_ROW = next(line for line in ARC_DOC.read_text().splitlines() if line.startswith("| 3 |"))
STATED_TOTAL_SENTENCE = "The lesson counts above are estimates for\norientation only and total 162."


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
    assert records[0]["slug"] == "introduction-to-ukrainian"
    assert records[0]["letters"] == []
    assert [r["est_lessons"] for r in records[:7]] == [2, 5, 4, 4, 5, 3, 2]
    letters = [letter for record in records[1:5] for letter in record["letters"]]
    assert len(letters) == len(set(letters)) == 33
    assert set(letters) == set("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩьЮЯ")


def test_standard_line_refs_parsing() -> None:
    records = {r["position"]: r for r in _records()}
    assert records[3]["standard_line_refs"] == [[588, 588], [485, 485]]
    assert records[5]["standard_line_refs"] == [[571, 572], [343, 344], [362, 365]]
    assert records[34]["standard_line_refs"] == [[523, 525], [345, 346], [352, 352], [361, 361], [377, 377]]
    assert records[28]["standard_line_refs"] == []


def test_mutation_one_slug_breaks_check(tmp_path: Path) -> None:
    """Defect class: silent drift when an archived legacy arc doc mutates."""
    mutated = _mutated_doc(tmp_path, "`euphony`", "`euphony-x`")
    assert generate_arc.main(["--level", "a1", "--check", "--doc", str(mutated)]) == 1


def test_export_cannot_restore_the_published_order_as_an_active_a1_arc(tmp_path: Path) -> None:
    target = tmp_path / "arc.yaml"
    assert generate_arc.main(["--write", "--doc", str(ARC_DOC), "--output", str(target)]) == 1
    assert not target.exists()


def test_a1_order_goals_and_letters_cannot_drift(tmp_path: Path) -> None:
    positions = loader.load_arc("a1")
    assert [p.position for p in positions] == list(range(1, 65))
    for pos in positions:
        assert pos.slug == f"lesson-{pos.position:02}"
        spec = (PLAN.parent / "lessons" / f"{pos.slug}.md").read_text()
        assert spec.splitlines()[0] == f"# L{pos.position:02} · {pos.job}"
        assert pos.job in PLAN.read_text().splitlines()[pos.plan_line - 1]
    letters = [ch for pos in positions[:6] for ch in pos.letters]
    assert len(letters) == len(set(letters)) == 33
    assert [len(pos.letters) for pos in positions[:6]] == [6, 6, 6, 5, 5, 5]
    assert all(pos.letters is None for pos in positions[6:])
    package = shutil.copytree(PLAN.parent, tmp_path / "package")
    changed = package / PLAN.name
    lines = changed.read_text().splitlines(keepends=True)
    first, second = (p.plan_line - 1 for p in positions[:2])
    lines[first], lines[second] = lines[second], lines[first]
    changed.write_text("".join(lines))
    assert generate_arc.main(["--level", "a1", "--check", "--doc", str(changed)]) == 2


def test_a1_histories_have_exact_citations_no_tier_demotion_or_stale_companions(tmp_path: Path) -> None:
    positions = loader.load_arc("a1")
    for pos in positions:
        assert pos.history is not None and not pos.history.provisional
        assert pos.standard_line_refs
        spec = PLAN.parent / "lessons" / f"{pos.slug}.md"
        lines = spec.read_text().splitlines()
        for word in pos.history.words:
            assert word.source == spec.relative_to(REPO_ROOT).as_posix()
            cited = lines[word.line - 1]
            assert word.form in cited
            assert word.tier == ("recognise" if cited.startswith("**Recognise") else "use_alone")
    assert not loader.cumulative_arc_history(positions, 1).words
    history = loader.cumulative_arc_history(positions, 3)
    assert len(history.letters) == 12
    assert len(history.use_alone) == 8
    assert len(history.recognise) == 2
    from dataclasses import replace

    # A lower tier later in the sequence cannot undo independent use.
    original = history.use_alone[0]
    for tier in ("use_with_model", "recognise"):
        lower = replace(positions[2], history=loader.ArcLessonHistory((replace(original, tier=tier),)))
        assert loader.cumulative_arc_history([*positions[:2], lower], 4).words[original.form] == original
    package = shutil.copytree(PLAN.parent, tmp_path / PLAN.parent.relative_to(REPO_ROOT))
    exported = tmp_path / "arc.yaml"
    exported.write_text(generate_arc.generate_yaml(package / PLAN.name))
    assert loader.load_arc("a1", arc_path=exported, doc_path=package / PLAN.name) == positions
    detail = package / "lessons/lesson-12.md"
    detail.write_bytes(detail.read_bytes() + b"\n")
    with pytest.raises(loader.ArcStaleError, match="section detail"):
        loader.load_arc("a1", arc_path=exported, doc_path=package / PLAN.name)
    assert generate_arc.main(["--check", "--doc", str(package / PLAN.name)]) == 2


def test_published_a1_reader_preserves_55_archived_positions_defect_class() -> None:
    """Defect class: published /a1/ site reader accidentally reading 64-lesson v5 order (AC-03)."""
    published = loader.load_published_arc("a1")
    assert len(published) == 55
    assert published[0].slug == "introduction-to-ukrainian"
    assert published[0].band_key == "a1-orientation"
    assert sum(p.est_lessons for p in published) == 162


def test_mutation_one_lesson_count_fails_stated_total_check(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS42_ROW, POS42_ROW.replace("| — | 2 |", "| — | 5 |"))
    with pytest.raises(generate_arc.ArcGenerationError, match="stated lesson total"):
        generate_arc.generate_yaml(mutated)


def test_bolded_count_mismatch_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS1_ROW_FRAGMENT, POS1_ROW_FRAGMENT.replace("**12 letters**", "**11 letters**"))
    with pytest.raises(generate_arc.ArcGenerationError):
        generate_arc.generate_yaml(mutated)


def test_literacy_row_missing_cell_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS5_ROW, POS5_ROW.rsplit("|", 2)[0] + "|")
    with pytest.raises(generate_arc.ArcGenerationError, match="cells"):
        generate_arc.generate_yaml(mutated)


def test_est_lessons_total_emitted_and_matches_stated_total() -> None:
    data = yaml.safe_load(generate_arc.generate_yaml(ARC_DOC))
    assert data["est_lessons_total"] == 162
    assert data["est_lessons_total"] == sum(r["est_lessons"] for r in data["positions"])


def test_stated_total_sentence_removed_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, STATED_TOTAL_SENTENCE + " ", "")
    with pytest.raises(generate_arc.ArcGenerationError, match="no stated lesson total"):
        generate_arc.generate_yaml(mutated)


def test_unknown_skills_code_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS5_ROW, POS5_ROW.replace("| Li, S, W (`:485`) | 4 |", "| X | 3 |"))
    with pytest.raises(generate_arc.ArcGenerationError):
        generate_arc.generate_yaml(mutated)


def test_skills_trailing_comma_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS5_ROW, POS5_ROW.replace("| Li, S, W (`:485`) | 4 |", "| Li, | 3 |"))
    with pytest.raises(generate_arc.ArcGenerationError, match="empty skill token"):
        generate_arc.generate_yaml(mutated)


def test_skills_duplicate_code_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS5_ROW, POS5_ROW.replace("| Li, S, W (`:485`) | 4 |", "| Li, Li | 3 |"))
    with pytest.raises(generate_arc.ArcGenerationError, match="repeats skill code"):
        generate_arc.generate_yaml(mutated)


def test_unbackticked_line_ref_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, "(`:485`)", "(:485)")
    with pytest.raises(generate_arc.ArcGenerationError, match="must be backticked"):
        generate_arc.generate_yaml(mutated)


def test_backticked_ref_en_dash_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, "handwritten forms (`:571-572`, §13)", "handwritten forms (`:571–572`, §13)")
    with pytest.raises(generate_arc.ArcGenerationError, match="ASCII hyphen"):
        generate_arc.generate_yaml(mutated)


def test_inverted_line_ref_range_fails_generation(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, "handwritten forms (`:571-572`, §13)", "handwritten forms (`:572-571`, §13)")
    with pytest.raises(generate_arc.ArcGenerationError, match="inverted range"):
        generate_arc.generate_yaml(mutated)


def test_non_range_position_row_range_fails(tmp_path: Path) -> None:
    mutated = _mutated_doc(tmp_path, POS42_ROW, POS42_ROW.replace("| 42 |", "| 42–43 |"))
    with pytest.raises(generate_arc.ArcGenerationError):
        generate_arc.generate_yaml(mutated)


def test_loader_roundtrip(tmp_path: Path) -> None:
    exported = tmp_path / "_arc.yaml"
    assert generate_arc.main(["--write", "--output", str(exported)]) == 0
    positions = loader.load_arc("a1", arc_path=exported)
    assert positions == loader.load_arc("a1")
    assert positions[0].band_key is None
    assert positions[0].standard_line_refs == [(338, 342), (569, 573)]


def test_generated_a1_orientation_loads_all_55_positions(tmp_path: Path) -> None:
    generated = tmp_path / "_arc.yaml"
    generated.write_text(generate_arc.generate_yaml(ARC_DOC), encoding="utf-8")
    positions = loader.load_arc("a1", arc_path=generated)
    assert [p.position for p in positions] == list(range(1, 56))
    assert [(p.position, p.band_key) for p in positions if p.band_key is not None] == [(1, "a1-orientation")]
    assert len([p for p in positions if p.band_key is None]) == 54
    assert sum(p.est_lessons for p in positions) == 162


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
    text = generate_arc.generate_yaml(PLAN)
    text = re.sub(r"sha256: [0-9a-f]{64}", "sha256: " + "ab" * 32, text, count=1)
    stale.write_text(text, encoding="utf-8")
    with pytest.raises(loader.ArcStaleError, match="not regenerated"):
        loader.load_arc("a1", arc_path=stale)


def test_loader_raises_on_schema_invalid_yaml(tmp_path: Path) -> None:
    data = yaml.safe_load(generate_arc.generate_yaml(PLAN))
    data["bogus_key"] = 1
    invalid = tmp_path / "_arc.yaml"
    invalid.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="bogus_key"):
        loader.load_arc("a1", arc_path=invalid)


def test_loader_raises_on_inverted_line_ref_range(tmp_path: Path) -> None:
    """The schema cannot express start <= end with prefixItems; the loader checks it."""
    data = yaml.safe_load(generate_arc.generate_yaml(ARC_DOC))
    refs = data["positions"][4]["standard_line_refs"]
    assert refs == [[571, 572], [343, 344], [362, 365]]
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
    (plans_dir / "_arc.yaml").write_text(generate_arc.generate_yaml(PLAN))
    monkeypatch.setattr(loader, "REPO_ROOT", root)
    with pytest.raises(FileNotFoundError):
        loader.load_arc("a1")
