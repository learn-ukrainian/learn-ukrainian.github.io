"""Citation role admission derived from pinned rows, never candidate claims."""

import json
import math
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from .contract import Candidate, Citation, digest
from .errors import BuildError, require
from .snapshot import SnapshotReader


def sentence_hash(text: str) -> str:
    return digest(" ".join(unicodedata.normalize("NFC", text).casefold().split()).encode("utf-8"))


SPLIT_MANIFEST_SCHEMA = "ua-gec-split-manifest.v1"
# Every string a committed split manifest may hold matches one of these, so it cannot carry corpus text.
_SPLIT_LISTS = {
    "train_authors": r"[0-9a-f]{8}",
    "dev_authors": r"[0-9a-f]{8}",
    "test_authors": r"[0-9a-f]{8}",
    "train_documents": r"[0-9]{4}",
    "dev_documents": r"[0-9]{4}",
    "test_documents": r"[0-9]{4}",
    "dev_hashes": r"[0-9a-f]{64}",
    "test_hashes": r"[0-9a-f]{64}",
}
_SPLIT_UPSTREAM = {
    "repository": r"https://github\.com/grammarly/ua-gec",
    "commit": r"[0-9a-f]{40}",
    "files_sha256": r"[0-9a-f]{64}",
}
_SPLIT_DOCUMENTS = ("train_documents", "dev_documents", "test_documents")
_SPLIT_OVERLAPS = ("test_overlap_positions", "dev_overlap_positions")


def _is_count(value: object) -> bool:
    return type(value) is int and value >= 0


def verify_split_manifest(manifest: object) -> dict:
    """Return a text-free split manifest, or refuse it when a shape or disjointness rule fails."""
    code = "split_manifest_schema"
    if not isinstance(manifest, dict):
        raise BuildError(code)
    require(set(manifest) == {"schema", "upstream", "counts", "layers", *_SPLIT_LISTS}, code)
    require(manifest["schema"] == SPLIT_MANIFEST_SCHEMA, code)
    upstream, counts, layers = manifest["upstream"], manifest["counts"], manifest["layers"]
    require(isinstance(upstream, dict) and set(upstream) == {"file_count", *_SPLIT_UPSTREAM}, code)
    require(_is_count(upstream["file_count"]) and upstream["file_count"] > 0, code)
    for key, pattern in _SPLIT_UPSTREAM.items():
        require(isinstance(upstream[key], str) and re.fullmatch(pattern, upstream[key]) is not None, code)
    for key, pattern in _SPLIT_LISTS.items():
        items = manifest[key]
        require(isinstance(items, list) and bool(items), code)
        require(all(isinstance(i, str) and re.fullmatch(pattern, i) is not None for i in items), code)
        require(items == sorted(set(items)), code)
    for kind in ("authors", "documents"):
        for left, right in (("train", "dev"), ("train", "test"), ("dev", "test")):
            overlap = set(manifest[f"{left}_{kind}"]) & set(manifest[f"{right}_{kind}"])
            require(not overlap, "split_manifest_overlap")
    code = "split_manifest_counts"
    require(isinstance(counts, dict) and set(counts) == {*_SPLIT_LISTS, *_SPLIT_OVERLAPS}, code)
    require(all(_is_count(value) for value in counts.values()), code)
    require(all(counts[key] == len(manifest[key]) for key in _SPLIT_LISTS), code)
    require(isinstance(layers, dict) and set(layers) == {"gec-only", "gec-fluency"}, code)
    for layer in layers.values():
        require(isinstance(layer, dict) and set(layer) == {*_SPLIT_DOCUMENTS, *_SPLIT_OVERLAPS}, code)
        require(all(_is_count(layer[key]) and layer[key] <= counts[key] for key in layer), code)
        require(all(layer[key] > 0 for key in _SPLIT_DOCUMENTS), code)
    return manifest


def load_split_manifest(path: Path) -> dict:
    """Read and verify a committed split manifest; an unreadable file is a refusal, never an empty split."""
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BuildError("split_manifest_unreadable") from error
    return verify_split_manifest(manifest)


class SourceRoles:
    def __init__(self, reader: SnapshotReader, compatibility: list[dict], corpus: dict | None = None):
        self.reader = reader
        self.compatibility = {}
        for entry in compatibility:
            key = (entry["store"], entry["table"], entry["source_id"])
            require(key not in self.compatibility, "role_duplicate")
            require(entry["role"] in {"modern", "sum11", "ua_gec", "textbook", "forbidden"}, "role_spec")
            require(
                isinstance(entry.get("source_column"), str)
                and bool(entry["source_column"])
                and isinstance(entry.get("source_values"), list)
                and bool(entry["source_values"]),
                "role_spec",
            )
            self.compatibility[key] = entry
            sensitive = entry.get("sensitive", "is_sensitive" if entry["role"] == "ua_gec" else None)
            require(sensitive is None or (isinstance(sensitive, str) and bool(sensitive)), "role_spec")
            require(entry["role"] != "ua_gec" or sensitive is not None, "role_spec")
        self.dev_authors: set[str] = set()
        self.dev_documents: set[str] = set()
        self.test_hashes: set[str] = set()
        self.dev_hashes: set[str] = set()
        self.corpus = corpus
        if corpus:
            self._splits(corpus)

    def _splits(self, spec: dict) -> None:
        rows = self.reader.all_rows(spec["store"], spec["table"])
        documents = defaultdict(set)
        train_documents = set()
        for row in rows:
            if row[spec["split"]] == "test":
                self.test_hashes.add(sentence_hash(row[spec["text"]]))
            elif row[spec["split"]] == "train" and row[spec["layer"]] == "gec-only":
                document = str(row[spec["document"]])
                documents[str(row[spec["author"]])].add(document)
                train_documents.add(document)
        target = math.ceil(len(train_documents) / 10)
        for author in sorted(documents, key=lambda a: digest(("omd-rb1-dev" + a).encode())):
            if len(self.dev_documents) >= target:
                break
            self.dev_authors.add(author)
            self.dev_documents.update(documents[author])
        for row in rows:
            if str(row[spec["author"]]) in self.dev_authors:
                self.dev_documents.add(str(row[spec["document"]]))
        # Only now is the carve-out complete, documents of the other layer included.
        for row in rows:
            if str(row[spec["document"]]) in self.dev_documents:
                self.dev_hashes.add(sentence_hash(row[spec["text"]]))

    def check(self, citation: Citation, candidate: Candidate, bindings: set[str]) -> None:
        key = (citation.store, citation.table, citation.source_id)
        require(key in self.compatibility, "source_compatibility")
        spec = self.compatibility[key]
        row = self.reader.row(citation)
        require(
            spec["source_column"] in row and row[spec["source_column"]] in spec["source_values"], "source_compatibility"
        )
        source_file = str(row.get(spec.get("source_file", "source_file"), ""))
        require(
            not any(name.startswith("zno_") for name in (citation.source_id, source_file, citation.table)),
            "forbidden_source",
        )
        require(spec["role"] != "forbidden", "forbidden_source")
        sensitive = spec.get("sensitive", "is_sensitive" if spec["role"] == "ua_gec" else None)
        if sensitive is not None:
            require(sensitive in row and row[sensitive] in {0, "0", 1, "1"}, "sensitivity_unavailable")
            require(row[sensitive] not in {1, "1"}, "sensitive_source")
        require(spec["role"] != "sum11" and citation.source_id != "sum11", "sum11_role")
        if spec["role"] == "ua_gec":
            require(self.corpus is not None, "split_unavailable")
            split = row[spec["split"]]
            require(split == "train", "test_source")
            require(str(row[spec["document"]]) not in self.dev_documents, "dev_source")
            sentence = sentence_hash(row[spec["text"]])
            require(sentence not in self.test_hashes and sentence not in self.dev_hashes, "ruler_overlap")
            if candidate.component in {"C6", "C6a", "C6b"}:
                edits = row[spec["edits"]]
                edits = json.loads(edits) if isinstance(edits, str) else edits
                require(
                    row[spec["layer"]] == "gec-fluency" and bool(edits) and all(edit == "F/Calque" for edit in edits),
                    "mixed_edit",
                )
        if spec["role"] == "textbook":
            require(source_file in spec["allowlisted_files"], "textbook_allowlist")
            require(
                bool(re.fullmatch(r"(?:[1-9]|1[01]|10-11)-klas-.+|uni-.+", source_file)),
                "textbook_grade",
            )
        if "quarantine" in spec:
            require(not row[spec["quarantine"]], "quarantined_source")

    def metadata(self, citation: Citation) -> dict:
        spec = self.compatibility[citation.store, citation.table, citation.source_id]
        result = {"source_role": spec["role"]}
        return result
