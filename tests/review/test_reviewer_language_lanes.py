"""Ukrainian-content reviewer routing and closeout entry-point coverage."""

from __future__ import annotations

import json
import subprocess
from dataclasses import replace

import pytest
from lu_machinery.common.git_context import sanitized_git_env
from lu_machinery.fleet.claude_account_lane import ClaudeAccount
from lu_machinery.review.closeout_cli import main
from lu_machinery.review.reviewer_resolver import (
    REVIEW_CANDIDATES,
    REVIEW_LADDERS,
    ResolverInputs,
    ReviewerCandidate,
    evaluate_candidate,
    is_ukrainian_content_change,
    resolve_reviewer,
)

# The host's built-in default account, as ``tests.claude_route_accounts.HOST_ACCOUNT`` names it,
# built from the release's own account type: the release resolver refuses another type.
HOST_ACCOUNT = ClaudeAccount("a", "builtin")

# The release's native Claude authority review seat, whichever Claude model it names (#14203).
(OPUS,) = (
    candidate.name
    for candidate in REVIEW_CANDIDATES.values()
    if candidate.family == "anthropic"
    and candidate.quality_tier == "frontier_authority"
    and candidate.transport == "native_claude"
)


@pytest.fixture(scope="module")
def grok_candidate() -> ReviewerCandidate:
    (candidate,) = (candidate for candidate in REVIEW_CANDIDATES.values() if candidate.family == "xai")
    return candidate


@pytest.mark.parametrize(
    "path",
    [
        "curriculum/a.mdx",
        "scripts/curriculum/build.py",
        "scripts/data/stress_overrides.yaml",
        "scripts/verification/stress_check.py",
        "scripts/pipeline/stress_annotator.py",
        "scripts/lexicon/store.py",
        "site/src/lib/lexicon/entry.ts",
        "scripts/review/prompts/lesson-review.md.j2",
        "scripts/build/phases/lesson.py",
        "scripts/build/fresh/prompt_writer.py",
        "docs/epics/fresh-build-plan.md",
        "schemas/activities-v1.json",
    ],
)
def test_each_ukrainian_content_path_is_classified(path):
    assert is_ukrainian_content_change(ResolverInputs(author_model="codex", changed_paths=(path,), claude_account=HOST_ACCOUNT))


@pytest.fixture(autouse=True)
def isolated_live_snapshot(monkeypatch):
    monkeypatch.setattr("lu_machinery.fleet.credit_lane.read_routing_budget", lambda **_: None)


def test_unrelated_paths_do_not_match_content_patterns():
    assert not is_ukrainian_content_change(
        ResolverInputs(author_model="codex", changed_paths=("lu_machinery/review/reviewer_resolver.py", "docs/infra.md"), claude_account=HOST_ACCOUNT)
    )


def test_owned_path_classifies_ukrainian_content_without_changed_paths(tmp_path, capsys, grok_candidate):
    inputs = ResolverInputs(author_model="codex", owned_paths=("curriculum/a.mdx",), claude_account=HOST_ACCOUNT)
    assert is_ukrainian_content_change(inputs)
    assert "muse" not in REVIEW_CANDIDATES  # Machinery #384 retired Muse.
    result = evaluate_candidate(grok_candidate, inputs)
    assert result.status == "excluded"
    assert "Ukrainian-content language-lanes exclusion" in result.reason
    retired = evaluate_candidate(
        replace(grok_candidate, name="glm-5.3", concrete_model="glm-5.3", family="zhipu"), inputs
    )
    assert retired.status == "excluded"
    assert "retired" in retired.reason

    state_file = tmp_path / "review.json"
    assert (
        main(
            [
                "--state-file",
                str(state_file),
                "resolve-reviewer",
                "--author-model",
                "codex",
                "--owned-path",
                "curriculum/a.mdx",
            ]
        )
        == 0
    )
    payload = json.loads(capsys.readouterr().out)
    assert all(
        item["family"] in {"openai", "anthropic", "google"} or item["status"] == "excluded" for item in payload["trace"]
    )
    xai = [item for item in payload["trace"] if item["family"] == "xai"]
    # A release may keep the Grok seat only to read old verdicts, on no ladder.
    ladder = REVIEW_LADDERS[payload["resolved_risk"]]
    assert [item["name"] for item in xai] == [c.name for rung in ladder for c in rung if c.family == "xai"]
    assert all(
        item["status"] == "excluded" and "Ukrainian-content language-lanes exclusion" in item["reason"] for item in xai
    )
    assert "composer-2.5" not in {item["name"] for item in payload["trace"]}


@pytest.mark.parametrize(
    "inputs",
    [
        ResolverInputs(author_model="codex", language_lane=True, claude_account=HOST_ACCOUNT),
        ResolverInputs(author_model="codex", review_profile="ukrainian", claude_account=HOST_ACCOUNT),
    ],
)
def test_explicit_ukrainian_signals_are_classified(inputs):
    assert is_ukrainian_content_change(inputs)


@pytest.mark.parametrize("author,expected_family", [("codex", "anthropic"), ("claude", "openai")])
def test_content_code_review_uses_only_cross_family_claude_or_gpt(author, expected_family):
    resolution = resolve_reviewer(ResolverInputs(author_model=author, changed_paths=("scripts/lexicon/word_store.py",), claude_account=HOST_ACCOUNT))
    assert resolution.fail_closed_reason is None
    assert resolution.selected is not None
    assert resolution.selected.family == expected_family
    assert all(item.family in {"anthropic", "openai"} for item in resolution.advisory)
    for item in resolution.trace:
        if item.family not in {"anthropic", "openai", "google"}:
            assert item.status == "excluded"
            assert "Ukrainian-content language-lanes exclusion" in item.reason


def test_non_language_candidates_and_explicit_pin_are_excluded(grok_candidate):
    inputs = ResolverInputs(
        author_model="codex", changed_paths=("curriculum/A1/lesson.mdx",), claude_account=HOST_ACCOUNT
    )
    # Kimi is no longer a review candidate at all (web, UI and backend coding only).
    assert "kimi-k3" not in REVIEW_CANDIDATES
    # DeepSeek is excluded from every review, not just language review.
    assert "deepseek-v4.1-flash" not in REVIEW_CANDIDATES
    for candidate in (
        grok_candidate,
        replace(grok_candidate, name="glm-5.3", concrete_model="glm-5.3", family="zhipu"),
        replace(grok_candidate, name="composer-2.5", concrete_model="composer-2.5", family="moonshot"),
    ):
        result = evaluate_candidate(candidate, inputs)
        assert result.status == "excluded", candidate.name
        if candidate is grok_candidate:
            assert "Ukrainian-content language-lanes exclusion" in result.reason
        else:
            assert "retired" in result.reason
    pinned = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            changed_paths=("curriculum/A1/lesson.mdx",),
            pinned_candidate=grok_candidate.name,
            pressure_override_reason="test pin",
            claude_account=HOST_ACCOUNT,
        )
    )
    assert pinned.selected is None
    assert "failed a hard eligibility gate" in pinned.fail_closed_reason
    assert any(
        row.name == grok_candidate.name and "Ukrainian-content language-lanes exclusion" in row.reason
        for row in pinned.trace
    )
    deepseek_pin = resolve_reviewer(
        ResolverInputs(
            author_model="codex",
            pinned_candidate="deepseek-v4.1-flash",
            pressure_override_reason="test pin",
            claude_account=HOST_ACCOUNT,
        )
    )
    assert deepseek_pin.selected is None
    assert "unknown explicit reviewer pin" in deepseek_pin.fail_closed_reason


def test_closeout_uses_target_changed_paths_and_language_flag(tmp_path, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True, env=sanitized_git_env(), timeout=30).strip()

    git("init", "-q", "-b", "trunk")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    source = repo / "scripts/lexicon/word_store.py"
    source.parent.mkdir(parents=True)
    source.write_text("value = 1\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "base")
    base_sha = git("rev-parse", "HEAD")
    source.write_text("value = 2\n", encoding="utf-8")
    git("add", ".")
    # A committed target is attributed by its X-Agent trailer (#9739): a Codex author, as --author-model says.
    git("commit", "-qm", "change word store\n\nX-Agent: codex/gpt-6.2-sol")
    head_sha = git("rev-parse", "HEAD")
    state_file = tmp_path / "review.json"
    assert (
        main(
            [
                "--state-file",
                str(state_file),
                "target",
                "--mode",
                "commit",
                "--commit",
                head_sha,
                "--repo-root",
                str(repo),
            ]
        )
        == 0
    )
    capsys.readouterr()
    state = json.loads(state_file.read_text(encoding="utf-8"))
    assert state["target"]["base_sha"] == base_sha
    assert state["target"]["head_sha"] == head_sha
    assert state["target"]["changed_paths"] == ["scripts/lexicon/word_store.py"]
    assert state["target_args"]["repo_root"] == str(repo.resolve())
    # The fixture repository has no GitHub origin, so name the repository its task records would carry.
    repository = ["--repository", "learn-ukrainian/learn-ukrainian.github.io"]
    assert main(["--state-file", str(state_file), "resolve-reviewer", "--author-model", "codex", *repository]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["selected"]["family"] == "anthropic"
    assert all(item["family"] in {"anthropic", "openai", "google"} or item["status"] == "excluded" for item in payload["trace"])

    state["target_args"].pop("repo_root")
    state_file.write_text(json.dumps(state), encoding="utf-8")
    assert main(["--state-file", str(state_file), "resolve-reviewer", "--author-model", "codex"]) == 1
    assert json.loads(capsys.readouterr().err) == {"error": "target_repo_root_missing"}

    state_file.write_text("{}", encoding="utf-8")
    assert (
        main(
            [
                "--state-file",
                str(state_file),
                "resolve-reviewer",
                "--author-model",
                "codex",
                "--language-lane",
                "--owned-path",
                "curriculum/A1/lesson.mdx",
            ]
        )
        == 0
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["selected"]["family"] == "anthropic"


def test_ukrainian_semantic_profile_admits_only_the_opus_claude_seat():
    """Defect class: a Ukrainian review selects a Claude route other than the admitted native Opus seat.

    Machinery 0.1.88 (CLAUDE-UK-REVIEW-1129, operator order 2026-11-29) admits the native Opus seat as a
    Ukrainian seat; every other Claude route stays refused.
    """
    resolution = resolve_reviewer(ResolverInputs(author_model="codex", review_profile="ukrainian", claude_account=HOST_ACCOUNT))
    assert resolution.fail_closed_reason is None
    assert resolution.selected.concrete_model == OPUS
    assert resolution.selected.family == "anthropic"
    assert not any(item.status == "selected" and item.name != OPUS for item in resolution.trace)
    others = [item for item in resolution.trace if item.family == "anthropic" and item.name != OPUS]
    assert all(item.status == "excluded" for item in others)


@pytest.mark.parametrize("author,expected", [("gpt-6.2-sol", OPUS), ("claude-opus-5-5", "gpt-6.2-sol")])
def test_critical_ukrainian_code_review_prefers_opus_and_sol(author, expected):
    resolution = resolve_reviewer(ResolverInputs(author_model=author, risk="critical", language_lane=True, claude_account=HOST_ACCOUNT))
    assert resolution.selected.concrete_model == expected
    assert resolution.selected.family in {"anthropic", "openai"}
