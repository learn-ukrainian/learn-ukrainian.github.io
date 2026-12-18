"""Focused regressions for Claude statusline post-compaction base and handoff badges."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATUSLINE = PROJECT_ROOT / "agents_extensions/shared/statusline/statusline.sh"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

_STRIP_ENV_KEYS = (
    "LU_PYTHON",
    "LU_HOST_CONTEXT",
    "LU_STATE_ROOT",
    "LU_PRODUCT_ROOT",
    "LEARN_UKRAINIAN_PRIMARY_REPO_ROOT",
    "LEARN_UKRAINIAN_REQUESTED_PROFILE_ID",
    "CLAUDE_CONFIG_DIR",
    "XDG_CONFIG_HOME",
    "LU_CLAUDE_ACCOUNTS_FILE",
)


def _run_statusline(tmp_path: Path, payload: dict[str, object]) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k not in _STRIP_ENV_KEYS}
    env["HOME"] = os.fspath(tmp_path)
    env["CLAUDE_PROJECT_DIR"] = os.fspath(tmp_path)
    env["LEARN_UKRAINIAN_PYTHON"] = sys.executable
    return subprocess.run(
        ["bash", os.fspath(STATUSLINE)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
        cwd=tmp_path,
        env=env,
        timeout=30,
    )


def _plain(text: str) -> str:
    return ANSI_RE.sub("", text)


def _jsonl(rows: list[dict[str, object] | bytes]) -> bytes:
    out: list[bytes] = []
    for row in rows:
        if isinstance(row, bytes):
            out.append(row)
        else:
            out.append(json.dumps(row).encode("utf-8"))
    return b"\n".join(out) + b"\n"


@pytest.mark.parametrize(
    ("used_tokens", "used_pct", "expected_ctx", "expected_handoff"),
    [
        (322_000, 80, "[ctx: 322K/1000K (32%)]", None),
        (367_084, 92, "[ctx: 367K/1000K (36%)]", None),
        (None, 90, "[ctx: 90%]", None),
        (725_000, 95, "[ctx: 725K/1000K (72%)]", "[HANDOFF SUGGESTED (725K+)]"),
        (850_000, 99, "[ctx: 850K/1000K (85%)]", "[HANDOFF NOW]"),
    ],
    ids=[
        "322k-used-pct-80-no-false-handoff",
        "367k-used-pct-92-no-false-handoff-now",
        "missing-used-raw-pct-90-no-false-handoff",
        "true-725k-still-suggests-handoff",
        "true-850k-still-emits-handoff-now",
    ],
)
def test_native_claude_misread_used_percentage_does_not_trigger_handoff_badge(
    tmp_path: Path,
    used_tokens: int | None,
    used_pct: int,
    expected_ctx: str,
    expected_handoff: str | None,
) -> None:
    """Defect class: misreading Claude Code's auto-compact-relative used_percentage as a share of a 1M model window."""
    context_window: dict[str, object] = {
        "context_window_size": 1_000_000,
        "used_percentage": used_pct,
    }
    if used_tokens is not None:
        context_window["total_input_tokens"] = used_tokens
    payload = {
        "model": {"id": "claude-opus-5-5", "display_name": "Claude Opus 5.5"},
        "workspace": {"current_dir": os.fspath(tmp_path)},
        "context_window": context_window,
    }

    completed = _run_statusline(tmp_path, payload)
    plain = _plain(completed.stdout)

    assert completed.stderr == ""
    assert expected_ctx in plain
    if expected_handoff is None:
        assert "[HANDOFF SUGGESTED" not in plain
        assert "[HANDOFF NOW]" not in plain
    else:
        assert expected_handoff in plain


def test_compact_boundary_counts_compaction_and_surfaces_first_post_compact_base(tmp_path: Path) -> None:
    """Defect class: missing compact_boundary events, fabricating postTokens as base, or firing false handoff after auto-compaction."""
    transcript = tmp_path / "session.jsonl"
    transcript.write_bytes(
        _jsonl(
            [
                {
                    "type": "assistant",
                    "sessionId": "sess-1",
                    "message": {
                        "model": "claude-opus-5-5",
                        "usage": {"input_tokens": 350_000, "output_tokens": 200},
                    },
                },
                {
                    "type": "system",
                    "subtype": "compact_boundary",
                    "sessionId": "sess-1",
                    "compactMetadata": {
                        "trigger": "auto",
                        "preTokens": 367_084,
                        "postTokens": 46_688,
                    },
                },
                # Non-main and synthetic rows after the boundary must be ignored.
                {
                    "type": "assistant",
                    "sessionId": "sess-1",
                    "isSidechain": True,
                    "message": {
                        "model": "claude-opus-5-5",
                        "usage": {"input_tokens": 900_000},
                    },
                },
                {
                    "type": "assistant",
                    "sessionId": "sess-1",
                    "parent_tool_use_id": "toolu_subagent",
                    "message": {
                        "model": "claude-opus-5-5",
                        "usage": {"input_tokens": 800_000},
                    },
                },
                {
                    "type": "assistant",
                    "sessionId": "other-session",
                    "message": {
                        "model": "claude-opus-5-5",
                        "usage": {"input_tokens": 700_000},
                    },
                },
                {
                    "type": "assistant",
                    "sessionId": "sess-1",
                    "message": {
                        "model": "<synthetic>",
                        "usage": {"input_tokens": 0, "cache_read_input_tokens": 0},
                    },
                },
                # First real main-session post-compaction request: 1200 + 72000 + 46673 = 119873 (~120K).
                {
                    "type": "assistant",
                    "sessionId": "sess-1",
                    "message": {
                        "model": "claude-opus-5-5",
                        "usage": {
                            "input_tokens": 1_200,
                            "cache_creation_input_tokens": 72_000,
                            "cache_read_input_tokens": 46_673,
                            "output_tokens": 95_000,
                        },
                    },
                },
                # Subsequent post-compaction turns must not overwrite the recorded post-compact base.
                {
                    "type": "assistant",
                    "sessionId": "sess-1",
                    "message": {
                        "model": "claude-opus-5-5",
                        "usage": {"input_tokens": 240_000, "output_tokens": 400},
                    },
                },
            ]
        )
    )
    payload = {
        "session_id": "sess-1",
        "transcript_path": os.fspath(transcript),
        "model": {"id": "claude-opus-5-5", "display_name": "Claude Opus 5.5"},
        "workspace": {"current_dir": os.fspath(tmp_path)},
        "context_window": {
            "context_window_size": 1_000_000,
            "total_input_tokens": 240_000,
            "used_percentage": 60,
        },
    }

    completed = _run_statusline(tmp_path, payload)
    plain = _plain(completed.stdout)

    assert completed.stderr == ""
    assert "[ctx: 240K/1000K (24%)]" in plain
    assert "[compacts: 1]" in plain
    assert "[post-compact: 120K]" in plain
    assert "[post-compact: 47K]" not in plain
    assert "[post-compact: 240K]" not in plain
    assert "[HANDOFF SUGGESTED" not in plain
    assert "[HANDOFF NOW]" not in plain


@pytest.mark.parametrize(
    ("scenario", "expected_base"),
    [
        ("second_with_advisor_iterations", "[post-compact: 145K]"),
        ("second_awaiting_request", None),
    ],
)
def test_multiple_compactions_update_or_clear_post_compact_base_and_ignore_non_main_boundaries(
    tmp_path: Path,
    scenario: str,
    expected_base: str | None,
) -> None:
    """Defect class: retaining a stale post-compact base across a newer compaction, double-counting advisor iterations, or counting sidechain boundaries."""
    rows: list[dict[str, object] | bytes] = [
        {
            "type": "system",
            "subtype": "compact_boundary",
            "sessionId": "sess-multi",
            "compactMetadata": {"trigger": "auto", "preTokens": 367_084, "postTokens": 46_688},
        },
        {
            "type": "assistant",
            "sessionId": "sess-multi",
            "message": {
                "model": "claude-opus-5-5",
                "usage": {"input_tokens": 1_200, "cache_read_input_tokens": 118_673},
            },
        },
        # Sidechain compact_boundary must not increment compacts or clear the main session's base.
        {
            "type": "system",
            "subtype": "compact_boundary",
            "sessionId": "sess-multi",
            "isSidechain": True,
            "compactMetadata": {"trigger": "auto", "preTokens": 200_000, "postTokens": 30_000},
        },
        {
            "type": "system",
            "subtype": "compact_boundary",
            "sessionId": "sess-multi",
            "compactMetadata": {"trigger": "auto", "preTokens": 390_000, "postTokens": 55_000},
        },
    ]
    if scenario == "second_with_advisor_iterations":
        rows.append(
            {
                "type": "assistant",
                "sessionId": "sess-multi",
                "message": {
                    "model": "claude-opus-5-5",
                    "usage": {
                        # Top-level sums both main passes around an advisor call; only last message iteration counts.
                        "input_tokens": 290_000,
                        "iterations": [
                            {"type": "message", "input_tokens": 140_000, "cache_read_input_tokens": 0},
                            {"type": "advisor", "input_tokens": 50_000},
                            {
                                "type": "message",
                                "input_tokens": 5_000,
                                "cache_creation_input_tokens": 60_000,
                                "cache_read_input_tokens": 80_000,
                            },
                        ],
                    },
                },
            }
        )

    transcript = tmp_path / f"{scenario}.jsonl"
    transcript.write_bytes(_jsonl(rows))
    payload = {
        "session_id": "sess-multi",
        "transcript_path": os.fspath(transcript),
        "model": {"id": "claude-opus-5-5", "display_name": "Claude Opus 5.5"},
        "workspace": {"current_dir": os.fspath(tmp_path)},
        "context_window": {
            "context_window_size": 1_000_000,
            "total_input_tokens": 145_000,
            "used_percentage": 36,
        },
    }

    completed = _run_statusline(tmp_path, payload)
    plain = _plain(completed.stdout)

    assert completed.stderr == ""
    assert "[compacts: 2]" in plain
    assert "[HANDOFF NOW]" not in plain
    assert "[HANDOFF SUGGESTED" not in plain
    if expected_base is None:
        assert "[post-compact:" not in plain
    else:
        assert expected_base in plain


@pytest.mark.parametrize("case", ["missing_file", "no_post_request_yet", "corrupt_lines_around_boundary"])
def test_missing_malformed_or_pre_request_transcript_hides_or_recovers_post_compact_base_cleanly(
    tmp_path: Path,
    case: str,
) -> None:
    """Defect class: crashing, emitting stderr, fabricating a base before any post-compaction request, or aborting on corrupt JSONL lines."""
    transcript = tmp_path / f"{case}.jsonl"
    if case == "no_post_request_yet":
        transcript.write_bytes(
            _jsonl(
                [
                    {
                        "type": "system",
                        "subtype": "compact_boundary",
                        "sessionId": "sess-clean",
                        "compactMetadata": {"trigger": "auto", "preTokens": 367_084, "postTokens": 46_688},
                    },
                    {"type": "user", "sessionId": "sess-clean", "message": {"role": "user", "content": "continue"}},
                    {
                        "type": "assistant",
                        "sessionId": "sess-clean",
                        "message": {"model": "<synthetic>", "usage": {"input_tokens": 0}},
                    },
                ]
            )
        )
    elif case == "corrupt_lines_around_boundary":
        transcript.write_bytes(
            _jsonl(
                [
                    b"{truncated json line",
                    b"\xff\xfe",
                    b"null",
                    {
                        "type": "system",
                        "subtype": "compact_boundary",
                        "sessionId": "sess-clean",
                        "compactMetadata": {"trigger": "auto", "preTokens": 367_084, "postTokens": 46_688},
                    },
                    b"{another corrupt line",
                    {
                        "type": "assistant",
                        "sessionId": "sess-clean",
                        "message": {
                            "model": "claude-opus-5-5",
                            "usage": {
                                "input_tokens": 1_200,
                                "cache_creation_input_tokens": 72_000,
                                "cache_read_input_tokens": 46_673,
                            },
                        },
                    },
                ]
            )
        )

    payload = {
        "session_id": "sess-clean",
        "transcript_path": os.fspath(transcript),
        "model": {"id": "claude-opus-5-5", "display_name": "Claude Opus 5.5"},
        "workspace": {"current_dir": os.fspath(tmp_path)},
        "context_window": {
            "context_window_size": 1_000_000,
            "total_input_tokens": 50_000,
            "used_percentage": 12,
        },
    }

    completed = _run_statusline(tmp_path, payload)
    plain = _plain(completed.stdout)

    assert completed.stderr == ""
    assert "[ctx: 50K/1000K (5%)]" in plain
    if case == "missing_file":
        assert "[compacts:" not in plain
        assert "[post-compact:" not in plain
    elif case == "no_post_request_yet":
        assert "[compacts: 1]" in plain
        assert "[post-compact:" not in plain
    else:
        assert "[compacts: 1]" in plain
        assert "[post-compact: 120K]" in plain


@pytest.mark.parametrize(
    ("used_tokens", "legacy_compact", "expected_ctx"),
    [
        (200_000, False, "[ctx: 200K/272K (73%)]"),
        (50_000, True, "[ctx: 50K/272K (18%)]"),
    ],
    ids=["high-percentage-non-claude", "single-legacy-compact-non-claude"],
)
def test_non_claude_seat_retains_percentage_and_compaction_handoff_badges(
    tmp_path: Path,
    used_tokens: int,
    legacy_compact: bool,
    expected_ctx: str,
) -> None:
    """Defect class: inadvertently suppressing handoff badges or legacy compaction detection for non-Claude seats."""
    payload: dict[str, object] = {
        "model": {"id": "gpt-6.2-sol", "display_name": "GPT-6.2 Sol"},
        "workspace": {"current_dir": os.fspath(tmp_path)},
        "context_window": {
            "context_window_size": 272_000,
            "total_input_tokens": used_tokens,
        },
    }
    if legacy_compact:
        transcript = tmp_path / "legacy.jsonl"
        transcript.write_bytes(_jsonl([{"type": "compact"}]))
        payload["transcript_path"] = os.fspath(transcript)

    completed = _run_statusline(tmp_path, payload)
    plain = _plain(completed.stdout)

    assert completed.stderr == ""
    assert expected_ctx in plain
    assert "[HANDOFF SUGGESTED (725K+)]" in plain
    if legacy_compact:
        assert "[compacts: 1]" in plain
        assert "[post-compact:" not in plain
