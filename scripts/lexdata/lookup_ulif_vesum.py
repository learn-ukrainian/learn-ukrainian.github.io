"""ULIF, VESUM, and PULS lookup materialization and word-card read API.

Materializes ULIF entries, sections, authenticated paradigm forms, and legacy
authentication records (using ``ULIF_FORMS_PARSER_VERSION``), VESUM forms and
markers (preserving ``HIDDEN_MARKERS`` filtering), and PULS CEFR rows into the
``lexdata`` SQLite lookup tables under the S1 contract.

All upstream reads stream in bounded batches so live builds stay well within
``Admission.rss_cap_bytes`` (2 GiB).
"""

from __future__ import annotations

import hashlib
import itertools
import json
import re
import unicodedata
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from scripts.lexdata import records, stress
from scripts.lexdata.canonical import canonical_json, sha256_bytes, sha256_canonical, sha256_text
from scripts.lexicon import ulif_raw_cache
from scripts.lexicon.runner import ulif_dictua_parse

ULIF_PARSER_VERSION = ulif_dictua_parse.ULIF_FORMS_PARSER_VERSION
VESUM_PARSER_VERSION = "vesum-lookup-v1"
PULS_PARSER_VERSION = "puls-lookup-v1"

HIDDEN_MARKERS: tuple[str, ...] = ("bad", "obsc", "subst")
_HIDDEN_MARKER_SET = frozenset(HIDDEN_MARKERS)
STREAM_BATCH_SIZE = 2000

_RAW_SHA_RE = re.compile(r"^sha256:([0-9a-f]{64})$")
_VALID_ULIF_STATUSES = frozenset({"ok", "not_found", "transient_error", "parse_error"})
_VALID_ULIF_SECTION_KINDS = frozenset({"paradigm", "synonyms", "antonyms", "phraseology"})
_VALID_VESUM_ORIGINS = frozenset({"tag", "comment"})
_FORM_COLUMNS = (
    "entry_key",
    "form_unstressed",
    "form_stressed",
    "stress_vowel_indices",
    "grammatical_tags",
    "unmapped_labels",
    "variant_order",
    "preposition",
    "marked_asterisk",
    "is_lemma",
    "is_invariable",
    "dual_stress_flag",
    "pedagogical_stressed_form",
)
_JSON_FORM_COLUMNS = frozenset({"stress_vowel_indices", "grammatical_tags", "unmapped_labels"})
_FLAG_FORM_COLUMNS = frozenset({"marked_asterisk", "is_lemma", "is_invariable", "dual_stress_flag"})
_APOSTROPHES = str.maketrans({"’": "'", "ʼ": "'"})


class LookupInputError(ValueError):
    """A malformed upstream row or corrupt raw object; the build fails closed."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class LookupUnitResult:
    """Materialized rows for one lookup source unit."""

    unit: records.UnitInput
    disposition: str
    quarantined: bool = False
    provenance_rows: tuple[tuple[Any, ...], ...] = ()
    table_rows: Mapping[str, tuple[tuple[Any, ...], ...]] = field(default_factory=dict)


@runtime_checkable
class LookupAdapter(Protocol):
    """Read-only lookup source materializer plugged into ``build_store.build``."""

    source_id: str
    parser_id: str
    stores: tuple[str, ...]
    tables: tuple[str, ...]

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot: ...

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]: ...

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> LookupUnitResult: ...


def source_row_id(kind: str, *identity: str) -> int:
    """Deterministic positive signed 63-bit row ID derived from source identity."""
    return int(sha256_canonical([kind, *identity])[:16], 16) >> 1 or 1


def fold_key(text: str) -> str:
    """Normalized folded lookup key: NFC, stress stripped, apostrophes unified, casefolded."""
    cleaned = stress.unstressed_key(unicodedata.normalize("NFC", text)).translate(_APOSTROPHES)
    return " ".join(cleaned.strip().split()).casefold()


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def table_exists(conn: Any, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def dict_rows(conn: Any, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    cursor = conn.execute(sql, params)
    names = [col[0] for col in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def iter_dict_rows(
    conn: Any,
    sql: str,
    params: tuple[Any, ...] = (),
    *,
    batch_size: int = STREAM_BATCH_SIZE,
) -> Iterator[dict[str, Any]]:
    """Stream query rows as dicts in fixed-size batches (constant memory)."""
    cursor = conn.execute(sql, params)
    names = [col[0] for col in cursor.description]
    while batch := cursor.fetchmany(batch_size):
        for row in batch:
            yield dict(zip(names, row, strict=True))


def streaming_selection_snapshot(
    query: str,
    units: Iterable[tuple[str, str]],
) -> records.SelectionSnapshot:
    """Compute a deterministic selection snapshot in O(1) RAM from ordered ``(locator, fingerprint)`` pairs."""
    digest = hashlib.sha256()
    count = 0
    for locator, fingerprint in units:
        digest.update(locator.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(fingerprint.encode("ascii"))
        digest.update(b"\n")
        count += 1
    return records.SelectionSnapshot(query, count, digest.hexdigest())


def provenance_row(
    *,
    unit_id: int,
    source_id: str,
    edition: str,
    raw_locator: str,
    raw_sha256: str,
    source_native_id: str,
    parser_version: str,
) -> tuple[Any, ...]:
    """Build one deterministic ``lookup_provenance`` row tuple."""
    prov_id = source_row_id("provenance", source_id, raw_locator, source_native_id)
    return (prov_id, unit_id, source_id, edition, raw_locator, raw_sha256, source_native_id, parser_version)


def _require_pos_int(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise LookupInputError(f"invalid_{name}")
    return value


def _require_nonempty_str(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LookupInputError(f"invalid_{name}")
    return value


def _require_str(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise LookupInputError(f"invalid_{name}")
    return value


def _require_json_list(value: Any, name: str) -> str:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except ValueError:
            raise LookupInputError(f"malformed_json:{name}") from None
    elif isinstance(value, list):
        parsed = value
    else:
        raise LookupInputError(f"malformed_json:{name}")
    if not isinstance(parsed, list):
        raise LookupInputError(f"malformed_json:{name}")
    return canonical_json(parsed)


def _raw_sha(ref: Any) -> str | None:
    if not isinstance(ref, str):
        return None
    match = _RAW_SHA_RE.fullmatch(ref)
    return match.group(1) if match else None


def compute_ulif_entry_fingerprint(
    entry_row: Mapping[str, Any],
    section_rows: Iterable[Mapping[str, Any]] = (),
) -> str:
    """Match ``scripts.wiki.sources_db.compute_ulif_entry_fingerprint`` byte for byte."""
    digest = hashlib.sha256()
    parts = (
        str(entry_row["id"] if entry_row.get("id") is not None else 0),
        str(entry_row.get("normalized_query") or ""),
        str(entry_row.get("canonical_headword") or ""),
        str(entry_row.get("grammatical_label") or ""),
        str(entry_row.get("sense_gloss") or ""),
        str(entry_row["homonym_index"] if entry_row.get("homonym_index") is not None else 1),
        str(entry_row["homonym_checked"] if entry_row.get("homonym_checked") is not None else 0),
        str(entry_row.get("raw_response_ref") or ""),
        str(entry_row.get("status") or ""),
    )
    for index, part in enumerate(parts):
        if index:
            digest.update(b"\x00")
        digest.update(part.encode("utf-8"))
    sorted_sections = sorted(
        section_rows,
        key=lambda row: (
            str(row.get("kind") or ""),
            int(row["source_order"]) if row.get("source_order") is not None else 0,
            int(row["id"]) if row.get("id") is not None else 0,
        ),
    )
    for sec in sorted_sections:
        digest.update(b"\x00")
        digest.update(str(sec.get("kind") or "").encode("utf-8"))
        digest.update(b"\x00")
        digest.update(str(sec["source_order"] if sec.get("source_order") is not None else 0).encode("utf-8"))
        digest.update(b"\x00")
        digest.update(str(sec.get("sense_or_group_id") or "").encode("utf-8"))
        digest.update(b"\x00")
        payload = sec.get("payload_json") or ""
        digest.update(payload.encode("utf-8") if isinstance(payload, str) else str(payload).encode("utf-8"))
    return digest.hexdigest()


def _comparable_ulif_form(row: Mapping[str, Any]) -> tuple[Any, ...]:
    out: list[Any] = []
    for column in _FORM_COLUMNS:
        value = row[column]
        if column in _JSON_FORM_COLUMNS and isinstance(value, str):
            value = json.loads(value or "[]")
        elif column in _FLAG_FORM_COLUMNS:
            value = bool(value)
        out.append(value)
    return tuple(out)


def _read_raw_blob(raw_conn: Any, sha: str) -> bytes:
    if raw_conn is None:
        raise LookupInputError("ulif_raw_cache_unavailable")
    try:
        body = ulif_raw_cache.get(sha, conn=raw_conn)
    except ValueError:
        raise LookupInputError("ulif_raw_object_corrupt") from None
    if body is None:
        raise LookupInputError("ulif_raw_object_missing")
    return body


class UlifLookupAdapter:
    """Stream ULIF entries, sections, auth records, and authenticated forms in O(1) memory."""

    source_id = "ulif"
    parser_id = "ulif"
    stores = ("sources", "ulif_raw")
    tables = (
        "lookup_ulif_entries",
        "lookup_ulif_sections",
        "lookup_ulif_auth",
        "lookup_ulif_forms",
    )

    def _iter_bundles(self, l0: Mapping[str, Any], *, keep_bytes: bool) -> Iterator[dict[str, Any]]:
        sources = l0["sources"]
        raw_conn = l0.get("ulif_raw")
        if not table_exists(sources, "ulif_dictua_entries"):
            return
        has_sections = table_exists(sources, "ulif_dictua_sections")
        has_forms = table_exists(sources, "ulif_forms")
        has_failures = table_exists(sources, "ulif_forms_failures")
        seen_homonyms: set[bytes] = set()

        for entry in iter_dict_rows(sources, "SELECT * FROM ulif_dictua_entries ORDER BY id"):
            entry_id = _require_pos_int(entry.get("id"), "ulif_entry_id")
            homonym_index = _require_pos_int(entry.get("homonym_index"), "ulif_homonym_index")
            norm_q = _require_nonempty_str(entry.get("normalized_query"), "ulif_normalized_query")
            homonym_sig = hashlib.blake2b(
                f"{ulif_dictua_parse.normalize_ulif_spelling(norm_q)}\0{homonym_index}".encode(),
                digest_size=16,
            ).digest()
            if homonym_sig in seen_homonyms:
                raise LookupInputError("duplicate_ulif_homonym")
            seen_homonyms.add(homonym_sig)

            status = _require_str(entry.get("status"), "ulif_status")
            if status not in _VALID_ULIF_STATUSES:
                raise LookupInputError("invalid_ulif_status")
            homonym_checked = entry.get("homonym_checked")
            if homonym_checked not in (0, 1) or isinstance(homonym_checked, bool):
                raise LookupInputError("invalid_ulif_homonym_checked")

            manifest_sha = ""
            manifest_fp: str | None = None
            manifest_bytes: bytes | None = None
            page_sha = ""
            page_fp: str | None = None
            page_bytes: bytes | None = None
            raw_ref = entry.get("raw_response_ref") or ""
            if status == "ok" and homonym_checked == 1:
                parsed_manifest_sha = _raw_sha(raw_ref)
                if parsed_manifest_sha is None:
                    raise LookupInputError("malformed_ulif_raw_response_ref")
                manifest_sha = parsed_manifest_sha
                raw_manifest = _read_raw_blob(raw_conn, manifest_sha)
                manifest_fp = records.bytes_fingerprint(raw_manifest)
                try:
                    manifest_obj = json.loads(raw_manifest.decode("utf-8"))
                except (UnicodeDecodeError, ValueError):
                    raise LookupInputError("malformed_ulif_raw_manifest") from None
                if not isinstance(manifest_obj, dict):
                    raise LookupInputError("malformed_ulif_raw_manifest")
                if keep_bytes:
                    manifest_bytes = raw_manifest
                if "paradigm" in manifest_obj:
                    parsed_page_sha = _raw_sha(manifest_obj["paradigm"])
                    if parsed_page_sha is None:
                        raise LookupInputError("malformed_ulif_paradigm_ref")
                    page_sha = parsed_page_sha
                    raw_page = _read_raw_blob(raw_conn, page_sha)
                    page_fp = records.bytes_fingerprint(raw_page)
                    if keep_bytes:
                        page_bytes = raw_page

            sections = (
                dict_rows(
                    sources,
                    "SELECT id, entry_id, kind, source_order, sense_or_group_id, payload_json "
                    "FROM ulif_dictua_sections WHERE entry_id = ? ORDER BY kind, source_order, id",
                    (entry_id,),
                )
                if has_sections
                else []
            )
            forms = (
                dict_rows(sources, "SELECT * FROM ulif_forms WHERE entry_id = ? ORDER BY id", (entry_id,))
                if has_forms
                else []
            )
            failure_rows = (
                dict_rows(
                    sources,
                    "SELECT entry_id, reason, locator FROM ulif_forms_failures WHERE entry_id = ?",
                    (entry_id,),
                )
                if has_failures
                else []
            )
            yield {
                "entry": entry,
                "sections": sections,
                "forms": forms,
                "failure": failure_rows[0] if failure_rows else None,
                "manifest_sha": manifest_sha,
                "manifest_fp": manifest_fp,
                "manifest_bytes": manifest_bytes,
                "page_sha": page_sha,
                "page_fp": page_fp,
                "page_bytes": page_bytes,
            }

    def _l0_rows(self, bundle: Mapping[str, Any]) -> tuple[records.L0Row, ...]:
        entry = bundle["entry"]
        entry_id = entry["id"]
        rows: list[records.L0Row] = [
            records.L0Row(f"sources:ulif_dictua_entries:id={entry_id}", records.row_fingerprint(entry))
        ]
        for sec in bundle["sections"]:
            rows.append(
                records.L0Row(f"sources:ulif_dictua_sections:id={sec['id']}", records.row_fingerprint(sec))
            )
        for form in bundle["forms"]:
            rows.append(
                records.L0Row(f"sources:ulif_forms:id={form['id']}", records.row_fingerprint(form))
            )
        if bundle["failure"] is not None:
            rows.append(
                records.L0Row(
                    f"sources:ulif_forms_failures:entry_id={entry_id}",
                    records.row_fingerprint(bundle["failure"]),
                )
            )
        if bundle["manifest_fp"] is not None:
            rows.append(records.L0Row(f"ulif_raw:manifest:{bundle['manifest_sha']}", bundle["manifest_fp"]))
        if bundle["page_fp"] is not None:
            rows.append(records.L0Row(f"ulif_raw:paradigm:{bundle['page_sha']}", bundle["page_fp"]))
        return tuple(rows)

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for bundle in self._iter_bundles(l0, keep_bytes=False):
                entry_id = bundle["entry"]["id"]
                locator = f"sources:ulif_dictua_entries:id={entry_id}"
                fp = sha256_canonical(sorted([row.locator, row.fingerprint] for row in self._l0_rows(bundle)))
                yield locator, fp

        return streaming_selection_snapshot(
            "SELECT * FROM ulif_dictua_entries ORDER BY id (+ sections, forms, failures, raw)",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for bundle in self._iter_bundles(l0, keep_bytes=True):
            entry_id = bundle["entry"]["id"]
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=f"sources:ulif_dictua_entries:id={entry_id}",
                unit_kind="page",
                l0_rows=self._l0_rows(bundle),
                payload=bundle,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> LookupUnitResult:
        bundle = unit.payload
        entry = bundle["entry"]
        sections = bundle["sections"]
        forms = bundle["forms"]
        failure = bundle["failure"]
        entry_id = _require_pos_int(entry.get("id"), "ulif_entry_id")
        homonym_ordinal = _require_pos_int(entry.get("homonym_index"), "ulif_homonym_index")
        normalized_query = _require_nonempty_str(entry.get("normalized_query"), "ulif_normalized_query")
        headword_key = ulif_dictua_parse.normalize_ulif_spelling(normalized_query)
        canonical_headword = _require_str(entry.get("canonical_headword") or "", "ulif_canonical_headword")
        grammatical_label = _require_str(entry.get("grammatical_label") or "", "ulif_grammatical_label")
        sense_gloss = _require_str(entry.get("sense_gloss") or "", "ulif_sense_gloss")
        status = _require_str(entry.get("status"), "ulif_status")
        if status not in _VALID_ULIF_STATUSES:
            raise LookupInputError("invalid_ulif_status")
        homonym_checked = entry.get("homonym_checked")
        if homonym_checked not in (0, 1) or isinstance(homonym_checked, bool):
            raise LookupInputError("invalid_ulif_homonym_checked")

        unit_id = source_row_id("unit", unit.source_id, unit.l0_locator)
        entry_fp = compute_ulif_entry_fingerprint(entry, sections)
        prov_rows: list[tuple[Any, ...]] = []
        entry_prov = provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition=str(entry.get("parser_version") or ulif_dictua_parse.ULIF_PARSER_VERSION),
            raw_locator=unit.l0_locator,
            raw_sha256=records.row_fingerprint(entry),
            source_native_id=str(entry_id),
            parser_version=parser_version,
        )
        prov_rows.append(entry_prov)
        entry_prov_id = entry_prov[0]

        entry_tuple = (
            entry_id,
            unit_id,
            entry_prov_id,
            headword_key,
            homonym_ordinal,
            nfc(canonical_headword),
            grammatical_label,
            sense_gloss,
            str(entry.get("content_sha256") or ""),
            str(entry.get("register_position") or ""),
            int(homonym_checked),
            str(entry.get("raw_response_ref") or ""),
            str(entry.get("retrieved_at") or ""),
            str(entry.get("response_sha256") or ""),
            str(entry.get("parser_version") or ""),
            status,
        )

        section_tuples: list[tuple[Any, ...]] = []
        for sec in sections:
            sec_id = _require_pos_int(sec.get("id"), "ulif_section_id")
            kind = _require_str(sec.get("kind"), "ulif_section_kind")
            if kind not in _VALID_ULIF_SECTION_KINDS:
                raise LookupInputError("invalid_ulif_section_kind")
            source_order = sec.get("source_order")
            if not isinstance(source_order, int) or isinstance(source_order, bool) or source_order < 0:
                raise LookupInputError("invalid_ulif_section_order")
            payload_json = _require_str(sec.get("payload_json"), "ulif_section_payload")
            try:
                json.loads(payload_json)
            except ValueError:
                raise LookupInputError("malformed_ulif_section_json") from None
            sec_prov = provenance_row(
                unit_id=unit_id,
                source_id=self.source_id,
                edition=str(entry.get("parser_version") or ulif_dictua_parse.ULIF_PARSER_VERSION),
                raw_locator=f"sources:ulif_dictua_sections:id={sec_id}",
                raw_sha256=records.row_fingerprint(sec),
                source_native_id=f"section:{sec_id}",
                parser_version=parser_version,
            )
            prov_rows.append(sec_prov)
            section_tuples.append((
                sec_id,
                unit_id,
                sec_prov[0],
                entry_id,
                kind,
                source_order,
                str(sec.get("sense_or_group_id") or ""),
                payload_json,
            ))

        # Authenticate forms against the held raw paradigm page (matching word_card_sources.py).
        auth_status: str | None = None
        failure_reason: str | None = failure["reason"] if failure is not None else None
        manifest_sha = bundle["manifest_sha"]
        page_sha = bundle["page_sha"]
        page_bytes: bytes | None = bundle["page_bytes"]
        replayed_headword = ""
        replayed_content_sha = ""
        is_invariable = 0
        expected_forms: list[dict[str, Any]] | None = None

        if status != "ok" or homonym_checked != 1:
            auth_status = "unverified_entry_identity"
        else:
            if page_bytes is not None:
                try:
                    parsed = ulif_dictua_parse.parse_ulif_entry(
                        page_bytes.decode("utf-8", errors="replace"),
                        homonym_index=homonym_ordinal,
                    )
                    expected_forms = list(parsed["forms"])
                    replayed_headword = str(parsed.get("canonical_headword") or "")
                    replayed_content_sha = str(parsed.get("content_sha256") or "")
                    is_invariable = int(bool(parsed.get("is_invariable")))
                    if (
                        parsed.get("canonical_headword") != canonical_headword
                        or parsed.get("grammatical_label") != grammatical_label
                        or parsed.get("sense_gloss") != sense_gloss
                    ):
                        auth_status = "ulif_raw_identity_mismatch"
                except Exception:
                    expected_forms = None
                    auth_status = "parse_failed"
            else:
                expected_forms = (
                    [
                        ulif_dictua_parse.base_lemma_row(
                            canonical_headword,
                            grammatical_label,
                            homonym_index=homonym_ordinal,
                            is_invariable=False,
                        )
                    ]
                    if canonical_headword
                    else []
                )
                replayed_headword = canonical_headword

            for form in forms:
                _require_json_list(form.get("stress_vowel_indices", "[]"), "ulif_stress_vowel_indices")
                _require_json_list(form.get("grammatical_tags", "[]"), "ulif_grammatical_tags")
                _require_json_list(form.get("unmapped_labels", "[]"), "ulif_unmapped_labels")

            if auth_status is None and forms:
                assert expected_forms is not None
                if any(r.get("parser_version") != ULIF_PARSER_VERSION for r in forms):
                    auth_status = "stale_parser_version"
                elif any(r.get("source_entry_fingerprint") != entry_fp for r in forms):
                    auth_status = "stale_source_snapshot"
                elif any((r.get("source_page_sha256") or "") != page_sha for r in forms):
                    auth_status = "page_lineage_mismatch"
                elif [_comparable_ulif_form(r) for r in forms] != [_comparable_ulif_form(e) for e in expected_forms]:
                    auth_status = "content_mismatch"
            elif auth_status is None and not failure_reason and expected_forms:
                auth_status = "content_mismatch"

        auth_record = {
            "entry_id": entry_id,
            "failure": failure_reason,
            "fingerprint": entry_fp,
            "manifest": manifest_sha,
            "page": page_sha,
            "parser": ULIF_PARSER_VERSION,
            "status": auth_status,
            "form_count": len(forms) if auth_status is None else 0,
        }
        auth_raw_sha = sha256_bytes(page_bytes) if page_bytes is not None else entry_fp
        auth_prov = provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition=ULIF_PARSER_VERSION,
            raw_locator=f"ulif_raw:paradigm:{page_sha}" if page_sha else unit.l0_locator,
            raw_sha256=auth_raw_sha,
            source_native_id=f"auth:{entry_id}",
            parser_version=parser_version,
        )
        prov_rows.append(auth_prov)
        auth_tuple = (
            entry_id,
            unit_id,
            auth_prov[0],
            auth_status,
            failure_reason,
            entry_fp,
            manifest_sha,
            page_sha,
            ULIF_PARSER_VERSION,
            is_invariable,
            replayed_headword,
            replayed_content_sha,
            canonical_json(auth_record),
        )

        # Refused derived rows are never attached to lookup_ulif_forms.
        form_tuples: list[tuple[Any, ...]] = []
        if auth_status is None:
            for ordinal, form in enumerate(forms, 1):
                form_source_id = _require_pos_int(form.get("id"), "ulif_form_id")
                form_unstressed = _require_str(form.get("form_unstressed") or "", "ulif_form_unstressed")
                form_stressed = _require_str(form.get("form_stressed") or "", "ulif_form_stressed")
                form_key = fold_key(form_unstressed or form_stressed)
                form_prov = provenance_row(
                    unit_id=unit_id,
                    source_id=self.source_id,
                    edition=ULIF_PARSER_VERSION,
                    raw_locator=f"sources:ulif_forms:id={form_source_id}",
                    raw_sha256=records.row_fingerprint(form),
                    source_native_id=f"form:{form_source_id}",
                    parser_version=parser_version,
                )
                prov_rows.append(form_prov)
                form_row_id = source_row_id("ulif_form", str(entry_id), str(ordinal))
                form_tuples.append((
                    form_row_id,
                    form_source_id,
                    unit_id,
                    form_prov[0],
                    entry_id,
                    ordinal,
                    str(form.get("entry_key") or ""),
                    form_key,
                    nfc(form_unstressed),
                    nfc(form_stressed),
                    _require_json_list(form.get("stress_vowel_indices", "[]"), "ulif_stress_vowel_indices"),
                    _require_json_list(form.get("grammatical_tags", "[]"), "ulif_grammatical_tags"),
                    _require_json_list(form.get("unmapped_labels", "[]"), "ulif_unmapped_labels"),
                    int(form.get("variant_order") or 1),
                    str(form.get("preposition") or ""),
                    int(bool(form.get("marked_asterisk"))),
                    int(bool(form.get("is_lemma"))),
                    int(bool(form.get("is_invariable"))),
                    int(bool(form.get("dual_stress_flag"))),
                    str(form.get("pedagogical_stressed_form") or ""),
                    str(form.get("source_page_sha256") or ""),
                    str(form.get("parser_version") or ULIF_PARSER_VERSION),
                    str(form.get("source_entry_fingerprint") or entry_fp),
                ))

        return LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=tuple(prov_rows),
            table_rows={
                "lookup_ulif_entries": (entry_tuple,),
                "lookup_ulif_sections": tuple(section_tuples),
                "lookup_ulif_auth": (auth_tuple,),
                "lookup_ulif_forms": tuple(form_tuples),
            },
        )


class VesumLookupAdapter:
    """Stream VESUM forms and hidden-marker metadata grouped by ``entry_id`` in O(1) memory."""

    source_id = "vesum"
    parser_id = "vesum"
    stores = ("vesum",)
    tables = ("lookup_vesum_forms", "lookup_vesum_markers")

    def _vesum_edition(self, conn: Any) -> str:
        if table_exists(conn, "vesum_build_metadata"):
            row = conn.execute(
                "SELECT value FROM vesum_build_metadata WHERE key = 'canonical_jsonl_sha256'"
            ).fetchone()
            if row and row[0]:
                return f"vesum@{str(row[0])[:16]}"
        return "vesum-reingest-v2"

    def _vesum_entry_id_monotonic(self, conn: Any) -> bool:
        """Return True iff ``entry_id`` is non-decreasing in ``id`` order (zero-temp-B-tree scan)."""
        row = conn.execute(
            "SELECT 1 FROM ("
            "SELECT entry_id, LAG(entry_id) OVER (ORDER BY id) AS prev FROM forms_all"
            ") WHERE prev IS NOT NULL AND entry_id < prev LIMIT 1"
        ).fetchone()
        return row is None

    def _iter_entries(
        self, l0: Mapping[str, Any]
    ) -> Iterator[tuple[str, int, list[dict[str, Any]], dict[int, list[dict[str, Any]]]]]:
        conn = l0["vesum"]
        if not table_exists(conn, "forms_all"):
            return
        edition = self._vesum_edition(conn)
        has_markers = table_exists(conn, "form_markers")
        order_prefix = "f.id" if self._vesum_entry_id_monotonic(conn) else "f.entry_id, f.id"
        if has_markers:
            sql = (
                "SELECT f.id, f.entry_id, f.word_form, f.lemma, f.pos, f.tags, f.source_comment, "
                "f.source_location, f.word_form_folded, f.lemma_folded, "
                "m.marker AS _m_marker, m.origin AS _m_origin, m.marker_class AS _m_class "
                "FROM forms_all AS f LEFT JOIN form_markers AS m ON m.form_id = f.id "
                f"ORDER BY {order_prefix}, m.marker, m.origin"
            )
        else:
            sql = (
                "SELECT f.id, f.entry_id, f.word_form, f.lemma, f.pos, f.tags, f.source_comment, "
                "f.source_location, f.word_form_folded, f.lemma_folded, "
                "NULL AS _m_marker, NULL AS _m_origin, NULL AS _m_class "
                f"FROM forms_all AS f ORDER BY {order_prefix}"
            )

        def _entry_key(row: dict[str, Any]) -> int:
            return _require_pos_int(row.get("entry_id"), "vesum_entry_id")

        prev_entry_id: int | None = None
        for entry_id, entry_rows in itertools.groupby(iter_dict_rows(conn, sql), key=_entry_key):
            if prev_entry_id is not None and entry_id < prev_entry_id:
                raise LookupInputError("vesum_entry_id_order_drift")
            prev_entry_id = entry_id
            forms: list[dict[str, Any]] = []
            markers_by_form: dict[int, list[dict[str, Any]]] = {}
            for form_id, form_rows in itertools.groupby(entry_rows, key=lambda r: r["id"]):
                form_row: dict[str, Any] | None = None
                form_markers: list[dict[str, Any]] = []
                for joined in form_rows:
                    if form_row is None:
                        form_row = {
                            "id": joined["id"],
                            "entry_id": joined["entry_id"],
                            "word_form": joined["word_form"],
                            "lemma": joined["lemma"],
                            "pos": joined["pos"],
                            "tags": joined["tags"],
                            "source_comment": joined["source_comment"],
                            "source_location": joined["source_location"],
                            "word_form_folded": joined["word_form_folded"],
                            "lemma_folded": joined["lemma_folded"],
                        }
                    if joined["_m_marker"] is not None or joined["_m_origin"] is not None:
                        form_markers.append({
                            "form_id": form_id,
                            "marker": joined["_m_marker"],
                            "origin": joined["_m_origin"],
                            "marker_class": joined["_m_class"],
                        })
                assert form_row is not None
                forms.append(form_row)
                markers_by_form[form_id] = form_markers
            yield edition, entry_id, forms, markers_by_form

    def _l0_rows(
        self,
        forms: list[dict[str, Any]],
        markers_by_form: Mapping[int, list[dict[str, Any]]],
    ) -> tuple[records.L0Row, ...]:
        rows: list[records.L0Row] = []
        for form in forms:
            fid = form["id"]
            rows.append(records.L0Row(f"vesum:forms_all:id={fid}", records.row_fingerprint(form)))
            for mrow in markers_by_form.get(fid, ()):
                rows.append(
                    records.L0Row(
                        f"vesum:form_markers:form_id={fid}:{mrow['marker']}:{mrow['origin']}",
                        records.row_fingerprint(mrow),
                    )
                )
        return tuple(rows)

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for _, entry_id, forms, markers in self._iter_entries(l0):
                locator = f"vesum:entry_id={entry_id}"
                fp = sha256_canonical(sorted([row.locator, row.fingerprint] for row in self._l0_rows(forms, markers)))
                yield locator, fp

        return streaming_selection_snapshot(
            "SELECT * FROM forms_all ORDER BY entry_id, id (+ form_markers)",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for edition, entry_id, forms, markers in self._iter_entries(l0):
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=f"vesum:entry_id={entry_id}",
                unit_kind="chunk",
                l0_rows=self._l0_rows(forms, markers),
                payload={"edition": edition, "entry_id": entry_id, "forms": forms, "markers": markers},
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> LookupUnitResult:
        payload = unit.payload
        edition = str(payload["edition"])
        forms: list[dict[str, Any]] = payload["forms"]
        markers_by_form: Mapping[int, list[dict[str, Any]]] = payload["markers"]
        unit_id = source_row_id("unit", unit.source_id, unit.l0_locator)

        prov_rows: list[tuple[Any, ...]] = []
        form_rows: list[tuple[Any, ...]] = []
        marker_rows: list[tuple[Any, ...]] = []

        for form in forms:
            form_id = _require_pos_int(form.get("id"), "vesum_form_id")
            entry_id = _require_pos_int(form.get("entry_id"), "vesum_entry_id")
            word_form = _require_nonempty_str(form.get("word_form"), "vesum_word_form")
            lemma = _require_nonempty_str(form.get("lemma"), "vesum_lemma")
            pos = _require_nonempty_str(form.get("pos"), "vesum_pos")
            tags = _require_str(form.get("tags"), "vesum_tags")
            source_location = _require_str(form.get("source_location") or "", "vesum_source_location")
            source_comment = form.get("source_comment")
            if source_comment is not None and not isinstance(source_comment, str):
                raise LookupInputError("invalid_vesum_source_comment")
            lemma_key = fold_key(str(form.get("lemma_folded") or lemma))
            form_key = fold_key(str(form.get("word_form_folded") or word_form))
            form_markers = markers_by_form.get(form_id, [])
            hidden = 0
            for mrow in form_markers:
                marker = _require_nonempty_str(mrow.get("marker"), "vesum_marker")
                origin = _require_str(mrow.get("origin"), "vesum_marker_origin")
                if origin not in _VALID_VESUM_ORIGINS:
                    raise LookupInputError("invalid_vesum_marker_origin")
                marker_class = _require_str(mrow.get("marker_class") or "", "vesum_marker_class")
                if marker in _HIDDEN_MARKER_SET:
                    hidden = 1
                marker_rows.append((form_id, marker, origin, marker_class, unit_id))

            prov = provenance_row(
                unit_id=unit_id,
                source_id=self.source_id,
                edition=edition,
                raw_locator=f"vesum:forms_all:id={form_id}",
                raw_sha256=records.row_fingerprint(form),
                source_native_id=str(form_id),
                parser_version=parser_version,
            )
            prov_rows.append(prov)
            form_rows.append((
                form_id,
                unit_id,
                prov[0],
                entry_id,
                lemma_key,
                form_key,
                nfc(lemma),
                nfc(word_form),
                pos,
                tags,
                source_comment,
                source_location,
                hidden,
            ))

        return LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=tuple(prov_rows),
            table_rows={
                "lookup_vesum_forms": tuple(form_rows),
                "lookup_vesum_markers": tuple(marker_rows),
            },
        )


class PulsLookupAdapter:
    """Stream PULS CEFR rows under the S1 contract."""

    source_id = "puls"
    parser_id = "puls"
    stores = ("sources",)
    tables = ("lookup_puls",)

    def _iter_rows(self, l0: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        conn = l0["sources"]
        if not table_exists(conn, "puls_cefr"):
            return
        yield from iter_dict_rows(
            conn,
            "SELECT id, word, guideword, level, pos, type, text, source FROM puls_cefr ORDER BY id",
        )

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for row in self._iter_rows(l0):
                row_id = _require_pos_int(row.get("id"), "puls_id")
                yield f"sources:puls_cefr:id={row_id}", records.row_fingerprint(row)

        return streaming_selection_snapshot(
            "SELECT id, word, guideword, level, pos, type, text, source FROM puls_cefr ORDER BY id",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for row in self._iter_rows(l0):
            row_id = _require_pos_int(row.get("id"), "puls_id")
            locator = f"sources:puls_cefr:id={row_id}"
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=locator,
                unit_kind="chunk",
                l0_rows=(records.L0Row(locator, records.row_fingerprint(row)),),
                payload=row,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> LookupUnitResult:
        row = unit.payload
        row_id = _require_pos_int(row.get("id"), "puls_id")
        word = _require_nonempty_str(row.get("word"), "puls_word")
        unit_id = source_row_id("unit", unit.source_id, unit.l0_locator)
        prov = provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition="puls-cefr-v1",
            raw_locator=unit.l0_locator,
            raw_sha256=records.row_fingerprint(row),
            source_native_id=str(row_id),
            parser_version=parser_version,
        )
        puls_tuple = (
            row_id,
            unit_id,
            prov[0],
            fold_key(word),
            nfc(word),
            _require_str(row.get("guideword") or "", "puls_guideword"),
            _require_str(row.get("level") or "", "puls_level"),
            _require_str(row.get("pos") or "", "puls_pos"),
            _require_str(row.get("type") or "", "puls_type"),
            _require_str(row.get("text") or "", "puls_text"),
            _require_str(row.get("source") or "", "puls_source"),
        )
        return LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=(prov,),
            table_rows={"lookup_puls": (puls_tuple,)},
        )


# ---------------------------------------------------------------------------
# Word-card read API (read-only over a published OpenGeneration connection)
# ---------------------------------------------------------------------------


def lookup_ulif_homonyms(conn: Any, lemma: str, *, checked_only: bool = True) -> list[dict[str, Any]]:
    """Return distinct ULIF homonyms for ``lemma`` in exact ``(homonym_ordinal, source_id)`` order."""
    key = ulif_dictua_parse.normalize_ulif_spelling(lemma)
    if checked_only:
        sql = (
            "SELECT e.*, p.edition AS prov_edition, p.raw_locator AS prov_raw_locator, "
            "p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
            "FROM lookup_ulif_entries e JOIN lookup_provenance p USING (provenance_id) "
            "WHERE e.headword_key = ? AND e.homonym_checked = 1 AND e.status = 'ok' "
            "ORDER BY e.homonym_ordinal, e.source_id"
        )
    else:
        sql = (
            "SELECT e.*, p.edition AS prov_edition, p.raw_locator AS prov_raw_locator, "
            "p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
            "FROM lookup_ulif_entries e JOIN lookup_provenance p USING (provenance_id) "
            "WHERE e.headword_key = ? ORDER BY e.homonym_ordinal, e.source_id"
        )
    return dict_rows(conn, sql, (key,))


def lookup_ulif_sections(conn: Any, entry_id: int, *, kind: str | None = None) -> list[dict[str, Any]]:
    if kind is not None:
        return dict_rows(
            conn,
            "SELECT * FROM lookup_ulif_sections WHERE entry_id = ? AND kind = ? ORDER BY source_order, source_id",
            (entry_id, kind),
        )
    return dict_rows(
        conn,
        "SELECT * FROM lookup_ulif_sections WHERE entry_id = ? ORDER BY kind, source_order, source_id",
        (entry_id,),
    )


def lookup_ulif_auth(conn: Any, entry_id: int) -> dict[str, Any] | None:
    rows = dict_rows(conn, "SELECT * FROM lookup_ulif_auth WHERE entry_id = ?", (entry_id,))
    return rows[0] if rows else None


def lookup_ulif_forms(conn: Any, entry_id: int) -> list[dict[str, Any]] | None:
    """Return authenticated ULIF forms for ``entry_id``, or ``None`` if authentication failed."""
    auth = lookup_ulif_auth(conn, entry_id)
    if auth is None or auth["auth_status"] is not None:
        return None
    return dict_rows(
        conn,
        "SELECT f.*, p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, "
        "p.parser_version AS prov_parser_version "
        "FROM lookup_ulif_forms f JOIN lookup_provenance p USING (provenance_id) "
        "WHERE f.entry_id = ? ORDER BY f.source_ordinal",
        (entry_id,),
    )


def lookup_ulif_by_form(conn: Any, surface_form: str) -> list[dict[str, Any]]:
    return dict_rows(
        conn,
        "SELECT f.*, e.headword_key, e.homonym_ordinal, e.canonical_headword "
        "FROM lookup_ulif_forms f JOIN lookup_ulif_entries e ON e.source_id = f.entry_id "
        "WHERE f.form_key = ? ORDER BY f.entry_id, f.source_ordinal",
        (fold_key(surface_form),),
    )


def lookup_vesum_forms(conn: Any, lemma: str, *, include_hidden: bool = False) -> list[dict[str, Any]]:
    """Exact VESUM lemma lookup matching ``word_card_sources.query_vesum_forms`` visibility."""
    where_hidden = "" if include_hidden else "AND f.has_hidden_marker = 0 "
    return dict_rows(
        conn,
        "SELECT f.form_id AS id, f.entry_id, f.word_form, f.lemma, f.pos, f.tags, "
        "f.source_comment, f.source_location, f.has_hidden_marker, "
        "p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
        "FROM lookup_vesum_forms f JOIN lookup_provenance p USING (provenance_id) "
        f"WHERE f.lemma = ? {where_hidden}ORDER BY f.entry_id, f.form_id",
        (nfc(lemma),),
    )


def lookup_vesum_by_form(
    conn: Any,
    word_form: str,
    *,
    exact: bool = True,
    include_hidden: bool = False,
) -> list[dict[str, Any]]:
    """Indexed VESUM surface-form lookup with optional exact-spelling recheck and hidden filtering."""
    clauses = ["f.form_key = ?"]
    params: list[Any] = [fold_key(word_form)]
    if exact:
        clauses.append("f.word_form = ?")
        params.append(nfc(word_form))
    if not include_hidden:
        clauses.append("f.has_hidden_marker = 0")
    return dict_rows(
        conn,
        "SELECT f.form_id AS id, f.entry_id, f.word_form, f.lemma, f.pos, f.tags, "
        "f.source_comment, f.source_location, f.has_hidden_marker, "
        "p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
        f"FROM lookup_vesum_forms f JOIN lookup_provenance p USING (provenance_id) "
        f"WHERE {' AND '.join(clauses)} ORDER BY f.entry_id, f.form_id",
        tuple(params),
    )


def lookup_puls(conn: Any, word: str) -> list[dict[str, Any]]:
    """Indexed PULS CEFR lookup in original source_id order."""
    return dict_rows(
        conn,
        "SELECT u.source_id AS id, u.word, u.guideword, u.level, u.pos, u.entry_type AS type, "
        "u.text, u.source_label AS source, p.raw_locator AS prov_raw_locator, "
        "p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
        "FROM lookup_puls u JOIN lookup_provenance p USING (provenance_id) "
        "WHERE u.headword_key = ? ORDER BY u.source_id",
        (fold_key(word),),
    )


def hash_text(text: str) -> str:
    return sha256_text(text)
