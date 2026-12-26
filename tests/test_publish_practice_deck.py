from __future__ import annotations

import gzip
import json
import sqlite3
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from scripts.audit.generate_practice_deck import (
    BuildConfig,
    JsonVesumVerifier,
    ReviewedSourceAllowlist,
    build_practice_shards,
    read_antonym_pairs,
    read_cloze_sources,
    read_heritage_pairs,
    read_manifest,
    read_paronym_pairs,
    write_shards,
)
from scripts.practice.ulif_synonym_groups import UlifSynonymGroups, group_from_payload, payload_from_row_html
from scripts.practice_deck import publish as publish_module
from scripts.practice_deck.publish import (
    ASSET_NAME,
    KINDS,
    LEVELS,
    PracticeDeckPublishError,
    publish_practice_deck,
    run_linguistic_gate,
)

FIXTURES = Path("tests/fixtures")
MANIFEST = FIXTURES / "lexicon-practice-manifest.json"
ALLOWLIST = FIXTURES / "lexicon-practice-reviewed-allowlist.json"
VESUM = FIXTURES / "lexicon-practice-vesum.json"
CLOZE_SOURCES = FIXTURES / "lexicon-practice-cloze-sources.json"
HERITAGE_PAIRS = FIXTURES / "lexicon-practice-heritage-pairs.yaml"
PARONYM_PAIRS = FIXTURES / "lexicon-practice-paronym-pairs.yaml"
ANTONYM_PAIRS = FIXTURES / "lexicon-practice-antonym-pairs.yaml"


@pytest.fixture(autouse=True)
def _bypass_linguistic_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    """Schema/version publish tests stay hermetic; gate covered separately."""
    monkeypatch.setattr(publish_module, "run_linguistic_gate", lambda *args, **kwargs: None)


pytestmark = pytest.mark.usefixtures("github_command_boundary")

def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")


def _write_atlas_db(
    path: Path,
    entries: list[dict[str, object]],
    *,
    public_flags: list[bool] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            """
            CREATE TABLE article_payloads (
                slug TEXT PRIMARY KEY,
                route_order INTEGER NOT NULL,
                payload_json TEXT NOT NULL,
                is_public_route INTEGER NOT NULL
            )
            """
        )
        for index, entry in enumerate(entries):
            slug = str(entry.get("url_slug") or entry.get("slug") or f"entry-{index}")
            is_public = public_flags[index] if public_flags is not None else True
            conn.execute(
                """
                INSERT INTO article_payloads (slug, route_order, payload_json, is_public_route)
                VALUES (?, ?, ?, ?)
                """,
                (slug, index, json.dumps(entry, ensure_ascii=False), 1 if is_public else 0),
            )
        conn.commit()
    finally:
        conn.close()


def _write_publish_inputs(
    base_dir: Path,
    *,
    entries: list[dict[str, object]] | None = None,
    heritage_pairs: list[dict[str, object]] | None = None,
    paronym_pairs: list[dict[str, object]] | None = None,
    antonym_pairs: list[dict[str, object]] | None = None,
    homonym_pairs: list[dict[str, object]] | None = None,
    synonym_verdicts: dict[str, object] | None = None,
    cloze_sources: list[dict[str, object]] | None = None,
    sentence_inventory: dict[str, object] | None = None,
    public_flags: list[bool] | None = None,
) -> dict[str, Path]:
    paths = {
        "atlas_db_path": base_dir / "atlas.db",
        "heritage_pairs_path": base_dir / "heritage_pairs.yaml",
        "paronym_pairs_path": base_dir / "paronym_pairs.yaml",
        "antonym_pairs_path": base_dir / "antonym_pairs.yaml",
        "homonym_pairs_path": base_dir / "homonym_pairs.yaml",
        "synonym_verdicts_path": base_dir / "synonym_pair_verdicts.yaml",
        "cloze_sources_path": base_dir / "lexicon-practice-cloze-sources.json",
        "sentence_inventory_path": base_dir / "lexicon-sentence-inventory.json",
    }
    _write_atlas_db(paths["atlas_db_path"], entries or [], public_flags=public_flags)
    if heritage_pairs is not None:
        _write_json(paths["heritage_pairs_path"], {"pairs": heritage_pairs})
    if paronym_pairs is not None:
        _write_json(paths["paronym_pairs_path"], {"pairs": paronym_pairs})
    if antonym_pairs is not None:
        _write_json(paths["antonym_pairs_path"], {"pairs": antonym_pairs})
    if homonym_pairs is not None:
        _write_json(paths["homonym_pairs_path"], {"pairs": homonym_pairs})
    if synonym_verdicts is not None:
        _write_json(paths["synonym_verdicts_path"], synonym_verdicts)
    if cloze_sources is not None:
        _write_json(paths["cloze_sources_path"], cloze_sources)
    _write_json(
        paths["sentence_inventory_path"],
        sentence_inventory
        if sentence_inventory is not None
        else {"schema": "atlas-sentence-inventory", "schemaVersion": 1, "rows": []},
    )
    return paths


def _write_practice_deck(practice_dir: Path, *, deck_version: str = "atlas-practice-v1-test") -> None:
    for level in LEVELS:
        _write_json(
            practice_dir / f"practice-index.{level}.json",
            {
                "schema": "atlas-practice-index",
                "schemaVersion": 1,
                "deckVersion": deck_version,
                "level": level,
                "counts": {
                    "lexemes": 1,
                    "cloze": 0,
                    "clozeEligibleLexemes": 0,
                    "clozeCoverage": 0.0,
                },
                "items": [],
            },
        )
        _write_json(
            practice_dir / f"practice-lexemes.{level}.json",
            {
                "schema": "atlas-practice-lexemes",
                "schemaVersion": 1,
                "deckVersion": deck_version,
                "level": level,
                "lexemes": [],
            },
        )
        _write_json(
            practice_dir / f"practice-cloze.{level}.json",
            {
                "schema": "atlas-practice-cloze",
                "schemaVersion": 1,
                "deckVersion": deck_version,
                "level": level,
                "cloze": [],
            },
        )
        for kind, (_template, schema) in KINDS.items():
            if kind in {"index", "lexemes", "cloze"}:
                continue
            _write_json(
                practice_dir / f"practice-{kind}.{level}.json",
                {
                    "schema": schema,
                    "schemaVersion": 1,
                    "deckVersion": deck_version,
                    "level": level,
                    kind: [],
                },
            )


@pytest.mark.parametrize("stale_kind", ["synonym", "index"])
def test_publish_rejects_withdrawn_synonym_inventory_before_writing(
    tmp_path: Path,
    stale_kind: str,
) -> None:
    from scripts.practice_deck.publish import expected_deck_version

    input_paths = _write_publish_inputs(tmp_path / "inputs")
    practice_dir = tmp_path / "lexicon"
    _write_practice_deck(practice_dir, deck_version=expected_deck_version(**input_paths))
    path = practice_dir / f"practice-{stale_kind}.B1.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    if stale_kind == "synonym":
        payload["synonym"] = [{"synonymId": "old-card"}]
    else:
        payload["items"] = [{"lemmaId": "old-card", "modes": ["synonym"]}]
    _write_json(path, payload)

    gzip_path = tmp_path / "deck.json.gz"
    with pytest.raises(PracticeDeckPublishError, match="synonym mode disabled"):
        publish_practice_deck(
            practice_dir=practice_dir,
            gzip_path=gzip_path,
            dry_run=True,
            **input_paths,
        )
    assert not gzip_path.exists()


def test_withdrawal_repackages_only_pinned_source_and_removes_cards(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from scripts.audit import generate_practice_deck as generator
    from scripts.practice_deck.publish import (
        build_package,
        build_pointer,
        collect_shards,
        withdraw_meanings_from_pinned_package,
    )

    source_dir = tmp_path / "source"
    _write_practice_deck(source_dir)
    old_index = source_dir / "practice-index.A1.json"
    index_payload = json.loads(old_index.read_text(encoding="utf-8"))
    index_payload["items"] = [{"lemmaId": "old", "modes": ["flashcards", "matching", "choice", "antonym", "homonym", "cloze"]}]
    index_payload["counts"]["modeCounts"] = {"flashcards": 1}
    index_payload["counts"]["modeCoverage"] = {"flashcards": 1.0}
    _write_json(old_index, index_payload)
    old_lexemes = source_dir / "practice-lexemes.A1.json"
    lexemes_payload = json.loads(old_lexemes.read_text(encoding="utf-8"))
    lexemes_payload["lexemes"] = [{
        "lemmaId": "old", "gloss": "unverified quotation (1957)",
        "glossClean": "unverified", "meaningMcEligible": True,
    }]
    _write_json(old_lexemes, lexemes_payload)
    for path in (old_index, old_lexemes):
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["sizeBudget"] = {"rawLimitBytes": 1_600_000, "gzipLimitBytes": 180_000}
        _write_json(path, payload)
    for path in source_dir.glob("practice-*.json"):
        if path in (old_index, old_lexemes):
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["sizeBudget"] = {"rawLimitBytes": 1_600_000, "gzipLimitBytes": 180_000}
        _write_json(path, payload)

    with pytest.raises(PracticeDeckPublishError, match="withdrawn meaning"):
        collect_shards(source_dir)

    with monkeypatch.context() as source_context:
        source_context.setattr(generator, "validate_meaning_withdrawal", lambda *args: [])
        version, metadata, files = collect_shards(source_dir)
    package = build_package(version, files)
    compressed = gzip.compress(package, mtime=0)
    source_gzip = tmp_path / "source.json.gz"
    source_gzip.write_bytes(compressed)
    pointer = build_pointer(deck_version=version, pointer_files=metadata, package_bytes=package, gzip_bytes=compressed)
    monkeypatch.setattr(publish_module, "WITHDRAWAL_SOURCE_VERSION", version)
    monkeypatch.setattr(publish_module, "WITHDRAWAL_SOURCE_GZ_SHA256", pointer["gz_sha256"])
    monkeypatch.setattr(generator, "SYNONYM_MODE_ENABLED", False)

    output_dir = tmp_path / "withdrawn"
    withdrawn_version = withdraw_meanings_from_pinned_package(source_gzip, pointer, output_dir)
    assert withdrawn_version != version
    assert collect_shards(output_dir)[0] == withdrawn_version
    assert json.loads((output_dir / "practice-synonym.A1.json").read_text())["synonym"] == []
    index = json.loads((output_dir / "practice-index.A1.json").read_text())
    assert index["items"][0]["modes"] == ["cloze"]
    lexeme = json.loads((output_dir / "practice-lexemes.A1.json").read_text())["lexemes"][0]
    assert lexeme["gloss"] == lexeme["glossClean"] == ""
    assert lexeme["meaningMcEligible"] is False
    for mode in generator.WITHDRAWN_MEANING_MODES:
        assert index["counts"]["modeCounts"][mode] == 0
    lexeme["_meaningExclusionHead"] = "unverified"
    leaked = json.loads((output_dir / "practice-lexemes.A1.json").read_text())
    leaked["lexemes"] = [lexeme]
    _write_json(output_dir / "practice-lexemes.A1.json", leaked)
    with pytest.raises(PracticeDeckPublishError, match="withdrawn meaning"):
        collect_shards(output_dir)
    assert index["counts"]["modeCounts"]["flashcards"] == 0

    with pytest.raises(PracticeDeckPublishError, match="not the pinned"):
        withdraw_meanings_from_pinned_package(source_gzip, {**pointer, "deck_version": "wrong"}, tmp_path / "wrong")


def test_publish_practice_deck_dry_run_builds_hash_pinned_package(tmp_path: Path) -> None:
    practice_dir = tmp_path / "lexicon"
    gzip_path = tmp_path / "lexicon-practice-deck.json.gz"
    input_paths = _write_publish_inputs(tmp_path / "inputs")

    from scripts.practice_deck.publish import expected_deck_version, versioned_asset_name

    expected_version = expected_deck_version(**input_paths)
    _write_practice_deck(practice_dir, deck_version=expected_version)

    pointer = publish_practice_deck(
        practice_dir=practice_dir,
        gzip_path=gzip_path,
        dry_run=True,
        **input_paths,
    )

    assert pointer["deck_version"] == expected_version
    assert pointer["file_count"] == len(LEVELS) * len(KINDS)
    expected_name = versioned_asset_name(expected_version)
    assert pointer["asset_url"].endswith(f"/{expected_name}")
    assert gzip_path.exists()
    package = json.loads(gzip.decompress(gzip_path.read_bytes()).decode("utf-8"))
    assert package["schema"] == "atlas-practice-deck-package"
    assert package["deckVersion"] == pointer["deck_version"]
    assert len(package["files"]) == pointer["file_count"]
    assert {row["path"] for row in pointer["files"]} == {row["path"] for row in package["files"]}


def test_publish_practice_deck_rejects_version_mismatch(tmp_path: Path) -> None:
    practice_dir = tmp_path / "lexicon"
    input_paths = _write_publish_inputs(tmp_path / "inputs")
    _write_practice_deck(practice_dir, deck_version="atlas-practice-v1-other")

    with pytest.raises(PracticeDeckPublishError, match="does not match expected version"):
        publish_practice_deck(
            practice_dir=practice_dir,
            gzip_path=tmp_path / "deck.json.gz",
            dry_run=True,
            **input_paths,
        )


def test_publish_practice_deck_uploads_versioned_and_canonical_assets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    practice_dir = tmp_path / "lexicon"
    gzip_path = tmp_path / "lexicon-practice-deck.json.gz"
    pointer_path = tmp_path / "lexicon-practice-deck.pointer.json"
    input_paths = _write_publish_inputs(tmp_path / "inputs")

    from scripts.practice_deck.publish import expected_deck_version, versioned_asset_name

    expected_version = expected_deck_version(**input_paths)
    _write_practice_deck(practice_dir, deck_version=expected_version)
    expected_versioned_name = versioned_asset_name(expected_version)

    upload_calls: list[list[str]] = []

    def fake_run(args: list[str], **kwargs: object) -> subprocess.CompletedProcess:
        if args[:3] == ["gh", "release", "view"]:
            return subprocess.CompletedProcess(args, 0, stdout='{"assets":[]}', stderr="")
        if args[:3] == ["gh", "release", "upload"]:
            assert Path(args[-1]).exists()
            upload_calls.append(args)
            return subprocess.CompletedProcess(args, 0)
        raise AssertionError(f"unexpected command: {args}")

    monkeypatch.setattr(subprocess, "run", fake_run)

    pointer = publish_practice_deck(
        practice_dir=practice_dir,
        gzip_path=gzip_path,
        pointer_path=pointer_path,
        repo="learn-ukrainian/example",
        **input_paths,
    )

    assert pointer["asset_url"].endswith(f"/{expected_versioned_name}")
    assert json.loads(pointer_path.read_text(encoding="utf-8")) == pointer
    assert [Path(call[-1]).name for call in upload_calls] == [expected_versioned_name, ASSET_NAME]
    assert "--clobber" not in upload_calls[0]
    assert "--clobber" in upload_calls[1]


def test_publish_practice_deck_skips_existing_verified_versioned_asset(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    practice_dir = tmp_path / "lexicon"
    gzip_path = tmp_path / "lexicon-practice-deck.json.gz"
    pointer_path = tmp_path / "lexicon-practice-deck.pointer.json"
    input_paths = _write_publish_inputs(tmp_path / "inputs")

    from scripts.practice_deck.publish import expected_deck_version, versioned_asset_name

    expected_version = expected_deck_version(**input_paths)
    _write_practice_deck(practice_dir, deck_version=expected_version)
    expected_versioned_name = versioned_asset_name(expected_version)

    upload_calls: list[list[str]] = []
    download_calls: list[str] = []

    def fake_run(args: list[str], **kwargs: object) -> subprocess.CompletedProcess:
        if args[:3] == ["gh", "release", "view"]:
            payload = {"assets": [{"name": expected_versioned_name}]}
            return subprocess.CompletedProcess(args, 0, stdout=json.dumps(payload), stderr="")
        if args[:3] == ["gh", "release", "download"]:
            download_calls.append(args[5])
            return subprocess.CompletedProcess(args, 0, stdout=gzip_path.read_bytes(), stderr=b"")
        if args[:3] == ["gh", "release", "upload"]:
            upload_calls.append(args)
            return subprocess.CompletedProcess(args, 0)
        raise AssertionError(f"unexpected command: {args}")

    monkeypatch.setattr(subprocess, "run", fake_run)

    # First compile gzip so it exists for download mock
    publish_practice_deck(
        practice_dir=practice_dir,
        gzip_path=gzip_path,
        pointer_path=pointer_path,
        repo="learn-ukrainian/example",
        dry_run=True,
        **input_paths,
    )

    publish_practice_deck(
        practice_dir=practice_dir,
        gzip_path=gzip_path,
        pointer_path=pointer_path,
        repo="learn-ukrainian/example",
        **input_paths,
    )

    assert download_calls == [expected_versioned_name]
    assert [Path(call[-1]).name for call in upload_calls] == [ASSET_NAME]
    assert "--clobber" in upload_calls[0]


def test_publish_refuses_synonym_verdicts_without_ulif_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Reviewer probe (cf-8714-r3-codex): a deck built while ULIF data was unavailable
    # carries the "no ULIF groups" fingerprint, and the publish check recomputed the
    # same fingerprint and accepted the empty synonym mode.
    from scripts.audit import generate_practice_deck as generator
    from scripts.practice_deck.publish import expected_deck_version

    monkeypatch.setattr(generator, "SYNONYM_MODE_ENABLED", True)

    practice_dir = tmp_path / "lexicon"
    input_paths = _write_publish_inputs(
        tmp_path / "inputs",
        synonym_verdicts={"approved": [{"a": "список", "b": "перелік", "polarity": "synonym"}], "rejected": []},
    )
    input_paths["ulif_db_path"] = tmp_path / "missing-sources.db"
    with monkeypatch.context() as patch:
        patch.setattr(generator, "read_ulif_synonym_groups", lambda *_args: None)
        unavailable_version = expected_deck_version(**input_paths)
    _write_practice_deck(practice_dir, deck_version=unavailable_version)

    with pytest.raises(PracticeDeckPublishError, match="ULIF synonym groups"):
        publish_practice_deck(
            practice_dir=practice_dir,
            gzip_path=tmp_path / "deck.json.gz",
            dry_run=True,
            **input_paths,
        )


def test_publish_rejects_stale_deck_after_ulif_register_change(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.audit import generate_practice_deck as generator
    from scripts.practice_deck.publish import expected_deck_version

    monkeypatch.setattr(generator, "SYNONYM_MODE_ENABLED", True)

    group = group_from_payload(payload_from_row_html("<b>TEST</b>, <b>OTHER</b>."))
    assert group is not None
    changed = replace(group, members=(group.members[0], replace(group.members[1], labels=("register",))))
    input_paths = _write_publish_inputs(
        tmp_path / "inputs",
        synonym_verdicts={"approved": [{"a": "test", "b": "other", "polarity": "synonym"}], "rejected": []},
    )
    practice_dir = tmp_path / "lexicon"
    monkeypatch.setattr(generator, "read_ulif_synonym_groups", lambda *_args: UlifSynonymGroups([group]))
    _write_practice_deck(practice_dir, deck_version=expected_deck_version(**input_paths))
    monkeypatch.setattr(generator, "read_ulif_synonym_groups", lambda *_args: UlifSynonymGroups([changed]))

    with pytest.raises(PracticeDeckPublishError, match="does not match expected version"):
        publish_practice_deck(
            practice_dir=practice_dir,
            gzip_path=tmp_path / "deck.json.gz",
            dry_run=True,
            **input_paths,
        )


def test_expected_deck_version_uses_public_atlas_db_projection(tmp_path: Path) -> None:
    entries = read_manifest(MANIFEST)
    public_only_paths = _write_publish_inputs(
        tmp_path / "public-only",
        entries=[entries[0]],
    )
    with_private_paths = _write_publish_inputs(
        tmp_path / "with-private",
        entries=[entries[0], entries[1]],
        public_flags=[True, False],
    )

    from scripts.practice_deck.publish import expected_deck_version

    assert expected_deck_version(**with_private_paths) == expected_deck_version(**public_only_paths)


@pytest.mark.parametrize(
    "stale_input",
    [
        "entries",
        "heritage_pairs",
        "paronym_pairs",
        "antonym_pairs",
        "synonym_verdicts",
        "cloze_sources",
        "sentence_inventory",
    ],
)
def test_publish_guard_passes_fresh_regen_and_fails_stale_shards(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    stale_input: str,
) -> None:
    monkeypatch.setattr(publish_module, "LEVELS", ("A1",))
    practice_dir = tmp_path / "lexicon"
    gzip_path = tmp_path / "lexicon-practice-deck.json.gz"
    entries = read_manifest(MANIFEST)
    cloze_sources = read_cloze_sources(CLOZE_SOURCES)
    heritage_pairs = read_heritage_pairs(HERITAGE_PAIRS)
    paronym_pairs = read_paronym_pairs(PARONYM_PAIRS)
    antonym_pairs = read_antonym_pairs(ANTONYM_PAIRS)
    synonym_verdicts = {"approved": [], "rejected": []}
    input_paths = _write_publish_inputs(
        tmp_path / "inputs",
        entries=entries,
        heritage_pairs=heritage_pairs,
        paronym_pairs=paronym_pairs,
        antonym_pairs=antonym_pairs,
        synonym_verdicts=synonym_verdicts,
        cloze_sources=cloze_sources,
    )
    shards = build_practice_shards(
        entries,
        ReviewedSourceAllowlist.from_path(ALLOWLIST),
        JsonVesumVerifier.from_path(VESUM),
        cloze_sources,
        BuildConfig(),
        heritage_pairs=heritage_pairs,
        paronym_pairs=paronym_pairs,
        synonym_verdicts=synonym_verdicts,
        antonym_pairs=antonym_pairs,
    )
    write_shards(shards, practice_dir)

    pointer = publish_practice_deck(
        practice_dir=practice_dir,
        gzip_path=gzip_path,
        dry_run=True,
        **input_paths,
    )
    assert pointer["deck_version"] == next(
        payload["deckVersion"] for level_shards in shards.values() for payload in level_shards.values()
    )

    if stale_input == "entries":
        stale_entries = json.loads(json.dumps(entries))
        stale_entries[0]["gloss"] = "changed stale gloss"
        _write_atlas_db(input_paths["atlas_db_path"], stale_entries)
    elif stale_input == "heritage_pairs":
        stale_heritage_pairs = json.loads(json.dumps(heritage_pairs))
        stale_heritage_pairs[0]["rationale"] = "changed stale rationale"
        _write_json(input_paths["heritage_pairs_path"], {"pairs": stale_heritage_pairs})
    elif stale_input == "paronym_pairs":
        stale_paronym_pairs = json.loads(json.dumps(paronym_pairs))
        stale_paronym_pairs[0]["distinction_gloss_uk"] = "змінене розрізнення для тесту"
        _write_json(input_paths["paronym_pairs_path"], {"pairs": stale_paronym_pairs})
    elif stale_input == "antonym_pairs":
        stale_antonym_pairs = json.loads(json.dumps(antonym_pairs))
        stale_antonym_pairs[0]["distinction_gloss_uk"] = "змінене розрізнення антонімів"
        _write_json(input_paths["antonym_pairs_path"], {"pairs": stale_antonym_pairs})
    elif stale_input == "synonym_verdicts":
        # A new rejected verdict changes the input without needing ULIF groups.
        stale_synonym_verdicts = {
            "approved": [],
            "rejected": [{"a": "кіт", "b": "пес", "polarity": "synonym"}],
        }
        _write_json(input_paths["synonym_verdicts_path"], stale_synonym_verdicts)
    else:
        if stale_input == "sentence_inventory":
            _write_json(
                input_paths["sentence_inventory_path"],
                {
                    "schema": "atlas-sentence-inventory",
                    "schemaVersion": 1,
                    "rows": [
                        {
                            "lemma": "книга",
                            "lemmaId": "knyha",
                            "sentence": "Це книга.",
                            "targetForm": "книга",
                            "uses": ["example"],
                            "provenance": {"source": "fixture", "label": "Fixture"},
                            "license": {"status": "fixture"},
                        }
                    ],
                },
            )
        else:
            stale_cloze_sources = json.loads(json.dumps(cloze_sources))
            stale_cloze_sources[0]["sentence"] = "Свіжа версія має інше речення з ___."
            _write_json(input_paths["cloze_sources_path"], stale_cloze_sources)

    with pytest.raises(PracticeDeckPublishError, match="does not match expected version"):
        publish_practice_deck(
            practice_dir=practice_dir,
            gzip_path=gzip_path,
            dry_run=True,
            **input_paths,
        )


def test_publish_script_style_invocation_reaches_projection_read(tmp_path: Path) -> None:
    """The documented invocation (`make practice-deck-publish` → `$(PYTHON)
    scripts/practice_deck/publish.py`) runs SCRIPT-style, without a package context.
    The lazy `scripts.*` imports inside expected_deck_version() must still resolve
    (#4660 review fix — sys.path bootstrap; the #4529 lazy-absolute-import class).
    Hermetic: fixture shards in a tmp practice dir get PAST collect_shards, and an
    empty sqlite file gets PAST the exists() guard and INTO the lazy-import path."""

    repo_root = Path(publish_module.__file__).resolve().parents[2]
    practice_dir = tmp_path / "lexicon"
    _write_practice_deck(practice_dir)
    empty_db = tmp_path / "atlas.db"
    empty_db.write_bytes(b"")
    result = subprocess.run(
        [
            sys.executable,
            str(repo_root / "scripts" / "practice_deck" / "publish.py"),
            "--dry-run",
            "--practice-dir",
            str(practice_dir),
            "--gzip",
            str(tmp_path / "deck.json.gz"),
            "--pointer",
            str(tmp_path / "pointer.json"),
            "--atlas-db",
            str(empty_db),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    combined = result.stdout + result.stderr
    assert result.returncode != 0
    assert "No module named 'scripts'" not in combined
    # Linguistic gate runs before package construction; missing VESUM or a bad
    # atlas DB both refuse publish. Prefer the gate message when VESUM is absent
    # in the worktree, otherwise the atlas version failure.
    assert (
        "VESUM database" in combined
        or "Failed to calculate expected deck version" in combined
        or "linguistic gate" in combined
    )


def test_publish_refuses_missing_vesum_before_gzip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(publish_module, "run_linguistic_gate", run_linguistic_gate)
    practice_dir = tmp_path / "lexicon"
    input_paths = _write_publish_inputs(tmp_path / "inputs")
    from scripts.practice_deck.publish import expected_deck_version

    expected_version = expected_deck_version(**input_paths)
    _write_practice_deck(practice_dir, deck_version=expected_version)
    gzip_path = tmp_path / "deck.json.gz"
    with pytest.raises(PracticeDeckPublishError, match="VESUM database"):
        publish_practice_deck(
            practice_dir=practice_dir,
            gzip_path=gzip_path,
            dry_run=True,
            vesum_db_path=tmp_path / "missing-vesum.db",
            **input_paths,
        )
    assert not gzip_path.exists()


@pytest.mark.parametrize(
    ("mode", "id_field", "field", "text"),
    [("classify", "classifyId", "lemma", "писати"),
     ("imperative", "id", "cueSentence", "Пиши тут.")],
)
def test_publish_linguistic_gate_rejects_classify_and_imperative_quiz_markers(
    tmp_path: Path, mode: str, id_field: str, field: str, text: str,
) -> None:
    # Sources MCP / VESUM verified писати, пиши and тут. This rule needs no DB lookup.
    vesum = tmp_path / "vesum.db"
    vesum.touch()
    practice = tmp_path / "lexicon"
    shard = practice / f"practice-{mode}.A1.json"
    good = {id_field: f"good:{mode}", field: text}
    bad = {id_field: f"bad:{mode}", field: f"Д {text}"}
    _write_json(shard, {mode: [good, bad]})
    with pytest.raises(PracticeDeckPublishError) as exc:
        run_linguistic_gate(practice, vesum_db_path=vesum,
                            cloze_sources_path=None, sentence_inventory_path=None)
    assert str(exc.value) == (
        f"Practice linguistic gate v1 failed (1): leading_quiz_marker [bad:{mode}]: "
        f"learner-facing text starts with a quiz letter marker: {bad[field]!r}"
    )
    _write_json(shard, {mode: [good]})
    run_linguistic_gate(practice, vesum_db_path=vesum,
                        cloze_sources_path=None, sentence_inventory_path=None)


def test_publish_reads_the_resolved_stores_by_default(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: publish opens a fixed ``data/*.db`` path, which a worktree does not have (#13021)."""
    from scripts.audit import generate_practice_deck as generator

    for store in ("vesum", "sources"):
        (tmp_path / f"{store}.db").touch()
        monkeypatch.setenv(f"LU_{store.upper()}_DB", str(tmp_path / f"{store}.db"))
    practice = tmp_path / "lexicon"
    _write_json(practice / "practice-classify.A1.json", {"classify": [{"classifyId": "good", "lemma": "писати"}]})
    run_linguistic_gate(practice, cloze_sources_path=None, sentence_inventory_path=None)

    read: list[Path] = []
    monkeypatch.setattr(generator, "read_ulif_synonym_groups", lambda path, _verdicts: read.append(path))
    input_paths = _write_publish_inputs(tmp_path / "inputs")
    input_paths.pop("ulif_db_path", None)
    publish_module.expected_deck_version(**input_paths)
    assert read == [tmp_path / "sources.db"]


@pytest.fixture(autouse=True)
def _synthetic_publishing_rules(synthetic_opsec, publisher_transport, monkeypatch):
    """Use synthetic private tooling and an explicit destination for send spies."""
    monkeypatch.setenv("GH_REPO", "unit/public")
