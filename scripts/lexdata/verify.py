"""Generation invariants (design r3 §8 "Invariants", §6.5 step 2).

``verify_generation`` runs every check on an open connection and returns a
receipt of counts only (no lexical text). ``build_store`` runs it on the temp
generation before publication; ``python -m scripts.lexdata verify`` runs it
read-only on a published file. Any violation fails the generation.
"""

from __future__ import annotations

import json
import unicodedata
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any

from scripts.lexdata import rule_tables, transforms
from scripts.lexdata.canonical import canonical_json, is_sha256_hex, sha256_canonical
from scripts.lexdata.derive import row_sha256
from scripts.lexdata.generation import MetaMalformed, read_meta
from scripts.lexdata.normalize import ENTITY_RE, letter_script
from scripts.lexdata.records import L0Row, UnitInput
from scripts.lexdata.schema import EXCLUDED_SLOVNYK_SLUGS, GENERATION_SCHEMA_VERSION

VERIFY_VERSION = "3"
_FETCH = 5000
_HIDDEN_VESUM_MARKERS = ("bad", "obsc", "subst")


@dataclass
class VerifyReport:
    generation: str | None
    violations: Counter[str] = field(default_factory=Counter)
    counts: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not any(self.violations.values())

    def receipt(self) -> dict[str, Any]:
        return {
            "verify_version": VERIFY_VERSION,
            "generation": self.generation,
            "ok": self.ok,
            "violations": dict(sorted((k, v) for k, v in self.violations.items() if v)),
            "counts": self.counts,
        }

    def receipt_json(self) -> str:
        return canonical_json(self.receipt())

    def receipt_sha256(self) -> str:
        return sha256_canonical(self.receipt())


def _rows(conn: Any, sql: str, params: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    cursor = conn.execute(sql, params)
    while batch := cursor.fetchmany(_FETCH):
        yield from batch


def _scalar(conn: Any, sql: str, params: tuple[Any, ...] = ()) -> Any:
    return conn.execute(sql, params).fetchone()[0]


# Each ORDER BY is the full primary key. Hash in place so lookup tables need
# no second materialization in memory.
_LOOKUP_TABLES = {
    "lookup_provenance": "provenance_id",
    "lookup_ulif_entries": "source_id",
    "lookup_ulif_sections": "source_id",
    "lookup_ulif_auth": "entry_id",
    "lookup_ulif_forms": "form_row_id",
    "lookup_vesum_forms": "form_id",
    "lookup_vesum_markers": "form_id, marker, origin",
    "lookup_puls": "source_id",
    "lookup_vts_entries": "source_id",
    "lookup_vts_partitions": "partition_id",
    "lookup_vts_quarantine": "source_id",
    "lookup_sum20_articles": "source_id",
    "lookup_sum20_senses": "source_id",
    "lookup_sum20_citations": "source_id",
    "lookup_sum20_mirror_articles": "source_id",
    "lookup_sum20_mirror_partitions": "partition_id",
    "lookup_esum": "source_id",
    "lookup_grinchenko": "source_id",
    "lookup_atlas_articles": "slug",
    "lookup_atlas_aliases": "target_slug, kind, alias",
    "lookup_atlas_enrichment": "slug, section",
    "lookup_atlas_relations": "slug, related_slug, relation, provenance_label",
    "lookup_atlas_provenance": "slug, ordinal",
    "lookup_wiktionary": "source_id",
    "lookup_dmklinger": "source_id",
    "lookup_slovnyk": "source_id",
}

_LOGICAL_TABLES = {
    "l1_source_unit": "unit_id",
    "l1_unit_input": "unit_id, l0_row_locator",
    "l1_line": "unit_id, line_no",
    "l1_unit_disposition": "unit_id",
    "l1_lex_item": "item_id",
    "l1_sense": "item_id, sense_no",
    "l1_example": "item_id, ex_no",
    "l1_verb_form": "item_id, form_no",
    "l1_government": "item_id, gov_no",
    "l2_link": "link_id",
    "l2_candidate": "link_id, lexeme_id",
    "l2_adjudication": "adjudication_id",
    **_LOOKUP_TABLES,
}


def source_row_id(kind: str, *identity: str) -> int:
    """Fit a source-native identity into SQLite's positive signed row ID space."""
    return int(sha256_canonical([kind, *identity])[:16], 16) >> 1 or 1


def selected_rows_sha256(conn: Any, source_id: str) -> str:
    """Hash contributing record identities and fingerprints in source order."""
    digest = sha256()
    for row in _rows(
        conn, "SELECT u.l0_locator, i.l0_row_locator, i.l0_row_fingerprint "
              "FROM l1_source_unit u JOIN l1_unit_input i USING (unit_id) WHERE u.source_id = ? "
              "ORDER BY u.l0_locator, i.l0_row_locator", (source_id,),
    ):
        digest.update((canonical_json(row) + "\n").encode())
    return digest.hexdigest()


def logical_sha256(conn: Any, inputs: Mapping[str, Any], transforms_by_source: Mapping[str, str],
                   store_fingerprints: Mapping[str, str], resolver_version: str) -> str:
    """Hash lookup contents and authoritative input pins, independent of publication history."""
    header = [GENERATION_SCHEMA_VERSION, inputs["sources"], inputs["stores"],
              transforms_by_source, store_fingerprints, resolver_version]
    digest = sha256((canonical_json(header) + "\n").encode())
    for table, order in _LOGICAL_TABLES.items():
        digest.update((canonical_json(table) + "\n").encode())
        for row in _rows(conn, f"SELECT * FROM {table} ORDER BY {order}"):
            digest.update((canonical_json(row) + "\n").encode())
    return digest.hexdigest()


def candidate_set_sha256(conn: Any, link_id: int) -> str:
    """§5.4: hash of each surviving candidate's lexeme id, eligibility and entry fingerprint."""
    survivors = sorted(
        [lexeme, eligibility, fingerprint]
        for lexeme, eligibility, fingerprint in conn.execute(
            "SELECT lexeme_id, eligibility, entry_fingerprint FROM l2_candidate "
            "WHERE link_id = ? AND dropped_by_rule IS NULL", (link_id,)))
    return sha256_canonical(survivors)


def adjudication_input_fingerprint(row_sha: str, candidate_sha: str) -> str:
    return sha256_canonical([row_sha, candidate_sha])


def _key_problem(value: str | None, *, stressed: bool) -> bool:
    if value is None or not value:
        return True
    decomposed = unicodedata.normalize("NFD", value)
    if "̀" in decomposed or (not stressed and "́" in decomposed):
        return True
    if ENTITY_RE.search(value):
        return True
    return any(char.isalpha() and letter_script(char) != "cyrillic" for char in value)


def _check_l1(conn: Any, report: VerifyReport, meta: dict[str, Any], binding: transforms.TransformBinding) -> None:
    v = report.violations
    digests = meta["l1_transform_digests"]
    normalizer = binding.normalizer.impl
    units_by_source: Counter[str] = Counter()
    for unit_id, source_id, locator, fingerprint, digest, kind, parent_loc, parent_id in _rows(
            conn, "SELECT unit_id, source_id, l0_locator, unit_input_fingerprint, l1_transform_digest, unit_kind, "
                  "parent_l0_locator, parent_unit_id FROM l1_source_unit ORDER BY unit_id"):
        units_by_source[source_id] += 1
        if transforms.excluded_phase1_source(source_id):
            v["phase1_source_excluded"] += 1
        if unit_id != source_row_id("unit", source_id, locator):
            v["l1_unit_id_mismatch"] += 1
        if digests.get(source_id) != digest:
            v["l1_unit_transform_digest_mismatch"] += 1
        if parent_loc is not None and parent_id is None:
            v["l1_unit_parent_unresolved"] += 1
        inputs = tuple(L0Row(loc, fp) for loc, fp in conn.execute(
            "SELECT l0_row_locator, l0_row_fingerprint FROM l1_unit_input WHERE unit_id = ?", (unit_id,)))
        if not inputs or UnitInput(source_id, locator, kind, inputs).unit_input_fingerprint != fingerprint:
            v["l1_unit_input_fingerprint_mismatch"] += 1
    report.counts["units_by_source"] = dict(sorted(units_by_source.items()))
    v["l1_unit_without_disposition"] += _scalar(
        conn, "SELECT count(*) FROM l1_source_unit u LEFT JOIN l1_unit_disposition d USING (unit_id) "
              "WHERE d.unit_id IS NULL")
    v["l1_unit_disposition_invalid"] += sum(
        1 for (value,) in _rows(conn, "SELECT disposition FROM l1_unit_disposition")
        if not rule_tables.is_unit_disposition(value))
    v["l1_line_disposition_invalid"] += sum(
        1 for (value,) in _rows(conn, "SELECT disposition FROM l1_line")
        if not rule_tables.is_line_disposition(value))
    v["l1_refused_unit_has_items"] += _scalar(
        conn, "SELECT count(*) FROM l1_lex_item i JOIN l1_unit_disposition d USING (unit_id) "
              "WHERE d.disposition != 'imported'")
    for source_id, spec in binding.sources.items():
        if spec.expected_units is not None and units_by_source.get(source_id, 0) != spec.expected_units:
            v["l1_denominator_mismatch"] += 1
    selections = meta["input_manifest"].get("sources")
    if not isinstance(selections, dict) or set(selections) != set(digests):
        v["meta_source_selections_invalid"] += 1
    else:
        for source_id, selection in selections.items():
            if (
                not isinstance(selection, dict)
                or not is_sha256_hex(selection.get("digest"))
                or selection.get("selected_rows_sha256") != selected_rows_sha256(conn, source_id)
            ):
                v["meta_source_selection_digest_mismatch"] += 1
            if transforms.excluded_phase1_source(source_id):
                v["phase1_source_excluded"] += 1
    for source_id in units_by_source:
        if source_id not in digests:
            v["l1_source_without_digest"] += 1

    leaves = accepted = refused = 0
    for (raw_span, surface, ks, ku, kf, case, grammar, marker, flags, repairs, refusal, rights,
         stored_sha, member_index, role, parent_key, item_id, item_key) in _rows(
            conn, "SELECT i.raw_span, i.surface, i.key_stressed, i.key_unstressed, i.key_fold, "
                  "i.case_signal, i.grammar_parsed, i.homonym_marker, i.norm_flags, i.proposed_repairs, "
                  "i.refusal_code, i.rights_class, i.row_sha256, i.member_index, i.role, p.item_key, i.item_id, i.item_key "
                  "FROM l1_lex_item i LEFT JOIN l1_lex_item p ON p.item_id = i.parent_item_id "
                  "ORDER BY i.item_id"):
        leaves += 1
        if item_id != source_row_id("item", item_key):
            v["l1_item_id_mismatch"] += 1
        if surface != unicodedata.normalize("NFC", surface):
            v["l1_surface_not_nfc"] += 1
        if not rights:
            v["l1_missing_rights_class"] += 1
        if refusal is None:
            accepted += 1
            if _key_problem(ks, stressed=True) or _key_problem(ku, stressed=False) or _key_problem(kf, stressed=False):
                v["l1_accepted_key_invalid"] += 1
            if kf != (ku or "").casefold():
                v["l1_fold_not_casefold"] += 1
            again = normalizer(raw_span)
            if (again.key_stressed, again.key_unstressed, again.key_fold, again.case_signal) != (ks, ku, kf, case):
                v["l1_key_not_derived_by_bound_normalizer"] += 1
        else:
            refused += 1
            if not rule_tables.is_refusal_code(refusal):
                v["l1_refusal_code_unknown"] += 1
            if ks is not None or ku is not None or kf is not None:
                v["l1_refused_row_has_keys"] += 1
        fields = {"raw_span": raw_span, "surface": surface, "key_stressed": ks, "key_unstressed": ku,
                  "key_fold": kf, "case_signal": case, "grammar_parsed": grammar, "homonym_marker": marker,
                  "norm_flags": flags, "proposed_repairs": repairs, "refusal_code": refusal, "rights_class": rights}
        if row_sha256(fields, parent_item_key=parent_key, member_index=member_index, role=role) != stored_sha:
            v["l1_row_sha256_mismatch"] += 1
    report.counts.update({"leaves": leaves, "accepted_leaves": accepted, "refused_leaves": refused,
                          "lines": _scalar(conn, "SELECT count(*) FROM l1_line")})


def _check_l2(conn: Any, report: VerifyReport) -> None:
    v = report.violations
    links = _scalar(conn, "SELECT count(*) FROM l2_link")
    leaves = report.counts.get("leaves", 0)
    if links != leaves:
        v["l2_leaf_link_count_mismatch"] += 1
    v["l2_leaf_without_link"] += _scalar(
        conn, "SELECT count(*) FROM l1_lex_item i LEFT JOIN l2_link l USING (item_id) WHERE l.link_id IS NULL")
    v["l2_link_key_differs_from_leaf"] += _scalar(
        conn, "SELECT count(*) FROM l2_link l JOIN l1_lex_item i USING (item_id) WHERE "
              "l.key_stressed IS NOT i.key_stressed OR l.key_unstressed IS NOT i.key_unstressed "
              "OR l.key_fold IS NOT i.key_fold")
    v["l2_candidate_hash_missing"] += _scalar(conn, "SELECT count(*) FROM l2_link WHERE candidate_set_sha256 IS NULL")
    v["l2_refusal_status_mismatch"] += _scalar(
        conn, "SELECT count(*) FROM l2_link l JOIN l1_lex_item i USING (item_id) "
              "WHERE (i.refusal_code IS NOT NULL) != (l.status = 'refused')")
    v["l2_unavailable_with_candidates"] += _scalar(
        conn, "SELECT count(*) FROM l2_link l WHERE l.status = 'unavailable' AND EXISTS "
              "(SELECT 1 FROM l2_candidate c WHERE c.link_id = l.link_id)")
    v["l2_lexeme_without_resolution"] += _scalar(
        conn, "SELECT count(*) FROM l2_link l WHERE l.lexeme_id IS NOT NULL AND NOT (l.status = 'exact' OR "
              "(l.status = 'held' AND EXISTS (SELECT 1 FROM l2_adjudication a WHERE "
              "a.adjudication_id = l.adjudication_id AND a.state = 'admitted')))")
    v["l2_exact_not_single_eligible"] += _scalar(
        conn, "SELECT count(*) FROM l2_link l WHERE l.status = 'exact' AND NOT ("
              "l.lexeme_id IS NOT NULL AND "
              "(SELECT count(*) FROM l2_candidate c WHERE c.link_id = l.link_id AND c.dropped_by_rule IS NULL "
              " AND c.eligibility = 'eligible') = 1 AND "
              "(SELECT count(*) FROM l2_candidate c WHERE c.link_id = l.link_id AND c.dropped_by_rule IS NULL "
              " AND c.eligibility = 'unknown') = 0 AND "
              "EXISTS (SELECT 1 FROM l2_candidate c WHERE c.link_id = l.link_id AND c.dropped_by_rule IS NULL "
              " AND c.lexeme_id = l.lexeme_id))")
    v["l2_split_without_two_children"] += _scalar(
        conn, "SELECT count(*) FROM l2_link l WHERE l.status = 'split' AND "
              "(SELECT count(*) FROM l1_lex_item c WHERE c.parent_item_id = l.item_id) < 2")
    for link_id, stored in _rows(conn, "SELECT link_id, candidate_set_sha256 FROM l2_link "
                                       "WHERE candidate_set_sha256 IS NOT NULL"):
        if candidate_set_sha256(conn, link_id) != stored:
            v["l2_candidate_hash_mismatch"] += 1
    for link_id, target, fingerprint, state in _rows(
            conn, "SELECT link_id, target_lexeme_id, input_fingerprint, state FROM l2_adjudication"):
        if state == "invalidated":
            continue
        if link_id is None:
            v["l2_adjudication_unbound"] += 1
            continue
        row_sha, cand_sha = conn.execute(
            "SELECT i.row_sha256, l.candidate_set_sha256 FROM l2_link l JOIN l1_lex_item i USING (item_id) "
            "WHERE l.link_id = ?", (link_id,)).fetchone()
        if adjudication_input_fingerprint(row_sha, cand_sha) != fingerprint:
            v["l2_adjudication_fingerprint_drift"] += 1
        if not _scalar(conn, "SELECT count(*) FROM l2_candidate WHERE link_id = ? AND lexeme_id = ? "
                             "AND dropped_by_rule IS NULL", (link_id, target)):
            v["l2_adjudication_target_not_candidate"] += 1
    report.counts["link_status"] = dict(sorted(Counter(
        status for (status,) in _rows(conn, "SELECT status FROM l2_link")).items()))
    report.counts["adjudication_state"] = dict(sorted(Counter(
        state for (state,) in _rows(conn, "SELECT state FROM l2_adjudication")).items()))
    report.counts["l3_card_input"] = _scalar(conn, "SELECT count(*) FROM l3_card_input")


def _check_lookup(conn: Any, report: VerifyReport, meta: Mapping[str, Any]) -> None:
    v = report.violations
    manifests = meta.get("transform_manifest", {})
    expected_versions: dict[str, str] = {}
    for source_id, manifest in manifests.items():
        if isinstance(manifest, Mapping):
            parser = manifest.get("parser")
            if isinstance(parser, Mapping) and isinstance(parser.get("version"), str):
                expected_versions[source_id] = parser["version"]

    for prov_id, source_id, raw_locator, native_id, parser_version, unit_source in _rows(
        conn,
        "SELECT p.provenance_id, p.source_id, p.raw_locator, p.source_native_id, "
        "p.parser_version, u.source_id FROM lookup_provenance p "
        "JOIN l1_source_unit u USING (unit_id) ORDER BY p.provenance_id",
    ):
        if transforms.excluded_phase1_source(source_id):
            v["phase1_source_excluded"] += 1
        if source_id != unit_source:
            v["lookup_provenance_source_mismatch"] += 1
        if prov_id != source_row_id("provenance", source_id, raw_locator, native_id):
            v["lookup_provenance_id_mismatch"] += 1
        expected_ver = expected_versions.get(source_id)
        if expected_ver is not None and parser_version != expected_ver:
            v["lookup_provenance_parser_version_mismatch"] += 1

    # SUM-11 / Pravopys must never appear in any normative lookup table.
    excluded_placeholders = ",".join("?" for _ in EXCLUDED_SLOVNYK_SLUGS)
    v["phase1_source_excluded"] += _scalar(
        conn,
        f"SELECT count(*) FROM lookup_slovnyk WHERE lower(dictionary_slug) IN ({excluded_placeholders})",
        EXCLUDED_SLOVNYK_SLUGS,
    )

    # ULIF authentication and deterministic form IDs.
    v["ulif_unauthenticated_forms_present"] += _scalar(
        conn,
        "SELECT count(*) FROM lookup_ulif_forms f JOIN lookup_ulif_auth a ON a.entry_id = f.entry_id "
        "WHERE a.auth_status IS NOT NULL",
    )
    for form_row_id, entry_id, source_ordinal in _rows(
        conn, "SELECT form_row_id, entry_id, source_ordinal FROM lookup_ulif_forms ORDER BY form_row_id",
    ):
        if form_row_id != source_row_id("ulif_form", str(entry_id), str(source_ordinal)):
            v["ulif_form_id_mismatch"] += 1

    # VESUM hidden-marker consistency.
    marker_placeholders = ",".join("?" for _ in _HIDDEN_VESUM_MARKERS)
    v["vesum_hidden_marker_mismatch"] += _scalar(
        conn,
        "SELECT count(*) FROM lookup_vesum_forms f WHERE f.has_hidden_marker != ("
        "SELECT CASE WHEN EXISTS (SELECT 1 FROM lookup_vesum_markers m WHERE m.form_id = f.form_id "
        f"AND m.marker IN ({marker_placeholders})) THEN 1 ELSE 0 END)",
        _HIDDEN_VESUM_MARKERS,
    )

    # VTS footer quarantine and partition integrity.
    v["vts_footerless_not_quarantined"] += _scalar(
        conn, "SELECT count(*) FROM lookup_vts_entries WHERE has_source_footer = 0 AND quarantined = 0",
    )
    v["vts_quarantined_entry_has_partitions"] += _scalar(
        conn,
        "SELECT count(*) FROM lookup_vts_partitions p JOIN lookup_vts_entries e USING (source_id) "
        "WHERE e.quarantined = 1",
    )
    v["vts_quarantined_entry_missing_record"] += _scalar(
        conn,
        "SELECT count(*) FROM lookup_vts_entries e LEFT JOIN lookup_vts_quarantine q USING (source_id) "
        "WHERE e.quarantined = 1 AND q.source_id IS NULL",
    )
    for part_id, source_id, rule_mode, ordinal, body_text in _rows(
        conn,
        "SELECT partition_id, source_id, rule_mode, partition_ordinal, body_text "
        "FROM lookup_vts_partitions ORDER BY partition_id",
    ):
        if part_id != source_row_id("vts_partition", str(source_id), rule_mode, str(ordinal)):
            v["vts_partition_id_mismatch"] += 1
        if body_text and "Джерело:" in body_text:
            v["vts_footer_leaked_into_meaning"] += 1

    # SUM-20 mirror deterministic partition IDs and footer hygiene.
    for part_id, article_id, rule_mode, ordinal, body_text in _rows(
        conn,
        "SELECT partition_id, article_id, rule_mode, partition_ordinal, body_text "
        "FROM lookup_sum20_mirror_partitions ORDER BY partition_id",
    ):
        if part_id != source_row_id("sum20_mirror_partition", str(article_id), rule_mode, str(ordinal)):
            v["sum20_mirror_partition_id_mismatch"] += 1
        if body_text and "Джерело:" in body_text:
            v["sum20_mirror_footer_leaked_into_meaning"] += 1

    # Slovnyk secondary witness quarantine invariants.
    v["slovnyk_footerless_not_quarantined"] += _scalar(
        conn, "SELECT count(*) FROM lookup_slovnyk WHERE has_source_footer = 0 AND quarantined = 0",
    )
    v["slovnyk_quarantined_row_has_text"] += _scalar(
        conn, "SELECT count(*) FROM lookup_slovnyk WHERE quarantined = 1 AND text IS NOT NULL",
    )

    # Hrinchenko must remain strictly pre-Soviet witness.
    v["grinchenko_role_invalid"] += _scalar(
        conn, "SELECT count(*) FROM lookup_grinchenko WHERE evidence_role != 'pre_soviet_witness'",
    )

    # Counts-only telemetry (never lexical text).
    lookup_counts: dict[str, int] = {}
    for table in _LOOKUP_TABLES:
        count = int(_scalar(conn, f"SELECT count(*) FROM {table}"))
        if count:
            lookup_counts[table] = count
    if lookup_counts:
        report.counts["lookup_rows"] = lookup_counts
    vts_quarantined = int(_scalar(conn, "SELECT count(*) FROM lookup_vts_quarantine"))
    slovnyk_quarantined = int(_scalar(conn, "SELECT count(*) FROM lookup_slovnyk WHERE quarantined = 1"))
    report.counts["vts_quarantined"] = vts_quarantined
    quarantined_by_source = {
        k: count for k, count in (("vts", vts_quarantined), ("slovnyk", slovnyk_quarantined)) if count
    }
    if quarantined_by_source:
        report.counts["quarantined_by_source"] = quarantined_by_source


def verify_generation(conn: Any, *, binding: transforms.TransformBinding = transforms.DEFAULT_BINDING,
                      expect_status: str | None = None) -> VerifyReport:
    """Run every invariant. ``expect_status`` pins ``candidate`` (pre-publish) or ``published``."""
    try:
        meta = read_meta(conn)
    except MetaMalformed:
        report = VerifyReport(None)
        report.violations["meta_malformed"] += 1
        return report
    report = VerifyReport(None if meta is None else meta.get("generation"))
    v = report.violations
    integrity = conn.execute("PRAGMA integrity_check").fetchall()
    if integrity != [("ok",)]:
        v["sqlite_integrity"] += 1
    v["sqlite_foreign_keys"] += len(conn.execute("PRAGMA foreign_key_check").fetchall())
    if meta is None:
        v["meta_missing"] += 1
        return report
    if meta.get("generation_schema_version") != GENERATION_SCHEMA_VERSION:
        v["meta_generation_schema_version_mismatch"] += 1
        return report
    if expect_status is not None and meta["status"] != expect_status:
        v["meta_status_unexpected"] += 1
    if meta["normalizer_digest"] != transforms.normalizer_digest(binding):
        v["meta_normalizer_digest_differs_from_verifier"] += 1
        return report
    if sha256_canonical(meta["input_manifest"]) != meta["input_manifest_sha256"]:
        v["meta_input_manifest_sha256_mismatch"] += 1
    if sha256_canonical(meta["normalizer_manifest"]) != meta["normalizer_digest"]:
        v["meta_normalizer_manifest_mismatch"] += 1
    for source_id, manifest in meta["transform_manifest"].items():
        if sha256_canonical(manifest) != meta["l1_transform_digests"].get(source_id):
            v["meta_transform_manifest_mismatch"] += 1
    _check_l1(conn, report, meta, binding)
    _check_l2(conn, report)
    _check_lookup(conn, report, meta)
    if "sources" in meta["input_manifest"] and "stores" in meta["input_manifest"]:
        digest = logical_sha256(conn, meta["input_manifest"], meta["l1_transform_digests"],
                                meta["store_fingerprints"], meta["resolver_version"])
        report.counts["logical_sha256"] = digest
        if meta["status"] == "published" and digest != meta["logical_sha256"]:
            v["logical_sha256_mismatch"] += 1
    else:
        v["meta_input_manifest_incomplete"] += 1
    if meta["status"] == "published" and report.ok and meta["verify_receipt_sha256"] != report.receipt_sha256():
        v["verify_receipt_sha256_mismatch"] += 1
    return report


def receipt_text(report: VerifyReport) -> str:
    return json.dumps(report.receipt(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
