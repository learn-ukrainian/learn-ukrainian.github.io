"""Read-only source access for pilot word-card assembly (#8981).

Everything here reads the frozen pilot inputs and the held `sources.db` / `vesum.db` / ULIF raw-response cache
without writing to them. Four jobs: row access that records the digest of every row and query result a build
consumes, authentication of the derived `ulif_forms` rows against the held raw paradigm page, the ULIF paradigm
model (slot keys, withholding classes) and the VESUM↔ULIF identity match of `docs/atlas/word-cards/identity.md` §4.

No Ukrainian text is produced here: every returned string is a verbatim source value.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import OrderedDict, defaultdict
from pathlib import Path
from typing import TypeVar
from urllib.parse import quote

from lu_machinery.lib.readonly_sqlite import SQLiteConnection

from scripts.atlas import word_card_foundation as foundation
from scripts.lexicon import ulif_raw_cache
from scripts.lexicon.runner import ulif_dictua_parse
from scripts.wiki.sources_db import compute_ulif_entry_fingerprint

ACUTE = "́"
CASES = ("v_naz", "v_rod", "v_dav", "v_zna", "v_oru", "v_mis", "v_kly")
GENDERS = ("m", "f", "n")
TENSES = ("inf", "pres", "futr", "past", "impr")
PERSONS = ("1", "2", "3")
RELATED_FORMS = ("adjp", "advp", "impers")
VOICES = ("actv", "pasv")
# Canonical slot order: tense, case, number, gender, person.
INFLECTION_ORDER = TENSES + CASES + ("s", "p") + GENDERS + PERSONS
SLOT_VOCABULARY = frozenset(INFLECTION_ORDER)
SLOT_ORDER = INFLECTION_ORDER + RELATED_FORMS + VOICES
HIDDEN_MARKERS = ("bad", "obsc", "subst")
# VESUM tag tokens that mark an entry flag (proper name, abbreviation, register/variant marking).
VARIANT_TAGS = frozenset({"var", "arch", "rare", "long", "short", "slang", "vulg", "bad", "obsc", "subst", "ranim", "rinanim"})
FORMS_PARSER_VERSION = ulif_dictua_parse.ULIF_FORMS_PARSER_VERSION
# `ulif_forms` columns the parser determines; compared with the parse of the held raw page (ulif_forms.py).
FORM_COLUMNS = ("entry_key", "form_unstressed", "form_stressed", "stress_vowel_indices", "grammatical_tags",
                "unmapped_labels", "variant_order", "preposition", "marked_asterisk", "is_lemma", "is_invariable",
                "dual_stress_flag", "pedagogical_stressed_form")
JSON_COLUMNS = frozenset({"stress_vowel_indices", "grammatical_tags", "unmapped_labels"})
FLAG_COLUMNS = frozenset({"marked_asterisk", "is_lemma", "is_invariable", "dual_stress_flag"})
EXTRACTION = {
    "ulif_entry": "ulif-dictua-v2",
    "ulif_forms": FORMS_PARSER_VERSION,
    "ulif_section": "ulif-dictua-v2",
    "vesum": "vesum-reingest-v2",
    "puls": "puls-cefr-v1",
    "frazeolohichnyi": "frazeolohichnyi-v1",
    "uws": "atlas0-migration",
    "grac": "grac-lemma-snapshot-v1",
    "dmklinger": "dmklinger-uk-en-v1",
    "slovnyk_me": "slovnyk-ukreng-literal-v1",
    "textbooks": "example-sentence-span-v1",
    "literary_corpus": "example-sentence-span-v1",
}
# Spelling-keyed tables read by exact word (`entry_rows`).
ENTRY_TABLES = frozenset({"grinchenko", "dmklinger_uk_en", "sum11"})
ROMAN_PARTITION = re.compile(r"(?:^|\s)([IVX]+)(?=[.\s])")
# The locator a1_card_examples gives an example sentence: table, source file and chunk, row id and the span.
EXAMPLE_LOCATOR = re.compile(
    r"(?P<table>textbooks|literary_texts):(?P<record>.+):(?P<id>\d+) \[text:(?P<start>\d+):(?P<end>\d+)\]")


class SourceAuthenticityError(foundation.Refusal):
    """A held authoritative object the build needs is missing or corrupt: the build stops (fixed diagnostics)."""


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def unstressed(text: str) -> str:
    return nfc(text.replace(ACUTE, ""))


def norm_v1(value: str) -> str:
    """norm-v1: NFC, combining acute kept, lower-cased, whitespace collapsed, trailing punctuation cut."""
    text = nfc(value).lower().strip().rstrip(".,;:!?")
    return " ".join(text.split())


def stress_forms(head: str) -> list[str]:
    """Every single-stress reading of a headword: one mark per word part.

    A part printed with several marks (`по́ми́лка`) declares a doublet; a compound
    with one mark per part (`вряди́-годи́`) is one reading. Order is stable.
    """
    parts = re.split(r"([\s-]+)", nfc(head))
    options = []
    for part in parts:
        positions = [i for i, ch in enumerate(part) if ch == ACUTE]
        if len(positions) <= 1:
            options.append([part])
            continue
        plain = part.replace(ACUTE, "")
        variants = []
        for keep in positions:
            # Rebuild with only this mark: count the letters before it in the plain word.
            letters_before = sum(1 for ch in part[:keep] if ch != ACUTE)
            variants.append(plain[:letters_before] + ACUTE + plain[letters_before:])
        options.append(variants)
    forms = [""]
    for choices in options:
        forms = [prefix + choice for prefix in forms for choice in choices]
    seen = []
    for form in forms:
        if form not in seen:
            seen.append(form)
    return seen


def row_dict(row) -> dict:
    return {key: row[key] for key in row.keys()}  # noqa: SIM118 - sqlite3.Row iterates values, not keys


def query_vesum_forms(connection: SQLiteConnection, lemma: str) -> sqlite3.Cursor:
    """Read one exact VESUM lemma using the word-card visibility rules."""
    return connection.execute(
        "SELECT f.id, f.entry_id, f.word_form, f.lemma, f.pos, f.tags, f.source_comment FROM forms_all AS f "
        "WHERE f.lemma=? AND NOT EXISTS (SELECT 1 FROM form_markers AS m WHERE m.form_id=f.id "
        f"AND m.marker IN ({','.join('?' * len(HIDDEN_MARKERS))})) ORDER BY f.entry_id, f.id",
        (lemma, *HIDDEN_MARKERS),
    )


def _raw_sha(ref) -> str | None:
    """The digest of a `sha256:<hex>` raw-cache reference, or None when the reference is malformed."""
    if not isinstance(ref, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", ref):
        return None
    return ref.removeprefix("sha256:")


def _comparable(row: dict) -> tuple:
    """A form row as the parser determines it: JSON columns decoded, flags as booleans."""
    out = []
    for column in FORM_COLUMNS:
        value = row[column]
        if column in JSON_COLUMNS and isinstance(value, str):
            value = json.loads(value or "[]")
        elif column in FLAG_COLUMNS:
            value = bool(value)
        out.append(value)
    return tuple(out)


_K = TypeVar("_K")
_V = TypeVar("_V")


class PilotSources:
    """Read-only handles for the held sources plus per-entry caches and the consumed-input ledger.

    `consumed` maps every row lookup and query a build made to the digest of its result, empty results included,
    so the build identity covers candidate and absence evidence, not only the frozen anchor rows.
    """

    _CACHE_LIMIT = 4096

    def __init__(self, sources: SQLiteConnection, vesum: SQLiteConnection, raw_cache: SQLiteConnection,
                 meaning_cache_root: Path | None = None, *, grac: SQLiteConnection | None = None):
        self.sources = sources
        self.vesum = vesum
        self.raw_cache = raw_cache
        self.meaning_cache_root = meaning_cache_root
        self.grac = grac
        self.sources.row_factory = sqlite3.Row
        self.vesum.row_factory = sqlite3.Row
        if grac is not None:
            grac.row_factory = sqlite3.Row
        self._forms: OrderedDict[int, dict] = OrderedDict()
        self._homonyms: OrderedDict[str, list[dict]] = OrderedDict()
        self._vesum: OrderedDict[str, list[dict]] = OrderedDict()
        self._parsed_ulif: OrderedDict[tuple[str, int, bool], dict] = OrderedDict()
        self._esum_by_lemma: dict[str, list[dict]] | None = None
        self._grac_snapshot: dict | None = None
        self.consumed: dict[str, str] = {}

    def _cache_get(self, cache: OrderedDict[_K, _V], key: _K) -> _V | None:
        value = cache.get(key)
        if value is not None:
            cache.move_to_end(key)
        return value

    def _cache_put(self, cache: OrderedDict[_K, _V], key: _K, value: _V) -> None:
        cache[key] = value
        cache.move_to_end(key)
        while len(cache) > self._CACHE_LIMIT:
            cache.popitem(last=False)

    def begin(self) -> None:
        """Start a build's consumed-input ledger (caches stay: the held sources are read in one transaction)."""
        self.consumed = {}

    def _use(self, key: str, value) -> None:
        self.consumed[key] = foundation.digest(value)

    def consumed_digest(self) -> str:
        return foundation.digest(dict(sorted(self.consumed.items())))

    # --- ESUM
    def esum_rows(self, lemma: str) -> list[dict]:
        """Serve exact-lemma ESUM rows from a once-per-run map (FTS5 has no lemma equality index)."""
        if self._esum_by_lemma is None:
            by_lemma: dict[str, list[dict]] = defaultdict(list)
            for row in self.sources.execute("SELECT rowid AS record_id,* FROM esum_etymology ORDER BY rowid"):
                item = row_dict(row)
                by_lemma[item["lemma"]].append(item)
            self._esum_by_lemma = dict(by_lemma)
        return list(self._esum_by_lemma.get(lemma, ()))

    # --- ULIF
    def _cached_ulif_parse(self, page_sha: str, homonym_index: int, *, strict_utf8: bool = False) -> dict | None:
        cached = self._cache_get(self._parsed_ulif, (page_sha, homonym_index, True))
        if cached is not None:
            return cached
        if not strict_utf8:
            return self._cache_get(self._parsed_ulif, (page_sha, homonym_index, False))
        return None

    def _parse_ulif_bytes(
        self, page_sha: str, page: bytes, homonym_index: int, *, strict_utf8: bool = False,
    ) -> dict:
        try:
            text = page.decode("utf-8")
            used_strict = True
        except UnicodeDecodeError:
            if strict_utf8:
                raise
            text = page.decode("utf-8", errors="replace")
            used_strict = False
        parsed = ulif_dictua_parse.parse_ulif_entry(text, homonym_index=homonym_index)
        self._cache_put(self._parsed_ulif, (page_sha, homonym_index, used_strict), parsed)
        return parsed

    def parse_ulif_page(
        self, page_sha: str, homonym_index: int, locator: str, *, strict_utf8: bool = False,
    ) -> dict:
        """Fetch and parse one held ULIF paradigm page once per (page_sha, homonym_index)."""
        cached = self._cached_ulif_parse(page_sha, homonym_index, strict_utf8=strict_utf8)
        if cached is not None:
            return cached
        page = self._raw(page_sha, locator)
        return self._parse_ulif_bytes(page_sha, page, homonym_index, strict_utf8=strict_utf8)

    def homonyms(self, normalized_query: str) -> list[dict]:
        if normalized_query not in self._homonyms:
            rows = self.sources.execute(
                "SELECT * FROM ulif_dictua_entries WHERE normalized_query=? AND homonym_checked=1 AND status='ok' "
                "ORDER BY homonym_index, id",
                (normalized_query,),
            )
            self._cache_put(self._homonyms, normalized_query, [row_dict(r) for r in rows])
        else:
            self._homonyms.move_to_end(normalized_query)
        rows = self._homonyms[normalized_query]
        self._use(f"ulif_homonyms:{normalized_query}", rows)
        return rows

    def forms(self, entry_id: int) -> list[dict] | None:
        """The entry's `ulif_forms` rows when they authenticate against the held raw page, else None.

        `forms_status` names why rows were refused; refused rows are never attached or compared.
        """
        evidence = self._forms_evidence(entry_id)
        return evidence["rows"] if evidence["status"] is None else None

    def forms_status(self, entry_id: int) -> str | None:
        return self._forms_evidence(entry_id)["status"]

    def forms_failed(self, entry_id: int) -> str | None:
        return self._forms_evidence(entry_id)["failure"]

    def _forms_evidence(self, entry_id: int) -> dict:
        evidence = self._cache_get(self._forms, entry_id)
        if evidence is None:
            evidence = self._authenticate_forms(entry_id)
            self._cache_put(self._forms, entry_id, evidence)
        self._use(f"ulif_forms:{entry_id}", evidence["record"])
        return evidence

    def _authenticate_forms(self, entry_id: int) -> dict:
        """Authenticate derived rows with the existing fingerprint, raw-cache and parser mechanisms (ulif_forms.py).

        A missing or corrupt raw object stops the build (the authority is unavailable). Rows that disagree with the
        authority are refused for this entry: stale parser version or entry fingerprint (the materializer's
        `stale_*` states), a page digest other than the manifest's paradigm reference, or content other than the
        parse of the held page. The derived table never authenticates itself.
        """
        locator = f"ulif:ulif_dictua_entries:id:{entry_id}"
        entry = self.sources.execute("SELECT * FROM ulif_dictua_entries WHERE id=?", (entry_id,)).fetchone()
        if entry is None:
            raise SourceAuthenticityError(f"ULIF entry row missing for {locator}")
        sections = self.sources.execute(
            "SELECT id, kind, source_order, sense_or_group_id, payload_json FROM ulif_dictua_sections "
            "WHERE entry_id=? ORDER BY kind, source_order, id", (entry_id,)).fetchall()
        fingerprint = compute_ulif_entry_fingerprint(entry, sections)
        rows = [row_dict(r) for r in self.sources.execute(
            "SELECT * FROM ulif_forms WHERE entry_id=? ORDER BY id", (entry_id,))]
        failure = self.sources.execute(
            "SELECT reason FROM ulif_forms_failures WHERE entry_id=?", (entry_id,)).fetchone()
        failure = failure[0] if failure else None
        manifest_sha = _raw_sha(entry["raw_response_ref"])
        if manifest_sha is None:
            raise SourceAuthenticityError(f"ULIF raw response reference is malformed for {locator}")
        manifest = self._raw(manifest_sha, locator)
        try:
            manifest = json.loads(manifest)
        except (UnicodeDecodeError, json.JSONDecodeError):
            manifest = None
        if not isinstance(manifest, dict):
            raise SourceAuthenticityError(f"ULIF raw manifest sha256:{manifest_sha} for {locator} is not a manifest")
        page_sha, status = "", None
        homonym_index = int(entry["homonym_index"] or 1)
        if "paradigm" in manifest:
            page_sha = _raw_sha(manifest["paradigm"])
            if page_sha is None:
                raise SourceAuthenticityError(f"ULIF paradigm reference is malformed in sha256:{manifest_sha}")
            cached = self._cached_ulif_parse(page_sha, homonym_index)
            if cached is not None:
                expected = cached["forms"]
            else:
                page = self._raw(page_sha, locator)
                try:
                    expected = self._parse_ulif_bytes(page_sha, page, homonym_index)["forms"]
                except Exception:  # any parser failure refuses the derived rows, as the runner does
                    expected, status = None, "parse_failed"
        else:
            # The runner's `raw_entry_page_absent` path: one base row from the stored header (ulif_forms.py).
            expected = [ulif_dictua_parse.base_lemma_row(
                entry["canonical_headword"] or "", entry["grammatical_label"] or "", homonym_index=homonym_index,
                is_invariable=False)] if entry["canonical_headword"] else []
        if status is None and rows:
            if any(r["parser_version"] != FORMS_PARSER_VERSION for r in rows):
                status = "stale_parser_version"
            elif any(r["source_entry_fingerprint"] != fingerprint for r in rows):
                status = "stale_source_snapshot"
            elif any((r["source_page_sha256"] or "") != page_sha for r in rows):
                status = "page_lineage_mismatch"
            elif [_comparable(r) for r in rows] != [_comparable(e) for e in expected]:
                status = "content_mismatch"
        elif status is None and not failure and expected:
            status = "content_mismatch"  # the authority prints forms the derived table does not hold
        record = {"rows": rows, "failure": failure, "fingerprint": fingerprint, "manifest": manifest_sha,
                  "page": page_sha, "parser": FORMS_PARSER_VERSION, "status": status}
        return {"rows": rows, "status": status, "failure": failure, "page": page_sha, "record": record}

    def _raw(self, sha: str, locator: str) -> bytes:
        try:
            body = ulif_raw_cache.get(sha, conn=self.raw_cache)
        except ValueError as error:
            raise SourceAuthenticityError(f"ULIF raw object sha256:{sha} for {locator} is corrupt") from error
        if body is None:
            raise SourceAuthenticityError(f"ULIF raw object sha256:{sha} for {locator} is missing from the raw cache")
        return body

    # --- VESUM
    def vesum_forms(self, lemma: str) -> list[dict]:
        """Visible forms (hidden markers excluded, the `forms` view's rule) of every entry with this lemma."""
        if lemma not in self._vesum:
            rows = query_vesum_forms(self.vesum, lemma)
            self._cache_put(self._vesum, lemma, [row_dict(row) for row in rows])
        else:
            self._vesum.move_to_end(lemma)
        rows = self._vesum[lemma]
        self._use(f"vesum_forms:{lemma}", rows)
        return rows

    def vesum_canonical_sha(self) -> str:
        row = self.vesum.execute(
            "SELECT value FROM vesum_build_metadata WHERE key='canonical_jsonl_sha256'"
        ).fetchone()
        return row[0]

    # --- spelling-keyed dictionary rows (English glosses, heritage, contrast)
    def entry_rows(self, table: str, lemma: str) -> list[dict]:
        """Exact-spelling rows of one spelling-keyed table, in row order (empty results recorded too).

        The word indexes use COLLATE NOCASE; the indexed NOCASE probe is paired with an exact match.
        """
        if table not in ENTRY_TABLES:
            raise ValueError(f"unsupported entry table {table}")
        rows = [row_dict(r) for r in self.sources.execute(
            f"SELECT rowid AS record_id,* FROM {table} WHERE word=? COLLATE NOCASE AND word=? ORDER BY rowid",
            (lemma, lemma))]
        self._use(f"projection:{table}:{lemma}", rows)
        return rows

    def slovnyk_rows(self, lemma: str) -> defaultdict[str, list[dict]]:
        """slovnyk.me reference rows of the spelling for the synonym, phraseology, proverb and ukreng dictionaries."""
        rows: defaultdict[str, list[dict]] = defaultdict(list)
        for row in self.sources.execute(
            "SELECT * FROM slovnyk_me_entries WHERE normalized_word=? "
            "AND +dictionary_slug IN ('synonyms','phraseology','proverbs','ukreng') ORDER BY id", (lemma,),
        ):
            item = row_dict(row)
            rows[item["dictionary_slug"]].append(item)
        self._use(f"projection:slovnyk:{lemma}", dict(rows))
        return rows

    def slovnyk_full(self, row: dict) -> tuple[str | None, str | None]:
        """The authenticated full slovnyk.me witness of a row, or the reason it is unavailable (never fetched)."""
        from scripts.atlas import word_card_meanings as meanings

        text, reason = meanings.full_slovnyk(row, self.meaning_cache_root)
        self._use(f"projection:slovnyk_full:{row['id']}", {"text": text, "reason": reason})
        return text, reason

    def example_span(self, locator: str) -> str:
        """The verbatim source text at an example locator (stress marks and spacing as the row prints them)."""
        match = EXAMPLE_LOCATOR.fullmatch(locator)
        if match is None:
            raise SourceAuthenticityError("Malformed example locator")
        table = match.group("table")  # one of the two fixed corpus tables named by EXAMPLE_LOCATOR
        row = self.sources.execute(f"SELECT source_file, chunk_id, text FROM {table} WHERE id=?",
                                   (int(match.group("id")),)).fetchone()
        start, end = int(match.group("start")), int(match.group("end"))
        if (row is None or f"{row['source_file']}:{row['chunk_id']}" != match.group("record")
                or not 0 <= start < end <= len(row["text"] or "")):
            raise SourceAuthenticityError("Example locator does not resolve to its source row")
        span = str(row["text"])[start:end]
        self._use(f"example_span:{locator}", span)
        return span

    # --- GRAC frequency (offline wordlist snapshot, scripts/ingest/grac_frequency_ingest.py)
    def _grac_rows(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        """Rows of one snapshot query; an unbound snapshot or another schema refuses (typed, fixed diagnostic)."""
        if self.grac is None:
            raise SourceAuthenticityError("The GRAC frequency snapshot is not bound; frequency is read only offline")
        try:
            return self.grac.execute(sql, params).fetchall()
        except sqlite3.Error:
            raise SourceAuthenticityError("The GRAC frequency snapshot is unreadable or not a wordlist snapshot") \
                from None

    def grac_snapshot(self) -> dict:
        """The snapshot's identity: retrieval provenance, request bounds, cursors and per-attribute counts.

        Read once per held connection (the snapshot is read-only) and recorded as a consumed read on every call.
        """
        from scripts.rag.source_query import GRAC_CORPUS

        if self._grac_snapshot is not None:
            self._use("grac_snapshot", self._grac_snapshot)
            return self._grac_snapshot
        tables = {name: [list(r) for r in self._grac_rows(f"SELECT * FROM {name} ORDER BY {order}")]
                  for name, order in (("provenance", "attr, page"), ("request_bounds", "attr, page"),
                                      ("checkpoint", "attr"), ("frequency_cursor", "attr"))}
        counts = [list(r) for r in self._grac_rows("SELECT attr, COUNT(*) FROM items GROUP BY attr ORDER BY attr")]
        cursor = self._grac_rows("SELECT next_max_freq FROM frequency_cursor WHERE attr='lemma'")
        done = self._grac_rows("SELECT complete FROM checkpoint WHERE attr='lemma'")
        floor = self._grac_rows("SELECT MIN(min_freq) FROM provenance WHERE attr='lemma' AND corpus=?",
                                (GRAC_CORPUS,))[0][0]
        if not cursor or not done or floor is None:
            raise SourceAuthenticityError("The GRAC frequency snapshot holds no lemma wordlist")
        complete = bool(done[0][0])
        snapshot = {"sha256": foundation.digest({"tables": tables, "counts": counts}), "corpus": GRAC_CORPUS,
                    "complete": complete, "floor": int(floor) if complete else int(cursor[0][0]) + 1}
        self._grac_snapshot = snapshot
        self._use("grac_snapshot", snapshot)
        return snapshot

    def grac_lemma(self, lemma: str) -> dict | None:
        """The exact lemma row of the snapshot with its retrieval provenance, or None (unknown, never zero)."""
        from scripts.rag.source_query import GRAC_CORPUS

        rows = self._grac_rows(
            "SELECT i.str, i.frq, i.relfreq, i.page, p.corpus, p.api_version, p.manatee_version, p.min_freq "
            "FROM items i JOIN provenance p ON p.attr=i.attr AND p.page=i.page "
            "WHERE i.attr='lemma' AND i.str=? AND p.corpus=?", (lemma, GRAC_CORPUS))
        row = row_dict(rows[0]) if rows else None
        self._use(f"grac_lemma:{lemma}", row)
        return row


# --- ULIF paradigm model --------------------------------------------------------------------------

def ulif_slot(tags: list[str]) -> tuple[str, ...] | None:
    """Slot key of a ULIF form row, or None when the row is not a grammatical slot."""
    tokens = [t for t in tags if t in SLOT_VOCABULARY or t in RELATED_FORMS or t in VOICES]
    return slot_key(tokens) if tokens else None


def slot_key(tokens: list[str]) -> tuple[str, ...]:
    return tuple(sorted(set(tokens), key=SLOT_ORDER.index))


def slot_name(slot: tuple[str, ...]) -> str:
    """`v_naz.s`."""
    return ".".join(slot)


def ulif_paradigm(forms: list[dict], *, pronoun: bool = False, numeral: bool = False) -> dict:
    """Group an entry's ULIF form rows into slots.

    Returns {slots: {slot: {forms, stressed, rows, withheld[]}}, uncertain_only: {...}}. A slot is withheld
    when any of its rows is asterisk-marked, preposition-bound or carries unmapped labels (C2 spec,
    REVIEW_BUILD.md §5); withheld slots keep their reason codes and rows as evidence, never as accepted forms.
    """
    slots: dict[tuple[str, ...], dict] = {}
    for row in forms:
        if row["is_lemma"]:
            continue
        tags = json.loads(row["grammatical_tags"])
        slot = ulif_slot(tags)
        if slot is None:
            continue
        item = slots.setdefault(slot, {"forms": [], "stressed": [], "rows": [], "withheld": [], "uncertain": []})
        plain = unstressed(row["form_unstressed"] or row["form_stressed"])
        item["rows"].append(row["id"])
        if row["marked_asterisk"]:
            # An asterisk marks a form ULIF itself flags as uncertain: evidence, never a member of the form set.
            item["withheld"].append("asterisk_marked")
            if plain not in item["uncertain"]:
                item["uncertain"].append(plain)
        else:
            if plain not in item["forms"]:
                item["forms"].append(plain)
            stressed = nfc(row["form_stressed"])
            if stressed not in item["stressed"]:
                item["stressed"].append(stressed)
        if row["preposition"]:
            item["withheld"].append("preposition_bound")
        if json.loads(row["unmapped_labels"] or "[]"):
            item["withheld"].append("unmapped_label")
    for item in slots.values():
        item["withheld"] = sorted(set(item["withheld"]))
        item["forms"].sort()
        item["uncertain"].sort()
    # A slot with no certain form takes no part in comparison or acceptance; its rows stay as withheld evidence.
    return {"pronoun": pronoun, "numeral": numeral,
            "slots": {slot: item for slot, item in slots.items() if item["forms"]},
            "uncertain_only": {slot: item for slot, item in slots.items() if not item["forms"]}}


def vesum_slot(tokens: list[str], keep_gender: bool, *, include_related: bool = False) -> tuple[str, ...] | None:
    chosen = [t for t in tokens if t in SLOT_VOCABULARY or (include_related and t == "impers")]
    if {"pron", "pers"} <= set(tokens):
        chosen = [t for t in chosen if t not in PERSONS]
    if not chosen:
        return None
    # VESUM leaves the singular implicit (`noun:inanim:m:v_naz`, `verb:imperf:past:m`).
    if any(c in CASES or c in GENDERS for c in chosen) and "p" not in chosen and "s" not in chosen:
        chosen.append("s")
    if not keep_gender:
        chosen = [t for t in chosen if t not in GENDERS]
    return slot_key(chosen) if chosen else None


def vesum_aspect_of(tags: list[str]) -> str | None:
    """`perf`, `imperf`, `both` (an entry printing both) or None, from the VESUM tags of one entry's rows."""
    tokens = {t for tag in tags for t in tag.split(":")}
    if {"perf", "imperf"} <= tokens:
        return "both"
    if "imperf" in tokens:
        return "imperf"
    if "perf" in tokens:
        return "perf"
    return None


def vesum_paradigm(rows: list[dict], keep_gender: bool) -> dict[int, dict]:
    """Per VESUM entry: {entry_id: {slots: {slot: {forms, tags}}, stress: set(), pos, flags, aspect}}.

    Every visible form of a slot is a member of its form set and every VESUM tag string stays with the slot: the
    source's own slots, forms and tags, never re-keyed by a variant marker.
    """
    entries: dict[int, dict] = {}
    for row in rows:
        entry = entries.setdefault(row["entry_id"], {"slots": {}, "stress": set(), "pos": row["pos"], "flags": set(),
                                                     "tags": []})
        tokens = row["tags"].split(":")
        entry["tags"].append(row["tags"])
        entry["flags"].update(t for t in tokens if t in {"prop", "abbr"} or t in VARIANT_TAGS)
        slot = vesum_slot(tokens, keep_gender, include_related=True)
        if slot is not None:
            item = entry["slots"].setdefault(slot, {"forms": set(), "tags": set()})
            item["forms"].add(unstressed(row["word_form"]))
            item["tags"].add(row["tags"])
        comment = row["source_comment"] or ""
        for token in re.split(r"[\s;,()]+", comment):
            if ACUTE in token and unstressed(token) == row["lemma"]:
                entry["stress"].add(nfc(token))
    for entry in entries.values():
        tags = entry.pop("tags")
        entry["personal_pronoun"] = entry["pos"] == "noun" and all(
            {"pron", "pers"} <= set(tag.split(":")) for tag in tags)
        entry["aspect"] = vesum_aspect_of(tags)
    return entries


def compare_paradigms(ulif: dict | None, vesum: dict) -> dict:
    """Paradigm signature of identity.md §4 step 2: ULIF's slot form sets against VESUM's for the same slots.

    relation: `equal` (the same slots with equal form sets; two invariable sides are equal), `subset` (every ULIF
    slot equals VESUM's and ULIF gives fewer slots) or `differs` (any ULIF slot whose form set is not VESUM's,
    a slot VESUM does not print included: `замка` vs `замку`). `unknown` when the ULIF forms did not authenticate.
    `slots` classifies inflection slots. Related verb forms remain displayed in the
    source paradigm under their own keys and do not decide the main verb's identity.
    """
    if ulif is None:
        return {"relation": "unknown", "slots": {}}
    u = {slot: set(item["forms"]) for slot, item in ulif["slots"].items()
         if not set(slot).intersection(RELATED_FORMS)}
    v = {slot: set(item["forms"]) for slot, item in vesum["slots"].items()
         if not set(slot).intersection(RELATED_FORMS)}
    # A case-only ULIF pronoun table has an implicit number only when the
    # corresponding VESUM personal-pronoun entry gives one number throughout.
    numbers = {token for slot in v for token in slot if token in {"s", "p"}}
    if (ulif.get("pronoun") and vesum.get("personal_pronoun") and len(numbers) == 1
            and u and all(len(slot) == 1 and slot[0] in CASES for slot in u)
            and all(any(case in slot for case in CASES) and numbers.intersection(slot) for slot in v)):
        number = next(iter(numbers))
        u = {slot_key([*slot, number]): forms for slot, forms in u.items()}
    # A case-only ULIF quantitative numeral table states no number. Align it
    # only with a VESUM entry whose every slot is one case plus the plural.
    elif (ulif.get("numeral") and u and v and all(len(slot) == 1 and slot[0] in CASES for slot in u)
          and all(len(slot) == 2 and slot[0] in CASES and slot[1] == "p" for slot in v)):
        u = {slot_key([*slot, "p"]): forms for slot, forms in u.items()}
    detail = {}
    for slot in sorted(set(u) | set(v)):
        if slot not in v:
            detail[slot] = "ulif_only_slot"
        elif slot not in u:
            detail[slot] = "vesum_only_slot"
        else:
            detail[slot] = "equal" if u[slot] == v[slot] else "differs"
    if any(c in {"differs", "ulif_only_slot"} for c in detail.values()) or (v and not u):
        relation = "differs"
    elif set(u) == set(v):
        relation = "equal"
    else:
        relation = "subset"
    return {"relation": relation, "slots": detail}


def aspect_compatible(ulif_aspect: str | None, vesum_aspect: str | None) -> bool:
    """identity.md §4 step 4: aspects must be equal; biaspectual matches either; an unstated aspect never excludes."""
    if ulif_aspect is None or vesum_aspect is None:
        return True
    return ulif_aspect == vesum_aspect or "both" in (ulif_aspect, vesum_aspect)


def match_identity(target_id: int, ulif_homonyms: dict[int, dict], vesum_entries: dict[int, dict]) -> dict:
    """VESUM↔ULIF match for one ULIF entry (identity.md §4 decision table).

    `ulif_homonyms` maps entry id -> {head: stressed headword, paradigm: ulif_paradigm() or None when the forms
    did not authenticate, aspect}; every entry is a checked ULIF homonym of the target's POS and proper/common
    class. `vesum_entries` maps VESUM entry id -> vesum_paradigm() item of the same POS and class. Paradigm and
    aspect compatibility are applied before stress; the method names what actually separated the candidates.
    Returns {confidence, method, vesum_entry (id or None), candidates[], basis, notes[], evidence{}}.
    """
    notes: list[str] = []
    if not vesum_entries:
        return {"confidence": "medium", "method": "unresolved", "vesum_entry": None, "candidates": [],
                "basis": "entry", "evidence": {},
                "notes": ["no VESUM entry for the spelling, part of speech and proper/common class; the card "
                          "follows the checked ULIF homonym division"]}

    def relation(ulif_id: int, vesum_id: int) -> str:
        return compare_paradigms(ulif_homonyms[ulif_id]["paradigm"], vesum_entries[vesum_id])["relation"]

    def grammar_ok(ulif_id: int, vesum_id: int) -> bool:
        return (relation(ulif_id, vesum_id) in {"equal", "subset"}
                and aspect_compatible(ulif_homonyms[ulif_id].get("aspect"), vesum_entries[vesum_id]["aspect"]))

    def stress_ok(ulif_id: int, vesum_id: int):
        stresses = vesum_entries[vesum_id]["stress"]
        if not stresses or not ulif_homonyms[ulif_id]["head"]:
            return None
        head = ulif_homonyms[ulif_id]["head"]
        return bool(({nfc(h) for h in stress_forms(head)} | {nfc(head)}) & stresses)

    evidence = {str(v): {"paradigm": relation(target_id, v),
                         "aspect": aspect_compatible(ulif_homonyms[target_id].get("aspect"),
                                                     vesum_entries[v]["aspect"]),
                         "stress": stress_ok(target_id, v)} for v in sorted(vesum_entries)}
    unknown = sorted(u for u, h in ulif_homonyms.items() if h["paradigm"] is None)
    if unknown:
        return {"confidence": "unresolved", "method": "unresolved", "vesum_entry": None,
                "candidates": sorted(vesum_entries), "basis": "paradigm", "evidence": evidence,
                "notes": ["the ULIF forms of this entry or of a homonym it competes with did not authenticate "
                          "against the held raw page; the ULIF row stays unattached to VESUM evidence"]}
    grammatical = [v for v in sorted(vesum_entries) if grammar_ok(target_id, v)]
    options = [v for v in grammatical if stress_ok(target_id, v) is not False]
    if not options:
        return {"confidence": "unresolved", "method": "unresolved", "vesum_entry": None,
                "candidates": sorted(vesum_entries), "basis": "paradigm", "evidence": evidence,
                "notes": ["no VESUM entry has an equal or subset paradigm, a compatible aspect and the stress of "
                          "this ULIF homonym; the ULIF row stays unattached to VESUM evidence"]}
    if len(options) > 1:
        return {"confidence": "unresolved", "method": "unresolved", "vesum_entry": None, "candidates": options,
                "basis": "paradigm", "evidence": evidence,
                "notes": ["several VESUM entries are compatible with this ULIF homonym; none is selected"]}
    partner = options[0]
    # Competitors excluded by stress alone: grammatically compatible, contradicted only by the stress evidence.
    stress_only = [v for v in grammatical if v != partner] + [
        u for u in sorted(ulif_homonyms) if u != target_id and grammar_ok(u, partner)
        and stress_ok(u, partner) is False]
    sharing = [u for u in sorted(ulif_homonyms) if u != target_id and grammar_ok(u, partner)
               and stress_ok(u, partner) is not False]
    if not sharing:
        if stress_only:
            return {"confidence": "medium", "method": "stress_only", "vesum_entry": partner, "candidates": [partner],
                    "basis": "stress", "evidence": evidence,
                    "notes": ["another candidate has an identical or compatible paradigm; only stress separates them"]}
        if len(ulif_homonyms) == 1 and len(vesum_entries) == 1:
            return {"confidence": "high", "method": "unique_match", "vesum_entry": partner, "candidates": [partner],
                    "basis": "paradigm", "evidence": evidence, "notes": notes}
        method = "stress_and_paradigm" if stress_ok(target_id, partner) else "paradigm_only"
        return {"confidence": "high", "method": method, "vesum_entry": partner, "candidates": [partner],
                "basis": "paradigm", "evidence": evidence, "notes": notes}
    heads = {nfc(ulif_homonyms[u]["head"]) for u in [target_id, *sharing]}
    if len(heads) == len(sharing) + 1:
        return {"confidence": "medium", "method": "stress_only", "vesum_entry": partner, "candidates": [partner],
                "basis": "stress", "evidence": evidence,
                "notes": ["other ULIF homonyms share this VESUM entry; only stress separates them"]}
    return {"confidence": "medium", "method": "paradigm_only", "vesum_entry": partner, "candidates": [partner],
            "basis": "paradigm", "evidence": evidence,
            "notes": ["dictionary-division split: several ULIF homonyms with identical stress and paradigm map to one "
                      "VESUM entry (identity.md §5 case D)"]}


# --- literal English glosses of a slovnyk.me ukreng article -----------------------------------------------

def ukreng_partitions(text: str) -> list[str]:
    """The Roman-numeral homonym partitions an article prints, in order (empty when it is unsplit)."""
    from scripts.atlas import word_card_meanings as meanings

    body = meanings.SOURCE_TAIL.sub("", text).partition(" ")[2]
    if not re.match(r"\s*[IVX]+(?=[.\s])", body):
        return []
    return list(dict.fromkeys(m.group(1) for m in ROMAN_PARTITION.finditer(body)))


def _slice_ukreng_roman_partition(body: str, partition: str) -> str | None:
    """Slice one verbatim Roman-numeral partition out of a ukreng article body."""
    markers = list(ROMAN_PARTITION.finditer(body))
    for idx, match in enumerate(markers):
        if match.group(1) == partition:
            start = match.end()
            end = markers[idx + 1].start() if idx + 1 < len(markers) else len(body)
            sliced = body[start:end].lstrip(". ").strip()
            return sliced or None
    return None


def literal_ukreng_glosses(row, text, lemma, *, partition_choice=None, require_pronoun=False,
                           possessive_genitive=False):
    """Read literal glosses only inside the exact captured, unsplit article (or reviewed Roman partition)."""
    from scripts.atlas import word_card_meanings as meanings
    from scripts.lexicon.enrich_manifest import _slovnyk_ukreng_glosses

    article = meanings.SOURCE_TAIL.sub("", text)
    head, _, body = article.partition(" ")
    if (head != lemma or row["word"] != lemma
            or row["source_url"] != "https://slovnyk.me/dict/ukreng/" + quote(lemma, safe="")):
        return [], "bilingual_ukreng_article_mismatch"
    if require_pronoun and "займ." not in body:
        return [], "entry_witness_unbound"
    if re.match(r"\s*[IVX]+(?=[.\s])", body):
        if partition_choice is None:
            return [], "bilingual_homonym_partition_unresolved"
        sliced = _slice_ukreng_roman_partition(body, partition_choice["partition"])
        if sliced is None:
            return [], "bilingual_homonym_partition_unresolved"
        body = sliced
    # Normalize leading personal-pronoun label ("особ. займ."), split numbered
    # senses cleanly, and drop idiom translation clauses after "—" so they do
    # not leak as headword glosses. Every returned gloss is still verified
    # verbatim against the unmodified ``body`` below.
    clean_body = re.sub(r"^\s*(?:особ\.\s+)?займ\.\s+", "", body)
    clean_body = re.sub(r"\s+(?=\d+\)\s)", "; ", clean_body)
    filtered_segments = []
    in_idiom = False
    for segment in re.split(r";|\n", clean_body):
        seg = segment.strip()
        if not seg:
            continue
        if re.match(r"^(?:\d+\)|\([А-Яа-яЄєІіЇїҐґ])", seg):
            in_idiom = False
        if possessive_genitive and re.match(r"^\(знах\.\s*відм\.\)", seg):
            in_idiom = True
            continue
        if in_idiom:
            continue
        if "—" in seg:
            # Keep only the part before a Cyrillic phrase idiom; trailing "; ..."
            # clauses are alternate translations of that idiom, not headword glosses.
            before_dash = seg.split("—", 1)[0]
            if re.search(r"[A-Za-z]", before_dash):
                filtered_segments.append(before_dash.strip())
            in_idiom = True
            continue
        filtered_segments.append(seg)
    clean_article = f"{lemma} {'; '.join(filtered_segments)}"
    glosses = _slovnyk_ukreng_glosses({**row, "text": clean_article}, lemma, limit=len(clean_article))
    verified = []
    for gloss in glosses:
        # _slovnyk_ukreng_glosses strips a leading "(" from optional prefixes
        # such as "(tele)phone number"; restore the verbatim source substring
        # when present, and refuse any remaining unbalanced-parenthesis fragment.
        if gloss.count(")") == gloss.count("(") + 1:
            restored = "(" + gloss
            if re.search(rf"(?<![\w'’‐‑-]){re.escape(restored)}(?![\w'’‐‑-])", body):
                gloss = restored
        if gloss.count("(") != gloss.count(")"):
            continue
        if re.search(rf"(?<![\w'’‐‑-]){re.escape(gloss)}(?![\w'’‐‑-])", body):
            verified.append(gloss)
    return verified, "no_literal_bilingual_gloss"


# --- extraction of the held rows the WP3 ingestion modules read ---------------------------------------

WP3_TABLES = ("ulif_dictua_entries", "ulif_dictua_sections", "sum20_articles", "sum20_senses", "sum20_citations")


def write_extract(sources: SQLiteConnection, entry_ids: list[int], destination: Path) -> dict:
    """Copy the rows the C3/C4 ingestion reads for the pilot entries into a standalone SQLite file.

    Rows are copied verbatim (same ids, same values), so citations and field digests computed on the extract
    equal those on the held snapshot. The ingestion iterates a whole table, which is far too slow on the full
    harvest; the extract bounds it to the pilot entries and their homonym siblings. Returns the row count per table
    and `content_sha256`, the digest of every copied row: the extract is a consumed build input.
    """
    ids = sorted(set(entry_ids))
    queries = [
        r[0] for r in sources.execute(
            f"SELECT normalized_query FROM ulif_dictua_entries WHERE id IN ({','.join('?' * len(ids))})", ids)
    ]
    sibling_ids = [
        r[0] for r in sources.execute(
            f"SELECT id FROM ulif_dictua_entries WHERE normalized_query IN ({','.join('?' * len(set(queries)))})",
            sorted(set(queries)))
    ]
    out = sqlite3.connect(destination)
    counts, content = {}, hashlib.sha256()
    try:
        for table in WP3_TABLES:
            ddl = sources.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
            out.execute(ddl[0])
            columns = [r[1] for r in sources.execute(f'PRAGMA table_info("{table}")')]
            listed = ",".join(f'"{c}"' for c in columns)
            where, params = "1=1", []
            if table == "ulif_dictua_entries":
                where, params = f"id IN ({','.join('?' * len(sibling_ids))})", sibling_ids
            elif table == "ulif_dictua_sections":
                where, params = f"entry_id IN ({','.join('?' * len(sibling_ids))})", sibling_ids
            rows = sources.execute(f'SELECT {listed} FROM "{table}" WHERE {where} ORDER BY id', params).fetchall()
            out.executemany(
                f'INSERT INTO "{table}" ({listed}) VALUES ({",".join("?" * len(columns))})', [tuple(r) for r in rows]
            )
            counts[table] = len(rows)
            content.update(foundation.canonical({"table": table, "columns": columns,
                                                 "rows": [list(r) for r in rows]}))
        out.commit()
    finally:
        out.close()
    return {"tables": counts, "content_sha256": content.hexdigest()}


def group_by(items, key):
    grouped = defaultdict(list)
    for item in items:
        grouped[key(item)].append(item)
    return grouped
