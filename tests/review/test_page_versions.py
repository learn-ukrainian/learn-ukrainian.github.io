"""Publication checks for the three route families that display a version."""

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.review import page_versions as versions

FINAL_LINK = "https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/42#issuecomment-1"


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _record(root: Path, page: str) -> Path:
    edition = {
        "version": "0.9",
        "date": "2025-01-03",
        "change": "We added the version number.",
        "sha256": versions.fingerprint(root, page),
    }
    data = {"schema": "page-versions.v1", "page": page, "selected": edition, "kept": []}
    return _write(root / versions.INDEX / page / "index.json", json.dumps(data))


def test_missing_record_refuses_only_the_public_page_even_with_hidden_and_index_pages(tmp_path: Path) -> None:
    _write(tmp_path / "site/src/data/bio/entries/hidden/entry.json", '{"published":false}')
    _write(tmp_path / "site/src/data/bio/entries/story/entry.json", '{"published":true}')
    _write(tmp_path / "site/src/data/history/lessons/battle/lesson.json", '{"published":true}')
    _write(tmp_path / "site/src/pages/a1/index.astro", "Welcome")
    _write(tmp_path / "site/src/data/a1/lessons/lesson-01/lesson.ts", "Hello")
    _record(tmp_path, "bio/story")
    _record(tmp_path, "a1/lesson-01")
    errors, count = versions.check(tmp_path)
    assert count == 3
    assert len(errors) == 1
    assert "hist/battle/index.json" in errors[0]
    _record(tmp_path, "hist/battle")
    assert versions.check(tmp_path) == ([], 3)


@pytest.mark.parametrize("file", ["src/data/a1/lessons/lesson-01/lesson.ts", "public/audio/a1/lesson-01/greeting.mp3"])
def test_changed_lesson_or_recording_invalidates_the_edition(tmp_path: Path, file: str) -> None:
    _write(tmp_path / "site/src/data/a1/lessons/lesson-01/lesson.ts", "Hello")
    _write(tmp_path / "site/public/audio/a1/lesson-01/greeting.mp3", "Audio")
    _record(tmp_path, "a1/lesson-01")
    _write(tmp_path / "site" / file, "Changed")
    errors, _ = versions.check(tmp_path)
    assert len(errors) == 1 and "a1/lesson-01" in errors[0]


@pytest.mark.parametrize("note", ["We corrected the phrases on the page.", "We corrected the phrase «Добрий день»."])
def test_draft_refuses_an_edition_note_that_triggers_the_secret_scan(tmp_path: Path, note: str) -> None:
    _write(tmp_path / "site/src/data/a1/lessons/lesson-01/lesson.ts", "Hello")
    page = "a1/lesson-01"
    with pytest.raises(ValueError, match=r"change sentence.*‘phrase’"):
        versions.draft(tmp_path, page, note)
    assert json.loads(versions.draft(tmp_path, page, "We corrected the examples on the page."))["page"] == page


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("page", "bio/other"),
        ("schema", "old"),
        ("approval", True),
        ("kept", [{}]),
        ("selected.version", "1.0"),
        ("selected.date", "2025-02-29"),
        ("selected.change", "One. Two."),
        ("selected.change", "Wrong\u202edirection."),
        ("selected.change", "<script>unsafe</script>."),
        ("selected.proof", True),
    ],
)
def test_foreign_malformed_or_self_certified_records_cannot_publish(tmp_path: Path, field: str, value: object) -> None:
    _write(tmp_path / "site/src/data/bio/entries/story/entry.json", '{"published":true}')
    file = _record(tmp_path, "bio/story")
    data = json.loads(file.read_text())
    target = data["selected"] if field.startswith("selected.") else data
    target[field.split(".")[-1]] = value
    _write(file, json.dumps(data))
    assert versions.check(tmp_path)[0]


def test_rehashing_a_replaced_picture_requires_a_new_change_note_and_date(tmp_path: Path) -> None:
    _write(tmp_path / "site/src/data/bio/entries/story/entry.json", '{"published":true}')
    picture = _write(tmp_path / "site/src/data/bio/entries/story/map@2x.webp", "Original")
    file = _record(tmp_path, "bio/story")
    for args in (
        ["init", "-q"],
        ["add", "site"],
        ["-c", "user.name=ci", "-c", "user.email=ci@example.org", "commit", "-qm", "Original"],
    ):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, timeout=30)
    _write(picture, "Revised")
    assert versions.check(tmp_path)[0]
    _record(tmp_path, "bio/story")
    assert versions.check(tmp_path, "HEAD")[0]
    data = json.loads(file.read_text())
    data["selected"]["change"] = "We corrected the map."
    _write(file, json.dumps(data))
    assert versions.check(tmp_path, "HEAD")[0]
    data["selected"]["date"] = "2025-01-04"
    _write(file, json.dumps(data))
    assert versions.check(tmp_path, "HEAD") == ([], 1)


def _commit(root: Path, message: str, day: str = "2025-01-03") -> str:
    import os

    env = {**os.environ, "GIT_AUTHOR_DATE": f"{day}T23:59:00Z", "GIT_COMMITTER_DATE": f"{day}T23:59:00Z"}
    for args in (
        ["init", "-q"],
        ["add", "."],
        ["-c", "user.name=ci", "-c", "user.email=ci@example.org", "commit", "-qm", message],
    ):
        subprocess.run(["git", *args], cwd=root, env=env, check=True, timeout=30)
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True, timeout=30).strip()


def test_ignored_scratch_does_not_change_digest_but_untracked_picture_does(tmp_path: Path) -> None:
    directory = tmp_path / "site/src/data/bio/entries/story"
    _write(directory / "entry.json", '{"published":true}')
    _write(tmp_path / ".gitignore", "*.tmp\n")
    _record(tmp_path, "bio/story")
    _commit(tmp_path, "Page")
    _write(directory / "draft.tmp", "local")
    assert versions.check(tmp_path) == ([], 1)
    _write(directory / "cover.webp", "new")
    assert versions.check(tmp_path)[0]


def test_note_with_abbreviation_decimal_and_nonbreaking_space_survives_utc_rollover(tmp_path: Path) -> None:
    source = _write(tmp_path / "site/src/data/bio/entries/story/entry.json", '{"published":true}')
    index = _record(tmp_path, "bio/story")
    base = _commit(tmp_path, "Initial")
    _write(source, '{"published":true,"title":"revised"}')
    data = json.loads(_record(tmp_path, "bio/story").read_text())
    data["selected"]["change"] = "Dr. Jones corrected the scale to 1.5\u00a0km."
    _write(index, json.dumps(data))
    _commit(tmp_path, "Correction")
    assert versions.check(tmp_path, base) == ([], 1)


def test_orphan_record_cannot_masquerade_as_a_public_edition(tmp_path: Path) -> None:
    _write(tmp_path / "site/src/data/bio/entries/story/entry.json", '{"published":true}')
    _record(tmp_path, "bio/story")
    _write(tmp_path / versions.INDEX / "bio/removed/index.json", "{}")
    errors, count = versions.check(tmp_path)
    assert count == 1 and len(errors) == 1 and "bio/removed" in errors[0]


@pytest.mark.parametrize(("kind", "route"), [("life", "bio"), ("history", "hist"), ("a1", "a1")])
def test_version_reads_the_published_page_without_becoming_its_own_prerequisite(kind: str, route: str) -> None:
    workflow = json.loads((versions.ROOT / f"plans/workflow/{kind}.json").read_bytes())
    steps = {step["id"]: step for step in workflow["steps"]}
    if kind == "life":
        assert "version" not in steps
        steps = {step["id"]: step for step in versions.teacher.legacy_life_steps()}
    version = steps["version"]
    assert version["needs"] == ["publish"] and version["required_for_publish"] is False
    assert version["proof"] == {"kind": "file", "path": f"site/page-versions/{route}/{{slug}}/index.json"}
    for step in steps.values():
        if step["required_for_publish"]:
            assert "version" not in step["needs"]
            assert "version" in step["redo"]["invalidates"]


def test_waiting_edition_cannot_be_selected_or_pass_as_previously_public(tmp_path: Path) -> None:
    _write(tmp_path / "site/src/data/bio/entries/story/entry.json", '{"published":true}')
    file = _record(tmp_path, "bio/story")
    data = json.loads(file.read_text())
    row = {**data["selected"], "state": "waiting", "sha256": "f" * 64}
    data["kept"].append(row)
    _write(file, json.dumps(data))
    assert versions.check(tmp_path) == ([], 1)
    for invalid in ({"state": "current"}, {"sha256": data["selected"]["sha256"]}, {"approved": True}):
        data["kept"] = [{**row, **invalid}]
        _write(file, json.dumps(data))
        assert versions.check(tmp_path)[0]


def test_numbers_follow_the_last_proved_edition_even_after_rollback() -> None:
    assert versions.next_version([], "rewrite") == "1.0"
    assert versions.next_version(["0.9", "1.0"], "correction") == "1.1"
    assert versions.next_version(["1.1", "1.0"], "rewrite") == "2.0"
    assert versions.next_version(["1.9", "1.10"], "correction") == "1.11"
    with pytest.raises(ValueError):
        versions.next_version(["1.0"], "2.0")


def _public_story(root: Path) -> Path:
    source = _write(root / "site/src/data/bio/entries/story/entry.json", '{"published":true,"title":"First"}')
    _write(root / "site/src/data/bio/entries/story/map.webp", "Map")
    _write(root / "site/src/data/language-checks/bio/story.json", '{"sha256":"old"}')
    _write(root / "plans/workflow/life.json", (versions.ROOT / "plans/workflow/life.json").read_text())
    baseline = versions.teacher.extract_page_content("bio/story", root=root).fingerprint
    _write(versions.teacher.waiting_path(root), json.dumps({"bio/story": baseline}))
    _record(root, "bio/story")
    _commit(root, "First")
    return source


def test_teacher_accepts_only_the_exact_public_archive_after_retiring_its_baseline(tmp_path: Path) -> None:
    page = "bio/story"
    source = _public_story(tmp_path)
    waiting = versions.teacher.waiting_path(tmp_path)
    # Like Franko, the original baseline predates the announcement.
    _write(source, '{"published":true,"title":"First","whats_new":{"en":"News"}}')
    _record(tmp_path, page)
    original = _commit(tmp_path, "Public with announcement")
    digest = versions.fingerprint(tmp_path, page)
    _write(source, '{"published":true,"title":"Rewrite"}')
    _write(waiting, "{}")
    _write(versions.teacher.record_path(page, tmp_path), '{"page":"bio/story"}')
    versions.prepare(tmp_path, page, "draft-rewrite", "Revised the page.")
    rewritten = _commit(tmp_path, "Rewrite retires baseline")
    versions.switch(tmp_path, page, digest)

    def check(ref: str | None = rewritten) -> list[str]:
        return versions.teacher.check_all(root=tmp_path, no_dist=True, base_ref=ref)[0]

    assert not check()
    assert json.loads(waiting.read_bytes()) == {}
    assert check(None)
    assert check(original)  # Only the PR has an archive.
    manifest = tmp_path / versions._manifest(page, digest)
    blob = tmp_path / versions.INDEX / "blobs" / versions._sha(source.read_bytes())
    for file in (manifest, blob, source, source.with_name("map.webp")):
        saved = file.read_bytes()
        file.write_bytes(saved + b" ")  # Same text fingerprint, different bytes.
        assert check(), file
        file.write_bytes(saved)
    restored = _commit(tmp_path, "Restore")
    assert not check(restored)  # The next PR sees it selected, no longer in kept.
    _write(source, '{"published":true,"title":"Unread"}')
    assert check(restored)


@pytest.mark.parametrize("case", ["hidden", "foreign", "waiting", "no baseline", "PR manifest", "PR blob"])
def test_teacher_refuses_untrusted_restoration_even_with_matching_page_bytes(tmp_path: Path, case: str) -> None:
    page = "bio/story"
    source = _public_story(tmp_path)
    digest = versions.fingerprint(tmp_path, page)
    _write(source, '{"published":true,"title":"Rewrite"}')
    _write(versions.teacher.waiting_path(tmp_path), "{}")
    versions.prepare(tmp_path, page, "draft", "Revised the page.")
    _commit(tmp_path, "Rewrite")
    versions.switch(tmp_path, page, digest)
    good = _commit(tmp_path, "Restore")
    assert versions.teacher.check_all(root=tmp_path, no_dist=True, base_ref="HEAD^") == ([], 1)
    subprocess.run(["git", "checkout", "-q", "HEAD^"], cwd=tmp_path, check=True, timeout=30)
    manifest = tmp_path / versions._manifest(page, digest)
    if case == "hidden":
        _write(source, '{"published":false}')
    elif case == "waiting":
        index = tmp_path / versions.INDEX / page / "index.json"
        data = json.loads(index.read_bytes())
        data["kept"][0]["state"] = "waiting"
        _write(index, json.dumps(data))
    elif case == "PR manifest":
        manifest.unlink()
    elif case == "PR blob":
        (tmp_path / versions.INDEX / "blobs" / versions._sha(b"Map")).unlink()
    else:
        data = json.loads(manifest.read_bytes())
        data.update({"page": "bio/other"} if case == "foreign" else {"baseline": None})
        _write(manifest, json.dumps(data))
    base = _commit(tmp_path, "Untrusted history")
    subprocess.run(["git", "checkout", "-q", good], cwd=tmp_path, check=True, timeout=30)
    if case in ("foreign", "no baseline"):
        _write(manifest, json.dumps(data))
    assert versions.teacher.check_all(root=tmp_path, no_dist=True, base_ref=base)[0]


def test_switch_restores_exact_sources_and_receipts_both_ways_without_reusing_a_changed_proof(tmp_path: Path) -> None:
    source = _public_story(tmp_path)
    page = "bio/story"
    receipt = tmp_path / "site/src/data/language-checks/bio/story.json"
    old = versions.fingerprint(tmp_path, page)
    _write(source, '{ "published": true, "title": "First" }')
    _write(receipt, '{"sha256":"new"}')
    new = versions.fingerprint(tmp_path, page)
    versions.prepare(tmp_path, page, "draft", "Revised the page.")
    assert versions.check(tmp_path, "HEAD") == ([], 1)
    _commit(tmp_path, "Second")
    for digest, expected in [(old, "old"), (new, "new")]:
        versions.switch(tmp_path, page, digest)
        assert versions.fingerprint(tmp_path, page) == digest
        assert json.loads(receipt.read_bytes())["sha256"] == expected
        assert versions.check(tmp_path, "HEAD") == ([], 1)
        _write(receipt, "{}")
        assert versions.check(tmp_path, "HEAD")[0]
        _write(receipt, json.dumps({"sha256": expected}, separators=(",", ":")))
        _commit(tmp_path, "Switch")
    assert len(list((tmp_path / versions.INDEX / "blobs").glob("*"))) == 5


def test_damaged_archive_and_dropped_history_block_publication_before_any_switch_write(tmp_path: Path) -> None:
    source = _public_story(tmp_path)
    old = versions.fingerprint(tmp_path, "bio/story")
    _write(source, '{"published":true,"title":"Second"}')
    versions.prepare(tmp_path, "bio/story", "draft", "Revised the page.")
    _commit(tmp_path, "Second")
    index = tmp_path / versions.INDEX / "bio/story/index.json"
    saved = index.read_bytes()
    _write(index, json.dumps({**json.loads(saved), "kept": []}))
    assert versions.check(tmp_path, "HEAD")[0]
    index.write_bytes(saved)
    blob = next((tmp_path / versions.INDEX / "blobs").iterdir())
    _write(blob, "tampered")
    assert versions.check(tmp_path, "HEAD")[0]
    with pytest.raises(ValueError):
        versions.switch(tmp_path, "bio/story", old)
    assert "Second" in source.read_text() and index.read_bytes() == saved


def test_unproved_publication_cannot_be_requested_by_editing_the_number_or_a_receipt(tmp_path: Path) -> None:
    _public_story(tmp_path)
    _write(tmp_path / "plans/teacher-reads/bio/story.json", '{"page":"bio/story","verdicts":{"final_read":"invented"}}')
    index = tmp_path / versions.INDEX / "bio/story/index.json"
    data = json.loads(index.read_bytes())
    data["selected"]["version"] = "1.0"
    _write(index, json.dumps(data))
    assert versions.check(tmp_path, "HEAD")[0]


def test_changed_shared_layout_and_replaced_archive_proof_cannot_be_switched(tmp_path: Path) -> None:
    source = _public_story(tmp_path)
    page = "bio/story"
    old = versions.fingerprint(tmp_path, page)
    _write(source, '{"published":true,"title":"Second"}')
    versions.prepare(tmp_path, page, "draft", "Revised the page.")
    _commit(tmp_path, "Second")
    manifest = tmp_path / versions._manifest(page, old)
    data = json.loads(manifest.read_bytes())
    data["baseline"] = "0" * 64
    _write(manifest, json.dumps(data))
    assert versions.check(tmp_path, "HEAD")[0]
    _write(tmp_path / "site/src/trail-post/shell/StoryReader.astro", "changed layout")
    _commit(tmp_path, "Layout")
    with pytest.raises(ValueError, match="shared"):
        versions.switch(tmp_path, page, old)
    assert "Second" in source.read_text()


def test_original_lesson_is_preserved_but_withdrawn_audio_cannot_return() -> None:
    page = "a1/lesson-01"
    index = versions._index(versions.ROOT, page)
    original = next(row for row in index["kept"] if row["state"] == "waiting")
    meta, files = versions._load(versions.ROOT, page, original["sha256"])
    assert len(files) == 76
    assert set(versions.teacher.BAD_RECORDING_HASHES) <= set(meta["files"].values())
    with pytest.raises(ValueError, match="withdrawn"):
        versions._restorable(meta)


def _published(workflow: dict, head: str = "b" * 40) -> tuple[dict, set[str]]:
    """The publisher records readings, verdicts and approvals. The site itself holds the files of the other steps."""
    required = {s["id"]: s["proof"]["kind"] for s in workflow["steps"] if s["required_for_publish"]}
    filed = {sid for sid, kind in required.items() if kind in versions.SITE_PROOFS}
    steps = {sid: "proved" for sid in required if sid not in filed}
    if workflow.get("kind") == "life":
        steps["final_read"] = "proved"  # The publisher takes this from the review on the pushed head.
    return {"head": head, "steps": steps, "verdict": "proved"}, filed


@pytest.mark.parametrize("published", ["original", "2026-12-25T23:00:00-01:00", "2026-12-27T00:00:00Z", None, "invalid"])
def test_orsha_needs_a_reread_only_from_the_workflow_cutoff(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, published: str | None
) -> None:
    """Only the original announcement predates the requirement, even though the teacher record does not."""
    from lu_machinery.api import page_history

    page = "hist/orsha-1514"
    for path in (
        versions.story_source_path(page),
        versions.teacher.record_path(page),
        versions.teacher.workflow_path_for_page(page),
    ):
        _write(tmp_path / path.relative_to(versions.ROOT), path.read_text())
    if published != "original":
        source = versions.story_source_path(page, tmp_path)
        story = json.loads(source.read_bytes())
        story["whats_new"]["published"] = published
        _write(source, json.dumps(story))
    index = _record(tmp_path, page)
    # Original publisher steps at 59080fc4581c, bound to the fixture commit.
    result = {
        "head": _commit(tmp_path, "Orsha"),
        "steps": dict.fromkeys(
            (
                "teacher_read", "teacher_repairs", "final_read", "source_check", "sources", "scenes", "draft",
                "fact_check", "edit", "additions", "render", "hidden_page", "language_check", "publish",
                "ukrainian_review", "version",
            ),
            "proved",
        ),
        "verdict": "proved",
    }
    monkeypatch.setattr(page_history, "read", lambda *_: {"publication": result})
    monkeypatch.setattr(versions.teacher, "check_all", lambda **_: ([], 1))
    if published != "original":
        with pytest.raises(ValueError, match="no proof for teacher_reread"):
            versions.prepare(tmp_path, page, "correction", "First release.")
        return
    versions.prepare(tmp_path, page, "correction", "First release.")
    selected = json.loads(index.read_bytes())["selected"]
    assert selected["version"] == "1.0"
    assert selected["proof"]["head"] == result["head"]


# The publisher's stored result for the first lesson, as it was on 27 December 2026.
LESSON_1: dict = {
    "head": "93c5505f06a88a1115bff6eaaed298303765d35a",
    "steps": dict.fromkeys(
        (
            "teacher_read",
            "teacher_reread",
            "teacher_repairs",
            "ukrainian_check",
            "final_read",
            "sound",
            "owner_read",
            "ukrainian_review",
        ),
        "proved",
    ),
    "verdict": "proved",
}


def _lesson_1() -> tuple[dict, dict]:
    page = "a1/lesson-01"
    workflow = json.loads(versions.teacher.workflow_path_for_page(page, versions.ROOT).read_bytes())
    return workflow, json.loads(versions.teacher.record_path(page, versions.ROOT).read_bytes())


def test_the_real_result_of_lesson_1_and_the_files_of_the_site_prove_every_step_together() -> None:
    """A promotion that expects file steps from the publisher can never succeed."""
    page = "a1/lesson-01"
    workflow, rec = _lesson_1()
    site = versions.site_steps(versions.ROOT, page, workflow, rec)
    proof = versions.publication_proof(LESSON_1, workflow, page, rec, {"page": page}, site)
    assert proof["head"] == LESSON_1["head"]


@pytest.mark.parametrize("step", ["teacher_read", "ukrainian_check", "sound", "owner_read"])
def test_the_site_cannot_vouch_for_a_step_that_only_the_publisher_proves(step: str) -> None:
    """A time typed into the page record must not replace a reading, verdict, sound run or approval."""
    page = "a1/lesson-01"
    workflow, rec = _lesson_1()
    if step == "owner_read":
        # A workflow that still requires owner approval needs the publisher's evidence.
        next(s for s in workflow["steps"] if s["id"] == step)["required_for_publish"] = True
    rec["step_timestamps"][step] = "2026-12-26T22:45:57Z"
    result = {**LESSON_1, "steps": {k: v for k, v in LESSON_1["steps"].items() if k != step}}
    site = versions.site_steps(versions.ROOT, page, workflow, rec)
    for claimed in (site, site | {step}):
        with pytest.raises(ValueError, match=f"no proof for {step}$"):
            versions.publication_proof(result, workflow, page, rec, {"page": page}, claimed)


@pytest.mark.parametrize("step", ["sources", "auto_checks", "publish"])
def test_a_file_step_of_lesson_1_without_a_recorded_time_still_refuses(step: str) -> None:
    """A file alone does not show that the step was done."""
    page = "a1/lesson-01"
    workflow, rec = _lesson_1()
    del rec["step_timestamps"][step]
    site = versions.site_steps(versions.ROOT, page, workflow, rec)
    with pytest.raises(ValueError, match=f"no proof for {step}$"):
        versions.publication_proof(LESSON_1, workflow, page, rec, {"page": page}, site)


def test_publication_requires_exact_publisher_result_and_every_required_step(tmp_path: Path) -> None:
    page = "bio/story"
    _public_story(tmp_path)
    workflow = json.loads((tmp_path / "plans/workflow/life.json").read_bytes())
    result, site = _published(workflow)
    proof = versions.publication_proof(result, workflow, page, {}, {"page": page}, site)
    assert proof["head"] == result["head"]
    mutation: dict
    for mutation in (
        {"steps": {}},
        {"head": "b"},
        {"verdict": "unknown"},
        {"unknown": True},
        {"steps": {**result["steps"], "teacher_read": "missing"}},
    ):
        with pytest.raises(ValueError):
            versions.publication_proof({**result, **mutation}, workflow, page, {}, {"page": page}, site)
    refused = {**result, "steps": {**result["steps"], "teacher_read": "missing"}, "verdict": "missing"}
    with pytest.raises(ValueError, match=r"has not proved teacher_read$"):
        versions.publication_proof(refused, workflow, page, {}, {"page": page}, site)
    assert "source_check" in result["steps"]
    for step in result["steps"]:
        rest = {k: v for k, v in result["steps"].items() if k != step}
        with pytest.raises(ValueError):
            versions.publication_proof({**result, "steps": rest}, workflow, page, {}, {"page": page}, site | {step})


def test_ci_requires_result_binding_and_rejects_later_receipt_edits(tmp_path: Path) -> None:
    page = "bio/story"
    _public_story(tmp_path)
    index = tmp_path / versions.INDEX / page / "index.json"
    rec = _write(
        tmp_path / "plans/teacher-reads/bio/story.json",
        json.dumps(
            {
                "page": page,
                "verdicts": {"final_read": FINAL_LINK},
                "fingerprint": versions.teacher.extract_page_content(page, root=tmp_path).fingerprint,
            }
        ),
    )
    _write(versions.teacher.waiting_path(tmp_path), "{}")
    row = json.loads(index.read_bytes())
    row["selected"]["version"] = "1.0"
    _write(index, json.dumps(row))
    assert versions.check(tmp_path, "HEAD")[0]
    bundle, _ = versions._snapshot(tmp_path, page)
    row["selected"]["proof"] = {
        "head": "b" * 40,
        "sha256": "a" * 64,
        "inputs_sha256": versions._canonical_sha({**bundle, "shared": {}}),
    }
    _write(index, json.dumps(row))
    assert versions.check(tmp_path, "HEAD") == ([], 1)
    _write(rec, rec.read_text() + "\n")
    assert versions.check(tmp_path, "HEAD")[0]


def test_later_live_check_cannot_invalidate_earlier_publication_result(tmp_path: Path) -> None:
    _public_story(tmp_path)
    page = "bio/story"
    workflow = json.loads((tmp_path / "plans/workflow/life.json").read_bytes())
    result, site = _published(workflow)
    before, _ = versions._snapshot(tmp_path, page)
    _write(versions.teacher.live_check_path(page, tmp_path), '{"page":"bio/story"}')
    after, _ = versions._snapshot(tmp_path, page)
    assert versions.publication_proof(result, workflow, page, {}, before, site) == versions.publication_proof(
        result, workflow, page, {}, after, site
    )


def test_existing_release_keeps_its_required_owner_receipt_when_the_workflow_changes(tmp_path: Path) -> None:
    """Dropping the receipt from the snapshot invalidates the first published edition."""
    from tests.review.test_teacher_read import _real_a1_lesson, _settle_lesson

    page = "a1/lesson-01"
    _real_a1_lesson(tmp_path, legacy_owner_gate=True)
    _settle_lesson(tmp_path, 1, 11, owner_approved=True)
    index = _record(tmp_path, page)
    _commit(tmp_path, "Read before publication")
    version = json.loads(index.read_bytes())
    version["selected"].update(version="1.0", proof=_publisher(tmp_path, page))
    _write(index, json.dumps(version))
    _commit(tmp_path, "Release under the old workflow")
    versions.teacher.workflow_path_for_page(page, tmp_path).write_bytes(versions.teacher.workflow_path_for_page(page).read_bytes())
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    owner = versions.teacher.owner_read_path(page, tmp_path)
    owner.write_text(owner.read_text() + "\n")
    errors, _ = versions.check(tmp_path, "HEAD", publication=True)
    assert any("changed release inputs" in error for error in errors)


def test_later_optional_owner_read_cannot_invalidate_a_released_edition(tmp_path: Path) -> None:
    """A new post-publication receipt must not change the inputs of a promoted release."""
    from tests.review.test_teacher_read import VALID_OWNER_COMMENT_URL, _real_a1_lesson, _settle_lesson

    page = "a1/lesson-02"
    dist = _real_a1_lesson(tmp_path, 2)
    _settle_lesson(tmp_path, 2, 11)
    _record(tmp_path, page)
    _commit(tmp_path, "Release the lesson")
    proof = _publisher(tmp_path, page)
    index = tmp_path / versions.INDEX / page / "index.json"
    version = json.loads(index.read_bytes())
    version["selected"].update(version="1.0", proof=proof)
    _write(index, json.dumps(version))
    _commit(tmp_path, "Record version 1.0")
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)

    _, faults = versions.teacher.record_owner_read(
        page, approved_by="owner", recorded_at="2026-12-25T18:00:00Z",
        source=VALID_OWNER_COMMENT_URL, root=tmp_path, dist=dist,
    )
    assert not faults, faults
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)


def _catalog(root: Path) -> None:
    """Story is second. Its next link and passage skip the unpublished third entry."""
    bio = root / "site/src/data/bio"
    people = []
    for i, name in enumerate(("Before", "Story", "Hidden", "After", "Last"), 1):
        people.append({"n": i, "name": name})
        folder = bio / "entries" / name.lower()
        entry = {"published": i != 3, "person": i, "title": name, "opening": {"file": "portrait"}}
        _write(folder / "entry.json", json.dumps(entry))
        _write(folder / "portrait.webp", "Portrait")
    _write(bio / "people.json", json.dumps(people))
    dates = [
        {"n": i, "years": "1600", "stage": "princes", "source": "https://example.org/", "checked": True}
        for i in range(1, 6)
    ]
    _write(bio / "timeline.json", json.dumps({"dates": dates}))
    _write(
        bio / "series.json",
        '{"order":[1,2,3,4,5],"passages":[{"from":2,"to":4,"body":["Link"]},{"from":1,"to":2,"body":["Incoming"]}]}',
    )
    _write(root / "site/src/trail-post/shell/StoryReader.astro", "Reader")


def _proved_story(root: Path, monkeypatch: pytest.MonkeyPatch, *, legacy: bool = False) -> tuple[Path, list[str | None]]:
    """A public story with a file and a time for each file step, and the publisher's real kind of result."""
    from lu_machinery.api import page_history

    page = "bio/story"
    _public_story(root)
    _catalog(root)
    _record(root, page)
    _write(versions.teacher.waiting_path(root), "{}")
    source = versions.teacher.workflow_path_for_page(page, root)
    workflow = json.loads(source.read_bytes())
    if not legacy:
        _write(root / "plans/bio-drafts/story-sources/sources.md", "<!-- life: 2 -->\nA letter.")
    workflow = versions.teacher._life_workflow(page, root, workflow)
    _, filed = _published(workflow)
    for step in workflow["steps"]:
        if step["id"] in filed:
            file = root / step["proof"]["path"].replace("{slug}", "story")
            if not file.exists():
                _write(file, step["id"])
    rec = {"page": page, "step_timestamps": dict.fromkeys(filed, "2026-12-26T12:00:00Z")}
    _write(versions.teacher.record_path(page, root), json.dumps(rec))
    result, _ = _published(workflow, _commit(root, "Proved"))
    bases: list[str | None] = []

    def check_all(*, base_ref: str | None, **_: object) -> tuple[list[str], int]:
        bases.append(base_ref)
        return ([] if base_ref == "origin/main" else ["fault without a trusted base"]), 1

    monkeypatch.setattr(versions.teacher, "validate_record_data", lambda *_, **kwargs: [])
    monkeypatch.setattr(versions.teacher, "check_all", check_all)
    monkeypatch.setattr(page_history, "read", lambda *_: {"publication": result})
    return source, bases


def test_release_keeps_proof_when_another_lifes_timeline_source_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _proved_story(tmp_path, monkeypatch)
    timeline = tmp_path / "site/src/data/bio/timeline.json"
    data = json.loads(timeline.read_bytes())
    data["dates"][0]["source"] = "https://example.org/new"
    _write(timeline, json.dumps(data))
    versions.prepare(tmp_path, "bio/story", "correction", "First reading.")
    assert versions._index(tmp_path, "bio/story")["selected"]["version"] == "1.0"
    saved, _ = versions._snapshot(tmp_path, "bio/story", "HEAD")
    current, _ = versions._snapshot(tmp_path, "bio/story")
    assert saved["shared"] != current["shared"]


@pytest.mark.parametrize(
    ("file", "before", "after"),
    [
        ("people.json", "Before", "New name"),
        ("series.json", "1,2,3,4,5", "1,3,2,4,5"),
        ("series.json", "Incoming", "Unshown"),
    ],
)
def test_release_ignores_unshown_catalog_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, file: str, before: str, after: str
) -> None:
    _proved_story(tmp_path, monkeypatch)
    path = tmp_path / "site/src/data/bio" / file
    assert before in path.read_text()
    _write(path, path.read_text().replace(before, after))
    assert versions._release(tmp_path, "bio/story")


@pytest.mark.parametrize(
    ("file", "before", "after"),
    [
        ("timeline.json", '"n": 2, "years": "1600"', '"n": 2, "years": "1601"'),
        ("people.json", "Story", "Other"),
        ("timeline.json", '"n": 2', '"n": 6'),
        ("timeline.json", '"n": 1', '"n": 2'),
        ("timeline.json", '"dates"', 'broken'),
        ("people.json", '"n": 2', '"n": 6'),
        ("series.json", "1,2,3,4,5", "5,2,3,4,1"),
        ("series.json", "1,2,3,4,5", "1,2,3,5,4"),
        ("series.json", "1,2,3,4,5", "5,1,2,3,4"),
        ("series.json", "1,2,3,4,5", "1,2,2,3,4,5"),
        ("series.json", "Link", "New passage"),
        ("series.json", '"from":1,"to":2', '"from":2,"to":4'),
        ("entries/before/entry.json", "Before", "New title"),
        ("entries/after/entry.json", "After", "New title"),
        ("entries/after/portrait.webp", "Portrait", "New portrait"),
        ("entries/hidden/entry.json", "false", "true"),
        ("../../trail-post/shell/StoryReader.astro", "Reader", "Revised"),
    ],
)
def test_release_refuses_changed_or_ambiguous_life_inputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, file: str, before: str, after: str
) -> None:
    _proved_story(tmp_path, monkeypatch)
    path = tmp_path / "site/src/data/bio" / file
    assert before in path.read_text()
    _write(path, path.read_text().replace(before, after))
    with pytest.raises(ValueError):
        versions._release(tmp_path, "bio/story")


def test_release_checks_the_site_against_main_as_ci_does(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a base the teacher check reports faults that main does not have."""
    _, bases = _proved_story(tmp_path, monkeypatch)
    assert versions._release(tmp_path, "bio/story")["head"] == versions._git(tmp_path, "rev-parse", "HEAD").decode().strip()
    assert bases == ["origin/main"]


@pytest.mark.parametrize("step", ["sources", "draft", "rework", "language_check", "repair", "publish"])
def test_release_refuses_an_empty_file_or_missing_time_of_a_file_step(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, step: str
) -> None:
    """One step of each kind that a life proves with a file: file, language_check and json_field."""
    source, _ = _proved_story(tmp_path, monkeypatch, legacy=step in {"sources", "publish"})
    workflow = versions.teacher._life_workflow("bio/story", tmp_path, json.loads(source.read_bytes()))
    path = next(s["proof"]["path"] for s in workflow["steps"] if s["id"] == step).replace("{slug}", "story")
    file, saved = tmp_path / path, (tmp_path / path).read_bytes()
    file.write_bytes(b"\n")
    with pytest.raises(ValueError, match=rf"no proof for .*\b{step}\b"):
        versions._release(tmp_path, "bio/story")
    file.write_bytes(saved)
    record = versions.teacher.record_path("bio/story", tmp_path)
    rec = json.loads(record.read_bytes())
    del rec["step_timestamps"][step]
    _write(record, json.dumps(rec))
    with pytest.raises(ValueError, match=f"no proof for {step}$"):
        versions._release(tmp_path, "bio/story")


def test_optional_step_keeps_a_proof_but_a_changed_requirement_voids_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Adding the version step to the workflow must not void a reading. A new demand must."""
    source, _ = _proved_story(tmp_path, monkeypatch)
    proved = json.loads(source.read_bytes())
    optional = json.loads(source.read_bytes())
    optional["steps"].append({**proved["steps"][-1], "id": "later", "needs": ["teacher_read"], "required_for_publish": False})
    for step in optional["steps"][:-1]:
        if step["required_for_publish"]:
            step["redo"]["invalidates"].append("later")
    # The teacher check demands this entry for a changed optional step and accepts an omitted empty list.
    optional["removed_steps"] = [{"id": "live_check", "owner_decision": "https://github.com/unit/public/issues/1"}]
    assert optional["steps"][0].pop("needs") == []
    _write(source, json.dumps(optional))
    assert versions._release(tmp_path, "bio/story")
    proved["steps"][0]["proof"]["path"] = "plans/bio-drafts/{slug}/changes.md"
    _write(source, json.dumps(proved))
    with pytest.raises(ValueError, match="different page or proof set"):
        versions._release(tmp_path, "bio/story")
    proved["steps"][1]["needs"] = [{"id": "sources"}]
    _write(source, json.dumps(proved))
    with pytest.raises(ValueError, match="'needs' must be a list of step ids"):
        versions._release(tmp_path, "bio/story")


def _publisher(root: Path, page: str) -> dict[str, str]:
    """Supply an isolated publisher at the committed main tip for the transition tests."""
    workflow = json.loads(versions.teacher.workflow_path_for_page(page, root).read_bytes())
    head = versions._git(root, "rev-parse", "HEAD").decode().strip()
    result, site = _published(workflow, head)
    bundle, _ = versions._snapshot(root, page, head)
    return versions.publication_proof(result, workflow, page, {}, bundle, site)


def _story_with_head_review(root: Path, page: str, receipt: dict) -> Path:
    _write(versions.story_source_path(page, root), '{"published":true}')
    _write(versions.teacher.workflow_path_for_page(page, root), versions.teacher.workflow_path_for_page(page).read_text())
    _write(versions.teacher.waiting_path(root), "{}")
    _write(versions.teacher.record_path(page, root), json.dumps(receipt))
    index = _record(root, page)
    _commit(root, "Reviewed edition")
    record = versions._index(root, page)
    record["selected"].update(version="1.0", proof=_publisher(root, page))
    return _write(index, json.dumps(record))


@pytest.mark.parametrize("page", ["bio/story", "hist/battle"])
def test_head_review_needs_a_complete_proof_bound_to_the_current_page(tmp_path: Path, page: str) -> None:
    index = _story_with_head_review(tmp_path, page, {"page": page})
    record = versions._index(tmp_path, page)
    proof = record["selected"].pop("proof")
    for base in ("HEAD", None):
        assert versions.check(tmp_path, base, publication=True) == ([], 1)
    _write(index, json.dumps(record))
    assert versions.check(tmp_path)[0]
    for field in proof:
        record["selected"]["proof"] = {k: v for k, v in proof.items() if k != field}
        _write(index, json.dumps(record))
        assert versions.check(tmp_path)[0]
    record["selected"]["proof"] = proof
    _write(index, json.dumps(record))
    receipt = versions.teacher.record_path(page, tmp_path)
    _write(receipt, receipt.read_text() + "\n")
    for base in ("HEAD", None):
        assert versions.check(tmp_path, base, publication=True)[0]


@pytest.mark.parametrize(
    "claim",
    [
        {"step_timestamps": {"final_read": "2026-12-26T12:00:00Z"}},
        {"verdicts": {"final_read": ""}},
        {"verdicts": {"final_read": "broken"}},
        {"verdicts": None},
        {"step_timestamps": None},
        {"page": "bio/other"},
    ],
)
def test_bound_proof_cannot_rescue_a_partial_or_damaged_final_read(tmp_path: Path, claim: dict) -> None:
    _story_with_head_review(tmp_path, "bio/story", {"page": "bio/story", **claim})
    assert versions.check(tmp_path, "HEAD", publication=True)[0]


def test_a1_still_needs_a_final_verdict_even_with_bound_proof(tmp_path: Path) -> None:
    page = "a1/lesson-98"
    _first_lesson(tmp_path)
    _write(versions.teacher.record_path(page, tmp_path), json.dumps({"page": page}))
    _commit(tmp_path, "No final verdict")
    record = versions._index(tmp_path, page)
    record["selected"].update(version="1.0", proof=_publisher(tmp_path, page))
    _write(tmp_path / versions.INDEX / page / "index.json", json.dumps(record))
    assert versions.check(tmp_path, "HEAD", publication=True)[0]


def _released_story(root: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    source = _public_story(root)
    _promote_story(root, monkeypatch)
    return source


def _promote_story(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    page = "bio/story"
    _write(versions.teacher.waiting_path(root), "{}")
    verdict = {"final_read": FINAL_LINK}
    _write(versions.teacher.record_path(page, root), json.dumps({"page": page, "verdicts": verdict}))
    _commit(root, "Read first edition")
    monkeypatch.setattr(versions, "_release", _publisher)
    versions.prepare(root, page, "correction", "First reading.")
    assert versions.check(root, "HEAD") == ([], 1)
    _commit(root, "First release")


def test_main_can_receive_changed_text_before_the_proof_for_a_correction_and_rewrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _released_story(tmp_path, monkeypatch)
    page = "bio/story"
    for prior, kind, expected in [("1.0", "correction", "1.1"), ("1.1", "rewrite", "2.0")]:
        with pytest.raises(ValueError):
            versions.prepare(tmp_path, page, "draft", "Same bytes.")
        _write(source, json.dumps({"published": True, "title": kind}))
        versions.prepare(tmp_path, page, "draft" if kind == "correction" else "draft-rewrite", "New text.")
        assert versions.check(tmp_path, "HEAD") == ([], 1)
        record = versions._index(tmp_path, page)
        assert record["selected"]["version"] == f"draft of {expected}"
        assert versions.check(tmp_path, "HEAD", publication=True)[0]
        assert record["kept"][-1]["version"] == prior
        head = _commit(tmp_path, "Publish the changed page")
        versions.prepare(tmp_path, page, kind, "Read the revision.")
        row = versions._index(tmp_path, page)["selected"]
        assert row["version"] == expected and row["proof"]["head"] == head
        assert versions.check(tmp_path, "HEAD") == ([], 1)
        assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
        _commit(tmp_path, "Record the release")


def test_catalog_growth_preserves_release(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _released_story(tmp_path, monkeypatch)
    _write(tmp_path / "site/src/data/bio/people.json", '[{"name":"Someone else"}]')
    assert versions.check(tmp_path, "HEAD") == ([], 1)


def test_another_catalog_entry_landing_during_review_preserves_the_base_edition(tmp_path: Path) -> None:
    source = _public_story(tmp_path)
    _write(source, '{"published":true,"title":"Changed"}')
    versions.prepare(tmp_path, "bio/story", "draft", "Updated title.")
    catalog = _write(tmp_path / "site/src/data/bio/people.json", "[]")
    versions._git(tmp_path, "add", str(catalog))
    base = versions._git(tmp_path, "write-tree").decode().strip()
    assert versions.check(tmp_path, base) == ([], 1)


def test_post_switch_live_check_survives_the_return_trip_without_replacing_saved_proof(tmp_path: Path) -> None:
    source = _public_story(tmp_path)
    page = "bio/story"
    old = versions.fingerprint(tmp_path, page)
    _write(source, '{"published":true,"title":"Other"}')
    new = versions.fingerprint(tmp_path, page)
    versions.prepare(tmp_path, page, "draft", "Updated title.")
    _commit(tmp_path, "Second")
    frozen = tmp_path / versions._manifest(page, old)
    original = frozen.read_bytes()
    versions.switch(tmp_path, page, old)
    _commit(tmp_path, "Restore")
    live, faults = versions.teacher.record_live_check(
        page, url="https://learn-ukrainian.github.io/bio/story/", checked_at="2026-12-25T12:30:00Z", root=tmp_path
    )
    assert not faults
    confirmation = live.read_bytes()
    _commit(tmp_path, "Record the live check")
    versions.switch(tmp_path, page, new)
    assert versions.check(tmp_path, "HEAD") == ([], 1)
    assert not live.exists() and frozen.read_bytes() == original
    _commit(tmp_path, "Return")
    versions.switch(tmp_path, page, old)
    assert live.read_bytes() == confirmation
    assert versions.check(tmp_path, "HEAD") == ([], 1)


def test_alternate_history_sources_are_bound_and_restored(tmp_path: Path) -> None:
    page = "hist/battle"
    source = _write(tmp_path / "site/src/data/history/lessons/battle/lesson.json", '{"published":true}')
    _write(tmp_path / "plans/workflow/history.json", (versions.ROOT / "plans/workflow/history.json").read_text())
    _write(versions.teacher.waiting_path(tmp_path), json.dumps({page: "a" * 64}))
    sources = _write(tmp_path / "plans/history-drafts/battle/sources.md", "Original evidence")
    _record(tmp_path, page)
    _commit(tmp_path, "History")
    original, _ = versions._snapshot(tmp_path, page)
    _write(sources, "Changed evidence")
    edited, _ = versions._snapshot(tmp_path, page)
    assert versions._binding(original) != versions._binding(edited)
    _write(source, '{"published":true,"title":"Other"}')
    versions.prepare(tmp_path, page, "draft", "Updated title.")
    _commit(tmp_path, "Update")
    versions.switch(tmp_path, page, original["sha256"])
    assert sources.read_text() == "Original evidence"


def test_withdrawn_draft_unblocks_deployment_without_becoming_a_former_edition(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = "bio/story"
    source = _released_story(tmp_path, monkeypatch)
    original = versions._index(tmp_path, page)
    _write(source, '{"published":true,"title":"Rejected"}')
    versions.prepare(tmp_path, page, "draft", "Changed the title.")
    _commit(tmp_path, "Pending correction")
    assert versions.check(tmp_path, "HEAD", publication=True)[0]
    versions.switch(tmp_path, page, original["selected"]["sha256"])
    assert versions._index(tmp_path, page) == original
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)


def test_rollback_to_pre_release_does_not_allow_a_new_unproved_public_revision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = "bio/story"
    source = _public_story(tmp_path)
    old = versions.fingerprint(tmp_path, page)
    _write(source, '{"published":true,"title":"New"}')
    versions.prepare(tmp_path, page, "draft", "Added a title.")
    _commit(tmp_path, "Second edition")
    _promote_story(tmp_path, monkeypatch)
    versions.switch(tmp_path, page, old)
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    _commit(tmp_path, "Back to original")
    _write(source, '{"published":true,"title":"Unproved"}')
    versions.prepare(tmp_path, page, "draft", "Added another title.")
    record = versions._index(tmp_path, page)
    assert record["selected"]["version"] == "draft of 1.1"
    record["selected"]["version"] = "0.9"
    _write(tmp_path / versions.INDEX / page / "index.json", json.dumps(record))
    assert versions.check(tmp_path, "HEAD")[0]
    assert versions.check(tmp_path, "HEAD", publication=True)[0]


def _first_lesson(root: Path, *, public: bool = True) -> Path:
    page = "a1/lesson-98"
    if public:
        _write(root / versions._live(page), json.dumps({"page": page}))
    source = _write(root / "site/src/data/a1/lessons/lesson-98/lesson.ts", "First")
    _write(root / "site/public/audio/a1/lesson-98/hello.mp3", "Audio")
    for name in ("plans/workflow/a1.json", "plans/a1-course/lessons.tsv"):
        _write(root / name, (versions.ROOT / name).read_text())
    _write(versions.teacher.waiting_path(root), "{}")
    verdict = {"final_read": "https://github.com/unit/public/pull/42#issuecomment-1"}
    _write(versions.teacher.record_path(page, root), json.dumps({"page": page, "verdicts": verdict}))
    _record(root, page)
    _commit(root, "First edition")
    return source


def _numbers(root: Path) -> tuple[str, str, list[str]]:
    record = versions._index(root, "a1/lesson-98")
    shown = versions.public_edition("a1/lesson-98", record)["version"]
    return shown, record["selected"]["version"], [row["version"] for row in record["kept"]]


@pytest.mark.parametrize(
    ("draft", "kind", "expected"), [("draft", "correction", "1.1"), ("draft-rewrite", "rewrite", "2.0")]
)
def test_first_public_lesson_counts_as_1_0_in_its_next_edition_and_after_a_rollback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, draft: str, kind: str, expected: str
) -> None:
    """A second 1.0, or a return to 0.9, tells readers something else than the footer told them before."""
    page = "a1/lesson-98"
    source = _first_lesson(tmp_path)
    first = versions._index(tmp_path, page)
    monkeypatch.setattr(versions, "_release", _publisher)
    assert _numbers(tmp_path) == ("1.0", "0.9", [])
    _write(source, "Second")
    versions.prepare(tmp_path, page, draft, "We corrected the lesson.")
    assert _numbers(tmp_path) == (f"draft of {expected}", f"draft of {expected}", ["1.0"])
    assert versions.check(tmp_path, "HEAD") == ([], 1)
    assert versions.check(tmp_path, "HEAD", publication=True)[0]
    _commit(tmp_path, "Draft")

    versions.switch(tmp_path, page, first["selected"]["sha256"])
    assert versions._index(tmp_path, page) == first
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    versions._git(tmp_path, "checkout", "-q", "--", ".")

    versions.prepare(tmp_path, page, kind, "We checked the correction.")
    assert _numbers(tmp_path) == (expected, expected, ["1.0"])
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    second = versions.fingerprint(tmp_path, page)
    _commit(tmp_path, "Release")

    versions.switch(tmp_path, page, first["selected"]["sha256"])
    assert source.read_text() == "First"
    assert _numbers(tmp_path) == ("1.0", "0.9", [expected])
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    _commit(tmp_path, "Rollback")
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    versions.switch(tmp_path, page, second)
    assert _numbers(tmp_path) == (expected, expected, ["1.0"])
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    versions._git(tmp_path, "checkout", "-q", "--", ".")
    versions._git(tmp_path, "clean", "-fdq")
    _write(source, "Third")
    versions.prepare(tmp_path, page, "draft", "We corrected the lesson again.")
    assert _numbers(tmp_path)[0] == f"draft of {versions.next_version([expected], 'correction')}"
    assert versions.check(tmp_path, "HEAD") == ([], 1)


@pytest.mark.parametrize("fault", ["former 0.9", "second 0.9", "both 0.9", "typed 1.0", "typed 1.1"])
def test_a_lesson_number_that_nobody_proved_is_refused(tmp_path: Path, fault: str) -> None:
    """Each fault is one way to hide the public 1.0 or to claim a number without the publisher."""
    page = "a1/lesson-98"
    source = _first_lesson(tmp_path)
    index = tmp_path / versions.INDEX / page / "index.json"
    if not fault.startswith("typed"):
        _write(source, "Second")
        versions.prepare(tmp_path, page, "draft", "We corrected the lesson.")
        assert versions.check(tmp_path, "HEAD") == ([], 1)
    record = json.loads(index.read_bytes())
    if fault in ("former 0.9", "both 0.9"):  # Before this rule the program wrote both as 0.9.
        record["kept"][0]["version"] = "0.9"
    if fault != "former 0.9":
        record["selected"]["version"] = fault.split()[1]
    _write(index, json.dumps(record))
    assert versions.check(tmp_path, "HEAD")[0]


def test_a_lesson_corrected_before_its_first_publication_stays_the_first_edition(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Otherwise its first public text is 1.1 and the list names a 1.0 that no reader saw."""
    page = "a1/lesson-98"
    source = _first_lesson(tmp_path, public=False)
    index = tmp_path / versions.INDEX / page / "index.json"
    before = index.read_bytes()
    with pytest.raises(ValueError, match="never public"):
        versions.prepare(tmp_path, page, "first", "Nothing changed.")
    _write(source, "Second")
    with pytest.raises(ValueError, match="live check"):
        versions.prepare(tmp_path, page, "draft", "We corrected the lesson.")
    assert index.read_bytes() == before
    versions.prepare(tmp_path, page, "first", "We corrected the lesson.")
    assert _numbers(tmp_path) == ("1.0", "0.9", [])
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)

    index.write_bytes(before)
    with monkeypatch.context() as patch:
        patch.setattr(versions, "_was_public", lambda *_: True)
        versions.prepare(tmp_path, page, "draft", "We corrected the lesson.")
    assert _numbers(tmp_path)[2] == ["1.0"]
    assert versions.check(tmp_path, "HEAD")[0]


def test_a_public_lesson_cannot_be_replaced_as_if_nobody_had_seen_it(tmp_path: Path) -> None:
    """Two different public texts would both be 1.0, and the first one would be lost."""
    page = "a1/lesson-98"
    source = _first_lesson(tmp_path)
    _write(source, "Second")
    with pytest.raises(ValueError, match="never public"):
        versions.prepare(tmp_path, page, "first", "We corrected the lesson.")
    record = versions._index(tmp_path, page)
    record["selected"].update(change="We corrected the lesson.", sha256=versions.fingerprint(tmp_path, page))
    _write(tmp_path / versions.INDEX / page / "index.json", json.dumps(record))
    assert versions.check(tmp_path, "HEAD")[0]


def test_an_edition_that_was_never_public_cannot_be_listed_as_1_0_without_a_proof(tmp_path: Path) -> None:
    """Only a former first edition was accepted by the publisher. A waiting text was not."""
    page = "a1/lesson-98"
    source = _first_lesson(tmp_path)
    _write(source, "Waiting")
    manifest, blobs = versions._snapshot(tmp_path, page)
    _write(source, "First")
    versions._apply(
        tmp_path,
        {
            versions._manifest(page, manifest["sha256"]): versions._encode(manifest),
            **{versions.INDEX / "blobs" / key: data for key, data in blobs.items()},
        },
        set(),
    )
    record = versions._index(tmp_path, page)
    for version, accepted in (("0.9", True), ("1.0", False)):
        waiting = {**record["selected"], "version": version, "sha256": manifest["sha256"], "state": "waiting"}
        _write(tmp_path / versions.INDEX / page / "index.json", json.dumps({**record, "kept": [waiting]}))
        assert (versions.check(tmp_path, "HEAD") == ([], 1)) is accepted


def test_a_first_edition_promoted_with_its_own_proof_keeps_that_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Lessons 1 to 7 carry 1.0 with a proof. Their archive must keep it, and nobody may remove it."""
    page = "a1/lesson-98"
    source = _first_lesson(tmp_path)
    monkeypatch.setattr(versions, "_release", _publisher)
    versions.prepare(tmp_path, page, "correction", "We checked the complete lesson.")
    promoted = versions._index(tmp_path, page)["selected"]
    assert promoted["version"] == "1.0" and promoted["proof"]
    assert versions.check(tmp_path, "HEAD") == ([], 1)
    _commit(tmp_path, "Version 1.0")
    _write(source, "Second")
    versions.prepare(tmp_path, page, "draft", "We corrected the lesson.")
    record = versions._index(tmp_path, page)
    assert record["selected"]["version"] == "draft of 1.1"
    assert versions._selected(record["kept"][0]) == promoted
    assert versions.check(tmp_path, "HEAD") == ([], 1)
    _commit(tmp_path, "Draft")
    versions.switch(tmp_path, page, promoted["sha256"])
    assert versions._index(tmp_path, page)["selected"] == promoted
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    versions._git(tmp_path, "checkout", "-q", "--", ".")
    del record["kept"][0]["proof"]
    _write(tmp_path / versions.INDEX / page / "index.json", json.dumps(record))
    assert versions.check(tmp_path, "HEAD")[0]


def test_lives_and_history_pages_with_open_steps_stay_at_0_9() -> None:
    """Many of them went public before the full proof was required, so being public proves nothing."""
    for page in versions.pages(versions.ROOT):
        if not page.startswith("a1/"):
            record = versions._index(versions.ROOT, page)
            assert versions.public_edition(page, record) == record["selected"], page


@pytest.mark.parametrize("fault", ["missing", "foreign", "refused"])
def test_the_publisher_refuses_a_first_lesson_without_its_own_accepted_proof(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    """The footer says 1.0 only because of this refusal. A release of the machinery that drops it must fail here."""
    import base64

    from lu_machinery.api import page_history
    from lu_machinery.ops import page_proof

    page = "a1/lesson-98"
    _first_lesson(tmp_path)
    record = versions.teacher.record_path(page, tmp_path)
    if fault == "missing":
        record.unlink()
    elif fault == "foreign":
        _write(record, json.dumps({"page": "a1/lesson-97", "fingerprint": "a" * 64}))
    else:  # The record names readings that no finished run gave.
        _write(record, json.dumps({"page": page, "fingerprint": "a" * 64}))
    base, head = "a" * 40, "b" * 40
    lesson = "site/src/data/a1/lessons/lesson-98/lesson.ts"
    answers = {
        "commits/main": {"sha": head},
        "deployments?environment=github-pages&per_page=100": [{"id": 1, "sha": base}],
        "deployments/1/statuses?per_page=100": [{"state": "success"}],
        f"compare/{base}...{head}?per_page=1": {"status": "ahead", "files": [{"filename": lesson, "status": "added"}]},
    }

    def get(endpoint: str) -> object:
        if endpoint.startswith("contents/"):
            path, _, ref = endpoint.removeprefix("contents/").partition("?ref=")
            file = tmp_path / path
            if ref != head or not file.is_file():
                return None
            data = file.read_bytes()
            return {"encoding": "base64", "size": len(data), "content": base64.b64encode(data).decode()}
        return answers[endpoint]

    saved = []
    monkeypatch.setattr(page_proof, "github", lambda *_: get)
    monkeypatch.setattr(page_proof, "batch_state_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(page_history, "add", lambda *_, publication=None, **__: saved.append(publication))
    proved, refusal = page_proof.publication(None, tmp_path, {})
    assert proved is None and refusal and refusal.startswith(page), refusal
    assert [result["verdict"] for result in saved] != ["proved"]


def _link_repair_fixture(tmp_path: Path) -> tuple[Path, Path, str, dict[str, str], str]:
    """Create a promoted bio/story page with an outside link, an inside link and a bound final reading."""
    old_url = "https://pmu.in.ua/old-museum"
    _write(tmp_path / "plans/workflow/life.json", (versions.ROOT / "plans/workflow/life.json").read_text())
    entry_path = tmp_path / "site/src/data/bio/entries/story/entry.json"
    _write(
        entry_path,
        json.dumps({
            "published": True,
            "sources": [
                {
                    "body": [
                        f'Про музей: <a href="{old_url}">Коврай</a> та '
                        '<a href="https://learn-ukrainian.github.io/bio/before/">Попередній</a>.'
                    ]
                }
            ],
        }),
    )
    _write(
        tmp_path / "plans/teacher-reads/bio/story.json",
        json.dumps({"page": "bio/story", "verdicts": {"final_read": FINAL_LINK}}),
    )
    for shared in (
        "site/src/trail-post/shell/TrailPostShell.astro",
        "site/src/trail-post/shell/StoryReader.astro",
        "site/src/data/bio/series.json",
        "site/src/data/bio/people.json",
        "site/src/data/bio/timeline.json",
    ):
        _write(tmp_path / shared, "{}")
    before_sha = versions.fingerprint(tmp_path, "bio/story")
    base_bundle, _ = versions._snapshot(tmp_path, "bio/story")
    _record(tmp_path, "bio/story")
    base_commit = _commit(tmp_path, "Initial 0.9", "2026-12-26")

    idx_file = tmp_path / versions.INDEX / "bio/story/index.json"
    proof_block = {
        "head": base_commit,
        "sha256": "b" * 64,
        "inputs_sha256": versions._binding(base_bundle),
    }
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": "bio/story",
            "selected": {
                "version": "1.0",
                "date": "2026-12-26",
                "change": "First release.",
                "sha256": before_sha,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    v1_commit = _commit(tmp_path, "Promote 1.0", "2026-12-26")
    return entry_path, idx_file, before_sha, proof_block, v1_commit


@pytest.mark.parametrize(
    "fault",
    ["changed_letter", "changed_link_text", "changed_inside_link", "broken_receipt_chain", "tampered_proof"],
)
def test_outside_link_repair_refuses_text_inside_link_chain_and_proof_tampering(tmp_path: Path, fault: str) -> None:
    """Loosening the link-repair check must fail for text edits, inside links, broken chains and proof edits."""
    old_url = "https://pmu.in.ua/old-museum"
    new_url = "https://web.archive.org/web/20240501120000/https://pmu.in.ua/old-museum"
    inside_old = "https://learn-ukrainian.github.io/bio/before/"
    inside_new = "https://learn-ukrainian.github.io/bio/other/"
    entry_path, idx_file, before_sha, proof_block, v1_commit = _link_repair_fixture(tmp_path)

    body = f'Про музей: <a href="{new_url}">Коврай</a> та <a href="{inside_old}">Попередній</a>.'
    if fault == "changed_letter":
        body = f'Про музєй: <a href="{new_url}">Коврай</a> та <a href="{inside_old}">Попередній</a>.'
    elif fault == "changed_link_text":
        body = f'Про музей: <a href="{new_url}">Коврай!</a> та <a href="{inside_old}">Попередній</a>.'
    elif fault == "changed_inside_link":
        body = f'Про музей: <a href="{new_url}">Коврай</a> та <a href="{inside_new}">Попередній</a>.'
    _write(entry_path, json.dumps({"published": True, "sources": [{"body": [body]}]}))
    if fault == "tampered_proof":
        _write(
            tmp_path / "plans/teacher-reads/bio/story.json",
            json.dumps({"page": "bio/story", "verdicts": {"final_read": FINAL_LINK.replace("-1", "-9")}}),
        )
    after_sha = versions.fingerprint(tmp_path, "bio/story")
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": "bio/story",
            "selected": {
                "version": "1.0",
                "date": "2026-12-28",
                "change": "Replaced hijacked link.",
                "sha256": after_sha,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    links = [{"old": old_url, "new": new_url, "reason": "Hijacked by spam."}]
    repairs = [
        {
            "date": "2026-12-28",
            "before_sha256": before_sha,
            "after_sha256": after_sha,
            "links": links,
        }
    ]
    if fault == "broken_receipt_chain":
        repairs = [
            {
                "date": "2026-12-27",
                "before_sha256": before_sha,
                "after_sha256": "c" * 64,
                "links": links,
            },
            {
                "date": "2026-12-28",
                "before_sha256": "d" * 64,
                "after_sha256": after_sha,
                "links": links,
            },
        ]
    receipt_path = tmp_path / "plans/link-repairs/bio/story.json"
    _write(receipt_path, json.dumps({"schema": "link-repairs.v1", "page": "bio/story", "repairs": repairs}))
    assert versions.check(tmp_path, v1_commit)[0]
    if fault == "changed_inside_link":
        links.append({"old": inside_old, "new": inside_new, "reason": "Changed internal link."})
        _write(receipt_path, json.dumps({"schema": "link-repairs.v1", "page": "bio/story", "repairs": repairs}))
        assert versions.check(tmp_path, v1_commit)[0]
    if fault == "tampered_proof":
        _commit(tmp_path, "Tampered proof with link repair", "2026-12-28")
        assert versions.check(tmp_path, "HEAD", publication=True)[0]


def test_outside_link_repair_and_promotion_do_not_disturb_each_other(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A link repair and a #15060 promotion across unrelated catalog edits must not disturb each other."""
    from lu_machinery.api import page_history

    old_url_1 = "https://pmu.in.ua/old-museum"
    new_url_1 = "https://web.archive.org/web/20240501120000/https://pmu.in.ua/old-museum"
    old_url_2 = "https://museum.example.org/second"
    new_url_2 = "https://web.archive.org/web/20240601120000/https://museum.example.org/second"
    page = "bio/story"
    _proved_story(tmp_path, monkeypatch)
    rec_path = versions.teacher.record_path(page, tmp_path)
    rec_data = json.loads(rec_path.read_bytes())
    rec_data["verdicts"] = {"final_read": FINAL_LINK}
    _write(rec_path, json.dumps(rec_data))
    entry_path = tmp_path / "site/src/data/bio/entries/story/entry.json"
    entry = json.loads(entry_path.read_bytes())
    entry["sources"] = [{"body": [f'<a href="{old_url_1}">Коврай</a> і <a href="{old_url_2}">Архів</a>.']}]
    _write(entry_path, json.dumps(entry))
    sha_0 = versions.fingerprint(tmp_path, page)
    for other in ("bio/before", "bio/after", "bio/last"):
        _record(tmp_path, other)
    idx_file = _record(tmp_path, page)
    base_commit = _commit(tmp_path, "Initial 0.9 with links", "2026-12-26")

    # 1) Repair outside link 1 while at 0.9.
    entry["sources"] = [{"body": [f'<a href="{new_url_1}">Коврай</a> і <a href="{old_url_2}">Архів</a>.']}]
    _write(entry_path, json.dumps(entry))
    sha_1 = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-27",
                "change": "Replaced first hijacked link.",
                "sha256": sha_1,
            },
            "kept": [],
        }),
    )
    repair_1 = {
        "date": "2026-12-27",
        "before_sha256": sha_0,
        "after_sha256": sha_1,
        "links": [{"old": old_url_1, "new": new_url_1, "reason": "Hijacked by spam."}],
    }
    receipt_file = tmp_path / "plans/link-repairs/bio/story.json"
    _write(receipt_file, json.dumps({"schema": "link-repairs.v1", "page": page, "repairs": [repair_1]}))
    assert versions.check(tmp_path, base_commit) == ([], 4)
    repaired_09 = _commit(tmp_path, "Repair first link on 0.9", "2026-12-27")
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 4)

    # 2) Promote to 1.0 across an unrelated life's timeline edit (#15060).
    workflow = json.loads((tmp_path / "plans/workflow/life.json").read_bytes())
    result, _ = _published(workflow, repaired_09)
    monkeypatch.setattr(page_history, "read", lambda *_: {"publication": result})
    timeline = tmp_path / "site/src/data/bio/timeline.json"
    timeline_data = json.loads(timeline.read_bytes())
    timeline_data["dates"][0]["source"] = "https://example.org/other-life-updated"
    _write(timeline, json.dumps(timeline_data))
    versions.prepare(tmp_path, page, "correction", "First reading.")
    promoted = versions._index(tmp_path, page)["selected"]
    assert promoted["version"] == "1.0" and promoted["proof"]["head"] == repaired_09
    assert versions.check(tmp_path, repaired_09, publication=True) == ([], 4)
    v1_commit = _commit(tmp_path, "Promote 1.0 across unrelated catalog edit", promoted["date"])

    # 3) Repair outside link 2 after promotion: keeps 1.0 and proof without draft of 1.1.
    repair_day = promoted["date"]
    entry["sources"] = [{"body": [f'<a href="{new_url_1}">Коврай</a> і <a href="{new_url_2}">Архів</a>.']}]
    _write(entry_path, json.dumps(entry))
    sha_2 = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": repair_day,
                "change": "Replaced second dead link.",
                "sha256": sha_2,
                "proof": promoted["proof"],
            },
            "kept": [],
        }),
    )
    repair_2 = {
        "date": repair_day,
        "before_sha256": sha_1,
        "after_sha256": sha_2,
        "links": [{"old": old_url_2, "new": new_url_2, "reason": "Returned 404."}],
    }
    _write(receipt_file, json.dumps({"schema": "link-repairs.v1", "page": page, "repairs": [repair_1, repair_2]}))
    assert versions.check(tmp_path, v1_commit) == ([], 4)
    _commit(tmp_path, "Repair second link on 1.0", repair_day)
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 4)

    # 4) A subsequent real edit archives the link-repaired 1.0 cleanly into kept.
    entry["title"] = "Story revised"
    _write(entry_path, json.dumps(entry))
    versions.prepare(tmp_path, page, "draft", "Expanded the story.")
    record = versions._index(tmp_path, page)
    assert record["selected"]["version"] == "draft of 1.1"
    assert record["kept"][0]["version"] == "1.0"
    assert versions.check(tmp_path, "HEAD") == ([], 4)


@pytest.mark.parametrize("unsupported", ["a2/lesson-01", "b1/lesson-01"])
def test_outside_link_repair_refuses_unsupported_page_kinds_without_crashing_other_pages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, unsupported: str
) -> None:
    """Pages outside bio, hist and a1 are refused by link repair without crashing checks for valid pages."""
    with pytest.raises(ValueError, match="unsupported link repair page"):
        versions._link_repair_content_path(unsupported)

    _, _, before_sha, proof_block, v1_commit = _link_repair_fixture(tmp_path)
    fake_old = {
        "selected": {"version": "1.0", "date": "2026-12-26", "change": "Initial.", "sha256": before_sha, "proof": proof_block},
        "kept": [],
    }
    fake_selected: dict[str, object] = {
        "version": "1.0",
        "date": "2026-12-28",
        "change": "Repaired link.",
        "sha256": "e" * 64,
        "proof": proof_block,
    }
    fake_new = {"selected": fake_selected, "kept": []}
    assert versions._is_link_repair_transition(tmp_path, unsupported, fake_new, fake_old, v1_commit) is False
    assert (
        versions._bound_after_link_repair(
            tmp_path,
            fake_selected,
            {"page": unsupported, "sha256": "e" * 64, "files": {}, "shared": {}, "baseline": None},
        )
        is False
    )

    # Even when check() encounters an A2/B1 page alongside a valid bio page, only the unsupported page fails.
    monkeypatch.setattr(versions, "pages", lambda _root: [unsupported, "bio/story"])
    errors, count = versions.check(tmp_path, v1_commit)
    assert count == 2
    assert len(errors) == 1 and errors[0].startswith(f"{unsupported}:")

    # Even if PAGE and directories were widened to admit the kind, link repair refuses it without crashing bio/story.
    kind, slug = unsupported.split("/")
    other_file = tmp_path / f"site/src/data/{kind}/lessons/{slug}/lesson.ts"
    old_url = "https://pmu.in.ua/old-museum"
    new_url = "https://web.archive.org/web/20240501120000/https://pmu.in.ua/old-museum"
    _write(other_file, f'<a href="{old_url}">Link</a>')
    _write(
        tmp_path / f"plans/workflow/{kind}.json",
        json.dumps({
            "schema": "page-workflow.v1",
            "kind": kind,
            "title": kind.upper(),
            "url_template": f"/{kind}/{{slug}}/",
            "pages": {"discovery": [f"site/src/data/{kind}/lessons/{{slug}}/lesson.ts"]},
            "steps": [],
        }),
    )
    orig_page = versions.PAGE
    orig_dirs = versions.directories
    monkeypatch.setattr(versions, "PAGE", versions.re.compile(r"(?:(?:bio|hist)/[a-z0-9-]+|(?:a1|a2|b1)/lesson-[0-9]{2,})"))
    monkeypatch.setattr(
        versions,
        "directories",
        lambda root, page: [Path(f"site/src/data/{kind}/lessons/{slug}")] if page == unsupported else orig_dirs(root, page),
    )
    other_before = versions.fingerprint(tmp_path, unsupported)
    _record(tmp_path, unsupported)
    widened_base = _commit(tmp_path, f"Add {unsupported}", "2026-12-26")

    _write(other_file, f'<a href="{new_url}">Link</a>')
    other_after = versions.fingerprint(tmp_path, unsupported)
    _write(
        tmp_path / versions.INDEX / unsupported / "index.json",
        json.dumps({
            "schema": "page-versions.v1",
            "page": unsupported,
            "selected": {
                "version": "0.9",
                "date": "2026-12-28",
                "change": "Replaced link.",
                "sha256": other_after,
            },
            "kept": [],
        }),
    )
    _write(
        tmp_path / f"plans/link-repairs/{unsupported}.json",
        json.dumps({
            "schema": "link-repairs.v1",
            "page": unsupported,
            "repairs": [{
                "date": "2026-12-28",
                "before_sha256": other_before,
                "after_sha256": other_after,
                "links": [{"old": old_url, "new": new_url, "reason": "Dead link."}],
            }],
        }),
    )
    assert orig_page.fullmatch(unsupported) is None
    errors, count = versions.check(tmp_path, widened_base)
    assert count == 2
    assert len(errors) == 1 and errors[0].startswith(f"{unsupported}:")


def _unclaimed_link_repair_story(
    root: Path, page: str = "bio/story", *, other_page: str | None = None
) -> tuple[Path, Path, str, dict[str, str], str]:
    """Promote an unclaimed 1.0 story with a bound proof (or another page's proof) and an outside link."""
    old_url = "https://pmu.in.ua/old-museum"
    body = json.dumps({"published": True, "sources": [{"body": [f'Про музей: <a href="{old_url}">Коврай</a>.']}]})
    pages = [page, *([other_page] if other_page else [])]
    _write(versions.teacher.waiting_path(root), "{}")
    for p in pages:
        _write(versions.story_source_path(p, root), body)
        _write(versions.teacher.workflow_path_for_page(p, root), versions.teacher.workflow_path_for_page(p).read_text())
        _write(versions.teacher.record_path(p, root), json.dumps({"page": p}))
        _record(root, p)
    _commit(root, "Reviewed unclaimed edition", "2026-12-26")

    proofs = {p: _publisher(root, p) for p in pages}
    before_sha = versions.fingerprint(root, page)
    for p in pages:
        selected_proof = proofs[other_page] if (p == page and other_page) else proofs[p]
        _write(
            root / versions.INDEX / p / "index.json",
            json.dumps({
                "schema": "page-versions.v1",
                "page": p,
                "selected": {
                    "version": "1.0",
                    "date": "2026-12-26",
                    "change": "First release.",
                    "sha256": versions.fingerprint(root, p),
                    "proof": selected_proof,
                },
                "kept": [],
            }),
        )
    v1_commit = _commit(root, "Promote unclaimed 1.0", "2026-12-26")
    return (
        versions.story_source_path(page, root),
        root / versions.INDEX / page / "index.json",
        before_sha,
        proofs[other_page] if other_page else proofs[page],
        v1_commit,
    )


def _apply_outside_link_repair(
    root: Path,
    page: str,
    source_path: Path,
    idx_file: Path,
    before_sha: str,
    proof_block: dict[str, str],
    body_text: str,
    *,
    write_receipt: bool = True,
) -> None:
    old_url = "https://pmu.in.ua/old-museum"
    new_url = "https://web.archive.org/web/20240501120000/https://pmu.in.ua/old-museum"
    _write(source_path, json.dumps({"published": True, "sources": [{"body": [body_text]}]}))
    after_sha = versions.fingerprint(root, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": "2026-12-27",
                "change": "Replaced hijacked link.",
                "sha256": after_sha,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    if write_receipt:
        _write(
            root / versions.LINK_REPAIRS / f"{page}.json",
            json.dumps({
                "schema": "link-repairs.v1",
                "page": page,
                "repairs": [
                    {
                        "date": "2026-12-27",
                        "before_sha256": before_sha,
                        "after_sha256": after_sha,
                        "links": [{"old": old_url, "new": new_url, "reason": "Hijacked by spam."}],
                    }
                ],
            }),
        )


@pytest.mark.parametrize("page", ["bio/story", "hist/battle"])
def test_unclaimed_1_0_accepts_receipt_backed_outside_link_repair(tmp_path: Path, page: str) -> None:
    """An unclaimed 1.0 page with a bound proof passes after a receipt-backed link repair with or without a base."""
    new_url = "https://web.archive.org/web/20240501120000/https://pmu.in.ua/old-museum"
    source_path, idx_file, before_sha, proof_block, v1_commit = _unclaimed_link_repair_story(tmp_path, page)
    _apply_outside_link_repair(
        tmp_path, page, source_path, idx_file, before_sha, proof_block, f'Про музей: <a href="{new_url}">Коврай</a>.'
    )
    assert versions.check(tmp_path, v1_commit) == ([], 1)
    assert versions.check(tmp_path, None, publication=True) == ([], 1)
    _commit(tmp_path, "Repair outside link on unclaimed 1.0", "2026-12-27")
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)
    assert versions.check(tmp_path, None, publication=True) == ([], 1)


@pytest.mark.parametrize("fault", ["changed_letter", "foreign_proof", "missing_receipt"])
def test_unclaimed_1_0_link_repair_refuses_text_foreign_proof_and_missing_receipt(
    tmp_path: Path, fault: str
) -> None:
    """Defect class: text edits, foreign proofs, and missing receipts must fail binding on unclaimed 1.0 pages."""
    page = "bio/story"
    new_url = "https://web.archive.org/web/20240501120000/https://pmu.in.ua/old-museum"
    other = "bio/other" if fault == "foreign_proof" else None
    source_path, idx_file, before_sha, proof_block, v1_commit = _unclaimed_link_repair_story(
        tmp_path, page, other_page=other
    )
    body = (
        f'Про музєй: <a href="{new_url}">Коврай</a>.'
        if fault == "changed_letter"
        else f'Про музей: <a href="{new_url}">Коврай</a>.'
    )
    _apply_outside_link_repair(
        tmp_path,
        page,
        source_path,
        idx_file,
        before_sha,
        proof_block,
        body,
        write_receipt=fault != "missing_receipt",
    )
    expected_count = 2 if other else 1
    for base in (v1_commit, None):
        errors, count = versions.check(tmp_path, base, publication=True)
        assert count == expected_count and len(errors) == 1 and errors[0].startswith(f"{page}:")
    _commit(tmp_path, f"Unclaimed 1.0 fault: {fault}", "2026-12-27")
    for base in ("HEAD", None):
        errors, count = versions.check(tmp_path, base, publication=True)
        assert count == expected_count and len(errors) == 1 and errors[0].startswith(f"{page}:")


def _hist_1_0_fixture(
    root: Path, slug: str, *, day: str = "2026-12-27"
) -> tuple[Path, Path, str, dict[str, str], str]:
    """Copy real hist/<slug> inputs and promote to a bound 1.0 edition at `day`."""
    page = f"hist/{slug}"
    source_rel = versions.story_source_path(page).relative_to(versions.ROOT)
    for rel in (
        source_rel,
        versions.teacher.record_path(page).relative_to(versions.ROOT),
        versions.teacher.workflow_path_for_page(page).relative_to(versions.ROOT),
        Path(f"site/src/data/source-checks/hist/{slug}.json"),
        Path(f"site/src/data/language-checks/hist/{slug}.json"),
    ):
        src = versions.ROOT / rel
        if src.is_file():
            _write(root / rel, src.read_text(encoding="utf-8"))
    for shared in (
        "site/src/trail-post/shell/TrailPostShell.astro",
        "site/src/trail-post/shell/StoryReader.astro",
        "site/src/data/history/eras.json",
    ):
        _write(root / shared, "{}")
    _write(versions.teacher.waiting_path(root), "{}")
    base_sha = versions.fingerprint(root, page)
    base_bundle, _ = versions._snapshot(root, page)
    idx_file = root / versions.INDEX / page / "index.json"
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-26",
                "change": "Додали дату й номер версії.",
                "sha256": base_sha,
            },
            "kept": [],
        }),
    )
    proof_head = _commit(root, f"Initial {slug} 0.9", "2026-12-26")
    proof_block = {
        "head": proof_head,
        "sha256": "b" * 64,
        "inputs_sha256": versions._binding(base_bundle),
    }
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": day,
                "change": "Уточнили опис і додали посилання на джерела.",
                "sha256": base_sha,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    v1_commit = _commit(root, f"Promote {slug} 1.0", day)
    return root / source_rel, idx_file, base_sha, proof_block, v1_commit


def _orsha_1_0_fixture(root: Path, *, day: str = "2026-12-27") -> tuple[Path, Path, str, dict[str, str], str]:
    """Copy real hist/orsha-1514 inputs and promote to a bound 1.0 edition at `day`."""
    return _hist_1_0_fixture(root, "orsha-1514", day=day)


def _monomakh_0_9_fixture(
    root: Path, *, day: str = "2026-12-26", mutate_source: object = None
) -> tuple[Path, Path, str, str]:
    """Copy real bio/monomakh inputs into an isolated 0.9 git fixture."""
    page = "bio/monomakh"
    source_rel = versions.story_source_path(page).relative_to(versions.ROOT)
    for rel in (
        source_rel,
        versions.teacher.record_path(page).relative_to(versions.ROOT),
        versions.teacher.workflow_path_for_page(page).relative_to(versions.ROOT),
        Path("site/src/data/source-checks/bio/monomakh.json"),
        Path("site/src/data/language-checks/bio/monomakh.json"),
        Path("plans/bio-drafts/monomakh/draft.md"),
    ):
        src = versions.ROOT / rel
        if src.is_file():
            _write(root / rel, src.read_text(encoding="utf-8"))
    for shared in (
        "site/src/trail-post/shell/TrailPostShell.astro",
        "site/src/trail-post/shell/StoryReader.astro",
        "site/src/data/bio/series.json",
        "site/src/data/bio/people.json",
        "site/src/data/bio/timeline.json",
    ):
        _write(root / shared, "{}")
    source_file = root / source_rel
    if callable(mutate_source):
        mutate_source(source_file)
    base_sha = versions.fingerprint(root, page)
    idx_file = root / versions.INDEX / page / "index.json"
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": day,
                "change": "Додали дату й номер версії.",
                "sha256": base_sha,
            },
            "kept": [],
        }),
    )
    base_commit = _commit(root, "Initial Monomakh 0.9", day)
    return source_file, idx_file, base_sha, base_commit


def test_link_repair_refuses_invented_receipt_prefix_with_or_without_base(tmp_path: Path) -> None:
    """Finding receipt-prefix: prepending a fictitious entry before base_sha must fail CI and standalone binding."""
    page = "hist/orsha-1514"
    old_url = "https://nmiu.org/events/online/460"
    new_url = "https://web.archive.org/web/20250501000000/https://nmiu.org/events/online/460"
    source_file, idx_file, base_sha, proof_block, v1_commit = _orsha_1_0_fixture(tmp_path)

    raw = source_file.read_text(encoding="utf-8")
    assert old_url in raw
    _write(source_file, raw.replace(old_url, new_url))
    new_sha = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": "2026-12-28",
                "change": "Замінили посилання на музей архівною копією.",
                "sha256": new_sha,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    _write(
        tmp_path / versions.LINK_REPAIRS / f"{page}.json",
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [
                {
                    "date": "2026-12-27",
                    "before_sha256": "a" * 64,
                    "after_sha256": base_sha,
                    "links": [
                        {
                            "old": "https://example.org/unrelated",
                            "new": "https://web.archive.org/web/20250501000000/https://example.org/unrelated",
                            "reason": "Fictitious prefix.",
                        }
                    ],
                },
                {
                    "date": "2026-12-28",
                    "before_sha256": base_sha,
                    "after_sha256": new_sha,
                    "links": [{"old": old_url, "new": new_url, "reason": "Archived museum link."}],
                },
            ],
        }),
    )
    assert versions.check(tmp_path, v1_commit)[0]
    assert versions.check(tmp_path, None)[0]


def test_link_repair_accepts_chained_intermediate_digest_and_refuses_broken_chain(tmp_path: Path) -> None:
    """Intermediate digests link consecutive entries as bookkeeping; a continuous chain passes, a broken one fails."""
    page = "hist/orsha-1514"
    old_url = "https://nmiu.org/events/online/460"
    may2_url = "https://web.archive.org/web/20250502000000/https://nmiu.org/events/online/460"
    may1_url = "https://web.archive.org/web/20250501000000/https://nmiu.org/events/online/460"
    source_file, idx_file, base_sha, proof_block, v1_commit = _orsha_1_0_fixture(tmp_path)

    raw = source_file.read_text(encoding="utf-8")
    assert old_url in raw
    _write(source_file, raw.replace(old_url, may1_url))
    new_sha = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": "2026-12-28",
                "change": "Замінили посилання на музей архівною копією.",
                "sha256": new_sha,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    receipt_file = tmp_path / versions.LINK_REPAIRS / f"{page}.json"
    _write(
        receipt_file,
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [
                {
                    "date": "2026-12-28",
                    "before_sha256": base_sha,
                    "after_sha256": "a" * 64,
                    "links": [{"old": old_url, "new": may2_url, "reason": "May 2 archive copy."}],
                },
                {
                    "date": "2026-12-28",
                    "before_sha256": "a" * 64,
                    "after_sha256": new_sha,
                    "links": [{"old": may2_url, "new": may1_url, "reason": "May 1 archive copy."}],
                },
            ],
        }),
    )
    assert versions.check(tmp_path, v1_commit) == ([], 1)
    assert versions.check(tmp_path, None) == ([], 1)

    _write(
        receipt_file,
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [
                {
                    "date": "2026-12-28",
                    "before_sha256": base_sha,
                    "after_sha256": "a" * 64,
                    "links": [{"old": old_url, "new": may2_url, "reason": "May 2 archive copy."}],
                },
                {
                    "date": "2026-12-28",
                    "before_sha256": "b" * 64,
                    "after_sha256": new_sha,
                    "links": [{"old": may2_url, "new": may1_url, "reason": "May 1 archive copy."}],
                },
            ],
        }),
    )
    assert versions.check(tmp_path, v1_commit)[0]
    assert versions.check(tmp_path, None)[0]


def test_link_repair_refuses_markdown_shaped_visible_anchor_label_in_story_json(tmp_path: Path) -> None:
    """Finding visible-link-label: StoryReader renders [source](URL) literally, so editing it is visible text."""
    page = "bio/monomakh"
    old_url = "http://litopys.org.ua/litop/lit12.htm"
    new_url = "https://web.archive.org/web/20250501000000/http://litopys.org.ua/litop/lit12.htm"
    literal_old = f'<a href="{old_url}">[source]({old_url})</a>'
    literal_both_changed = f'<a href="{new_url}">[source]({new_url})</a>'
    literal_href_only = f'<a href="{new_url}">[source]({old_url})</a>'

    def inject_literal_label(path: Path) -> None:
        entry = json.loads(path.read_text(encoding="utf-8"))
        needle = f'<a href="{old_url}">Махновець</a>'
        evidence = entry["chapters"][0]["paragraphs"][0]["evidence"]
        assert needle in evidence
        entry["chapters"][0]["paragraphs"][0]["evidence"] = evidence.replace(needle, literal_old, 1)
        _write(path, json.dumps(entry, ensure_ascii=False, indent=2) + "\n")

    source_file, idx_file, base_sha, base_commit = _monomakh_0_9_fixture(tmp_path, mutate_source=inject_literal_label)

    # Replacing both href and the visible [source](URL) label must be refused.
    entry = json.loads(source_file.read_text(encoding="utf-8"))
    evidence_orig = entry["chapters"][0]["paragraphs"][0]["evidence"]
    entry["chapters"][0]["paragraphs"][0]["evidence"] = evidence_orig.replace(literal_old, literal_both_changed, 1)
    _write(source_file, json.dumps(entry, ensure_ascii=False, indent=2) + "\n")
    after_both_sha = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-28",
                "change": "Замінили посилання на літопис архівною копією.",
                "sha256": after_both_sha,
            },
            "kept": [],
        }),
    )
    receipt_file = tmp_path / versions.LINK_REPAIRS / f"{page}.json"
    _write(
        receipt_file,
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [
                {
                    "date": "2026-12-28",
                    "before_sha256": base_sha,
                    "after_sha256": after_both_sha,
                    "links": [{"old": old_url, "new": new_url, "reason": "Archived chronicle link."}],
                }
            ],
        }),
    )
    assert versions.check(tmp_path, base_commit)[0]

    # Replacing only the href while keeping the visible [source](old_url) text intact passes.
    entry["chapters"][0]["paragraphs"][0]["evidence"] = evidence_orig.replace(literal_old, literal_href_only, 1)
    _write(source_file, json.dumps(entry, ensure_ascii=False, indent=2) + "\n")
    after_href_sha = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-28",
                "change": "Замінили посилання на літопис архівною копією.",
                "sha256": after_href_sha,
            },
            "kept": [],
        }),
    )
    _write(
        receipt_file,
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [
                {
                    "date": "2026-12-28",
                    "before_sha256": base_sha,
                    "after_sha256": after_href_sha,
                    "links": [{"old": old_url, "new": new_url, "reason": "Archived chronicle link."}],
                }
            ],
        }),
    )
    assert versions.check(tmp_path, base_commit) == ([], 1)


@pytest.mark.parametrize(
    "tampered_rel",
    [
        "plans/teacher-reads/bio/monomakh.json",
        "site/src/data/source-checks/bio/monomakh.json",
        "site/src/data/language-checks/bio/monomakh.json",
        "plans/bio-drafts/monomakh/draft.md",
        "plans/teacher-reads/owner-reads/bio/monomakh.json",
    ],
)
def test_link_repair_at_0_9_refuses_any_changed_protected_proof_record(tmp_path: Path, tampered_rel: str) -> None:
    """Finding changed-proof-record: altering any publisher-protected record alongside a 0.9 link repair must fail."""
    page = "bio/monomakh"
    old_url = "http://litopys.org.ua/litop/lit12.htm"
    new_url = "https://web.archive.org/web/20250501000000/http://litopys.org.ua/litop/lit12.htm"
    source_file, idx_file, base_sha, base_commit = _monomakh_0_9_fixture(tmp_path)

    raw = source_file.read_text(encoding="utf-8")
    assert old_url in raw
    _write(source_file, raw.replace(old_url, new_url))
    new_sha = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-28",
                "change": "Замінили посилання на літопис архівною копією.",
                "sha256": new_sha,
            },
            "kept": [],
        }),
    )
    _write(
        tmp_path / versions.LINK_REPAIRS / f"{page}.json",
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [
                {
                    "date": "2026-12-28",
                    "before_sha256": base_sha,
                    "after_sha256": new_sha,
                    "links": [{"old": old_url, "new": new_url, "reason": "Archived chronicle link."}],
                }
            ],
        }),
    )
    _write(tmp_path / tampered_rel, "{}")
    assert versions.check(tmp_path, base_commit)[0]


def test_link_repair_accepts_receipt_date_and_unchanged_note_without_ordinary_correction_gate(
    tmp_path: Path,
) -> None:
    """Finding repair-date: a verified repair uses its receipt date and bypasses ordinary correction date/note gates."""
    # Case 1 (Orsha 1.0): equal edition date 2026-12-27 checked on a later day (2026-12-29) with a fresh note.
    orsha_root = tmp_path / "orsha"
    page = "hist/orsha-1514"
    old_url = "https://nmiu.org/events/online/460"
    new_url = "https://web.archive.org/web/20250501000000/https://nmiu.org/events/online/460"
    source_file, idx_file, base_sha, proof_block, v1_commit = _orsha_1_0_fixture(orsha_root, day="2026-12-27")

    _write(source_file, source_file.read_text(encoding="utf-8").replace(old_url, new_url))
    new_sha = versions.fingerprint(orsha_root, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": "2026-12-27",
                "change": "Замінили посилання на музей архівною копією.",
                "sha256": new_sha,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    receipt_file = orsha_root / versions.LINK_REPAIRS / f"{page}.json"
    _write(
        receipt_file,
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [
                {
                    "date": "2026-12-27",
                    "before_sha256": base_sha,
                    "after_sha256": new_sha,
                    "links": [{"old": old_url, "new": new_url, "reason": "Archived museum link."}],
                }
            ],
        }),
    )
    _commit(orsha_root, "Repair Orsha link on later commit day", "2026-12-29")
    assert versions.check(orsha_root, v1_commit) == ([], 1)
    assert versions.is_restored_edition(orsha_root, page, v1_commit) is False

    # Case 2 (Monomakh 0.9): later repair date keeping the original change sentence.
    mono_root = tmp_path / "monomakh"
    mono_page = "bio/monomakh"
    mono_old = "http://litopys.org.ua/litop/lit12.htm"
    mono_new = "https://web.archive.org/web/20250501000000/http://litopys.org.ua/litop/lit12.htm"
    m_source, m_idx, m_base_sha, m_base_commit = _monomakh_0_9_fixture(mono_root, day="2026-12-26")
    _write(m_source, m_source.read_text(encoding="utf-8").replace(mono_old, mono_new))
    m_new_sha = versions.fingerprint(mono_root, mono_page)
    _write(
        m_idx,
        json.dumps({
            "schema": "page-versions.v1",
            "page": mono_page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-28",
                "change": "Додали дату й номер версії.",
                "sha256": m_new_sha,
            },
            "kept": [],
        }),
    )
    m_receipt = mono_root / versions.LINK_REPAIRS / f"{mono_page}.json"
    _write(
        m_receipt,
        json.dumps({
            "schema": "link-repairs.v1",
            "page": mono_page,
            "repairs": [
                {
                    "date": "2026-12-28",
                    "before_sha256": m_base_sha,
                    "after_sha256": m_new_sha,
                    "links": [{"old": mono_old, "new": mono_new, "reason": "Archived chronicle link."}],
                }
            ],
        }),
    )
    assert versions.check(mono_root, m_base_commit) == ([], 1)

    # Bounds still hold: date earlier than prior edition date or mismatched with receipt must fail.
    for bad_date, bad_receipt_date in (("2026-12-25", "2026-12-25"), ("2026-12-27", "2026-12-28")):
        _write(
            m_idx,
            json.dumps({
                "schema": "page-versions.v1",
                "page": mono_page,
                "selected": {
                    "version": "0.9",
                    "date": bad_date,
                    "change": "Замінили посилання на літопис архівною копією.",
                    "sha256": m_new_sha,
                },
                "kept": [],
            }),
        )
        _write(
            m_receipt,
            json.dumps({
                "schema": "link-repairs.v1",
                "page": mono_page,
                "repairs": [
                    {
                        "date": bad_receipt_date,
                        "before_sha256": m_base_sha,
                        "after_sha256": m_new_sha,
                        "links": [{"old": mono_old, "new": mono_new, "reason": "Archived chronicle link."}],
                    }
                ],
            }),
        )
        assert versions.check(mono_root, m_base_commit)[0]


def test_link_repair_accepts_multiple_appends_against_one_base_and_multi_link_entries(tmp_path: Path) -> None:
    """Round 2 multiple-appends: two repairs against one base pass, and raw source grammar matches page_proof."""
    orsha_root = tmp_path / "orsha"
    page = "hist/orsha-1514"
    url_1 = "https://nmiu.org/events/online/460"
    new_1 = "https://web.archive.org/web/20250501000000/https://nmiu.org/events/online/460"
    url_2 = "https://cyfrowe.mnw.pl/pl/zbiory/454411"
    new_2 = "https://web.archive.org/web/20250501000000/https://cyfrowe.mnw.pl/pl/zbiory/454411"
    source_file, idx_file, sha_0, proof_block, commit_0 = _orsha_1_0_fixture(orsha_root)

    _write(source_file, source_file.read_text(encoding="utf-8").replace(url_1, new_1))
    sha_1 = versions.fingerprint(orsha_root, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": "2026-12-27",
                "change": "First link repair.",
                "sha256": sha_1,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    e1 = {
        "date": "2026-12-27",
        "before_sha256": sha_0,
        "after_sha256": sha_1,
        "links": [{"old": url_1, "new": new_1, "reason": "Archived museum link."}],
    }
    receipt_file = orsha_root / versions.LINK_REPAIRS / f"{page}.json"
    _write(receipt_file, json.dumps({"schema": "link-repairs.v1", "page": page, "repairs": [e1]}))
    assert versions.check(orsha_root, commit_0) == ([], 1)
    commit_1 = _commit(orsha_root, "First landed link repair", "2026-12-27")

    _write(source_file, source_file.read_text(encoding="utf-8").replace(url_2, new_2))
    sha_2 = versions.fingerprint(orsha_root, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": "2026-12-28",
                "change": "Second link repair.",
                "sha256": sha_2,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    e2 = {
        "date": "2026-12-28",
        "before_sha256": sha_1,
        "after_sha256": sha_2,
        "links": [{"old": url_2, "new": new_2, "reason": "Archived second museum link."}],
    }
    _write(receipt_file, json.dumps({"schema": "link-repairs.v1", "page": page, "repairs": [e1, e2]}))
    assert versions.check(orsha_root, commit_0) == ([], 1)
    assert versions.check(orsha_root, commit_1) == ([], 1)
    assert versions.check(orsha_root, None) == ([], 1)
    _commit(orsha_root, "Second landed link repair", "2026-12-28")
    assert versions.check(orsha_root, commit_0) == ([], 1)
    assert versions.check(orsha_root, "HEAD") == ([], 1)
    assert versions.check(orsha_root, None) == ([], 1)

    old_a, new_a = "https://example.org/a", "https://web.archive.org/web/20250501000000/https://example.org/a"
    old_b, new_b = "https://example.org/b", "https://web.archive.org/web/20250501000000/https://example.org/b"
    pairs_both = {(old_a, new_a), (old_b, new_b)}
    prior_html = json.dumps({"published": True, "sources": [{"body": [f'<a href="{old_a}">A</a> <a href="{old_b}">B</a>']}]}).encode()
    after_html = json.dumps({"published": True, "sources": [{"body": [f'<a href="{new_a}">A</a> <a href="{new_b}">B</a>']}]}).encode()
    assert versions._link_only_source("bio/story", prior_html, after_html, pairs_both) is True
    url_field_before = json.dumps({"published": True, "url": old_a}).encode()
    url_field_after = json.dumps({"published": True, "url": new_a}).encode()
    assert versions._link_only_source("bio/story", url_field_before, url_field_after, {(old_a, new_a)}) is False
    md_prior = json.dumps({"published": True, "sources": [{"body": [f"[label]({old_a})"]}]}).encode()
    md_after = json.dumps({"published": True, "sources": [{"body": [f"[label]({new_a})"]}]}).encode()
    assert versions._link_only_source("bio/story", md_prior, md_after, {(old_a, new_a)}) is False
    ts_before = f"export const p = 'See [museum]({old_a}).';\n".encode()
    ts_after = f"export const p = 'See [museum]({new_a}).';\n".encode()
    assert versions._link_only_source("a1/lesson-01", ts_before, ts_after, {(old_a, new_a)}) is True


def _a1_lesson_01_fixture(root: Path, *, promoted: bool = False) -> tuple[Path, Path, str, dict[str, str] | None, str]:
    """Copy real a1/lesson-01 inputs into an isolated 0.9 or bound 1.0 git fixture."""
    page = "a1/lesson-01"
    lesson_rel = Path("site/src/data/a1/lessons/lesson-01/lesson.ts")
    for rel in (
        lesson_rel,
        versions.teacher.record_path(page).relative_to(versions.ROOT),
        versions.teacher.workflow_path_for_page(page).relative_to(versions.ROOT),
        Path("plans/a1-course/lessons.tsv"),
        Path("plans/a1-course/lessons/lesson-01/receipt.json"),
        Path("plans/teacher-reads/live-checks/a1/lesson-01.json"),
    ):
        src = versions.ROOT / rel
        if src.is_file():
            _write(root / rel, src.read_text(encoding="utf-8"))
    for shared in (
        "site/src/trail-post/shell/TrailPostShell.astro",
        "site/src/trail-post/frame/TrailPostA1Frame.astro",
    ):
        _write(root / shared, "{}")
    _write(versions.teacher.waiting_path(root), "{}")
    base_sha = versions.fingerprint(root, page)
    base_bundle, _ = versions._snapshot(root, page)
    idx_file = root / versions.INDEX / page / "index.json"
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-26",
                "change": "First lesson edition.",
                "sha256": base_sha,
            },
            "kept": [],
        }),
    )
    base_commit = _commit(root, "Initial A1 lesson-01 0.9", "2026-12-26")
    if not promoted:
        return root / lesson_rel, idx_file, base_sha, None, base_commit
    proof_block = {
        "head": base_commit,
        "sha256": "b" * 64,
        "inputs_sha256": versions._binding(base_bundle),
    }
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "1.0",
                "date": "2026-12-26",
                "change": "First release.",
                "sha256": base_sha,
                "proof": proof_block,
            },
            "kept": [],
        }),
    )
    v1_commit = _commit(root, "Promote A1 lesson-01 1.0", "2026-12-26")
    return root / lesson_rel, idx_file, base_sha, proof_block, v1_commit


@pytest.mark.parametrize("promoted", [False, True])
def test_link_repair_refuses_a1_metro_caption_https_to_http_and_accepts_https_archive(
    tmp_path: Path, promoted: bool
) -> None:
    """Round 2 a1-caption-visible-text: PROSE_MARK requires https and non-nested parens on A1 links."""
    page = "a1/lesson-01"
    old_url = "https://commons.wikimedia.org/wiki/File:Kiev_metro_-_metro_sign.jpg"
    http_url = "http://commons.wikimedia.org/wiki/File:Kiev_metro_-_metro_sign.jpg"
    nested_url = "https://commons.wikimedia.org/wiki/File:Kiev_((metro)).jpg"
    archive_url = f"https://web.archive.org/web/20250501000000/{old_url}"
    source_file, idx_file, base_sha, proof_block, base_commit = _a1_lesson_01_fixture(tmp_path, promoted=promoted)
    original = source_file.read_text(encoding="utf-8")
    assert old_url in original

    def apply(new_url: str) -> None:
        _write(source_file, original.replace(old_url, new_url))
        new_sha = versions.fingerprint(tmp_path, page)
        selected: dict[str, object] = {
            "version": "1.0" if promoted else "0.9",
            "date": "2026-12-28",
            "change": "Updated metro sign photo link.",
            "sha256": new_sha,
        }
        if proof_block is not None:
            selected["proof"] = proof_block
        _write(idx_file, json.dumps({"schema": "page-versions.v1", "page": page, "selected": selected, "kept": []}))
        _write(
            tmp_path / versions.LINK_REPAIRS / f"{page}.json",
            json.dumps({
                "schema": "link-repairs.v1",
                "page": page,
                "repairs": [{
                    "date": "2026-12-28",
                    "before_sha256": base_sha,
                    "after_sha256": new_sha,
                    "links": [{"old": old_url, "new": new_url, "reason": "Updated photo address."}],
                }],
            }),
        )

    for bad_url in (http_url, nested_url):
        apply(bad_url)
        assert versions.check(tmp_path, base_commit)[0]
        if promoted:
            assert versions.check(tmp_path, None)[0]

    apply(archive_url)
    assert versions.check(tmp_path, base_commit) == ([], 1)
    assert versions.check(tmp_path, None) == ([], 1)


def test_link_repair_refuses_receipt_only_broken_chain_and_tampering_on_0_9(tmp_path: Path) -> None:
    """Round 2 receipt-only-broken-chain: any existing 0.9 receipt must parse, match the page and keep its prefix."""
    page = "bio/monomakh"
    old_url = "http://litopys.org.ua/litop/lit12.htm"
    new_url = "https://web.archive.org/web/20250501000000/http://litopys.org.ua/litop/lit12.htm"
    source_file, idx_file, base_sha, base_commit = _monomakh_0_9_fixture(tmp_path)

    _write(source_file, source_file.read_text(encoding="utf-8").replace(old_url, new_url))
    repaired_sha = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-28",
                "change": "Замінили посилання на літопис архівною копією.",
                "sha256": repaired_sha,
            },
            "kept": [],
        }),
    )
    entry = {
        "date": "2026-12-28",
        "before_sha256": base_sha,
        "after_sha256": repaired_sha,
        "links": [{"old": old_url, "new": new_url, "reason": "Archived chronicle link."}],
    }
    receipt_file = tmp_path / versions.LINK_REPAIRS / f"{page}.json"
    _write(receipt_file, json.dumps({"schema": "link-repairs.v1", "page": page, "repairs": [entry]}))
    assert versions.check(tmp_path, base_commit) == ([], 1)
    landed = _commit(tmp_path, "Landed 0.9 link repair", "2026-12-28")
    assert versions.check(tmp_path, landed, publication=True) == ([], 1)
    assert versions.check(tmp_path, None, publication=True) == ([], 1)

    # 1) Exact review input: receipt-only edit breaking the chain on a landed 0.9 page.
    _write(
        receipt_file,
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [
                {"date": "2026-12-27", "before_sha256": base_sha, "after_sha256": "c" * 64, "links": entry["links"]},
                {**entry, "before_sha256": "b" * 64},
            ],
        }),
    )
    assert versions.check(tmp_path, landed)[0]
    assert versions.check(tmp_path, landed, publication=True)[0]
    assert versions.check(tmp_path, None)[0]
    assert versions.check(tmp_path, None, publication=True)[0]

    # 2) Valid chain whose last digest no longer matches the 0.9 page digest.
    _write(
        receipt_file,
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [entry, {"date": "2026-12-28", "before_sha256": repaired_sha, "after_sha256": "d" * 64, "links": entry["links"]}],
        }),
    )
    assert versions.check(tmp_path, landed, publication=True)[0]
    assert versions.check(tmp_path, None)[0]

    # 3) Mutating an earlier entry or deleting the receipt fails against the landed base.
    _write(
        receipt_file,
        json.dumps({"schema": "link-repairs.v1", "page": page, "repairs": [{**entry, "before_sha256": "e" * 64}]}),
    )
    assert versions.check(tmp_path, landed, publication=True)[0]
    receipt_file.unlink()
    assert versions.check(tmp_path, landed, publication=True)[0]


@pytest.mark.parametrize("compact", [False, True])
def test_link_repair_refuses_reserialized_story_json(tmp_path: Path, compact: bool) -> None:
    """Round 2 story-source-reformat: raw JSON reformatting fails both page_versions and page_proof."""
    page = "bio/monomakh"
    old_url = "http://litopys.org.ua/litop/lit12.htm"
    new_url = "https://web.archive.org/web/20250501000000/http://litopys.org.ua/litop/lit12.htm"
    source_file, idx_file, base_sha, base_commit = _monomakh_0_9_fixture(tmp_path)

    updated = source_file.read_text(encoding="utf-8").replace(old_url, new_url)
    reserialized = (
        json.dumps(json.loads(updated), ensure_ascii=False, separators=(",", ":"))
        if compact
        else json.dumps(json.loads(updated), ensure_ascii=False, indent=2) + "\n"
    )
    assert reserialized != updated
    _write(source_file, reserialized)
    new_sha = versions.fingerprint(tmp_path, page)
    _write(
        idx_file,
        json.dumps({
            "schema": "page-versions.v1",
            "page": page,
            "selected": {
                "version": "0.9",
                "date": "2026-12-28",
                "change": "Замінили посилання на літопис архівною копією.",
                "sha256": new_sha,
            },
            "kept": [],
        }),
    )
    _write(
        tmp_path / versions.LINK_REPAIRS / f"{page}.json",
        json.dumps({
            "schema": "link-repairs.v1",
            "page": page,
            "repairs": [{
                "date": "2026-12-28",
                "before_sha256": base_sha,
                "after_sha256": new_sha,
                "links": [{"old": old_url, "new": new_url, "reason": "Archived chronicle link."}],
            }],
        }),
    )
    assert versions.check(tmp_path, base_commit)[0]


def test_link_repair_refuses_escaped_html_address_and_accepts_plain_address(tmp_path: Path) -> None:
    """Escaped &amp; in story HTML href is refused with the new-version explanation; a plain address passes."""
    page = "hist/kyiv-1240"
    amp_old = (
        "https://resource.history.org.ua/cgi-bin/eiu/history.exe"
        "?C21COM=S&amp;I21DBN=EIU&amp;P21DBN=EIU&amp;S21CNR=20"
        "&amp;S21COLORTERMS=0&amp;S21FMT=eiu_all&amp;S21P01=0&amp;S21P02=0"
        "&amp;S21P03=TRN%3D&amp;S21REF=10&amp;S21STN=1"
        "&amp;S21STR=kyjiv_shturm_batyjem_1240&amp;Z21ID="
    )
    amp_new = f"https://web.archive.org/web/20250501000000/{amp_old}"
    plain_old = "https://mdch.kyiv.ua/node/705"
    plain_new = f"https://web.archive.org/web/20250501000000/{plain_old}"

    def apply_repair(root: Path, old_url: str, new_url: str, expected_count: int) -> str:
        source_file, idx_file, base_sha, proof_block, v1_commit = _hist_1_0_fixture(root, "kyiv-1240")
        raw = source_file.read_text(encoding="utf-8")
        assert raw.count(old_url) == expected_count
        _write(source_file, raw.replace(old_url, new_url))
        new_sha = versions.fingerprint(root, page)
        _write(
            idx_file,
            json.dumps({
                "schema": "page-versions.v1",
                "page": page,
                "selected": {
                    "version": "1.0",
                    "date": "2026-12-29",
                    "change": "Уточнили опис і додали посилання на джерела.",
                    "sha256": new_sha,
                    "proof": proof_block,
                },
                "kept": [],
            }),
        )
        _write(
            root / versions.LINK_REPAIRS / f"{page}.json",
            json.dumps({
                "schema": "link-repairs.v1",
                "page": page,
                "repairs": [{
                    "date": "2026-12-29",
                    "before_sha256": base_sha,
                    "after_sha256": new_sha,
                    "links": [{"old": old_url, "new": new_url, "reason": "Archived history link."}],
                }],
            }),
        )
        return v1_commit

    amp_root = tmp_path / "kyiv_amp"
    amp_base = apply_repair(amp_root, amp_old, amp_new, 8)
    for base in (amp_base, None):
        errors, count = versions.check(amp_root, base)
        assert count == 1 and len(errors) == 1
        assert amp_old in errors[0]
        assert "&amp;" in errors[0]
        assert "new version of the page" in errors[0]
        assert "publisher" in errors[0]

    plain_root = tmp_path / "kyiv_plain"
    plain_base = apply_repair(plain_root, plain_old, plain_new, 3)
    assert versions.check(plain_root, plain_base) == ([], 1)
    assert versions.check(plain_root, None) == ([], 1)


def test_link_repair_agrees_with_publisher_source_functions_for_every_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-03: catches link-repair agreement drift against lu_machinery.ops.page_proof (refuse_kyiv_escaped_amp checks page_versions only during the &amp; transition)."""
    from contextlib import contextmanager

    from lu_machinery.ops import page_proof, page_state

    def _story_html_strings(obj: object) -> list[str]:
        if isinstance(obj, dict):
            return [s for v in obj.values() for s in _story_html_strings(v)]
        if isinstance(obj, list):
            return [s for v in obj for s in _story_html_strings(v)]
        return [obj] if isinstance(obj, str) and "<a " in obj else []

    @contextmanager
    def fake_build(*_args: object, **_kwargs: object):
        yield tmp_path, tmp_path

    @contextmanager
    def story_html_build(built_page: str, base_r: object, cur_r: object, _get: object, _head: object):
        content_rel = versions._link_repair_content_path(built_page)
        pub_dist, new_dist = tmp_path / "built_pub" / built_page.replace("/", "_"), tmp_path / "built_new" / built_page.replace("/", "_")
        for dist, reader in ((pub_dist, base_r), (new_dist, cur_r)):
            raw = reader.raw(content_rel)  # type: ignore[attr-defined]
            assert raw is not None
            body = "".join(_story_html_strings(json.loads(raw.decode("utf-8"))))
            _write(dist / built_page / "index.html", f"<!doctype html><html><head><title>{built_page}</title></head><body><main>{body}</main></body></html>")
        yield pub_dist, new_dist

    def real_extract_in_process(
        built_page: str, public_dist: Path, new_dist: Path
    ) -> tuple[tuple[list[str], list[list[str]]], tuple[list[str], list[list[str]]]]:
        out = [
            versions.teacher._extract_html_main(
                versions.teacher.built_html_path(built_page, d),
                d,
                normalize_a1_index=(built_page == "a1/index"),
                force_dom=True,
            )
            for d in (public_dist, new_dist)
        ]
        return (list(out[0][0]), [list(r) for r in out[0][1]]), (list(out[1][0]), [list(r) for r in out[1][1]])

    def publisher_source_ok(root: Path, page: str, base_ref: str, *, real_built_compare: bool = False) -> bool:
        expected_pairs: list[tuple[str, str]] = []
        base_read, cur_read = versions._reader(root, base_ref), versions._reader(root)
        with monkeypatch.context() as mp:
            mp.setattr(page_proof, "product_root", lambda: root)
            mp.setattr(page_proof, "_check_link_answers", lambda _url: (True, "HTTP 200"))
            if real_built_compare:
                mp.setattr(page_proof, "_build_page_pair", story_html_build)
                mp.setattr(page_proof, "_extract_built_pages", real_extract_in_process)
            else:
                mp.setattr(page_proof, "_build_page_pair", fake_build)

                def capture_compare(_page: str, _pub: Path, _new: Path) -> list[tuple[str, str]]:
                    return list(expected_pairs)

                orig_compose = page_proof._composed_link_changes

                def track_compose(entries: list[dict[str, object]]) -> set[tuple[str, str]]:
                    pairs = orig_compose(entries)
                    expected_pairs[:] = sorted(pairs)
                    return pairs

                mp.setattr(page_proof, "_composed_link_changes", track_compose)
                mp.setattr(page_proof, "compare_built_pages", capture_compare)
            try:
                rows = page_proof.link_only_repair(page, cur_read, base_read, None, None)
            except page_state.Invalid:
                return False
            return any(r.step == "link_repair" and r.code == 0 for r in rows)

    mono_old = "http://litopys.org.ua/litop/lit12.htm"
    mono_new = "https://web.archive.org/web/20250501000000/http://litopys.org.ua/litop/lit12.htm"
    orsha_1 = "https://nmiu.org/events/online/460"
    orsha_1_new = "https://web.archive.org/web/20250501000000/https://nmiu.org/events/online/460"
    orsha_1_mid = "https://web.archive.org/web/20250502000000/https://nmiu.org/events/online/460"
    orsha_2 = "https://cyfrowe.mnw.pl/pl/zbiory/454411"
    orsha_2_new = "https://web.archive.org/web/20250501000000/https://cyfrowe.mnw.pl/pl/zbiory/454411"
    a1_old = "https://commons.wikimedia.org/wiki/File:Kiev_metro_-_metro_sign.jpg"
    a1_new = f"https://web.archive.org/web/20250501000000/{a1_old}"

    def make_mono(case: str, *, mutate_source: object = None) -> tuple[Path, Path, Path, str, str]:
        r = tmp_path / case
        src, idx, sha0, base = _monomakh_0_9_fixture(r, mutate_source=mutate_source)
        return r, src, idx, sha0, base

    def write_state(
        r: Path,
        page: str,
        idx: Path,
        version: str,
        date: str,
        sha: str,
        repairs: object,
        *,
        change: str = "Repaired link.",
        proof: dict[str, str] | None = None,
    ) -> None:
        sel: dict[str, object] = {"version": version, "date": date, "change": change, "sha256": sha}
        if proof is not None:
            sel["proof"] = proof
        _write(idx, json.dumps({"schema": "page-versions.v1", "page": page, "selected": sel, "kept": []}))
        _write(
            r / versions.LINK_REPAIRS / f"{page}.json",
            json.dumps({"schema": "link-repairs.v1", "page": page, "repairs": repairs}),
        )

    cases: list[tuple[str, Path, str, str, bool]] = []

    # Accepted cases
    r, src, idx, sha0, base = make_mono("accept_09")
    _write(src, src.read_text("utf-8").replace(mono_old, mono_new))
    sha1 = versions.fingerprint(r, "bio/monomakh")
    write_state(r, "bio/monomakh", idx, "0.9", "2026-12-28", sha1, [{"date": "2026-12-28", "before_sha256": sha0, "after_sha256": sha1, "links": [{"old": mono_old, "new": mono_new, "reason": "Dead."}]}])
    cases.append(("accept_09", r, "bio/monomakh", base, True))

    r, src, idx, sha0, base = make_mono("accept_unchanged_note")
    _write(src, src.read_text("utf-8").replace(mono_old, mono_new))
    sha1 = versions.fingerprint(r, "bio/monomakh")
    write_state(r, "bio/monomakh", idx, "0.9", "2026-12-28", sha1, [{"date": "2026-12-28", "before_sha256": sha0, "after_sha256": sha1, "links": [{"old": mono_old, "new": mono_new, "reason": "Dead."}]}], change="Додали дату й номер версії.")
    cases.append(("accept_unchanged_note", r, "bio/monomakh", base, True))

    r = tmp_path / "accept_10_two_repairs"
    src, idx, sha0, proof, base = _orsha_1_0_fixture(r)
    _write(src, src.read_text("utf-8").replace(orsha_1, orsha_1_new))
    sha1 = versions.fingerprint(r, "hist/orsha-1514")
    e1 = {"date": "2026-12-27", "before_sha256": sha0, "after_sha256": sha1, "links": [{"old": orsha_1, "new": orsha_1_new, "reason": "First."}]}
    write_state(r, "hist/orsha-1514", idx, "1.0", "2026-12-27", sha1, [e1], proof=proof)
    _commit(r, "First", "2026-12-27")
    _write(src, src.read_text("utf-8").replace(orsha_2, orsha_2_new))
    sha2 = versions.fingerprint(r, "hist/orsha-1514")
    e2 = {"date": "2026-12-28", "before_sha256": sha1, "after_sha256": sha2, "links": [{"old": orsha_2, "new": orsha_2_new, "reason": "Second."}]}
    write_state(r, "hist/orsha-1514", idx, "1.0", "2026-12-28", sha2, [e1, e2], proof=proof)
    cases.append(("accept_10_two_repairs", r, "hist/orsha-1514", base, True))

    r = tmp_path / "accept_10_chained_digest"
    src, idx, sha0, proof, base = _orsha_1_0_fixture(r)
    _write(src, src.read_text("utf-8").replace(orsha_1, orsha_1_new))
    sha1 = versions.fingerprint(r, "hist/orsha-1514")
    write_state(r, "hist/orsha-1514", idx, "1.0", "2026-12-28", sha1, [
        {"date": "2026-12-28", "before_sha256": sha0, "after_sha256": "a" * 64, "links": [{"old": orsha_1, "new": orsha_1_mid, "reason": "Mid."}]},
        {"date": "2026-12-28", "before_sha256": "a" * 64, "after_sha256": sha1, "links": [{"old": orsha_1_mid, "new": orsha_1_new, "reason": "Final."}]},
    ], proof=proof)
    cases.append(("accept_10_chained_digest", r, "hist/orsha-1514", base, True))

    r = tmp_path / "accept_a1_https"
    src, idx, sha0, _, base = _a1_lesson_01_fixture(r)
    _write(src, src.read_text("utf-8").replace(a1_old, a1_new))
    sha1 = versions.fingerprint(r, "a1/lesson-01")
    write_state(r, "a1/lesson-01", idx, "0.9", "2026-12-28", sha1, [{"date": "2026-12-28", "before_sha256": sha0, "after_sha256": sha1, "links": [{"old": a1_old, "new": a1_new, "reason": "Archived."}]}])
    cases.append(("accept_a1_https", r, "a1/lesson-01", base, True))

    # Refused cases (both page_versions and page_proof source functions refuse)
    for fault in ("changed_letter", "changed_link_text", "changed_proof", "date_mismatch", "reformat", "whats_new", "receipt_prefix"):
        r, src, idx, sha0, base = make_mono(f"refuse_{fault}")
        text = src.read_text("utf-8").replace(mono_old, mono_new)
        if fault == "changed_letter":
            text = text.replace("Махновець", "Махновєць", 1)
        elif fault == "changed_link_text":
            text = text.replace(f'href=\\"{mono_new}\\">Махновець</a>', f'href=\\"{mono_new}\\">Махновець!</a>', 1)
        elif fault == "reformat":
            text = json.dumps(json.loads(text), ensure_ascii=False, indent=2) + "\n"
        elif fault == "whats_new":
            data = json.loads(text)
            data["whats_new"] = {"en": "Changed."}
            text = json.dumps(data, ensure_ascii=False)
        _write(src, text)
        if fault == "changed_proof":
            _write(r / "plans/teacher-reads/bio/monomakh.json", "{}")
        sha1 = versions.fingerprint(r, "bio/monomakh")
        repairs = [{"date": "2026-12-28", "before_sha256": sha0, "after_sha256": sha1, "links": [{"old": mono_old, "new": mono_new, "reason": "Dead."}]}]
        if fault == "receipt_prefix":
            repairs.insert(0, {"date": "2026-12-27", "before_sha256": "a" * 64, "after_sha256": sha0, "links": [{"old": "https://example.org/x", "new": "https://web.archive.org/web/20250501000000/https://example.org/x", "reason": "Prefix."}]})
        ed_date = "2026-12-27" if fault == "date_mismatch" else "2026-12-28"
        write_state(r, "bio/monomakh", idx, "0.9", ed_date, sha1, repairs)
        cases.append((f"refuse_{fault}", r, "bio/monomakh", base, False))

    r, src, idx, sha0, base = make_mono("refuse_receipt_only_broken")
    _write(src, src.read_text("utf-8").replace(mono_old, mono_new))
    sha1 = versions.fingerprint(r, "bio/monomakh")
    good_entry = {"date": "2026-12-28", "before_sha256": sha0, "after_sha256": sha1, "links": [{"old": mono_old, "new": mono_new, "reason": "Dead."}]}
    write_state(r, "bio/monomakh", idx, "0.9", "2026-12-28", sha1, [good_entry])
    landed = _commit(r, "Landed", "2026-12-28")
    _write(r / versions.LINK_REPAIRS / "bio/monomakh.json", json.dumps({"schema": "link-repairs.v1", "page": "bio/monomakh", "repairs": [
        {"date": "2026-12-27", "before_sha256": sha0, "after_sha256": "c" * 64, "links": good_entry["links"]},
        {**good_entry, "before_sha256": "b" * 64},
    ]}))
    cases.append(("refuse_receipt_only_broken", r, "bio/monomakh", landed, False))

    r = tmp_path / "refuse_inside_link"
    entry_path, idx_file, sha0, proof, base = _link_repair_fixture(r)
    _write(entry_path, entry_path.read_text("utf-8").replace("https://learn-ukrainian.github.io/bio/before/", "https://learn-ukrainian.github.io/bio/other/"))
    sha1 = versions.fingerprint(r, "bio/story")
    write_state(r, "bio/story", idx_file, "1.0", "2026-12-28", sha1, [{"date": "2026-12-28", "before_sha256": sha0, "after_sha256": sha1, "links": [{"old": "https://learn-ukrainian.github.io/bio/before/", "new": "https://learn-ukrainian.github.io/bio/other/", "reason": "Inside."}]}], proof=proof)
    cases.append(("refuse_inside_link", r, "bio/story", base, False))

    for name, case_root, page, base_ref, expected_ok in cases:
        pv_ok = not versions.check(case_root, base_ref)[0]
        pub_ok = publisher_source_ok(case_root, page, base_ref)
        assert pv_ok is expected_ok, f"{name}: page_versions got {pv_ok}, expected {expected_ok}"
        assert pub_ok is expected_ok, f"{name}: page_proof got {pub_ok}, expected {expected_ok}"

    # Real built-page link comparison cases on hist/kyiv-1240: plain URL is checked against both, while
    # refuse_kyiv_escaped_amp checks only page_versions because page_proof is being repaired to accept encoded
    # &amp; (agentic-machinery/machinery#3170) and can be made strict again once that release is in use.
    kyiv_amp_old = (
        "https://resource.history.org.ua/cgi-bin/eiu/history.exe"
        "?C21COM=S&amp;I21DBN=EIU&amp;P21DBN=EIU&amp;S21CNR=20"
        "&amp;S21COLORTERMS=0&amp;S21FMT=eiu_all&amp;S21P01=0&amp;S21P02=0"
        "&amp;S21P03=TRN%3D&amp;S21REF=10&amp;S21STN=1"
        "&amp;S21STR=kyjiv_shturm_batyjem_1240&amp;Z21ID="
    )
    kyiv_plain_old = "https://mdch.kyiv.ua/node/705"
    for name, old_url, expected_ok, check_publisher in (
        ("refuse_kyiv_escaped_amp", kyiv_amp_old, False, False),
        ("accept_kyiv_plain_url", kyiv_plain_old, True, True),
    ):
        new_url = f"https://web.archive.org/web/20250501000000/{old_url}"
        r = tmp_path / name
        src, idx, sha0, proof, base = _hist_1_0_fixture(r, "kyiv-1240")
        _write(src, src.read_text("utf-8").replace(old_url, new_url))
        sha1 = versions.fingerprint(r, "hist/kyiv-1240")
        write_state(
            r,
            "hist/kyiv-1240",
            idx,
            "1.0",
            "2026-12-29",
            sha1,
            [{"date": "2026-12-29", "before_sha256": sha0, "after_sha256": sha1, "links": [{"old": old_url, "new": new_url, "reason": "Archived."}]}],
            proof=proof,
        )
        pv_ok = not versions.check(r, base)[0]
        assert pv_ok is expected_ok, f"{name}: page_versions got {pv_ok}, expected {expected_ok}"
        if check_publisher:
            pub_ok = publisher_source_ok(r, "hist/kyiv-1240", base, real_built_compare=True)
            assert pub_ok is expected_ok, f"{name}: page_proof got {pub_ok}, expected {expected_ok}"

    # Rendering-grammar cases: page_versions refuses up front; page_proof's DOM comparator refuses at build check.
    literal_before = f'<a href="{mono_old}">[source]({mono_old})</a>'
    literal_after = f'<a href="{mono_new}">[source]({mono_new})</a>'
    assert versions._link_only_source(
        "bio/monomakh",
        json.dumps({"published": True, "body": literal_before}).encode(),
        json.dumps({"published": True, "body": literal_after}).encode(),
        {(mono_old, mono_new)},
    ) is False
    with pytest.raises(page_state.Invalid):
        page_proof._diff_dom(
            page_proof._parse_built_html(f"<main>{literal_before}</main>"),
            page_proof._parse_built_html(f"<main>{literal_after}</main>"),
            [],
        )

    a1_http = "http://commons.wikimedia.org/wiki/File:Kiev_metro_-_metro_sign.jpg"
    assert versions._link_only_source(
        "a1/lesson-01",
        f"caption: '[Photo]({a1_old})'".encode(),
        f"caption: '[Photo]({a1_http})'".encode(),
        {(a1_old, a1_http)},
    ) is False
    with pytest.raises(page_state.Invalid):
        page_proof._diff_dom(
            page_proof._parse_built_html(f'<main><a href="{a1_old}">Photo</a></main>'),
            page_proof._parse_built_html(f"<main>[Photo]({a1_http})</main>"),
            [],
        )


LIFE = "bio/story"
OLD_SENTENCE, NEW_SENTENCE = "Вона полишила замок.", "Вона залишила замок."


def _receipt_entry(before: str, after: str, day: str = "2026-12-28", **more: object) -> dict:
    """One entry of a text repair, in the form that the publisher reads."""
    run = {"task": "compare-story", "sha256": "e" * 64}
    sentence = {
        "old": OLD_SENTENCE,
        "new": NEW_SENTENCE,
        "point": {"place": "chapters 1", "issue": "Не те слово.", "quote": "полишила"},
        "authority": "Правопис 2019, § 1",
        "comparison": run,
        "reading": run,
    }
    return {"date": day, "before_sha256": before, "after_sha256": after, "sentences": [sentence | more]}


def repair_old_life(root: Path, fault: str | None = None, *, link_first: bool = False) -> str:
    """Commit an old public life, then repair one sentence with its receipt, with one fault. Return the base."""
    _write(root / "plans/workflow/life.json", (versions.ROOT / "plans/workflow/life.json").read_text())
    for shared in ("trail-post/shell/TrailPostShell.astro", "trail-post/shell/StoryReader.astro"):
        _write(root / "site/src" / shared, "{}")
    for shared in ("series", "people", "timeline"):
        _write(root / f"site/src/data/bio/{shared}.json", "{}")
    language = _write(root / f"site/src/data/language-checks/{LIFE}.json", '{"sha256": "old"}')
    folder = root / "site/src/data/bio/entries/story"
    picture = _write(folder / "zamok.webp", "picture")
    text = f"Князь їхав до міста. {OLD_SENTENCE} Він мовчав."

    def write_page(text: str) -> str:
        story = {"published": True, "title": "Князь", "chapters": [{"title": "Замок", "paragraphs": [{"n": 1, "text": [text]}]}]}
        _write(folder / "entry.json", json.dumps(story, ensure_ascii=False))
        waiting = {} if fault == "not_waiting" else {LIFE: versions.teacher.extract_page_content(LIFE, root=root).fingerprint}
        _write(versions.teacher.waiting_path(root), json.dumps(waiting))
        return versions.fingerprint(root, LIFE)

    before = write_page(text)
    index = _record(root, LIFE)
    if link_first:
        link = {"old": "https://example.org/a", "new": "https://example.org/b", "reason": "The address is dead."}
        entry = {"date": "2026-12-25", "before_sha256": "a" * 64, "after_sha256": before, "links": [link]}
        receipt = {"schema": "link-repairs.v1", "page": LIFE, "repairs": [entry]}
        _write(root / f"plans/link-repairs/{LIFE}.json", json.dumps(receipt))
    base = _commit(root, "An old public life", "2026-12-26")

    text = text.replace(OLD_SENTENCE, NEW_SENTENCE)
    if fault == "unlisted_sentence":
        text = text.replace("Він мовчав.", "Він говорив.")
    if fault == "other_file":
        picture.write_text("another picture", encoding="utf-8")
    if fault == "language_record":
        language.write_text('{"sha256": "new"}', encoding="utf-8")
    after = write_page(text)
    data = json.loads(index.read_text(encoding="utf-8"))
    data["selected"] |= {"date": "2026-12-28", "change": "Виправили слово.", "sha256": after}
    if fault == "history":
        data["kept"] = [data["selected"] | {"state": "waiting", "sha256": "d" * 64}]
    index.write_text(json.dumps(data), encoding="utf-8")
    entries = [_receipt_entry(before, after, "2026-12-27" if fault == "other_date" else "2026-12-28")]
    if fault == "other_digest":
        entries[0]["before_sha256"] = "c" * 64
    if fault == "two_entries":
        entries = [_receipt_entry(before, "c" * 64), _receipt_entry("c" * 64, after)]
    page = "bio/other" if fault == "other_page" else LIFE
    if fault != "no_receipt":
        _write(root / f"plans/text-repairs/{LIFE}.json", json.dumps({"schema": "text-repairs.v1", "page": page, "repairs": entries}))
    return base


def test_text_repair_keeps_the_version_of_an_old_life(tmp_path: Path) -> None:
    """Defect class: a proven repair of one sentence needs a new edition, now or after it has landed."""
    base = repair_old_life(tmp_path)
    assert versions.check(tmp_path, base) == ([], 1)
    _commit(tmp_path, "Repair one sentence", "2026-12-28")
    assert versions.check(tmp_path, "HEAD", publication=True) == ([], 1)


@pytest.mark.parametrize(
    ("fault", "reason"),
    [
        ("no_receipt", "previous edition missing"),
        ("unlisted_sentence", "«Він мовчав.» changed on the page and the receipt does not list it"),
        ("other_page", "wrong text repair schema or page"),
        ("two_entries", "exactly one entry"),
        ("other_digest", "does not lead from the page on the base"),
        ("other_date", "takes the date of its entry"),
        ("history", "keeps the version and its history"),
        ("not_waiting", "only for a life in before-check.json"),
        ("other_file", "changes no picture"),
        ("language_record", "changes no picture, link receipt or other proof"),
    ],
)
def test_text_repair_refuses_everything_its_receipt_does_not_cover(tmp_path: Path, fault: str, reason: str) -> None:
    """Defect class: a page keeps its version although more changed than the sentences of its own newest entry."""
    errors, _ = versions.check(tmp_path, repair_old_life(tmp_path, fault))
    assert len(errors) == 1 and reason in errors[0], errors


def test_text_repair_receipt_cannot_change_after_it_landed(tmp_path: Path) -> None:
    """Defect class: the record of a landed repair is rewritten or removed without a repair."""
    repair_old_life(tmp_path)
    base = _commit(tmp_path, "Repair one sentence", "2026-12-28")
    receipt = tmp_path / f"plans/text-repairs/{LIFE}.json"
    receipt.write_text(receipt.read_text(encoding="utf-8").replace("compare-story", "compare-other"), encoding="utf-8")
    assert "text repair receipt changed" in versions.check(tmp_path, base)[0][0]
    receipt.unlink()
    assert "text repair receipt changed" in versions.check(tmp_path, base)[0][0]


def test_link_repair_receipt_stays_valid_after_a_text_repair(tmp_path: Path) -> None:
    """Defect class: a page whose link was repaired first can never have a sentence repaired."""
    base = repair_old_life(tmp_path, link_first=True)
    assert versions.check(tmp_path, base) == ([], 1)


_JUDGE = """
import { addCheck, problems, readerText } from './site/scripts/source-check.mjs';
import { readFileSync } from 'node:fs';
const compared = (page) => ['gpt-6-2-sol', 'gemini-4-neon'].reduce((record, checker) => addCheck(record, {
  page, checker, wrote: ['claude-opus-5-6'], date: '2026-12-24',
  answers: readerText(page).map(({ id }) => ({ id, verdict: 'ok', source: 'x', words: 'x' })),
}), { page: 'bio/story' });
console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(([before, after, receipt]) =>
  problems('bio/story', after, compared(before), [undefined, receipt]).length === 0)));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_the_source_check_reads_a_text_receipt_as_the_publisher_does() -> None:
    """Defect class: the JavaScript check has its own rules for receipts and sentences, and they drift from the publisher's."""
    from lu_machinery.ops import page_proof, page_state

    old, new = "Він приїхав.", "Він прибув."
    good = {"schema": "text-repairs.v1", "page": LIFE, "repairs": [_receipt_entry("a" * 64, "b" * 64, old=old, new=new)]}
    cases = []

    def add(name: str, story: dict, receipt: dict = good) -> None:
        after = json.loads(json.dumps(story).replace(json.dumps(old)[1:-1], json.dumps(new)[1:-1]))
        cases.append((name, story, after, receipt))

    for word in sorted(page_proof._ABBREVIATIONS | {"замок", "1528", "р"}):
        add(f"after «{word}.»", {"witness": [f"<p>Літопис, {word}. {old}</p>"]})
    for field in sorted(page_proof._REPAIRED_FIELDS | {"opening", "person", "media"}):
        add(f"field {field}", {field: f"<p>{old}</p>" if field == "sentence" else [{"note": f"<p>{old}</p>"}]})
    for field in ("title", "number", "heading", "alt", "file", "text"):
        add(f"field {field} of a chapter", {"witness": [{field: old, "note": "Хан чекав."}]})
    for tag in sorted(page_proof._INLINE_TAGS - {"#hidden"} | {"p", "li", "td", "th", "h2", "h3", "h4", "summary", "blockquote"}):
        add(f"<{tag}>", {"witness": [f"<div>Хан чекав. <{tag}>{old}</{tag}></div>"]})
        add(f"<{tag}> before it", {"witness": [f"<div><{tag}>Хан чекав, </{tag}>{old}</div>"]})

    add("a line of a verse", {"witness": [f"<p><span>Хан чекав.</span><span>{old}</span></p>"]})
    add("the bold name of a link", {"witness": [f'<li><a href="#x"><b>Хан чекав</b><span>{old}</span></a></li>']})

    def without(path: tuple[str | int, ...]) -> dict:
        receipt = copy.deepcopy(good)
        node = receipt
        for key in path[:-1]:
            node = node[key]
        del node[path[-1]]
        return receipt

    entry, sentence = good["repairs"][0], good["repairs"][0]["sentences"][0]
    story = {"witness": [f"<p>{old}</p>"]}
    paths = [(key,) for key in good] + [("repairs", 0, key) for key in entry]
    paths += [("repairs", 0, "sentences", 0, key) for key in sentence]
    paths += [("repairs", 0, "sentences", 0, run, key) for run in ("comparison", "reading") for key in ("task", "sha256")]
    paths += [("repairs", 0, "sentences", 0, "point", key) for key in ("place", "issue", "quote")]
    for path in paths:
        add(f"receipt without {path}", story, without(path))

    def publishes(before: dict, after: dict, receipt: dict) -> bool:
        try:
            entries = page_proof.parse_text_repairs(LIFE, json.dumps(receipt).encode())
            pairs = {item["old"]: item["new"] for item in entries[-1]["sentences"]}
            page_proof._verify_story_text(json.dumps(before).encode(), json.dumps(after).encode(), pairs)
        except page_state.Invalid:
            return False
        return True

    done = subprocess.run(
        ["node", "--input-type=module", "-e", _JUDGE],
        input=json.dumps([case[1:] for case in cases]), cwd=versions.ROOT, capture_output=True, text=True, timeout=60, check=False,
    )
    assert done.returncode == 0, done.stderr
    here = dict(zip((case[0] for case in cases), json.loads(done.stdout), strict=True))
    there = {name: publishes(*case) for name, *case in cases}
    assert set(there.values()) == {True, False}
    assert here == there


def test_publisher_and_site_keep_the_same_life_proofs_for_restore() -> None:
    """Missing a source pack or an old receipt makes an exact edition impossible to restore."""
    from lu_machinery.ops import page_proof

    def read(name: str) -> dict:
        return json.loads((versions.ROOT / name).read_bytes())

    files, shared = page_proof._story_paths("bio", "story", read)
    proofs, common = versions._proofs(versions.ROOT, "bio/story")
    assert set(map(str, proofs)) == files
    assert set(map(str, common)) == shared
    for step in versions.teacher.legacy_life_steps():
        path = step["proof"].get("path")
        if path and step["id"] != "version" and path.startswith("plans/"):
            assert path.format(slug="story") in files
