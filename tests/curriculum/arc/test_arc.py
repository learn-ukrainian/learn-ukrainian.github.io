"""Tests for the A1 arc generator, generated YAML, and loader (issues #8411, #13975).

Active A1 order: plans/a1-plan-v4.md (Plan 4.1, 65 lessons) is the source of truth;
curriculum/l2-uk-en/lesson-plans/a1/_arc.yaml must stay byte-identical to a fresh
run of scripts/curriculum/arc/generate_arc.py --level a1.
Published A1 landing order: docs/epics/fresh-build-a1-arc.md (55 positions) stays
archived and is read via loader.load_published_arc("a1") without a second _arc.yaml.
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
PLAN_V4_DOC = REPO_ROOT / "plans/a1-plan-v4.md"
ARC_DOC = REPO_ROOT / "docs/epics/fresh-build-a1-arc.md"
ARC_YAML = REPO_ROOT / "curriculum/l2-uk-en/lesson-plans/a1/_arc.yaml"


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


def test_plan_v4_65_lessons_match_plan_tables_and_moving_lesson_fails_defect_class(tmp_path: Path) -> None:
    """Defect class: A1 _arc.yaml drifting from plans/a1-plan-v4.md lesson order, goals, or letters (AC-01)."""
    plan_text = PLAN_V4_DOC.read_text(encoding="utf-8")
    positions = loader.load_arc("a1")
    assert len(positions) == 65
    assert [p.position for p in positions] == list(range(1, 66))
    assert len({p.slug for p in positions}) == 65
    assert positions[0].slug == "sounds-letters-and-hello"
    assert positions[0].title_uk == "Перші літери, перші слова"
    assert positions[0].letters == ["А", "О", "У", "Е", "І", "М", "Н", "Т", "К", "Л", "С", "Р"]
    assert positions[11].slug == "my-family"
    assert positions[11].title_uk == "Моя сім'я"
    assert positions[64].slug == "a1-finale"

    # Compare directly against the 65 table rows under ## Sections and lessons in plans/a1-plan-v4.md.
    table_rows: list[tuple[int, str, str]] = []
    in_sections = False
    for line in plan_text.splitlines():
        if line.strip() == "## Sections and lessons":
            in_sections = True
            continue
        if in_sections and line.startswith("## "):
            break
        if in_sections and re.match(r"^\|\s*\d+\s*\|", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            table_rows.append((int(cells[0]), cells[1], cells[2]))
    assert len(table_rows) == 65
    assert [(p.position, p.title_uk, p.job) for p in positions] == table_rows

    # All 33 Ukrainian letters appear exactly once across Section 1 (lessons 1–8).
    s1_letters = [ch for p in positions[:8] for ch in (p.letters or [])]
    assert len(s1_letters) == len(set(s1_letters)) == 33
    assert set(s1_letters) == set("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩьЮЯ")

    # Mutating one lesson's position (swapping lessons 12 and 13) fails --check.
    l12 = "| 12 | Моя сім'я | name your family; мій, моя, мої | 6 | 24 |"
    l13 = "| 13 | У мене є… | say what you have, ask what someone has (things, brothers and sisters), and answer yes or no | 6 | 13 |"
    assert l12 in plan_text and l13 in plan_text
    swapped = plan_text.replace(
        f"{l12}\n{l13}",
        f"{l13.replace('| 13 |', '| 12 |', 1)}\n{l12.replace('| 12 |', '| 13 |', 1)}",
        1,
    )
    mutated = tmp_path / "a1-plan-v4.md"
    mutated.write_text(swapped, encoding="utf-8")
    assert generate_arc.main(["--level", "a1", "--check", "--doc", str(mutated)]) == 1


def test_plan_v4_histories_cite_real_lines_and_respect_tiers_defect_class(tmp_path: Path) -> None:
    """Defect class: missing plan line citations, tier demotion, or stale section-2 detail (AC-02)."""
    s2_real = REPO_ROOT / "plans/a1-plan-v4-section-2.md"
    source_line_counts = {"plans/a1-plan-v4.md": len(PLAN_V4_DOC.read_text(encoding="utf-8").splitlines())}
    if s2_real.is_file():
        source_line_counts["plans/a1-plan-v4-section-2.md"] = len(s2_real.read_text(encoding="utf-8").splitlines())
    positions = loader.load_arc("a1")
    for pos in positions[:13]:
        assert pos.history is not None and pos.history.words, f"lesson {pos.position} missing history"
        expected_source = (
            "plans/a1-plan-v4-section-2.md" if (pos.position >= 9 and s2_real.is_file()) else "plans/a1-plan-v4.md"
        )
        for entry in pos.history.words:
            assert entry.tier in {"use_alone", "use_with_model", "recognise"}
            assert entry.source == expected_source
            assert 1 <= entry.line <= source_line_counts[entry.source]

    # Before lesson 1: empty history; before lesson 12 and 14: all 33 letters and non-demoted tiers.
    h1 = loader.cumulative_arc_history(positions, 1)
    assert h1.letters == {} and h1.words == {}
    h12 = loader.cumulative_arc_history(positions, 12)
    h14 = loader.cumulative_arc_history(positions, 14)
    assert len(h12.letters) == 33 and len(h14.letters) == 33
    assert "привіт" in {w.form for w in h12.use_alone}
    assert "кіт" in {w.form for w in h12.recognise}  # C4: never raised
    assert "кава" in {w.form for w in h12.use_with_model}  # C4: stays modelled
    assert "це" in {w.form for w in h12.use_alone}  # C4: use_alone from L11
    assert "мій" in {w.form for w in h14.use_with_model}  # C5: L12 possessives modelled
    assert "будь" in {w.form for w in h14.use_with_model}  # C6: never demoted

    # Companion section-2 detail file upgrades L9–13 out of provisional mode and fails closed when stale,
    # including when callers pass an explicit doc_path (F1).
    plans_dir = tmp_path / "plans"
    plans_dir.mkdir()
    doc_copy = plans_dir / "a1-plan-v4.md"
    doc_copy.write_bytes(PLAN_V4_DOC.read_bytes())
    s2 = plans_dir / "a1-plan-v4-section-2.md"
    s2.write_text(
        "\n".join(
            [
                "### Lesson 9. Хто я?",
                "- **Words to use:** ти, ви, взаємно, непогано.",
                "- **Words to recognise:** він, вона.",
                "### Lesson 10. Мова і національність",
                "- **Words to use:** українець, говорю, українською.",
                "- **Words to recognise:** мова.",
                "### Lesson 11. Хто це? Що це?",
                "- **Words to use:** хто, що, це, стіл.",
                "- **Words to recognise:** халва.",
                "### Lesson 12. Моя сім'я",
                "- **Words to use:** сім'я, мама, мій.",
                "- **Words to recognise:** родина.",
                "### Lesson 13. У мене є…",
                "- **Words to use:** у, мене, є, немає.",
                "- **Words to recognise:** будь ласка, жаль.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    rendered = generate_arc.render_arc_yaml(
        doc_copy.read_bytes(),
        "plans/a1-plan-v4.md",
        "a1",
        section2_bytes=s2.read_bytes(),
        section2_rel_path="plans/a1-plan-v4-section-2.md",
    )
    arc_copy = tmp_path / "_arc.yaml"
    arc_copy.write_text(rendered, encoding="utf-8")
    parsed = yaml.safe_load(rendered)
    assert parsed["source"]["section_details"][0]["path"] == "plans/a1-plan-v4-section-2.md"
    assert parsed["positions"][8]["history"].get("provisional") is not True
    # Fresh companion loads cleanly with explicit doc_path; mutating it must raise ArcStaleError.
    loaded_positions = loader.load_arc("a1", arc_path=arc_copy, doc_path=doc_copy)
    h14_s2 = loader.cumulative_arc_history(loaded_positions, 14)
    assert h14_s2.words["будь"].tier == "use_with_model"
    assert h14_s2.words["немає"].tier == "use_alone"
    assert h14_s2.words["мій"].tier == "use_with_model"  # C5 ruling
    s2.write_text(s2.read_text(encoding="utf-8") + "\n<!-- drift -->\n", encoding="utf-8")
    with pytest.raises(loader.ArcStaleError, match="section detail"):
        loader.load_arc("a1", arc_path=arc_copy, doc_path=doc_copy)


def test_published_a1_reader_preserves_55_archived_positions_defect_class() -> None:
    """Defect class: published /a1/ site reader accidentally reading 65-lesson Plan 4.1 order (AC-03)."""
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


def test_loader_roundtrip() -> None:
    positions = loader.load_arc("a1")
    assert len(positions) == 65
    first = positions[0]
    assert first.slug == "sounds-letters-and-hello"
    assert first.letters == ["А", "О", "У", "Е", "І", "М", "Н", "Т", "К", "Л", "С", "Р"]
    assert first.band_key is None
    assert positions[11].slug == "my-family"
    assert positions[11].letters is None
    assert positions[64].slug == "a1-finale"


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
    shutil.copy(ARC_YAML, plans_dir / "_arc.yaml")
    monkeypatch.setattr(loader, "REPO_ROOT", root)
    with pytest.raises(FileNotFoundError):
        loader.load_arc("a1")


def _position_one_history(arc_text: str) -> dict[str, dict]:
    data = yaml.safe_load(arc_text)
    first = data["positions"][0]
    assert first["slug"] == "sounds-letters-and-hello"
    return {entry["form"]: entry for entry in first["history"]["words"]}


def test_lesson_one_history_comes_only_from_plan_text_defect_class_hardcoded_learner_claims(tmp_path: Path) -> None:
    """Defect class: the generator adding lesson-one learner history the plan source does not teach.

    The letters-first opener (C-11882) teaches only the readable greeting; check-in and name words
    must not become position-1 learner history unless the plan's own Short exchange cell prints them.
    """
    history = _position_one_history(generate_arc.generate_yaml(PLAN_V4_DOC))
    for form in ("як", "справи", "добре", "мене", "звати"):
        assert form not in history, f"position 1 history claims untaught {form!r}"
    assert history["привіт"]["tier"] == "use_alone"
    for form in ("мама", "тато", "місто", "море", "ніс"):
        assert history[form]["tier"] == "recognise"

    plan_text = PLAN_V4_DOC.read_text(encoding="utf-8")
    old_cell = "| — Привіт! — Привіт! |"
    assert plan_text.count(old_cell) == 1
    mutated = tmp_path / "a1-plan-v4.md"
    mutated.write_text(plan_text.replace(old_cell, "| Привіт! Як справи? |"), encoding="utf-8")
    shutil.copy(PLAN_V4_DOC.with_name("a1-plan-v4-section-2.md"), tmp_path / "a1-plan-v4-section-2.md")
    derived = _position_one_history(generate_arc.generate_yaml(mutated))
    assert derived["як"]["tier"] == "use_alone"
    assert derived["справи"]["tier"] == "use_alone"
