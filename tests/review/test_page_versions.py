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
