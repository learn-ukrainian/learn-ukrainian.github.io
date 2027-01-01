"""The lasting `ws_` number of each dictionary meaning on an A1 v9 card (#15282, identity.md §8.1).

The number is random, given once and never reused. A meaning keeps it only when the dictionary article is proven to
be the same article and the definition, its restrictions and its parent meaning are the same. The printed number of
a meaning (`s2.1`) is only displayed, and the row of our store is only a place to look.

Allocation (`update`, this file's command) writes the registry. A build (`attach`) only reads it: every meaning
gets its number or the exact reason why it has none. What the evidence leaves open stays held until a recorded
decision (`DECISIONS`) settles it.
"""

from __future__ import annotations

import argparse
import json
import re
import secrets
import sys
import unicodedata
from collections import Counter
from collections.abc import Callable, Collection, Iterable
from pathlib import Path
from typing import Any

from scripts.curriculum.evidence.lock import atomic_write

from .sources import Refusal, canonical, digest, require, text_sha256

IDENTITY_DIR = "registry/atlas/identity"
REGISTRY = f"{IDENTITY_DIR}/a1-v9-senses.json"
# The schema also fixes the text rule (`normal`): readings of two rules must never be compared.
SCHEMA = "atlas-a1-v9-senses.v1"
ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"
SENSE_ID = re.compile(r"ws_[0-9a-hjkmnp-tv-z]{12}")
UNALLOCATED = "not_allocated"
# What a recorded decision may settle: how many numbers it takes, how many meanings, and whether more may follow.
DECISIONS = {
    "sense_add": (0, 1, False, False),
    "sense_rebind": (1, 1, False, False),
    "sense_split": (1, 2, False, True),
    "sense_merge": (2, 1, True, False),
    "sense_retire": (1, 0, False, False),
}
READING = ("article", "locator", "number", "definition_sha256", "limits", "quotes")
Outcome = tuple[str | None, str | None]


def normal(text: str) -> str:
    """Only the layout goes: Unicode composition and runs of spaces. Letters, stress, case, marks and digits stay."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def article_evidence(
    text: str | None, head: str | None, header: str | None, homonym: int | None, key: str | None
) -> dict[str, Any]:
    """What tells one article of a dictionary from another: `header` and the `text` after it, without the homonym
    number. The number can move to another word, so it is kept beside them and is never evidence."""
    header = normal(re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹]|^\s*[IVX]+\s", "", header or ""))
    sha = text_sha256(f"{header}\n{normal(text or '')}")
    return {"key": key, "head": head or None, "homonym": homonym, "header": header, "sha256": sha}


def empty() -> dict[str, Any]:
    return {"schema_version": SCHEMA, "articles": {}, "cards": {}, "events": []}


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


def save(root: Path, registry: dict[str, Any]) -> None:
    """One line for each article, card and event, so that a later change shows only what it touched."""

    def block(rows: Iterable[bytes]) -> bytes:
        return b",\n".join(rows)

    named = [
        canonical(name) + b": {\n" + block(canonical(k) + b": " + canonical(v) for k, v in registry[name].items())
        for name in ("articles", "cards")
    ]
    events = b'"events": [\n' + block(map(canonical, registry["events"]))
    head = b'"schema_version": ' + canonical(registry["schema_version"])
    atomic_write(root / REGISTRY, b"{" + head + b",\n" + b"\n},\n".join(named) + b"\n},\n" + events + b"\n]}\n")


def check(registry: dict[str, Any]) -> None:
    articles = registry["articles"]
    require(registry["schema_version"] == SCHEMA and isinstance(registry["events"], list), "sense_registry_schema")
    require(all(0 <= a["own"] < len(a["candidates"]) for a in articles.values()), "sense_registry_schema")
    seen: set[str] = set()
    for card_id, rows in registry["cards"].items():
        own = {row["sense_id"] for row in rows}
        require(len(own) == len(rows) and not own & seen, f"sense_id_repeated:{card_id}")
        seen |= own
        merged = {row["sense_id"]: row.get("merged_into") for row in rows}
        for row in rows:
            parts, whole = row.get("split_into", []), row.get("merged_into")
            lineage = {"active": not parts and not whole, "split": len(set(parts)) > 1 and not whole}
            lineage |= {"retired": lineage["active"], "redirected": bool(whole) and not parts}
            readings = row["readings"] if isinstance(row["readings"], list) else []
            require(SENSE_ID.fullmatch(row["sense_id"]) and readings, f"sense_row_malformed:{card_id}")
            others = own - {row["sense_id"]}
            require(lineage[row["state"]] and {*parts, *filter(None, [whole])} <= others, f"sense_lineage:{card_id}")
            for _ in rows:
                whole = merged.get(whole)
            require(not whole, f"sense_lineage:{card_id}")
            parents = {reading["parent_sense_id"] for reading in readings} - {None}
            require(parents <= others, f"sense_parent_unknown:{card_id}")
            require(all(reading["article"] in articles for reading in readings), f"sense_row_malformed:{card_id}")


def meanings(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Each meaning of a compiled record: its article with the evidence, its place, text, restrictions and quotations."""

    def article(own: dict[str, Any], prefix: str) -> tuple[str, dict[str, Any]]:
        keys = ("source", "id", "sha256", "partition", "printed")
        table, row, sha, partition, printed = (own.get(prefix + key) for key in keys)
        # A source that prints no article heading is known only by its unchanged text.
        printed = printed or {"own": 0, "candidates": [article_evidence(f"{sha} {partition}", None, None, None, None)]}
        # The label of a partition repeats the homonym number; only the part inside the article is compared.
        part = re.search(r"(?:^|:)(s\d.*)", str(partition or ""))
        evidence = {"table": table, "row": row, "part": part and part.group(1), **printed}
        return digest(evidence)[:16], evidence

    own = article((record.get("identity") or {}).get("dictionary") or {}, "")
    out = []
    for sense in record.get("senses") or []:
        # A «Док. до X» meaning was read from the partner verb's article, not from the card's own.
        ref, evidence = article(sense["partner_ref"], "target_") if sense.get("partner_ref") else own
        only = [name for name in ("singular_only", "plural_only") if sense.get(name)]
        out.append(
            {
                "article": ref,
                "evidence": evidence,
                "locator": sense.get("definition_locator"),
                "number": str(sense.get("number")),
                "definition_sha256": text_sha256(normal(sense["definition"])) if sense.get("definition") else None,
                "limits": [normal(sense.get("qualifier") or ""), *only],
                "quotes": sense.get("quotes") or [],
            }
        )
    at = {(unit["article"], unit["number"]): i for i, unit in enumerate(out)}
    for unit in out:
        unit["sub"] = "." in unit["number"]
        unit["above"] = at.get((unit["article"], unit["number"].split(".")[0])) if unit["sub"] else None
    return out


def parents_first(units: list[dict[str, Any]]) -> list[int]:
    """The order of the dictionary, but never a submeaning before its parent."""
    return sorted(range(len(units)), key=lambda i: (max(i, units[i]["above"] or 0), units[i]["sub"]))


def another_article(old: dict[str, Any], new: dict[str, Any]) -> str | None:
    """Why `new` is not proven to be the article `old`; None when it is.

    An article whose text and homonym number did not change is known by its text, if no other article prints the
    same. All the others of both readings are decided together: each may fit at most one, and when articles are left
    over on both sides nothing is decided. Definitions are no evidence here, because two homonyms can share one.
    """

    def fits(a: dict[str, Any], b: dict[str, Any]) -> bool:
        return bool(a["head"]) and all(a[name] == b[name] for name in ("key", "head", "header"))

    if old == new:
        return None
    if old["table"] != new["table"]:
        return "dictionary_changed"
    before, after = old["candidates"], new["candidates"]
    mine, yours = before[old["own"]], after[new["own"]]
    texts = [Counter(a["sha256"] for a in side) for side in (before, after)]
    same = {
        a["sha256"]
        for a in before
        for b in after
        if all(a[name] == b[name] for name in ("sha256", "homonym", "key"))
        and texts[0][a["sha256"]] == texts[1][a["sha256"]] == 1
    }
    if mine["sha256"] in same or yours["sha256"] in same:
        return None if mine["sha256"] == yours["sha256"] else "another_homonym"
    before, after = ([a for a in side if a["sha256"] not in same] for side in (before, after))
    if not fits(mine, yours):
        changed = mine["key"] != yours["key"] and "source_key_changed"
        return changed or (
            "headword_changed" if not mine["head"] or mine["head"] != yours["head"] else "article_header_changed"
        )
    fitting = [[sum(fits(a, b) for b in after) for a in before], [sum(fits(a, b) for a in before) for b in after]]
    unread = any(not a["head"] for a in before + after)
    if unread or max(map(max, fitting)) > 1 or all(0 in side for side in fitting):
        return "homonyms_open"
    return None


def compare(
    registry: dict[str, Any], rows: list[dict[str, Any]], units: list[dict[str, Any]]
) -> tuple[list[Outcome], dict[str, str]]:
    """Compare a card's registered meanings with a new reading.

    Returns `(ws_, None)` or `(None, reason)` for each new meaning, and the reason for each active number that the
    reading does not prove. Only `not_allocated` may receive a new number.
    """
    merged = {row["sense_id"]: row.get("merged_into") for row in rows}
    latest = {row["sense_id"]: row["readings"][-1] for row in rows if row["state"] == "active"}
    earlier = {reading["definition_sha256"] for row in rows for reading in row["readings"]}
    with_text: dict[str | None, list[str]] = {}
    for ws, old in latest.items():
        with_text.setdefault(old["definition_sha256"], []).append(ws)
    texts = Counter(unit["definition_sha256"] for unit in units)
    places = Counter((unit["article"], unit["number"]) for unit in units)
    # A quotation that moved to a meaning that the card did not have last shows that the old one was divided, though
    # its text stayed.
    moved = {quote for unit in units if unit["definition_sha256"] not in with_text for quote in unit["quotes"]}
    divided = {ws for ws, old in latest.items() if old["definition_sha256"] in texts and moved & {*old["quotes"]}}
    verdicts: dict[tuple[str, str], tuple[str | None, bool]] = {}

    def article(ws: str, unit: dict[str, Any]) -> tuple[str | None, bool]:
        """Why the unit's article is not proven to be the one of `ws`, and whether its text is unchanged."""
        pair = (latest[ws]["article"], unit["article"])
        if pair not in verdicts:
            was, now = registry["articles"][pair[0]], unit["evidence"]
            mine, yours = (side["candidates"][side["own"]]["sha256"] for side in (was, now))
            verdicts[pair] = another_article(was, now), mine == yours
        return verdicts[pair]

    def settle(unit: dict[str, Any]) -> Outcome:
        text = unit["definition_sha256"]
        parent, no_parent = out[unit["above"]] if unit["above"] is not None else (None, None)
        found = with_text.get(text, [])
        if text is None:
            return None, "definition_missing"
        if len(found) > 1 or texts[text] > 1:
            # Only in an unchanged article does the printed number show which of two equal texts is meant, and only
            # when the card does not show that one meaning twice, as two references to a partner verb can.
            found = [ws for ws in found if latest[ws]["number"] == unit["number"] and article(ws, unit) == (None, True)]
            if len(found) != 1 or places[unit["article"], unit["number"]] > 1:
                return None, "two_candidates"
        if not found:
            if text in earlier:
                return None, "text_of_an_earlier_reading"
            return None, UNALLOCATED if no_parent in (None, UNALLOCATED) else "parent_held"
        ws, old = found[0], latest[found[0]]
        old_parent = old["parent_sense_id"]
        while old_parent and merged[old_parent]:
            old_parent = merged[old_parent]
        other, unchanged = article(ws, unit)
        refused = {
            other: other,
            "partition_changed": registry["articles"][old["article"]]["part"] != unit["evidence"]["part"],
            "restriction_changed": old["limits"] != unit["limits"],
            "split_suspected": ws in divided,
            "parent_held": unit["above"] is not None and parent is None,
            "parent_changed": unit["sub"] != ("." in old["number"]) or old_parent != parent,
            "parent_unknown": unit["sub"] and unit["above"] is None and not unchanged,
        }
        reason = next((name for name, holds in refused.items() if holds), None)
        return (None, reason) if reason else (ws, None)

    # Main meanings first: a submeaning is known only under a known parent.
    out: list[Outcome] = [(None, None)] * len(units)
    for i in parents_first(units):
        out[i] = settle(units[i])
    known = {ws for ws, _ in out}
    if missing := latest.keys() - known:
        # A new text gets a number only when every known meaning was found. Beside a text that disappeared it may be
        # a correction, a part or a merger of it; beside a held one it may come from the wrong article.
        gone = any(latest[ws]["definition_sha256"] not in texts for ws in missing)
        beside = "changed_or_split" if gone else "beside_a_held_meaning"
        out = [(ws, beside if reason == UNALLOCATED else reason) for ws, reason in out]
    held = {unit["definition_sha256"]: reason for unit, (_, reason) in zip(units, out, strict=True) if reason}
    unproven = any(unit["definition_sha256"] not in earlier for unit in units)
    lost = {
        ws: held.get(latest[ws]["definition_sha256"]) or ("changed_or_split" if unproven else "text_gone")
        for ws in latest.keys() - known
    }
    return out, lost


def attach(registry: dict[str, Any] | None, record: dict[str, Any]) -> None:
    """Write `lasting` beside each local `sense_id`: the `ws_` number or the reason, its parent, place and hash."""
    units = meanings(record)
    rows = (registry or empty())["cards"].get(record["card_id"]) or []
    parents = {row["sense_id"]: row["readings"][-1]["parent_sense_id"] for row in rows}
    outcomes: list[Outcome] = [(None, "registry_missing")] * len(units)
    if registry is not None:
        outcomes, _ = compare(registry, rows, units)
    for sense, unit, (ws, reason) in zip(record.get("senses") or [], units, outcomes, strict=True):
        place = {key: unit[key] for key in ("locator", "definition_sha256")}
        sense["lasting"] = {"sense_id": ws, "reason": reason, "parent_sense_id": parents.get(ws or ""), **place}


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
    outcomes, lost = compare(registry, list(rows.values()), meanings(record))
    for sense, (found, _) in zip(record["senses"], outcomes, strict=True):
        if found == ws:
            return {"lasting_id": ws, "sense_id": sense["sense_id"], "reason": None}
    return held(lost[ws], ws)


def update(
    registry: dict[str, Any],
    records: Iterable[dict[str, Any]],
    decisions: Collection[dict[str, Any]] = (),
    *,
    choose: Callable[[], str] | None = None,
    occupied: Collection[str] = (),
) -> dict[str, Any]:
    """The allocation step for many cards: a new registry with the decisions applied, proven places appended and new
    meanings numbered. `registry` itself stays as it was, and a refusal leaves nothing half done.

    Of what is recorded, only the state of a meaning that a decision closes may change. Running it again on the same
    reading changes nothing.
    """
    out = {
        **registry,
        **{name: dict(registry[name]) for name in ("articles", "cards")},
        "events": [*registry["events"]],
    }
    used = set(occupied) | {row["sense_id"] for card in out["cards"].values() for row in card}
    waiting: dict[str, list[dict[str, Any]]] = {}
    for decision in decisions:
        waiting.setdefault(decision["card_id"], []).append(decision)
    for record in records:
        settled = waiting.pop(record["card_id"], [])
        _update_card(out, record, settled, used, choose)
    require(not waiting, "sense_decision_for_unread_card:" + ",".join(sorted(waiting)))
    return out


def _update_card(
    out: dict[str, Any],
    record: dict[str, Any],
    decisions: list[dict[str, Any]],
    used: set[str],
    choose: Callable[[], str] | None,
) -> None:
    card_id, units = record["card_id"], meanings(record)
    rows = [{**row, "readings": [*row["readings"]]} for row in out["cards"].get(card_id, [])]
    build = "a1-v9-senses@sha256:" + digest(
        [card_id, [{key: unit[key] for key in READING} for unit in units], decisions]
    )
    numbers: list[str | None] = []

    def event(kind: str, sources: list[str], targets: list[str], **proof: Any) -> None:
        number = f"a1v9_{len(out['events']) + 1:04d}"
        place = {"event_id": number, "kind": kind, "build_id": build, "card_id": card_id}
        out["events"].append({**place, "from": sources, "to": targets, **proof})

    def read(ws: str, i: int) -> bool:
        """Append the present place of a meaning; False when it is already the last one."""
        unit, numbers[i] = units[i], ws
        parent = numbers[unit["above"]] if unit["above"] is not None else None
        require(parent or unit["above"] is None, f"sense_parent_without_number:{card_id}")
        reading = {**{key: unit[key] for key in READING}, "parent_sense_id": parent}
        readings = next(row["readings"] for row in rows if row["sense_id"] == ws)
        if readings and readings[-1] == reading:
            return False
        out["articles"].setdefault(unit["article"], unit["evidence"])
        readings.append(reading)
        return True

    def mint(i: int) -> str:
        ws = choose() if choose else "ws_" + "".join(secrets.choice(ALPHABET) for _ in range(12))
        require(SENSE_ID.fullmatch(ws) and ws not in used, "sense_id_reused")
        used.add(ws)
        rows.append({"sense_id": ws, "state": "active", "readings": []})
        read(ws, i)
        return ws

    for decision in decisions:
        numbers[:] = [ws for ws, _ in compare(out, rows, units)[0]]
        kind, proof = decision["kind"], {k: decision.get(k) for k in ("evidence", "decided_by")}
        sources = {r["sense_id"]: r for r in rows if r["sense_id"] in decision["from"] and r["state"] == "active"}
        places = [(want["definition_sha256"], want["locator"]) for want in decision.get("to") or []]
        targets = [i for i in parents_first(units) if (units[i]["definition_sha256"], units[i]["locator"]) in places]
        require(kind in DECISIONS and all(proof.values()), f"sense_decision_malformed:{card_id}")
        n_from, n_to, more_from, more_to = DECISIONS[kind]
        require(len(sources) == len(decision["from"]), f"sense_decision_not_active:{card_id}")
        require(
            len(targets) == len(places)
            and all(text for text, _ in places)
            and (len(sources) == n_from or (more_from and len(sources) > n_from))
            and (len(targets) == n_to or (more_to and len(targets) > n_to)),
            f"sense_decision_does_not_fit_reading:{card_id}",
        )
        taken = {numbers[i] for i in targets} - {None, *sources}
        require(not taken, f"sense_decision_takes_another_meaning:{card_id}")
        kept = [decision["into"]] if kind == "sense_merge" else list(sources)
        require(set(kept) <= set(sources), f"sense_decision_survivor:{card_id}")
        if kind == "sense_add":
            kept = [mint(i) for i in targets]
        elif kind == "sense_split":
            sources[kept[0]].update(state="split", split_into=(kept := [mint(i) for i in targets]))
        elif kind == "sense_retire":
            sources[kept[0]]["state"], kept = "retired", []
        else:
            require(read(kept[0], targets[0]) or kind == "sense_merge", f"sense_decision_repeated:{card_id}")
            for ws, row in sources.items():
                if ws not in kept:
                    row.update(state="redirected", merged_into=kept[0])
        event(kind, list(sources), kept, **proof)

    outcomes, _ = compare(out, rows, units)
    numbers[:] = [ws for ws, _ in outcomes]
    minted = []
    for i in parents_first(units):
        ws, reason = outcomes[i]
        if ws:
            read(ws, i)
        elif reason == UNALLOCATED:
            minted.append(mint(i))
    if minted:
        event("sense_mint", [], minted, evidence="articles " + ", ".join(sorted({u["article"] for u in units})))
    if rows:
        out["cards"][card_id] = rows


def finished_cards(build: Path) -> list[dict[str, Any]]:
    """The finished cards of one `a1_v9 build` directory: those it compiled and does not list as waiting."""
    cards, waiting = (
        [json.loads(line) for line in (build / name).read_text(encoding="utf-8").split("\n") if line]
        for name in ("cards.jsonl", "waiting.jsonl")
    )
    waits = {row["card_id"] for row in waiting}
    return [card for card in cards if card["card_id"] not in waits]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.atlas.a1_v9.sense_identity",
        description="Give the meanings of all finished A1 v9 cards of one build their lasting ws_ numbers.\n"
        "Use it after a build with new cards or a changed dictionary; a normal build only reads the registry.",
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.atlas.a1_v9 build --out build/a1\n"
        "  .venv/bin/python -m scripts.atlas.a1_v9.sense_identity --build build/a1\n"
        "  .venv/bin/python -m scripts.atlas.a1_v9.sense_identity --build build/a1 --decisions d.json --write\n\n"
        f"Outputs: counts as JSON and one line per held meaning on stdout; with --write also {REGISTRY}.\n"
        "Exit codes: 0 success, held meanings included; 2 refusal (stderr `refused: <reason>`).\n"
        "Related: docs/atlas/word-cards/identity.md section 8.1, #15282.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--build", required=True, type=Path, help="output directory of `a1_v9 build`")
    parser.add_argument("--card", action="append", default=[], help="limit to a card ID (repeatable; default: all)")
    parser.add_argument("--decisions", type=Path, help="JSON list of recorded decisions (default: none)")
    parser.add_argument("--write", action="store_true", help="write the registry (default: only show the result)")
    args = parser.parse_args(argv)
    from .compiler import ROOT

    try:
        cards = [card for card in finished_cards(args.build) if not args.card or card["card_id"] in args.card]
        missing = set(args.card) - {card["card_id"] for card in cards}
        require(not missing, "card_not_finished:" + ",".join(sorted(missing)))
        decisions = json.loads(args.decisions.read_text(encoding="utf-8")) if args.decisions else []
        others = [path for path in (ROOT / IDENTITY_DIR).glob("*.json") if path.name != Path(REGISTRY).name]
        before = load(ROOT) or empty()
        given = {ws for path in others for ws in SENSE_ID.findall(path.read_text(encoding="utf-8"))}
        after = update(before, cards, decisions, occupied=given)
        check(after)
        held = []
        for card in cards:
            attach(after, card)
            held += [(card, sense) for sense in card["senses"] if not sense["lasting"]["sense_id"]]
        counts = {
            "cards": len(cards),
            "meanings": sum(len(card["senses"]) for card in cards),
            "new_numbers": sum(map(len, after["cards"].values())) - sum(map(len, before["cards"].values())),
            "held": dict(Counter(sense["lasting"]["reason"] for _, sense in held)),
            "changed": after != before,
        }
        print(json.dumps(counts, ensure_ascii=False))
        for card, sense in held:
            print(card["card_id"], card["headword"], sense["sense_id"], "held:" + sense["lasting"]["reason"])
        if args.write and after != before:
            save(ROOT, after)
        return 0
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        # `Refusal` is a ValueError with a typed reason; the rest is a build or decisions file of another shape.
        print(f"refused: {exc if isinstance(exc, Refusal) else 'input_malformed'}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
