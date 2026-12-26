"""Publication checks for the three route families that display a version."""

import json
import subprocess
from pathlib import Path

import pytest

from scripts.review import page_versions as versions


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


def test_publication_requires_exact_publisher_result_and_every_required_step(tmp_path: Path) -> None:
    page = "bio/story"
    _public_story(tmp_path)
    workflow = json.loads((tmp_path / "plans/workflow/life.json").read_bytes())
    head = "b" * 40
    result = {
        "head": head,
        "steps": {s["id"]: "proved" for s in workflow["steps"] if s["required_for_publish"]},
        "verdict": "proved",
    }
    proof = versions.publication_proof(result, workflow, page, {}, {"page": page})
    assert proof["head"] == head
    for mutation in (
        {"steps": {}},
        {"head": "b"},
        {"verdict": "unknown"},
        {"unknown": True},
        {"steps": {**result["steps"], "teacher_read": "missing"}},
    ):
        with pytest.raises(ValueError):
            versions.publication_proof({**result, **mutation}, workflow, page, {}, {"page": page})


def test_ci_requires_result_binding_and_rejects_later_receipt_edits(tmp_path: Path) -> None:
    page = "bio/story"
    _public_story(tmp_path)
    index = tmp_path / versions.INDEX / page / "index.json"
    rec = _write(
        tmp_path / "plans/teacher-reads/bio/story.json",
        json.dumps(
            {
                "page": page,
                "verdicts": {"final_read": "https://github.com/unit/public/pull/42#issuecomment-1"},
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
    row["selected"]["proof"] = {"head": "b" * 40, "sha256": "a" * 64, "inputs_sha256": versions._canonical_sha(bundle)}
    _write(index, json.dumps(row))
    assert versions.check(tmp_path, "HEAD") == ([], 1)
    _write(rec, rec.read_text() + "\n")
    assert versions.check(tmp_path, "HEAD")[0]


def test_later_live_check_cannot_invalidate_earlier_publication_result(tmp_path: Path) -> None:
    _public_story(tmp_path)
    page = "bio/story"
    workflow = json.loads((tmp_path / "plans/workflow/life.json").read_bytes())
    result = {
        "head": "b" * 40,
        "steps": {s["id"]: "proved" for s in workflow["steps"] if s["required_for_publish"]},
        "verdict": "proved",
    }
    before, _ = versions._snapshot(tmp_path, page)
    _write(versions.teacher.live_check_path(page, tmp_path), '{"page":"bio/story"}')
    after, _ = versions._snapshot(tmp_path, page)
    assert versions.publication_proof(result, workflow, page, {}, before) == versions.publication_proof(
        result, workflow, page, {}, after
    )
