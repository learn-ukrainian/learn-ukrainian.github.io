"""Read-only Sources and VESUM readers for the A1 v5 compiler.

Stores resolve through the storage topology and open read-only; stress comes from the
existing ULIF-first oracle (`scripts.verification.stress`). Only ULIF and reviewed override
readings are display evidence; a trie-only reading stays `pending` (design §3).
"""

from __future__ import annotations

import hashlib
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.storage.topology import StoreRefusal, resolve_store

from scripts.atlas.a1_v5.compiler import ACUTE, Refusal, digest, require

DISPLAY_SOURCES = ("ulif", "override")


def single_mark_readings(stressed: str) -> list[str]:
    """Split a dual-stress source spelling (ULIF «ма́ми́») into individually stressed alternatives."""
    bare = stressed.replace(ACUTE, "")
    positions, index = [], 0
    for char in stressed:
        if char == ACUTE:
            positions.append(index)
        else:
            index += 1
    return [bare[:position] + ACUTE + bare[position:] for position in positions]


class SourceReaders:
    """Bind one pinned Sources generation and the VESUM store for one compile."""

    def __init__(self, root: Path, stack: ExitStack) -> None:
        bindings = {}
        for name in ("sources", "vesum"):
            binding = resolve_store(name, root)
            if isinstance(binding, StoreRefusal):
                raise Refusal(f"{name}_store_unavailable:{binding.reason}")
            bindings[name] = binding
        self.generation = bindings["sources"].path.name.removesuffix(".db")
        self.sources: Any = stack.enter_context(open_readonly(bindings["sources"].path))
        self.vesum: Any = stack.enter_context(open_readonly(bindings["vesum"].path))
        self._stress_cache: dict[tuple[str, str | None, str | None], dict[str, Any]] = {}

    def pins(self) -> dict[str, Any]:
        from scripts.verification.stress import source_info

        meta = sorted(map(list, self.vesum.execute("SELECT key, value FROM vesum_build_metadata")))
        info = source_info()
        return {"sources_generation": self.generation, "vesum_build_sha256": digest(meta),
                "stress_oracle_sha256": digest(info)}

    def _form(self, row: Any) -> dict[str, Any]:
        return {"id": row[0], "entry_id": row[1], "form": row[2], "lemma": row[3], "pos": row[4], "tags": row[5]}

    def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
        rows = self.vesum.execute(
            "SELECT id, entry_id, word_form, lemma, pos, tags FROM forms_all WHERE entry_id=? ORDER BY id",
            (entry_id,))
        return [self._form(row) for row in rows]

    def analyses(self, form: str) -> list[dict[str, Any]]:
        rows = self.vesum.execute(
            "SELECT id, entry_id, word_form, lemma, pos, tags FROM forms_all WHERE word_form=? ORDER BY id",
            (form,))
        return [self._form(row) for row in rows]

    def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
        key = (form, tags, lemma)
        if key not in self._stress_cache:
            self._stress_cache[key] = self._stress(form, tags, lemma)
        return self._stress_cache[key]

    def _stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
        from scripts.verification.stress import verify_stress

        result = verify_stress(form, tags=tags, lemma=lemma)
        matches = result.get("matches") or []
        if result["status"] not in ("ok", "ambiguous") or not matches:
            return {"state": "pending", "reason": result.get("reason") or "no_source_reading", "readings": []}
        if any(match["source"] not in DISPLAY_SOURCES for match in matches):
            return {"state": "pending", "reason": "only_fallback_trie_reading", "readings": []}
        entries = {tuple(sorted({e["entry_id"] for e in match.get("evidence") or []})) for match in matches}
        if result["status"] == "ambiguous" and len(entries) != 1:
            return {"state": "pending", "reason": "homograph_readings_unresolved", "readings": []}
        readings: list[dict[str, Any]] = []
        for match in matches:
            evidence = [[e["entry_id"], f"ulif_forms:{e['id']}", e["source_page_sha256"], e["grammatical_tags"]]
                        for e in match.get("evidence") or []]
            if match["source"] == "override":
                evidence = [["stress_overrides", match.get("stressed_form")]]
            for reading in single_mark_readings(match["stressed_form"]):
                if reading not in [r["reading"] for r in readings]:
                    readings.append({"reading": reading, "evidence": evidence})
        return {"state": "marked", "reason": "doublet" if len(readings) > 1 else None, "readings": readings}

    def mirror_article(self, article_id: int) -> dict[str, Any]:
        row = self.sources.execute(
            "SELECT id, normalized_lookup_key, article_text, mirror_url FROM sum20_mirror_articles WHERE id=?",
            (article_id,)).fetchone()
        require(row is not None, "mirror_article_missing")
        return {"id": row[0], "lookup_key": row[1], "text": row[2], "url": row[3],
                "sha256": hashlib.sha256(row[2].encode()).hexdigest()}

    def mirror_lookup(self, key: str) -> list[int]:
        rows = self.sources.execute(
            "SELECT id FROM sum20_mirror_articles WHERE normalized_lookup_key=? ORDER BY id", (key,))
        return [row[0] for row in rows]

    def chunk(self, table: str, row_id: int) -> dict[str, Any]:
        keys: tuple[str, ...]
        if table == "literary_texts":
            row = self.sources.execute(
                "SELECT id, chunk_id, source_file, text, work_id, language_period, genre, author, work, title "
                "FROM literary_texts WHERE id=?", (row_id,)).fetchone()
            require(row is not None, "chunk_missing")
            keys = ("row_id", "chunk_id", "source_file", "text", "work_id", "language_period", "genre",
                    "author", "work", "title")
        else:
            require(table == "textbooks", "chunk_table_not_admitted")
            row = self.sources.execute(
                "SELECT id, chunk_id, source_file, text, parent_section_id, author_uk, title "
                "FROM textbooks WHERE id=?", (row_id,)).fetchone()
            require(row is not None, "chunk_missing")
            keys = ("row_id", "chunk_id", "source_file", "text", "parent_section_id", "author_uk", "title")
        return {"table": table, **dict(zip(keys, row, strict=True))}

    def ordered_rows(self, table: str, source_file: str, *, work_id: str | None = None,
                     first_chunk: str | None = None, last_chunk: str | None = None) -> list[list[Any]]:
        if table == "literary_texts":
            rows = self.sources.execute(
                "SELECT id, chunk_id, text FROM literary_texts WHERE source_file=? AND work_id=? "
                "ORDER BY chunk_id, id", (source_file, work_id))
        else:
            rows = self.sources.execute(
                "SELECT id, chunk_id, text FROM textbooks WHERE source_file=? AND chunk_id BETWEEN ? AND ? "
                "ORDER BY chunk_id, id", (source_file, first_chunk, last_chunk))
        out = [[row[0], row[1], len(row[2]), hashlib.sha256(row[2].encode()).hexdigest()] for row in rows]
        require(out, "passage_rows_missing")
        return out

    def puls(self, word: str) -> list[dict[str, Any]]:
        rows = self.sources.execute(
            "SELECT id, word, level, pos, guideword FROM puls_cefr WHERE word=? ORDER BY id", (word,))
        return [{"id": row[0], "word": row[1], "level": row[2], "pos": row[3], "guideword": row[4]} for row in rows]
