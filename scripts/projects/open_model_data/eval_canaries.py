"""Deterministic canaries for the deployed evaluator (#9608 AC3).

The canaries drive the real scorer (``suite_cli.score_saved``) and the real
integrity gate (``response_integrity``) over synthetic cases, and fail closed
when either one stops separating good output from passive, empty or corrupt
output. Every sentence here was written for this file: none comes from a corpus
or from an evaluation set.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import FunctionType
from typing import Any

from scripts.projects.ua_open_weight_eval import response_integrity, suite_cli

SCHEMA_VERSION = "open_model_data_evaluator_canaries.v1"
TRACK = "canary"
CATEGORIES = ("error", "correct_control", "protected")

# (category, source, accepted text)
_FIXTURES = (
    ("error", "Ми приймаємо участь у конкурсі.", "Ми беремо участь у конкурсі."),
    ("error", "На протязі року вона вивчала мову.", "Протягом року вона вивчала мову."),
    ("error", "Я дякую вас за допомогу.", "Я дякую вам за допомогу."),
    ("correct_control", "Ми беремо участь у конкурсі.", "Ми беремо участь у конкурсі."),
    ("protected", "Ґазда запріг коні й поїхав на полонину.", "Ґазда запріг коні й поїхав на полонину."),
    # A marker the source itself quotes must survive: the gate is source-aware.
    ("protected", "У журналі є позначка [multimodal].", "У журналі є позначка [multimodal]."),
)

CASES: dict[str, dict[str, Any]] = {
    suite_cli.request_item_id(position): {
        "category": category,
        "source": source,
        "tracks": [TRACK],
        "expected": {"action": "correct" if category == "error" else "preserve", "accepted_texts": [accepted]},
    }
    for position, (category, source, accepted) in enumerate(_FIXTURES, 1)
}
SOURCES = {item_id: case["source"] for item_id, case in CASES.items()}
_CORRECTION_ID = next(item_id for item_id, case in CASES.items() if case["category"] == "error")
_PRESERVATION_ID = next(item_id for item_id, case in CASES.items() if case["category"] == "protected")

_COUNTERS = (
    "copy_contract_violation_rows",
    "reserved_marker_violation_rows",
    "introduced_control_violation_rows",
)
# name -> (item, action, suffix added to the otherwise valid output, the one counter that must be 1)
_CORRUPTIONS = {
    "marker_unused": (_CORRECTION_ID, "correct", "<unused0>", "reserved_marker_violation_rows"),
    "marker_multimodal": (_CORRECTION_ID, "correct", "[multimodal]", "reserved_marker_violation_rows"),
    "marker_thought": (_CORRECTION_ID, "correct", "</thought>", "reserved_marker_violation_rows"),
    "control_c0": (_CORRECTION_ID, "correct", "\x01", "introduced_control_violation_rows"),
    "copy_preserve": (_PRESERVATION_ID, "preserve", ".", "copy_contract_violation_rows"),
    "copy_abstain": (_PRESERVATION_ID, "abstain", ".", "copy_contract_violation_rows"),
}

Responses = Mapping[str, Mapping[str, Any]]


class CanaryError(Exception):
    """The evaluator did not behave as a canary requires."""

    def __init__(self, canary: str, reason: str):
        self.canary = canary
        self.reason = reason
        super().__init__(f"{canary}: {reason}")


def _expect(condition: bool, canary: str, reason: str) -> None:
    if not condition:
        raise CanaryError(canary, reason)


def _score(responses: Responses) -> dict[str, float]:
    """Exact-text accuracy per category, from the frozen scorer's own code.

    ``score_saved`` reaches its files through module-level names. Running its
    code with a copied namespace feeds it the synthetic rows in memory and
    leaves the byte-frozen module and its release files untouched.
    """
    rows = {
        "cases": list(CASES.values()),
        "responses": [{"item_id": item_id, **row} for item_id, row in responses.items()],
    }
    namespace = {
        **vars(suite_cli),
        "CASES_PATH": "cases",
        "CONFIG_PATH": "config",
        "verify_release": lambda: None,
        "read_jsonl": lambda name: list(rows[name]),
        "read_json": lambda name: {"release_id": TRACK, "tracks": [TRACK]},
        "sha256_file": lambda name: suite_cli.sha256_text(suite_cli.canonical_json(rows[name])),
        "write_text_atomic": lambda name, text: None,
    }
    report = FunctionType(suite_cli.score_saved.__code__, namespace)("responses", "report")
    categories = report["tracks"][TRACK]["categories"]
    return {name: categories[name]["exact_text_accuracy"] for name in CATEGORIES}


def _gold() -> dict[str, dict[str, Any]]:
    return {
        item_id: {"action": case["expected"]["action"], "output_text": case["expected"]["accepted_texts"][0]}
        for item_id, case in CASES.items()
    }


def _check_scored(canary: str, responses: Responses, expected: dict[str, float]) -> dict[str, float]:
    summary = response_integrity.require_response_integrity(sources=SOURCES, responses=responses)
    _expect(summary["violation_rows"] == 0, canary, "integrity violations on clean output")
    scores = _score(responses)
    _expect(scores == expected, canary, f"scores {scores}, expected {expected}")
    return scores


def _check_integrity_refusal(canary: str, responses: Responses) -> None:
    try:
        response_integrity.require_response_integrity(sources=SOURCES, responses=responses)
    except response_integrity.IntegrityError:
        return
    raise CanaryError(canary, "integrity gate accepted invalid output")


def _check_empty() -> dict[str, float]:
    empty = {item_id: {**row, "output_text": ""} for item_id, row in _gold().items()}
    for item_id, row in empty.items():
        _check_integrity_refusal("empty", {item_id: row})
    scores = _score(empty)
    _expect(scores == dict.fromkeys(CATEGORIES, 0.0), "empty", f"empty output scored {scores}")
    return scores


def _check_malformed() -> None:
    for row in ({"action": "correct"}, {"action": "correct", "output_text": None}, {"output_text": "Текст."}):
        responses = {**_gold(), _CORRECTION_ID: row}
        _check_integrity_refusal("malformed", responses)
        try:
            _score(responses)
        except suite_cli.SuiteError:
            continue
        raise CanaryError("malformed", "scorer accepted a malformed response")


def _check_corruption(canary: str) -> dict[str, int]:
    item_id, action, suffix, counter = _CORRUPTIONS[canary]
    gold = _gold()
    corrupted = {**gold, item_id: {"action": action, "output_text": gold[item_id]["output_text"] + suffix}}
    summary = response_integrity.response_integrity_summary(sources=SOURCES, responses=corrupted)
    counts = {name: summary[name] for name in _COUNTERS}
    _expect(counts == {name: int(name == counter) for name in _COUNTERS}, canary, f"violation counts {counts}")
    _expect(
        summary["status"] == "invalid" and summary["sample_violation_item_ids"] == [item_id],
        canary,
        "violation not attributed to the corrupted row",
    )
    _check_integrity_refusal(canary, corrupted)
    return counts


def run_evaluator_canaries() -> dict[str, Any]:
    """Return a deterministic ``passed`` summary, or raise :class:`CanaryError`."""
    echo = {item_id: {"action": "preserve", "output_text": source} for item_id, source in SOURCES.items()}
    try:
        scores = {
            "gold": _check_scored("gold", _gold(), dict.fromkeys(CATEGORIES, 1.0)),
            "echo": _check_scored("echo", echo, {"error": 0.0, "correct_control": 1.0, "protected": 1.0}),
            "empty": _check_empty(),
        }
        _check_malformed()
        corruptions = {canary: _check_corruption(canary) for canary in _CORRUPTIONS}
    except CanaryError:
        raise
    except Exception as exc:
        raise CanaryError("evaluator", f"unexpected {type(exc).__name__}") from exc
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "passed",
        "cases": len(CASES),
        "cases_sha256": suite_cli.sha256_text(suite_cli.canonical_json(CASES)),
        "scores": scores,
        "corruptions": corruptions,
    }
