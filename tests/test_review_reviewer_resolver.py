"""Tests for the quality-first cross-family reviewer resolver."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml
from lu_machinery.common.repo_root import machinery_path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lu_machinery.fleet import credit_lane
from lu_machinery.review import reviewer_resolver
from lu_machinery.review.reviewer_resolver import (
    AMBIGUOUS_AUTHOR_FAMILY,
    CONFLICTING_AUTHOR_FAMILY,
    CURSOR_AUTO_UNION_FAMILY,
    OPENAI_FRONTIER,
    REVIEW_CANDIDATES,
    REVIEW_LADDERS,
    UNKNOWN_AUTHOR_FAMILY,
    ResolverInputs,
    evaluate_candidate,
    resolve_author_family,
    resolve_family,
    resolve_reviewer,
)
from lu_machinery.review.role_resolution import expanded_legacy_view
from lu_machinery.review.subject_seat import (
    candidate_matches_subject_seat,
    normalize_subject_family,
    normalize_subject_seat,
    prepare_subject_exclusion,
)

from tests.claude_route_accounts import HOST_ACCOUNT


def _claude_authority_seat(transport: str):
    """The release's one Anthropic authority review seat on `transport`, whichever Claude model it names.

    Each machinery release names its own Claude reviewer model, so a test that means "the Claude reviewer"
    reads it here and never indexes the catalog by a model ID that only one release offers (#14203).
    """
    (seat,) = (
        candidate
        for candidate in REVIEW_CANDIDATES.values()
        if candidate.family == "anthropic"
        and candidate.quality_tier == "frontier_authority"
        and candidate.transport == transport
    )
    return seat


CLAUDE_REVIEWER = _claude_authority_seat("native_claude")
OPUS = CLAUDE_REVIEWER.name
# Releases before machinery #3249 also offer the Claude reviewer through AGY; later ones do not, because AGY lists
# no Opus 5.6.
CLAUDE_AGY_SEATS = tuple(
    candidate.name
    for candidate in REVIEW_CANDIDATES.values()
    if candidate.family == "anthropic" and candidate.transport == "agy"
)
# A Claude reviewer without the native seat's isolation, for the capability tests; never a fleet route.
CLAUDE_CODE_REVIEW_ONLY = replace(
    CLAUDE_REVIEWER, name="synthetic-claude-code-review-only", capabilities=frozenset({"code_review"})
)

# Synthetic same-tier OpenAI candidate for ranking tests, never a fleet route.
PRACTICAL_ASTRA = replace(
    OPENAI_FRONTIER,
    name="synthetic-practical-astra",
    quality_tier="frontier_practical",
    model_roles=frozenset({"implementation", "investigation", "standard_review"}),
)
# Synthetic same-tier Claude peer, so ranking tests do not depend on which Claude seats a release offers.
PRACTICAL_CLAUDE = replace(
    CLAUDE_REVIEWER,
    name="synthetic-practical-claude",
    quality_tier="frontier_practical",
    model_roles=frozenset({"implementation", "agentic_coding", "strong_review"}),
)


# Historical candidate supplied by a stale caller must fail retirement admission.
GLM = replace(PRACTICAL_CLAUDE, name="glm-5.3", concrete_model="glm-5.3", family="zhipu", route="glm", transport="opencode")


@pytest.mark.parametrize("candidate,author", [(OPENAI_FRONTIER, "gpt-6-luna"), (PRACTICAL_CLAUDE, "claude-sonnet-5-5")])
def test_explicit_red_team_allows_same_family_without_changing_default(candidate, author):
    inputs = ResolverInputs(author_model=author, risk="medium", claude_account=HOST_ACCOUNT)
    assert candidate.family == resolve_author_family(author)
    assert candidate.concrete_model != author
    assert evaluate_candidate(candidate, inputs).status != "eligible"
    assert evaluate_candidate(candidate, inputs, review_mode="red_team").status == "eligible"


@pytest.mark.parametrize(
    "candidate,author,reason",
    [
        (OPENAI_FRONTIER, "gpt-6.2-sol", "RED_TEAM_REFUSED: reviewer model equals a branch author model"),
        (
            PRACTICAL_CLAUDE,
            "cursor:auto",
            "RED_TEAM_REFUSED: --review-author-model is not a catalog model; the flag only adds a comparison model",
        ),
    ],
)
def test_red_team_refuses_same_model_or_unresolved_author(candidate, author, reason):
    result = evaluate_candidate(candidate, ResolverInputs(author_model=author, risk="medium", claude_account=HOST_ACCOUNT), review_mode="red_team")
    assert result.status == "excluded"
    assert result.reason == reason


def test_red_team_does_not_bypass_subject_or_risk():
    inputs = ResolverInputs(author_model="gpt-6.2-sol", subject_seats=frozenset({"codex"}), claude_account=HOST_ACCOUNT)
    assert evaluate_candidate(OPENAI_FRONTIER, inputs, review_mode="red_team").status == "excluded"
    inputs = ResolverInputs(author_model="claude-sonnet-5-5", risk="critical", claude_account=HOST_ACCOUNT)
    assert evaluate_candidate(PRACTICAL_CLAUDE, inputs, review_mode="red_team").status == "excluded"


def test_unknown_candidate_cannot_self_certify_even_as_red_team():
    candidate = replace(OPENAI_FRONTIER, family="unknown", advisory_only_for_author_families=frozenset())
    inputs = ResolverInputs(author_model="", author_families=frozenset({"unknown"}), claude_account=HOST_ACCOUNT)
    assert evaluate_candidate(candidate, inputs, review_mode="red_team").status == "excluded"


# Deliberately forbidden candidates exercise custom-ladder admission, never fleet seats.
DEEPSEEK_V4_PRO = replace(
    PRACTICAL_CLAUDE, name="deepseek-v4-pro", concrete_model="deepseek-v4-pro", family="deepseek", route="deepseek"
)
DEEPSEEK_V4_1_FLASH = replace(DEEPSEEK_V4_PRO, name="deepseek-v4.1-flash", concrete_model="deepseek-v4.1-flash")


@pytest.fixture
def practical_astra(monkeypatch):
    monkeypatch.setitem(REVIEW_CANDIDATES, PRACTICAL_ASTRA.name, PRACTICAL_ASTRA)
    monkeypatch.setitem(REVIEW_CANDIDATES, PRACTICAL_CLAUDE.name, PRACTICAL_CLAUDE)
    return PRACTICAL_ASTRA


@pytest.mark.parametrize("profile", ["code", "infra"])
@pytest.mark.parametrize("entrypoint", ["evaluate", "pin", "custom_ladder"])
def test_missing_critical_review_role_is_excluded(monkeypatch, profile, entrypoint):
    candidate = replace(REVIEW_CANDIDATES["openai_frontier"], model_roles=frozenset({"strong_review"}))
    inputs = ResolverInputs(author_model="claude-opus-5-5", review_profile=profile, risk="critical", claude_account=HOST_ACCOUNT)
    reason = f"missing required review role suitability: {profile}/critical catalog suitability"

    if entrypoint == "evaluate":
        result = evaluate_candidate(candidate, inputs)
    else:
        if entrypoint == "pin":
            monkeypatch.setitem(REVIEW_CANDIDATES, candidate.name, candidate)
            monkeypatch.setitem(
                REVIEW_LADDERS,
                "critical",
                tuple(
                    tuple(candidate if seat.name == candidate.name else seat for seat in rung)
                    for rung in REVIEW_LADDERS["critical"]
                ),
            )
            resolution = resolve_reviewer(
                replace(inputs, pinned_candidate=candidate.name, pressure_override_reason="critical role gate probe")
            )
        else:
            resolution = resolve_reviewer(inputs, ladder=((candidate,),))
        assert resolution.selected is None
        result = next(item for item in resolution.trace if item.name == candidate.name)

    assert result.status == "excluded"
    assert result.reason == reason


def test_family_resolution_across_model_and_harness_aliases():
    cases = {
        "claude": "anthropic",
        "claude-tools": "anthropic",
        "claude-sonnet-5-5": "anthropic",
        "claude-opus-4-8": "anthropic",
        "claude-fable-5-1": "anthropic",
        "codex": "openai",
        "codex-tools": "openai",
        "gpt-6.2-sol": "openai",
        "gpt-5.6-sol": "openai",
        "gpt-5.6-terra": "openai",
        "gpt-5.6-luna": "openai",
        "gemini": "google",
        "gemini-tools": "google",
        "agy": "google",
        "gemma-4-31b-it": "google",
        "grok": "xai",
        "grok-build": "xai",
        "grok-4.6": "xai",
        "deepseek-v4.1-flash": "deepseek",
        "deepseek-v4-pro": "deepseek",
        "pool": "poolside",
        "glm-5.3": "zhipu",
        "qwen/qwen3.6-plus": "qwen",
        "kimi": "moonshot",
        "kimi-code/k3": "moonshot",
        "composer-2.5": "moonshot",
    }
    for seat, expected_family in cases.items():
        assert resolve_family(seat) == expected_family, seat


@pytest.mark.parametrize(
    "author,alias,family,independent",
    [
        ("claude-opus-5-5", "claude-opus-5-5-agy", "anthropic", "gpt-6.2-sol"),
        ("claude-opus-5-5", "agy:claude-opus-5-5", "anthropic", "gpt-6.2-sol"),
        ("claude-opus-5-5", "antigravity:claude-opus-5-5", "anthropic", "gpt-6.2-sol"),
        ("claude-opus-5-5", "AGY/CLAUDE-OPUS-5-5[1m]", "anthropic", "gpt-6.2-sol"),
        ("gpt-6.2-sol", "agy:gpt-6.2-sol", "openai", OPUS),
        ("gpt-6.2-sol", "gpt-6.2-sol-antigravity", "openai", OPUS),
        ("gpt-6.2-sol", "ANTIGRAVITY:GPT-6.2-SOL[1m]", "openai", OPUS),
        ("gpt-6.2-sol", "gpt-6.2-sol[agy]", "openai", OPUS),
    ],
)
@pytest.mark.parametrize("risk", ["low", "medium", "high", "critical"])
@pytest.mark.parametrize("profile", ["code", "infra"])
def test_agy_author_alias_keeps_every_same_family_seat_out_of_formal_review(
    author, alias, family, independent, risk, profile, monkeypatch
):
    import subprocess
    import urllib.request

    from lu_machinery.agent_runtime import model_pause

    provider_calls = []

    def refuse_provider(*args, **kwargs):
        provider_calls.append((args, kwargs))
        raise AssertionError("resolver attempted provider or network execution")

    # Freeze the external policy and usage seams; the real family, risk,
    # subject, endpoint and capacity gates still run for every catalog seat.
    monkeypatch.setattr(model_pause, "load_policy", lambda: {})
    monkeypatch.setattr(model_pause, "routing_budget_used_pct", lambda *_args, **_kwargs: 10.0)
    monkeypatch.setattr(urllib.request, "urlopen", refuse_provider)
    monkeypatch.setattr(subprocess, "run", refuse_provider)
    monkeypatch.setattr(subprocess, "Popen", refuse_provider)
    snapshot = {
        "diagnostics": {"stale": False},
        "agents": {
            candidate.route: {
                "status": "cool",
                "health": {"healthy": True},
                "codexbar": {
                    "weekly_used_pct": 10.0,
                    "weekly_remaining_pct": 90.0,
                    "weekly_pace_delta_pct": -20.0,
                    "freshness": "fresh",
                    "age_s": 30.0,
                    "stale": False,
                },
            }
            for candidate in REVIEW_CANDIDATES.values()
        },
    }
    inputs = ResolverInputs(
        author_model=author,
        risk=risk,
        review_profile=profile,
        routing_snapshot=snapshot,
        exact_head="a" * 40,
        claude_account=HOST_ACCOUNT,
    )
    decorated = replace(inputs, author_model=alias)
    baseline = resolve_reviewer(inputs)
    actual = resolve_reviewer(decorated)
    assert actual.fail_closed_reason is None
    assert actual.selected is not None
    assert actual.selected.family != family
    assert actual.selected == baseline.selected
    assert actual.trace == baseline.trace
    same_family_rows = [row for row in actual.trace if row.family == family]
    assert same_family_rows
    assert all(row.status in {"excluded", "advisory_only"} for row in same_family_rows)

    # The installed ladder may omit a seat at this risk. Evaluate ALL seats
    # as well, and compare their existing dispositions with the plain author.
    for candidate in REVIEW_CANDIDATES.values():
        expected = evaluate_candidate(candidate, inputs)
        observed = evaluate_candidate(candidate, decorated)
        assert observed == expected, candidate.name
        if candidate.family == family:
            assert observed.status in {"excluded", "advisory_only"}, candidate.name
    positive = next(candidate for candidate in REVIEW_CANDIDATES.values() if candidate.concrete_model == independent)
    positive_result = evaluate_candidate(positive, decorated)
    assert positive_result.status == "eligible"
    assert positive_result.capacity.remaining_pct == 90.0
    assert positive_result.capacity.freshness == "fresh"
    assert provider_calls == []


def test_fleet_endpoint_eligibility_is_a_projection_of_model_catalog() -> None:
    root = Path(__file__).resolve().parent.parent
    catalog = yaml.safe_load(machinery_path("config/model_catalog.yaml").read_text(encoding="utf-8"))
    fleet = yaml.safe_load(machinery_path("config/fleet_communications.yaml").read_text(encoding="utf-8"))
    assert fleet["formal_review_eligibility_source"].endswith("#review_scheduler.endpoints")
    policy = catalog["review_scheduler"]["endpoints"]
    aliases = {"glm-local": "glm", "kimi": "kimicc"}
    for endpoint in fleet["endpoints"]:
        policy_name = aliases.get(endpoint["name"], endpoint["name"])
        if policy_name in policy:
            # Native worktree review does not authorize the source-blind ACP endpoint.
            expected = (
                policy[policy_name]["formal_review_eligible"] and policy[policy_name]["adapter_transport"] == "acp"
            )
            if policy_name == "cursor":
                # C-5307 restores Cursor formal review only for the dispatcher's exact grok-4.7-high pin;
                # machinery#390 left the Fleet ACP endpoint non-formal, so the projection stays false.
                expected = False
            assert endpoint["formal_review_eligible"] is expected
        else:
            assert endpoint["formal_review_eligible"] is False


def test_family_resolution_unknown_and_bare_cursor_are_not_fabricated():
    assert resolve_family("") == "unknown"
    assert resolve_family("some-made-up-seat") == "unknown"
    assert resolve_family("cursor") == "cursor"
    assert resolve_family("cursor-tools") == "cursor"
    assert resolve_family("composer") == "unknown"


def test_cursor_requires_concrete_model_identity():
    assert resolve_author_family("cursor") == AMBIGUOUS_AUTHOR_FAMILY
    assert resolve_author_family("cursor-tools") == AMBIGUOUS_AUTHOR_FAMILY
    assert resolve_author_family("cursor:gpt-5.6-sol") == "openai"
    assert resolve_author_family("cursor:claude-opus-4-8") == "anthropic"
    assert resolve_author_family("cursor:composer-2.5") == "moonshot"
    assert resolve_author_family("cursor:grok-4.6") == "xai"
    assert resolve_author_family("cursor", author_family="anthropic") == "anthropic"


def test_cursor_auto_is_its_own_family():
    # Cursor Auto has its own family; unknown concrete identities remain unknown.
    assert resolve_author_family("cursor:auto") == CURSOR_AUTO_UNION_FAMILY
    assert resolve_author_family("cursor:unknown") == "unknown"
    assert resolve_author_family("cursor-auto") == CURSOR_AUTO_UNION_FAMILY
    assert resolve_author_family("cursor-tools:auto") == CURSOR_AUTO_UNION_FAMILY
    assert resolve_author_family("cursor-tools:unknown") == "unknown"
    assert resolve_author_family("Cursor:AUTO") == CURSOR_AUTO_UNION_FAMILY
    assert resolve_author_family("Cursor:UNKNOWN") == "unknown"


def test_author_family_override_against_auto_attestation_is_a_conflict():
    # The harness attests the model was Auto; a caller-asserted single family
    # cannot be corroborated against Auto and is a fail-closed conflict.
    assert resolve_author_family("cursor:auto", author_family="openai") == CONFLICTING_AUTHOR_FAMILY
    assert resolve_author_family("cursor-auto", author_family="anthropic") == CONFLICTING_AUTHOR_FAMILY
    assert resolve_author_family("cursor:auto", author_family="xai") == CONFLICTING_AUTHOR_FAMILY
    resolution = resolve_reviewer(ResolverInputs(author_model="cursor:auto", author_family="openai", claude_account=HOST_ACCOUNT))
    assert resolution.selected is None
    assert resolution.quorum == ()
    assert resolution.fail_closed_reason


def test_auto_author_resolves_single_reviewer_outside_cursor():
    for token in ("cursor:auto", "cursor/default", "cursor-auto"):
        for risk in ("low", "medium", "high", "critical"):
            resolution = resolve_reviewer(ResolverInputs(author_model=token, risk=risk, claude_account=HOST_ACCOUNT))
            assert resolution.fail_closed_reason is None, (token, risk)
            assert resolution.selected is not None, (token, risk)
            assert resolution.selected.family != "cursor", (token, risk)
            assert resolution.quorum == (), (token, risk)


def test_auto_author_excludes_cursor_transport_candidates():
    inputs = ResolverInputs(author_model="cursor:auto", risk="medium", claude_account=HOST_ACCOUNT)
    resolution = resolve_reviewer(inputs)
    for entry in resolution.trace:
        if entry.family == "cursor" or entry.transport == "cursor":
            assert entry.status == "excluded", (entry.name, entry.family, entry.status)


_NEON_MODEL = "gemini-4-neon"
# Every Neon review seat the catalog registers: one per AGY account, each with its own review profiles.
# Neon's subscription seats. A release may also offer Neon on the Gemini API credit, on no ladder (machinery #3162).
_NEON_SEATS = tuple(
    name for name, cand in REVIEW_CANDIDATES.items() if cand.concrete_model == _NEON_MODEL and cand.route == "agy"
)
NATIVE_GROK = "grok-4.7-native" in REVIEW_CANDIDATES
GROK_REVIEWER = "grok-4.7-native" if NATIVE_GROK else "grok-4.7-cursor-fallback"
CURSOR_TRANSPORT_REVIEWERS = () if NATIVE_GROK else (GROK_REVIEWER,)
# Grok is closed for the fleet: a release may keep its seat only to read old verdicts, on no ladder.
GROK_LADDER_SEATS = tuple(
    name for name in (GROK_REVIEWER,) if any(name == c.name for ladder in REVIEW_LADDERS.values() for rung in ladder for c in rung)
)


def test_cursor_as_reviewer_excluded_against_xai_and_moonshot_authors():
    assert {name for name, cand in REVIEW_CANDIDATES.items() if "cursor" in {cand.transport, cand.route}} == set(
        CURSOR_TRANSPORT_REVIEWERS
    )
    grok = REVIEW_CANDIDATES[GROK_REVIEWER]
    if NATIVE_GROK:
        # Exercise author eligibility with the native seat's catalog switch on.
        grok = replace(grok, formal_review_eligible=True, formal_review_exclusion_reason="")
    for author in ("grok-4.6", "grok-4.7", "cursor:grok-4.7-high"):
        result = evaluate_candidate(grok, ResolverInputs(author_model=author, claude_account=HOST_ACCOUNT))
        assert result.status == "excluded", (author, result.reason)
        if NATIVE_GROK:
            assert "same family as author (xai)" in result.reason
    kimi = evaluate_candidate(grok, ResolverInputs(author_model="kimi-code/k3", claude_account=HOST_ACCOUNT))
    assert kimi.status == ("eligible" if NATIVE_GROK else "excluded")


def test_attested_cursor_author_resolves_to_model_family():
    assert resolve_author_family("cursor:grok-4.6") == "xai"
    assert resolve_author_family("cursor:composer-2.5") == "moonshot"
    res_grok = resolve_reviewer(ResolverInputs(author_model="cursor:grok-4.6", risk="medium", claude_account=HOST_ACCOUNT))
    assert res_grok.selected is not None
    assert res_grok.selected.family != "xai"
    res_comp = resolve_reviewer(ResolverInputs(author_model="cursor:composer-2.5", risk="medium", claude_account=HOST_ACCOUNT))
    assert res_comp.selected is not None
    assert res_comp.selected.family != "moonshot"


def test_invalid_or_conflicting_author_identity_fails_closed():
    assert resolve_author_family("") == UNKNOWN_AUTHOR_FAMILY
    assert resolve_author_family("unknown-seat") == UNKNOWN_AUTHOR_FAMILY
    assert resolve_author_family("cursor:gpt-5.6-sol", author_family="anthropic") == CONFLICTING_AUTHOR_FAMILY
    for inputs in (
        ResolverInputs(author_model="cursor", claude_account=HOST_ACCOUNT),
        ResolverInputs(author_model="unknown-seat", claude_account=HOST_ACCOUNT),
        ResolverInputs(author_model="cursor:gpt-5.6-sol", author_family="anthropic", claude_account=HOST_ACCOUNT),
    ):
        resolution = resolve_reviewer(inputs)
        assert resolution.selected is None
        assert resolution.trace == ()
        assert resolution.fail_closed_reason


def test_critical_uses_authority_while_routine_uses_practical_defaults():
    # #9394: OpenAI author gets Opus at critical; #9538: high is Opus too. lu-machinery 0.1.84
    # (REVIEW-ROTATION-GROK-1127): Opus is in the rotation group at medium and low too, so the
    # OpenAI author gets Opus at every risk.
    for risk in ("critical", "high", "medium", "low"):
        resolution = resolve_reviewer(ResolverInputs(author_model="codex", risk=risk, claude_account=HOST_ACCOUNT))
        assert resolution.selected.name == OPUS, risk


@pytest.mark.parametrize("author_model", ("gpt-6.2-sol", "grok-4.7"))
@pytest.mark.parametrize("review_profile", ("code", "infra"))
def test_critical_security_review_excludes_sonnet_5_5(author_model: str, review_profile: str) -> None:
    resolution = resolve_reviewer(
        ResolverInputs(author_model=author_model, review_profile=review_profile, risk="critical", claude_account=HOST_ACCOUNT)
    )
    assert resolution.selected is not None
    assert resolution.selected.concrete_model != "claude-sonnet-5-5"
    assert all(entry.name != "claude-sonnet-5-5" for entry in resolution.trace)


@pytest.mark.parametrize(
    "model",
    ["claude-fable-5", "cursor:CLAUDE-FABLE-5-thinking-high", "grok-4.6", "grok-4.6-high", "grok-4.6[context=500k]"],
)
def test_retired_model_is_excluded_before_quality_even_on_custom_ladder(model):
    candidate = replace(OPENAI_FRONTIER, name="retired-test", concrete_model=model, family="anthropic")
    resolution = resolve_reviewer(
        ResolverInputs(author_model="gpt-6.2-sol", risk="critical", formal_review=False, claude_account=HOST_ACCOUNT), ladder=((candidate,),)
    )
    assert resolution.selected is None
    assert resolution.trace[0].status == "excluded"
    assert "retired" in resolution.trace[0].reason
    assert resolution.trace[0].selection_score is None


@pytest.mark.parametrize(
    "model", ["claude-sonnet-5-5", "claude-sonnet-5", "cursor:CLAUDE-SONNET-5-5-high", "claude-sonnet-5[1m]"]
)
def test_critical_security_sonnet_pin_and_custom_ladder_fail_closed(model):
    """Defect class: a Sonnet pin or caller-built seat reviews security code, whatever the spelling or roles."""
    inputs = ResolverInputs(author_model="gpt-6.2-sol", risk="critical", claude_account=HOST_ACCOUNT)
    pinned = resolve_reviewer(replace(inputs, pinned_candidate=model, pressure_override_reason="test explicit pin"))
    assert pinned.selected is None and pinned.fail_closed_reason
    candidate = replace(PRACTICAL_CLAUDE, concrete_model=model, model_roles=frozenset({"critical_review"}))
    custom = resolve_reviewer(inputs, ladder=((candidate,),))
    assert custom.selected is None
    # One release names the security rule, the next the model's retirement (machinery #2643).
    reason = custom.trace[0].reason
    assert "Sonnet is excluded" in reason or "retired" in reason


def test_opus_keeps_native_claude_when_native_health_is_degraded():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="gpt-5.6-terra",
            risk="critical",
            routing_snapshot={"claude": "degraded", "cursor": "healthy"}, claude_account=HOST_ACCOUNT,
        )
    )

    assert resolution.selected.name == OPUS
    assert resolution.selected.transport == "native_claude"
    assert resolution.selected.health == "degraded"


def test_medium_risk_uses_the_rotation_and_omits_retired_pool():
    resolution = resolve_reviewer(ResolverInputs(author_model="codex", risk="medium", claude_account=HOST_ACCOUNT))
    assert resolution.selected.name == OPUS
    assert "pool" not in {entry.name for entry in resolution.trace}


def test_policy_receipt_exposes_catalog_version_date_and_risk():
    catalog = yaml.safe_load(machinery_path("config/model_catalog.yaml").read_text(encoding="utf-8"))
    resolution = resolve_reviewer(ResolverInputs(author_model="codex", risk="high", claude_account=HOST_ACCOUNT))
    assert resolution.policy_version == "deterministic-formal-routing.v2"
    assert resolution.catalog_reviewed_on == str(catalog["reviewed_on"])
    assert resolution.resolved_risk == "high"


def test_codexbar_unavailable_status_fail_open_does_not_ban_lane():
    """Probe failure (status=unavailable) is missing evidence, not a dead seat."""
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="gpt-5.6-luna",
            author_family="openai",
            risk="medium",
            routing_snapshot={
                "agents": {
                    "claude": {"status": "unavailable"},
                    "codex": {"status": "unavailable"},
                    "muse": {"status": "unhealthy"},
                }
            }, claude_account=HOST_ACCOUNT,
        )
    )
    assert resolution.selected is not None
    assert resolution.selected.name == OPUS
    assert resolution.selected.health in {None, "healthy"}


def test_unhealthy_route_is_unavailable_and_falls_to_the_next_quality_tier():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="grok-4.7",
            risk="medium",
            routing_snapshot={"codex": "unhealthy", "cursor": "healthy", "muse": "unhealthy"}, claude_account=HOST_ACCOUNT,
        )
    )
    # Rotation group (lu-machinery 0.1.84): Sol unhealthy, so Opus is next (Claude healthy by default).
    assert resolution.selected.name == OPUS
    terra = next(entry for entry in resolution.trace if entry.name == "openai_frontier")
    assert terra.status == "excluded"
    assert "unhealthy" in terra.reason


def test_real_routing_budget_payload_is_normalized_without_crashing():
    snapshot = {
        "generated_at": "2026-07-17T00:00:00Z",
        "agents": {
            "gemini": {"status": "hot", "health": {"healthy": True}},
            "grok": {"status": "cool", "health": {"healthy": True}},
            "claude": {"status": "warm", "remaining_pct": 45, "health": {"healthy": True}},
            "muse": {"status": "unhealthy", "health": {"healthy": False}},
        },
    }
    resolution = resolve_reviewer(ResolverInputs(author_model="codex", risk="medium", routing_snapshot=snapshot, claude_account=HOST_ACCOUNT))
    assert resolution.selected.name == OPUS
    assert resolution.selected.health == "healthy"
    assert resolution.selected.capacity.freshness == credit_lane.UNKNOWN


def test_gemini_code_review_refuses_forged_endpoint_in_ladder_and_pin(monkeypatch):
    injected = replace(
        PRACTICAL_CLAUDE,
        name="injected-gemini",
        concrete_model="gemini-4-neon-high",
        family="google",
        route="agy",
        transport="agy",
    )
    inputs = ResolverInputs(author_model="codex", risk="medium", claude_account=HOST_ACCOUNT)
    result = evaluate_candidate(injected, inputs)
    assert result.status == "excluded"
    assert "endpoint identity" in result.reason
    resolution = resolve_reviewer(inputs, ladder=((injected,),))
    assert resolution.selected is None
    assert resolution.trace[0].status == "excluded"
    assert "endpoint identity" in resolution.trace[0].reason
    monkeypatch.setitem(REVIEW_CANDIDATES, injected.name, injected)
    pinned = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="medium",
            pinned_candidate=injected.name,
            pressure_override_reason="explicit regression pin", claude_account=HOST_ACCOUNT,
        ),
        ladder=((injected,),),
    )
    assert pinned.selected is None
    assert "hard eligibility gate" in pinned.fail_closed_reason


def test_health_statuses_are_case_normalized_and_unsupported_values_fail_closed():
    unhealthy = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="medium",
            routing_snapshot={"agy": "UNHEALTHY", "grok": "healthy", "muse": "unhealthy"}, claude_account=HOST_ACCOUNT,
        )
    )
    assert unhealthy.selected.name == OPUS

    invalid = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="medium",
            routing_snapshot={"agy": "cooldown"}, claude_account=HOST_ACCOUNT,
        )
    )
    assert invalid.selected is None
    assert invalid.trace == ()
    assert "invalid routing snapshot" in invalid.fail_closed_reason


def test_pre_launch_is_healthy_and_unknown_is_fail_open():
    pre_launch = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="medium",
            routing_snapshot={"agy": "pre_launch", "grok": "near_cap", "muse": "unhealthy"}, claude_account=HOST_ACCOUNT,
        )
    )
    assert pre_launch.selected.name == OPUS
    assert pre_launch.selected.health is None

    unknown = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="medium",
            routing_snapshot={"agy": "unknown", "grok": "unknown"}, claude_account=HOST_ACCOUNT,
        )
    )
    missing = resolve_reviewer(ResolverInputs(author_model="codex", risk="medium", claude_account=HOST_ACCOUNT))
    assert unknown.selected.name == missing.selected.name == OPUS
    assert unknown.substitution_note is None


def test_near_cap_receives_no_new_automatic_assignment_and_uses_eligible_fallback():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="grok-4.7",
            risk="medium",
            routing_snapshot={
                "agents": {"codex": {"status": "near_cap", "remaining_pct": 5}, "cursor": {"status": "healthy"}, "muse": {"status": "unhealthy"}},
                "diagnostics": {"stale": False},
            }, claude_account=HOST_ACCOUNT,
        )
    )
    assert resolution.selected is not None
    assert resolution.selected.name == "openai_frontier"
    terra = next(item for item in resolution.trace if item.name == "openai_frontier")
    assert terra.status == "selected"
    assert terra.capacity.near_cap




def test_deepseek_is_absent_from_automatic_ladders_even_when_other_lanes_are_dark():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="low",
            routing_snapshot={
                "cursor": "unhealthy",
                "claude": "unhealthy",
                "grok": "unhealthy",
                "agy": "unhealthy",
                # AGY account b reads only its own pool row, never the flat agy/gemini aliases above.
                "agy:gemini:b": "unhealthy",
                "gemini": "unhealthy",
                "kimi": "unhealthy",
                "glm": "unhealthy",
                # Dark Pro by candidate name; leave route "deepseek" open for Flash.
                "deepseek-v4-pro": "unhealthy",
                "pool": "unhealthy",
                "muse": "unhealthy",
            },
            data_egress_policy="local_interactive", claude_account=HOST_ACCOUNT,
        )
    )
    assert resolution.selected is None
    assert all(item.family != "deepseek" for item in resolution.trace)


def test_folk_content_excludes_both_deepseek_models():
    for candidate in (DEEPSEEK_V4_PRO, DEEPSEEK_V4_1_FLASH):
        result = evaluate_candidate(
            candidate,
            ResolverInputs(author_model="claude", domain="folk_content", formal_review=False, claude_account=HOST_ACCOUNT),
            author_family="anthropic",
        )
        assert result.status == "excluded"
        assert "DeepSeek is excluded" in result.reason
        assert "review-of-record needs measured evidence" in result.reason
        assert "dispatch" not in result.reason


def test_glm_retirement_cannot_be_bypassed_by_egress_policy_or_pin():
    # Retirement applies to explicit pins and local-interactive egress alike.
    for policy in (None, "ci_automated"):
        result = evaluate_candidate(
            GLM,
            ResolverInputs(
                author_model="claude",
                data_egress_policy=policy,
                pinned_candidate=GLM.name,
                pressure_override_reason="fixture pin for egress gate",
                claude_account=HOST_ACCOUNT,
            ),
            author_family="anthropic",
        )
        assert result.status == "excluded"
    eligible = evaluate_candidate(
        GLM,
        ResolverInputs(
            author_model="claude",
            data_egress_policy="local_interactive",
            requested_role="security_review",
            pinned_candidate=GLM.name,
            pressure_override_reason="fixture pin for egress gate",
            claude_account=HOST_ACCOUNT,
        ),
        author_family="anthropic",
    )
    assert eligible.status == "excluded"
    assert "retired" in eligible.reason


def test_required_capabilities_and_isolation_fail_closed():
    missing = evaluate_candidate(
        OPENAI_FRONTIER,
        ResolverInputs(
            author_model="claude",
            required_capabilities=frozenset({"vesum_mcp"}),
            formal_review=False,
            claude_account=HOST_ACCOUNT,
        ),
        author_family="anthropic",
    )
    assert missing.status == "excluded"
    assert "capabilities" in missing.reason

    isolation = evaluate_candidate(
        CLAUDE_CODE_REVIEW_ONLY,
        ResolverInputs(author_model="codex", isolation_required=True, formal_review=False, claude_account=HOST_ACCOUNT),
        author_family="openai",
    )
    assert isolation.status == "excluded"
    assert "isolation" in isolation.reason


def test_review_profile_is_a_hard_eligibility_filter():
    result = evaluate_candidate(
        OPENAI_FRONTIER,
        ResolverInputs(author_model="claude", review_profile="content", formal_review=False, claude_account=HOST_ACCOUNT),
        author_family="anthropic",
    )
    assert result.status == "excluded"
    assert "profile exclusion" in result.reason


def test_learner_content_profile_fails_before_reviewer_ladder_resolution():
    resolution = resolve_reviewer(ResolverInputs(author_model="claude", review_profile="content", claude_account=HOST_ACCOUNT))

    assert resolution.selected is None
    assert resolution.trace == ()
    assert resolution.advisory == ()
    assert "unsupported local-code-review profile" in resolution.fail_closed_reason
    assert "post-build-review" in resolution.fail_closed_reason


def test_same_tier_balancing_is_stable_and_yaml_order_independent(practical_astra):
    claude = PRACTICAL_CLAUDE
    inputs = ResolverInputs(author_model="grok-4.7", exact_head="a" * 40, claude_account=HOST_ACCOUNT)
    forward = resolve_reviewer(inputs, ladder=((PRACTICAL_ASTRA, claude),))
    reverse = resolve_reviewer(inputs, ladder=((claude, PRACTICAL_ASTRA),))

    assert forward.selected is not None
    assert forward.selected.name == reverse.selected.name
    # lu-machinery 0.1.84 (REVIEW-ROTATION-GROK-1127): the score is (recent reviews, rung index,
    # candidate index); catalog position breaks only a remaining tie, so the pick and its count
    # and rung agree in both orders and the index is the pick's own position in each ladder.
    assert forward.selected.selection_score[:2] == reverse.selected.selection_score[:2]
    assert forward.selected.selection_score[2] == [c.name for c in (PRACTICAL_ASTRA, claude)].index(forward.selected.name)
    assert reverse.selected.selection_score[2] == [c.name for c in (claude, PRACTICAL_ASTRA)].index(reverse.selected.name)


def test_load_capacity_headroom_and_freshness_balance_only_within_best_tier(practical_astra):
    claude = PRACTICAL_CLAUDE
    ladder = ((PRACTICAL_ASTRA, claude),)
    inputs = ResolverInputs(author_model="grok-4.7", exact_head="b" * 40, requested_role="implementation", claude_account=HOST_ACCOUNT)
    capacity_weighted = {
        "agents": {
            "codex": {"scheduler": {"completed_input_bytes": 500, "active_reserved_input_bytes": 0}},
            "claude": {"scheduler": {"completed_input_bytes": 600, "active_reserved_input_bytes": 0}},
        }
    }
    weighted_terra = replace(PRACTICAL_ASTRA, capacity_weight=2.0)
    weighted = resolve_reviewer(inputs, ladder=((weighted_terra, claude),), runtime_state=capacity_weighted)
    assert weighted.selected.name == "synthetic-practical-astra"

    baseline = resolve_reviewer(inputs, ladder=ladder)
    headroom = {
        "agents": {
            "codex": {"scheduler": {"completed_input_bytes": 10, "quota_remaining_pct": 5}},
            "claude": {"scheduler": {"completed_input_bytes": 10, "quota_remaining_pct": 90}},
        }
    }
    selected = resolve_reviewer(inputs, ladder=ladder, runtime_state=headroom)
    assert selected.selected.name == baseline.selected.name

    stale_codex = {
        "agents": {
            "codex": {"scheduler": {"completed_input_bytes": 10, "quota_stale": True}},
            "claude": {"scheduler": {"completed_input_bytes": 10, "quota_stale": False}},
        }
    }
    assert resolve_reviewer(inputs, ladder=ladder, runtime_state=stale_codex).selected.name == baseline.selected.name

    # Quota freshness does not override the observed work counters.
    stale_low_load = {
        "agents": {
            "codex": {
                "scheduler": {
                    "completed_input_bytes": 0,
                    "quota_remaining_pct": 90,
                    "quota_stale": True,
                }
            },
            "claude": {
                "scheduler": {
                    "completed_input_bytes": 100,
                    "quota_remaining_pct": 90,
                    "quota_stale": False,
                }
            },
        }
    }
    assert resolve_reviewer(inputs, ladder=ladder, runtime_state=stale_low_load).selected.name == "synthetic-practical-astra"


def test_kimi_never_receives_automatic_review_load():
    """Kimi seats admit web, UI and backend coding only: no Kimi candidate is ever evaluated or selected."""
    counts = {"openai_frontier": 0}
    assigned_bytes = {"codex:a": 0, "kimi": 0}

    for index in range(20):
        runtime_state = {
            "agents": {
                route: {
                    "status": "healthy",
                    "scheduler": {
                        "completed_input_bytes": assigned,
                        "active_reserved_input_bytes": 0,
                        "quota_remaining_pct": 80,
                    },
                }
                for route, assigned in assigned_bytes.items()
            }
        }
        resolution = resolve_reviewer(
            ResolverInputs(
                author_model="claude", risk="high", requested_role="standard_review", exact_head=f"{index:040x}", claude_account=HOST_ACCOUNT
            ),
            runtime_state=runtime_state,
        )
        selected = resolution.selected
        assert selected is not None
        assert selected.name == "openai_frontier"
        counts[selected.name] += 1
        assigned_bytes[selected.quota_bucket] += 1_000
        assert not [item for item in resolution.trace if item.quota_bucket == "kimi"]

    assert counts == {"openai_frontier": 20}
    assert assigned_bytes == {"codex:a": 20_000, "kimi": 0}


def test_weaker_idle_or_cheaper_route_never_beats_the_best_suitable_quality_tier(practical_astra, monkeypatch):
    weaker = replace(PRACTICAL_CLAUDE, quality_tier="economical", model_roles=PRACTICAL_ASTRA.model_roles)
    monkeypatch.setitem(REVIEW_CANDIDATES, weaker.name, weaker)
    resolution = resolve_reviewer(
        ResolverInputs(author_model="grok-4.7", formal_review=False, exact_head="e" * 40, claude_account=HOST_ACCOUNT),
        ladder=((PRACTICAL_ASTRA,), (weaker,)),
        runtime_state={
            "agents": {
                "codex": {
                    "scheduler": {
                        "completed_input_bytes": 9_000_000,
                        "active_reserved_input_bytes": 1_000_000,
                        "quota_remaining_pct": 1,
                    }
                },
                "claude": {
                    "scheduler": {
                        "completed_input_bytes": 0,
                        "active_reserved_input_bytes": 0,
                        "quota_remaining_pct": 100,
                    }
                },
            }
        },
    )
    assert resolution.selected.name == "synthetic-practical-astra"
    assert resolution.selected.quality_tier == "frontier_practical"
    weaker_trace = next(item for item in resolution.trace if item.name == weaker.name)
    assert weaker_trace.status == "eligible"
    assert weaker_trace.suitability_rank == resolution.selected.suitability_rank
    assert weaker_trace.quality_tier == "economical"


def test_circuit_and_shared_bucket_are_hard_exclusions_before_balancing(practical_astra):
    claude = PRACTICAL_CLAUDE
    ladder = ((PRACTICAL_ASTRA, claude),)
    inputs = ResolverInputs(author_model="grok-4.7", exact_head="c" * 40, claude_account=HOST_ACCOUNT)
    circuit = resolve_reviewer(
        inputs,
        ladder=ladder,
        runtime_state={"agents": {"codex": {"scheduler": {"circuit_open": True}}}},
    )
    assert circuit.selected.name == claude.name
    assert "circuit is open" in next(item.reason for item in circuit.trace if item.name == "synthetic-practical-astra")

    bucket = resolve_reviewer(inputs, ladder=ladder, excluded_quota_buckets=frozenset({"codex:a"}))
    assert bucket.selected.name == claude.name
    assert "already reserved" in next(item.reason for item in bucket.trace if item.name == "synthetic-practical-astra")

    full_credential = resolve_reviewer(
        inputs,
        ladder=ladder,
        runtime_state={"agents": {"codex": {"scheduler": {"capacity_exhausted": True}}}},
    )
    assert full_credential.selected.name == claude.name
    assert "no unreserved concurrency slot" in next(
        item.reason for item in full_credential.trace if item.name == "synthetic-practical-astra"
    )


def test_dispatch_capacity_exclusions_do_not_change_normal_resolver_selection():
    snapshot = {
        "agents": {"claude": {"status": "near_cap", "remaining_pct": 5}, "codex": {"status": "cool"}, "agy": {"status": "unhealthy"}},
        "diagnostics": {"stale": False},
        "review_capacity_exclusions": {OPENAI_FRONTIER.name: "weekly deficit"},
    }
    inputs = ResolverInputs(author_model="grok-4.7", risk="critical", routing_snapshot=snapshot, claude_account=HOST_ACCOUNT)
    assert resolve_reviewer(inputs).selected.name == OPENAI_FRONTIER.name
    exhausted = resolve_reviewer(inputs, excluded_quota_buckets=frozenset({"claude"}))
    assert exhausted.selected.name == OPENAI_FRONTIER.name
    assert exhausted.fail_closed_reason is None




def test_explicit_pin_requires_reason_and_cannot_bypass_formal_transport_gate(practical_astra):
    claude = PRACTICAL_CLAUDE
    missing_reason = resolve_reviewer(
        ResolverInputs(author_model="gemini", pinned_candidate=claude.name, claude_account=HOST_ACCOUNT),
        ladder=((PRACTICAL_ASTRA, claude),),
    )
    assert missing_reason.selected is None
    assert "pressure_override_reason" in missing_reason.fail_closed_reason

    # An unsubscribed model is absent even when explicitly requested.
    unsafe = resolve_reviewer(
        ResolverInputs(
            author_model="gemini",
            pinned_candidate="composer-2.5",
            pressure_override_reason="native capacity incident",
            claude_account=HOST_ACCOUNT,
        ),
        ladder=((CLAUDE_CODE_REVIEW_ONLY,),),
    )
    assert unsafe.selected is None
    assert "unknown explicit reviewer pin" in unsafe.fail_closed_reason


def test_explicit_pin_may_override_ladder_preference_but_not_hard_gates():
    pin = CLAUDE_REVIEWER
    selected = resolve_reviewer(
        ResolverInputs(
            author_model="gpt-5.6-terra",
            author_family="openai",
            risk="medium",
            pinned_candidate=pin.name,
            pressure_override_reason="operator requested Opus dissent", claude_account=HOST_ACCOUNT,
        )
    )
    assert selected.selected is not None
    assert selected.selected.name == OPUS
    assert "explicit pressure override" in selected.substitution_note

    same_family = resolve_reviewer(
        ResolverInputs(
            author_model="claude-sonnet-5-5",
            author_family="anthropic",
            risk="medium",
            pinned_candidate=pin.name,
            pressure_override_reason="operator requested Opus dissent", claude_account=HOST_ACCOUNT,
        )
    )
    assert same_family.selected is None
    assert "hard eligibility" in same_family.fail_closed_reason
    assert next(item for item in same_family.trace if item.name == pin.name).status == "excluded"


def test_unknown_explicit_pin_fails_closed_before_candidate_walk():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="gpt-5.6-terra",
            pinned_candidate="not-a-catalog-candidate",
            pressure_override_reason="test", claude_account=HOST_ACCOUNT,
        )
    )
    assert resolution.selected is None
    assert resolution.trace == ()
    assert "unknown explicit reviewer pin" in resolution.fail_closed_reason


def test_kimi_k3_is_not_a_review_candidate_and_its_pin_fails_closed():
    """Formerly the explicit kimicc ACPX review participant; Kimi seats now admit web, UI and backend coding only."""
    assert "kimi-k3" not in REVIEW_CANDIDATES
    assert not [c for c in REVIEW_CANDIDATES.values() if c.family == "moonshot" and c.route in {"kimi", "kimicc"}]
    resolution = resolve_reviewer(
        ResolverInputs(author_model="codex", pinned_candidate="kimi-k3", pressure_override_reason="test pin", claude_account=HOST_ACCOUNT)
    )
    assert resolution.selected is None
    assert "unknown explicit reviewer pin" in resolution.fail_closed_reason


def test_glm_on_ladder_is_skipped_unless_explicitly_pinned():
    """Even if a caller still lists glm on a ladder, automatic resolve skips it."""
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="gpt-5.6-sol",
            author_family="openai",
            review_profile="infra",
            risk="medium",
            data_egress_policy="local_interactive",
            exact_head="f" * 40,
            claude_account=HOST_ACCOUNT,
        ),
        ladder=((GLM,), (CLAUDE_REVIEWER,)),
    )

    assert resolution.selected is not None
    assert resolution.selected.name == OPUS
    glm_entry = next(entry for entry in resolution.trace if entry.name == "glm-5.3")
    assert glm_entry.status == "excluded"
    assert "retired" in glm_entry.reason


def test_explicit_glm_pin_is_refused_after_subscription_retirement():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="gpt-5.6-sol",
            author_family="openai",
            review_profile="infra",
            risk="medium",
            data_egress_policy="local_interactive",
            exact_head="f" * 40,
            pinned_candidate="glm-5.3",
            pressure_override_reason="operator-requested glm-5.3 pin",
            claude_account=HOST_ACCOUNT,
        ),
    )
    assert resolution.selected is None
    assert "unknown explicit reviewer pin" in resolution.fail_closed_reason


def test_sealed_acpx_receipt_exposes_participant_and_credential_bucket_sharing():
    resolution = resolve_reviewer(ResolverInputs(author_model="claude", risk="high", exact_head="d" * 40, claude_account=HOST_ACCOUNT))
    selected = resolution.selected
    assert selected is not None
    assert selected.participant == "codex"
    assert selected.adapter_transport == "acp"
    assert selected.sealed_executable == "agent_runtime.runner:invoke_inter_agent"
    assert selected.quota_bucket == "codex:a"
    assert selected.credential_bucket == "codex:a"
    assert selected.quota_limit == selected.credential_limit == 1
    inputs = ResolverInputs(author_model="claude", risk="high", claude_account=HOST_ACCOUNT,
                            routing_snapshot={"agents": {"codex": {"status": "healthy"}},
                                "codex_accounts": {"codex:b": {"status": "healthy", "remaining_pct": 83}}})
    b = resolve_reviewer(inputs).selected
    assert b is not None and b.name == "openai_frontier_b"
    assert b.quota_bucket == b.credential_bucket == "codex:b"
    assert "--codex-account b-sub" in b.invocation
    a = resolve_reviewer(inputs, excluded_quota_buckets=frozenset({"codex:b"})).selected
    assert a is not None and a.name == "openai_frontier"
    assert a.quota_bucket == a.credential_bucket == "codex:a"

    # Kimi seats admit web, UI and backend coding only: no review candidate binds a Kimi participant.
    assert not [c for c in REVIEW_CANDIDATES.values() if c.participant in {"kimi", "kimicc"}]


def test_every_risk_ladder_has_unique_candidates_and_a_cross_family_outcome():
    for risk, ladder in REVIEW_LADDERS.items():
        names = [candidate.name for rung in ladder for candidate in rung]
        assert len(names) == len(set(names))
        resolution = resolve_reviewer(ResolverInputs(author_model="codex", risk=risk, claude_account=HOST_ACCOUNT))
        assert resolution.selected is not None
        assert resolution.selected.family != "openai"


@pytest.mark.parametrize("risk", ["medium", "low"])
def test_ladders_put_the_rotation_group_first(risk):
    ladder = REVIEW_LADDERS[risk]
    # Sol, Opus, Neon and Grok share the first rung. Every Neon seat the catalog
    # registers (one per AGY account) sits in that rung as one block right after the Opus seats, account a
    # first: a release that adds or drops a Neon account seat keeps passing, while a Neon seat left out of the
    # rotation, a Sonnet seat promoted into it or a reordered rung still fails.
    first_rung = [c.name for c in ladder[0]]
    assert [name for name in first_rung if name not in _NEON_SEATS] == [
        "openai_frontier_b",
        "openai_frontier",
        OPUS,
        *CLAUDE_AGY_SEATS,
        *GROK_LADDER_SEATS,
    ]
    neon_start = first_rung.index(OPUS) + 1 + len(CLAUDE_AGY_SEATS)
    neon_block = first_rung[neon_start : neon_start + len(_NEON_SEATS)]
    assert set(neon_block) == set(_NEON_SEATS)
    assert neon_block[0] == "gemini-4-neon-high"
    # A release that still offers Sonnet keeps it below the rotation; later releases retire it (machinery #2643).
    assert {c.concrete_model for rung in ladder[1:] for c in rung} <= {"claude-sonnet-5-5"}
    assert tuple(c.name for rung in ladder for c in rung if c.transport == "cursor") == CURSOR_TRANSPORT_REVIEWERS
    assert "muse" not in {c.name for rung in ladder for c in rung}
    assert "glm-5.3" not in {c.name for rung in ladder for c in rung}


def test_old_sonnet_record_still_resolves_anthropic_family():
    assert resolve_author_family("claude-sonnet-5") == "anthropic"
    assert "claude-sonnet-5" not in REVIEW_CANDIDATES


def test_contradictory_snapshot_surfaces_degraded_telemetry_reason():
    """Self-contradictory telemetry (healthy=true + status=unavailable) surfaces degraded_telemetry reason."""
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="claude-sonnet-5",
            author_family="anthropic",
            risk="medium",
            routing_snapshot={
                "agents": {
                    "codex": {"health": {"healthy": True}, "status": "unavailable"},
                }
            }, claude_account=HOST_ACCOUNT,
        )
    )
    codex_entry = next(entry for entry in resolution.trace if entry.name == "openai_frontier")
    assert codex_entry.status == "excluded"
    assert "degraded_telemetry" in codex_entry.reason
    assert "healthy=true, status=unavailable" in codex_entry.reason


def test_astra_authors_never_receive_openai_cross_family_review():
    for risk in ("low", "medium", "high", "critical"):
        resolution = resolve_reviewer(ResolverInputs(author_model="gpt-6.2-sol", risk=risk, claude_account=HOST_ACCOUNT))
        assert resolution.selected is not None
        assert resolution.selected.family != "openai"
        for entry in resolution.trace:
            if REVIEW_CANDIDATES[entry.name].family == "openai":
                assert entry.status == ("advisory_only" if entry.name in {"openai_frontier", "openai_frontier_b"} else "excluded")


def test_sealed_executable_catalog_and_resolver_parity():
    import dataclasses

    from lu_machinery.review.reviewer_resolver import _SEALED_REVIEW_EXECUTABLE, _hard_exclusion_reason

    assert _SEALED_REVIEW_EXECUTABLE == "agent_runtime.runner:invoke_inter_agent"
    for name, candidate in REVIEW_CANDIDATES.items():
        if candidate.formal_review_eligible:
            executable = (
                {"native_agy": "lu_machinery/dispatch.py", "native_muse": "lu_machinery/dispatch.py",
                 "native_opencode": "lu_machinery/dispatch.py"}.get(
                    candidate.adapter_transport, _SEALED_REVIEW_EXECUTABLE
                )
            )
            assert candidate.sealed_executable == executable, (
                f"{name} sealed_executable {candidate.sealed_executable!r} != {_SEALED_REVIEW_EXECUTABLE!r}"
            )
            # Normal inputs pass sealed_executable hard exclusion
            inputs = ResolverInputs(
                author_model="gemini",
                risk="medium",
                formal_review=True,
                review_profile="code", claude_account=HOST_ACCOUNT,
            )
            reason = _hard_exclusion_reason(candidate, inputs)
            assert reason != "candidate is not bound to the sealed ACP executable"

            # Tampered executable is rejected
            mismatched = dataclasses.replace(candidate, sealed_executable="other.module:func")
            expected = (
                {
                    "native_agy": "native AGY review endpoint identity is invalid",
                    "native_muse": "native Muse review endpoint identity is invalid",
                    "native_opencode": "Gemini API review endpoint identity is invalid",
                }.get(candidate.adapter_transport, "candidate is not bound to the sealed ACP executable")
            )
            assert _hard_exclusion_reason(mismatched, inputs) == expected


def _seat_trace(resolution, prefix):
    return {entry.name: entry for entry in resolution.trace if entry.name.startswith(prefix)}


# The Grok seat these subject-seat cases used retired (GROK-CANCEL-1110). Muse retired
# after that (MUSE-RETIRE-1112) and is no longer a review candidate; Codex remains.
def test_resolve_reviewer_subject_seat_for_muse_adapter_never_selects_muse():
    """A Muse adapter path cannot select the retired Muse seat."""
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="claude",
            risk="medium",
            owned_paths=("lu_machinery/agent_runtime/adapters/muse.py",), claude_account=HOST_ACCOUNT,
        ),
        ladder=REVIEW_LADDERS["medium"],
    )
    assert resolution.fail_closed_reason is None
    assert resolution.selected is not None
    assert resolution.selected.family == "openai"
    assert _seat_trace(resolution, "muse") == {}


def test_resolve_reviewer_subject_seat_blocks_codex_for_its_adapter():
    """The #8912 shape (an adapter change, infra domain) at medium risk."""
    without = resolve_reviewer(
        ResolverInputs(
            author_model="claude-opus-5-5",
            domain="infra",
            risk="medium",
            claude_account=HOST_ACCOUNT,
        ),
    )
    assert without.selected.concrete_model == "gpt-6.2-sol"

    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="claude-opus-5-5",
            domain="infra",
            risk="medium",
            owned_paths=("lu_machinery/agent_runtime/adapters/codex.py",), claude_account=HOST_ACCOUNT,
        ),
    )
    assert resolution.selected is None or resolution.selected.family != "openai"
    for name in ("openai_frontier", "openai_frontier_b"):
        entry = next(entry for entry in resolution.trace if entry.name == name)
        assert entry.status == "excluded"
        assert "subject exclusion" in entry.reason
        assert "subject seat codex" in entry.reason


def test_resolve_reviewer_explicit_subject_family_excludes_meta_without_guessing_paths():
    resolution = resolve_reviewer(
        ResolverInputs(author_model="claude", risk="medium", subject_families=frozenset({"meta"}), claude_account=HOST_ACCOUNT),
        ladder=REVIEW_LADDERS["medium"],
    )
    assert resolution.selected is not None
    assert resolution.selected.family != "meta"
    assert all(entry.family != "meta" for entry in resolution.trace)


def test_resolve_reviewer_without_subject_information_matches_empty_subject_fields():
    """AC-02: explicit empty subject inputs do not change the trace."""
    authors = (
        dict(author_model="claude", risk="medium"),
        dict(author_model="claude", risk="high"),
        dict(author_model="codex", risk="high"),
        dict(author_model="codex:gpt-6.2-sol", risk="high", domain="infra"),
        dict(author_model="cursor:auto", risk="medium"),
        dict(author_model="kimi-code/k3", risk="critical"),
        dict(author_model="pool", risk="low"),
        dict(author_model="gpt-5.6-terra", risk="high"),
    )
    for kwargs in authors:
        plain = resolve_reviewer(ResolverInputs(**kwargs, claude_account=HOST_ACCOUNT))
        empty = resolve_reviewer(
            ResolverInputs(
                **kwargs,
                subject_seats=frozenset(),
                subject_families=frozenset(),
                owned_paths=(),
                subject_evidence=(), claude_account=HOST_ACCOUNT,
            )
        )
        assert plain == empty, kwargs


def test_resolve_reviewer_ambiguous_adapter_defaults_without_guessing_subject():
    shared = "lu_machinery/agent_runtime/adapters/acpx.py"
    unknown = prepare_subject_exclusion(owned_paths=(shared,))
    assert unknown.seats == unknown.families == frozenset()
    assert unknown.evidence == ()
    assert unknown.fail_closed_reason is None
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="high",
            owned_paths=("lu_machinery/agent_runtime/adapters/acpx.py",), claude_account=HOST_ACCOUNT,
        )
    )
    assert resolution.fail_closed_reason is None
    assert resolution.selected is not None
    assert resolution.selected.family != "openai"
    assert resolution.resolved_risk == "critical"
    assert resolution == resolve_reviewer(ResolverInputs(author_model="codex", risk="critical", claude_account=HOST_ACCOUNT))

    known = prepare_subject_exclusion(
        owned_paths=(shared, "lu_machinery/agent_runtime/adapters/grok_build.py"),
    )
    assert known.seats == {"grok"}
    assert known.families == frozenset()
    assert known.evidence == ("lu_machinery/agent_runtime/adapters/grok_build.py",)
    assert known.fail_closed_reason is None

    explicit = resolve_reviewer(
        ResolverInputs(
            author_model="claude",
            risk="high",
            subject_seats=frozenset({"grok"}),
            owned_paths=("lu_machinery/agent_runtime/adapters/acpx.py",), claude_account=HOST_ACCOUNT,
        )
    )
    assert explicit.fail_closed_reason is None
    assert explicit.selected is not None
    assert explicit.selected.family != "xai"


def test_resolve_reviewer_subject_seat_kimi_does_not_exclude_composer():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="medium",
            owned_paths=("site/src/app.ts",),
            subject_seats=frozenset({"kimi"}),
            claude_account=HOST_ACCOUNT,
        )
    )
    assert not [entry for entry in resolution.trace if entry.quota_bucket == "kimi"]
    assert "composer-2.5" not in {entry.name for entry in resolution.trace}


def test_resolve_reviewer_subject_seat_cursor_excludes_cursor_transport_only():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            risk="medium",
            subject_seats=frozenset({"cursor"}),
            claude_account=HOST_ACCOUNT,
        )
    )
    # The Cursor subject governs the Grok reviewer on either transport.
    native = next(entry for entry in resolution.trace if entry.name == OPUS)
    assert "subject exclusion" not in (native.reason or "")
    assert tuple(entry.name for entry in resolution.trace if entry.transport == "cursor") == CURSOR_TRANSPORT_REVIEWERS
    grok = [entry for entry in resolution.trace if entry.name == GROK_REVIEWER]
    assert tuple(entry.name for entry in grok) == GROK_LADDER_SEATS
    assert all(entry.status == "excluded" and "subject exclusion" in (entry.reason or "") for entry in grok)
    assert "composer-2.5" not in {entry.name for entry in resolution.trace}


def test_normalize_muse_subject_seat_and_meta_family():
    """Muse still normalizes as a subject, and the retired model is not a reviewer."""
    assert normalize_subject_seat("muse") == "muse"
    assert normalize_subject_family("meta") == "meta"
    assert "muse" not in REVIEW_CANDIDATES
    for risk in ("low", "medium", "high", "critical"):
        assert "muse" not in {c.name for rung in REVIEW_LADDERS[risk] for c in rung}
        pinned = resolve_reviewer(ResolverInputs(
            author_model="gpt-6.2-sol", risk=risk, claude_account=HOST_ACCOUNT,
            pinned_candidate="muse", pressure_override_reason="fixture",
        ))
        assert pinned.selected is None
        assert pinned.fail_closed_reason == "unknown explicit reviewer pin 'muse'"


@pytest.mark.parametrize("data_egress_policy", [None, "private_repo", "public_only"])
def test_muse_formal_review_eligibility_must_stay_limited_to_low_medium_code_review(data_egress_policy):
    """Retired Muse is not a formal reviewer at any risk or egress policy."""
    assert "muse" not in REVIEW_CANDIDATES
    inputs = ResolverInputs(
        author_model="gpt-6.2-sol", review_profile="code", formal_review=True,
        data_egress_policy=data_egress_policy, claude_account=HOST_ACCOUNT,
        pinned_candidate="muse", pressure_override_reason="explicit Muse formal-review control",
    )
    for risk in ("low", "medium", "high", "critical"):
        refused = replace(inputs, risk=risk)
        result = resolve_reviewer(refused)
        assert result.selected is None
        assert result.fail_closed_reason == "unknown explicit reviewer pin 'muse'"
    security = replace(inputs, risk="low", changed_paths=("lu_machinery/hooks/admission.py",))
    assert resolve_reviewer(security).selected is None


@pytest.mark.parametrize("risk", ["low", "medium"])
@pytest.mark.parametrize("profile", ["code", "infra"])
def test_low_medium_resolves_to_muse_when_healthy(risk, profile):
    """A healthy Muse lane is not a reviewer after MUSE-RETIRE-1112."""
    inputs = ResolverInputs(
        author_model="claude-opus-5-5",
        risk=risk,
        review_profile=profile,
        routing_snapshot={"agents": {"muse": {"status": "healthy"}}},
        claude_account=HOST_ACCOUNT,
    )
    result = resolve_reviewer(inputs)
    assert result.selected is not None
    assert result.selected.name == "openai_frontier"
    assert result.selected.concrete_model == "gpt-6.2-sol"
    assert result.selected.family == "openai"
    assert "muse" not in {entry.name for entry in result.trace}
    assert result.substitution_note is None


def test_muse_not_selected_when_health_is_unknown_or_unhealthy():
    unknown = resolve_reviewer(
        ResolverInputs(
            author_model="claude-opus-5-5",
            risk="medium",
            review_profile="code",
            routing_snapshot=None,
            claude_account=HOST_ACCOUNT,
        )
    )
    assert unknown.selected.name != "muse"
    assert unknown.selected.family == "openai"

    unhealthy = resolve_reviewer(
        ResolverInputs(
            author_model="claude-opus-5-5",
            risk="medium",
            review_profile="code",
            routing_snapshot={"agents": {"muse": {"status": "unhealthy"}}},
            claude_account=HOST_ACCOUNT,
        )
    )
    assert unhealthy.selected.name != "muse"
    assert unhealthy.selected.family == "openai"

    exhausted = resolve_reviewer(
        ResolverInputs(
            author_model="gemini-4-hydrogen-medium",
            risk="low",
            review_profile="infra",
            structural=True,
            routing_snapshot={
                "diagnostics": {"stale": False},
                "agents": {
                    "codex": {"status": "unhealthy"},
                    "cursor": {"status": "unhealthy"},
                    "claude": {"status": "unhealthy"},
                    "grok": {"status": "unhealthy"},
                    "agy": {"status": "unhealthy"},
                    "gemini": {"status": "unhealthy"},
                    "muse": {"status": "unavailable"},
                },
            },
            claude_account=HOST_ACCOUNT,
        )
    )
    assert exhausted.selected is None

    near_cap = resolve_reviewer(
        ResolverInputs(
            author_model="gemini-4-hydrogen-medium",
            risk="low",
            review_profile="infra",
            structural=True,
            routing_snapshot={
                "diagnostics": {"stale": False},
                "agents": {
                    "codex": {"status": "unhealthy"},
                    "cursor": {"status": "unhealthy"},
                    "claude": {"status": "unhealthy"},
                    "grok": {"status": "unhealthy"},
                    "agy": {"status": "unhealthy"},
                    "gemini": {"status": "unhealthy"},
                    "muse": {"status": "healthy", "health": {"healthy": True}, "remaining_pct": 5},
                },
            },
            claude_account=HOST_ACCOUNT,
        )
    )
    assert near_cap.selected is None


@pytest.mark.parametrize(
    "normalize,value,message",
    [
        (normalize_subject_seat, "not-a-seat", "unknown subject seat"),
        (normalize_subject_family, "not-a-family", "unknown subject family"),
    ],
)
def test_unknown_subject_values_fail_closed(normalize, value, message):
    with pytest.raises(ValueError, match=message):
        normalize(value)


@pytest.mark.parametrize(
    "changes,expected",
    [
        ({"route": "muse"}, True),
        ({"name": "muse"}, True),
        ({"family": "meta"}, True),
        ({"route": "MUSE", "name": "MUSE", "family": "META"}, True),
        ({"route": "openai", "name": "openai", "family": "openai"}, False),
        ({"route": "anthropic", "name": "anthropic", "family": "anthropic"}, False),
        ({"route": "xai", "name": "xai", "family": "xai"}, False),
        ({"route": "muse-other", "name": "muse-other", "family": "unknown"}, False),
    ],
)
def test_muse_subject_matcher(changes, expected):
    candidate = replace(OPENAI_FRONTIER, **changes)
    assert candidate_matches_subject_seat(candidate, "muse") is expected


def test_muse_adapter_infers_registry_subject_without_explicit_metadata():
    inputs = ResolverInputs(
        author_model="codex",
        risk="high",
        owned_paths=("lu_machinery/agent_runtime/adapters/muse.py",),
        claude_account=HOST_ACCOUNT,
    )
    subject = prepare_subject_exclusion(owned_paths=inputs.owned_paths)
    assert subject.seats == {"muse"}
    assert subject.families == frozenset()
    assert subject.evidence == inputs.owned_paths
    inferred = resolve_reviewer(inputs)
    assert inferred.fail_closed_reason is None
    assert inferred.selected is not None
    assert inferred.selected.family != "openai"
    assert not candidate_matches_subject_seat(inferred.selected, "muse")

    explicit = resolve_reviewer(replace(inputs, subject_seats=frozenset({"muse"})))
    assert explicit.fail_closed_reason is None
    assert explicit.selected is not None
    assert inferred == explicit


def test_resolve_reviewer_unknown_subject_seat_and_family_fail_closed():
    bad_seat = resolve_reviewer(ResolverInputs(author_model="codex", subject_seats=frozenset({"not-a-seat"}), claude_account=HOST_ACCOUNT))
    assert bad_seat.selected is None
    assert bad_seat.trace == ()
    assert "unknown subject seat" in bad_seat.fail_closed_reason

    bad_family = resolve_reviewer(ResolverInputs(author_model="codex", subject_families=frozenset({"not-a-family"}), claude_account=HOST_ACCOUNT))
    assert bad_family.selected is None
    assert "unknown subject family" in bad_family.fail_closed_reason


def test_resolve_reviewer_subject_seat_pin_cannot_select_the_governed_seat():
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="claude",
            risk="high",
            subject_seats=frozenset({"codex-desktop"}),
            pinned_candidate="openai_frontier",
            pressure_override_reason="operator pin", claude_account=HOST_ACCOUNT,
        )
    )
    # The retired Grok seat this case used (GROK-CANCEL-1110) is replaced by the Codex seat and alias.
    assert resolution.selected is None
    assert "hard eligibility" in resolution.fail_closed_reason
    codex = next(entry for entry in resolution.trace if entry.name == "openai_frontier")
    assert codex.status == "excluded"
    assert "subject seat codex" in codex.reason


@pytest.mark.repo_wide
def test_resolve_reviewer_classifies_every_adapter_and_reviewer_hook():
    from lu_machinery.common.repo_root import machinery_path
    from lu_machinery.review.subject_seat import KNOWN_SUBJECT_SEATS, adapter_subject_index, classify_owned_path

    repo = Path(__file__).resolve().parent.parent
    expected = {
        "__init__.py": None,
        "_output_schema.py": None,
        "_template.py": None,
        "acpx.py": None,
        "agy.py": "agy",
        "base.py": None,
        "claude.py": "claude",
        "codex.py": "codex",
        "codex_events.py": "codex",
        "cursor.py": "cursor",
        "deepseek.py": "deepseek",
        "gemini.py": "gemini",
        "glm.py": "glm",
        "grok_build.py": "grok",
        "muse.py": "muse",
    }
    adapter_dir = machinery_path("agent_runtime/adapters")
    found = sorted(path.name for path in adapter_dir.glob("*.py"))
    assert found == sorted(expected)
    for name, seat in expected.items():
        classified = classify_owned_path(f"lu_machinery/agent_runtime/adapters/{name}")
        if seat is None:
            assert classified.kind == "ambiguous", name
        else:
            assert classified.kind == "seat", name
            assert classified.seats == frozenset({seat})
            assert seat in KNOWN_SUBJECT_SEATS

    hooks = {
        "lu_machinery/agent_runtime/grok_hook_bridge.py": "grok",
        "lu_machinery/hooks/apply_grok_hook_profile.py": "grok",
        "lu_machinery/agent_runtime/profiles/acpx-grok-read-only.md": "grok",
        "lu_machinery/agent_runtime/profiles/acpx-grok-sealed-review.md": "grok",
        "lu_machinery/agent_runtime/codex_hook_entry.sh": "codex",
        "lu_machinery/agent_runtime/codex_hook_policy.py": "codex",
        "lu_machinery/agent_runtime/codex_hook_probe.py": "codex",
        "agents_extensions/codex/hooks.json": "codex",
    }
    released_hooks = {
        f"lu_machinery/agent_runtime/{name}"
        for name in ("codex_hook_entry.sh", "codex_hook_policy.py", "codex_hook_probe.py")
    }
    for rel, seat in hooks.items():
        if rel.startswith("lu_machinery/"):
            assert not (repo / rel).exists(), rel
            assert machinery_path(rel.removeprefix("lu_machinery/")).is_file(), rel
        else:
            assert (repo / rel).is_file(), rel
        classified = classify_owned_path(rel)
        if seat is None:
            assert classified.kind == "ambiguous", rel
        else:
            assert classified == type(classified)("seat", frozenset({seat}), seat)

    for seats in adapter_subject_index().values():
        assert seats <= KNOWN_SUBJECT_SEATS
    assert classify_owned_path("lu_machinery/dispatcher/providers/opencode.py").seats == frozenset({"deepseek"})


_AUTHOR_MODELS = {
    "openai": "gpt-6.2-sol",
    "anthropic": "claude-opus-5-5",
    "google": "gemini-4-hydrogen-medium",
    "xai": "grok-4.7",
    "moonshot": "composer-2.5",
    "zhipu": "glm-5.3",
    "poolside": "poolside/laguna-s-2.1",
    "deepseek": "deepseek-v4.1-flash",
    "qwen": "qwen/qwen3.6-plus",
}


@pytest.fixture(scope="module")
def review_candidate_catalog():
    return expanded_legacy_view()["review_candidates"]


@pytest.mark.parametrize("family,author", _AUTHOR_MODELS.items())
@pytest.mark.parametrize("risk", ["critical", "high", "medium", "low"])
@pytest.mark.parametrize("profile", ["code", "infra"])
def test_every_author_family_risk_profile_pick(family, author, risk, profile, review_candidate_catalog):
    # With no recent reviews, the rotation group's catalog order decides among eligible seats.
    sol_exclusions = review_candidate_catalog["openai_frontier"].get("excluded_author_families_by_profile", {})
    expected = OPUS if family == "openai" or family in sol_exclusions.get(profile, ()) else "gpt-6.2-sol"
    resolution = resolve_reviewer(ResolverInputs(author_model=author, risk=risk, review_profile=profile, claude_account=HOST_ACCOUNT))
    assert resolution.fail_closed_reason is None
    assert resolution.selected.concrete_model == expected
    assert resolution.selected.family != family


@pytest.mark.parametrize("profile", ["code", "infra"])
@pytest.mark.parametrize(
    "primary,last_resort", [("openai_frontier", OPUS), (OPUS, "openai_frontier")]
)
def test_last_resort_never_beats_eligible_sol_or_opus(profile, primary, last_resort, review_candidate_catalog):
    # No author exclusions: the last resort must be eligible whatever the host catalog adds.
    fallback = replace(
        REVIEW_CANDIDATES[last_resort], last_resort=True, excluded_profile_author_families=frozenset()
    )
    first = REVIEW_CANDIDATES[primary]
    inputs = ResolverInputs(
        author_model=_AUTHOR_MODELS["xai"], risk="medium", review_profile=profile, claude_account=HOST_ACCOUNT
    )
    # Higher load and a reversed ladder must not put the last resort ahead of an eligible primary.
    ladder = ((fallback,), (first,))
    snapshot = {"agents": {first.route: {"status": "healthy", "scheduler": {"completed_input_bytes": 999999}}}}
    assert resolve_reviewer(inputs, ladder=ladder, runtime_state=snapshot).selected.name == primary

    exclusions = review_candidate_catalog[primary].get("excluded_author_families_by_profile", {})
    expected = fallback.name if "google" in exclusions.get(profile, ()) else primary
    google_inputs = replace(inputs, author_model=_AUTHOR_MODELS["google"])
    resolution = resolve_reviewer(google_inputs, ladder=ladder, runtime_state=snapshot)
    assert resolution.selected.name == expected

    # Only the first model is unhealthy; the shared provider remains available.
    resolution = resolve_reviewer(
        replace(inputs, routing_snapshot={primary: "unhealthy"}), ladder=((first,), (fallback,))
    )
    assert resolution.selected.name == fallback.name
    assert "last resort" in resolution.substitution_note


_SOL_OPUS = {"gpt-6.2-sol", OPUS}
# Neon follows Sol and Opus in the HIGH rotation group's catalog order: with no recent reviews it
# reviews only when Sol and Opus cannot.
_HIGH_REVIEWERS = _SOL_OPUS | {"gemini-4-neon"}
_HIGH_SEATS = {
    "openai_frontier_b",
    "openai_frontier",
    OPUS,
    *CLAUDE_AGY_SEATS,
    *_NEON_SEATS,
    *GROK_LADDER_SEATS,
}
_SOL_UNAVAILABLE = {"codex": "unhealthy"}
# (author, Sol state, profile) -> expected concrete reviewer (excluding the two
# Sol-unavailable infra Claude-author cases covered in machinery NEON-SOLTIER-1120).
_HIGH_DENOMINATOR = {
    (author, sol, profile): (
        ("gpt-6.2-sol" if sol == "healthy" else "gemini-4-neon")
        if author in {"claude-opus-5-5", "claude-sonnet-5-5"}
        else ("gpt-6.2-sol" if author in {"grok-4.7", "composer-2.5"} and sol == "healthy" else OPUS)
    )
    for author in ("claude-opus-5-5", "claude-sonnet-5-5", "gpt-6.2-sol", "gpt-6-luna", "grok-4.7", "composer-2.5")
    for sol in ("healthy", "unavailable")
    for profile in ("code", "infra")
    if not (author in {"claude-opus-5-5", "claude-sonnet-5-5"} and sol == "unavailable" and profile == "infra")
}


def _force_agy_account_usable(monkeypatch, usable: bool) -> None:
    """Pin the host's AGY account readiness, which the resolver otherwise reads from this machine's bindings."""
    # The resolver excludes a Neon seat pinned to an AGY account the host cannot dispatch on (binding, login or
    # recent rate limits), so a runner without that account's binding resolves differently from the fleet host.
    # raising=False: a machinery release that predates the probe has nothing to pin.
    monkeypatch.setattr(reviewer_resolver, "_agy_account_usable", lambda candidate: usable, raising=False)


@pytest.mark.parametrize("key", sorted(_HIGH_DENOMINATOR))
def test_high_risk_resolves_to_sol_or_opus(key, review_candidate_catalog, monkeypatch):
    """Sol and Opus precede Neon, with native Grok as a catalog-gated fallback.

    The Neon-expecting cases fail on a host without the pinned AGY account's binding unless readiness is pinned.
    """
    _force_agy_account_usable(monkeypatch, True)
    author, sol, profile = key
    snapshot = _SOL_UNAVAILABLE if sol == "unavailable" else None
    resolution = resolve_reviewer(
        ResolverInputs(author_model=author, risk="high", review_profile=profile, routing_snapshot=snapshot, claude_account=HOST_ACCOUNT)
    )
    expected = _HIGH_DENOMINATOR[key]
    assert {entry.name for entry in resolution.trace} <= _HIGH_SEATS
    # Neon is the only seat after Sol and Opus. Each Neon seat (one per AGY account) has its own review
    # profiles, so a seat whose catalog entry omits this profile must be excluded for that reason even when a
    # sibling seat admits it; a resolver that lets such a seat through reviews on the wrong account.
    neon_without_profile = [name for name in _NEON_SEATS if profile not in review_candidate_catalog[name]["review_profiles"]]
    if expected == _NEON_MODEL:
        for name in neon_without_profile:
            neon = next(entry for entry in resolution.trace if entry.name == name)
            assert neon.status == "excluded"
            assert neon.reason.startswith("review profile exclusion:")
        if resolution.selected is not None and resolution.selected.concrete_model == _NEON_MODEL:
            assert resolution.selected.name not in neon_without_profile
    if expected == _NEON_MODEL and len(neon_without_profile) == len(_NEON_SEATS):
        grok = expanded_legacy_view()["review_scheduler"]["endpoints"]["grok"]
        if grok["formal_review_eligible"]:
            assert resolution.selected is not None
            assert resolution.selected.name == "grok-4.7-native"
            assert resolution.selected.concrete_model == "grok-4.7"
            assert resolution.selected.transport == "native_grok"
        else:
            assert resolution.selected is None
        return

    assert resolution.selected is not None
    assert resolution.selected.concrete_model == expected
    assert resolution.selected.concrete_model in _HIGH_REVIEWERS
    assert resolution.selected.transport in {"native_codex", "native_claude", "agy"}


_ACCOUNT_PINNED_NEON_SEATS = tuple(
    name for name in _NEON_SEATS if "--agy-account" in REVIEW_CANDIDATES[name].invocation
)


@pytest.mark.skipif(not _ACCOUNT_PINNED_NEON_SEATS, reason="installed machinery has no Neon seat pinned to an AGY account")
@pytest.mark.parametrize("seat", _ACCOUNT_PINNED_NEON_SEATS)
def test_neon_seat_on_an_unusable_agy_account_is_excluded_not_selected(seat, monkeypatch):
    """A seat pinned to an AGY account the host cannot dispatch on is excluded, never returned as the reviewer.

    Defect class: the resolver returns an account pin that dispatch then refuses at launch.
    """
    _force_agy_account_usable(monkeypatch, False)
    # Sol is unavailable and Opus shares the Sonnet author's family, so a Neon seat is the only one left.
    resolution = resolve_reviewer(
        ResolverInputs(
            author_model="claude-sonnet-5-5", risk="high", review_profile="code",
            routing_snapshot=_SOL_UNAVAILABLE, claude_account=HOST_ACCOUNT,
        )
    )
    entry = next(entry for entry in resolution.trace if entry.name == seat)
    assert entry.status == "excluded"
    assert entry.reason.startswith("AGY_ACCOUNT_UNUSABLE")
    assert resolution.selected is None or resolution.selected.name != seat


_HIGH_RISK_RULE = f"a formal review at high risk is performed only by gpt-6.2-sol, {OPUS}"
# Synthetic seat outside the high-risk list: a release need not offer a real one. It drops the catalog's
# author exclusions, which a host's runtime catalog can extend and which are checked before the high-risk rule.
OUTSIDE_HIGH_RISK = replace(
    OPENAI_FRONTIER,
    name="synthetic-terra",
    concrete_model="gpt-6.1-terra",
    excluded_profile_author_families=frozenset(),
)


@pytest.mark.parametrize("profile", ["code", "infra"])
def test_high_risk_pin_and_custom_ladder_refuse_seats_outside_sol_and_opus(profile, monkeypatch):
    """#9538: the rule is an eligibility gate, so neither a pin nor a caller ladder bypasses it."""
    name = OUTSIDE_HIGH_RISK.name
    monkeypatch.setitem(REVIEW_CANDIDATES, name, OUTSIDE_HIGH_RISK)
    inputs = ResolverInputs(author_model="grok-4.7", review_profile=profile, domain=profile, risk="high", claude_account=HOST_ACCOUNT)
    pinned = resolve_reviewer(replace(inputs, pinned_candidate=name, pressure_override_reason="pressure probe"))
    assert pinned.selected is None
    assert pinned.fail_closed_reason == f"explicit reviewer pin {name!r} failed a hard eligibility gate"
    assert {entry.name: entry.reason for entry in pinned.trace}[name].startswith(_HIGH_RISK_RULE)
    custom = resolve_reviewer(inputs, ladder=((REVIEW_CANDIDATES[name],),))
    assert custom.selected is None
    assert custom.trace[0].status == "excluded" and custom.trace[0].reason.startswith(_HIGH_RISK_RULE)
    medium = evaluate_candidate(REVIEW_CANDIDATES[name], replace(inputs, risk="medium"))
    assert medium.reason is None or not medium.reason.startswith(_HIGH_RISK_RULE)


@pytest.mark.parametrize("profile", ["code", "infra"])
def test_high_risk_opus_pin_is_still_admitted(profile):
    inputs = ResolverInputs(
        author_model="gpt-6.2-sol",
        review_profile=profile,
        domain=profile,
        risk="high",
        pinned_candidate=OPUS,
        pressure_override_reason="pressure probe", claude_account=HOST_ACCOUNT,
    )
    assert resolve_reviewer(inputs).selected.name == OPUS


def test_advisory_resolution_is_outside_the_formal_high_risk_rule():
    """Defect class: the formal high-risk reviewer list is applied to an advisory evaluation."""
    inputs = ResolverInputs(author_model="grok-4.7", risk="high", formal_review=False, claude_account=HOST_ACCOUNT)
    assert evaluate_candidate(OUTSIDE_HIGH_RISK, inputs).status == "eligible"


@pytest.mark.parametrize("risk", ["low", "medium", "high"])
@pytest.mark.parametrize("profile", ["code", "infra"])
@pytest.mark.parametrize("launcher_path", ["scripts/dispatch.py", "scripts/delegate.py"])
def test_security_diff_has_critical_floor_before_ladder_selection(risk, profile, launcher_path):
    inputs = ResolverInputs(
        author_model="gpt-6.2-sol",
        risk=risk,
        review_profile=profile,
        changed_paths=(launcher_path,),
        owned_paths=("site/src/app.ts",), claude_account=HOST_ACCOUNT,
    )
    result = resolve_reviewer(inputs)
    assert result.resolved_risk == "critical"
    assert result.selected.concrete_model == OPUS
    assert "critical_review" in REVIEW_CANDIDATES[result.selected.name].model_roles
    assert {entry.name for entry in result.trace} == {
        candidate.name for rung in REVIEW_LADDERS["critical"] for candidate in rung
    }
    assert inputs.risk == risk  # Caller input is immutable.


@pytest.mark.parametrize("risk", ["low", "medium", "high"])
@pytest.mark.parametrize("candidate", [PRACTICAL_CLAUDE])
@pytest.mark.parametrize("launcher_path", ["scripts/dispatch.py", "scripts/delegate.py"])
def test_security_floor_cannot_be_bypassed_by_pin_custom_ladder_or_direct_evaluation(
    risk, candidate, launcher_path, practical_astra
):
    inputs = ResolverInputs(author_model="gpt-6.2-sol", risk=risk, changed_paths=(launcher_path,), claude_account=HOST_ACCOUNT)
    direct = evaluate_candidate(candidate, inputs)
    assert direct.status == "excluded" and direct.reason
    custom = resolve_reviewer(inputs, ladder=((candidate,),))
    assert custom.resolved_risk == "critical"
    assert custom.selected is None and custom.fail_closed_reason
    assert custom.trace[0].reason
    pinned = resolve_reviewer(replace(inputs, pinned_candidate=candidate.name, pressure_override_reason="bypass probe"))
    assert pinned.resolved_risk == "critical"
    assert pinned.selected is None and pinned.fail_closed_reason


@pytest.mark.parametrize("launcher_path", ["scripts/dispatch.py", "scripts/delegate.py"])
def test_changed_paths_take_precedence_over_security_owned_paths(launcher_path):
    inputs = ResolverInputs(
        author_model="gpt-6.2-sol", risk="low", changed_paths=("site/src/app.ts",), owned_paths=(launcher_path,), claude_account=HOST_ACCOUNT
    )
    assert resolve_reviewer(inputs).resolved_risk == "low"


@pytest.mark.parametrize("launcher_path", ["scripts/dispatch.py", "scripts/delegate.py"])
def test_security_qualified_reviewer_unavailable_refuses_without_downgrade(launcher_path):
    result = resolve_reviewer(
        ResolverInputs(
            author_model="gpt-6.2-sol",
            risk="low",
            changed_paths=(launcher_path,),
            routing_snapshot={
                "claude": "unhealthy",
                "agy": "unhealthy",
                # AGY account b reads only its own pool row, never the flat agy alias.
                "agy:gemini:b": "unhealthy",
                "grok": "unhealthy",
                "cursor": "unhealthy",
            },
            claude_account=HOST_ACCOUNT,
        )
    )
    assert result.resolved_risk == "critical"
    assert result.selected is None and result.fail_closed_reason
    assert all(entry.reason for entry in result.trace)


@pytest.mark.parametrize("risk", ["low", "medium", "high", "critical"])
def test_ordinary_paths_preserve_resolution(risk):
    inputs = ResolverInputs(author_model="gpt-6.2-sol", risk=risk, claude_account=HOST_ACCOUNT)
    assert resolve_reviewer(inputs) == resolve_reviewer(replace(inputs, changed_paths=("site/src/app.ts",)))


# --- #9517: near-cap lanes with a published credit balance -------------------

# Captured at import, before the conftest autouse fixture stubs the reader.
_REAL_RATE_LIMIT_READER = credit_lane.read_recent_rate_limits


# The probe reading a published credit leaf rests on; relief is re-checked against it (#9740 F6).
_FRESH_PROBE = {"freshness": "fresh", "age_s": 60.0}


def _credit_codex(credit: dict | None, *, diagnostics: dict | None = None, **overrides) -> dict:
    """A near-cap, healthy Codex routing-budget record with a fresh probe, publishing ``credit``.

    The record carries the inputs the producer computed ``credit`` from (remaining
    allowance, raw balance and its fetch time): relief is re-decided from them (#9740).
    """
    evidence = credit.get("evidence") if isinstance(credit, dict) else None
    fetched = (evidence or {}).get("credit_fetched_at") or (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    record = {
        "status": "near_cap",
        "health": {"healthy": True},
        "remaining_pct": 1.0,
        "credit_balance": 62500.0,
        "fetched_at": fetched,
        **_FRESH_PROBE,
        **overrides,
    }
    if credit is not None:
        record["credit"] = credit
    snapshot: dict = {"agents": {"codex": record}, "diagnostics": {"stale": False}}
    if diagnostics is not None:
        snapshot["diagnostics"] = diagnostics
    return snapshot


def _published_credit(*, fetched_at: datetime | None = None) -> dict:
    """The credit field routing-budget publishes, computed by credit_lane itself (conftest: no rate limits)."""
    now = datetime.now(UTC)
    fetched = (fetched_at or now - timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
    info = {
        "remaining_pct": 1.0,
        "freshness": "fresh",
        "age_s": 60.0,
        "credit_balance": 62500.0,
        "codexbar": {"weekly_remaining_pct": 1.0, "freshness": "fresh", "age_s": 60.0, "fetched_at": fetched},
    }
    return credit_lane.lane_credit_state("codex", info, credit_lane.load_policy(), now=now)


def test_near_cap_codex_does_not_require_credit_relief():
    inputs = ResolverInputs(author_model="claude-opus-5-5", risk="high", routing_snapshot=_credit_codex(_published_credit()), claude_account=HOST_ACCOUNT)
    result = evaluate_candidate(OPENAI_FRONTIER, inputs)
    assert result.status == "eligible"
    assert result.health == "healthy"
    assert result.credit is None
    assert resolve_reviewer(inputs).selected.name == "openai_frontier"


@pytest.mark.parametrize(
    "credit",
    [
        None,
        {"state": credit_lane.CREDIT_USE_UNCONFIRMED, "reason": "recent rate limit"},
        {"state": credit_lane.CREDITS_UNVERIFIED, "reason": "credit probe freshness=stale"},
        {"state": credit_lane.CREDITS_EXHAUSTED, "reason": "credit balance 0"},
        {"state": credit_lane.POLICY_ERROR, "reason": "credit-lane policy unreadable"},
        {"state": credit_lane.PLAN_UNKNOWN, "reason": "plan allowance unknown"},
        {"state": credit_lane.NOT_CONFIGURED},
    ],
    ids=[
        "no-credit-field",
        "use-unconfirmed",
        "unverified",
        "exhausted",
        "policy-error",
        "plan-unknown",
        "not-configured",
    ],
)
def test_near_cap_without_usable_credits_still_admits_sol(credit):
    inputs = ResolverInputs(author_model="claude-opus-5-5", risk="high", routing_snapshot=_credit_codex(credit), claude_account=HOST_ACCOUNT)
    result = evaluate_candidate(OPENAI_FRONTIER, inputs)
    assert result.status == "eligible"
    assert result.credit is None


def test_flat_near_cap_map_without_allowance_stays_unknown():
    inputs = ResolverInputs(author_model="claude-opus-5-5", risk="high", routing_snapshot={"codex": "near_cap"}, claude_account=HOST_ACCOUNT)
    result = evaluate_candidate(OPENAI_FRONTIER, inputs)
    assert result.status == "eligible" and result.health is None and result.credit is None


def test_stale_published_credit_balance_does_not_exclude_sol():
    stale = _published_credit(fetched_at=datetime.now(UTC) - timedelta(minutes=1))
    stale["evidence"]["credit_fetched_at"] = (datetime.now(UTC) - timedelta(hours=2)).isoformat().replace("+00:00", "Z")
    inputs = ResolverInputs(author_model="claude-opus-5-5", risk="high", routing_snapshot=_credit_codex(stale), claude_account=HOST_ACCOUNT)
    result = evaluate_candidate(OPENAI_FRONTIER, inputs)
    assert result.status == "eligible"
    assert result.credit is None


@pytest.mark.parametrize(
    ("record", "diagnostics", "why"),
    [
        ({"freshness": "stale_last_good"}, None, "credit probe freshness=stale_last_good"),
        ({"stale": True}, None, "credit probe freshness=fresh"),
        ({"freshness": None, "age_s": None}, None, "credit probe freshness=missing"),
        ({}, {"stale": True}, "routing-budget snapshot is stale"),
    ],
    ids=["stale-probe", "stale-flag", "missing-freshness", "stale-snapshot"],
)
def test_published_credit_relief_is_rechecked_against_the_full_record(record, diagnostics, why):
    """#9740 F6: a published ``credit_balance_present`` leaf never outlives contradictory probe evidence."""
    snapshot = _credit_codex(_published_credit(), diagnostics=diagnostics, **record)
    result = evaluate_candidate(
        OPENAI_FRONTIER, ResolverInputs(author_model="claude-opus-5-5", risk="high", routing_snapshot=snapshot, claude_account=HOST_ACCOUNT)
    )
    assert result.status == "eligible" and result.credit is None
    # Credit relief itself remains fail-closed, even when stale allowance is advisory.
    relief = credit_lane.published_credit_relief(
        "codex",
        snapshot["agents"]["codex"]["credit"],
        "gpt-6.2-sol",
        record=snapshot["agents"]["codex"],
        snapshot_stale=bool((diagnostics or {}).get("stale")),
    )
    assert relief["state"] == credit_lane.CREDITS_UNVERIFIED


def test_credit_balance_never_relaxes_hard_health_exclusion():
    snapshot = _credit_codex(_published_credit(), health={"healthy": False})
    result = evaluate_candidate(
        OPENAI_FRONTIER, ResolverInputs(author_model="claude-opus-5-5", routing_snapshot=snapshot, claude_account=HOST_ACCOUNT)
    )
    assert result.status == "excluded"
    assert result.reason == "lane health is unhealthy — route is operationally unavailable"


def test_review_ignores_credit_period_model_allowlist(monkeypatch):
    policy = credit_lane.load_policy()
    monkeypatch.setattr(
        credit_lane, "load_policy", lambda path=None: replace(policy, allowed_models={"codex": ("gpt-6-luna",)})
    )
    inputs = ResolverInputs(
        author_model="claude-opus-5-5", risk="high", routing_snapshot=_credit_codex(_published_credit()), claude_account=HOST_ACCOUNT
    )
    result = evaluate_candidate(OPENAI_FRONTIER, inputs)
    assert result.status == "eligible"
    assert result.credit is None


def test_review_ranks_by_load_regardless_of_credit_balance(practical_astra):
    claude = PRACTICAL_CLAUDE
    inputs = ResolverInputs(author_model="grok-4.7", exact_head="d" * 40, requested_role="implementation", claude_account=HOST_ACCOUNT)
    ladder = ((PRACTICAL_ASTRA, claude),)
    # The lighter-loaded Codex seat wins with or without credit evidence.
    light_codex = {"completed_input_bytes": 0, "active_reserved_input_bytes": 0}
    busy_claude = {"completed_input_bytes": 900, "active_reserved_input_bytes": 0}
    plain = {"agents": {"codex": {"scheduler": light_codex}, "claude": {"scheduler": busy_claude}}}
    assert resolve_reviewer(inputs, ladder=ladder, runtime_state=plain).selected.name == "synthetic-practical-astra"

    credit_backed = {
        "diagnostics": {"stale": False},
        "agents": {
            "codex": {**_credit_codex(_published_credit())["agents"]["codex"], "scheduler": light_codex},
            "claude": {"status": "healthy", "scheduler": busy_claude},
        },
    }
    resolution = resolve_reviewer(inputs, ladder=ladder, runtime_state=credit_backed)
    assert resolution.selected.name == "synthetic-practical-astra"
    assert next(item for item in resolution.trace if item.name == claude.name).status == "eligible"

    # Claude cap protection still excludes its near-cap seat.
    only_credit = {
        "diagnostics": {"stale": False},
        "agents": {
            "codex": _credit_codex(_published_credit())["agents"]["codex"],
            "claude": {"status": "near_cap", "remaining_pct": 5},
        },
    }
    resolution = resolve_reviewer(inputs, ladder=ladder, runtime_state=only_credit)
    assert resolution.selected.name == "synthetic-practical-astra"
    assert resolution.selected.credit is None
    assert credit_lane.DRAW_NOT_VERIFIED not in (resolution.substitution_note or "")


def _shared_rate_limit(monkeypatch, tmp_path, *, at: datetime) -> None:
    """One codex ``rate_limited`` record at ``at`` in a simulated shared runtime log, read by the real reader."""
    from lu_machinery.agent_runtime import usage

    usage._reset_rate_limit_cache_for_tests()
    monkeypatch.setattr(usage, "_usage_dir", lambda: tmp_path)
    monkeypatch.setattr(credit_lane, "read_recent_rate_limits", _REAL_RATE_LIMIT_READER)
    stamp = at.astimezone(UTC)
    (tmp_path / f"usage_codex-delegate_{stamp:%Y-%m-%d}.jsonl").write_text(
        json.dumps({"ts": stamp.isoformat().replace("+00:00", "Z"), "outcome": "rate_limited"}) + "\n",
        encoding="utf-8",
    )


def test_historical_rate_limit_does_not_exclude_review_without_operational_failure(monkeypatch, tmp_path):
    credit = _published_credit()  # published while the lane had no rate limit
    assert credit["state"] == credit_lane.CREDIT_BALANCE_PRESENT
    _shared_rate_limit(monkeypatch, tmp_path, at=datetime.now(UTC) - timedelta(minutes=10))
    inputs = ResolverInputs(author_model="claude-opus-5-5", risk="high", routing_snapshot=_credit_codex(credit), claude_account=HOST_ACCOUNT)
    result = evaluate_candidate(OPENAI_FRONTIER, inputs)
    assert result.status == "eligible"
    assert result.credit is None


def test_unreadable_credit_evidence_does_not_exclude_review(monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("usage dir unreadable")

    credit = _published_credit()
    monkeypatch.setattr(credit_lane, "read_recent_rate_limits", broken)
    inputs = ResolverInputs(author_model="claude-opus-5-5", risk="high", routing_snapshot=_credit_codex(credit), claude_account=HOST_ACCOUNT)
    result = evaluate_candidate(OPENAI_FRONTIER, inputs)
    assert result.status == "eligible"
    assert result.credit is None


# --- #9739: complete branch authorship ------------------------------------------------------------


def _complete(families, *, risk="medium", author_model="", author_family=None, paths=("docs/a.md",)):
    from lu_machinery.review.reviewer_resolver import ResolverInputs, resolve_reviewer

    return resolve_reviewer(
        ResolverInputs(
            author_model=author_model,
            author_family=author_family,
            author_families=frozenset(families),
            risk=risk,
            changed_paths=paths,
            owned_paths=paths, claude_account=HOST_ACCOUNT,
        )
    )


@pytest.mark.parametrize(
    "families,author_model",
    [({"anthropic", "ambiguous"}, ""), ({"anthropic"}, "cursor")],
)
def test_complete_set_with_an_unresolved_member_fails_closed(families, author_model):
    from lu_machinery.review.reviewer_resolver import ResolverInputs, evaluate_candidate

    resolution = _complete(families, author_model=author_model)
    assert resolution.selected is None and "holds an unresolved family" in resolution.fail_closed_reason
    inputs = ResolverInputs(author_model=author_model, author_families=frozenset(families), risk="medium", claude_account=HOST_ACCOUNT)
    assert evaluate_candidate(OPENAI_FRONTIER, inputs).status == "excluded"


def test_cursor_auto_member_keeps_cursor_transport_restrictions():
    resolution = _complete({"openai", "cursor"})
    # Cursor-transport reviewers cannot review Cursor-authored work.
    cursor = [entry for entry in resolution.trace if entry.transport == "cursor"]
    assert tuple(entry.name for entry in cursor) == CURSOR_TRANSPORT_REVIEWERS
    assert all(entry.status == "excluded" for entry in cursor)
    assert resolution.selected.family == "anthropic"


@pytest.mark.parametrize("candidate", [CLAUDE_REVIEWER, OPENAI_FRONTIER, *(REVIEW_CANDIDATES[name] for name in CLAUDE_AGY_SEATS)])
@pytest.mark.parametrize("author_model", ["", "unmapped"])
def test_unknown_committed_author_accepts_any_qualified_known_family(candidate, author_model):
    inputs = ResolverInputs(author_model=author_model, author_families=frozenset({"unknown"}), risk="medium", claude_account=HOST_ACCOUNT)
    assert evaluate_candidate(candidate, inputs).status == "eligible"
    selected = resolve_reviewer(inputs, ladder=((candidate,),)).selected
    assert (selected.name, selected.family, selected.concrete_model) == (
        candidate.name,
        candidate.family,
        candidate.concrete_model,
    )


def test_unknown_committed_author_does_not_hide_known_author_exclusions():
    resolution = _complete({"unknown", "anthropic"})
    assert resolution.selected.family != "anthropic"
    assert (
        evaluate_candidate(
            PRACTICAL_CLAUDE, ResolverInputs(author_model="", author_families=frozenset({"unknown", "anthropic"}), claude_account=HOST_ACCOUNT)
        ).status
        == "excluded"
    )


def test_unknown_committed_author_does_not_hide_incoming_cursor_family():
    inputs = ResolverInputs(author_model="cursor:auto", author_families=frozenset({"unknown", "cursor"}), claude_account=HOST_ACCOUNT)
    alone = ResolverInputs(author_model="cursor:auto", claude_account=HOST_ACCOUNT)
    for candidate in REVIEW_CANDIDATES.values():
        assert evaluate_candidate(candidate, inputs).status == evaluate_candidate(candidate, alone).status
    if not NATIVE_GROK:
        assert evaluate_candidate(REVIEW_CANDIDATES[GROK_REVIEWER], inputs).status == "excluded"
    selected = resolve_reviewer(inputs).selected
    assert selected is not None and selected.family in {"anthropic", "openai"}


@pytest.mark.parametrize("authors", [{"unknown"}, {"anthropic"}])
def test_unknown_reviewer_family_is_always_refused(authors):
    candidate = replace(OPENAI_FRONTIER, family="unknown")
    inputs = ResolverInputs(author_model="", author_families=frozenset(authors), claude_account=HOST_ACCOUNT)
    result = evaluate_candidate(candidate, inputs)
    assert result.status == "excluded" and "reviewer family unknown" in result.reason
    assert resolve_reviewer(inputs, ladder=((candidate,),)).selected is None


def test_empty_complete_set_keeps_single_author_selection_identical():
    from lu_machinery.review.reviewer_resolver import ResolverInputs, resolve_reviewer

    single = ResolverInputs(author_model="claude-opus-5-5", risk="high", changed_paths=("docs/a.md",), claude_account=HOST_ACCOUNT)
    assert resolve_reviewer(single) == resolve_reviewer(replace(single, author_families=frozenset()))


@pytest.mark.parametrize("candidate", [PRACTICAL_CLAUDE, OPENAI_FRONTIER])
def test_cursor_author_accepts_each_other_qualified_family(candidate):
    inputs = ResolverInputs(author_model="cursor:auto", risk="medium", claude_account=HOST_ACCOUNT)
    assert evaluate_candidate(candidate, inputs).status == "eligible"


def test_cursor_family_reviewer_cannot_certify_cursor_author():
    candidate = replace(OPENAI_FRONTIER, family="cursor")
    assert evaluate_candidate(candidate, ResolverInputs(author_model="cursor:auto", claude_account=HOST_ACCOUNT)).status == "excluded"
