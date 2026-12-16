"""Build every A1 plan 4.1 word card in one isolated run (`python -m scripts.atlas.a1_v9 build`).

Each row in `registry/atlas/a1-v9/words.json` is compiled independently so a `Refusal`,
hold, blocker, or unexpected exception concerns that word alone. Approved decisions from
`registry/atlas/a1-v9/decisions/*.json` fill `views.a1.sense_id` and run `examples.admit`.
Outputs: `cards.jsonl`, `waiting.jsonl`, `summary.json`, and `index.html`.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from .decisions import DECISIONS_DIR, apply_decision, load_decisions
from .paradigm import AuxForms, is_clean
from .preview import render_browse_page
from .sources import Refusal, canonical
from .words import PILOT, WORDS_FILE, normalize_key

SUMMARY_SCHEMA = "a1-v9-build-summary.v1"
LESSON_PART_RE = re.compile(r"^(\d+)(?:-(\d+))?$")


def parse_lesson_spec(spec: str) -> set[int]:
    """Parse `'1-8'` or `'1-3,7,10-12'` into a set of 1-based lesson numbers."""
    lessons: set[int] = set()
    for part in (spec or "").split(","):
        token = part.strip()
        if not token:
            continue
        match = LESSON_PART_RE.fullmatch(token)
        if not match:
            raise Refusal(f"invalid_lessons_spec:{spec}")
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) is not None else start
        if start < 1 or end < start:
            raise Refusal(f"invalid_lessons_spec:{spec}")
        lessons.update(range(start, end + 1))
    if not lessons:
        raise Refusal(f"invalid_lessons_spec:{spec}")
    return lessons


def filter_words(
    rows: list[dict[str, Any]],
    *,
    lessons: set[int] | None = None,
    words: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Filter word-list rows by lesson set and/or word/card_id list."""
    selected = list(rows)
    if lessons is not None:
        selected = [row for row in selected if row.get("lesson") in lessons]
    if words:
        wanted_keys = {normalize_key(w) for w in words if w.strip()}
        wanted_raw = {w.strip() for w in words if w.strip()}
        selected = [
            row for row in selected if normalize_key(row["word"]) in wanted_keys or row["card_id"] in wanted_raw
        ]
    return selected


def evaluate_card(record: dict[str, Any], decision_outcome: dict[str, Any]) -> tuple[bool, list[str]]:
    """Return `(is_finished, waiting_reasons)` for one compiled card.

    Finished means: publication status `ready`, a chosen sense approved by another model
    family (`views.a1.sense_id` filled and verified), and at least one admitted example.
    """
    pub = record["publication"]
    sense_id = (record.get("views") or {}).get("a1", {}).get("sense_id")
    has_sense = bool(decision_outcome.get("sense_approved") and sense_id)
    has_admitted_example = any(ex.get("state") == "admitted" for ex in record.get("examples") or [])
    if pub["status"] == "ready" and has_sense and has_admitted_example:
        return True, []

    reasons: list[str] = []

    def add(code: str) -> None:
        if code and code not in reasons:
            reasons.append(code)

    for code in pub.get("blockers") or []:
        add(code)
    for code in pub.get("holds") or []:
        add(code)
    for code in decision_outcome.get("reasons") or []:
        add(code)
    if not has_sense:
        add("sense_not_chosen")
    if not has_admitted_example:
        has_example_reason = any(r.startswith(("example_", "decision_example_", "decision_passage_")) for r in reasons)
        if not has_example_reason:
            example_notices = [
                n
                for n in pub.get("notices") or []
                if n.startswith("example_") and n != "example_candidate_pending_admission"
            ]
            if example_notices:
                for note in example_notices:
                    add(note)
            else:
                add("example_unavailable")
    return False, reasons


def _uncompiled_reasons(row: dict[str, Any]) -> list[str]:
    if row.get("reason"):
        return [str(row["reason"])]
    kind = row.get("kind")
    if kind == "phrase":
        return ["phrase_no_vesum_entry"]
    if kind == "name":
        return ["proper_name_no_vesum_entry"]
    return ["no_vesum_entry"]


def _pilot_homonym_maps(root: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    pilot_path = root / PILOT
    if not pilot_path.exists():
        return {}, {}
    pilot = json.loads(pilot_path.read_text())
    homonym_decisions = pilot.get("homonym_decisions") or {}
    a1_homonyms: dict[str, dict[str, Any]] = {}
    for word_id, group in (pilot.get("homonym_cards") or {}).items():
        for card in group.get("cards") or []:
            if card.get("a1_view"):
                a1_homonyms[word_id] = {**card, "decided_by": group.get("decided_by", "")}
                break
    return homonym_decisions, a1_homonyms


def build_course(
    root: Path,
    readers: Any,
    out_dir: Path,
    *,
    lessons: set[int] | None = None,
    words: list[str] | None = None,
    words_path: Path | None = None,
    decisions_dir: Path | None = None,
    compile_fn: Any = None,
    admit_fn: Any = None,
) -> dict[str, Any]:
    """Compile every selected A1 word independently and write `cards.jsonl`, `waiting.jsonl`,
    `summary.json`, and `index.html` into `out_dir`."""
    using_default_compiler = compile_fn is None
    if compile_fn is None:
        from .compiler import compile_card

        compile_fn = compile_card
    w_path = words_path or (root / WORDS_FILE)
    if not w_path.exists():
        raise Refusal(f"words_list_missing:{w_path}")
    words_doc = json.loads(w_path.read_text())
    all_rows: list[dict[str, Any]] = words_doc["rows"]
    selected_rows = filter_words(all_rows, lessons=lessons, words=words)

    d_dir = decisions_dir or (root / DECISIONS_DIR)
    decisions_by_card, decision_files = load_decisions(d_dir)
    homonym_decisions, a1_homonyms = _pilot_homonym_maps(root)

    # Map lemma spelling -> card_id across the word list so aspect partners can cross-link.
    selection_ids: dict[str, str] = {}
    for row in all_rows:
        if row.get("entry") is not None and row.get("word_id"):
            selection_ids.setdefault(row["word"], row["card_id"])
    for row in all_rows:
        if row.get("entry") is not None:
            selection_ids.setdefault(row["word"], row["card_id"])

    aux: Any = None
    aux_checked = False
    aux_error: str | None = None

    def get_aux() -> Any:
        nonlocal aux, aux_checked, aux_error
        if not aux_checked:
            aux_checked = True
            try:
                aux = AuxForms(readers)
            except Exception as exc:  # isolated so non-verb words still compile
                aux_error = f"{type(exc).__name__}:{exc}"
        if aux is None and aux_error:
            raise Refusal(f"aux_unavailable:{aux_error}")
        return aux

    compiled_cards: list[dict[str, Any]] = []
    waiting_rows: list[dict[str, Any]] = []
    lessons_by_card: dict[str, int | None] = {}
    finished_ids: set[str] = set()

    for row in selected_rows:
        card_id = row["card_id"]
        lesson = row.get("lesson")
        lessons_by_card[card_id] = lesson

        if row.get("entry") is None:
            waiting_rows.append(
                {
                    "card_id": card_id,
                    "word": row["word"],
                    "pos": row.get("pos"),
                    "kind": row.get("kind", "word"),
                    "lesson": lesson,
                    "entry": None,
                    "status": "uncompiled",
                    "reasons": _uncompiled_reasons(row),
                }
            )
            continue

        selection = {
            "word_id": row.get("word_id") or card_id,
            "card_id": card_id,
            "text": row["word"],
            "pos": row.get("pos"),
            "entry": {"entry_id": int(row["entry"]), "source": "vesum"},
        }
        word_id = row.get("word_id")
        homonym = a1_homonyms.get(word_id) if word_id else None
        h_decisions = homonym_decisions if (homonym is None and word_id in homonym_decisions) else None

        try:
            card_aux = get_aux() if (using_default_compiler and row.get("pos") in (None, "verb")) else None
            record = compile_fn(
                selection,
                readers,
                card_aux,
                selection_ids,
                h_decisions,
                homonym,
                None,
            )
        except Refusal as refusal:
            reason = (
                "proper_name_excluded"
                if row.get("kind") == "name" and "vesum_citation_form_missing" in str(refusal)
                else f"refusal:{refusal}"
            )
            waiting_rows.append(
                {
                    "card_id": card_id,
                    "word": row["word"],
                    "pos": row.get("pos"),
                    "kind": row.get("kind", "word"),
                    "lesson": lesson,
                    "entry": int(row["entry"]),
                    "status": "refused",
                    "reasons": [reason],
                }
            )
            continue
        except Exception as exc:  # isolate per-word compiler failure
            waiting_rows.append(
                {
                    "card_id": card_id,
                    "word": row["word"],
                    "pos": row.get("pos"),
                    "kind": row.get("kind", "word"),
                    "lesson": lesson,
                    "entry": int(row["entry"]),
                    "status": "error",
                    "reasons": [f"error:{type(exc).__name__}:{exc}"],
                }
            )
            continue

        record.setdefault("views", {}).setdefault("a1", {"sense_id": None})["lesson"] = lesson
        own_forms = {
            f["form"].lower()
            for eid in record.get("identity", {}).get("vesum_entry_ids") or []
            for f in readers.entry_forms(eid)
            if is_clean(f["tags"])
        }
        decision_outcome = apply_decision(record, decisions_by_card.get(card_id), readers, own_forms, admit_fn=admit_fn)
        is_finished, reasons = evaluate_card(record, decision_outcome)
        compiled_cards.append(record)
        if is_finished:
            finished_ids.add(card_id)
        else:
            waiting_rows.append(
                {
                    "card_id": card_id,
                    "word": record["headword"],
                    "pos": record["grammar"]["pos"],
                    "kind": row.get("kind", "word"),
                    "lesson": lesson,
                    "entry": int(row["entry"]),
                    "status": record["publication"]["status"],
                    "reasons": reasons,
                }
            )

    reason_counts: Counter[str] = Counter()
    for item in waiting_rows:
        for reason in item["reasons"]:
            reason_counts[reason] += 1

    summary: dict[str, Any] = {
        "schema": SUMMARY_SCHEMA,
        "total": len(selected_rows),
        "compiled": len(compiled_cards),
        "finished": len(finished_ids),
        "waiting": len(waiting_rows),
        "reasons": dict(sorted(reason_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "pins": readers.pins(),
        "decisions": {
            "files": decision_files,
            "cards": len(decisions_by_card),
        },
        "filters": {
            "lessons": sorted(lessons) if lessons is not None else None,
            "words": list(words or []),
        },
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "cards.jsonl").write_bytes(b"".join(canonical(c) + b"\n" for c in compiled_cards))
    (out_dir / "waiting.jsonl").write_bytes(b"".join(canonical(w) + b"\n" for w in waiting_rows))
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    html = render_browse_page(
        compiled_cards,
        waiting_rows,
        summary,
        lessons=lessons_by_card,
        finished_ids=finished_ids,
    )
    (out_dir / "index.html").write_text(html)
    return summary
