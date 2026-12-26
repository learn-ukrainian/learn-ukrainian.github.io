#!/usr/bin/env python3
"""Ingest slovnyk.me per-word verification snapshots into sources.db.

Offline cache and staging imports store the exact full article text with its SHA-256.
The live per-word fetch stores bounded text and no content hash, so the upsert
will not let it replace a row that already has one.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sqlite3
import sys
import time
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, cast
from urllib.parse import quote, urlparse

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lu_machinery.lib.readonly_sqlite import SQLiteConnection, open_readonly, refuse_writable_corpus_database
from lu_machinery.storage.topology import is_network_filesystem_path, store_data_dir

from scripts.lib.request_identity import AccessRefusedError
from scripts.wiki.slovnyk_me import (
    DEFAULT_SLOVNYK_ME_DICTS,
    DEFAULT_USER_AGENT,
    OVERLAP_BLOCKED_DICTS,
    SLOVNYK_ME_BASE,
    SLOVNYK_ME_DICTS,
    _classify_flags,
    _source_type,
    _truncate,
    db_row_values,
    dictionary_use_role,
    ensure_slovnyk_me_schema,
    fetch_entries,
    normalize_word,
    resolve_dict_slug,
)

REPO = Path(__file__).resolve().parents[2]
DEFAULT_DB = None  # Selected by the connection owner at call time.
DEFAULT_NOTES = REPO / "docs" / "audits" / "slovnyk-me-ingestion-feasibility.md"

IMPORTER_VERSION = "slovnyk-cache-ingest/3"
SNIPPET_CHARS = 200  # preview stored beside the full text by the offline imports
LIVE_TEXT_CHARS = 200  # default text bound of the live per-word fetch
CACHE_LOCATOR_PARTS = ("data", "lexicon", "slovnyk_cache")

_ENTRY_COLUMNS = (
    "query", "word", "normalized_word", "dictionary_slug", "dictionary_label", "source_type",
    "source_url", "title", "snippet", "text", "is_modern", "is_dialect", "is_russianism",
    "sovietization_risk", "sovietization_keywords", "fetched_at",
    "use_role", "content_sha256", "cache_path", "importer_version",
)
_ENTRY_KEY = ("normalized_word", "dictionary_slug", "source_url")
# A hashless row may insert, or refresh a row that is itself hashless. It must
# not replace a row that already has a content hash: that row holds a full article.
INSERT_SQL = f"""
INSERT INTO slovnyk_me_entries ({", ".join(_ENTRY_COLUMNS)})
VALUES ({", ".join("?" for _ in _ENTRY_COLUMNS)})
ON CONFLICT({", ".join(_ENTRY_KEY)}) DO UPDATE SET
    {", ".join(f"{c} = excluded.{c}" for c in _ENTRY_COLUMNS if c not in _ENTRY_KEY)}
WHERE excluded.content_sha256 != '' OR slovnyk_me_entries.content_sha256 = ''
"""

_MISS_COLUMNS = (
    "query", "lookup_word", "normalized_word", "dictionary_slug", "dictionary_label",
    "lookup_status", "http_status", "source_url", "fetched_at",
    "use_role", "content_sha256", "cache_path", "importer_version",
)
_MISS_KEY = ("normalized_word", "dictionary_slug")
MISS_INSERT_SQL = f"""
INSERT INTO slovnyk_me_lookup_misses ({", ".join(_MISS_COLUMNS)})
VALUES ({", ".join("?" for _ in _MISS_COLUMNS)})
ON CONFLICT({", ".join(_MISS_KEY)}) DO UPDATE SET
    {", ".join(f"{c} = excluded.{c}" for c in _MISS_COLUMNS if c not in _MISS_KEY)}
"""
# One row per (word x dictionary): a positive entry supersedes a recorded miss.
MISS_SUPERSEDED_SQL = """
DELETE FROM slovnyk_me_lookup_misses
WHERE EXISTS (
    SELECT 1 FROM slovnyk_me_entries AS e
    WHERE e.normalized_word = slovnyk_me_lookup_misses.normalized_word
      AND e.dictionary_slug = slovnyk_me_lookup_misses.dictionary_slug
)
"""



from lu_machinery.storage.generations import GenerationError, store_writer
from lu_machinery.storage.topology import (
    ExplicitStoreWriteTarget,
    StoreBinding,
    StoreRefusal,
    WriteStoreBinding,
    _prepare_store_write_target,
    resolve_store,
    resolve_store_for_write,
)


def _entry_values(row: dict) -> tuple:
    """Insert values for INSERT_SQL: the shared 16 columns plus provenance."""
    return (
        *db_row_values(row),
        dictionary_use_role(row.get("dictionary_slug", "")),
        row.get("content_sha256", ""),
        row.get("cache_path", ""),
        row.get("importer_version", IMPORTER_VERSION),
    )


def _miss_values(row: dict) -> tuple:
    return tuple(row[column] for column in _MISS_COLUMNS)


def _read_words(args: argparse.Namespace) -> list[str]:
    words: list[str] = []
    for word in args.words:
        cleaned = word.strip()
        if cleaned:
            words.append(cleaned)
    if args.words_file:
        with args.words_file.open(encoding="utf-8") as fh:
            for line in fh:
                cleaned = line.strip()
                if cleaned and not cleaned.startswith("#"):
                    words.append(cleaned)
    deduped: list[str] = []
    seen: set[str] = set()
    for word in words:
        lowered = word.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        deduped.append(word)
    return deduped


def ingest_words(
    db_path: Path,
    words: list[str],
    *,
    dictionaries: list[str],
    dry_run: bool,
    sleep_s: float,
    user_agent: str,
    max_text_chars: int,
    db_role: str = "active",
    create: bool = False,
) -> tuple[int, int]:
    """Return (written, skipped) for the live upsert. A dry run writes nothing."""
    if db_path is None and db_role != "active":
        raise ValueError(f"refusing to write the Sources store: --db-role {db_role} requires explicit --db")
    request = _prepare_store_write_target(
        "sources", Path(__file__).resolve().parents[2], intent="create" if create else "update",
        target=None if db_path is None else ExplicitStoreWriteTarget(db_path, db_role),
    )
    if isinstance(request, StoreRefusal):
        raise ValueError(request.reason) from None
    db_path = Path(request.location)
    rows: list[dict] = []
    for index, word in enumerate(words):
        if index and sleep_s > 0:
            time.sleep(sleep_s)
        outages: list[dict] = []
        fetched = fetch_entries(
            word,
            dictionaries=dictionaries,
            limit=len(dictionaries),
            user_agent=user_agent,
            max_text_chars=max_text_chars,
            outages=outages,
        )
        rows.extend(fetched)
        note = ""
        if outages:
            for outage in outages:
                err_text = str(outage.get("error") or "")
                err_low = err_text.lower()
                if (
                    err_text in {"HTTP 200", "HTTP 401", "HTTP 403", "HTTP 429"}
                    or "cloudflare" in err_low
                    or "challenge" in err_low
                ):
                    code = 403
                    for candidate in (200, 401, 403, 429):
                        if str(candidate) in err_text:
                            code = candidate
                            break
                    slug = str(outage.get("dictionary_slug") or "")
                    detail = "Cloudflare challenge" if code == 200 else err_text
                    raise AccessRefusedError(f"{SLOVNYK_ME_BASE}/dict/{slug}", code, detail)
            # #9005: a failed fetch is not "no entry"; say so rather than print a bare count.
            failed = sorted({f"{o['dictionary_slug']} ({o['error']})" for o in outages})
            note = f" — UNAVAILABLE: {', '.join(failed)}"
        print(f"{word}: {len(fetched)} slovnyk.me row(s){note}")

    if dry_run:
        print(f"[dry-run] would upsert {len(rows)} row(s) into {db_path}")
        return 0, 0

    with store_writer(request.location):
        binding = resolve_store_for_write(
            "sources", Path(__file__).resolve().parents[2], intent="create" if create else "update", target=request,
        )
        if isinstance(binding, StoreRefusal):
            raise ValueError(binding.reason) from None
        db_path = binding.path
        refuse_writable_corpus_database(str(db_path))
        conn = sqlite3.connect(binding.sqlite_uri, uri=True)
        try:
            ensure_slovnyk_me_schema(conn)
            written = 0
            if rows:
                # rowcount sums the upserts that inserted or updated. changes() is
                # only the last statement, and total_changes includes FTS triggers.
                with conn:
                    cursor = conn.executemany(INSERT_SQL, [_entry_values(row) for row in rows])
                    written = cursor.rowcount
                if written < 0 or written > len(rows):
                    raise ValueError(
                        f"upsert reported {written} written rows for {len(rows)} fetched rows"
                    )
            return written, len(rows) - written
        finally:
            conn.close()


@dataclass
class CacheImportReport:
    """What a cache import read (and, unless dry-run, wrote)."""

    files: int = 0
    entries: Counter = field(default_factory=Counter)  # positive rows per dictionary
    misses: Counter = field(default_factory=Counter)  # observed-404 rows per dictionary
    unproven: Counter = field(default_factory=Counter)  # nulls without 404 evidence: not recorded
    inserted: int = 0  # new slovnyk_me_entries rows; the rest of `entries` upserted existing keys
    inserted_misses: int = 0
    backup_path: Path | None = None  # set only while a safety copy exists; cleared after commit
    backup_removed: bool = False  # the safety copy was deleted after the successful commit

    def summary(self) -> str:
        lines = [
            f"files={self.files} entries={sum(self.entries.values())} "
            f"not_found={sum(self.misses.values())} unproven_null={sum(self.unproven.values())}"
        ]
        for slug in sorted(self.entries.keys() | self.misses.keys()):
            lines.append(f"  {slug}: entries={self.entries[slug]} not_found={self.misses[slug]}")
        return "\n".join(lines)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _cache_locator(cache_dir: Path, path: Path) -> str:
    """Repo-relative locator for the canonical cache; the directory name otherwise."""
    canonical = cache_dir.resolve().parts[-len(CACHE_LOCATOR_PARTS):] == CACHE_LOCATOR_PARTS
    return f"{'/'.join(CACHE_LOCATOR_PARTS) if canonical else cache_dir.name}/{path.name}"


def _check_cache_shape(cache: object, name: str) -> dict:
    """Accept the schema-v4 snapshot and the v4 VTS mirror shape (provenance block, no version)."""
    if not isinstance(cache, dict) or not isinstance(cache.get("lookups"), dict):
        raise ValueError(f"{name}: cache snapshot needs schema_version 4 and lookups")
    provenance = cache.get("provenance")
    mirror = "schema_version" not in cache and isinstance(provenance, dict) and isinstance(provenance.get("mirror"), str)
    if cache.get("schema_version") != 4 and not mirror:
        raise ValueError(f"{name}: cache snapshot needs schema_version 4 and lookups")
    return cache


def _snapshot_fetched_at(cache: dict) -> str:
    stamp = cache.get("fetched_at")
    if not (isinstance(stamp, str) and stamp) and isinstance(cache.get("provenance"), dict):
        stamp = cache["provenance"].get("updated_at")
    return stamp if isinstance(stamp, str) else ""


def _positive_row(slug: str, lookup: dict, cache: dict, *, name: str, locator: str, fetched_at: str,
                  lemma: str) -> dict:
    if lookup.get("dictionary_slug") != slug or slug not in SLOVNYK_ME_DICTS:
        raise ValueError(f"{name}: cache dictionary identity mismatch for {slug}")
    if not all(isinstance(lookup.get(key), str) and lookup[key] for key in ("word", "text", "source_url")):
        raise ValueError(f"{name}: cache snapshot lacks word, text or source URL for {slug}")
    url = urlparse(lookup["source_url"])
    if url.scheme != "https" or url.netloc != "slovnyk.me" or not url.path.startswith(f"/dict/{slug}/"):
        raise ValueError(f"{name}: cache source URL is not a direct dictionary entry for {slug}")
    if not fetched_at:
        raise ValueError(f"{name}: cache snapshot lacks original fetch timestamp")
    text = lookup["text"]  # never cleaned or cut: content_sha256 must hash the stored bytes
    modern, dialect, russianism, risk, keywords = _classify_flags(slug, text)
    return {
        **lookup, "query": lemma, "text": text, "snippet": _truncate(text, SNIPPET_CHARS),
        "fetched_at": fetched_at,
        "is_modern": modern, "is_dialect": dialect, "is_russianism": russianism,
        "sovietization_risk": risk, "sovietization_keywords": keywords,
        "source_type": _source_type(slug, modern, dialect, russianism),
        "content_sha256": _sha256(text), "cache_path": locator,
        "importer_version": IMPORTER_VERSION,
    }


def _miss_row(slug: str, evidence: dict, *, locator: str, fetched_at: str, lemma: str) -> dict:
    word = evidence["lookup_word"]
    return {
        "query": lemma, "lookup_word": word, "normalized_word": normalize_word(word),
        "dictionary_slug": slug, "dictionary_label": SLOVNYK_ME_DICTS[slug],
        "lookup_status": "not_found", "http_status": 404,
        "source_url": f"{SLOVNYK_ME_BASE}/dict/{slug}/{quote(word, safe='')}",
        "fetched_at": fetched_at, "use_role": dictionary_use_role(slug),
        "content_sha256": _sha256(json.dumps(evidence, sort_keys=True, ensure_ascii=False)),
        "cache_path": locator, "importer_version": IMPORTER_VERSION,
    }


def read_cache(
    cache_dir: Path, *, words: list[str], dictionaries: list[str] | None,
) -> tuple[list[dict], list[dict], CacheImportReport]:
    """Validate every snapshot and return (entries, misses, report); nothing is written.

    A miss is recorded only with the cache's identity-bound observed-404 evidence
    (``lookups[slug] is None`` plus ``not_found[slug] == {http_status: 404, lookup_word}``).
    A bare null is unproven (the builder refetches it), so it is counted, never stored.
    """
    if not cache_dir.is_dir():
        raise ValueError("cache directory unavailable")
    allowed = {resolve_dict_slug(slug) for slug in dictionaries} if dictionaries else None
    selected = set(words)
    report = CacheImportReport()
    entries: list[dict] = []
    misses: list[dict] = []
    for path in sorted(cache_dir.glob("*.json")):
        cache = _check_cache_shape(json.loads(path.read_text(encoding="utf-8")), path.name)
        lemma = cache["lemma"] if isinstance(cache.get("lemma"), str) and cache["lemma"] else path.stem
        if selected and lemma not in selected:
            continue
        report.files += 1
        locator = _cache_locator(cache_dir, path)
        fetched_at = _snapshot_fetched_at(cache)
        observed = cache.get("not_found") if isinstance(cache.get("not_found"), dict) else {}
        for slug, lookup in cache["lookups"].items():
            if allowed is not None and slug not in allowed:
                continue
            if lookup is not None:
                if not isinstance(lookup, dict):
                    raise ValueError(f"{path.name}: cache dictionary identity mismatch for {slug}")
                entries.append(_positive_row(
                    slug, lookup, cache, name=path.name, locator=locator, fetched_at=fetched_at,
                    lemma=lemma,
                ))
                report.entries[slug] += 1
                continue
            evidence = observed.get(slug)
            proven = (
                slug in SLOVNYK_ME_DICTS and fetched_at and isinstance(evidence, dict)
                and evidence.get("http_status") == 404
                and isinstance(evidence.get("lookup_word"), str) and evidence["lookup_word"]
            )
            if proven:
                misses.append(_miss_row(slug, evidence, locator=locator, fetched_at=fetched_at, lemma=lemma))
                report.misses[slug] += 1
            else:
                report.unproven[slug] += 1
    return entries, misses, report


STAGING_IMPORTER_VERSION = "slovnyk-staging-ingest/1"
# Rows per read: each chunk is one fully fetched SELECT, so the shared lock on a live
# staging file (rollback journal, the job's 1 s busy wait) is held for milliseconds only.
_STAGING_CHUNK_ROWS = 2000


@dataclass
class StagingImportReport:
    """What a dictionary-acquisition staging import read, classified and (unless dry-run) wrote."""

    dictionary: str = ""
    identity: dict = field(default_factory=dict)  # job fingerprint, manifest, positions, row digest
    generation: str = ""  # file name of the sources generation compared against
    staged_positive: int = 0
    mapped: int = 0
    rejected: Counter = field(default_factory=Counter)  # reason -> count
    reject_samples: dict = field(default_factory=dict)  # reason -> a few source headwords
    new: int = 0
    updated: int = 0
    unchanged: int = 0
    written: int = 0
    backup_removed: bool = False

    def summary(self) -> str:
        lines = [
            f"dictionary={self.dictionary} generation={self.generation or 'unknown'}",
            "staging " + " ".join(f"{key}={value}" for key, value in self.identity.items()),
            f"staged_positive={self.staged_positive} mapped={self.mapped} "
            f"rejected={sum(self.rejected.values())} new={self.new} updated={self.updated} "
            f"unchanged={self.unchanged} written={self.written}",
        ]
        for reason in sorted(self.rejected):
            samples = ", ".join(self.reject_samples.get(reason, []))
            lines.append(f"  rejected {reason}: {self.rejected[reason]} (e.g. {samples})")
        return "\n".join(lines)


_SITE_SEPARATOR_RE = re.compile(r"[' ]")
_SITE_HOMONYM_SUFFIX = r"(?:_[0-9a-f]{3})?"


def _staging_key(word: str, lookup: str, target: str) -> tuple[str | None, str]:
    """Return (store key, "") for a mapped row, or (None, reject reason).

    The key is always ``normalize_word(article.word)``. It maps when it equals the
    frozen learner lookup key, or when the site's own URL suffix encodes it exactly
    (spaces and apostrophes as ``_``, an optional three-hex-digit homonym suffix).
    Combining-form articles (``авто...``) and any other headword are rejected.
    """
    key = normalize_word(word)
    if not key:
        return None, "empty_headword"
    if key.endswith(("...", "…")):
        return None, "prefix_entry"
    if key == lookup:
        return key, ""
    if re.fullmatch(re.escape(_SITE_SEPARATOR_RE.sub("_", key)) + _SITE_HOMONYM_SUFFIX, normalize_word(target)):
        return key, ""
    return None, "key_mismatch"


# SHA-256 of each dictionary's frozen full source-headword manifest, as its admission doc
# binds it. A split or redownload job's own manifest is also a valid source-headword
# manifest that numbers its part from 0, so only this record tells the full one apart.
# A dictionary listed here imports only with that manifest; any other keeps its staging
# job's own positions, as before #13622.
FROZEN_SOURCE_MANIFESTS = {
    "vts": "066fe4f1455ada3fddea25d4975651c0e38f5c45baa5f2bf6ad5b5c7d814c46b",  # 2026-10-28-vts-acquisition.md
}


def _frozen_positions(manifest: Path | None, slug: str) -> tuple[dict[str, int] | None, str]:
    """Return ({source headword: frozen position}, manifest SHA-256) for ``slug``'s full manifest.

    Positions follow the acquisition job's numbering: the first occurrence of each
    headword, in manifest order. For a dictionary in ``FROZEN_SOURCE_MANIFESTS`` the
    manifest is required and anything but its manifest of record refuses, because its
    positions are not the frozen ones. A dictionary without one returns ``(None, "none")``
    and refuses a manifest, which nothing could verify.
    """
    expected = FROZEN_SOURCE_MANIFESTS.get(slug)
    if expected is None:
        if manifest is not None:
            raise ValueError(f"no frozen manifest of record for {slug}, so --manifest cannot be verified: omit it, "
                             "and rows keep the staging job's own positions")
        return None, "none"
    if manifest is None:
        raise ValueError(f"--manifest is required for {slug}: its frozen manifest of record {expected} places "
                         "every row, because a split job numbers its own part from 0")
    if not manifest.is_file():
        raise ValueError("frozen manifest unavailable")
    raw = manifest.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError(f"--manifest SHA-256 {actual} is not the frozen {slug} manifest of record {expected}; "
                         "a split or redownload job's own manifest numbers its part from 0")
    data = json.loads(raw)
    entries = data.get("entries") if isinstance(data, dict) else None
    if not isinstance(entries, list) or data.get("source_headwords") is not True or data.get("dictionary") != slug:
        raise ValueError(f"frozen manifest is not a {slug} source-headword manifest")
    positions: dict[str, int] = {}
    for entry in entries:
        lemma = entry.get("lemma") if isinstance(entry, dict) else None
        if not isinstance(lemma, str) or not lemma.strip():
            raise ValueError("frozen manifest has an entry without a headword")
        positions.setdefault(lemma, len(positions))
    return positions, actual


def read_staging(staging: Path, manifest: Path | None = None) -> tuple[list[dict], StagingImportReport]:
    """Map every positive staged article to a slovnyk_me_entries row; nothing is written.

    The staging job keys on exact source headwords; the store keys on learner-lemma
    normalization. Each row keys on ``normalize_word(article.word)``; a key that
    neither equals the frozen learner lookup key nor reproduces the source URL
    suffix is rejected and counted by reason, never guessed (see ``_staging_key``).
    Rows keep the observed source URL, original fetch time and the full article text
    with its SHA-256, so Atlas authenticates the text from the row alone.

    The file opens read-only and is read in short position-ordered chunks, never in one
    long transaction, so a live acquisition job keeps committing. Positive rows are
    final, so rows the job adds meanwhile are either read or left for the next run.
    The row locator names the dictionary and a position, never the file's local path,
    so identical copies (server or Mac) compare unchanged. For a dictionary with a
    frozen manifest of record, ``manifest`` must be that manifest: a split job numbers
    its own part from 0, so the position is found by the row's source headword, not
    taken from the staging row, and a headword the manifest lacks is rejected as
    ``not_in_manifest``. Any other dictionary keeps the staging row's own position.
    """
    if not staging.is_file():
        raise ValueError("staging file unavailable")
    conn = cast(SQLiteConnection, open_readonly(staging))
    report = StagingImportReport()
    entries: list[dict] = []
    try:
        job = conn.execute("SELECT spec, fingerprint FROM job").fetchone()
        if job is None:
            raise ValueError("staging has no job record")
        spec = json.loads(job[0])
        slug = spec.get("dictionary")
        if slug not in SLOVNYK_ME_DICTS or spec.get("lookup_mode") != "source_headword":
            raise ValueError("staging is not a slovnyk.me source-headword acquisition")
        report.dictionary = slug
        frozen, frozen_sha256 = _frozen_positions(manifest, slug)
        rows_digest = hashlib.sha256()
        positions: list[int] = []
        for staged_position, target, lookup, raw in _positive_chunks(conn):
            payload = json.loads(raw)
            article = payload.get("article") if isinstance(payload, dict) else None
            if not isinstance(article, dict) or not isinstance(article.get("text"), str):
                raise ValueError(f"staging position {staged_position}: positive row lacks its article")
            if payload.get("content_sha256") != _sha256(article["text"]):
                raise ValueError(f"staging position {staged_position}: article text does not match its SHA-256")
            report.staged_positive += 1
            position = staged_position if frozen is None else frozen.get(target)
            if position is None:
                key, reason = None, "not_in_manifest"
            else:
                positions.append(position)
                rows_digest.update(f"{position}\t{payload['content_sha256']}\n".encode())
                raw_word = article.get("word")
                key, reason = _staging_key(raw_word if isinstance(raw_word, str) else "", lookup, target)
            if key is None:
                report.rejected[reason] += 1
                samples = report.reject_samples.setdefault(reason, [])
                if len(samples) < 3:
                    samples.append(target)
                continue
            row = _positive_row(
                slug, {**article, "source_url": payload.get("source_url")}, {},
                name=f"staging position {position}", locator=f"staging:{slug}#position={position}",
                fetched_at=payload.get("fetched_at") or "", lemma=key,
            )
            row.update(importer_version=STAGING_IMPORTER_VERSION, normalized_word=key)
            entries.append(row)
        report.mapped = len(entries)
        report.identity = {
            "job_fingerprint": job[1],
            "manifest_sha256": spec.get("manifest_sha256", ""),
            "denominator": spec.get("denominator", ""),
            "frozen_manifest_sha256": frozen_sha256,
            "frozen_denominator": "none" if frozen is None else len(frozen),
            "positions": f"{min(positions)}-{max(positions)}" if positions else "none",
            "positive_rows_sha256": rows_digest.hexdigest(),
        }
    finally:
        conn.close()
    return entries, report


def _positive_chunks(conn: SQLiteConnection) -> Iterator[tuple]:
    after = -1
    while True:
        chunk = conn.execute(
            "SELECT position, target, lookup, payload FROM results WHERE status = 'positive' AND position > ? "
            "ORDER BY position LIMIT ?",
            (after, _STAGING_CHUNK_ROWS),
        ).fetchall()
        if not chunk:
            return
        yield from chunk
        after = chunk[-1][0]


def _classify_staged(conn: SQLiteConnection, entries: list[dict], report: StagingImportReport) -> list[dict]:
    """Count new, updated and unchanged rows; return only the rows that would change the store."""
    existing: dict[tuple[str, str], tuple] = {}
    has_table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'slovnyk_me_entries'"
    ).fetchone()
    if has_table:
        for row in conn.execute(
            f"SELECT {', '.join(_ENTRY_COLUMNS)} FROM slovnyk_me_entries WHERE dictionary_slug = ?",
            (report.dictionary,),
        ):
            existing[(row[2], row[6])] = tuple(row)
    changed: list[dict] = []
    for entry in entries:
        values = _entry_values(entry)
        current = existing.get((values[2], values[6]))
        if current is None:
            report.new += 1
        elif current == values:
            report.unchanged += 1
            continue
        else:
            report.updated += 1
        changed.append(entry)
    return changed


def ingest_staging(
    db_path: Path | None, staging: Path, *, dry_run: bool, backup_dir: Path | None = None,
    db_role: Literal["active", "staging", "shadow"] = "active", manifest: Path | None = None,
) -> StagingImportReport:
    """Import positive dictionary-acquisition staging articles into slovnyk_me_entries, offline.

    Re-runnable on any staging copy, live or synced, whole or split: rows are upserted
    on (normalized_word, dictionary_slug, source_url), and a run with nothing new or
    changed writes nothing. ``manifest`` is the dictionary's frozen full manifest that
    places every row, where it has one (see ``read_staging``). The staging file is never written.
    """
    if db_path is None and db_role != "active":
        raise ValueError(f"refusing to write the Sources store: --db-role {db_role} requires explicit --db")
    entries, report = read_staging(staging, manifest)
    if dry_run:
        read_binding = resolve_store(
            "sources", REPO, binding=None if db_path is None else StoreBinding("sources", db_path)
        )
        if isinstance(read_binding, StoreRefusal):
            raise ValueError(read_binding.reason) from None
        report.generation = read_binding.path.resolve().name
        reader = cast(SQLiteConnection, open_readonly(read_binding.path))
        try:
            _classify_staged(reader, entries, report)
        finally:
            reader.close()
        return report
    request = _prepare_store_write_target(
        "sources", REPO, intent="update",
        target=None if db_path is None else ExplicitStoreWriteTarget(db_path, db_role),
    )
    if isinstance(request, StoreRefusal):
        raise ValueError(request.reason) from None
    if is_network_filesystem_path(Path(request.location)):
        raise ValueError("sources.db must stay on local storage")
    with store_writer(request.location):
        binding = resolve_store_for_write("sources", REPO, intent="update", target=request)
        if isinstance(binding, StoreRefusal):
            raise ValueError(binding.reason) from None
        refuse_writable_corpus_database(str(binding.path))
        report.generation = binding.path.resolve().name
        conn = _open_store_writer(binding)
        backup: Path | None = None
        try:
            conn.execute("PRAGMA busy_timeout = 60000")
            changed = _classify_staged(conn, entries, report)
            if not changed:
                return report
            backup = backup_database(conn, binding.path, backup_dir)
            ensure_slovnyk_me_schema(conn)
            with conn:
                conn.executemany(INSERT_SQL, [_entry_values(row) for row in changed])
                conn.execute(MISS_SUPERSEDED_SQL)
            report.written = len(changed)
            backup.unlink(missing_ok=True)
            backup = None
            report.backup_removed = True
        except BaseException as exc:
            if backup is not None:
                exc.add_note(f"pre-import copy retained at {backup}")
            raise
        finally:
            conn.close()
    return report


def backup_database(conn: SQLiteConnection, db_path: Path, backup_dir: Path | None = None) -> Path:
    """Temporary copy of the open (possibly live, WAL) store via ``VACUUM INTO``.

    The caller deletes the copy once the write commits, so it is a safety net only.
    An unresolved predecessor from an earlier failed run refuses rather than piling
    up another full-size copy.
    """
    backup_dir = backup_dir or store_data_dir(db_path) / "backups"
    if is_network_filesystem_path(backup_dir):
        raise ValueError("sources.db backups must stay on local storage")
    backup_dir.mkdir(parents=True, exist_ok=True)
    older = sorted(backup_dir.glob(f"{db_path.stem}.pre-slovnyk-cache-ingest.*.db"))
    if older:
        raise ValueError(
            f"refusing to back up: unresolved pre-import copy {older[0]} is still present in "
            f"{backup_dir}; restore or remove it (a previous failed run must be resolved first)"
        )
    stamp = dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    target = backup_dir / f"{db_path.stem}.pre-slovnyk-cache-ingest.{stamp}.db"
    try:
        conn.execute("VACUUM INTO ?", (str(target),))
        probe = "SELECT count(*) FROM sqlite_master"
        copy = open_readonly(target)
        try:
            if copy.execute(probe).fetchone() != conn.execute(probe).fetchone():
                raise ValueError(f"backup {target.name} does not match its source")
        finally:
            copy.close()
    except BaseException as exc:
        if target.exists():
            exc.add_note(f"pre-import copy retained at {target}")
        raise
    return target


def _open_store_writer(binding: WriteStoreBinding) -> SQLiteConnection:
    """The one writable open shared by the offline cache and staging imports."""
    if binding.sqlite_uri is None:
        raise ValueError("sources store binding has no SQLite URI")
    return cast(SQLiteConnection, sqlite3.connect(binding.sqlite_uri, uri=True))


def _table_count(conn: SQLiteConnection, table: str) -> int:
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def ingest_cache(
    db_path: Path, cache_dir: Path, *, words: list[str], dictionaries: list[str] | None,
    dry_run: bool, backup_dir: Path | None = None,
    db_role: str = "active",
    create: bool = False,
) -> CacheImportReport:
    """Upsert every cached dictionary lookup (one row per word x dictionary), offline.

    Follows the #1715 per-word recipe; the cache is read, never fetched or changed.
    Original source URLs and fetched_at survive, each row stores the exact cached
    article text and its SHA-256, names its cache file and the importer version,
    and observed 404s become rows in ``slovnyk_me_lookup_misses``. A malformed
    snapshot refuses before any write; an existing database gets a temporary local
    copy first, deleted only as the last step after the commit and every report
    read, and kept, with its path, if any step fails.
    """
    if not dry_run and db_path is None and db_role != "active":  # a dry run selects no store
        raise ValueError(f"refusing to write the Sources store: --db-role {db_role} requires explicit --db")
    entries, misses, report = read_cache(cache_dir, words=words, dictionaries=dictionaries)
    if dry_run:
        return report
    request = _prepare_store_write_target(
        "sources", Path(__file__).resolve().parents[2], intent="create" if create else "update",
        target=None if db_path is None else ExplicitStoreWriteTarget(db_path, db_role),
    )
    if isinstance(request, StoreRefusal):
        raise ValueError(request.reason) from None
    db_path = Path(request.location)
    if is_network_filesystem_path(db_path):
        raise ValueError("sources.db must stay on local storage")
    existed = db_path.exists()
    with store_writer(request.location):
        binding = resolve_store_for_write(
            "sources", Path(__file__).resolve().parents[2], intent="create" if create else "update", target=request,
        )
        if isinstance(binding, StoreRefusal):
            raise ValueError(binding.reason) from None
        db_path = binding.path
        refuse_writable_corpus_database(str(db_path))
        conn = _open_store_writer(binding)
        backup: Path | None = None
        try:
            conn.execute("PRAGMA busy_timeout = 60000")
            if existed:
                backup = backup_database(conn, db_path, backup_dir)
                report.backup_path = backup
            ensure_slovnyk_me_schema(conn)
            entries_before = _table_count(conn, "slovnyk_me_entries")
            misses_before = _table_count(conn, "slovnyk_me_lookup_misses")
            with conn:
                conn.executemany(INSERT_SQL, [_entry_values(row) for row in entries])
                conn.executemany(MISS_INSERT_SQL, [_miss_values(row) for row in misses])
                conn.execute(MISS_SUPERSEDED_SQL)
            report.inserted = _table_count(conn, "slovnyk_me_entries") - entries_before
            report.inserted_misses = _table_count(conn, "slovnyk_me_lookup_misses") - misses_before
            if backup is not None:
                backup.unlink(missing_ok=True)
                report.backup_path = None
                report.backup_removed = True
        except BaseException as exc:
            if backup is not None and report.backup_path is not None:
                exc.add_note(f"pre-import copy retained at {backup}")
            raise
        finally:
            conn.close()
        return report


def build_parser() -> argparse.ArgumentParser:
    dict_list = ", ".join(DEFAULT_SLOVNYK_ME_DICTS)
    parser = argparse.ArgumentParser(
        description=(
            "Store slovnyk.me verification snapshots: import cached or staged articles offline, "
            "or fetch explicit direct-entry pages.\n"
            "Use for a curated word list; do NOT use as a sitemap crawler or full-dictionary mirror."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Examples:
  .venv/bin/python scripts/ingest/slovnyk_me_ingest.py блакитний кобета гаразд
  .venv/bin/python scripts/ingest/slovnyk_me_ingest.py --words-file data/slovnyk-me-seed.txt --dict newsum --dict slang_lviv
  .venv/bin/python scripts/ingest/slovnyk_me_ingest.py --dry-run --dict newsum блакитний
  .venv/bin/python scripts/ingest/slovnyk_me_ingest.py --cache-dir data/lexicon/slovnyk_cache --dry-run
  .venv/bin/python scripts/ingest/slovnyk_me_ingest.py --cache-dir data/lexicon/slovnyk_cache --dict vts
  .venv/bin/python scripts/ingest/slovnyk_me_ingest.py --staging <acquisition-root>/vts/staging.sqlite3 \
      --manifest <acquisition-root>/vts-source-headwords-20261028.json --dry-run

Outputs:
  Creates/updates the slovnyk_me_entries table plus FTS5 index in data/sources.db by default.
  --cache-dir and --staging store the exact full article text, its SHA-256 and a {SNIPPET_CHARS}-character
  snippet preview. A live fetch stores bounded text and snippet (--max-text-chars) for explicit
  words only; no /search crawl and no sitemap ingest. It has no content hash, so it
  cannot replace a row that already has one.

Exit codes:
  0 on successful ingest; 2 when no words are supplied or options conflict;
  >=1 on network, SQLite, or argument errors.

Related:
  GitHub issue #1715; feasibility notes: {DEFAULT_NOTES}
  Default dictionaries: {dict_list}
""",
    )
    parser.add_argument(
        "words",
        nargs="*",
        help="Explicit Ukrainian headwords to fetch, e.g. блакитний кобета гаразд.",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        help="Import existing schema-v4 per-word JSON snapshots offline; no network requests. "
        "Stores the full cached article text. "
        "Every cached dictionary is imported unless --dict narrows it; observed 404s are stored "
        "in slovnyk_me_lookup_misses. Positional words/--words-file optionally restrict the words.",
    )
    parser.add_argument(
        "--staging",
        type=Path,
        help="Import every positive article from a dictionary-acquisition staging.sqlite3 (server or "
        "Mac copy) offline. Reads a consistent snapshot, never writes the staging file, stores full "
        "article text, rejects rows whose headword does not normalize to the learner lookup key, and "
        "writes only new or changed rows; safe to re-run as data arrives. vts also needs --manifest.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        help="With --staging, for a dictionary that has a frozen manifest of record (vts): that full source-headword "
        "manifest JSON, required, whose SHA-256 must match (a split job's own manifest is refused). Each row is "
        "stored under its position there, found by its headword; rows whose headword it lacks are rejected as "
        "not_in_manifest. Refused for any other dictionary, whose rows keep the staging job's own positions. "
        "Default: none.",
    )
    parser.add_argument(
        "--words-file",
        type=Path,
        help="UTF-8 file with one headword per line; blank lines and # comments are ignored.",
    )
    parser.add_argument(
        "--dict",
        dest="dicts",
        action="append",
        choices=sorted(SLOVNYK_ME_DICTS),
        help=(
            "slovnyk.me dictionary slug to query; repeatable. "
            f"Default: {dict_list}."
        ),
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
        help=f"SQLite sources.db path to update. Default: {DEFAULT_DB}",
    )
    parser.add_argument(
        "--backup-dir",
        type=Path,
        help="Where --cache-dir writes the pre-import copy of an existing --db. Default: <db dir>/backups.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report fetched or cached rows without creating/updating SQLite. Default: false.",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.75,
        help="Seconds to pause between words for polite per-word fetching. Default: 0.75.",
    )
    parser.add_argument(
        "--max-text-chars",
        type=int,
        help="Live fetch only: maximum entry text characters stored per row. "
        f"Default: {LIVE_TEXT_CHARS}. Refused with --cache-dir or --staging, which store the full text.",
    )
    parser.add_argument(
        "--user-agent",
        default=DEFAULT_USER_AGENT,
        help=f"HTTP User-Agent for direct-entry requests. Default: {DEFAULT_USER_AGENT}",
    )
    parser.add_argument("--db-role", choices=("active", "staging", "shadow"), default="active", help="Target role (default: active); staging and shadow require an explicit --db.")
    parser.add_argument("--create-db", action="store_true", help="Permit creation of a staging/shadow database (default: update only)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    words = _read_words(args)
    if args.max_text_chars is not None and (args.cache_dir is not None or args.staging is not None):
        print(
            "--max-text-chars applies only to a live fetch; --cache-dir and --staging store the full "
            "article text that content_sha256 hashes.",
            file=sys.stderr,
        )
        return 2
    if args.staging is not None:
        if words or args.cache_dir is not None or args.dicts:
            print("--staging takes no words, --cache-dir or --dict.", file=sys.stderr)
            return 2
        staging_report = ingest_staging(
            args.db, args.staging, dry_run=args.dry_run, backup_dir=args.backup_dir,
            db_role=getattr(args, "db_role", "active"), manifest=args.manifest,
        )
        print(staging_report.summary())
        print("[dry-run] nothing written" if args.dry_run else
              f"backup: {'removed after successful commit' if staging_report.backup_removed else 'none (nothing to write)'}")
        return 0
    if args.manifest is not None:
        print("--manifest applies only to --staging.", file=sys.stderr)
        return 2
    if not words and args.cache_dir is None:
        print("No words supplied. Pass positional words or --words-file.", file=sys.stderr)
        return 2
    if args.cache_dir is not None:
        report = ingest_cache(
            args.db, args.cache_dir, words=words, dictionaries=args.dicts,
            dry_run=args.dry_run, backup_dir=args.backup_dir,
         db_role=getattr(args, "db_role", "active"), create=getattr(args, "create_db", False))
        print(report.summary())
        if args.dry_run:
            print("[dry-run] nothing written")
        else:
            backup = (
                "removed after successful commit" if report.backup_removed
                else report.backup_path or "none (database did not exist)"
            )
            print(
                f"Loaded {sum(report.entries.values())} cached slovnyk.me row(s) "
                f"({report.inserted} new) and {report.inserted_misses} new not_found row(s) into {args.db}; "
                f"backup: {backup}"
            )
        return 0
    dicts = args.dicts or list(DEFAULT_SLOVNYK_ME_DICTS)
    for slug in dicts:
        canonical = resolve_dict_slug(slug)
        if canonical in OVERLAP_BLOCKED_DICTS:
            print(
                f"Skipping slovnyk.me/{canonical}: use canonical local tool "
                f"`{OVERLAP_BLOCKED_DICTS[canonical]}` instead.",
                file=sys.stderr,
            )
    try:
        written, skipped = ingest_words(
            args.db,
            words,
            dictionaries=dicts,
            dry_run=args.dry_run,
            sleep_s=max(0.0, args.sleep),
            user_agent=args.user_agent,
            max_text_chars=LIVE_TEXT_CHARS if args.max_text_chars is None else max(1, args.max_text_chars),
            db_role=getattr(args, "db_role", "active"),
            create=getattr(args, "create_db", False),
        )
    except AccessRefusedError as error:
        print(str(error), file=sys.stderr)
        return 1
    if args.dry_run:
        return 0
    loaded = f"Loaded {written} slovnyk.me row(s)."
    if skipped:
        loaded += f" Skipped {skipped} hashless row(s) that would replace a hashed article."
    print(loaded)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AccessRefusedError, GenerationError, ValueError) as error:
        print(getattr(error, "reason", str(error)), file=sys.stderr)
        raise SystemExit(1) from None
