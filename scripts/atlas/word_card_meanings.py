"""Local dictionary witnesses for already-resolved pilot lexemes.

Dictionary partitions never decide VESUM/ULIF identity. Complete article text is
retained verbatim on an allocated unsplit sense, without cross-source sense
alignment. Ambiguous or incomplete witnesses stay in the accounting report.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from lu_machinery.storage.topology import store_locality

from scripts.atlas import word_card_foundation as foundation
from scripts.atlas import word_card_sources as src
from scripts.wiki import sum20_mirror
from scripts.wiki.sum20_official import normalize_sum20_lookup

SOURCES = ("sum20", "sum20_slovnyk_mirror", "vts_busel_slovnyk_me")
VERSION = "pilot-meanings-v3"
SUPERSCRIPTS = "¹²³⁴⁵⁶⁷⁸⁹"
# A headword in capitals (stress marks allowed), an optional homonym number, then its grammar.
MIRROR_HEADER = re.compile(r"(?<!\S)([А-ЯІЇЄҐ'’ʼ`́-]{2,})([¹²³⁴⁵⁶⁷⁸⁹]?)(?=,)")
SOURCE_TAIL = re.compile(r"\s+Джерело:.*$", re.IGNORECASE | re.DOTALL)


def key(text: str) -> str:
    return src.unstressed(text).casefold()


def vts_stress(text: str) -> str:
    # The mirror uses both combining acute and a backtick BEFORE its vowel.
    return src.nfc(re.sub(r"`([аеєиіїоуюяАЕЄИІЇОУЮЯ])", r"\1́", text))


# Explicit pronoun headers whose inflection forms end with a period before
# sense 1 (e.g. "МІЙ, моя́, моє́. 1. Займ." / "мій моя, моє. 1》 Займ.") or
# include case/gender abbreviations before ", займ." / "; займ."
# (e.g. "ТОЙ, того́, ч., ...; займ.").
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
ULIF_EXTRA_POS = {"займенник": "pron", "частка": "part", "вигук": "intj", "числівник": "numr"}


def _strip_parentheticals(text: str, *, limit: int = HEADER_SCAN_LIMIT) -> str:
    """Single-pass removal of parenthetical notes within a bounded header window."""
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
    """Extract an explicit pronoun grammar header before sense 1, or None."""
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


def _ulif_pos(label: str) -> str | None:
    """Map a ULIF grammatical label to its dictionary POS class."""
    from scripts.atlas.allocate_pilot_identities import label_pos

    pos = label_pos(label)
    if isinstance(pos, str):
        return pos
    head_class = label.split(maxsplit=1)[0].rstrip(",") if label else ""
    return ULIF_EXTRA_POS.get(head_class)


def grammar_pos(text: str) -> str | None:
    """Only explicit dictionary grammar, never a guess from the definition."""
    text = _strip_parentheticals(text).casefold()
    for pattern, pos in (
        (r"\bзайм\.", "pron"), (r"\bприсл\.", "adv"),
        (r"\b(?:недок|док)\.", "verb"), (r"\bприкм\.", "adj"),
        (r"\bчисл\.", "numr"), (r"\bприйм\.", "prep"),
        (r"\bспол\.", "conj"), (r"\bчаст\.", "part"),
        (r"\bвиг\.", "intj"), (r"(?:^|[ ,])(?:ч|ж|с|мн)\.", "noun"),
        (r"(?:^|[ ,])-?а,\s*-?е\.", "adj"),
    ):
        if re.search(pattern, text):
            return pos
    return None


# A1 header forms. Each is the complete grammar prefix that ВТС prints before
# the definition: an indeclinable noun's label and gender; a verb's
# semicolon-delimited conjugation with explicit past and imperative labels
# and one final aspect; a noun's printed genitive (a full form or a
# hyphenated ending) and gender.
INDECLINABLE_HEADER = re.compile(r"\s*невідм\.,\s*(?:ч|ж|с|мн)\.")
VERB_HEADER = re.compile(
    r"[^.;》]+(?:;[^.;》]+)*;\s*мин\. ч\. [^.;》]+;\s*наказ\. сп\. [^.;》]+;\s*(?:недок|док)\.\s*")
GENITIVE_HEADER = re.compile(r"\s*(-?[а-яіїєґ'’`́]+),\s*(?:ч|ж|с)\.")
# A Roman homonym number inside an explicit reference to another headword.
CROSS_REFERENCE = re.compile(r"(?:(?<!\w)див\.|(?<!\w)[Тт]е саме, що)\s+([А-Яа-яІіЇїЄєҐґ'’`́-]+)\s+$")


def _cross_reference(text: str, marker: re.Match, spelling: str) -> bool:
    before = CROSS_REFERENCE.search(text, max(0, marker.start() - 80), marker.start())
    return bool(before and key(vts_stress(before[1])) != spelling
                and re.match(r"[IVX]+\s+\d+\)", text[marker.start():]))


def _partition(text: str, start: int, end: int, spelling: str, roman: bool, a1_rules: bool,
               genitive: bool = False) -> dict | None:
    while start < end and text[start].isspace():
        start += 1
    while start < end and text[end - 1].isspace():
        end -= 1
    body = text[start:end]
    header = re.sub(r"^[IVX]+\s+", "", body)
    tokens = header.split()
    head = re.match(r"[А-Яа-яІіЇїЄєҐґ'’`́-]+", tokens[0]) if tokens else None
    raw_head = head[0] if head else ""
    stressed = vts_stress(raw_head) if raw_head else ""
    raw_prefix_len = len(raw_head)
    # Some headers join the inflection suffix directly to the headword.
    while key(stressed) != spelling and "-" in stressed:
        stressed = stressed.rsplit("-", 1)[0]
        raw_prefix_len = raw_head.rfind("-", 0, raw_prefix_len)
    if a1_rules and raw_head and key(stressed) != spelling:
        # Some VTS pronoun entries glue the genitive directly to the stressed
        # headword without whitespace (e.g. "II вон`аїї ..., займ.").
        for cut in range(len(spelling), len(raw_head)):
            prefix = vts_stress(raw_head[:cut])
            if key(prefix) == spelling and src.ACUTE in prefix:
                candidate_tail = header[header.find(raw_head) + cut:]
                pron_check = _pronoun_header(candidate_tail, "1》")
                if pron_check is not None and grammar_pos(pron_check) == "pron":
                    stressed = prefix
                    raw_prefix_len = cut
                    break
    if key(stressed) != spelling:
        return None
    after_head = header[header.find(raw_head) + raw_prefix_len:] if raw_head else ""
    grammar = re.sub(r"^\s*1》\s*", "", after_head)
    segment = re.split(r"\d+》", grammar, maxsplit=1)[0]
    indeclinable = INDECLINABLE_HEADER.match(segment) if a1_rules else None
    match = GENITIVE_HEADER.match(segment) if a1_rules else None
    printed = key(vts_stress(match[1])) if match else None
    pronoun_hdr = _pronoun_header(after_head, "1》") if a1_rules else None
    implicit_head = False
    if genitive:
        # A retried implicit head needs a printed full genitive form (noun)
        # or an explicit pronoun grammar header (займ.).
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
        # Only the grammar prefix before the first full stop belongs to the
        # header. Strip parenthetical notes first so "(з прийм. ...)" or
        # "(розм. хоч)" does not truncate the header before its POS label.
        grammar = _strip_parentheticals(segment).partition(".")[0] + "."
    part: dict = {"text": body, "head": stressed, "pos": grammar_pos(grammar),
            "aspect": "imperf" if "недок." in grammar else "perf" if "док." in grammar else None,
            "partition": body.split()[0] if roman else "article", "span": [start, end]}
    if printed is not None:
        part["genitive"] = printed
    if implicit_head:
        part["implicit_head"] = True
    return part


def vts_partitions(text: str, spelling: str, *, a1_rules: bool = False) -> list[dict]:
    """Retain source-local Roman partitions only when their headers are explicit.

    A bare Roman marker or an implicit head cannot establish a lexeme. Such an
    article is held whole rather than distributing its meanings by ordinal.
    Offsets address the authenticated full cache text, before any normalization.

    ``a1_rules`` admits three explicit A1 header forms (see ``INDECLINABLE_HEADER``
    and ``VERB_HEADER``), ignores Roman numbers that every occurrence shows to be
    inside a cross-reference to another headword, and retries a marker-free
    article with its first literal head intact. A noun header's printed genitive
    is returned as ``genitive`` for the caller to check against the bound entry.
    The retry needs a full genitive form and is marked ``implicit_head``.
    """
    lookup = re.match(rf"\s*{re.escape(spelling)}\s+", text, re.IGNORECASE)
    start = lookup.end() if lookup else 0
    footer = SOURCE_TAIL.search(text)
    end = footer.start() if footer else len(text)
    markers = list(re.compile(r"(?<!\S)[IVX]+(?=\s)").finditer(text, start, end))
    if a1_rules and markers and all(_cross_reference(text, marker, spelling) for marker in markers):
        markers = []
    if not markers:
        spans = [(start, end)]
    else:
        # Inline references also contain Roman numerals. Without markup these
        # cannot safely be distinguished from implicit homonym headers.
        if text[start:markers[0].start()].strip():
            return []
        spans = [(m.start(), markers[i + 1].start() if i + 1 < len(markers) else end)
                 for i, m in enumerate(markers)]
        if any(not re.match(r"[IVX]+\s+\S+", text[a:b]) for a, b in spans):
            return []
    parsed = [_partition(text, a, b, spelling, bool(markers), a1_rules) for a, b in spans]
    out = [part for part in parsed if part is not None]
    if len(out) == len(parsed):
        return out
    if a1_rules and lookup and not markers:
        retry = _partition(text, 0, end, spelling, False, a1_rules, genitive=True)
        return [retry] if retry else []
    return []


def mirror_partitions(row: dict, spelling: str, *, a1_rules: bool = False) -> list[dict]:
    """Source-local homonym partitions of one served СУМ-20 mirror page; ``[]`` holds the page unresolved.

    The page repeats its headword before the article and appends a source
    footer; neither belongs to a witness. A header is the card's spelling in
    capitals followed by its grammar. One header gives one partition. Several
    headers split the page only when they are numbered ¹, ², … in order, so each
    witness stays within its own homonym. With ``a1_rules=True``, unnumbered
    headers that all carry distinct explicit stresses, sit at sentence
    boundaries, and each parse an explicit grammar POS also partition cleanly.
    """
    text = row["article_text"]
    lookup = re.match(rf"\s*{re.escape(row['headword'])}\s+", text, re.IGNORECASE)
    start = lookup.end() if lookup else 0
    footer = SOURCE_TAIL.search(text, start)
    end = footer.start() if footer else len(text)
    headers = [m for m in MIRROR_HEADER.finditer(text, start, end) if key(m[1].lower()) == spelling]
    if not headers or headers[0].start() != start:
        return []
    unnumbered_distinct = False
    if len(headers) > 1 and [m[2] for m in headers] != list(SUPERSCRIPTS[: len(headers)]):
        if not (
            a1_rules
            and all(not m[2] and src.ACUTE in m[1] for m in headers)
            and len({src.nfc(m[1].lower()) for m in headers}) == len(headers)
            and all(re.search(r"[.!?]\s+$", text[start:m.start()]) for m in headers[1:])
        ):
            return []
        unnumbered_distinct = True
    out = []
    for i, header in enumerate(headers):
        first = header.start()
        last = headers[i + 1].start() if i + 1 < len(headers) else end
        body = text[first:last].rstrip()
        tail = text[header.end():first + len(body)]
        grammar = _pronoun_header(tail, " 1. ") or (_strip_parentheticals(tail).partition(".")[0] + ".")
        out.append({"text": body, "head": src.nfc(header[1].lower()), "pos": grammar_pos(grammar),
                    "aspect": "imperf" if "недок." in grammar else "perf" if "док." in grammar else None,
                    "partition": header[1] + header[2] if len(headers) > 1 else "article",
                    "span": [first, first + len(body)], "reason": None})
    if unnumbered_distinct and any(part["pos"] is None for part in out):
        return []
    return out


def full_slovnyk(row: dict, root: Path | None) -> tuple[str | None, str | None]:
    """Authenticate the admitted full witness; never fetch or follow a reference."""
    text = row["text"]
    digest = row["content_sha256"]
    if hashlib.sha256(text.encode()).hexdigest() == digest:
        return text, None
    relative = Path(row["cache_path"])
    if root is None or relative.parts[:3] != ("data", "lexicon", "slovnyk_cache") or len(relative.parts) != 4:
        return None, "full_source_unavailable"
    path = root / relative
    if not path.resolve().is_relative_to((root / "data/lexicon/slovnyk_cache").resolve()) \
            or store_locality(path) != "local":
        return None, "full_source_unavailable"
    try:
        lookup = json.loads(path.read_text())["lookups"][row["dictionary_slug"]]
        text = lookup["text"]
        if (lookup["dictionary_slug"], lookup["source_url"], key(lookup["word"])) != (
                row["dictionary_slug"], row["source_url"], row["normalized_word"]):
            return None, "source_snapshot_mismatch"
        if hashlib.sha256(text.encode()).hexdigest() != digest:
            return None, "source_snapshot_mismatch"
    except (OSError, ValueError, KeyError, TypeError):
        return None, "full_source_unavailable"
    return text, None


def full_vts(row: dict, root: Path | None) -> tuple[str | None, str | None]:
    if row["dictionary_slug"] != "vts":
        return None, "source_snapshot_mismatch"
    return full_slovnyk(row, root)


def candidates(sources: src.PilotSources, spelling: str, *, a1_rules: bool = False) -> dict[str, list[dict]]:
    """Exact local lookups, including negative results in the consumed ledger.

    ``a1_rules`` selects the A1 ВТС header rules of ``vts_partitions``.
    """
    out = {source: [] for source in SOURCES}
    articles = [src.row_dict(r) for r in sources.sources.execute(
        "SELECT * FROM sum20_articles WHERE normalized_lookup_key=? ORDER BY id",
        (normalize_sum20_lookup(spelling),))]
    sources._use(f"meaning:sum20:{spelling}", articles)
    for row in articles:
        senses = [src.row_dict(r) for r in sources.sources.execute(
            "SELECT * FROM sum20_senses WHERE article_id=? ORDER BY sense_order,id", (row["id"],))]
        sources._use(f"meaning:sum20_senses:{row['id']}", senses)
        grammar = row["grammar"]
        out["sum20"].append({"row": row, "head": row["stressed_headword"].lower(),
            "pos": grammar_pos(grammar), "aspect": "imperf" if "недок." in grammar else
            "perf" if "док." in grammar else None, "text": row["article_text"],
            "partition": str(row["wordid"]), "reason": "source_quarantined" if row["quarantine_reason"] else None,
            "locator": f"sum20:sum20_articles:id:{row['id']} [article_text]",
            "snapshot": "sum20-article@sha256:" + foundation.digest({"article": row, "senses": senses}),
            "url": row["official_url"]})
    # Only the mirror rows sum20-mirror-rule-v1 serves: an agreeing row adds nothing to the official one.
    served = sum20_mirror.served_rows(sources.sources, sum20_mirror.mirror_key(spelling))
    sources._use(f"meaning:sum20_mirror:{spelling}", [[row, relation] for row, relation in served])
    for row, relation in served:
        parts = mirror_partitions(row, spelling, a1_rules=a1_rules) or [{
            "text": None, "head": "", "pos": None, "aspect": None, "partition": "unresolved", "span": [0, 0],
            "reason": "source_partition_unresolved"}]
        for part in parts:
            start, end = part["span"]
            out["sum20_slovnyk_mirror"].append({**part, "row": row, "relation": relation,
                "locator": f"sum20_slovnyk_mirror:sum20_mirror_articles:id:{row['id']} [article_text:{start}:{end}]",
                "snapshot": "sum20-mirror-article@sha256:" + foundation.digest(row), "url": row["source_url"]})
    rows = [src.row_dict(r) for r in sources.sources.execute(
        "SELECT * FROM slovnyk_me_entries WHERE +dictionary_slug='vts' AND normalized_word=? ORDER BY id",
        (spelling,))]
    sources._use(f"meaning:vts:{spelling}", rows)
    for row in rows:
        text, reason = full_vts(row, sources.meaning_cache_root)
        sources._use(f"meaning:vts_full:{row['id']}", {"text": text, "reason": reason})
        partitions = vts_partitions(text, spelling, a1_rules=a1_rules) if text else []
        if not partitions:
            partitions = [{"text": None, "head": "", "pos": None, "aspect": None,
                           "partition": "unresolved", "span": [0, 0]}]
            reason = reason or "source_partition_unresolved"
        for part in partitions:
            start, end = part["span"]
            out["vts_busel_slovnyk_me"].append({**part, "row": row, "reason": reason,
                "locator": f"vts_busel_slovnyk_me:slovnyk_me_entries:id:{row['id']} [full_text:{start}:{end}]",
                "snapshot": "vts-article@sha256:" + foundation.digest(row), "url": row["source_url"]})
    return out


def correspondence(candidate: dict, homonyms: dict, entry_id: int, *,
                   allow_stress_variant: bool = False,
                   allowed_entries: set[int] | frozenset[int] | None = None) -> bool:
    """Both sides must uniquely support this already-established lexeme."""
    if candidate["reason"] or not candidate["text"] or not candidate["pos"]:
        return False
    target_set = set(allowed_entries) if allowed_entries is not None else {entry_id}
    head = candidate["head"].casefold()
    head_readings = {s.casefold() for s in src.stress_forms(head)}
    grammar_compatible = []
    compatible = []
    for eid, h in homonyms.items():
        row = h["row"]
        if _ulif_pos(row["grammatical_label"]) != candidate["pos"]:
            continue
        if candidate["aspect"] and candidate["aspect"] != h["aspect"]:
            continue
        if key(head) != key(h["head"]):
            continue
        grammar_compatible.append(eid)
        readings = {s.casefold() for s in src.stress_forms(h["head"])}
        # An unknown stress cannot authenticate the target or eliminate a competitor.
        if (src.ACUTE in head and not readings.intersection(head_readings)
                and (eid in target_set or src.ACUTE in h["head"])):
            continue
        compatible.append(eid)
    if compatible and set(compatible) <= target_set:
        return True
    return bool(allow_stress_variant and not compatible and grammar_compatible == [entry_id] and len(target_set) == 1)


def select(sources: src.PilotSources, spelling: str, homonyms: dict, entry_id: int,
           identity_resolved: bool, proper: bool) -> dict:
    """Availability and correspondence are separate, including for unresolved identities."""
    result = {}
    for source, rows in candidates(sources, spelling).items():
        selected = [c for c in rows if correspondence(c, homonyms, entry_id)]
        reason = ("identity_unresolved" if not identity_resolved else "proper_identity_unresolved" if proper else
                  "source_absent" if not rows else None)
        if reason is None and len(selected) != 1:
            reason = next((c["reason"] for c in rows if c["reason"]), "source_correspondence_unresolved")
        if reason is None and any(c["reason"] or not c["pos"] for c in rows):
            reason = "source_correspondence_unresolved"
        result[source] = {"has": bool(rows), "reason": reason,
                          "witness": selected[0] if reason is None else None}
    return result
