"""Dictionary and witness lookup materialization and word-card read API.

Materializes VTS (with Roman-numeral homonym split, A1 header rules, header
stress variants, sense numbering, and ``Джерело:`` footer quarantine), SUM-20
official and mirror articles, ESUM, Hrinchenko (strictly as pre-Soviet witness),
Atlas, Wiktionary, DMKlinger, and Slovnyk secondary witnesses under the S1
contract. SUM-11 stays strictly on Sources and never enters this normative store.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from lu_machinery.storage.topology import store_locality

from scripts.lexdata import lookup_ulif_vesum as uv
from scripts.lexdata import records, schema, stress
from scripts.lexdata.canonical import canonical_json, is_sha256_hex, sha256_canonical, sha256_text
from scripts.wiki.sum20_official import normalize_sum20_lookup

VTS_PARSER_VERSION = "vts-lookup-v1"
SUM20_PARSER_VERSION = "sum20-lookup-v1"
SUM20_MIRROR_PARSER_VERSION = "sum20-mirror-lookup-v1"
ESUM_PARSER_VERSION = "esum-lookup-v1"
GRINCHENKO_PARSER_VERSION = "grinchenko-lookup-v1"
ATLAS_PARSER_VERSION = "atlas-lookup-v1"
WIKTIONARY_PARSER_VERSION = "wiktionary-lookup-v1"
DMKLINGER_PARSER_VERSION = "dmklinger-lookup-v1"
SLOVNYK_PARSER_VERSION = "slovnyk-lookup-v1"

ACUTE = stress.ACUTE
SUPERSCRIPTS = "¹²³⁴⁵⁶⁷⁸⁹"
SOURCE_TAIL = re.compile(r"\s+Джерело:.*$", re.IGNORECASE | re.DOTALL)
MIRROR_HEADER = re.compile(r"(?<!\S)([А-ЯІЇЄҐ'’ʼ`́-]{2,})([¹²³⁴⁵⁶⁷⁸⁹]?)(?=,)")

HEADER_SCAN_LIMIT = 500
PRONOUN_HEADER_LIMIT = 200
PRONOUN_SENSE1_HEADER = re.compile(
    r"^\s*,?\s*[а-яіїєґ'’ʼ́-]+,\s*[а-яіїєґ'’ʼ́-]+\.\s*1(?:\.|》)\s*[Зз]айм\."
)
PRONOUN_PREFIX_ABBREVS = frozenset({
    "наз", "род", "дав", "знах", "ор", "місц", "в", "одн", "мн", "ос",
    "прийм", "заст", "розм", "рідко", "т", "ін",
})
PRONOUN_HEADER_ABBREVS = PRONOUN_PREFIX_ABBREVS | frozenset({
    "ч", "ж", "с", "особ", "присв", "вказ", "запереч", "неознач",
})
PRONOUN_SENTENCE_WORD = re.compile(r"(?<![А-ЯІЇЄҐ])[А-ЯІЇЄҐ][а-яіїєґ]")
NOUN_SUFFIX_GENITIVE = re.compile(r"-[а-яіїєґ'’`́]+,\s*(?:ч|ж|с)\.")

INDECLINABLE_HEADER = re.compile(r"\s*невідм\.,\s*(?:ч|ж|с|мн)\.")
VERB_HEADER = re.compile(
    r"[^.;》]+(?:;[^.;》]+)*;\s*мин\. ч\. [^.;》]+;\s*наказ\. сп\. [^.;》]+;\s*(?:недок|док)\.\s*"
)
GENITIVE_HEADER = re.compile(r"\s*(-?[а-яіїєґ'’`́]+),\s*(?:ч|ж|с)\.")
CROSS_REFERENCE = re.compile(r"(?:(?<!\w)див\.|(?<!\w)[Тт]е саме, що)\s+([А-Яа-яІіЇїЄєҐґ'’`́-]+)\s+$")
SENSE_GUILLEMET_RE = re.compile(r"(?<!\d)(\d+)》")
SENSE_PAREN_RE = re.compile(r"(?:^|\s)(\d+)\)\s+")
_HEAD_TOKEN_RE = re.compile(r"[А-Яа-яІіЇїЄєҐґ'’ʼ`́-]+")
_EXCLUDED_SLOVNYK_SET = frozenset(schema.EXCLUDED_SLOVNYK_SLUGS)
_EXCLUDED_SOURCE_SET = frozenset(schema.PHASE1_EXCLUDED_SOURCES)

MIRROR_ONLY = "mirror_only"
AGREES = "agrees_with_official"
OFFICIAL_QUARANTINED = "official_quarantined"
DIFFERS = "differs_from_official"


def _require_pos_int(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise uv.LookupInputError(f"invalid_{name}")
    return value


def _require_int(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise uv.LookupInputError(f"invalid_{name}")
    return value


def _require_nonempty_str(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise uv.LookupInputError(f"invalid_{name}")
    return value


def _require_str(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise uv.LookupInputError(f"invalid_{name}")
    return value


def _dict_key(text: str) -> str:
    return stress.unstressed_key(uv.nfc(text)).casefold()


def vts_stress(text: str) -> str:
    """Convert VTS backtick-before-vowel stress notation to NFC combining acute."""
    return uv.nfc(re.sub(r"`([аеєиіїоуюяАЕЄИІЇОУЮЯ])", rf"\1{ACUTE}", text))


def stress_forms(head: str) -> list[str]:
    """Expand double-stressed words into ordered single-stress readings."""
    parts = re.split(r"([\s-]+)", uv.nfc(head))
    options: list[list[str]] = []
    for part in parts:
        positions = [i for i, ch in enumerate(part) if ch == ACUTE]
        if len(positions) <= 1:
            options.append([part])
            continue
        plain = part.replace(ACUTE, "")
        variants: list[str] = []
        for keep in positions:
            letters_before = sum(1 for ch in part[:keep] if ch != ACUTE)
            variants.append(plain[:letters_before] + ACUTE + plain[letters_before:])
        options.append(variants)
    forms = [""]
    for choices in options:
        forms = [prefix + choice for prefix in forms for choice in choices]
    seen: list[str] = []
    for form in forms:
        if form not in seen:
            seen.append(form)
    return seen


def _strip_parentheticals(text: str, *, limit: int = HEADER_SCAN_LIMIT) -> str:
    out: list[str] = []
    depth = 0
    for ch in text[:limit]:
        if ch == "(":
            if depth == 0:
                out.append(" ")
            depth += 1
        elif ch == ")":
            if depth > 0:
                depth -= 1
        elif depth == 0:
            out.append(ch)
    return "".join(out)


def _pronoun_header(tail: str, sense_sep: str) -> str | None:
    cleaned = _strip_parentheticals(tail, limit=PRONOUN_HEADER_LIMIT)
    match = PRONOUN_SENSE1_HEADER.match(cleaned)
    if match:
        return match[0]
    lead = cleaned.split(sense_sep, 1)[0]
    hit = re.search(r"[,;]\s*займ\.", lead)
    if not hit:
        return None
    before = lead[:hit.start()]
    if PRONOUN_SENTENCE_WORD.search(before) or NOUN_SUFFIX_GENITIVE.search(before):
        return None
    for dot in re.finditer(r"([А-Яа-яІіЇїЄєҐґ]+)\.(.)", before + " "):
        token = dot[1].casefold()
        following = dot[2]
        if token not in PRONOUN_HEADER_ABBREVS:
            return None
        if token in PRONOUN_PREFIX_ABBREVS:
            if following not in (",", ";") and not following.isspace():
                return None
        elif following not in (",", ";"):
            return None
    return lead[:hit.end()]


def grammar_pos(text: str) -> str | None:
    """Extract explicit dictionary grammar POS, never guessing from definitions."""
    cleaned = _strip_parentheticals(text).casefold()
    for pattern, pos in (
        (r"\bзайм\.", "pron"),
        (r"\bприсл\.", "adv"),
        (r"\b(?:недок|док)\.", "verb"),
        (r"\bприкм\.", "adj"),
        (r"\bчисл\.", "numr"),
        (r"\bприйм\.", "prep"),
        (r"\bспол\.", "conj"),
        (r"\bчаст\.", "part"),
        (r"\bвиг\.", "intj"),
        (r"(?:^|[ ,])(?:ч|ж|с|мн)\.", "noun"),
        (r"(?:^|[ ,])-?а,\s*-?е\.", "adj"),
    ):
        if re.search(pattern, cleaned):
            return pos
    return None


def _cross_reference(text: str, marker: re.Match[str], spelling: str) -> bool:
    before = CROSS_REFERENCE.search(text, max(0, marker.start() - 80), marker.start())
    return bool(
        before
        and _dict_key(vts_stress(before[1])) != spelling
        and re.match(r"[IVX]+\s+\d+\)", text[marker.start():])
    )


def _extract_stress_variants(header: str, primary_head: str, spelling: str) -> list[str]:
    """Collect every stress variant printed on a VTS partition's header line in source order."""
    variants: list[str] = []
    for form in stress_forms(primary_head):
        if form and form not in variants:
            variants.append(form)
    # Scan the leading header zone before sense 1 for explicit parallel stress variants
    # (e.g. "ко́са коса́ -и, ж." or "ко́са, коса́ -и, ж.").
    lead = re.split(r"\d+》", header, maxsplit=1)[0]
    lead_prefix = _strip_parentheticals(lead, limit=120).partition(".")[0]
    for match in _HEAD_TOKEN_RE.finditer(lead_prefix):
        tok = vts_stress(match.group(0))
        while _dict_key(tok) != spelling and "-" in tok:
            tok = tok.rsplit("-", 1)[0]
        if _dict_key(tok) != spelling:
            continue
        for form in stress_forms(tok):
            if form and form not in variants:
                variants.append(form)
    return variants


def _extract_sense_numbers(body: str) -> list[int]:
    """Extract ordered sense ordinals printed inside a VTS partition."""
    guillemet = [int(m.group(1)) for m in SENSE_GUILLEMET_RE.finditer(body)]
    if guillemet:
        return guillemet
    return [int(m.group(1)) for m in SENSE_PAREN_RE.finditer(body)]


def _vts_partition_one(
    text: str,
    start: int,
    end: int,
    spelling: str,
    roman: bool,
    a1_rules: bool,
    *,
    genitive: bool = False,
) -> dict[str, Any] | None:
    while start < end and text[start].isspace():
        start += 1
    while start < end and text[end - 1].isspace():
        end -= 1
    body = text[start:end]
    header = re.sub(r"^[IVX]+\s+", "", body)
    tokens = header.split()
    head = _HEAD_TOKEN_RE.match(tokens[0]) if tokens else None
    raw_head = head[0] if head else ""
    stressed = vts_stress(raw_head) if raw_head else ""
    raw_prefix_len = len(raw_head)
    while _dict_key(stressed) != spelling and "-" in stressed:
        stressed = stressed.rsplit("-", 1)[0]
        raw_prefix_len = raw_head.rfind("-", 0, raw_prefix_len)
    if a1_rules and raw_head and _dict_key(stressed) != spelling:
        for cut in range(len(spelling), len(raw_head)):
            prefix = vts_stress(raw_head[:cut])
            if _dict_key(prefix) == spelling and ACUTE in prefix:
                candidate_tail = header[header.find(raw_head) + cut:]
                pron_check = _pronoun_header(candidate_tail, "1》")
                if pron_check is not None and grammar_pos(pron_check) == "pron":
                    stressed = prefix
                    raw_prefix_len = cut
                    break
    if _dict_key(stressed) != spelling:
        return None
    after_head = header[header.find(raw_head) + raw_prefix_len:] if raw_head else ""
    grammar = re.sub(r"^\s*1》\s*", "", after_head)
    segment = re.split(r"\d+》", grammar, maxsplit=1)[0]
    # Also allow parallel same-spelling stress variant before grammar (e.g. "ко́са коса́ -и, ж.").
    variant_trimmed = segment
    variant_match = re.match(r"^\s*,?\s*([А-Яа-яІіЇїЄєҐґ'’ʼ`́-]+)(?=\s|,|-)", variant_trimmed)
    if variant_match is not None:
        cand = vts_stress(variant_match.group(1))
        base_cand = cand.rsplit("-", 1)[0] if "-" in cand and _dict_key(cand) != spelling else cand
        if _dict_key(base_cand) == spelling:
            variant_trimmed = variant_trimmed[variant_match.end():]
            if "-" in cand and _dict_key(cand) != spelling:
                variant_trimmed = "-" + cand.rsplit("-", 1)[1] + variant_trimmed
    indeclinable = INDECLINABLE_HEADER.match(variant_trimmed) if a1_rules else None
    match = GENITIVE_HEADER.match(variant_trimmed) if a1_rules else None
    printed = _dict_key(vts_stress(match[1])) if match else None
    pronoun_hdr = _pronoun_header(after_head, "1》") if a1_rules else None
    implicit_head = False
    if genitive:
        if match is not None and printed is not None and not printed.startswith("-"):
            grammar = match[0]
            implicit_head = True
        elif pronoun_hdr is not None and grammar_pos(pronoun_hdr) == "pron":
            grammar = pronoun_hdr
            printed = None
        else:
            return None
    elif indeclinable:
        grammar = indeclinable[0]
    elif a1_rules and VERB_HEADER.fullmatch(segment) and len(re.findall(r"(?<!\w)(?:недок|док)\.", segment)) == 1:
        grammar = segment
    elif pronoun_hdr is not None:
        grammar = pronoun_hdr
        printed = None
    else:
        grammar = _strip_parentheticals(variant_trimmed).partition(".")[0] + "."
    part: dict[str, Any] = {
        "text": body,
        "head": stressed,
        "stress_variants": _extract_stress_variants(header, stressed, spelling),
        "sense_numbers": _extract_sense_numbers(body),
        "pos": grammar_pos(grammar),
        "aspect": "imperf" if "недок." in grammar else "perf" if "док." in grammar else None,
        "partition": body.split()[0] if roman else "article",
        "span": [start, end],
        "implicit_head": implicit_head,
    }
    if printed is not None:
        part["genitive"] = printed
    return part


def parse_vts_partitions(text: str, spelling: str, *, a1_rules: bool = False) -> list[dict[str, Any]]:
    """Split an authenticated VTS article into distinct Roman-numeral homonym blocks.

    Matches ``word_card_meanings.vts_partitions`` while also recording every
    header stress variant and ordered sense numbering. The ``Джерело:`` footer
    is always excluded before partitioning.
    """
    spelling_key = _dict_key(spelling)
    lookup = re.match(rf"\s*{re.escape(spelling_key)}\s+", text, re.IGNORECASE)
    start = lookup.end() if lookup else 0
    footer = SOURCE_TAIL.search(text)
    end = footer.start() if footer else len(text)
    markers = list(re.compile(r"(?<!\S)[IVX]+(?=\s)").finditer(text, start, end))
    if a1_rules and markers and all(_cross_reference(text, marker, spelling_key) for marker in markers):
        markers = []
    if not markers:
        spans = [(start, end)]
    else:
        if text[start:markers[0].start()].strip():
            return []
        spans = [
            (m.start(), markers[i + 1].start() if i + 1 < len(markers) else end)
            for i, m in enumerate(markers)
        ]
        if any(not re.match(r"[IVX]+\s+\S+", text[a:b]) for a, b in spans):
            return []
    parsed = [_vts_partition_one(text, a, b, spelling_key, bool(markers), a1_rules) for a, b in spans]
    out = [part for part in parsed if part is not None]
    if len(out) == len(parsed):
        return out
    if a1_rules and lookup and not markers:
        retry = _vts_partition_one(text, 0, end, spelling_key, False, a1_rules, genitive=True)
        return [retry] if retry else []
    return []


def parse_mirror_partitions(article_text: str, headword: str, spelling: str, *, a1_rules: bool = False) -> list[dict[str, Any]]:
    """Split a served SUM-20 mirror page into numbered homonym blocks."""
    spelling_key = _dict_key(spelling)
    lookup = re.match(rf"\s*{re.escape(headword)}\s+", article_text, re.IGNORECASE)
    start = lookup.end() if lookup else 0
    footer = SOURCE_TAIL.search(article_text, start)
    end = footer.start() if footer else len(article_text)
    headers = [m for m in MIRROR_HEADER.finditer(article_text, start, end) if _dict_key(m[1].lower()) == spelling_key]
    if not headers or headers[0].start() != start:
        return []
    unnumbered_distinct = False
    if len(headers) > 1 and [m[2] for m in headers] != list(SUPERSCRIPTS[: len(headers)]):
        if not (
            a1_rules
            and all(not m[2] and ACUTE in m[1] for m in headers)
            and len({uv.nfc(m[1].lower()) for m in headers}) == len(headers)
            and all(re.search(r"[.!?]\s+$", article_text[start:m.start()]) for m in headers[1:])
        ):
            return []
        unnumbered_distinct = True
    out: list[dict[str, Any]] = []
    for i, header in enumerate(headers):
        first = header.start()
        last = headers[i + 1].start() if i + 1 < len(headers) else end
        body = article_text[first:last].rstrip()
        tail = article_text[header.end():first + len(body)]
        grammar = _pronoun_header(tail, " 1. ") or (_strip_parentheticals(tail).partition(".")[0] + ".")
        out.append({
            "text": body,
            "head": uv.nfc(header[1].lower()),
            "pos": grammar_pos(grammar),
            "aspect": "imperf" if "недок." in grammar else "perf" if "док." in grammar else None,
            "partition": header[1] + header[2] if len(headers) > 1 else "article",
            "span": [first, first + len(body)],
            "reason": None,
        })
    if unnumbered_distinct and any(part["pos"] is None for part in out):
        return []
    return out


def _authenticate_slovnyk_text(row: Mapping[str, Any], cache_root: Path | None) -> tuple[str | None, str | None]:
    """Authenticate full Slovnyk/VTS text against ``content_sha256`` and local cache."""
    text = _require_str(row.get("text"), "slovnyk_text")
    digest = _require_str(row.get("content_sha256") or "", "slovnyk_content_sha256")
    if digest and not is_sha256_hex(digest):
        raise uv.LookupInputError("malformed_slovnyk_content_sha256")
    if not digest or hashlib.sha256(text.encode("utf-8")).hexdigest() == digest:
        return text, None
    cache_rel = str(row.get("cache_path") or "")
    if not cache_rel:
        return None, "full_source_unavailable"
    relative = Path(cache_rel)
    if cache_root is None or relative.parts[:3] != ("data", "lexicon", "slovnyk_cache") or len(relative.parts) != 4:
        return None, "full_source_unavailable"
    path = cache_root / relative
    base = (cache_root / "data/lexicon/slovnyk_cache").resolve()
    if not path.resolve().is_relative_to(base) or store_locality(path) != "local":
        return None, "full_source_unavailable"
    try:
        parsed_cache = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(parsed_cache, dict):
            return None, "full_source_unavailable"
        lookups = parsed_cache.get("lookups")
        if not isinstance(lookups, dict):
            return None, "full_source_unavailable"
        lookup = lookups.get(row["dictionary_slug"])
        if not isinstance(lookup, dict):
            return None, "full_source_unavailable"
        cached_text = lookup.get("text")
        cached_slug = lookup.get("dictionary_slug")
        cached_url = lookup.get("source_url")
        cached_word = lookup.get("word")
        if (
            not isinstance(cached_text, str)
            or not isinstance(cached_slug, str)
            or not isinstance(cached_url, str)
            or not isinstance(cached_word, str)
        ):
            return None, "full_source_unavailable"
        if (cached_slug, cached_url, _dict_key(cached_word)) != (
            row["dictionary_slug"],
            row["source_url"],
            _dict_key(row["normalized_word"] or row["word"]),
        ):
            return None, "source_snapshot_mismatch"
        if hashlib.sha256(cached_text.encode("utf-8")).hexdigest() != digest:
            return None, "source_snapshot_mismatch"
    except (OSError, ValueError, KeyError, TypeError):
        return None, "full_source_unavailable"
    return cached_text, None


def _mirror_comparison_payload(headword: str, text: str, identity: str, *, staging: bool) -> tuple[str, str]:
    body = re.sub(r"<[^>]+>", "", html.unescape(text)).strip()
    if staging:
        body = re.sub(rf"^{re.escape(identity)}\s+", "", body, count=1)
        body = re.sub(r"\s+Джерело:\s*(?:Словник української мови|https?://).*$", "", body, flags=re.DOTALL)
    return normalize_sum20_lookup(headword), re.sub(r"\s+", "", body)


def classify_sum20_mirror(
    headword: str,
    article_text: str,
    official: Sequence[tuple[str, str, str, bool]],
) -> str:
    """Match ``scripts.wiki.sum20_mirror.classify`` exactly."""
    if not official:
        return MIRROR_ONLY
    payload = _mirror_comparison_payload(headword, article_text, headword, staging=True)
    live = [row for row in official if row[3]]
    if any(_mirror_comparison_payload(h, t, k, staging=False) == payload for h, t, k, _ in live):
        return AGREES
    return DIFFERS if live else OFFICIAL_QUARANTINED


# ---------------------------------------------------------------------------
# Adapters
# ---------------------------------------------------------------------------


class VtsLookupAdapter:
    """Materialize VTS articles with Roman homonym splitting and footer quarantine."""

    source_id = "vts"
    parser_id = "vts"
    stores = ("sources",)
    tables = ("lookup_vts_entries", "lookup_vts_partitions", "lookup_vts_quarantine")

    def _iter_rows(self, l0: Mapping[str, Any]) -> Iterator[tuple[dict[str, Any], str | None, str | None]]:
        conn = l0["sources"]
        if not uv.table_exists(conn, "slovnyk_me_entries"):
            return
        cache_root = l0.get("slovnyk_cache_root")
        for row in uv.iter_dict_rows(
            conn,
            "SELECT id, word, normalized_word, dictionary_slug, dictionary_label, source_url, "
            "text, content_sha256, cache_path, use_role FROM slovnyk_me_entries "
            "WHERE dictionary_slug = 'vts' ORDER BY id",
        ):
            full_text, auth_reason = _authenticate_slovnyk_text(row, cache_root)
            yield row, full_text, auth_reason

    def _l0_rows(self, row: Mapping[str, Any], full_text: str | None, auth_reason: str | None) -> tuple[records.L0Row, ...]:
        row_id = _require_pos_int(row.get("id"), "vts_id")
        rows = [records.L0Row(f"sources:slovnyk_me_entries:id={row_id}", records.row_fingerprint(row))]
        auth_payload = {"text_sha256": sha256_text(full_text) if full_text is not None else None, "reason": auth_reason}
        rows.append(records.L0Row(f"vts_auth:id={row_id}", sha256_canonical(auth_payload)))
        return tuple(rows)

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for row, full_text, reason in self._iter_rows(l0):
                row_id = _require_pos_int(row.get("id"), "vts_id")
                fp = sha256_canonical(sorted([r.locator, r.fingerprint] for r in self._l0_rows(row, full_text, reason)))
                yield f"sources:slovnyk_me_entries:id={row_id}", fp

        return uv.streaming_selection_snapshot(
            "SELECT * FROM slovnyk_me_entries WHERE dictionary_slug = 'vts' ORDER BY id",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for row, full_text, auth_reason in self._iter_rows(l0):
            row_id = _require_pos_int(row.get("id"), "vts_id")
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=f"sources:slovnyk_me_entries:id={row_id}",
                unit_kind="page",
                l0_rows=self._l0_rows(row, full_text, auth_reason),
                payload={"row": row, "full_text": full_text, "auth_reason": auth_reason},
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        payload = unit.payload
        row = payload["row"]
        full_text: str | None = payload["full_text"]
        auth_reason: str | None = payload["auth_reason"]

        row_id = _require_pos_int(row.get("id"), "vts_id")
        slug = _require_nonempty_str(row.get("dictionary_slug"), "vts_dictionary_slug")
        if slug != "vts":
            raise uv.LookupInputError("unexpected_vts_dictionary_slug")
        word = _require_nonempty_str(row.get("word"), "vts_word")
        normalized_word = str(row.get("normalized_word") or "").strip() or word
        headword_key = _dict_key(normalized_word)
        if not headword_key:
            raise uv.LookupInputError("empty_vts_headword_key")
        dictionary_label = _require_str(row.get("dictionary_label") or "", "vts_dictionary_label")
        source_url = _require_str(row.get("source_url") or "", "vts_source_url")
        content_sha = _require_str(row.get("content_sha256") or "", "vts_content_sha256")
        raw_sha = sha256_text(full_text) if full_text is not None else records.row_fingerprint(row)

        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        entry_prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition="vts-busel-slovnyk-me",
            raw_locator=unit.l0_locator,
            raw_sha256=raw_sha,
            source_native_id=str(row_id),
            parser_version=parser_version,
        )
        prov_rows: list[tuple[Any, ...]] = [entry_prov]

        has_footer = bool(full_text is not None and SOURCE_TAIL.search(full_text))
        quarantine_reason: str | None = auth_reason
        if quarantine_reason is None and not has_footer:
            quarantine_reason = "missing_source_footer"
        quarantined = quarantine_reason is not None

        entry_tuple = (
            row_id,
            unit_id,
            entry_prov[0],
            "vts",
            headword_key,
            uv.nfc(word),
            dictionary_label,
            source_url,
            content_sha or raw_sha,
            int(has_footer),
            int(quarantined),
        )

        if quarantined:
            assert quarantine_reason is not None
            quarantine_tuple = (
                row_id,
                unit_id,
                entry_prov[0],
                "vts",
                headword_key,
                quarantine_reason,
                raw_sha,
            )
            return uv.LookupUnitResult(
                unit=unit,
                disposition="refused:truncated_source",
                quarantined=True,
                provenance_rows=tuple(prov_rows),
                table_rows={
                    "lookup_vts_entries": (entry_tuple,),
                    "lookup_vts_partitions": (),
                    "lookup_vts_quarantine": (quarantine_tuple,),
                },
            )

        assert full_text is not None
        partition_tuples: list[tuple[Any, ...]] = []
        for rule_mode, a1_rules in (("standard", False), ("a1", True)):
            parts = parse_vts_partitions(full_text, headword_key, a1_rules=a1_rules)
            if not parts:
                part_id = uv.source_row_id("vts_partition", str(row_id), rule_mode, "1")
                part_prov = uv.provenance_row(
                    unit_id=unit_id,
                    source_id=self.source_id,
                    edition="vts-busel-slovnyk-me",
                    raw_locator=f"{unit.l0_locator}[full_text:0:0]",
                    raw_sha256=raw_sha,
                    source_native_id=f"{row_id}:{rule_mode}:1",
                    parser_version=parser_version,
                )
                prov_rows.append(part_prov)
                partition_tuples.append((
                    part_id,
                    row_id,
                    unit_id,
                    part_prov[0],
                    "vts",
                    headword_key,
                    rule_mode,
                    1,
                    "unresolved",
                    "",
                    "[]",
                    None,
                    None,
                    None,
                    0,
                    "[]",
                    None,
                    0,
                    0,
                    "source_partition_unresolved",
                ))
                continue
            for ordinal, part in enumerate(parts, 1):
                span_start, span_end = int(part["span"][0]), int(part["span"][1])
                body_text = str(part["text"])
                part_id = uv.source_row_id("vts_partition", str(row_id), rule_mode, str(ordinal))
                part_prov = uv.provenance_row(
                    unit_id=unit_id,
                    source_id=self.source_id,
                    edition="vts-busel-slovnyk-me",
                    raw_locator=f"{unit.l0_locator}[full_text:{span_start}:{span_end}]",
                    raw_sha256=sha256_text(body_text),
                    source_native_id=f"{row_id}:{rule_mode}:{ordinal}",
                    parser_version=parser_version,
                )
                prov_rows.append(part_prov)
                partition_tuples.append((
                    part_id,
                    row_id,
                    unit_id,
                    part_prov[0],
                    "vts",
                    headword_key,
                    rule_mode,
                    ordinal,
                    str(part["partition"]),
                    str(part["head"]),
                    canonical_json(list(part["stress_variants"])),
                    part.get("pos"),
                    part.get("aspect"),
                    part.get("genitive"),
                    int(bool(part.get("implicit_head"))),
                    canonical_json(list(part["sense_numbers"])),
                    body_text,
                    span_start,
                    span_end,
                    None,
                ))

        return uv.LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=tuple(prov_rows),
            table_rows={
                "lookup_vts_entries": (entry_tuple,),
                "lookup_vts_partitions": tuple(partition_tuples),
                "lookup_vts_quarantine": (),
            },
        )


class Sum20LookupAdapter:
    """Materialize official SUM-20 articles, senses, and citations."""

    source_id = "sum20"
    parser_id = "sum20"
    stores = ("sources",)
    tables = ("lookup_sum20_articles", "lookup_sum20_senses", "lookup_sum20_citations")

    def _iter_bundles(self, l0: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        conn = l0["sources"]
        if not uv.table_exists(conn, "sum20_articles"):
            return
        has_senses = uv.table_exists(conn, "sum20_senses")
        has_citations = uv.table_exists(conn, "sum20_citations")
        for art in uv.iter_dict_rows(conn, "SELECT * FROM sum20_articles ORDER BY id"):
            art_id = _require_pos_int(art.get("id"), "sum20_article_id")
            senses = (
                uv.dict_rows(
                    conn,
                    "SELECT * FROM sum20_senses WHERE article_id = ? ORDER BY sense_order, id",
                    (art_id,),
                )
                if has_senses
                else []
            )
            citations = (
                uv.dict_rows(
                    conn,
                    'SELECT * FROM sum20_citations WHERE article_id = ? ORDER BY "order", id',
                    (art_id,),
                )
                if has_citations
                else []
            )
            yield {"article": art, "senses": senses, "citations": citations}

    def _l0_rows(self, bundle: Mapping[str, Any]) -> tuple[records.L0Row, ...]:
        art = bundle["article"]
        art_id = _require_pos_int(art.get("id"), "sum20_article_id")
        rows = [records.L0Row(f"sources:sum20_articles:id={art_id}", records.row_fingerprint(art))]
        for sense in bundle["senses"]:
            rows.append(records.L0Row(f"sources:sum20_senses:id={sense['id']}", records.row_fingerprint(sense)))
        for cite in bundle["citations"]:
            rows.append(records.L0Row(f"sources:sum20_citations:id={cite['id']}", records.row_fingerprint(cite)))
        return tuple(rows)

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for bundle in self._iter_bundles(l0):
                art_id = _require_pos_int(bundle["article"].get("id"), "sum20_article_id")
                fp = sha256_canonical(sorted([r.locator, r.fingerprint] for r in self._l0_rows(bundle)))
                yield f"sources:sum20_articles:id={art_id}", fp

        return uv.streaming_selection_snapshot(
            "SELECT * FROM sum20_articles ORDER BY id (+ senses, citations)",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for bundle in self._iter_bundles(l0):
            art_id = _require_pos_int(bundle["article"].get("id"), "sum20_article_id")
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=f"sources:sum20_articles:id={art_id}",
                unit_kind="page",
                l0_rows=self._l0_rows(bundle),
                payload=bundle,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        bundle = unit.payload
        art = bundle["article"]
        art_id = _require_pos_int(art.get("id"), "sum20_article_id")
        wordid = _require_pos_int(art.get("wordid"), "sum20_wordid")
        headword = _require_nonempty_str(art.get("headword"), "sum20_headword")
        lookup_key = str(art.get("normalized_lookup_key") or "").strip() or normalize_sum20_lookup(headword)
        if not lookup_key:
            raise uv.LookupInputError("invalid_sum20_lookup_key")
        stressed = _require_str(art.get("stressed_headword") or headword, "sum20_stressed_headword")
        article_text = _require_str(art.get("article_text") or "", "sum20_article_text")
        definition_text = _require_str(art.get("definition_text") or "", "sum20_definition_text")
        official_url = _require_str(art.get("official_url") or "", "sum20_official_url")
        fetched_at = _require_str(art.get("fetched_at") or "", "sum20_fetched_at")
        content_sha = _require_str(art.get("content_sha256") or "", "sum20_content_sha256")
        if content_sha and not is_sha256_hex(content_sha):
            raise uv.LookupInputError("malformed_sum20_content_sha256")

        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        art_prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition=str(art.get("parser_version") or "sum20-official"),
            raw_locator=unit.l0_locator,
            raw_sha256=content_sha or records.row_fingerprint(art),
            source_native_id=str(wordid),
            parser_version=parser_version,
        )
        prov_rows: list[tuple[Any, ...]] = [art_prov]
        article_tuple = (
            art_id,
            unit_id,
            art_prov[0],
            wordid,
            normalize_sum20_lookup(lookup_key),
            uv.nfc(headword),
            uv.nfc(stressed),
            _require_str(art.get("pos") or "", "sum20_pos"),
            _require_str(art.get("grammar") or "", "sum20_grammar"),
            article_text,
            definition_text,
            official_url,
            fetched_at,
            content_sha,
            _require_str(art.get("parser_version") or "", "sum20_parser_version"),
            _require_str(art.get("quarantine_reason") or "", "sum20_quarantine_reason"),
        )

        sense_tuples: list[tuple[Any, ...]] = []
        for sense in bundle["senses"]:
            sense_id = _require_pos_int(sense.get("id"), "sum20_sense_id")
            sense_order = _require_pos_int(sense.get("sense_order"), "sum20_sense_order")
            definition = _require_str(sense.get("definition"), "sum20_sense_definition")
            raw_labels = sense.get("register_labels", "[]")
            try:
                labels = json.loads(raw_labels) if isinstance(raw_labels, str) else raw_labels
            except ValueError:
                raise uv.LookupInputError("malformed_sum20_register_labels") from None
            if not isinstance(labels, list):
                raise uv.LookupInputError("malformed_sum20_register_labels")
            sense_prov = uv.provenance_row(
                unit_id=unit_id,
                source_id=self.source_id,
                edition=str(art.get("parser_version") or "sum20-official"),
                raw_locator=f"sources:sum20_senses:id={sense_id}",
                raw_sha256=records.row_fingerprint(sense),
                source_native_id=f"sense:{sense_id}",
                parser_version=parser_version,
            )
            prov_rows.append(sense_prov)
            sense_tuples.append((
                sense_id,
                unit_id,
                sense_prov[0],
                art_id,
                sense_order,
                definition,
                canonical_json(labels),
            ))

        cite_tuples: list[tuple[Any, ...]] = []
        for cite in bundle["citations"]:
            cite_id = _require_pos_int(cite.get("id"), "sum20_citation_id")
            sense_ref = _require_pos_int(cite.get("sense_ref"), "sum20_citation_sense_ref")
            cite_order = _require_pos_int(cite.get("order"), "sum20_citation_order")
            cite_text = _require_str(cite.get("citation_text"), "sum20_citation_text")
            raw_bib = cite.get("parsed_bib_fields", "{}")
            try:
                bib = json.loads(raw_bib) if isinstance(raw_bib, str) else raw_bib
            except ValueError:
                raise uv.LookupInputError("malformed_sum20_bib_fields") from None
            if not isinstance(bib, dict):
                raise uv.LookupInputError("malformed_sum20_bib_fields")
            cite_prov = uv.provenance_row(
                unit_id=unit_id,
                source_id=self.source_id,
                edition=str(art.get("parser_version") or "sum20-official"),
                raw_locator=f"sources:sum20_citations:id={cite_id}",
                raw_sha256=records.row_fingerprint(cite),
                source_native_id=f"citation:{cite_id}",
                parser_version=parser_version,
            )
            prov_rows.append(cite_prov)
            cite_tuples.append((
                cite_id,
                unit_id,
                cite_prov[0],
                art_id,
                sense_ref,
                cite_order,
                cite_text,
                canonical_json(bib),
            ))

        return uv.LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=tuple(prov_rows),
            table_rows={
                "lookup_sum20_articles": (article_tuple,),
                "lookup_sum20_senses": tuple(sense_tuples),
                "lookup_sum20_citations": tuple(cite_tuples),
            },
        )


class Sum20MirrorLookupAdapter:
    """Materialize SUM-20 mirror articles with official relation classification and partitions."""

    source_id = "sum20_mirror"
    parser_id = "sum20_mirror"
    stores = ("sources",)
    tables = ("lookup_sum20_mirror_articles", "lookup_sum20_mirror_partitions")

    def _iter_bundles(self, l0: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        conn = l0["sources"]
        if not uv.table_exists(conn, "sum20_mirror_articles"):
            return
        has_official = uv.table_exists(conn, "sum20_articles")
        for row in uv.iter_dict_rows(conn, "SELECT * FROM sum20_mirror_articles ORDER BY id"):
            key = normalize_sum20_lookup(str(row.get("headword") or row.get("normalized_lookup_key") or ""))
            official = (
                uv.dict_rows(
                    conn,
                    "SELECT id, headword, article_text, normalized_lookup_key, quarantine_reason "
                    "FROM sum20_articles WHERE normalized_lookup_key = ? ORDER BY wordid, id",
                    (key,),
                )
                if has_official
                else []
            )
            yield {"mirror": row, "official": official}

    def _l0_rows(self, bundle: Mapping[str, Any]) -> tuple[records.L0Row, ...]:
        row = bundle["mirror"]
        row_id = _require_pos_int(row.get("id"), "sum20_mirror_id")
        rows = [records.L0Row(f"sources:sum20_mirror_articles:id={row_id}", records.row_fingerprint(row))]
        for off in bundle["official"]:
            rows.append(
                records.L0Row(f"sources:sum20_articles:id={off['id']}", records.row_fingerprint(off))
            )
        return tuple(rows)

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for bundle in self._iter_bundles(l0):
                row_id = _require_pos_int(bundle["mirror"].get("id"), "sum20_mirror_id")
                fp = sha256_canonical(sorted([r.locator, r.fingerprint] for r in self._l0_rows(bundle)))
                yield f"sources:sum20_mirror_articles:id={row_id}", fp

        return uv.streaming_selection_snapshot(
            "SELECT * FROM sum20_mirror_articles ORDER BY id (+ official sum20_articles)",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for bundle in self._iter_bundles(l0):
            row_id = _require_pos_int(bundle["mirror"].get("id"), "sum20_mirror_id")
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=f"sources:sum20_mirror_articles:id={row_id}",
                unit_kind="page",
                l0_rows=self._l0_rows(bundle),
                payload=bundle,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        bundle = unit.payload
        row = bundle["mirror"]
        row_id = _require_pos_int(row.get("id"), "sum20_mirror_id")
        mirror_url = _require_nonempty_str(row.get("mirror_url"), "sum20_mirror_url")
        source_url = _require_str(row.get("source_url") or mirror_url, "sum20_mirror_source_url")
        headword = _require_nonempty_str(row.get("headword"), "sum20_mirror_headword")
        lemma = _require_str(row.get("lemma") or headword, "sum20_mirror_lemma")
        headword_key = normalize_sum20_lookup(headword)
        if not headword_key:
            raise uv.LookupInputError("invalid_sum20_mirror_headword_key")
        article_text = _require_str(row.get("article_text"), "sum20_mirror_article_text")
        senses_json = _require_str(row.get("senses_json") or "{}", "sum20_mirror_senses_json")
        try:
            json.loads(senses_json)
        except ValueError:
            raise uv.LookupInputError("malformed_sum20_mirror_senses_json") from None
        content_sha = _require_str(row.get("content_sha256") or "", "sum20_mirror_content_sha256")
        if content_sha and not is_sha256_hex(content_sha):
            raise uv.LookupInputError("malformed_sum20_mirror_content_sha256")
        if content_sha and sha256_text(article_text) != content_sha:
            raise uv.LookupInputError("sum20_mirror_body_digest_mismatch")
        import_id = _require_pos_int(row.get("import_id"), "sum20_mirror_import_id")

        official_tuples = [
            (
                str(o.get("headword") or ""),
                str(o.get("article_text") or ""),
                str(o.get("normalized_lookup_key") or ""),
                not bool((o.get("quarantine_reason") or "").strip()),
            )
            for o in bundle["official"]
        ]
        relation = classify_sum20_mirror(headword, article_text, official_tuples)
        served = 0 if relation == AGREES else 1

        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        raw_sha = sha256_text(article_text)
        art_prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition="sum20-mirror-rule-v1",
            raw_locator=unit.l0_locator,
            raw_sha256=raw_sha,
            source_native_id=str(row_id),
            parser_version=parser_version,
        )
        prov_rows: list[tuple[Any, ...]] = [art_prov]
        article_tuple = (
            row_id,
            unit_id,
            art_prov[0],
            mirror_url,
            source_url,
            _require_str(row.get("mirror") or "", "sum20_mirror_name"),
            uv.nfc(lemma),
            uv.nfc(headword),
            headword_key,
            _require_str(row.get("title") or "", "sum20_mirror_title"),
            article_text,
            senses_json,
            _require_str(row.get("fetched_at") or "", "sum20_mirror_fetched_at"),
            content_sha or raw_sha,
            import_id,
            relation,
            served,
        )

        partition_tuples: list[tuple[Any, ...]] = []
        for rule_mode, a1_rules in (("standard", False), ("a1", True)):
            parts = parse_mirror_partitions(article_text, headword, headword_key, a1_rules=a1_rules)
            if not parts:
                part_id = uv.source_row_id("sum20_mirror_partition", str(row_id), rule_mode, "1")
                part_prov = uv.provenance_row(
                    unit_id=unit_id,
                    source_id=self.source_id,
                    edition="sum20-mirror-rule-v1",
                    raw_locator=f"{unit.l0_locator}[article_text:0:0]",
                    raw_sha256=raw_sha,
                    source_native_id=f"{row_id}:{rule_mode}:1",
                    parser_version=parser_version,
                )
                prov_rows.append(part_prov)
                partition_tuples.append((
                    part_id,
                    row_id,
                    unit_id,
                    part_prov[0],
                    headword_key,
                    rule_mode,
                    1,
                    "unresolved",
                    "",
                    None,
                    None,
                    None,
                    0,
                    0,
                    "source_partition_unresolved",
                ))
                continue
            for ordinal, part in enumerate(parts, 1):
                span_start, span_end = int(part["span"][0]), int(part["span"][1])
                body_text = str(part["text"])
                part_id = uv.source_row_id("sum20_mirror_partition", str(row_id), rule_mode, str(ordinal))
                part_prov = uv.provenance_row(
                    unit_id=unit_id,
                    source_id=self.source_id,
                    edition="sum20-mirror-rule-v1",
                    raw_locator=f"{unit.l0_locator}[article_text:{span_start}:{span_end}]",
                    raw_sha256=sha256_text(body_text),
                    source_native_id=f"{row_id}:{rule_mode}:{ordinal}",
                    parser_version=parser_version,
                )
                prov_rows.append(part_prov)
                partition_tuples.append((
                    part_id,
                    row_id,
                    unit_id,
                    part_prov[0],
                    headword_key,
                    rule_mode,
                    ordinal,
                    str(part["partition"]),
                    str(part["head"]),
                    part.get("pos"),
                    part.get("aspect"),
                    body_text,
                    span_start,
                    span_end,
                    None,
                ))

        return uv.LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=tuple(prov_rows),
            table_rows={
                "lookup_sum20_mirror_articles": (article_tuple,),
                "lookup_sum20_mirror_partitions": tuple(partition_tuples),
            },
        )


class EsumLookupAdapter:
    """Materialize ESUM etymology rows indexed by headword key."""

    source_id = "esum"
    parser_id = "esum"
    stores = ("sources",)
    tables = ("lookup_esum",)

    def _iter_rows(self, l0: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        conn = l0["sources"]
        if uv.table_exists(conn, "esum_etymology_meta"):
            yield from uv.iter_dict_rows(
                conn,
                "SELECT id, lemma, vol, page, entry_hash, etymology_text, cognates, source "
                "FROM esum_etymology_meta ORDER BY id",
            )
            return
        if uv.table_exists(conn, "esum_etymology"):
            yield from uv.iter_dict_rows(
                conn,
                "SELECT rowid AS id, lemma, vol, page, '' AS entry_hash, etymology_text, cognates, 'ЕСУМ' AS source "
                "FROM esum_etymology ORDER BY rowid",
            )

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for row in self._iter_rows(l0):
                row_id = _require_pos_int(row.get("id"), "esum_id")
                yield f"sources:esum_etymology_meta:id={row_id}", records.row_fingerprint(row)

        return uv.streaming_selection_snapshot(
            "SELECT * FROM esum_etymology_meta ORDER BY id",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for row in self._iter_rows(l0):
            row_id = _require_pos_int(row.get("id"), "esum_id")
            locator = f"sources:esum_etymology_meta:id={row_id}"
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=locator,
                unit_kind="chunk",
                l0_rows=(records.L0Row(locator, records.row_fingerprint(row)),),
                payload=row,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        row = unit.payload
        row_id = _require_pos_int(row.get("id"), "esum_id")
        lemma = _require_nonempty_str(row.get("lemma"), "esum_lemma")
        vol = _require_int(row.get("vol"), "esum_vol")
        page = _require_int(row.get("page"), "esum_page")
        etymology_text = _require_str(row.get("etymology_text"), "esum_etymology_text")
        raw_cognates = row.get("cognates") or "[]"
        try:
            cognates = json.loads(raw_cognates) if isinstance(raw_cognates, str) else raw_cognates
        except ValueError:
            raise uv.LookupInputError("malformed_esum_cognates") from None
        if not isinstance(cognates, list):
            raise uv.LookupInputError("malformed_esum_cognates")

        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition="esum-vol1-7",
            raw_locator=unit.l0_locator,
            raw_sha256=records.row_fingerprint(row),
            source_native_id=str(row_id),
            parser_version=parser_version,
        )
        esum_tuple = (
            row_id,
            unit_id,
            prov[0],
            uv.fold_key(lemma),
            uv.nfc(lemma),
            vol,
            page,
            str(row.get("entry_hash") or ""),
            etymology_text,
            canonical_json(cognates),
            _require_str(row.get("source") or "ЕСУМ", "esum_source"),
        )
        return uv.LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=(prov,),
            table_rows={"lookup_esum": (esum_tuple,)},
        )


class GrinchenkoLookupAdapter:
    """Materialize Hrinchenko 1907 strictly as pre-Soviet historical witness."""

    source_id = "grinchenko"
    parser_id = "grinchenko"
    stores = ("sources",)
    tables = ("lookup_grinchenko",)

    def _iter_rows(self, l0: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        conn = l0["sources"]
        if not uv.table_exists(conn, "grinchenko"):
            return
        yield from uv.iter_dict_rows(conn, "SELECT id, word, definition, source FROM grinchenko ORDER BY id")

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for row in self._iter_rows(l0):
                row_id = _require_pos_int(row.get("id"), "grinchenko_id")
                yield f"sources:grinchenko:id={row_id}", records.row_fingerprint(row)

        return uv.streaming_selection_snapshot(
            "SELECT id, word, definition, source FROM grinchenko ORDER BY id",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for row in self._iter_rows(l0):
            row_id = _require_pos_int(row.get("id"), "grinchenko_id")
            locator = f"sources:grinchenko:id={row_id}"
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=locator,
                unit_kind="chunk",
                l0_rows=(records.L0Row(locator, records.row_fingerprint(row)),),
                payload=row,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        row = unit.payload
        row_id = _require_pos_int(row.get("id"), "grinchenko_id")
        word = _require_nonempty_str(row.get("word"), "grinchenko_word")
        definition = _require_str(row.get("definition") or "", "grinchenko_definition")
        source_label = _require_str(row.get("source") or "Словарь української мови Б. Грінченка (1907–1909)",
                                    "grinchenko_source")
        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition="grinchenko-1907-1909",
            raw_locator=unit.l0_locator,
            raw_sha256=records.row_fingerprint(row),
            source_native_id=str(row_id),
            parser_version=parser_version,
        )
        row_tuple = (
            row_id,
            unit_id,
            prov[0],
            uv.fold_key(word),
            uv.nfc(word),
            definition,
            source_label,
            "pre_soviet_witness",
        )
        return uv.LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=(prov,),
            table_rows={"lookup_grinchenko": (row_tuple,)},
        )


class AtlasLookupAdapter:
    """Materialize Atlas articles, payloads, aliases, enrichment, relations, and provenance."""

    source_id = "atlas"
    parser_id = "atlas"
    stores = ("atlas",)
    tables = (
        "lookup_atlas_articles",
        "lookup_atlas_aliases",
        "lookup_atlas_enrichment",
        "lookup_atlas_relations",
        "lookup_atlas_provenance",
    )

    def _iter_bundles(self, l0: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        conn = l0.get("atlas")
        if conn is None or not uv.table_exists(conn, "articles"):
            return
        has_payloads = uv.table_exists(conn, "article_payloads")
        has_aliases = uv.table_exists(conn, "aliases")
        has_enrichment = uv.table_exists(conn, "enrichment")
        has_relations = uv.table_exists(conn, "related_entries")
        has_provenance = uv.table_exists(conn, "article_provenance")
        for art in uv.iter_dict_rows(conn, "SELECT * FROM articles ORDER BY slug"):
            slug = _require_nonempty_str(art.get("slug"), "atlas_slug")
            payload_rows = (
                uv.dict_rows(conn, "SELECT * FROM article_payloads WHERE slug = ?", (slug,))
                if has_payloads
                else []
            )
            aliases = (
                uv.dict_rows(
                    conn,
                    "SELECT * FROM aliases WHERE target_slug = ? ORDER BY kind, alias",
                    (slug,),
                )
                if has_aliases
                else []
            )
            enrichment = (
                uv.dict_rows(
                    conn,
                    "SELECT * FROM enrichment WHERE slug = ? ORDER BY section",
                    (slug,),
                )
                if has_enrichment
                else []
            )
            relations = (
                uv.dict_rows(
                    conn,
                    "SELECT * FROM related_entries WHERE slug = ? ORDER BY related_slug, relation, provenance",
                    (slug,),
                )
                if has_relations
                else []
            )
            prov_rows = (
                uv.dict_rows(
                    conn,
                    "SELECT rowid AS _rowid, * FROM article_provenance WHERE slug = ? ORDER BY rowid",
                    (slug,),
                )
                if has_provenance
                else []
            )
            yield {
                "article": art,
                "payload": payload_rows[0] if payload_rows else None,
                "aliases": aliases,
                "enrichment": enrichment,
                "relations": relations,
                "provenance": prov_rows,
            }

    def _l0_rows(self, bundle: Mapping[str, Any]) -> tuple[records.L0Row, ...]:
        art = bundle["article"]
        slug = _require_nonempty_str(art.get("slug"), "atlas_slug")
        rows = [records.L0Row(f"atlas:articles:slug={slug}", records.row_fingerprint(art))]
        if bundle["payload"] is not None:
            rows.append(
                records.L0Row(f"atlas:article_payloads:slug={slug}", records.row_fingerprint(bundle["payload"]))
            )
        for alias in bundle["aliases"]:
            rows.append(
                records.L0Row(
                    f"atlas:aliases:{slug}:{alias['kind']}:{alias['alias']}",
                    records.row_fingerprint(alias),
                )
            )
        for enr in bundle["enrichment"]:
            rows.append(
                records.L0Row(f"atlas:enrichment:{slug}:{enr['section']}", records.row_fingerprint(enr))
            )
        for rel in bundle["relations"]:
            rows.append(
                records.L0Row(
                    f"atlas:related_entries:{slug}:{rel['related_slug']}:{rel['relation']}:{rel['provenance']}",
                    records.row_fingerprint(rel),
                )
            )
        for idx, prov in enumerate(bundle["provenance"], 1):
            rows.append(
                records.L0Row(f"atlas:article_provenance:{slug}:{idx}", records.row_fingerprint(prov))
            )
        return tuple(rows)

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for bundle in self._iter_bundles(l0):
                slug = _require_nonempty_str(bundle["article"].get("slug"), "atlas_slug")
                fp = sha256_canonical(sorted([r.locator, r.fingerprint] for r in self._l0_rows(bundle)))
                yield f"atlas:articles:slug={slug}", fp

        return uv.streaming_selection_snapshot(
            "SELECT * FROM articles ORDER BY slug (+ payloads, aliases, enrichment, relations, provenance)",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for bundle in self._iter_bundles(l0):
            slug = _require_nonempty_str(bundle["article"].get("slug"), "atlas_slug")
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=f"atlas:articles:slug={slug}",
                unit_kind="page",
                l0_rows=self._l0_rows(bundle),
                payload=bundle,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        bundle = unit.payload
        art = bundle["article"]
        slug = _require_nonempty_str(art.get("slug"), "atlas_slug")
        lemma = _require_nonempty_str(art.get("lemma"), "atlas_lemma")
        display_head = _require_nonempty_str(art.get("display_head"), "atlas_display_head")
        entry_type = _require_nonempty_str(art.get("entry_type"), "atlas_entry_type")
        review_state = _require_nonempty_str(art.get("review_state"), "atlas_review_state")
        visibility = _require_nonempty_str(art.get("visibility"), "atlas_visibility")

        payload_row = bundle["payload"]
        route_order: int | None = None
        is_public_route: int | None = None
        payload_json: str | None = None
        if payload_row is not None:
            route_order = _require_int(payload_row.get("route_order"), "atlas_route_order")
            raw_pub = payload_row.get("is_public_route")
            if raw_pub not in (0, 1) or isinstance(raw_pub, bool):
                raise uv.LookupInputError("invalid_atlas_is_public_route")
            is_public_route = int(raw_pub)
            payload_json = _require_str(payload_row.get("payload_json"), "atlas_payload_json")
            try:
                decoded = json.loads(payload_json)
            except ValueError:
                raise uv.LookupInputError("malformed_atlas_payload") from None
            if not isinstance(decoded, dict) or not isinstance(decoded.get("sections", {}), dict):
                raise uv.LookupInputError("malformed_atlas_payload")

        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        art_prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition="atlas-entry-model-v1",
            raw_locator=unit.l0_locator,
            raw_sha256=records.row_fingerprint(art),
            source_native_id=slug,
            parser_version=parser_version,
        )
        prov_rows: list[tuple[Any, ...]] = [art_prov]
        article_tuple = (
            slug,
            unit_id,
            art_prov[0],
            uv.fold_key(lemma),
            uv.nfc(lemma),
            uv.nfc(display_head),
            entry_type,
            art.get("pos"),
            art.get("gloss"),
            review_state,
            visibility,
            art.get("cefr"),
            art.get("heritage_classification"),
            art.get("created_at"),
            art.get("updated_at"),
            route_order,
            is_public_route,
            payload_json,
        )

        alias_tuples: list[tuple[Any, ...]] = []
        for alias in bundle["aliases"]:
            alias_text = _require_nonempty_str(alias.get("alias"), "atlas_alias")
            kind = _require_nonempty_str(alias.get("kind"), "atlas_alias_kind")
            a_prov = uv.provenance_row(
                unit_id=unit_id,
                source_id=self.source_id,
                edition="atlas-entry-model-v1",
                raw_locator=f"atlas:aliases:{slug}:{kind}:{alias_text}",
                raw_sha256=records.row_fingerprint(alias),
                source_native_id=f"alias:{slug}:{kind}:{alias_text}",
                parser_version=parser_version,
            )
            prov_rows.append(a_prov)
            alias_tuples.append((
                slug,
                uv.nfc(alias_text),
                kind,
                uv.fold_key(alias_text),
                alias.get("source"),
                _require_nonempty_str(alias.get("visibility") or "public", "atlas_alias_visibility"),
                unit_id,
                a_prov[0],
            ))

        enrichment_tuples: list[tuple[Any, ...]] = []
        for enr in bundle["enrichment"]:
            section = _require_nonempty_str(enr.get("section"), "atlas_enrichment_section")
            enr_json = _require_str(enr.get("payload_json"), "atlas_enrichment_payload")
            try:
                json.loads(enr_json)
            except ValueError:
                raise uv.LookupInputError("malformed_atlas_enrichment_payload") from None
            e_prov = uv.provenance_row(
                unit_id=unit_id,
                source_id=self.source_id,
                edition="atlas-entry-model-v1",
                raw_locator=f"atlas:enrichment:{slug}:{section}",
                raw_sha256=records.row_fingerprint(enr),
                source_native_id=f"enrichment:{slug}:{section}",
                parser_version=parser_version,
            )
            prov_rows.append(e_prov)
            enrichment_tuples.append((
                slug,
                section,
                enr_json,
                enr.get("source"),
                enr.get("filled_at"),
                enr.get("phase"),
                unit_id,
                e_prov[0],
            ))

        relation_tuples: list[tuple[Any, ...]] = []
        for rel in bundle["relations"]:
            related_slug = _require_nonempty_str(rel.get("related_slug"), "atlas_related_slug")
            relation = _require_nonempty_str(rel.get("relation"), "atlas_relation")
            rel_prov_label = _require_nonempty_str(rel.get("provenance"), "atlas_relation_provenance")
            r_prov = uv.provenance_row(
                unit_id=unit_id,
                source_id=self.source_id,
                edition="atlas-entry-model-v1",
                raw_locator=f"atlas:related_entries:{slug}:{related_slug}:{relation}:{rel_prov_label}",
                raw_sha256=records.row_fingerprint(rel),
                source_native_id=f"relation:{slug}:{related_slug}:{relation}:{rel_prov_label}",
                parser_version=parser_version,
            )
            prov_rows.append(r_prov)
            relation_tuples.append((
                slug,
                related_slug,
                relation,
                rel_prov_label,
                rel.get("entry_type"),
                rel.get("component_role"),
                unit_id,
                r_prov[0],
            ))

        atlas_prov_tuples: list[tuple[Any, ...]] = []
        for ordinal, ap in enumerate(bundle["provenance"], 1):
            p_prov = uv.provenance_row(
                unit_id=unit_id,
                source_id=self.source_id,
                edition="atlas-entry-model-v1",
                raw_locator=f"atlas:article_provenance:{slug}:{ordinal}",
                raw_sha256=records.row_fingerprint(ap),
                source_native_id=f"artprov:{slug}:{ordinal}",
                parser_version=parser_version,
            )
            prov_rows.append(p_prov)
            atlas_prov_tuples.append((
                slug,
                ordinal,
                ap.get("source_family"),
                ap.get("source_locator"),
                ap.get("extraction_mode"),
                unit_id,
                p_prov[0],
            ))

        return uv.LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=tuple(prov_rows),
            table_rows={
                "lookup_atlas_articles": (article_tuple,),
                "lookup_atlas_aliases": tuple(alias_tuples),
                "lookup_atlas_enrichment": tuple(enrichment_tuples),
                "lookup_atlas_relations": tuple(relation_tuples),
                "lookup_atlas_provenance": tuple(atlas_prov_tuples),
            },
        )


class WiktionaryLookupAdapter:
    """Materialize Wiktionary secondary witness rows."""

    source_id = "wiktionary"
    parser_id = "wiktionary"
    stores = ("sources",)
    tables = ("lookup_wiktionary",)

    def _iter_rows(self, l0: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        conn = l0["sources"]
        if not uv.table_exists(conn, "wiktionary"):
            return
        yield from uv.iter_dict_rows(
            conn,
            "SELECT id, word, definitions, synonyms, antonyms, text, source FROM wiktionary ORDER BY id",
        )

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for row in self._iter_rows(l0):
                row_id = _require_pos_int(row.get("id"), "wiktionary_id")
                yield f"sources:wiktionary:id={row_id}", records.row_fingerprint(row)

        return uv.streaming_selection_snapshot(
            "SELECT id, word, definitions, synonyms, antonyms, text, source FROM wiktionary ORDER BY id",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for row in self._iter_rows(l0):
            row_id = _require_pos_int(row.get("id"), "wiktionary_id")
            locator = f"sources:wiktionary:id={row_id}"
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=locator,
                unit_kind="chunk",
                l0_rows=(records.L0Row(locator, records.row_fingerprint(row)),),
                payload=row,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        row = unit.payload
        row_id = _require_pos_int(row.get("id"), "wiktionary_id")
        word = _require_nonempty_str(row.get("word"), "wiktionary_word")
        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition="uk-wiktionary",
            raw_locator=unit.l0_locator,
            raw_sha256=records.row_fingerprint(row),
            source_native_id=str(row_id),
            parser_version=parser_version,
        )
        row_tuple = (
            row_id,
            unit_id,
            prov[0],
            uv.fold_key(word),
            uv.nfc(word),
            _require_str(row.get("definitions") or "", "wiktionary_definitions"),
            _require_str(row.get("synonyms") or "", "wiktionary_synonyms"),
            _require_str(row.get("antonyms") or "", "wiktionary_antonyms"),
            _require_str(row.get("text") or "", "wiktionary_text"),
            _require_str(row.get("source") or "", "wiktionary_source"),
        )
        return uv.LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=(prov,),
            table_rows={"lookup_wiktionary": (row_tuple,)},
        )


class DmklingerLookupAdapter:
    """Materialize DMKlinger UK-EN translation witness rows."""

    source_id = "dmklinger"
    parser_id = "dmklinger"
    stores = ("sources",)
    tables = ("lookup_dmklinger",)

    def _iter_rows(self, l0: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        conn = l0["sources"]
        if not uv.table_exists(conn, "dmklinger_uk_en"):
            return
        yield from uv.iter_dict_rows(
            conn,
            "SELECT id, word, pos, translations, text, source FROM dmklinger_uk_en ORDER BY id",
        )

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for row in self._iter_rows(l0):
                row_id = _require_pos_int(row.get("id"), "dmklinger_id")
                yield f"sources:dmklinger_uk_en:id={row_id}", records.row_fingerprint(row)

        return uv.streaming_selection_snapshot(
            "SELECT id, word, pos, translations, text, source FROM dmklinger_uk_en ORDER BY id",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for row in self._iter_rows(l0):
            row_id = _require_pos_int(row.get("id"), "dmklinger_id")
            locator = f"sources:dmklinger_uk_en:id={row_id}"
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=locator,
                unit_kind="chunk",
                l0_rows=(records.L0Row(locator, records.row_fingerprint(row)),),
                payload=row,
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        row = unit.payload
        row_id = _require_pos_int(row.get("id"), "dmklinger_id")
        word = _require_nonempty_str(row.get("word"), "dmklinger_word")
        raw_trans = _require_str(row.get("translations") or "", "dmklinger_translations")
        if raw_trans:
            try:
                parsed = json.loads(raw_trans)
            except ValueError:
                raise uv.LookupInputError("malformed_dmklinger_translations") from None
            if not isinstance(parsed, list) or any(not isinstance(item, str) for item in parsed):
                raise uv.LookupInputError("malformed_dmklinger_translations")
            translations_json = canonical_json(parsed)
        else:
            translations_json = "[]"

        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition="dmklinger-uk-en",
            raw_locator=unit.l0_locator,
            raw_sha256=records.row_fingerprint(row),
            source_native_id=str(row_id),
            parser_version=parser_version,
        )
        row_tuple = (
            row_id,
            unit_id,
            prov[0],
            uv.fold_key(word),
            uv.nfc(word),
            _require_str(row.get("pos") or "", "dmklinger_pos"),
            translations_json,
            _require_str(row.get("text") or "", "dmklinger_text"),
            _require_str(row.get("source") or "", "dmklinger_source"),
        )
        return uv.LookupUnitResult(
            unit=unit,
            disposition="imported",
            quarantined=False,
            provenance_rows=(prov,),
            table_rows={"lookup_dmklinger": (row_tuple,)},
        )


class SlovnykLookupAdapter:
    """Materialize non-VTS, non-SUM-11 Slovnyk secondary witness collections."""

    source_id = "slovnyk"
    parser_id = "slovnyk"
    stores = ("sources",)
    tables = ("lookup_slovnyk",)

    def _iter_rows(self, l0: Mapping[str, Any]) -> Iterator[tuple[dict[str, Any], str | None, str | None]]:
        conn = l0["sources"]
        if not uv.table_exists(conn, "slovnyk_me_entries"):
            return
        cache_root = l0.get("slovnyk_cache_root")
        excluded = ("vts", *schema.EXCLUDED_SLOVNYK_SLUGS)
        placeholders = ",".join("?" for _ in excluded)
        for row in uv.iter_dict_rows(
            conn,
            "SELECT id, word, normalized_word, dictionary_slug, dictionary_label, source_url, "
            "text, content_sha256, cache_path, use_role, is_modern, is_dialect, is_russianism "
            f"FROM slovnyk_me_entries WHERE lower(dictionary_slug) NOT IN ({placeholders}) ORDER BY id",
            excluded,
        ):
            full_text, auth_reason = _authenticate_slovnyk_text(row, cache_root)
            yield row, full_text, auth_reason

    def _l0_rows(self, row: Mapping[str, Any], full_text: str | None, auth_reason: str | None) -> tuple[records.L0Row, ...]:
        row_id = _require_pos_int(row.get("id"), "slovnyk_id")
        rows = [records.L0Row(f"sources:slovnyk_me_entries:id={row_id}", records.row_fingerprint(row))]
        auth_payload = {"text_sha256": sha256_text(full_text) if full_text is not None else None, "reason": auth_reason}
        rows.append(records.L0Row(f"slovnyk_auth:id={row_id}", sha256_canonical(auth_payload)))
        return tuple(rows)

    def snapshot(self, l0: Mapping[str, Any]) -> records.SelectionSnapshot:
        def _pairs() -> Iterator[tuple[str, str]]:
            for row, full_text, reason in self._iter_rows(l0):
                row_id = _require_pos_int(row.get("id"), "slovnyk_id")
                fp = sha256_canonical(sorted([r.locator, r.fingerprint] for r in self._l0_rows(row, full_text, reason)))
                yield f"sources:slovnyk_me_entries:id={row_id}", fp

        return uv.streaming_selection_snapshot(
            "SELECT * FROM slovnyk_me_entries WHERE lower(dictionary_slug) NOT IN ('vts','sum','sum11','sum_11','sum-11') ORDER BY id",
            _pairs(),
        )

    def iter_units(self, l0: Mapping[str, Any]) -> Iterable[records.UnitInput]:
        for row, full_text, auth_reason in self._iter_rows(l0):
            row_id = _require_pos_int(row.get("id"), "slovnyk_id")
            yield records.UnitInput(
                source_id=self.source_id,
                l0_locator=f"sources:slovnyk_me_entries:id={row_id}",
                unit_kind="page",
                l0_rows=self._l0_rows(row, full_text, auth_reason),
                payload={"row": row, "full_text": full_text, "auth_reason": auth_reason},
            )

    def parse_unit(self, unit: records.UnitInput, *, parser_version: str) -> uv.LookupUnitResult:
        payload = unit.payload
        row = payload["row"]
        full_text: str | None = payload["full_text"]
        auth_reason: str | None = payload["auth_reason"]

        row_id = _require_pos_int(row.get("id"), "slovnyk_id")
        slug = _require_nonempty_str(row.get("dictionary_slug"), "slovnyk_dictionary_slug")
        if slug.lower() in _EXCLUDED_SLOVNYK_SET or slug.lower() == "vts":
            raise uv.LookupInputError("excluded_slovnyk_dictionary_slug")
        word = _require_nonempty_str(row.get("word"), "slovnyk_word")
        normalized_word = str(row.get("normalized_word") or "").strip() or word
        headword_key = _dict_key(normalized_word)
        raw_sha = sha256_text(full_text) if full_text is not None else records.row_fingerprint(row)
        has_footer = bool(full_text is not None and SOURCE_TAIL.search(full_text))
        refusal_code = auth_reason
        if refusal_code is None and not has_footer:
            refusal_code = "missing_source_footer"
        quarantined = refusal_code is not None

        unit_id = uv.source_row_id("unit", unit.source_id, unit.l0_locator)
        prov = uv.provenance_row(
            unit_id=unit_id,
            source_id=self.source_id,
            edition=f"slovnyk-me:{slug}",
            raw_locator=unit.l0_locator,
            raw_sha256=raw_sha,
            source_native_id=str(row_id),
            parser_version=parser_version,
        )
        row_tuple = (
            row_id,
            unit_id,
            prov[0],
            slug,
            headword_key,
            uv.nfc(word),
            _require_str(row.get("dictionary_label") or "", "slovnyk_dictionary_label"),
            _require_str(row.get("source_url") or "", "slovnyk_source_url"),
            None if quarantined else full_text,
            str(row.get("content_sha256") or raw_sha),
            _require_str(row.get("use_role") or "reference", "slovnyk_use_role"),
            int(bool(row.get("is_modern"))),
            int(bool(row.get("is_dialect"))),
            int(bool(row.get("is_russianism"))),
            int(has_footer),
            int(quarantined),
            refusal_code,
        )
        return uv.LookupUnitResult(
            unit=unit,
            disposition="refused:truncated_source" if quarantined else "imported",
            quarantined=quarantined,
            provenance_rows=(prov,),
            table_rows={"lookup_slovnyk": (row_tuple,)},
        )


# ---------------------------------------------------------------------------
# Word-card read API (pinned to one published OpenGeneration)
# ---------------------------------------------------------------------------


def assert_normative_source_allowed(source_or_slug: str) -> None:
    """Refuse SUM-11 or Pravopys queries against the normative Phase-1 store."""
    lowered = source_or_slug.strip().lower()
    if lowered in _EXCLUDED_SOURCE_SET or lowered in _EXCLUDED_SLOVNYK_SET:
        raise ValueError(f"phase1_normative_source_excluded:{lowered}")


def lookup_vts_entries(conn: Any, word: str) -> list[dict[str, Any]]:
    return uv.dict_rows(
        conn,
        "SELECT e.*, p.edition AS prov_edition, p.raw_locator AS prov_raw_locator, "
        "p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
        "FROM lookup_vts_entries e JOIN lookup_provenance p USING (provenance_id) "
        "WHERE e.dictionary_slug = 'vts' AND e.headword_key = ? ORDER BY e.source_id",
        (_dict_key(word),),
    )


def lookup_vts_partitions(conn: Any, word: str, *, a1_rules: bool = False) -> list[dict[str, Any]]:
    """Return VTS homonym blocks in exact source order; quarantined rows never surface as meanings."""
    mode = "a1" if a1_rules else "standard"
    rows = uv.dict_rows(
        conn,
        "SELECT pt.*, e.word AS entry_word, e.dictionary_label, e.source_url, e.content_sha256, "
        "p.edition AS prov_edition, p.raw_locator AS prov_raw_locator, "
        "p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
        "FROM lookup_vts_partitions pt "
        "JOIN lookup_vts_entries e ON e.source_id = pt.source_id "
        "JOIN lookup_provenance p ON p.provenance_id = pt.provenance_id "
        "WHERE pt.dictionary_slug = 'vts' AND pt.headword_key = ? AND pt.rule_mode = ? "
        "AND e.quarantined = 0 "
        "ORDER BY pt.source_id, pt.partition_ordinal",
        (_dict_key(word), mode),
    )
    for row in rows:
        row["stress_variants"] = json.loads(row["stress_variants_json"])
        row["sense_numbers"] = json.loads(row["sense_numbers_json"])
    return rows


def lookup_vts_quarantine(conn: Any, word: str | None = None) -> list[dict[str, Any]]:
    if word is None:
        return uv.dict_rows(
            conn,
            "SELECT q.*, p.raw_locator AS prov_raw_locator, p.parser_version AS prov_parser_version "
            "FROM lookup_vts_quarantine q JOIN lookup_provenance p USING (provenance_id) "
            "ORDER BY q.source_id",
        )
    return uv.dict_rows(
        conn,
        "SELECT q.*, p.raw_locator AS prov_raw_locator, p.parser_version AS prov_parser_version "
        "FROM lookup_vts_quarantine q JOIN lookup_provenance p USING (provenance_id) "
        "WHERE q.dictionary_slug = 'vts' AND q.headword_key = ? ORDER BY q.source_id",
        (_dict_key(word),),
    )


def lookup_sum20_articles(conn: Any, word: str) -> list[dict[str, Any]]:
    """Return official SUM-20 articles with ordered senses and citations."""
    articles = uv.dict_rows(
        conn,
        "SELECT a.*, p.edition AS prov_edition, p.raw_locator AS prov_raw_locator, "
        "p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
        "FROM lookup_sum20_articles a JOIN lookup_provenance p USING (provenance_id) "
        "WHERE a.headword_key = ? ORDER BY a.source_id",
        (normalize_sum20_lookup(word),),
    )
    for art in articles:
        senses = uv.dict_rows(
            conn,
            "SELECT * FROM lookup_sum20_senses WHERE article_id = ? ORDER BY sense_order, source_id",
            (art["source_id"],),
        )
        for sense in senses:
            sense["register_labels"] = json.loads(sense["register_labels_json"])
        citations = uv.dict_rows(
            conn,
            "SELECT * FROM lookup_sum20_citations WHERE article_id = ? ORDER BY citation_order, source_id",
            (art["source_id"],),
        )
        for cite in citations:
            cite["parsed_bib_fields"] = json.loads(cite["parsed_bib_fields_json"])
        art["senses"] = senses
        art["citations"] = citations
    return articles


def lookup_sum20_mirror_articles(
    conn: Any,
    word: str,
    *,
    served_only: bool = True,
    a1_rules: bool = False,
) -> list[dict[str, Any]]:
    """Return SUM-20 mirror articles with parsed homonym partitions."""
    mode = "a1" if a1_rules else "standard"
    where_served = "AND m.is_served = 1 " if served_only else ""
    articles = uv.dict_rows(
        conn,
        "SELECT m.*, p.edition AS prov_edition, p.raw_locator AS prov_raw_locator, "
        "p.raw_sha256 AS prov_raw_sha256, p.parser_version AS prov_parser_version "
        "FROM lookup_sum20_mirror_articles m JOIN lookup_provenance p USING (provenance_id) "
        f"WHERE m.headword_key = ? {where_served}ORDER BY m.mirror_url, m.source_id",
        (normalize_sum20_lookup(word),),
    )
    for art in articles:
        art["partitions"] = uv.dict_rows(
            conn,
            "SELECT * FROM lookup_sum20_mirror_partitions "
            "WHERE article_id = ? AND rule_mode = ? ORDER BY partition_ordinal",
            (art["source_id"], mode),
        )
    return articles


def lookup_esum(conn: Any, word: str) -> list[dict[str, Any]]:
    rows = uv.dict_rows(
        conn,
        "SELECT e.*, p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, "
        "p.parser_version AS prov_parser_version "
        "FROM lookup_esum e JOIN lookup_provenance p USING (provenance_id) "
        "WHERE e.headword_key = ? ORDER BY e.source_id",
        (uv.fold_key(word),),
    )
    for row in rows:
        row["cognates"] = json.loads(row["cognates_json"])
    return rows


def lookup_grinchenko(conn: Any, word: str) -> list[dict[str, Any]]:
    """Return Hrinchenko 1907 rows strictly as ``pre_soviet_witness`` in source order."""
    return uv.dict_rows(
        conn,
        "SELECT g.*, p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, "
        "p.parser_version AS prov_parser_version "
        "FROM lookup_grinchenko g JOIN lookup_provenance p USING (provenance_id) "
        "WHERE g.headword_key = ? ORDER BY g.source_id",
        (uv.fold_key(word),),
    )


def lookup_atlas_articles(conn: Any, lemma: str, *, frozen_slugs: Iterable[str] = ()) -> list[dict[str, Any]]:
    """Return Atlas articles matching ``lemma`` or ``frozen_slugs``, with child tables."""
    key = uv.fold_key(lemma)
    by_lemma = uv.dict_rows(
        conn,
        "SELECT a.*, p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, "
        "p.parser_version AS prov_parser_version "
        "FROM lookup_atlas_articles a JOIN lookup_provenance p USING (provenance_id) "
        "WHERE a.lemma_key = ? ORDER BY a.slug",
        (key,),
    )
    by_slug = {row["slug"]: row for row in by_lemma}
    extra = sorted(set(frozen_slugs) - set(by_slug))
    if extra:
        placeholders = ",".join("?" for _ in extra)
        for row in uv.dict_rows(
            conn,
            "SELECT a.*, p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, "
            "p.parser_version AS prov_parser_version "
            "FROM lookup_atlas_articles a JOIN lookup_provenance p USING (provenance_id) "
            f"WHERE a.slug IN ({placeholders}) ORDER BY a.slug",
            tuple(extra),
        ):
            by_slug[row["slug"]] = row
    ordered = [by_slug[slug] for slug in sorted(by_slug)]
    for art in ordered:
        slug = art["slug"]
        art["aliases"] = uv.dict_rows(
            conn,
            "SELECT * FROM lookup_atlas_aliases WHERE target_slug = ? ORDER BY alias, kind",
            (slug,),
        )
        art["enrichment"] = uv.dict_rows(
            conn,
            "SELECT * FROM lookup_atlas_enrichment WHERE slug = ? ORDER BY section",
            (slug,),
        )
        art["relations"] = uv.dict_rows(
            conn,
            "SELECT * FROM lookup_atlas_relations WHERE slug = ? ORDER BY related_slug, relation, provenance_label",
            (slug,),
        )
        art["provenance"] = uv.dict_rows(
            conn,
            "SELECT * FROM lookup_atlas_provenance WHERE slug = ? ORDER BY ordinal",
            (slug,),
        )
    return ordered


def lookup_wiktionary(conn: Any, word: str) -> list[dict[str, Any]]:
    return uv.dict_rows(
        conn,
        "SELECT w.*, p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, "
        "p.parser_version AS prov_parser_version "
        "FROM lookup_wiktionary w JOIN lookup_provenance p USING (provenance_id) "
        "WHERE w.headword_key = ? ORDER BY w.source_id",
        (uv.fold_key(word),),
    )


def lookup_dmklinger(conn: Any, word: str) -> list[dict[str, Any]]:
    rows = uv.dict_rows(
        conn,
        "SELECT d.*, p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, "
        "p.parser_version AS prov_parser_version "
        "FROM lookup_dmklinger d JOIN lookup_provenance p USING (provenance_id) "
        "WHERE d.headword_key = ? ORDER BY d.source_id",
        (uv.fold_key(word),),
    )
    for row in rows:
        row["translations"] = json.loads(row["translations_json"])
    return rows


def lookup_slovnyk(
    conn: Any,
    word: str,
    *,
    dictionary_slug: str | None = None,
    include_quarantined: bool = False,
) -> list[dict[str, Any]]:
    if dictionary_slug is not None:
        assert_normative_source_allowed(dictionary_slug)
        if dictionary_slug.lower() == "vts":
            raise ValueError("use lookup_vts_partitions for vts")
    clauses = ["s.headword_key = ?"]
    params: list[Any] = [_dict_key(word)]
    if dictionary_slug is not None:
        clauses.append("s.dictionary_slug = ?")
        params.append(dictionary_slug)
    if not include_quarantined:
        clauses.append("s.quarantined = 0")
    return uv.dict_rows(
        conn,
        "SELECT s.*, p.raw_locator AS prov_raw_locator, p.raw_sha256 AS prov_raw_sha256, "
        "p.parser_version AS prov_parser_version "
        "FROM lookup_slovnyk s JOIN lookup_provenance p USING (provenance_id) "
        f"WHERE {' AND '.join(clauses)} ORDER BY s.dictionary_slug, s.source_id",
        tuple(params),
    )


class LookupReader:
    """Content-pinned read-only lookup handle over one published ``OpenGeneration``."""

    def __init__(self, opened: Any) -> None:
        self._opened = opened
        self.conn = opened.conn
        self.generation: str = str(opened.generation)
        self.logical_sha256: str = str(opened.meta["logical_sha256"])
        self.input_manifest_sha256: str = str(opened.meta["input_manifest_sha256"])

    def close(self) -> None:
        self._opened.close()

    def ulif_homonyms(self, lemma: str, *, checked_only: bool = True) -> list[dict[str, Any]]:
        return uv.lookup_ulif_homonyms(self.conn, lemma, checked_only=checked_only)

    def ulif_sections(self, entry_id: int, *, kind: str | None = None) -> list[dict[str, Any]]:
        return uv.lookup_ulif_sections(self.conn, entry_id, kind=kind)

    def ulif_auth(self, entry_id: int) -> dict[str, Any] | None:
        return uv.lookup_ulif_auth(self.conn, entry_id)

    def ulif_forms(self, entry_id: int) -> list[dict[str, Any]] | None:
        return uv.lookup_ulif_forms(self.conn, entry_id)

    def ulif_by_form(self, surface_form: str) -> list[dict[str, Any]]:
        return uv.lookup_ulif_by_form(self.conn, surface_form)

    def vesum_forms(self, lemma: str, *, include_hidden: bool = False) -> list[dict[str, Any]]:
        return uv.lookup_vesum_forms(self.conn, lemma, include_hidden=include_hidden)

    def vesum_by_form(self, word_form: str, *, exact: bool = True, include_hidden: bool = False) -> list[dict[str, Any]]:
        return uv.lookup_vesum_by_form(self.conn, word_form, exact=exact, include_hidden=include_hidden)

    def puls(self, word: str) -> list[dict[str, Any]]:
        return uv.lookup_puls(self.conn, word)

    def vts_entries(self, word: str) -> list[dict[str, Any]]:
        return lookup_vts_entries(self.conn, word)

    def vts_partitions(self, word: str, *, a1_rules: bool = False) -> list[dict[str, Any]]:
        return lookup_vts_partitions(self.conn, word, a1_rules=a1_rules)

    def vts_quarantine(self, word: str | None = None) -> list[dict[str, Any]]:
        return lookup_vts_quarantine(self.conn, word)

    def sum20_articles(self, word: str) -> list[dict[str, Any]]:
        return lookup_sum20_articles(self.conn, word)

    def sum20_mirror_articles(
        self,
        word: str,
        *,
        served_only: bool = True,
        a1_rules: bool = False,
    ) -> list[dict[str, Any]]:
        return lookup_sum20_mirror_articles(self.conn, word, served_only=served_only, a1_rules=a1_rules)

    def modern_meanings(self, word: str, *, a1_rules: bool = False) -> dict[str, list[dict[str, Any]]]:
        """Contemporary standard Ukrainian meanings only (SUM-20, mirror fallback, VTS); never SUM-11."""
        return {
            "sum20": self.sum20_articles(word),
            "sum20_slovnyk_mirror": self.sum20_mirror_articles(word, served_only=True, a1_rules=a1_rules),
            "vts_busel_slovnyk_me": self.vts_partitions(word, a1_rules=a1_rules),
        }

    def esum(self, word: str) -> list[dict[str, Any]]:
        return lookup_esum(self.conn, word)

    def grinchenko(self, word: str) -> list[dict[str, Any]]:
        return lookup_grinchenko(self.conn, word)

    def atlas_articles(self, lemma: str, *, frozen_slugs: Iterable[str] = ()) -> list[dict[str, Any]]:
        return lookup_atlas_articles(self.conn, lemma, frozen_slugs=frozen_slugs)

    def wiktionary(self, word: str) -> list[dict[str, Any]]:
        return lookup_wiktionary(self.conn, word)

    def dmklinger(self, word: str) -> list[dict[str, Any]]:
        return lookup_dmklinger(self.conn, word)

    def slovnyk(
        self,
        word: str,
        *,
        dictionary_slug: str | None = None,
        include_quarantined: bool = False,
    ) -> list[dict[str, Any]]:
        return lookup_slovnyk(
            self.conn,
            word,
            dictionary_slug=dictionary_slug,
            include_quarantined=include_quarantined,
        )
