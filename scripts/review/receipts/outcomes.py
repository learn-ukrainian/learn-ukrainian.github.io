"""Per-tool search outcome classifier for review receipts (#8430, #8397, #13469).

Decides from one recorded Sources call (tool, call status, the result text the
ledger stores, and the call's arguments) whether the lookup produced hits, no
hits, an unavailable source, or no evidence at all (``error``).

The rules, in order:

1. A failed or refused call is that status.
2. An invalid-input rejection (structured marker, leading ``invalid_input:``
   text, VESUM rejection summary or stress-oracle summary) is ``error``.
3. A structured unavailable status (``status: unavailable``, ``error_code``
   ``source_unavailable`` or ``database_unavailable``) is ``unavailable``.
4. A lookup that did not run is ``error`` with ``reason: not_performed``: the
   tool declared it (ЕСУМ ``status: not_implemented``), the query holds no
   letter or digit, the server's own tokenizer leaves no searchable term, or a
   lookup's own early return applies (``search_resources`` modes, a blank
   ``search_text`` source file). The empty answer says nothing about the source.
5. Each recorded review tool has one rule. It reads the tool's structured
   payload first, else the line the server writes at the very start of the
   result: later lines echo the caller's own query, so they never decide.
   Hits are counted from that header first, so a usable result that also
   reports a partial outage (slovnyk.me or heritage live notice, GRAC form
   breakdown) keeps its hits. Only then is the tool's own whole-result outage
   line ``unavailable``, and its own miss line ``no_hits``. A JSON-only
   tool's result that is not its payload is ``error`` with ``reason:
   unrecognized_result``; prose matching none of the shapes keeps the
   pre-#13469 reading (``_unmatched``) and is never an outage. A filter value that names nothing
   in its source (an unknown subject, source file, dictionary, tag, level,
   module, author or POS) is the server's ``invalid_input`` (rule 2), so a
   miss under valid filters is ``no_hits``.
6. A tool without a rule is ``error`` with ``reason: unclassified_tool``: its
   text is never counted as a hit. The review recorder refuses those tools
   before their handler runs.

Structure is read only from what the server owns: the whole result as JSON,
the trailing ``Raw payload`` block of ``inspect_word`` and ``inspect_words``,
or a line anchored at the start of the result. Source text inside a result
(a textbook chunk, a dictionary entry) never decides an outcome, and every
structured field is type-checked before it is compared.

Stored ``outcome_facts`` keep the four keys every consumer reads
(``call_status``, ``hits``, ``status``, ``unavailable``); ``reason`` is
optional, so ledgers written before it still read unchanged.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any

_Rule = Callable[[str, Any, dict[str, Any]], dict[str, Any]]


def _facts(status: str, hits: int = 0, *, reason: str | None = None) -> dict[str, Any]:
    facts: dict[str, Any] = {
        "call_status": "ok",
        "hits": hits,
        "status": status,
        "unavailable": status == "unavailable",
    }
    if reason is not None:
        facts["reason"] = reason
    return facts


def _counted(hits: int) -> dict[str, Any]:
    return _facts("hits_found", hits) if hits > 0 else _facts("no_hits")


_MISS_WORDS = ("no result", "no hits", "not found", "0 results")


def _unmatched(text: str) -> dict[str, Any]:
    """Prose of a recorded tool that matches none of its documented shapes.

    Kept as before #13469: a miss word means no hits, other non-empty text one
    hit. It never means an outage, which needs the tool's own outage line.
    Every current handler writes a documented shape, so only older recorded
    text reaches this.
    """
    if not text.strip() or any(word in text.casefold() for word in _MISS_WORDS):
        return _facts("no_hits")
    return _counted(1)


def _unreadable() -> dict[str, Any]:
    """A JSON-only tool's result that is not its payload, or holds an unexpected value: evidence of nothing."""
    return _facts("error", reason="unrecognized_result")


_RAW_PAYLOAD = re.compile(r"\n(?:- )?Raw payload:[ \n]")
# Only these handlers end their prose with a JSON ``Raw payload`` block. Every
# other tool's text may quote source prose, which can hold such a block.
_PAYLOAD_TOOLS = frozenset({"inspect_word", "inspect_words"})


def _extract_json(tool: str, text: str) -> Any | None:
    """The whole result as JSON, or the inspect tools' trailing ``Raw payload``.

    The payload is the last block the inspect handlers write, and its JSON
    escapes every newline, so the last marker is the server's own. Lines
    before it echo the caller's words.
    """
    stripped = text.strip()
    if (stripped.startswith("{") and stripped.endswith("}")) or (stripped.startswith("[") and stripped.endswith("]")):
        try:
            return json.loads(stripped)
        except (ValueError, RecursionError):
            pass
    if tool in _PAYLOAD_TOOLS:
        markers = list(_RAW_PAYLOAD.finditer(stripped))
        if markers:
            try:
                return json.loads(stripped[markers[-1].end() :])
            except (ValueError, RecursionError):
                pass
    return None


def _text_field(mapping: Any, key: str) -> str | None:
    """``mapping[key]`` when it is a string; any other type is not a status."""
    value = mapping.get(key) if isinstance(mapping, dict) else None
    return value if isinstance(value, str) else None


def _line(pattern: str, text: str) -> re.Match[str] | None:
    """``pattern`` at the start of the result, where the server writes its header or status line.

    Anchored at the start: later lines echo the caller's query, so a header
    anywhere else could be the caller's own text.
    """
    return re.match(pattern, text.lstrip())


def _number(value: str) -> int:
    return int(value.replace(",", ""))


def _header_rule(hit: str, *, miss: str, outage: str | None = None) -> _Rule:
    """Rule for a tool whose hit header names its hit count in group 1."""

    def rule(text: str, _parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
        found = _line(hit, text)
        if found:
            return _counted(_number(found.group(1)))
        if outage is not None and _line(outage, text):
            return _facts("unavailable")
        if _line(miss, text):
            return _facts("no_hits")
        return _unmatched(text)

    return rule


def _count_int_values(mapping: Any) -> int:
    if not isinstance(mapping, dict):
        return 0
    total = 0
    for value in mapping.values():
        if isinstance(value, int) and not isinstance(value, bool):
            total += value
    return total


def _check_text_hits(parsed: dict[str, Any]) -> int:
    """Count problems and suspicions, floored by a truncated problem summary.

    A suspicion is a hit for the receipt (the tool returned a row) and is not
    support for a finding. Truncation, or a problem summary with an empty
    problems list, cannot be reported as a clean search.
    """
    problems = parsed.get("problems")
    suspicions = parsed.get("suspicions")
    hits = len(problems) if isinstance(problems, list) else 0
    if isinstance(suspicions, list):
        hits += len(suspicions)
    summary = parsed.get("summary")
    summary_total = 0
    truncated = False
    if isinstance(summary, dict):
        summary_total = _count_int_values(summary.get("problems_per_check"))
        truncated = summary.get("truncated") is True
    problems_empty = isinstance(problems, list) and len(problems) == 0
    if truncated or (summary_total > 0 and problems_empty):
        hits = max(hits, summary_total)
    if truncated and hits == 0:
        hits = 1
    return hits


def _check_text(_text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    # check_text embeds source_unavailable in a successful tool return. That is
    # not a clean (no problems) result.
    if isinstance(parsed, dict):
        if parsed.get("error_code") == "source_unavailable" or (
            parsed.get("status") == "error" and "source_unavailable" in str(parsed.get("error"))
        ):
            return _facts("unavailable")
        # Other errors, and any payload without a problems list, are a rejected call.
        if parsed.get("status") == "error" or not isinstance(parsed.get("problems"), list):
            return _facts("error")
        return _counted(_check_text_hits(parsed))
    return _unreadable()


def _vesum_structured(parsed: Any, key: str) -> int | None:
    """Hit count from a legacy JSON VESUM payload, or None when it has none."""
    if isinstance(parsed, dict):
        payload = parsed.get("result", parsed)
        if isinstance(payload, dict) and isinstance(payload.get(key), list):
            return len(payload[key])
    return None


# The v4 VESUM handlers open every reply with the analysis count of the rows
# they return; the caller's word is echoed only after it.
_ANALYSES = r"(\d+) analys(?:is|es) \(\d+ distinct lemmas?\)\n"


def _analyses(text: str) -> int | None:
    found = _line(_ANALYSES, text)
    return int(found.group(1)) if found else None


def _echo(arguments: dict[str, Any], key: str) -> str:
    """The recorded argument exactly as a header echoes it, escaped for a pattern."""
    return re.escape(_subject(arguments, key))


def _verify_word(text: str, parsed: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    structured = _vesum_structured(parsed, "matches")
    if structured is not None:
        return _counted(structured)
    analyses = _analyses(text)
    if analyses is not None:
        return _counted(analyses)
    # Replies recorded before the analysis-count prefix; the header echoes the recorded word.
    if _line(r"'" + _echo(arguments, "word") + r"' — matches in VESUM:", text):
        return _counted(len(re.findall(r"^- \*\*lemma\*\*:", text, re.MULTILINE)))
    if _line(r"'" + _echo(arguments, "word") + r"' — NOT FOUND in VESUM", text):
        return _facts("no_hits")
    return _unmatched(text)


def _verify_lemma(text: str, parsed: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    structured = _vesum_structured(parsed, "forms")
    if structured is not None:
        return _counted(structured)
    analyses = _analyses(text)
    if analyses is not None:
        return _counted(analyses)
    # Replies recorded before the analysis-count prefix; the header echoes the recorded lemma.
    if _line(r"'" + _echo(arguments, "lemma") + r"' — forms across \d+ POS", text):
        return _counted(sum(int(n) for n in re.findall(r"^### .* \((\d+) forms\)$", text, re.MULTILINE)))
    if _line(r"Lemma '" + _echo(arguments, "lemma") + r"' — NOT FOUND in VESUM", text):
        return _facts("no_hits")
    return _unmatched(text)


def _verify_words(text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    # Optional analysis-count prefix and batch line; the word lines come after.
    found = _line(r"(?:\d+ analys(?:is|es) [^\n]*\n+)?(?:Batch verification: \d+ words\n+)?Found: (\d+)/\d+", text)
    if found:
        return _counted(int(found.group(1)))
    if isinstance(parsed, dict) and isinstance(parsed.get("found"), int) and not isinstance(parsed["found"], bool):
        return _counted(parsed["found"])
    return _unmatched(text)


_INSPECT_MISS = {"NOT_FOUND"}
_INSPECT_OUTAGE = {"UNAVAILABLE"}
_INSPECT_STATUS = (
    r"(CLEAN|KNOWN_INVALID|NONSTANDARD|COLLOQUIAL|SLANG|ARCH_OR_DIALECT_UNRESOLVED|"
    r"ORTHOGRAPHIC_VARIANT|VULGAR|MIXED|NOT_FOUND|UNAVAILABLE)"
)


_INSPECT_KNOWN = frozenset(_INSPECT_STATUS.strip("()").split("|"))


def _inspected(statuses: list[str]) -> dict[str, Any]:
    if not statuses or any(status not in _INSPECT_KNOWN for status in statuses):
        return _unreadable()
    found = [status for status in statuses if status not in _INSPECT_MISS | _INSPECT_OUTAGE]
    if found:
        return _counted(len(found))
    if any(status in _INSPECT_OUTAGE for status in statuses):
        return _facts("unavailable")
    return _facts("no_hits")


def _inspect_word(text: str, parsed: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    if isinstance(parsed, dict) and isinstance(parsed.get("status"), str):
        return _inspected([parsed["status"]])
    word = re.escape(_subject(arguments, "word").strip())
    status = _line(r"'" + word + r"' — Status: " + _INSPECT_STATUS + r"(?:\n|$)", text)
    if status:
        return _inspected([status.group(1)])
    return _unmatched(text)


def _inspect_words(text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    if isinstance(parsed, dict) and isinstance(parsed.get("words"), dict):
        records = list(parsed["words"].values())
        statuses = [d["status"] for d in records if isinstance(d, dict) and isinstance(d.get("status"), str)]
        if not records or len(statuses) != len(records):
            return _unreadable()
        return _inspected(statuses)
    # Replies without the structured payload.
    if _line(r"(?:Note: [^\n]*\n)?Batch inspection: \d+ words", text):
        statuses = re.findall(r"^- \*\*.*\*\* — (NOT FOUND|" + _INSPECT_STATUS[1:], text, re.MULTILINE)
        return _inspected(["NOT_FOUND" if status == "NOT FOUND" else status for status in statuses])
    return _unmatched(text)


def _verify_stress(text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    """The one-line stress summary: ``word — status[: forms]`` (scripts/verification/stress.py)."""
    if isinstance(parsed, dict):  # Legacy full JSON payload.
        status = _text_field(parsed, "status")
        matches = parsed.get("matches")
        if status not in {"ok", "ambiguous", "not_found", "pending"} or not isinstance(matches, list):
            return _unreadable()
        return _counted(len(matches) if status in {"ok", "ambiguous"} else 0)
    summary = re.fullmatch(r"(?s).+ — (ok|ambiguous|pending|not_found)(?:: (.+?))?(?: \(\+(\d+) more\))?", text.strip())
    if summary:
        shown = summary.group(2)
        return _counted(len(shown.split(", ")) + int(summary.group(3) or 0) if shown else 0)
    if re.fullmatch(r".+ — no result", text.strip()):
        return _facts("no_hits")
    return _unmatched(text)


def _check_russian_shadow(_text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    if isinstance(parsed, dict) and isinstance(parsed.get("matches_russian"), bool):
        return _counted(1 if parsed["matches_russian"] else 0)
    return _unreadable()


def _verify_quote(_text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(parsed, dict):
        return _unreadable()
    matched, matched_lines, confidence = parsed.get("matched"), parsed.get("matched_lines"), parsed.get("best_confidence")
    if (
        not isinstance(matched, bool)
        or not isinstance(matched_lines, list)
        or isinstance(confidence, bool)
        or not isinstance(confidence, int | float)
    ):
        return _unreadable()
    if matched_lines:
        return _counted(len(matched_lines))
    if matched or confidence > 0.0:
        return _counted(1)
    return _facts("no_hits")


def _query_sum20(text: str, _parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    if _line(r"\*\*(?:Official СУМ-20|СУМ-20 mirror) entries for '", text):
        # The renderer writes no count; entry prose below the header can hold row-like lines.
        return _counted(1)
    if _line(r"No official offline СУМ-20 entry is currently ingested for ", text):
        return _facts("no_hits")
    return _unmatched(text)


def _query_pravopys(text: str, _parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    if _line(r"\*\*(?:Український правопис \(2019\), §|Pravopys section )", text):
        return _counted(1)
    if _line(r"Pravopys UNAVAILABLE for: ", text):
        return _facts("unavailable")
    if _line(r"No pravopys section found for: ", text):
        return _facts("no_hits")
    return _unmatched(text)


def _query_r2u(text: str, _parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    if _line(r"Russian→Ukrainian translations for '", text):
        # The renderer writes no count; translation text can hold row-like lines.
        return _counted(1)
    if _line(r"r2u\.org\.ua is unavailable for '", text):
        return _facts("unavailable")
    if _line(r"No r2u translation found for: ", text):
        return _facts("no_hits")
    return _unmatched(text)


def _query_grac(text: str, parsed: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    if isinstance(parsed, dict):  # cache_only: {"status": attested|unavailable, "entry": ...}
        if parsed.get("status") == "attested" and isinstance(parsed.get("entry"), dict):
            return _counted(1)
        return _unreadable()
    # Every header echoes the recorded query before its count: read the count
    # right after that exact query, under the header the call's mode writes.
    query = re.escape(_subject(arguments, "query"))
    mode = arguments.get("mode", "frequency")
    header = {
        "frequency": r"\*\*" + query + r"\*\*: frequency = ([\d,]+), relative = ",
        "lemma_forms": r"Lemma '" + query + r"' — total frequency: ([\d,]+)\n",
        "concordance": r"Concordance for '" + query + r"' — (\d+) lines",
        "collocations": r"Collocations for '" + query + r"' — (\d+) results",
    }.get(mode) if isinstance(mode, str) else None
    found = _line(header, text) if header else None
    if found:
        count = _number(found.group(1))
        return _counted(1 if count > 0 else 0) if mode in {"frequency", "lemma_forms"} else _counted(count)
    # Current outage line, and the failure lines older servers recorded: a
    # failed query is not a zero-frequency or no-results finding.
    if _line(r"(?:GRAC \(uacorpus\.org\) is unavailable for '|GRAC (?:lemma )?query failed for:)", text):
        return _facts("unavailable")
    if _line(r"(?:No concordance results for:|No collocations found for:)", text):
        return _facts("no_hits")
    return _unmatched(text)


def _search_resources(text: str, _parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    found = _line(r"Found (\d+) catalogue resources", text)
    if found:
        return _counted(int(found.group(1)))
    if _line(r"Resource catalogue ingestion is required before searching resources\.", text):
        return _facts("unavailable")
    if text.strip() == "No catalogue resources found.":
        return _facts("no_hits")
    return _unmatched(text)


def _wikipedia_cached(_text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    # The payload holds arbitrary article prose; only its structured state counts.
    if isinstance(parsed, dict):
        if parsed.get("status") == "hit" and isinstance(parsed.get("response"), str) and parsed["response"].strip():
            return _counted(1)
        if parsed.get("status") == "negative":
            return _facts("no_hits")
    return _facts("unavailable")


def _ulif_entry_complete(e: Any) -> bool:
    return (
        isinstance(e, dict) and e.get("verified") is True and e.get("status") == "ok"
        and e.get("sections_state") == "complete" and e.get("forms_state") == "complete"
        and bool(e.get("retrieved_at")) and re.fullmatch(r"[a-f0-9]{64}", str(e.get("content_sha256", ""))) is not None
        and isinstance(e.get("identity_from_raw"), dict)
        and e["identity_from_raw"].get("stored_matches_raw") is True
        and not e["identity_from_raw"].get("error")
        and isinstance(e.get("sections"), dict)
        and all(
            isinstance(group, list) and all(isinstance(section, dict) and not section.get("error") for section in group)
            for group in e["sections"].values()
        )
    )


def _ulif_records(_text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    # The payload holds arbitrary source prose; only its structured state counts.
    if not isinstance(parsed, dict):
        return _facts("unavailable")
    records = parsed.get("records")
    if not (isinstance(records, list) and records and all(isinstance(r, dict) for r in records)):
        return _facts("unavailable")
    local_copy = parsed.get("local_copy")
    # Only a miss on the complete local DictUA copy is a statement about
    # ULIF itself; a leftover per-query negative row is not.
    if (
        isinstance(local_copy, dict) and local_copy.get("complete") is True
        and all(r.get("status") == "not_found" and r.get("authoritative") is True for r in records)
    ):
        return _facts("no_hits")
    populated = all(isinstance(r.get("entries"), list) and r["entries"] for r in records)
    if (
        populated
        and all(r.get("status") == "ok" and r.get("verified") is True for r in records)
        and all(_ulif_entry_complete(e) for r in records for e in r["entries"])
    ):
        return _counted(sum(len(r["entries"]) for r in records))
    return _facts("unavailable")


def _search_esum(text: str, parsed: Any, _arguments: dict[str, Any]) -> dict[str, Any]:
    # status: not_implemented is handled as not performed before this rule.
    return _header_rule(r'Found (\d+) results in \*\*ЕСУМ\*\* for: "', miss=r"No results in ЕСУМ for:")(text, parsed, _arguments)


def _dict_rule(label: str, *legacy_labels: str, notice: bool = False) -> _Rule:
    """handle_dict_search output for one collection label.

    ``notice``: the server writes one notice line before the miss line (СУМ-11).
    """
    labels = "|".join(re.escape(name) for name in (label, *legacy_labels))
    return _header_rule(
        r"Found (\d+) results in \*\*" + re.escape(label) + r'\*\* for: "',
        miss=(r"(?:[^\n]*\n)?" if notice else "") + r"No results in (?:" + labels + r") for: ",
    )


_RULES: dict[str, _Rule] = {
    "verify_word": _verify_word,
    "verify_words": _verify_words,
    "verify_lemma": _verify_lemma,
    "check_text": _check_text,
    "inspect_word": _inspect_word,
    "inspect_words": _inspect_words,
    "verify_stress": _verify_stress,
    "query_sum20": _query_sum20,
    "query_ulif_records": _ulif_records,
    "query_wikipedia_cached": _wikipedia_cached,
    "search_slovnyk_me": _header_rule(
        r'Found (\d+) slovnyk\.me result\(s\) for: "',
        outage=r'slovnyk\.me UNAVAILABLE for: "',
        miss=r'No slovnyk\.me results for: "',
    ),
    "search_esum": _search_esum,
    "search_grinchenko_1907": _dict_rule("Грінченко"),
    # Replay only: СУМ-11 is closed (#8964), so no new receipt carries this tool; old ones stay readable.
    "search_definitions": _dict_rule("СУМ-11", notice=True),
    "query_pravopys": _query_pravopys,
    "search_style_guide": _dict_rule("Антоненко-Давидович", "style_guide"),
    "search_text": _header_rule(r'Found (\d+) results for: "', miss=r"No results found\.$"),
    "query_r2u": _query_r2u,
    "search_heritage": _header_rule(
        r'Found (\d+) heritage evidence row\(s\) for: "',
        outage=r'Heritage evidence UNAVAILABLE for: "',
        miss=r'No heritage evidence found for: "',
    ),
    "check_russian_shadow": _check_russian_shadow,
    "search_ua_gec_errors": _header_rule(
        r'Found (\d+) human-annotated error pairs for: "', miss=r"No UA-GEC results found for: "
    ),
    "query_grac": _query_grac,
    "query_cefr_level": _dict_rule("PULS CEFR"),
    "verify_quote": _verify_quote,
    "search_resources": _search_resources,
}
"""One rule per tool the review recorder accepts (``ledger.FULL_REVIEW_TOOLS``), plus the closed СУМ-11 tool."""


def _subject(arguments: dict[str, Any], *keys: str) -> str:
    for key in keys:
        if key in arguments:
            value = arguments[key]
            return value if isinstance(value, str) else ""
    return ""


_FTS_MIN_TERM = 3


def _no_fts_terms(query: str) -> bool:
    """True when the server's FTS tokenizer leaves no term to search.

    Mirrors ``split_fts_keywords`` (learn_ukrainian_v4_runtime) and the term
    cleanup in the product's ``sources_db._build_fts_query``. This module stays
    standard-library only: machinery code may import neither.
    """
    return not any(
        len(token.replace('"', "").replace("'", "").replace("/", " ").strip()) >= _FTS_MIN_TERM
        for token in query.lower().split()
        if len(token) >= _FTS_MIN_TERM
    )


def _no_letters(value: str) -> bool:
    """True when a query holds no letter or digit: blank, quotes, guillemets, stress marks or punctuation.

    The lookups below fold or escape such a query to nothing and return
    before searching (for example ``_fold_dict_key``, ``_escape_fts5_phrase``,
    ``normalize_sum20_lookup``).
    """
    return not any(character.isalnum() for character in value)


def _resource_search_skipped(arguments: dict[str, Any]) -> bool:
    """Mirrors the early returns of ``resource_catalogue_ingest.search_resources``."""
    query, mode = arguments.get("query", ""), arguments.get("mode", "text")
    if not isinstance(query, str):
        return True
    tokens = re.findall(r"[^\W_]+", query)
    if mode == "letter":
        letter = tokens[0].upper() if len(tokens) == 1 else ""
        return len(letter) != 1 or not letter.isalpha()
    # An empty text query lists the catalogue; a non-empty one without a token searches nothing.
    return not tokens and bool(query.strip())


# Tools that answer a query without letters with their ordinary miss text (or,
# for ЕСУМ, not_implemented), and the argument names each handler reads it from.
_QUERY_ARGUMENTS: dict[str, tuple[str, ...]] = {
    "search_style_guide": ("query", "word"),
    "query_cefr_level": ("query", "word"),
    "search_definitions": ("query", "word"),
    "search_grinchenko_1907": ("query", "word"),
    "search_slovnyk_me": ("query", "word"),
    "search_heritage": ("query", "word"),
    "search_ua_gec_errors": ("query",),
    "search_esum": ("query",),
    "query_r2u": ("word",),
    "query_grac": ("query",),
    "check_russian_shadow": ("word",),
    "query_sum20": ("word",),
    "query_pravopys": ("topic",),
}


def _not_performed(tool: str, parsed: Any, arguments: dict[str, Any]) -> bool:
    if tool == "search_esum" and isinstance(parsed, dict) and parsed.get("status") == "not_implemented":
        return True
    if tool == "search_text":
        # search_textbooks also returns before searching for a source_file that normalizes to nothing.
        source_file = arguments.get("source_file")
        blank_file = source_file is not None and not (
            isinstance(source_file, str) and source_file.strip().strip("`").strip('"').strip("'")
        )
        return _no_fts_terms(_subject(arguments, "query")) or blank_file
    if tool == "search_resources":
        return _resource_search_skipped(arguments)
    if tool == "verify_quote":
        normalized = parsed.get("search_normalized") if isinstance(parsed, dict) else None
        text_query = normalized.get("text_query") if isinstance(normalized, dict) else None
        if isinstance(text_query, str):
            # handle_verify_quote searches only the words of three or more letters.
            return _no_fts_terms(" ".join(word for word in text_query.split() if len(word) >= 3))
        return False
    keys = _QUERY_ARGUMENTS.get(tool)
    return keys is not None and _no_letters(_subject(arguments, *keys))


def _invalid_input(tool: str, stripped: str, parsed: Any) -> bool:
    # Sources rejects arguments through plain text, structured payloads, or
    # verify_stress's one-line summary. Source text merely mentioning this
    # marker is not a rejection.
    if isinstance(parsed, dict) and any(
        parsed.get(key) == "invalid_input" for key in ("status", "error_code", "disposition")
    ):
        return True
    if stripped.startswith("invalid_input:"):
        return True
    if tool in {"verify_word", "verify_words", "verify_lemma"} and stripped.startswith(
        "0 analyses (0 distinct lemmas)\n\ninvalid_input:"
    ):
        return True
    return tool == "verify_stress" and re.match(r"^[^\n]+ — invalid_input:", stripped) is not None


def _structured_unavailable(parsed: Any) -> bool:
    return _text_field(parsed, "status") == "unavailable" or _text_field(parsed, "error_code") in {
        "source_unavailable",
        "database_unavailable",
    }


def classify_outcome(tool: str, status: str, result: str, *, arguments: dict[str, Any]) -> dict[str, Any]:
    """Derive structured outcome_facts from one recorded call.

    ``arguments`` are the call's recorded arguments: whether a query had any
    searchable term is decided from them, so every consumer must pass them.
    """
    if status == "error":
        return {"call_status": "error", "hits": 0, "status": "error", "unavailable": False}
    if status == "refused":
        return {"call_status": "refused", "hits": 0, "status": "refused", "unavailable": False}

    text = result if isinstance(result, str) else ""
    rule = _RULES.get(tool) if isinstance(tool, str) else None
    if rule is None:
        return _facts("error", reason="unclassified_tool")
    parsed = _extract_json(tool, text)
    if _invalid_input(tool, text.strip(), parsed):
        return _facts("error")
    if _structured_unavailable(parsed):
        return _facts("unavailable")
    arguments = arguments if isinstance(arguments, dict) else {}
    if _not_performed(tool, parsed, arguments):
        return _facts("error", reason="not_performed")
    return rule(text, parsed, arguments)


# Named-value filter arguments the Sources server resolves before answering a
# miss (#13469). A server that resolves them stamps FILTERS_RESOLVED into the
# facts it stores; a miss recorded without that stamp may come from an older
# server that answered an unknown filter with its ordinary miss text.
FILTER_ARGUMENTS: dict[str, tuple[str, ...]] = {
    "search_text": ("subject", "source_file"),
    "search_slovnyk_me": ("dictionaries",),
    "search_ua_gec_errors": ("tag_filter",),
    "search_resources": ("level", "module"),
    "verify_quote": ("author",),
    "verify_word": ("pos_filter",),
    "verify_words": ("pos_filter",),
    "inspect_word": ("pos_filter",),
    "inspect_words": ("pos_filter",),
    "query_grac": ("mode",),
}
FILTERS_RESOLVED = "filters_resolved"


def unattested_filtered_miss(record: Any) -> bool:
    """True for a stored miss under a named filter that its producer did not attest it resolved.

    Replay (settle, the validator) must not accept such a miss as evidence of
    absence: the filter may have named nothing.
    """
    if not isinstance(record, dict):
        return False
    tool, arguments, facts = record.get("tool"), record.get("arguments"), record.get("outcome_facts")
    names = FILTER_ARGUMENTS.get(tool, ()) if isinstance(tool, str) else ()
    # Any recorded filter key counts, whatever its value: older servers answered
    # empty, null or container values with an ordinary miss too (an empty GRAC
    # mode ran collocations), so only the stamp can vouch for the miss.
    if not isinstance(arguments, dict) or not any(name in arguments for name in names):
        return False
    return not (isinstance(facts, dict) and facts.get(FILTERS_RESOLVED) is True)


def search_outcome(status: str, facts: dict[str, Any]) -> str | None:
    """The ``searches[].outcome`` name the validator accepts for a recorded call.

    Derived from the call status and the ``outcome_facts`` the ledger stores,
    in the order ``validate._outcome_shown`` decides them, so the returned name
    is always shown by that record. None means no outcome name is shown (a
    refused call, or facts without a hit count).
    """
    if status == "error" or facts.get("status") == "error":
        return "error"
    if status != "ok":
        return None
    if facts.get("unavailable") or facts.get("status") == "unavailable":
        return "unavailable"
    hits = facts.get("hits")
    if hits == 0:
        return "no_hits"
    if isinstance(hits, int) and hits > 0:
        return "hits_but_no_support"
    return None
