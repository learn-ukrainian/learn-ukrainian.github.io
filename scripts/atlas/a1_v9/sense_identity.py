"""The lasting `ws_` number of each dictionary meaning on an A1 v9 card (#15282, identity.md §8).

The number is random, given once and never reused. What finds it again is evidence that the dictionary prints: the
table, the stressed headword, the homonym number, the partition and the definition text (as SHA-256), on one card.
The printed number of the meaning (`s2.1`) is only displayed, and the row of our store is only a place to look.

Allocation (`update`, this file's command) writes the registry. A build (`attach`) only reads it: every meaning
gets its number or the exact reason why it has none. What the evidence cannot prove stays held until a recorded
decision (`DECISIONS`) settles it; no reference is ever moved by its place in the list.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import secrets
import sys
from collections import Counter
from collections.abc import Callable, Collection
from pathlib import Path
from typing import Any

from .sources import Refusal, digest, require, text_sha256

IDENTITY_DIR = "registry/atlas/identity"
REGISTRY = f"{IDENTITY_DIR}/a1-v9-senses.json"
SCHEMA = "atlas-a1-v9-senses.v1"
ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"
SENSE_ID = re.compile(r"ws_[0-9a-hjkmnp-tv-z]{12}")
UNALLOCATED = "not_allocated"
# What a recorded decision may settle: how many meanings it takes, how many new texts, and whether more may follow.
DECISIONS = {
    "sense_rebind": (1, 1, False, False),
    "sense_split": (1, 2, False, True),
    "sense_merge": (2, 1, True, False),
    "sense_retire": (1, 0, False, False),
}


def load(root: Path) -> dict[str, Any] | None:
    """The checked registry; None when the file is absent. A damaged file is refused, never read as empty."""
    path = root / REGISTRY
    if not path.exists():
        return None
    try:
        registry: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        check(registry)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise exc if isinstance(exc, Refusal) else Refusal("sense_registry_malformed") from exc
    return registry


def check(registry: dict[str, Any]) -> None:
    require(registry["schema_version"] == SCHEMA and isinstance(registry["events"], list), "sense_registry_schema")
    seen: set[str] = set()
    for card_id, rows in registry["cards"].items():
        own = {row["sense_id"] for row in rows}
        require(len(own) == len(rows) and not own & seen, f"sense_id_repeated:{card_id}")
        seen |= own
        for row in rows:
            parts, whole = row.get("split_into", []), row.get("merged_into")
            lineage = {"active": not parts and not whole, "split": len(set(parts)) > 1 and not whole}
            lineage |= {"retired": lineage["active"], "redirected": bool(whole) and not parts}
            readings = isinstance(row["readings"], list) and row["readings"]
            require(SENSE_ID.fullmatch(row["sense_id"]) and readings, f"sense_row_malformed:{card_id}")
            others = own - {row["sense_id"]}
            require(lineage[row["state"]] and {*parts, *filter(None, [whole])} <= others, f"sense_lineage:{card_id}")


def meanings(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Where each meaning of a compiled record stands: article, partition, place, printed number and text hash."""
    own = (record.get("identity") or {}).get("dictionary") or {}
    out = []
    for sense in record.get("senses") or []:
        # A «Док. до X» meaning was read from the partner verb's article, not from the card's own.
        ref = sense.get("partner_ref")
        table, row, sha, partition, printed = (
            (ref or own).get(("target_" if ref else "") + key)
            for key in ("source", "id", "sha256", "partition", "printed")
        )
        out.append(
            {
                "table": table,
                "row": row,
                "article_sha256": sha,
                "partition": partition,
                **{key: (printed or {}).get(key) for key in ("head", "homonym", "articles")},
                "locator": sense.get("definition_locator"),
                "number": str(sense.get("number")),
                "definition_sha256": text_sha256(sense["definition"]) if sense.get("definition") else None,
            }
        )
    return out


def another_article(old: dict[str, Any], new: dict[str, Any]) -> str | None:
    """Why two readings may come from different articles, by what the dictionary prints; None when they do not."""
    if old["article_sha256"] == new["article_sha256"]:
        return None
    if not old["head"] or old["head"] != new["head"]:
        return "headword_changed"
    if old["homonym"] != new["homonym"]:
        return "homonym_number_changed"
    if old["homonym"] is None and (old["articles"], new["articles"]) != (1, 1):
        return "homonym_unnumbered"
    return None


def compare(
    rows: list[dict[str, Any]], units: list[dict[str, Any]]
) -> tuple[list[tuple[str | None, str | None]], dict[str, str]]:
    """Compare a card's registered meanings with a new reading.

    Returns `(ws_, None)` or `(None, reason)` for each new meaning, and the reason for each active number that the
    reading does not prove. Only `not_allocated` may receive a new number.
    """
    latest = {row["sense_id"]: row["readings"][-1] for row in rows if row["state"] == "active"}
    earlier = {reading["definition_sha256"] for row in rows for reading in row["readings"]}
    new_texts = Counter(unit["definition_sha256"] for unit in units)
    out: list[tuple[str | None, str | None]] = []
    for unit in units:
        text = unit["definition_sha256"]
        same_text = [ws for ws, old in latest.items() if old["definition_sha256"] == text]
        reason = None
        if text is None:
            reason = "definition_missing"
        elif len(same_text) > 1 or new_texts[text] > 1:
            reason = "two_candidates"
        elif same_text:
            old = latest[same_text[0]]
            if old["table"] != unit["table"]:
                reason = "dictionary_changed"
            elif (reason := another_article(old, unit)) is None and old["partition"] != unit["partition"]:
                reason = "partition_changed"
        elif text in earlier:
            reason = "text_of_an_earlier_reading"
        else:
            reason = UNALLOCATED
        out.append((None, reason) if reason else (same_text[0], None))
    found = {ws for ws, _ in out}
    if missing := latest.keys() - found:
        # A new text gets a number only when every known meaning was found. Beside a text that disappeared it may be
        # a correction, a part or a merger of it; beside a held one it may come from the wrong article.
        gone = any(latest[ws]["definition_sha256"] not in new_texts for ws in missing)
        beside = "changed_or_split" if gone else "beside_a_held_meaning"
        out = [(ws, beside if reason == UNALLOCATED else reason) for ws, reason in out]
    held = {unit["definition_sha256"]: reason for unit, (_, reason) in zip(units, out, strict=True)}
    unproven = any(reason == "changed_or_split" for _, reason in out)
    lost = {
        ws: held.get(old["definition_sha256"]) or ("changed_or_split" if unproven else "text_gone")
        for ws, old in latest.items()
        if ws not in found
    }
    return out, lost


def attach(registry: dict[str, Any] | None, record: dict[str, Any]) -> None:
    """Write `lasting` beside each local `sense_id`: the `ws_` number or the reason, with the source place."""
    units = meanings(record)
    if registry is None:
        outcomes: list[tuple[str | None, str | None]] = [(None, "registry_missing")] * len(units)
    else:
        outcomes, _ = compare(registry["cards"].get(record["card_id"]) or [], units)
    for sense, unit, (ws, reason) in zip(record.get("senses") or [], units, outcomes, strict=True):
        sense["lasting"] = {"sense_id": ws, "reason": reason, **{k: v for k, v in unit.items() if k != "number"}}


def resolve(registry: dict[str, Any], record: dict[str, Any], reference: dict[str, Any]) -> dict[str, Any]:
    """Follow one lesson, example or translation reference into the present reading of its card.

    A reference names its card and a lasting number (`lasting_id`), or, when it is older, the definition hash it was
    made with. A bare printed number is refused. Returns the lasting number, the present local ID and the reason
    when the reference is held.
    """

    def held(reason: str, ws: str | None = None) -> dict[str, Any]:
        return {"lasting_id": ws, "sense_id": None, "reason": reason}

    if reference.get("card_id") != record["card_id"]:
        return held("other_card")
    rows = {row["sense_id"]: row for row in registry["cards"].get(record["card_id"]) or []}
    ws, text = reference.get("lasting_id"), reference.get("definition_sha256")
    if not ws and not text:
        return held("definition_hash_missing")
    with_text = [k for k, row in rows.items() if any(r["definition_sha256"] == text for r in row["readings"])]
    if ws is None:
        if len(with_text) != 1:
            return held("two_candidates" if with_text else "definition_unknown")
        ws = with_text[0]
    elif ws not in rows or (text and ws not in with_text):
        return held("lasting_id_unknown" if ws not in rows else "definition_mismatch", ws)
    for _ in rows:
        ws = rows[ws].get("merged_into", ws)
    if rows[ws]["state"] != "active":
        return held({"split": "sense_split", "retired": "sense_retired"}.get(rows[ws]["state"], "sense_lineage"), ws)
    outcomes, lost = compare(list(rows.values()), meanings(record))
    for sense, (found, _) in zip(record["senses"], outcomes, strict=True):
        if found == ws:
            return {"lasting_id": ws, "sense_id": sense["sense_id"], "reason": None}
    return held(lost[ws], ws)


def update(
    registry: dict[str, Any],
    record: dict[str, Any],
    decisions: Collection[dict[str, Any]] = (),
    *,
    choose: Callable[[], str] | None = None,
    occupied: Collection[str] = (),
) -> dict[str, Any]:
    """The allocation step: a new registry with the decisions applied, proven places appended and new texts minted.

    Nothing already recorded is changed except the state of a meaning that a decision closes. Running it again on
    the same reading changes nothing.
    """
    out = copy.deepcopy(registry)
    card_id, units = record["card_id"], meanings(record)
    rows: list[dict[str, Any]] = out["cards"].setdefault(card_id, [])
    build = "a1-v9-senses@sha256:" + digest([card_id, units, list(decisions)])
    used = set(occupied) | {row["sense_id"] for card in out["cards"].values() for row in card}

    def event(kind: str, sources: list[str], targets: list[str], **proof: Any) -> None:
        out["events"].append(
            {
                "event_id": f"a1v9_{len(out['events']) + 1:04d}",
                "kind": kind,
                "build_id": build,
                "card_id": card_id,
                "from": sources,
                "to": targets,
                **proof,
            }
        )

    def mint(unit: dict[str, Any]) -> str:
        ws = choose() if choose else "ws_" + "".join(secrets.choice(ALPHABET) for _ in range(12))
        require(SENSE_ID.fullmatch(ws) and ws not in used, "sense_id_reused")
        used.add(ws)
        rows.append({"sense_id": ws, "state": "active", "readings": [unit]})
        return ws

    def read(ws: str, unit: dict[str, Any]) -> None:
        readings = next(row["readings"] for row in rows if row["sense_id"] == ws)
        if readings[-1] != unit:
            readings.append(unit)

    for decision in decisions:
        kind, proof = decision["kind"], {k: decision.get(k) for k in ("evidence", "decided_by")}
        sources = {r["sense_id"]: r for r in rows if r["sense_id"] in decision["from"] and r["state"] == "active"}
        targets = [
            unit
            for want in decision.get("to") or []
            for unit in units
            if (unit["definition_sha256"], unit["locator"]) == (want["definition_sha256"], want["locator"])
        ]
        require(kind in DECISIONS and all(proof.values()), f"sense_decision_malformed:{card_id}")
        n_from, n_to, more_from, more_to = DECISIONS[kind]
        require(len(sources) == len(decision["from"]), f"sense_decision_not_active:{card_id}")
        require(
            len(targets) == len(decision.get("to") or [])
            and (len(sources) == n_from or (more_from and len(sources) > n_from))
            and (len(targets) == n_to or (more_to and len(targets) > n_to)),
            f"sense_decision_does_not_fit_reading:{card_id}",
        )
        texts = {unit["definition_sha256"] for unit in targets}
        require(len(texts) == len(targets) and None not in texts, f"sense_decision_repeats_a_text:{card_id}")
        others = [r for r in rows if r["state"] == "active" and r["sense_id"] not in sources]
        require(
            not any(r["readings"][-1]["definition_sha256"] in texts for r in others),
            f"sense_decision_takes_another_meaning:{card_id}",
        )
        kept = [decision["into"]] if kind == "sense_merge" else list(sources)
        require(set(kept) <= set(sources), f"sense_decision_survivor:{card_id}")
        if kind == "sense_split":
            sources[kept[0]].update(state="split", split_into=(kept := [mint(unit) for unit in targets]))
        elif kind == "sense_retire":
            sources[kept[0]]["state"], kept = "retired", []
        else:
            require(kind == "sense_merge" or sources[kept[0]]["readings"][-1] != targets[0], "sense_decision_repeated")
            read(kept[0], targets[0])
            for ws, row in sources.items():
                if ws not in kept:
                    row.update(state="redirected", merged_into=kept[0])
        event(kind, list(sources), kept, **proof)

    for unit, (ws, reason) in zip(units, compare(rows, units)[0], strict=True):
        if ws:
            read(ws, unit)
        elif reason == UNALLOCATED:
            event("sense_mint", [], [mint(unit)], evidence=f"{unit['locator']} sha256:{unit['definition_sha256']}")
    check(out)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.atlas.a1_v9.sense_identity",
        description="Give the meanings of one compiled A1 v9 card their lasting ws_ numbers, or compare a new reading.\n"
        "Use it after the card's dictionary article changed; a normal build only reads the registry.",
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.atlas.a1_v9.sense_identity --cards build/cards.jsonl --card wc_...\n"
        "  .venv/bin/python -m scripts.atlas.a1_v9.sense_identity --cards ... --card wc_... "
        "--decisions d.json --write\n\n"
        f"Outputs: one line per meaning on stdout; with --write also {REGISTRY}.\n"
        "Exit codes: 0 success, held meanings included; 2 refusal (stderr `refused: <reason>`).\n"
        "Related: docs/atlas/word-cards/identity.md section 8, #15282.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--cards", required=True, type=Path, help="JSONL of compiled records, e.g. a build's cards.jsonl"
    )
    parser.add_argument("--card", required=True, help="card ID to read, e.g. wc_ypzn1h33by3s")
    parser.add_argument("--decisions", type=Path, help="JSON list of recorded decisions (default: none)")
    parser.add_argument("--write", action="store_true", help="write the registry (default: only show the result)")
    args = parser.parse_args(argv)
    from scripts.atlas.word_card_foundation import write

    from .compiler import ROOT

    try:
        records = [json.loads(line) for line in args.cards.read_text(encoding="utf-8").split("\n") if line]
        record = next((r for r in records if r["card_id"] == args.card), None)
        require(record is not None, f"card_missing:{args.card}")
        assert record is not None
        decisions = json.loads(args.decisions.read_text(encoding="utf-8")) if args.decisions else []
        given = {ws for path in (ROOT / IDENTITY_DIR).glob("*.json") for ws in SENSE_ID.findall(path.read_text())}
        before = load(ROOT) or {"schema_version": SCHEMA, "cards": {}, "events": []}
        after = update(before, record, decisions, occupied=given)
        attach(after, record)
        for sense in record["senses"]:
            print(sense["sense_id"], sense["lasting"]["sense_id"] or f"held:{sense['lasting']['reason']}")
        if args.write and after != before:
            write(ROOT / REGISTRY, after)
        return 0
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        # `Refusal` is a ValueError with a typed reason; the rest is a cards or decisions file of another shape.
        print(f"refused: {exc if isinstance(exc, Refusal) else 'input_malformed'}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
