"""Train/eval boundary of UA-GEC: committed split manifest, gate refusals, legacy quarantine (#9608, #9602).

All corpus rows here are synthetic. The committed manifest holds ids, digests and counts only.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from scripts.projects.open_model_data import (
    train_and_eval_real_model,
    v4_decolonization_reasoning,
    v4_format_decolonization,
)
from scripts.projects.open_model_data.paths import REGISTRY_OPEN_MODEL_DATA_DIR, QuarantinedArtifactError
from scripts.projects.open_model_data.review_build.components.ua_gec_split import (
    COMPATIBILITY,
    CORPUS,
    LAYERS,
    boundary_manifest_bytes,
    exclusion,
    split_manifest,
)
from scripts.projects.open_model_data.review_build.contract import Candidate, Citation
from scripts.projects.open_model_data.review_build.errors import BuildError
from scripts.projects.open_model_data.review_build.roles import (
    SourceRoles,
    load_split_manifest,
    sentence_hash,
    verify_split_manifest,
)

MANIFEST = REGISTRY_OPEN_MODEL_DATA_DIR / "splits/ua_gec_split_manifest_v1.json"
PAIRS = (("train", "dev"), ("train", "test"), ("dev", "test"))
FILES = {"data/SYNTHETIC": "0" * 64}


def make_row(author: int, document: int, layer: str, text: str, split: str = "train") -> dict[str, Any]:
    return {
        "row_key": f"file={layer}/{document:04}.ann;sentence=0",
        "table": f"data/{layer}",
        "source_id": "ua_gec",
        "split": split,
        "document": f"{document:04}",
        "author": f"{author:08x}",
        "layer": layer,
        "is_sensitive": 0,
        "sentence_index": 0,
        "source_sentence": text,
        "edits": ["F/Calque"],
    }


@pytest.fixture
def rows() -> list[dict[str, Any]]:
    """Twenty train authors and one test author, one document each, in both layers."""
    found = []
    for layer in LAYERS:
        found += [make_row(i, i, layer, f"SYNTHETIC learner sentence {i}.") for i in range(20)]
        found.append(make_row(99, 99, layer, "SYNTHETIC ruler sentence.", split="test"))
    return found


class RowReader:
    """The two reads SourceRoles makes, over in-memory rows."""

    def __init__(self, rows: list[dict[str, Any]]):
        self.rows = rows

    def all_rows(self, store: str, table: str) -> list[dict[str, Any]]:
        assert (store, table) == (CORPUS["store"], CORPUS["table"])
        return self.rows

    def row(self, citation: Citation) -> dict[str, Any]:
        return next(r for r in self.rows if (r["table"], r["row_key"]) == (citation.table, citation.row_key))


def check(rows: list[dict[str, Any]], row: dict[str, Any]) -> None:
    """Put one row through the gate's source-role check as an accepted citation."""
    roles = SourceRoles(RowReader(rows), COMPATIBILITY, CORPUS)  # type: ignore[arg-type]
    citation = Citation("ua_gec", "ua-gec", row["table"], row["row_key"], "source", "SYNTHETIC", "0" * 64)
    roles.check(citation, Candidate("C1", "u", "accepted", "ok", (), "op", (), (), (), ()), set())


def dev_document(rows: list[dict[str, Any]]) -> str:
    return min(split_manifest(rows).dev_documents)


def train_row(rows: list[dict[str, Any]], layer: str) -> dict[str, Any]:
    dev = split_manifest(rows).dev_documents
    return next(r for r in rows if r["layer"] == layer and r["split"] == "train" and r["document"] not in dev)


# AC1 — the committed manifest.


def strings(value: object) -> Iterator[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value


def test_committed_manifest_holds_no_sentence() -> None:
    found = list(strings(load_split_manifest(MANIFEST)))
    assert found
    assert [s for s in found if not s.isascii() or any(c.isspace() for c in s)] == []


def test_committed_manifest_splits_are_disjoint_and_cover_the_corpus() -> None:
    manifest = load_split_manifest(MANIFEST)
    for kind in ("authors", "documents"):
        for left, right in PAIRS:
            assert set(manifest[f"{left}_{kind}"]).isdisjoint(manifest[f"{right}_{kind}"]), (kind, left, right)
    # The official denominators of issue #9608: 1,706 train and 166 test documents, in both layers.
    assert set(manifest["layers"]) == set(LAYERS)
    for counts in (manifest["counts"], *manifest["layers"].values()):
        assert counts["train_documents"] + counts["dev_documents"] == 1706
        assert counts["test_documents"] == 166


def test_generator_is_deterministic_and_agrees_with_the_gate(rows: list[dict[str, Any]]) -> None:
    raw = boundary_manifest_bytes(rows, FILES)
    assert raw == boundary_manifest_bytes(rows[::-1], FILES)
    manifest = json.loads(raw)
    roles = SourceRoles(RowReader(rows), COMPATIBILITY, CORPUS)  # type: ignore[arg-type]
    for key in ("dev_authors", "dev_documents", "dev_hashes", "test_hashes"):
        assert set(manifest[key]) == getattr(roles, key), key
    assert manifest["counts"]["dev_overlap_positions"] == manifest["counts"]["test_overlap_positions"] == 0


def test_generator_counts_repeats_of_each_ruler(rows: list[dict[str, Any]]) -> None:
    dev_text = next(r["source_sentence"] for r in rows if r["document"] == dev_document(rows))
    train_row(rows, "gec-only")["source_sentence"] = dev_text
    train_row(rows, "gec-fluency")["source_sentence"] = "SYNTHETIC ruler sentence."
    manifest = json.loads(boundary_manifest_bytes(rows, FILES))
    measured = {
        layer: (c["dev_overlap_positions"], c["test_overlap_positions"]) for layer, c in manifest["layers"].items()
    }
    assert measured == {"gec-only": (1, 0), "gec-fluency": (0, 1)}


Mutation = Callable[[dict[str, Any]], object]


@pytest.mark.parametrize(
    "mutate,code",
    [
        # "z" sorts after every digest, so only the string pattern can refuse it.
        (lambda m: m["dev_hashes"].append("z SYNTHETIC raw sentence"), "split_manifest_schema"),
        (lambda m: m.update(note="SYNTHETIC raw sentence"), "split_manifest_schema"),
        (lambda m: m["upstream"].update(commit="SYNTHETIC raw sentence"), "split_manifest_schema"),
        (lambda m: m.update(dev_hashes=[]), "split_manifest_schema"),
        (lambda m: m.update(test_hashes=[]), "split_manifest_schema"),
        (lambda m: m["test_documents"].append(m["test_documents"][0]), "split_manifest_schema"),
        (lambda m: m.update(dev_authors=m["train_authors"]), "split_manifest_overlap"),
        (lambda m: m.update(test_authors=m["train_authors"]), "split_manifest_overlap"),
        (lambda m: m.update(dev_documents=m["test_documents"]), "split_manifest_overlap"),
        (lambda m: m.update(test_documents=m["train_documents"]), "split_manifest_overlap"),
        (lambda m: m["dev_hashes"].pop(), "split_manifest_counts"),
        (lambda m: m["layers"].pop("gec-fluency"), "split_manifest_counts"),
        (lambda m: m["layers"]["gec-only"].update(dev_documents=0), "split_manifest_counts"),
    ],
)
def test_manifest_verifier_refuses_broken_invariants(rows: list[dict[str, Any]], mutate: Mutation, code: str) -> None:
    manifest = json.loads(boundary_manifest_bytes(rows, FILES))
    assert verify_split_manifest(manifest) is manifest
    mutate(manifest)
    with pytest.raises(BuildError) as refusal:
        verify_split_manifest(manifest)
    assert refusal.value.code == code


def test_missing_or_damaged_manifest_is_refused(tmp_path: Path) -> None:
    damaged = tmp_path / "manifest.json"
    damaged.write_bytes(MANIFEST.read_bytes()[:-100])
    for path in (damaged, tmp_path / "absent.json"):
        with pytest.raises(BuildError, match="split_manifest_unreadable"):
            load_split_manifest(path)


# AC2 — injected evaluation rows are refused; clean rows pass.


@pytest.mark.parametrize("layer", LAYERS)
def test_boundary_admits_clean_train_row(rows: list[dict[str, Any]], layer: str) -> None:
    check(rows, train_row(rows, layer))


@pytest.mark.parametrize("layer", LAYERS)
def test_boundary_refuses_final_test_split_row(rows: list[dict[str, Any]], layer: str) -> None:
    """The official test partition is the final UA-GEC ruler."""
    with pytest.raises(BuildError, match="test_source"):
        check(rows, next(r for r in rows if r["split"] == "test" and r["layer"] == layer))


@pytest.mark.parametrize("layer", LAYERS)
def test_boundary_refuses_dev_document_row(rows: list[dict[str, Any]], layer: str) -> None:
    dev = dev_document(rows)
    with pytest.raises(BuildError, match="dev_source"):
        check(rows, next(r for r in rows if r["document"] == dev and r["layer"] == layer))


@pytest.mark.parametrize("layer", LAYERS)
@pytest.mark.parametrize("ruler", ["test", "dev", "dev_fluency_only"])
def test_boundary_refuses_train_row_repeating_a_ruler_sentence(
    rows: list[dict[str, Any]], ruler: str, layer: str
) -> None:
    text = "SYNTHETIC repeated ruler sentence."
    if ruler == "dev_fluency_only":
        # A document the author has in the other layer only is still dev.
        author = int(min(split_manifest(rows).dev_authors), 16)
        rows.append(make_row(author, 50, "gec-fluency", text))
    else:
        dev = dev_document(rows)
        source = next(r for r in rows if (r["split"] == "test" if ruler == "test" else r["document"] == dev))
        source["source_sentence"] = text
    repeat = train_row(rows, layer)
    repeat["source_sentence"] = "  synthetic REPEATED\truler sentence. "
    assert sentence_hash(repeat["source_sentence"]) == sentence_hash(text)
    with pytest.raises(BuildError, match="ruler_overlap"):
        check(rows, repeat)


def test_extraction_excludes_exactly_what_the_gate_refuses(rows: list[dict[str, Any]]) -> None:
    """A row that extraction accepts and the gate refuses aborts the whole build."""
    train_row(rows, "gec-only")["source_sentence"] = next(
        r["source_sentence"] for r in rows if r["document"] == dev_document(rows)
    )
    train_row(rows, "gec-fluency")["source_sentence"] = "SYNTHETIC ruler sentence."
    splits = split_manifest(rows)
    reasons = set()
    for row in rows:
        try:
            check(rows, row)
            refused = None
        except BuildError as error:
            refused = error.code
        assert exclusion(row, splits) == refused, row["row_key"]
        reasons.add(refused)
    assert reasons == {None, "test_source", "dev_source", "ruler_overlap"}


# AC5 — #9602: the v4 miner reads ua_gec_errors without a partition filter, so its output must stay unusable.


def test_legacy_v4_output_cannot_reach_a_loader(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    written: list[Path] = []

    def record(**arguments: Any) -> dict[str, Any]:
        written.append(arguments["out_dir"])
        raise SystemExit(0)

    monkeypatch.setattr(v4_decolonization_reasoning, "generate_pipeline", record)
    monkeypatch.setattr(sys, "argv", ["v4_decolonization_reasoning"])
    with pytest.raises(SystemExit):
        v4_decolonization_reasoning.main()
    (out_dir,) = written
    with pytest.raises(QuarantinedArtifactError):
        v4_format_decolonization.format_consumer_datasets(out_dir, tmp_path / "consumer")
    shard = out_dir / "decolonization_trajectories_train_part001.jsonl"
    clean = tmp_path / "clean.jsonl"
    clean.write_text("{}\n", encoding="utf-8")
    files = ["--train-file", str(shard), "--heldout-file", str(clean), "--protection-file", str(clean)]
    monkeypatch.setattr(sys, "argv", ["train", *files, "--output-dir", str(tmp_path / "out")])
    with pytest.raises(QuarantinedArtifactError):
        train_and_eval_real_model.main()


def test_legacy_error_table_is_not_a_citable_source(rows: list[dict[str, Any]]) -> None:
    """ua_gec_errors mixes partitions; only the official reader's tables are admitted."""
    roles = SourceRoles(RowReader(rows), COMPATIBILITY, CORPUS)  # type: ignore[arg-type]
    citation = Citation("ua_gec", "sources.db", "ua_gec_errors", "id=1", "error", "SYNTHETIC", "0" * 64)
    with pytest.raises(BuildError, match="source_compatibility"):
        roles.check(citation, Candidate("C6a", "u", "accepted", "ok", (), "op", (), (), (), ()), set())
