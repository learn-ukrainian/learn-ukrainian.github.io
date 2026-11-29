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
   tool declared it (ЕСУМ ``status: not_implemented``), the query was blank or
   had no searchable term by the server's own tokenizer, or a search_text
   filter normalizes to nothing. The empty answer says nothing about the source.
5. Each recorded review tool has one rule. It counts hits from the tool's own
   hit header first, so a usable result that also reports a partial outage
   (slovnyk.me or heritage live notice, GRAC form breakdown) keeps its hits.
   Only then is the tool's own whole-result outage line ``unavailable``, and
   its own miss line ``no_hits``. Text matching none of them keeps the
   pre-#13469 reading (``_unmatched``) and is never an outage.
6. A tool without a rule is ``error`` with ``reason: unclassified_tool``: its
   text is never counted as a hit. The review recorder refuses those tools
   before their handler runs.

Stored ``outcome_facts`` keep the four keys every consumer reads
(``call_status``, ``hits``, ``status``, ``unavailable``); ``reason`` is
optional, so ledgers written before it still read unchanged.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any

_Rule = Callable[[str, Any], dict[str, Any]]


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
    """Text of a recorded tool that matches none of its documented shapes.

    Kept as before #13469: a miss word means no hits, other non-empty text one
    hit. It never means an outage, which needs the tool's own outage line.
    """
    if not text.strip() or any(word in text.casefold() for word in _MISS_WORDS):
        return _facts("no_hits")
    return _counted(1)


def _extract_json(text: str) -> Any | None:
    stripped = text.strip()
    if (stripped.startswith("{") and stripped.endswith("}")) or (stripped.startswith("[") and stripped.endswith("]")):
        try:
            return json.loads(stripped)
        except Exception:
            pass
    # Check for raw payload embedded in markdown
    raw_match = re.search(r"Raw payload:\s*\n(\{.*\})", stripped, re.DOTALL)
    if raw_match:
        try:
            return json.loads(raw_match.group(1))
        except Exception:
            pass
    return None


def _line(pattern: str, text: str) -> re.Match[str] | None:
    """The first line starting with ``pattern``: a tool's own header or status line."""
    return re.search(r"^" + pattern, text, re.MULTILINE)


def _number(value: str) -> int:
    return int(value.replace(",", ""))


def _header_rule(hit: str, *, miss: str, outage: str | None = None) -> _Rule:
    """Rule for a tool whose hit header names its hit count in group 1."""

    def rule(text: str, _parsed: Any) -> dict[str, Any]:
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


def _check_text(text: str, parsed: Any) -> dict[str, Any]:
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
    if "source_unavailable" in text:
        return _facts("unavailable")
    return _unmatched(text)


def _vesum_structured(parsed: Any, key: str) -> int | None:
    """Hit count from a legacy JSON VESUM payload, or None when it has none."""
    if isinstance(parsed, dict):
        payload = parsed.get("result", parsed)
        if isinstance(payload, dict) and isinstance(payload.get(key), list):
            return len(payload[key])
    return None


def _verify_word(text: str, parsed: Any) -> dict[str, Any]:
    structured = _vesum_structured(parsed, "matches")
    if structured is not None:
        return _counted(structured)
    if _line(r"'.*' — matches in VESUM:", text):
        return _counted(len(re.findall(r"^- \*\*lemma\*\*:", text, re.MULTILINE)))
    if _line(r"'.*' — NOT FOUND in VESUM", text):
        return _facts("no_hits")
    return _unmatched(text)


def _verify_lemma(text: str, parsed: Any) -> dict[str, Any]:
    structured = _vesum_structured(parsed, "forms")
    if structured is not None:
        return _counted(structured)
    if _line(r"'.*' — forms across \d+ POS", text):
        return _counted(sum(int(n) for n in re.findall(r"^### .* \((\d+) forms\)$", text, re.MULTILINE)))
    if _line(r"Lemma '.*' — NOT FOUND in VESUM", text):
        return _facts("no_hits")
    return _unmatched(text)


def _verify_words(text: str, parsed: Any) -> dict[str, Any]:
    found = _line(r"Found: (\d+)/\d+", text)
    if found:
        return _counted(int(found.group(1)))
    if isinstance(parsed, dict) and isinstance(parsed.get("found"), int):
        return _counted(parsed["found"])
    return _unmatched(text)


_INSPECT_MISS = {"NOT_FOUND"}
_INSPECT_OUTAGE = {"UNAVAILABLE"}
_INSPECT_STATUS = (
    r"(CLEAN|KNOWN_INVALID|NONSTANDARD|COLLOQUIAL|SLANG|ARCH_OR_DIALECT_UNRESOLVED|"
    r"ORTHOGRAPHIC_VARIANT|VULGAR|MIXED|NOT_FOUND|UNAVAILABLE)"
)


def _inspected(statuses: list[str]) -> dict[str, Any]:
    found = [status for status in statuses if status not in _INSPECT_MISS | _INSPECT_OUTAGE]
    if found:
        return _counted(len(found))
    if any(status in _INSPECT_OUTAGE for status in statuses):
        return _facts("unavailable")
    return _facts("no_hits")


def _inspect_word(text: str, parsed: Any) -> dict[str, Any]:
    status = _line(r"'.*' — Status: " + _INSPECT_STATUS + r"$", text)
    if status:
        return _inspected([status.group(1)])
    if isinstance(parsed, dict) and isinstance(parsed.get("status"), str):
        return _inspected([parsed["status"]])
    return _unmatched(text)


def _inspect_words(text: str, parsed: Any) -> dict[str, Any]:
    if _line(r"Batch inspection: \d+ words", text):
        statuses = re.findall(r"^- \*\*.*\*\* — (NOT FOUND|" + _INSPECT_STATUS[1:], text, re.MULTILINE)
        return _inspected(["NOT_FOUND" if status == "NOT FOUND" else status for status in statuses])
    if isinstance(parsed, dict) and isinstance(parsed.get("words"), dict):
        return _inspected([str(d.get("status")) if isinstance(d, dict) else "" for d in parsed["words"].values()])
    return _unmatched(text)


def _verify_stress(text: str, parsed: Any) -> dict[str, Any]:
    """The one-line stress summary: ``word — status[: forms]`` (scripts/verification/stress.py)."""
    if isinstance(parsed, dict):  # Legacy full JSON payload.
        status = parsed.get("status")
        matches = parsed.get("matches")
        if status in {"ok", "ambiguous"} and isinstance(matches, list) and matches:
            return _counted(len(matches))
        if status in {"ok", "ambiguous", "not_found", "pending"}:
            return _facts("no_hits")
        return _unmatched(text)
    summary = re.fullmatch(r"(?s).+ — (ok|ambiguous|pending|not_found)(?:: (.+?))?(?: \(\+(\d+) more\))?", text.strip())
    if summary:
        shown = summary.group(2)
        return _counted(len(shown.split(", ")) + int(summary.group(3) or 0) if shown else 0)
    if re.fullmatch(r".+ — no result", text.strip()):
        return _facts("no_hits")
    return _unmatched(text)


def _check_russian_shadow(text: str, parsed: Any) -> dict[str, Any]:
    if isinstance(parsed, dict):
        return _counted(1 if parsed.get("matches_russian") is True else 0)
    return _counted(1 if '"matches_russian": true' in text else 0)


def _verify_quote(text: str, parsed: Any) -> dict[str, Any]:
    if not isinstance(parsed, dict):
        if '"matched": false' in text and '"best_confidence": 0.0' in text:
            return _facts("no_hits")
        return _unmatched(text)
    matched_lines = parsed.get("matched_lines")
    if isinstance(matched_lines, list) and matched_lines:
        return _counted(len(matched_lines))
    if parsed["matched"] or float(parsed.get("best_confidence", 0.0) or 0.0) > 0.0:
        return _counted(1)
    return _facts("no_hits")


def _query_sum20(text: str, _parsed: Any) -> dict[str, Any]:
    if _line(r"\*\*(?:Official СУМ-20|СУМ-20 mirror) entries for '", text):
        return _counted(max(len(re.findall(r"^\*\*Record\*\*:", text, re.MULTILINE)), 1))
    if _line(r"No official offline СУМ-20 entry is currently ingested for ", text):
        return _facts("no_hits")
    return _unmatched(text)


def _query_pravopys(text: str, _parsed: Any) -> dict[str, Any]:
    if _line(r"\*\*(?:Український правопис \(2019\), §|Pravopys section )", text):
        return _counted(1)
    if _line(r"Pravopys UNAVAILABLE for: ", text):
        return _facts("unavailable")
    if _line(r"No pravopys section found for: ", text):
        return _facts("no_hits")
    return _unmatched(text)


def _query_r2u(text: str, _parsed: Any) -> dict[str, Any]:
    if _line(r"Russian→Ukrainian translations for '", text):
        return _counted(len(re.findall(r"^- \*\*", text, re.MULTILINE)))
    if _line(r"r2u\.org\.ua is unavailable for '", text):
        return _facts("unavailable")
    if _line(r"No r2u translation found for: ", text):
        return _facts("no_hits")
    return _unmatched(text)


def _query_grac(text: str, parsed: Any) -> dict[str, Any]:
    if isinstance(parsed, dict):  # cache_only: {"status": attested|unavailable, "entry": ...}
        if parsed.get("status") == "attested" and isinstance(parsed.get("entry"), dict):
            return _counted(1)
        return _unmatched(text)
    frequency = _line(r"\*\*.+\*\*: frequency = ([\d,]+),", text) or _line(
        r"Lemma '.*' — total frequency: ([\d,]+)", text
    )
    if frequency:
        return _counted(1 if _number(frequency.group(1)) > 0 else 0)
    listed = _line(r"(?:Concordance for '.*' — (\d+) lines|Collocations for '.*' — (\d+) results)", text)
    if listed:
        return _counted(int(listed.group(1) or listed.group(2)))
    # Current outage line, and the failure lines older servers recorded: a
    # failed query is not a zero-frequency or no-results finding.
    if _line(r"(?:GRAC \(uacorpus\.org\) is unavailable for '|GRAC (?:lemma )?query failed for:)", text):
        return _facts("unavailable")
    if _line(r"(?:No concordance results for:|No collocations found for:)", text):
        return _facts("no_hits")
    return _unmatched(text)


def _search_resources(text: str, _parsed: Any) -> dict[str, Any]:
    found = _line(r"Found (\d+) catalogue resources", text)
    if found:
        return _counted(int(found.group(1)))
    if _line(r"Resource catalogue ingestion is required before searching resources\.", text):
        return _facts("unavailable")
    if text.strip() == "No catalogue resources found.":
        return _facts("no_hits")
    return _unmatched(text)


def _wikipedia_cached(_text: str, parsed: Any) -> dict[str, Any]:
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


def _ulif_records(_text: str, parsed: Any) -> dict[str, Any]:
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


def _search_esum(text: str, parsed: Any) -> dict[str, Any]:
    # status: not_implemented is handled as not performed before this rule.
    return _header_rule(r'Found (\d+) results in \*\*ЕСУМ\*\* for: "', miss=r"No results in ЕСУМ for:")(text, parsed)


def _dict_rule(label: str, *legacy_labels: str) -> _Rule:
    """handle_dict_search output for one collection label."""
    labels = "|".join(re.escape(name) for name in (label, *legacy_labels))
    return _header_rule(
        r"Found (\d+) results in \*\*" + re.escape(label) + r'\*\* for: "',
        # СУМ-11 prepends its non-authority notice line even on a miss.
        miss=r"No results in (?:" + labels + r") for: ",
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
    "search_definitions": _dict_rule("СУМ-11"),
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
"""One rule per tool the review recorder accepts (``ledger.FULL_REVIEW_TOOLS``)."""


def _subject(arguments: dict[str, Any], *keys: str) -> str:
    for key in keys:
        if key in arguments:
            value = arguments[key]
            return value if isinstance(value, str) else ""
    return ""


def _no_fts_terms(query: str) -> bool:
    """True when the server's FTS tokenizer leaves no term to search."""
    from learn_ukrainian_v4_runtime.tool_result_envelope import split_fts_keywords

    from scripts.wiki.sources_db import _build_fts_query

    return _build_fts_query(split_fts_keywords(query)[0]) is None


def _textbook_filter_matches_nothing(arguments: dict[str, Any]) -> bool:
    """True when search_textbooks returns before searching: its filter normalizes to nothing."""
    from scripts.wiki.sources_schema import normalize_source_filename
    from scripts.wiki.textbook_subjects import normalize_subject_slug

    source_file, subject = arguments.get("source_file"), arguments.get("subject")
    if source_file is not None and (not isinstance(source_file, str) or not normalize_source_filename(source_file)):
        return True
    return bool(subject) and (not isinstance(subject, str) or normalize_subject_slug(subject) is None)


# Tools that answer a blank query with their ordinary miss text (or, for ЕСУМ,
# not_implemented), and the argument names each handler reads the query from.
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
}


def _not_performed(tool: str, parsed: Any, arguments: dict[str, Any]) -> bool:
    if tool == "search_esum" and isinstance(parsed, dict) and parsed.get("status") == "not_implemented":
        return True
    if tool == "search_text":
        return _no_fts_terms(_subject(arguments, "query")) or _textbook_filter_matches_nothing(arguments)
    if tool == "verify_quote":
        normalized = parsed.get("search_normalized") if isinstance(parsed, dict) else None
        text_query = normalized.get("text_query") if isinstance(normalized, dict) else None
        if isinstance(text_query, str):
            # handle_verify_quote searches only the words of three or more letters.
            return _no_fts_terms(" ".join(word for word in text_query.split() if len(word) >= 3))
        return False
    keys = _QUERY_ARGUMENTS.get(tool)
    return keys is not None and not _subject(arguments, *keys).strip()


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
    return isinstance(parsed, dict) and (
        parsed.get("status") == "unavailable"
        or parsed.get("error_code") in {"source_unavailable", "database_unavailable"}
    )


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
    parsed = _extract_json(text)
    rule = _RULES.get(tool)
    if rule is None:
        return _facts("error", reason="unclassified_tool")
    if _invalid_input(tool, text.strip(), parsed):
        return _facts("error")
    if _structured_unavailable(parsed):
        return _facts("unavailable")
    if _not_performed(tool, parsed, arguments if isinstance(arguments, dict) else {}):
        return _facts("error", reason="not_performed")
    return rule(text, parsed)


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
