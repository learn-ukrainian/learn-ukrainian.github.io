"""plan-validate --provisional-pack, --write-report and the plan_bytes override (#8397 E3c-2).

Every case runs the live CLI (``validate_main``) or ``validate_plan`` against the
plan-review fixture world of tests/helpers/plan_review_world.py: a tmp curriculum
tree that is a git repository with origin/main at HEAD.
"""

from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest
import yaml

from scripts.curriculum.evidence import lock
from scripts.curriculum.validate import codes
from scripts.curriculum.validate.validate import main as validate_main
from scripts.curriculum.validate.validate import validate_plan
from tests.curriculum.test_plan_validate import LEVEL, SLUG
from tests.helpers.plan_review_world import STALE_SHA, Env, build_env, git, sha, validate_provisional

pytestmark = pytest.mark.reads_content


@pytest.fixture
def env(tmp_path: Path) -> Env:
    return build_env(tmp_path)


def _report(env: Env) -> dict:
    return json.loads((env.state_dir / "plan-validate.report.json").read_text(encoding="utf-8"))


def test_provisional_pack_passes_a_stale_evidence_ref_and_records_both_hashes(env: Env, capsys) -> None:
    assert validate_main([LEVEL, SLUG, "--plan", str(env.plan_path)]) == 1
    assert codes.PACK_HASH_MISMATCH in capsys.readouterr().out

    assert validate_provisional(env) == 0
    report = _report(env)
    assert report["mode"] == "provisional"
    assert report["status"] == "pass"
    assert report["failures"] == []
    pending = [item for item in report["not_checked"] if item["code"] == codes.PENDING_PROMOTION]
    assert len(pending) == 1
    assert STALE_SHA in pending[0]["message"]
    assert sha(env.pack_path) in pending[0]["message"]


def test_provisional_pack_still_fails_every_other_rule(env: Env) -> None:
    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["lessons"][0]["steps"][0]["evidence"].append("T-404")
    env.plan_path.write_bytes(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False).encode("utf-8"))
    report = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True)
    assert {outcome.code for outcome in report.failures} == {codes.UNKNOWN_PACK_ID}
    # missing overview_en is required on new A1 Contract 1 provisional submissions
    no_overview = yaml.safe_load(env.plan_path.read_bytes())
    no_overview.pop("overview_en", None)
    no_overview["lessons"][0]["steps"][0]["evidence"].remove("T-404")
    missing_overview = validate_plan(
        LEVEL, SLUG, plan_path=env.plan_path,
        plan_bytes=yaml.safe_dump(no_overview, allow_unicode=True, sort_keys=False).encode("utf-8"),
        provisional_pack=True,
    )
    assert {outcome.code for outcome in missing_overview.failures} == {codes.OVERVIEW_EN_MISSING}
    # overview_en is A1-only: a plan above A1 that carries one is refused (R-15)
    assert codes.OVERVIEW_EN_LEVEL in _above_a1_overview_codes(env)
    # a pack whose bytes disagree with its own lock is not excused by the provisional mode
    env.pack_path.write_bytes(env.pack_path.read_bytes() + b"# edited\n")
    stale = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True)
    assert codes.PACK_LOCK_MISMATCH in {outcome.code for outcome in stale.failures}


def test_a_matching_evidence_ref_has_nothing_pending(env: Env) -> None:
    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["evidence_ref"]["sha256"] = sha(env.pack_path)
    env.plan_path.write_bytes(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False).encode("utf-8"))
    assert validate_provisional(env) == 0
    assert codes.PENDING_PROMOTION not in {item["code"] for item in _report(env)["not_checked"]}


@pytest.mark.parametrize("extra", [["--strict"], ["--allow-missing-prior"], ["--strict", "--allow-missing-prior"]])
def test_provisional_pack_refuses_strict_and_waivers(env: Env, extra: list[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        validate_main([LEVEL, SLUG, "--plan", str(env.plan_path), "--provisional-pack", *extra])
    assert excinfo.value.code == 2
    assert not (env.state_dir / "plan-validate.report.json").exists()


def test_write_report_bytes_mode_and_inputs(env: Env) -> None:
    assert validate_provisional(env) == 0
    path = env.state_dir / "plan-validate.report.json"
    first = path.read_bytes()
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert first.endswith(b"\n")
    document = json.loads(first)
    assert first.decode("utf-8") == json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n"

    assert validate_provisional(env) == 0
    assert path.read_bytes() == first  # deterministic

    inputs = document["inputs"]
    base = f"curriculum/l2-uk-en/lesson-plans/{LEVEL}"
    ev = f"curriculum/l2-uk-en/evidence/{LEVEL}"
    expected = {
        f"{base}/{SLUG}.yaml": env.plan_path,
        f"{base}/_arc.yaml": env.plans_dir / "_arc.yaml",
        f"{base}/_grammar.yaml": env.plans_dir / "_grammar.yaml",
        f"{base}/_scope/{SLUG}.yaml": env.plans_dir / "_scope" / f"{SLUG}.yaml",
        f"{base}/mod-zero.yaml": env.plans_dir / "mod-zero.yaml",
        f"{ev}/{SLUG}.yaml": env.pack_path,
        f"{ev}/{SLUG}.yaml.lock": Path(f"{env.pack_path}.lock"),
        f"{ev}/_words.yaml": env.words_path,
        f"{ev}/_words.yaml.lock": Path(f"{env.words_path}.lock"),
    }
    for relative, file in expected.items():
        assert inputs[relative] == sha(file), relative
    assert "schemas/module-plan-v2.schema.json" in inputs
    assert f"schemas/activities-{LEVEL}.schema.json" in inputs
    assert "schemas/arc.schema.json" in inputs
    assert "docs/epics/fresh-build-a1-arc.md" in inputs


def test_report_records_only_earlier_positions_as_prior_plan_inputs(env: Env) -> None:
    later = env.plans_dir / "mod-later.yaml"
    plan = yaml.safe_load((env.plans_dir / "mod-zero.yaml").read_bytes())
    plan["slug"], plan["arc_ref"]["position"] = "mod-later", 3
    later.write_bytes(yaml.safe_dump(plan, sort_keys=False).encode("utf-8"))
    validate_provisional(env)
    inputs = _report(env)["inputs"]
    assert f"curriculum/l2-uk-en/lesson-plans/{LEVEL}/mod-zero.yaml" in inputs
    assert f"curriculum/l2-uk-en/lesson-plans/{LEVEL}/mod-later.yaml" not in inputs


def test_a_failing_run_still_writes_its_report(env: Env) -> None:
    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["minutes"] = 60
    env.plan_path.write_bytes(yaml.safe_dump(plan, sort_keys=False).encode("utf-8"))
    assert validate_provisional(env) == 1
    assert _report(env)["status"] == "fail"


def test_provisional_mode_runs_the_append_only_registry_check(env: Env) -> None:
    registry = env.plans_dir / "_grammar.yaml"
    records = yaml.safe_load(registry.read_bytes())
    records[0]["point"] = "A point rewritten after the merge base."
    registry.write_bytes(yaml.safe_dump(records, allow_unicode=True, sort_keys=False).encode("utf-8"))
    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["lessons"][0]["inventory"]["grammar"][0]["point"] = records[0]["point"]
    env.plan_path.write_bytes(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False).encode("utf-8"))
    git(env.root, "add", "-A")
    git(env.root, "commit", "-q", "-m", "edit the merged point")

    provisional = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True)
    assert codes.REGISTRY_APPEND_ONLY_VIOLATION in {outcome.code for outcome in provisional.failures}
    final = validate_plan(LEVEL, SLUG, plan_path=env.plan_path)
    assert codes.REGISTRY_APPEND_ONLY_VIOLATION not in {outcome.code for outcome in final.failures}


def test_plan_bytes_override_replaces_the_file_bytes(env: Env) -> None:
    on_disk = env.plan_path.read_bytes()
    promoted = yaml.safe_load(on_disk)
    promoted["evidence_ref"]["sha256"] = sha(env.pack_path)
    override = yaml.safe_dump(promoted, allow_unicode=True, sort_keys=False).encode("utf-8")
    assert codes.PACK_HASH_MISMATCH in {o.code for o in validate_plan(LEVEL, SLUG, plan_path=env.plan_path).failures}
    report = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, plan_bytes=override)
    assert report.ok, report.render_text()
    assert env.plan_path.read_bytes() == on_disk
    from hashlib import sha256

    assert report.inputs[f"curriculum/l2-uk-en/lesson-plans/{LEVEL}/{SLUG}.yaml"] == sha256(override).hexdigest()


def produced_provisional_codes(root: Path) -> set[str]:
    """The codes the provisional mode produces, for the every-code-is-produced registry test."""
    env = build_env(root)
    green = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True).codes()
    no_overview = yaml.safe_load(env.plan_path.read_bytes())
    no_overview.pop("overview_en", None)
    overview_codes = validate_plan(
        LEVEL, SLUG, plan_path=env.plan_path,
        plan_bytes=yaml.safe_dump(no_overview, allow_unicode=True, sort_keys=False).encode("utf-8"),
        provisional_pack=True,
    ).codes()
    level_codes = _above_a1_overview_codes(env)
    _unrepresentable_a1_choices(env)
    unrep = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True).codes()
    _r2_r3_rule_violations(env)
    r2_r3 = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True).codes()
    return green | overview_codes | level_codes | unrep | r2_r3


def _above_a1_overview_codes(env: Env) -> set[str]:
    """Failure codes for the fixture plan relabelled A2 while it keeps its overview_en."""
    above_a1 = yaml.safe_load(env.plan_path.read_bytes())
    assert above_a1.get("overview_en")
    above_a1["level"] = "a2"
    for lesson in above_a1["lessons"]:
        # the schema admits these A1-only fields at no other level
        for step in lesson["steps"]:
            step.pop("task", None)
            if "T-404" in step.get("evidence", []):
                step["evidence"].remove("T-404")
        for activity in lesson.get("activities", []):
            activity.pop("item_kinds", None)
    report = validate_plan(
        LEVEL, SLUG, plan_path=env.plan_path,
        plan_bytes=yaml.safe_dump(above_a1, allow_unicode=True, sort_keys=False).encode("utf-8"),
        provisional_pack=True,
    )
    return {outcome.code for outcome in report.failures}


def _r2_r3_rule_violations(env: Env) -> None:
    plan = yaml.safe_load(env.plan_path.read_bytes())
    pack = yaml.safe_load(env.pack_path.read_bytes())
    pack["texts"][0]["quote"] = "Ukrainian uses the Cyrillic alphabet."
    lock.write(env.pack_path, lock.yaml_bytes(pack))
    activities = plan["lessons"][0]["activities"]
    activities[0]["item_kinds"] = [
        {"kind": "teach-content", "options_from": "teach-options", "target_record": "c1"},
        {"kind": "comprehension", "options_from": "text", "host": {"kind": "quote", "ref": "T-001"}},
    ]
    activities[0]["targets"] = ["W-001"]  # W-001 is introduced in s2, after a1 in s1
    activities[2]["item_kinds"] = [{"kind": "comprehension", "options_from": "text", "host": {"kind": "dialogue"}}]
    env.plan_path.write_bytes(lock.yaml_bytes(plan))


def _unrepresentable_a1_choices(env: Env) -> None:
    plan = yaml.safe_load(env.plan_path.read_bytes())
    activities = plan["lessons"][0]["activities"]
    activities[0]["item_kinds"] = [{
        "kind": "listening", "options_from": "clips", "target_record": "W-003", "option_records": ["V-001", "V-002"],
    }]
    del activities[2]["item_kinds"]
    env.plan_path.write_bytes(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False).encode("utf-8"))


def test_provisional_choice_gate_refuses_undeclared_items_and_uncited_clips(env: Env) -> None:
    assert validate_provisional(env) == 0
    valid = _report(env)
    assert any(row["code"] == codes.A1_CHOICE_CHECKED and "a1 (quiz) item 1" in row["message"] for row in valid["notes"])
    _unrepresentable_a1_choices(env)
    assert validate_provisional(env) == 1
    failures = {(row["code"], row["message"]) for row in _report(env)["failures"]}
    assert (codes.A1_CHOICE_UNREPRESENTABLE, "a1 (quiz) item 1: choice_video_not_cited") in failures
    assert (codes.A1_CHOICE_UNDECLARED, "a3 (quiz): item count and representability are unknown") in failures

    plan = yaml.safe_load(env.plan_path.read_bytes())
    pack = yaml.safe_load(env.pack_path.read_bytes())
    lesson = plan["lessons"][0]
    letters = lesson["inventory"]["phonetics"]["letters"]
    lesson["activities"][0]["item_kinds"] = [{
        "kind": "letter", "options_from": "letters", "target_record": "V-009", "option_records": letters,
    }]
    lesson["activities"][2]["item_kinds"] = [
        {"kind": "comprehension", "options_from": "text", "host": {"kind": "dialogue"}},
    ]
    lesson["videos"].append({"evidence": "V-009", "use": "Before the first choice."})
    pack["videos"].append({"id": "V-009", "url": "https://example.org/cue", "models": {"letters": letters[:1]}})
    lock.write(env.pack_path, lock.yaml_bytes(pack))
    env.plan_path.write_bytes(lock.yaml_bytes(plan))
    assert validate_provisional(env) == 1
    assert {row["code"] for row in _report(env)["failures"]} == {
        codes.CHOICE_OPTION_NOT_DECODABLE,
        codes.A1_ACTIVITY_TARGET_UNTAUGHT,
    }


def test_r2_untaught_activity_target_fails_plan_validate(env: Env) -> None:
    """Defect class (R2): A1 activity targets a word, letter, V- clip model or grammar id not yet taught."""
    plan = yaml.safe_load(env.plan_path.read_bytes())
    pack = yaml.safe_load(env.pack_path.read_bytes())
    lesson = plan["lessons"][0]
    letters = lesson["inventory"]["phonetics"]["letters"]
    # s1 introduces only letters[0]; s2 introduces letters[1], W-001 and G-a1-001.
    pack["videos"].append({"id": "V-009", "url": "https://example.org/cue", "models": {"words": ["W-001"]}})
    lesson["videos"].append({"evidence": "V-009", "use": "Untaught word model."})
    lock.write(env.pack_path, lock.yaml_bytes(pack))
    lesson["activities"][0]["targets"] = ["W-001"]
    lesson["activities"][0]["item_kinds"] = [
        {"kind": "feature", "options_from": "syllable-counts", "target_record": "W-001", "form_tags": "tag-a"},
        {"kind": "letter", "options_from": "letters", "target_record": "V-009", "option_records": letters},
        {"kind": "form", "options_from": "forms", "target_record": "G-a1-001"},
    ]
    env.plan_path.write_bytes(lock.yaml_bytes(plan))
    report = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True)
    r2_messages = [o.message for o in report.failures if o.code == codes.A1_ACTIVITY_TARGET_UNTAUGHT]
    assert any("lesson 1" in m and "a1 (quiz)" in m and "item 1" in m and "W-001" in m for m in r2_messages)
    assert any("lesson 1" in m and "a1 (quiz)" in m and "item 2" in m and "V-009" in m and "W-001" in m for m in r2_messages)
    assert any("lesson 1" in m and "a1 (quiz)" in m and "item 2" in m and letters[1] in m for m in r2_messages)
    assert any("lesson 1" in m and "a1 (quiz)" in m and "item 3" in m and "G-a1-001" in m for m in r2_messages)


def test_r2_ear_taught_clip_credits_word_and_item_cannot_self_teach(env: Env) -> None:
    """Defect class (R2 ear-taught): plan-validate refuses an activity on a word taught by ear through a cited clip;
    and an option clip or item's own practice-step host clip alone never counts as teaching."""
    import hashlib

    audio_dir = env.root / "site/public/audio/a1/mod-one"
    media_dir = env.root / "site/public/media/a1/mod-one"
    audio_dir.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)
    (audio_dir / "v090.mp3").write_bytes(b"audio-v090")
    (audio_dir / "v091.mp3").write_bytes(b"audio-v091")
    (audio_dir / "v092.mp3").write_bytes(b"audio-v092")
    img90 = media_dir / "i090.png"
    img91 = media_dir / "i091.png"
    img90.write_bytes(b"png-i090")
    img91.write_bytes(b"png-i091")

    words = yaml.safe_load(env.words_path.read_bytes())
    for wid, lemma, gloss in (("W-090", "ear-taught", "instructor"), ("W-091", "ear-untaught", "engineer")):
        words["words"].append({
            "id": wid,
            "lemma": lemma,
            "pos": "noun",
            "gloss_en": gloss,
            "forms": [{"form": lemma, "tags": "tag-a", "stressed": lemma, "stress_source": "ulif", "learner": True}],
        })
    # Ensure W-003 has learner: True on its lemma form so matching_model accepts V-092.
    for entry in words["words"]:
        if entry["id"] == "W-003":
            entry["forms"][0]["learner"] = True
    lock.write(env.words_path, lock.yaml_bytes(words))

    pack = yaml.safe_load(env.pack_path.read_bytes())
    pack["videos"].extend([
        {"id": "V-090", "url": "/audio/a1/mod-one/v090.mp3", "models": {"letters": [], "words": ["W-090"]}},
        {"id": "V-091", "url": "/audio/a1/mod-one/v091.mp3", "models": {"letters": [], "words": ["W-091"]}},
        {"id": "V-092", "url": "/audio/a1/mod-one/v092.mp3", "models": {"letters": [], "words": ["W-003"]}},
    ])
    pack["images"] = [
        {
            "id": "I-090",
            "file": "site/public/media/a1/mod-one/i090.png",
            "sha256": hashlib.sha256(img90.read_bytes()).hexdigest(),
            "depicts": ["W-090"],
            "alt_en": "Instructor icon",
            "author": "Fixture",
            "owner": "Fixture",
            "license": "CC-BY-4.0",
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
        },
        {
            "id": "I-091",
            "file": "site/public/media/a1/mod-one/i091.png",
            "sha256": hashlib.sha256(img91.read_bytes()).hexdigest(),
            "depicts": ["W-091"],
            "alt_en": "Engineer icon",
            "author": "Fixture",
            "owner": "Fixture",
            "license": "CC-BY-4.0",
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
        },
    ]
    lock.write(env.pack_path, lock.yaml_bytes(pack))

    plan = yaml.safe_load(env.plan_path.read_bytes())
    lesson = plan["lessons"][0]
    lesson["videos"].extend([
        {"evidence": "V-090", "use": "Teaches W-090 by ear in s1."},
        {"evidence": "V-091", "use": "Untaught distractor / practice-only clip for W-091."},
        {"evidence": "V-092", "use": "Models prior-plan word W-003."},
    ])
    # s1 (kind: teach) cites V-090 (teaching W-090 by ear) and the picture cues, NOT V-091.
    lesson["steps"][0]["evidence"].extend(["V-090", "I-090", "I-091"])
    # s3 (kind: practice) cites V-091 only for a3, never in any teach step.
    lesson["steps"][2]["evidence"].append("V-091")
    lesson["activities"][0]["item_kinds"] = [
        {
            "kind": "listening",
            "options_from": "images",
            "host": {"kind": "video", "ref": "V-090"},
            "target_record": "W-090",
            "option_records": ["I-090", "I-091"],
        },
        {
            "kind": "listening",
            "options_from": "clips",
            "target_record": "W-003",
            "option_records": ["V-092", "V-091"],
        },
    ]
    lesson["activities"][2]["item_kinds"] = [
        {
            "kind": "listening",
            "options_from": "images",
            "host": {"kind": "video", "ref": "V-090"},
            "target_record": "W-090",
            "option_records": ["I-090", "I-091"],
        },
        {
            "kind": "listening",
            "options_from": "images",
            "host": {"kind": "video", "ref": "V-091"},
            "target_record": "W-091",
            "option_records": ["I-090", "I-091"],
        },
    ]
    env.plan_path.write_bytes(lock.yaml_bytes(plan))

    report = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True)
    r2_messages = [o.message for o in report.failures if o.code == codes.A1_ACTIVITY_TARGET_UNTAUGHT]
    # W-090 taught by ear in s1 passes R2 in both s1 (a1 item 1) and s3 (a3 item 1).
    assert not any("W-090" in m for m in r2_messages), r2_messages
    assert any("a1 (quiz) item 1: listening/images" in o.message for o in report.notes if o.code == codes.A1_CHOICE_CHECKED)
    assert any("a3 (quiz) item 1: listening/images" in o.message for o in report.notes if o.code == codes.A1_CHOICE_CHECKED)
    # Option clip V-091 alone (a1 item 2) does not count as teaching W-091.
    assert any("a1 (quiz) item 2" in m and "V-091" in m and "W-091" in m for m in r2_messages), r2_messages
    # Practice-step / own-host clip V-091 (a3 item 2) does not count as teaching its own target W-091.
    assert any("a3 (quiz) item 2" in m and "target word W-091" in m for m in r2_messages), r2_messages


def test_r3_teach_content_withdrawn_fails_plan_validate(env: Env) -> None:
    """Defect class (R3): withdrawn A1 teach-content/teach-options choice admitted in a plan or resolver."""
    from scripts.build.fresh.record_choices import ChoiceError, ChoiceRecords

    plan = yaml.safe_load(env.plan_path.read_bytes())
    plan["lessons"][0]["activities"][0]["item_kinds"] = [
        {"kind": "teach-content", "options_from": "teach-options", "target_record": "c1"},
    ]
    env.plan_path.write_bytes(lock.yaml_bytes(plan))
    report = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True)
    withdrawn = [o for o in report.failures if o.code == codes.A1_TEACH_CONTENT_WITHDRAWN]
    assert len(withdrawn) == 1
    assert "lesson 1" in withdrawn[0].message and "a1 (quiz)" in withdrawn[0].message and "item 1" in withdrawn[0].message
    with pytest.raises(ChoiceError, match=r"^teach_content_withdrawn$"):
        ChoiceRecords(plan["lessons"][0], {}, {"words": []}).resolve(
            "quiz", {"kind": "teach-content", "options_from": "teach-options", "target_record": "c1"}
        )


def test_r3_comprehension_non_ukrainian_host_fails_plan_validate(env: Env, tmp_path: Path) -> None:
    """Defect class (R3): A1 comprehension hosted on English text instead of a Ukrainian dialogue or quote."""
    from types import SimpleNamespace

    from scripts.build.fresh import runner

    plan = yaml.safe_load(env.plan_path.read_bytes())
    pack = yaml.safe_load(env.pack_path.read_bytes())
    pack["texts"][0]["quote"] = "Ukrainian uses thirty-three Cyrillic letters."
    lock.write(env.pack_path, lock.yaml_bytes(pack))
    plan["lessons"][0]["activities"][0]["item_kinds"] = [
        {"kind": "comprehension", "options_from": "text", "host": {"kind": "quote", "ref": "T-001"}},
    ]
    env.plan_path.write_bytes(lock.yaml_bytes(plan))
    report = validate_plan(LEVEL, SLUG, plan_path=env.plan_path, provisional_pack=True)
    bad_host = [o for o in report.failures if o.code == codes.A1_COMPREHENSION_HOST_NOT_UKRAINIAN]
    assert len(bad_host) == 1
    assert "lesson 1" in bad_host[0].message and "a1 (quiz)" in bad_host[0].message and "T-001" in bad_host[0].message

    draft = {
        "activities": [{
            "id": "a1",
            "instruction": "Choose.",
            "items": [{
                "kind": "comprehension",
                "host": {"kind": "quote", "ref": "T-001"},
                "question": "How many letters?",
                "options": ["33", "26"],
                "correct": 0,
                "explanation": "Quote check.",
                "option_why": ["Matches.", "Does not match."],
            }],
        }],
        "steps": [{"id": "s1", "blocks": [{"kind": "quote", "ref": "T-001"}, {"kind": "activity", "ref": "a1"}]}],
    }
    row = runner.check_7_a1_choices(
        draft,
        plan["lessons"][0],
        {"words": []},
        SimpleNamespace(tokens=[]),
        state_dir=tmp_path,
        lesson_n=1,
        sources=object(),
        pack=pack,
    )
    assert (row["check"], row["status"], row["code"]) == (7, "failed", "comprehension_host_not_ukrainian")
