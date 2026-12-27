"""Guard for the Lesson Schema Drift gate (#5351).

The stored fingerprints of the activity config and the lesson contract must match
a recomputation. The components have no stored fingerprint (#14753): `contracts` in
ci.yml regenerates the whole schema and diffs it on every run, so a component
change that matters to the schema turns that gate red.

This test derives its expectations FROM the generator module, so moving or
adding an input without updating `generate_lesson_schema.py` fails pytest.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

_REPO_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(_REPO_ROOT))
from scripts.build import generate_lesson_schema as gen


def test_committed_lesson_schema_fingerprints_are_fresh() -> None:
    """Recompute the generator's input hashes (pure Python — no node
    extraction) and compare with the committed ``generated_from`` block.
    Mismatch == the exact drift the CI gate reds on (#5351)."""
    committed = yaml.safe_load(gen.OUTPUT_PATH.read_text(encoding="utf-8"))
    generated_from = committed["generated_from"]
    expected = {
        "config_tables_sha256": gen._hash_file(gen.CONFIG_TABLES_PATH),
        "lesson_contract_sha256": gen._hash_file(gen.LESSON_CONTRACT_PATH),
    }
    stale = {
        key: (generated_from.get(key), value)
        for key, value in expected.items()
        if generated_from.get(key) != value
    }
    assert not stale, (
        f"docs/lesson-schema.yaml is stale vs its inputs: {stale}. "
        "Run: .venv/bin/python scripts/build/generate_lesson_schema.py"
    )


def test_changes_of_two_components_merge_without_a_conflict(tmp_path, monkeypatch) -> None:
    """Fails when the generated file holds a line that every component change rewrites,
    such as a checksum over all components: two pull requests then always conflict (#14753)."""
    # The stand-in components hold their props as JSON, so the test needs no node.
    monkeypatch.setattr(
        gen,
        "extract_interfaces",
        lambda paths: {
            path.stem: {"interfaces": [{"name": f"{path.stem}Props", "props": json.loads(path.read_text())}]}
            for path in paths
        },
    )
    monkeypatch.setattr(gen, "PROJECT_ROOT", tmp_path)

    def generate(name: str, **new_props: str) -> Path:
        components = tmp_path / "components"
        components.mkdir(exist_ok=True)
        for component in ("Anagram", "Observe", "Quiz"):
            names = ["title", *([new_props[component]] if component in new_props else [])]
            props = [{"name": prop, "optional": False, "type": "string"} for prop in names]
            (components / f"{component}.tsx").write_text(json.dumps(props))
        output = tmp_path / f"{name}.yaml"
        gen.write_schema(gen.build_schema(components), output)
        return output

    base = generate("base")
    first = generate("first", Anagram="hint")
    second = generate("second", Quiz="answer")
    both = generate("both", Anagram="hint", Quiz="answer")

    merged = subprocess.run(
        ["git", "merge-file", "-p", str(first), str(base), str(second)],
        capture_output=True, check=False, text=True, timeout=30,
    )
    assert merged.returncode == 0, merged.stdout[:600]
    assert merged.stdout == both.read_text(encoding="utf-8")
