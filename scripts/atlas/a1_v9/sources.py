"""Read-only VESUM and Sources readers for the v9 compiler.

Every reader returns plain data with a locator. Stores resolve through the storage
topology and open read-only. Stress comes from the existing ULIF-first oracle
(`scripts.verification.stress`): only ULIF and reviewed-override readings count as
display evidence, so a trie-only reading stays unresolved.
"""

from __future__ import annotations

import hashlib
import html
import itertools
import json
import re
import unicodedata
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.storage.topology import StoreRefusal, resolve_store

TATOEBA_FILE = "registry/atlas/a1-v9/tatoeba.jsonl"
TATOEBA_FIELDS = frozenset(
    {"id", "text", "chunk_sha256", "contributor", "native_language", "license", "origin", "trail"}
)
# Russian, and the ISO 639-3 codes that say "unknown", "several", "uncoded" or "no language".
TATOEBA_REFUSED_LANGS = frozenset({"rus", "und", "mul", "mis", "zxx"})
ACUTE = "́"
DISPLAY_SOURCES = ("ulif", "override")
ANNA_SOURCE = "anna-ohoiko-500-verbs"
# v9 §5.B: the frozen corrected Anna-500 header parse.
ANNA_PLACEHOLDERS = frozenset({"", "―", "—", "-"})
ANNA_TOKEN = re.compile(r"^[а-яіїєґ']+$")


class Refusal(ValueError):
    """A fail-closed refusal with a typed reason."""


def require(condition: object, reason: str) -> None:
    if not condition:
        raise Refusal(reason)


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def checked_tatoeba(row: dict[str, Any]) -> bool:
    """A sentence of a native Ukrainian contributor whose whole chain of translation is known, without Russian.

    `trail` runs from the sentence to the original: `[{id, lang}, ..., {id, lang, original: true}]`.
    """
    trail = row.get("trail")
    if set(row) != TATOEBA_FIELDS or not isinstance(trail, list) or not all(isinstance(hop, dict) for hop in trail):
        return False
    text, who, ids = row["text"], row["contributor"], [hop.get("id") for hop in trail]
    langs = [hop["lang"] if isinstance(hop.get("lang"), str) else "" for hop in trail]
    return (
        all(type(n) is int and n > 0 for n in [row["id"], *ids])
        and ids[:1] == [row["id"]]
        and len(set(ids)) == len(ids)
        and all(set(hop) == {"id", "lang"} for hop in trail[:-1])
        and set(trail[-1]) == {"id", "lang", "original"}
        and trail[-1]["original"] is True
        and langs[0] == "ukr"
        and all(re.fullmatch(r"[a-z]{3,4}", lang) and lang not in TATOEBA_REFUSED_LANGS for lang in langs)
        and row["origin"] == ("translation" if len(trail) > 1 else "original")
        and row["native_language"] == "ukr"
        and row["license"] == "CC BY 2.0 FR"
        and isinstance(who, str)
        and who.strip() == who != ""
        and isinstance(text, str)
        and text_sha256(text) == row["chunk_sha256"]
    )


def load_tatoeba(path: Path) -> dict[int, dict[str, Any]]:
    """Read the selected sentences offline, in the order of their numbers. One bad row stops the build."""
    if not path.exists():
        return {}

    def unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        fields = dict(pairs)
        require(len(fields) == len(pairs), "tatoeba_duplicate_field")
        return fields

    rows: dict[int, dict[str, Any]] = {}
    try:
        with path.open(encoding="utf-8", newline="\n") as stream:
            for line in stream:
                row = json.loads(line, object_pairs_hook=unique_fields)
                require(isinstance(row, dict) and checked_tatoeba(row), "tatoeba_source_mismatch")
                require(row["id"] > max(rows, default=0), "tatoeba_not_sorted_by_id")
                rows[row["id"]] = {"table": "tatoeba", **row}
    except Refusal:
        raise
    except (ValueError, RecursionError) as exc:
        raise Refusal("tatoeba_file_malformed") from exc
    require(rows, "tatoeba_file_empty")
    return rows


def plain(text: str) -> str:
    return unicodedata.normalize("NFC", text.replace(ACUTE, ""))


def single_mark_readings(stressed: str) -> list[str]:
    """Split a dual-stress source spelling (ULIF «ма́ми́») into single-mark alternatives."""
    bare = stressed.replace(ACUTE, "")
    positions, index = [], 0
    for char in stressed:
        if char == ACUTE:
            positions.append(index)
        else:
            index += 1
    return [bare[:position] + ACUTE + bare[position:] for position in positions]


def split_stress_readings(stressed: str) -> list[str]:
    """Expand alternative stress marks while preserving compound hyphenated stresses.

    «виши́ва́нка» (one word, two marks) → ['виши́ванка', 'вишива́нка'].
    «си́ньо-жо́втий» (compound, one mark per part) → ['си́ньо-жо́втий'].
    """
    if ACUTE not in stressed:
        return []
    if "-" not in stressed:
        return single_mark_readings(stressed)
    parts = stressed.split("-")
    expanded = [single_mark_readings(p) if ACUTE in p else [p] for p in parts]
    return ["-".join(combo) for combo in itertools.product(*expanded)]


def parse_anna_header(section_number: int, full_text: str) -> dict[str, list[str]]:
    """Return {"imperf": [...], "perf": [...]} for one Anna-500 section (v9 §5.B steps 1-5)."""
    lines = [line.strip() for line in full_text.splitlines() if line.strip()]
    header = lines[0]
    if section_number == 157:
        header = re.sub(r"\s+I\s+", " | ", header, count=1)
    elif section_number in (277, 341, 365):
        header = lines[0] + re.sub(r"^[\ś]+", "", lines[1])
    elif section_number == 383:
        header = re.split(r"\s{3,}", lines[0])[-1]
    header = re.split(r"\s+Present\s*/\s*Future", header, maxsplit=1)[0]
    sides = header.split("|")
    out: dict[str, list[str]] = {"imperf": [], "perf": []}
    for aspect, side in zip(("imperf", "perf"), sides, strict=False):
        for token in side.split(","):
            token = re.sub(r"\[с[яь]\]", "", token).replace(ACUTE, "")
            token = token.replace("’", "'").replace("`", "'").strip().lower()
            if token in ANNA_PLACEHOLDERS:
                continue
            require(ANNA_TOKEN.match(token), f"anna_token_invalid:{section_number}:{token}")
            out[aspect].append(token)
    return out


class SourceReaders:
    """Bind one pinned Sources generation and the VESUM store for one compile."""

    def __init__(self, root: Path, stack: ExitStack) -> None:
        self.tatoeba = load_tatoeba(root / TATOEBA_FILE)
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
        self._anna: dict[str, list[dict[str, Any]]] | None = None
        self._entry_ranges: dict[int, tuple[int, int]] | None = None
        self._puls: dict[str, str] | None = None

    def reset_caches(self) -> None:
        self._stress_cache.clear()
        self._anna = None
        self._entry_ranges = None
        self._puls = None

    # ------------------------------------------------------------------ pins

    def pins(self) -> dict[str, Any]:
        from scripts.verification.stress import source_info

        meta = sorted(map(list, self.vesum.execute("SELECT key, value FROM vesum_build_metadata")))
        return {
            "sources_generation": self.generation,
            "vesum_build_sha256": digest(meta),
            "stress_oracle_sha256": digest(source_info()),
        }

    # ------------------------------------------------------------------ VESUM

    @staticmethod
    def _form(row: Any) -> dict[str, Any]:
        return {"id": row[0], "entry_id": row[1], "form": row[2], "lemma": row[3], "pos": row[4], "tags": row[5]}

    def _entry_id_ranges(self) -> dict[int, tuple[int, int]]:
        ranges: dict[int, tuple[int, int]] | None = getattr(self, "_entry_ranges", None)
        if ranges is None:
            rows = self.vesum.execute("SELECT entry_id, min(id), max(id) FROM forms_all GROUP BY entry_id")
            ranges = {int(row[0]): (int(row[1]), int(row[2])) for row in rows}
            self._entry_ranges = ranges
        return ranges

    def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
        bounds = self._entry_id_ranges().get(int(entry_id))
        if bounds is None:
            return []
        lo, hi = bounds
        rows = self.vesum.execute(
            "SELECT id, entry_id, word_form, lemma, pos, tags FROM forms_all "
            "WHERE id BETWEEN ? AND ? AND +entry_id=? ORDER BY id",
            (lo, hi, int(entry_id)),
        )
        return [self._form(row) for row in rows]

    def lemma_entries(self, lemma: str, pos: str) -> list[int]:
        """Entries whose citation row is the lemma itself (word_form == lemma) for one stored POS."""
        rows = self.vesum.execute(
            "SELECT DISTINCT entry_id FROM forms_all WHERE lemma=? AND word_form=? AND pos=? ORDER BY entry_id",
            (lemma, lemma, pos),
        )
        return [row[0] for row in rows]

    def forms_by_spelling(self, form: str, pos: str) -> list[dict[str, Any]]:
        rows = self.vesum.execute(
            "SELECT id, entry_id, word_form, lemma, pos, tags FROM forms_all WHERE word_form=? AND pos=? ORDER BY id",
            (form, pos),
        )
        return [self._form(row) for row in rows]

    def analyses(self, form: str) -> list[dict[str, Any]]:
        rows = self.vesum.execute(
            "SELECT id, entry_id, word_form, lemma, pos, tags FROM forms_all WHERE word_form=? ORDER BY id", (form,)
        )
        return [self._form(row) for row in rows]

    _LATIN_LOOKALIKES = frozenset("ABCEHIKMOPTXaceiopx")
    _LATIN_TO_CYRILLIC = str.maketrans("ABCEHIKMOPTXaceiopx", "АВСЕНІКМОРТХасеіорх")

    def _puls_levels(self) -> dict[str, str]:
        """PULS word → lowest level. The stored table stays as downloaded; its spellings are read here.

        «п&#39;ять» is п'ять, «вже, уже» gives its level to both variants, «Привіт!» to привіт,
        and a Cyrillic word with a stray Latin lookalike letter («Cпасибі!») to its Cyrillic spelling.
        A row with a phrase («камера схову», «перед тим, як») counts only as a whole. A word with
        a row of its own keeps that level, whatever a shared row says.
        """
        levels: dict[str, str] | None = getattr(self, "_puls", None)
        if levels is None:
            own: dict[str, str] = {}
            shared: dict[str, str] = {}
            for stored, level in self.sources.execute("SELECT word, level FROM puls_cefr WHERE level != ''"):
                word = html.unescape(stored)
                mixed_latin = any("\u0400" <= c <= "\u04ff" for c in word) and any(
                    c in self._LATIN_LOOKALIKES for c in word
                )
                if mixed_latin:
                    word = word.translate(self._LATIN_TO_CYRILLIC)
                target, spellings = own, [word]
                if " " not in word.replace(", ", ","):
                    if ", " in word:
                        target, spellings = shared, word.split(", ")
                    elif word.endswith("!"):
                        target, spellings = shared, [word.rstrip(".!").lower()]
                if mixed_latin:
                    target = shared
                for spelling in spellings:
                    target[spelling] = min(level, target.get(spelling, level))
            levels = self._puls = {**shared, **own}
        return levels

    def puls_level(self, lemma: str) -> str | None:
        """Lowest PULS CEFR level listed for a lemma (A1 < A2 < B1 < B2 < C1), or None."""
        return self._puls_levels().get(lemma.replace("’", "'").replace("ʼ", "'"))

    # ------------------------------------------------------------------ ULIF

    def ulif_entries(self, lemma: str) -> list[dict[str, Any]]:
        rows = self.sources.execute(
            "SELECT id, canonical_headword, grammatical_label, content_sha256, status, sense_gloss, homonym_checked "
            "FROM ulif_dictua_entries "
            "WHERE status IN ('ok', 'not_found', 'transient_error', 'parse_error') AND normalized_query=? "
            "ORDER BY id",
            (lemma,),
        )
        return [
            {
                "id": r[0],
                "headword": r[1],
                "label": r[2],
                "sha256": r[3],
                "status": r[4],
                "gloss": r[5] or "",
                "homonym_checked": r[6] == 1,
            }
            for r in rows
        ]

    def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
        rows = self.sources.execute(
            "SELECT id, form_unstressed, form_stressed, grammatical_tags, variant_order FROM ulif_forms "
            "WHERE entry_id=? ORDER BY id",
            (entry_id,),
        )
        return [
            {"id": r[0], "form": r[1], "stressed": r[2], "tags": json.loads(r[3] or "[]"), "variant": r[4]}
            for r in rows
        ]

    def ulif_stressed_forms(self, form: str, *, allow_capitalized_head: bool = False) -> list[dict[str, Any]]:
        """Verified stressed ULIF form rows (`status='ok'`, `homonym_checked=1`) matching `form`."""
        rows = self.sources.execute(
            "SELECT f.id, f.entry_id, e.canonical_headword, e.grammatical_label, f.form_unstressed, f.form_stressed "
            "FROM ulif_forms f JOIN ulif_dictua_entries e ON f.entry_id = e.id "
            "WHERE e.status='ok' AND e.homonym_checked=1 AND f.form_unstressed=? AND f.form_stressed LIKE ? "
            "ORDER BY f.id",
            (form, f"%{ACUTE}%"),
        )
        out = [
            {
                "id": r[0],
                "entry_id": r[1],
                "headword": r[2],
                "label": r[3],
                "form": r[4],
                "stressed": r[5],
            }
            for r in rows
        ]
        if not allow_capitalized_head:
            out = [r for r in out if not r["headword"][:1].isupper()]
        return out

    # ------------------------------------------------------------------ stress

    def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
        key = (form, tags, lemma)
        if key not in self._stress_cache:
            self._stress_cache[key] = self._stress(form, tags, lemma)
        return self._stress_cache[key]

    def _stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
        from scripts.verification.stress import verify_stress

        result = verify_stress(form, tags=tags, lemma=lemma)
        matches = result.get("matches") or []
        if result["status"] == "ambiguous":
            # Ambiguous stays unresolved unless every reading comes from one ULIF entry and no
            # compatible VESUM analysis is left uncovered.
            entries = {tuple(sorted({e.get("entry_id") for e in m.get("evidence") or []})) for m in matches}
            if (
                result.get("uncovered_vesum_analyses")
                or any(m["source"] != "ulif" for m in matches)
                or len(entries) != 1
                or not all(next(iter(entries)))
            ):
                return {"state": "unresolved", "reason": "ambiguous_homograph", "readings": []}
        elif result["status"] != "ok" or not matches:
            return {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}
        if any(match["source"] not in DISPLAY_SOURCES for match in matches):
            return {"state": "unresolved", "reason": "trie_only", "readings": []}
        readings: list[dict[str, Any]] = []
        for match in matches:
            if match["source"] == "override":
                evidence = ["stress_overrides"]
            else:
                evidence = [f"ulif_forms:{e['id']}" for e in match.get("evidence") or []]
            for reading in split_stress_readings(match["stressed_form"]):
                if reading not in [r["reading"] for r in readings]:
                    readings.append({"reading": reading, "evidence": evidence})
        return {"state": "marked", "reason": None, "readings": readings}

    # ------------------------------------------------------------------ dictionaries

    def sum20_official(self, key: str) -> list[dict[str, Any]]:
        """Official СУМ-20 rows, unquarantined only (v9 §2.B: COALESCE(quarantine_reason,'') = '')."""
        rows = self.sources.execute(
            "SELECT id, headword, article_text, wordid FROM sum20_articles WHERE normalized_lookup_key=? "
            "AND COALESCE(quarantine_reason, '') = '' ORDER BY id",
            (key,),
        )
        return [
            {
                "table": "sum20_articles",
                "id": r[0],
                "headword": r[1],
                "article_text": r[2],
                "sha256": text_sha256(r[2]),
                "key": str(r[3]) if r[3] else None,
            }
            for r in rows
        ]

    def sum20_mirror(self, key: str) -> list[dict[str, Any]]:
        from scripts.wiki import sum20_mirror

        served = sum20_mirror.served_rows(self.sources, sum20_mirror.mirror_key(key))
        return [
            {
                "table": "sum20_mirror_articles",
                "id": row["id"],
                "headword": row["headword"],
                "article_text": row["article_text"],
                "sha256": text_sha256(row["article_text"]),
                "relation": relation,
            }
            for row, relation in served
        ]

    def vts(self, key: str) -> list[dict[str, Any]]:
        """ВТС rows admitted by v9 §2.B: reference role, zero sovietization risk."""
        rows = self.sources.execute(
            "SELECT id, text FROM slovnyk_me_entries WHERE dictionary_slug='vts' AND use_role='reference' "
            "AND sovietization_risk=0 AND normalized_word=? COLLATE NOCASE AND normalized_word=? ORDER BY id",
            (key, key),
        )
        return [
            {"table": "slovnyk_me_entries", "id": r[0], "article_text": r[1], "sha256": text_sha256(r[1])} for r in rows
        ]

    # ------------------------------------------------------------------ passages

    def read_passage(self, table: str, row_id: int) -> dict[str, Any] | None:
        """Read one passage row from an allowlisted corpus or dictionary table in `sources.db`."""
        from . import examples

        if table in examples.SUPPORTED_TABLES:
            return examples.passage_row(self, row_id, table)
        if table == "external_articles":
            row = self.sources.execute(
                "SELECT id, chunk_id, source_file, text FROM external_articles WHERE id=?",
                (row_id,),
            ).fetchone()
            if row is None:
                return None
            return {"table": table, "id": row[0], "chunk_id": row[1], "source_file": row[2], "text": row[3]}
        if table == "textbook_sections":
            row = self.sources.execute(
                "SELECT id, source_file, full_text FROM textbook_sections WHERE id=?",
                (row_id,),
            ).fetchone()
            if row is None:
                return None
            return {"table": table, "id": row[0], "chunk_id": None, "source_file": row[1], "text": row[2]}
        return None

    # ------------------------------------------------------------------ Anna-500 (cross-check only)

    def anna_pairs(self) -> dict[str, list[dict[str, Any]]]:
        """Lemma → Anna-500 sections that list it, with the partner side. Regression witness only."""
        if self._anna is None:
            index: dict[str, list[dict[str, Any]]] = {}
            rows = self.sources.execute(
                "SELECT section_number, full_text FROM textbook_sections WHERE source_file=? "
                "ORDER BY CAST(section_number AS INTEGER)",
                (ANNA_SOURCE,),
            ).fetchall()
            require(len(rows) == 500, "anna_500_section_count")
            for number, text in rows:
                parsed = parse_anna_header(int(number), text)
                for aspect, other in (("imperf", "perf"), ("perf", "imperf")):
                    for lemma in parsed[aspect]:
                        index.setdefault(lemma, []).append(
                            {"section": int(number), "aspect": aspect, "partners": parsed[other]}
                        )
            self._anna = index
        return self._anna
