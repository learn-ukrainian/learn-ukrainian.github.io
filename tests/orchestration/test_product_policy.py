"""Product admission policy (#12680, AC-01): stub and real policy agree; no policy refuses.

The stub takes content agent types and learner paths from machinery. The v2 seat
ceiling (CLAUDE-UK-REVIEW-1129) and the v1 receipt floors supply review seats and
receipts. The equivalence cases check that the real policy makes the same decisions
as the stub.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest
from lu_machinery.lib import rules_core
from lu_machinery.orchestration import dispatch_admission, product_policy
from lu_machinery.review import reviewer_resolver, second_seat, ukrainian_seats

REAL = product_policy.default_policy_path()
POLICY_NAME = Path(product_policy.POLICY_REL_V2).name


def _stub_document() -> dict:
    # The v2 safety envelope (product_policy): the v1 seats plus native Claude Opus, receipts as in v1.
    document = {
        "schema": product_policy.SCHEMA,
        "schema_version": product_policy.SCHEMA_VERSION_V2,
        "origin": product_policy.POLICY_REL_V2,
        "seats": {
            "content_agent_types": sorted(rules_core.CONTENT_AGENT_TYPES),
            "ukrainian_content_families": sorted(product_policy._V1_UKRAINIAN_CONTENT_FAMILY_CEILING),
            "ukrainian_review_seats": [
                asdict(seat) for seat in sorted(product_policy._V2_REVIEW_SEAT_CEILING, key=lambda seat: seat.route)
            ],
        },
        "receipts": {
            "learner_payload_paths": list(reviewer_resolver.UKRAINIAN_CONTENT_PATHS),
            "review_receipts_by_author_family": {
                author: sorted(families) for author, families in sorted(product_policy._V1_RECEIPTS_BY_AUTHOR_FLOOR.items())
            },
            "review_receipts_default": sorted(product_policy._V1_RECEIPTS_DEFAULT_FLOOR),
        },
    }
    document["content_sha256"] = product_policy.canonical_digest(document)
    return document


def _write(directory: Path, document: dict) -> Path:
    path = directory / POLICY_NAME
    path.write_text(json.dumps(document, indent=2), encoding="utf-8")
    return path


@pytest.fixture(params=["stub", "real"])
def policy(request, tmp_path: Path) -> product_policy.ProductPolicy:
    if request.param == "real":
        return product_policy.load_policy(REAL)
    return product_policy.load_policy(_write(tmp_path, _stub_document()))


LOOKALIKE = "lookalike"
NOT_CANONICAL = "not-canonical"
INVALID = "invalid-input"
QUORUM = "installed-quorum"

# (case id, changes, expected): True/False, or the refusal kind.
CHANGE_CASES = [
    # metadata beside learner content
    ("status-json", ["curriculum/l2-uk-en/a1/status/my-family.json"], True),
    ("arc-doc", ["docs/epics/fresh-build-a1-arc.md"], True),
    ("other-epic-doc", ["docs/epics/machinery-move.md"], False),
    ("machinery-config", ["scripts/config.py"], False),
    ("readme", ["README.md"], False),
    ("empty-change-set", [], False),
    # learner payloads
    ("lesson-page", ["curriculum/l2-uk-en/a1/my-family.md"], True),
    ("lexicon-ui", ["site/src/lib/lexicon/entry.ts"], True),
    ("writer-prompt", ["scripts/build/fresh/prompt.py"], True),
    ("activity-schema", ["schemas/activities-v2.json"], True),
    ("stress-overrides", ["scripts/data/stress_overrides.yaml"], True),
    ("engine-not-prompt", ["scripts/build/fresh/assemble.py"], False),
    ("mixed", ["scripts/config.py", "scripts/lexicon/normalize.py"], True),
    # rename origins: either side counts
    ("rename-out-of-curriculum", [("curriculum/l2-uk-en/a1/old.md", "docs/archive/old.md")], True),
    ("rename-into-lexicon", [("docs/notes.md", "scripts/lexicon/notes.py")], True),
    ("rename-outside", [("docs/a.md", "docs/b.md")], False),
    # lookalikes fold to a learner path but are not one
    ("case-lookalike", ["Curriculum/l2-uk-en/a1/x.md"], LOOKALIKE),
    ("cyrillic-lookalike", ["сurriculum/l2-uk-en/a1/x.md"], LOOKALIKE),
    ("slash-lookalike", ["scripts/lexicon∕normalize.py"], LOOKALIKE),
    ("digit-lookalike", ["scripts/curricu1um/x.py"], LOOKALIKE),
    ("rename-origin-lookalike", [("Curriculum/x.md", "docs/x.md")], LOOKALIKE),
    # paths that are not canonical never reach a decision
    ("dot-prefix", ["./curriculum/x.md"], NOT_CANONICAL),
    ("absolute", ["/curriculum/x.md"], NOT_CANONICAL),
    ("parent-escape", ["curriculum/../scripts/config.py"], NOT_CANONICAL),
    ("padded", [" curriculum/x.md"], NOT_CANONICAL),
    ("zero-width", ["curriculum/​x.md"], NOT_CANONICAL),
    ("not-a-string", [None], NOT_CANONICAL),
    ("rename-wrong-arity", [("curriculum/x.md",)], NOT_CANONICAL),
    ("bare-string-not-a-collection", "curriculum/x.md", NOT_CANONICAL),
]

SEAT_CASES = [
    ("content-seat", "curriculum-orchestrator", True),
    ("infra-seat", "infra-orchestrator", False),
    ("other-seat", "claude", False),
    ("case-lookalike", "Curriculum-Orchestrator", LOOKALIKE),
    ("underscore-lookalike", "curriculum_orchestrator", LOOKALIKE),
    ("hyphen-lookalike", "curriculum‑orchestrator", LOOKALIKE),
    ("cyrillic-lookalike", "curriculum-оrchestrator", LOOKALIKE),
    ("padded-lookalike", "curriculum-orchestrator ", LOOKALIKE),
]

REVIEW_SEAT_CASES = [
    # (route, family, model, transport, sources available)
    ("gemini-seat", ("agy", "google", None, "agy", True), True),
    ("sol-seat", ("codex", "openai", None, "native_codex", True), True),
    ("opus-seat", ("claude", "anthropic", ukrainian_seats.OPUS, "native_claude", True), True),
    ("other-claude-model", ("claude", "anthropic", "claude-sonnet-5-6", "native_claude", True), False),
    ("claude-without-a-model", ("claude", "anthropic", None, "native_claude", True), False),
    ("opus-without-sources", ("claude", "anthropic", ukrainian_seats.OPUS, "native_claude", False), False),
    ("crossed-route", ("agy", "openai", None, "agy", True), False),
    ("route-lookalike", ("Codex", "openai", None, "native_codex", True), LOOKALIKE),
    ("family-lookalike", ("codex", "0penai", None, "native_codex", True), LOOKALIKE),
]

FAMILY_CASES = [
    ("anthropic", "anthropic", True),
    ("openai", "openai", True),
    ("google", "google", True),
    ("xai", "xai", False),
    ("deepseek", "deepseek", False),
    ("lookalike", "Google", LOOKALIKE),
]


def _quorum(authors: set[str]) -> frozenset[str]:
    """The families whose approval the installed release's Ukrainian quorum needs for work by ``authors``."""
    contributing, remaining = ukrainian_seats.ukrainian_quorum(authors, ukrainian_seats.UKRAINIAN_SEAT_FAMILIES)
    assert remaining == 0 and contributing and not set(contributing) & authors
    return frozenset(contributing)


# Which families review is the release's rule, not this repository's: the policy must ask for the same ones.
RECEIPT_CASES = [
    ("sol-author", {"openai"}, QUORUM),
    ("gemini-author", {"google"}, QUORUM),
    ("claude-author", {"anthropic"}, QUORUM),
    ("mixed-authors", {"openai", "google"}, QUORUM),
    ("unattested", set(), QUORUM),
    ("lookalike-author", {"OpenAI"}, LOOKALIKE),
    ("bare-string-not-a-collection", "openai", INVALID),
]


def _outcome(call):
    try:
        return call()
    except product_policy.ProductPolicyError as exc:
        return {"lookalike_seat_name": LOOKALIKE, "lookalike_learner_path": LOOKALIKE,
                "change_path_not_canonical": NOT_CANONICAL, "decision_input_invalid": INVALID}.get(exc.code, exc.code)


@pytest.mark.parametrize(("case", "changes", "expected"), CHANGE_CASES, ids=[c[0] for c in CHANGE_CASES])
def test_learner_payload_receipt_decision(policy, case, changes, expected) -> None:
    assert _outcome(lambda: policy.requires_ukrainian_review(changes)) == expected


ANSWERED_CHANGE_CASES = [case for case in CHANGE_CASES if isinstance(case[2], bool)]


@pytest.mark.parametrize(
    ("case", "changes", "expected"), ANSWERED_CHANGE_CASES, ids=[c[0] for c in ANSWERED_CHANGE_CASES]
)
def test_answered_decisions_match_todays_resolver(case, changes, expected) -> None:
    paths = tuple(path for change in changes for path in (change if isinstance(change, tuple) else (change,)))
    inputs = SimpleNamespace(language_lane=False, review_profile="code", changed_paths=paths, owned_paths=())
    assert reviewer_resolver.is_ukrainian_content_change(inputs) is expected


@pytest.mark.parametrize(("case", "agent_type", "expected"), SEAT_CASES, ids=[c[0] for c in SEAT_CASES])
def test_content_seat_decision(policy, case, agent_type, expected) -> None:
    assert _outcome(lambda: policy.is_content_seat(agent_type)) == expected
    if isinstance(expected, bool):
        assert (agent_type in rules_core.CONTENT_AGENT_TYPES) is expected


@pytest.mark.parametrize(("case", "seat", "expected"), REVIEW_SEAT_CASES, ids=[c[0] for c in REVIEW_SEAT_CASES])
def test_ukrainian_review_seat_decision(policy, case, seat, expected) -> None:
    route, family, model, transport, sources = seat
    decision = _outcome(
        lambda: policy.is_ukrainian_review_seat(
            route, family, model=model, transport=transport, sources_available=sources
        )
    )
    assert decision == expected


# The families the rules admit as a sampled lesson's second reviewer, per (writer, first reviewer).
SECOND_SEAT_CASES = [
    ("openai", "google", {"anthropic"}),
    ("google", "openai", {"anthropic"}),
    ("openai", "anthropic", {"google"}),
    ("google", "anthropic", {"openai"}),
    ("anthropic", "google", {"openai"}),
    ("anthropic", "openai", {"google"}),
    # The first reviewer is of the writer's own family: no valid first review, so no second one.
    ("openai", "openai", set()),
    ("google", "google", set()),
    ("anthropic", "anthropic", set()),
]


@pytest.mark.parametrize(("writer", "first", "expected"), SECOND_SEAT_CASES)
def test_sampled_lesson_second_seat(writer, first, expected) -> None:
    """Defect class (#13466): the shipped policy leaves a valid pairing without a second reviewer."""
    seats = second_seat.eligible_second_seats(writer, first, policy=product_policy.load_policy(REAL))
    assert {seat.family for seat in seats} == expected


@pytest.mark.parametrize(("case", "family", "expected"), FAMILY_CASES, ids=[c[0] for c in FAMILY_CASES])
def test_ukrainian_content_family_decision(policy, case, family, expected) -> None:
    assert _outcome(lambda: policy.ukrainian_content_family_allowed(family)) == expected
    if isinstance(expected, bool):
        assert (family in product_policy._V1_UKRAINIAN_CONTENT_FAMILY_CEILING) is expected
        # Every family that may review Ukrainian is a content family; a release may let fewer review.
        assert expected or family not in ukrainian_seats.UKRAINIAN_SEAT_FAMILIES


@pytest.mark.parametrize(("case", "authors", "expected"), RECEIPT_CASES, ids=[c[0] for c in RECEIPT_CASES])
def test_review_receipt_decision(policy, case, authors, expected) -> None:
    result = _outcome(lambda: policy.required_review_receipts(authors))
    if expected == QUORUM:
        # The policy adds up the receipts of each author.
        expected = frozenset().union(*(_quorum({author}) for author in authors)) if authors else _quorum(set())
    assert result == expected
    if case == "mixed-authors":
        # With openai and google both authors, anthropic is the sole independent family left and
        # satisfies the Ukrainian quorum on its own (machinery #1906).
        assert _quorum(authors) == {"anthropic"}


def test_stub_and_real_policy_are_the_same_decisions(tmp_path: Path) -> None:
    assert product_policy.load_policy(_write(tmp_path, _stub_document())) == product_policy.load_policy(REAL)


def test_admission_interface_reads_the_real_policy() -> None:
    assert dispatch_admission.is_content_seat("curriculum-orchestrator") is True
    assert dispatch_admission.ukrainian_content_family_allowed("google") is True
    assert dispatch_admission.is_ukrainian_review_seat(
        "codex", "openai", transport="native_codex", sources_available=True
    ) is True
    assert dispatch_admission.requires_ukrainian_review([("curriculum/x.md", "docs/x.md")]) is True
    assert dispatch_admission.required_review_receipts({"openai"}) == frozenset({"google"})


# --- fail closed ------------------------------------------------------------


@pytest.fixture
def no_policy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    missing = tmp_path / "absent" / POLICY_NAME
    monkeypatch.setattr(product_policy, "default_policy_path", lambda: missing)
    return missing


@pytest.fixture
def wrong_version(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    document = _stub_document()
    document["schema_version"] = 3
    document["content_sha256"] = product_policy.canonical_digest(document)
    path = _write(tmp_path, document)
    monkeypatch.setattr(product_policy, "default_policy_path", lambda: path)
    return path


@pytest.mark.parametrize(
    ("fixture", "code"), [("no_policy", "policy_missing"), ("wrong_version", "policy_version_incompatible")]
)
def test_admission_fails_closed(request, fixture, code, tmp_path: Path) -> None:
    request.getfixturevalue(fixture)
    swept: list[Path] = []
    for mode in ("workspace-write", "danger", "read-only"):
        with pytest.raises(product_policy.ProductPolicyError) as raised:
            dispatch_admission.evaluate(mode, tmp_path / "tasks", on_dead=lambda path, _state: swept.append(path))
        assert raised.value.code == code
        assert isinstance(raised.value, ValueError)
    with pytest.raises(product_policy.ProductPolicyError, match=code):
        dispatch_admission.precheck("workspace-write")
    for decide in (
        lambda: dispatch_admission.is_content_seat("curriculum-orchestrator"),
        lambda: dispatch_admission.ukrainian_content_family_allowed("google"),
        lambda: dispatch_admission.is_ukrainian_review_seat("codex", "openai"),
        lambda: dispatch_admission.requires_ukrainian_review(["curriculum/x.md"]),
        lambda: dispatch_admission.required_review_receipts({"openai"}),
    ):
        with pytest.raises(product_policy.ProductPolicyError, match=code):
            decide()
    assert swept == []
    assert not (tmp_path / "tasks").exists()


@pytest.mark.parametrize("version", [3, 0, True, "1", 1.0, None])
def test_wrong_schema_version_is_refused(tmp_path: Path, version) -> None:
    document = _stub_document()
    document["schema_version"] = version
    document["content_sha256"] = product_policy.canonical_digest(document)
    with pytest.raises(product_policy.ProductPolicyError) as raised:
        product_policy.load_policy(_write(tmp_path, document))
    assert raised.value.code == "policy_version_incompatible"


def test_missing_policy_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(product_policy.ProductPolicyError) as raised:
        product_policy.load_policy(tmp_path / POLICY_NAME)
    assert raised.value.code == "policy_missing"
