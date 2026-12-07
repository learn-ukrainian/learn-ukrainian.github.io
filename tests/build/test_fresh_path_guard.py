import copy
import hashlib
import json
from pathlib import Path

import pytest
import yaml

from scripts.build.fresh import manifest, regeneration
from scripts.build.fresh.adapt import load_selection, selection_path
from scripts.build.fresh.path_guard import public_diagnostic
from scripts.curriculum.evidence import lock
from scripts.curriculum.learner_state.planned import PlannedState


def test_adapt_selection_refuses_unmapped_or_changed_source(tmp_path):
    """Defect class: unlocked, unlisted, drifted, or out-of-scope material reaches the adapt prompt."""
    relative = "curriculum/l2-uk-en/a1-v1/fixture/activities.yaml"
    pin = tmp_path / selection_path("fixture", 1)
    source = tmp_path / relative
    source.parent.mkdir(parents=True)
    original = b"workbook:\n- id: act-8\n  pairs:\n  - left: See it\n    right: Say it\n"
    source.write_bytes(original)
    digest = hashlib.sha256(original).hexdigest()
    selection = {
        "selection_schema": 1,
        "lesson": {"slug": "fixture", "position": 1, "n": 1},
        "prior": {"letters": [], "grammar": []},
        "files": {relative: digest},
        "blocks": [
            {"id": "pair", "path": relative, "target": {"activity": "a1"},
             "item": {"activity": "act-8", "field": "pairs", "n": 1}},
        ],
        "fixes": {},
    }
    learner = PlannedState("a1", 1, 1, (), {}, {}, {}, {}, 0)
    lesson = {"n": 1, "steps": [{"id": "s1", "kind": "teach"}], "activities": [{"id": "a1"}]}

    def load():
        return load_selection(tmp_path, "fixture", lesson, learner)

    with pytest.raises(ValueError, match="adapt_selection_unreadable"):
        load()
    lock.write(pin, json.dumps(selection).encode())
    block = load().blocks["pair"]
    assert (block.first_line, block.last_line, block.text) == (4, 5, "left: See it\n    right: Say it")
    pin.write_bytes(pin.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="adapt_selection_hash_mismatch"):
        load()
    lock.write(pin, json.dumps(selection).encode())
    source.write_bytes(original + b"\n")
    with pytest.raises(ValueError, match="adapt_source_hash_mismatch"):
        load()
    source.unlink()
    with pytest.raises(ValueError, match="adapt_source_unreadable"):
        load()
    other = tmp_path / "outside.yaml"
    other.write_bytes(original)
    source.symlink_to(other)
    with pytest.raises(ValueError, match="adapt_source_unreadable"):
        load()
    source.unlink()
    source.write_bytes(original)

    changed = copy.deepcopy(selection)
    changed["blocks"][0]["target"] = {"activity": "a2"}
    lock.write(pin, json.dumps(changed).encode())
    with pytest.raises(ValueError, match="adapt_block_unmapped"):
        load()
    changed["blocks"][0]["target"] = {"activity": "a1"}
    changed["files"] = {"curriculum/l2-uk-en/a1-v1/other/activities.yaml": digest}
    lock.write(pin, json.dumps(changed).encode())
    with pytest.raises(ValueError, match="adapt_source_unlisted"):
        load()
    for selected_path, reason in (
        ("curriculum/l2-uk-en/a1-v1/audit/activities.yaml", "adapt_source_forbidden"),
        ("curriculum/l2-uk-en/a1-v1/discovery/activities.yaml", "adapt_source_forbidden"),
        ("curriculum/l2-uk-en/a1-v1/../fixture/activities.yaml", "adapt_selection_invalid"),
        (str(other), "adapt_selection_invalid"),
    ):
        changed["files"] = {selected_path: digest}
        changed["blocks"][0]["path"] = selected_path
        lock.write(pin, json.dumps(changed).encode())
        with pytest.raises(ValueError, match=reason):
            load()


@pytest.mark.parametrize("root", [Path("/home/test/project"), Path("/tmp/project with spaces")])
def test_public_diagnostic_keeps_only_repository_relative_paths(root):
    message = f"failed: '{root}/curriculum/receipt.yaml', root={root}; external /home/other/receipt.yaml"
    result = public_diagnostic(message, root)
    assert result == "failed: './curriculum/receipt.yaml', root=.; external <external-path>"
    assert str(root) not in result and "/home/" not in result
    assert public_diagnostic(f"sibling {root}-other/file.yaml", root).startswith("sibling <external-path>")


def test_public_diagnostic_preserves_relative_paths_and_reason_codes():
    message = "receipt_span_alignment_failed: curriculum/receipt.yaml unit ('urok', 's1')"
    assert public_diagnostic(message, Path("/tmp/project")) == message


@pytest.mark.parametrize("scheme", ["https", "http", "HTTPS", "HTTP"])
@pytest.mark.parametrize("url_path", ["receipt.yaml?check=12#reason", "part;param/file", "part(one)/file", "part,two/file"])
def test_public_diagnostic_preserves_urls_while_sanitizing_paths(scheme, url_path):
    url = f"{scheme}://example.test/tmp/project/{url_path}"
    message = f"See '{url}'; missing /home/other/receipt.yaml and /tmp/project/receipt.yaml"
    assert public_diagnostic(message, Path("/tmp/project")) == (
        f"See '{url}'; missing <external-path> and ./receipt.yaml"
    )


@pytest.mark.parametrize("scheme", ["file", "FILE", "ftp", "custom+v1", "httpx"])
@pytest.mark.parametrize("location", ["/home/other/tasks/output.txt", "example.test/home/other/output.txt"])
def test_public_diagnostic_redacts_non_http_url_paths(scheme, location):
    message = f"saved to: {scheme}://{location}"
    assert public_diagnostic(message, Path("/tmp/project")) == f"saved to: {scheme}:<external-path>"


@pytest.mark.parametrize("layer", ["writer", "engine", "harness"])
def test_record_failure_sanitizes_reason_at_persistence_boundary(tmp_path, layer):
    path = tmp_path / "lesson-1.regeneration.yaml"
    reason = f"missing {regeneration.SCHEMA.parents[1]}/schemas/receipt.yaml; /home/other/task.result"
    failure = {"check": 1, "layer": layer, "reason": reason}
    doc = regeneration.record_failure(path, "sample", 1, failure, {})
    if layer == "harness":
        path = path.with_name("lesson-1.writer-harness.yaml")
        doc = regeneration.load_harness(path, "sample", 1)
        rows = doc["failures"]
    else:
        rows = doc["attempts"]
    expected = "missing ./schemas/receipt.yaml; <external-path>"
    assert rows[0]["reason"] == expected
    assert yaml.safe_load(path.read_text())["failures" if layer == "harness" else "attempts"][0]["reason"] == expected
    assert failure["reason"] == reason


def test_write_manifest_error_sanitizes_reason_at_persistence_boundary(tmp_path):
    reason = f"missing {manifest.SCHEMA.parents[1]}/schemas/receipt.yaml; /home/other/task.result"
    doc = manifest.write_manifest_error(tmp_path, 1, reason, "schemas/receipt.yaml", "2026-01-01T00:00:00Z")
    expected = "missing ./schemas/receipt.yaml; <external-path>"
    assert doc["reason"] == expected
    assert yaml.safe_load((tmp_path / "lesson-1.manifest-error.yaml").read_text())["reason"] == expected
