"""The Codex account chosen on the command line reaches the writer dispatch (#13723)."""

from __future__ import annotations

import pytest

from scripts.build.fresh import module, writer
from scripts.build.fresh.cli import main
from tests.build.test_fresh_cli import REPO_ROOT, _build_synthetic_tree

SEATS = {
    "write": ("--writer", "codex", "--model", "gpt-6.2-sol"),
    "build": ("--writer-seat", "codex:gpt-6.2-sol"),
}


@pytest.fixture
def dispatched(tmp_path, monkeypatch):
    """Commands sent to the dispatcher by a lesson whose preflight passes; each launch then fails."""
    _build_synthetic_tree(tmp_path)
    cards = tmp_path / "docs/style-cards"
    cards.mkdir(parents=True)
    for name in ("a1.md", "a1.sha256"):
        (cards / name).write_bytes((REPO_ROOT / "docs/style-cards" / name).read_bytes())
    monkeypatch.setenv("LU_TASKS_DIR", str(tmp_path / "tasks"))
    commands = []

    def stop(cmd, *, timeout):
        commands.append(cmd)
        raise writer.WriterHarnessError("stopped at the dispatcher")

    monkeypatch.setattr(writer, "_run_harness", stop)
    return commands


def _run(command, root, *options):
    args = [command, "a1", "synthetic-mod", "--lesson", "1", "--repo-root", str(root), *options]
    try:
        return main(args)
    except writer.WriterHarnessError:
        return 1


@pytest.mark.parametrize("account", [None, "b-sub"])
@pytest.mark.parametrize("command", ["write", "build"])
def test_dropped_codex_account_would_run_the_writer_on_the_default_account(tmp_path, dispatched, command, account):
    """Defect class: a command accepts the account but the writer dispatch never receives it."""
    chosen = ["--codex-account", account] if account else []
    assert _run(command, tmp_path, *SEATS[command], *chosen) == 1
    (cmd,) = dispatched
    assert cmd[2] == "dispatch"
    sent = cmd[cmd.index("--codex-account") + 1] if "--codex-account" in cmd else None
    assert sent == account


def test_adapt_build_dropping_the_codex_account_would_use_the_default_account(tmp_path, monkeypatch):
    """Defect class: --adapt builds its own writer dispatch and loses the account there."""
    _build_synthetic_tree(tmp_path)
    built = []

    def build_module(*args, writer_dispatch, **kwargs):
        built.append(writer_dispatch.keywords["codex_account"])
        return {"lessons": [], "complete": False}

    monkeypatch.setattr(module, "build_module", build_module)
    assert _run("build", tmp_path, *SEATS["build"], "--adapt", "--codex-account", "b-sub") == 1
    assert built == ["b-sub"]


@pytest.mark.parametrize(
    "command, seat",
    [("write", ("--writer", "agy")), ("build", ("--writer-seat", "agy:gemini-4-neon-high")), ("build", ())],
)
def test_codex_account_without_a_codex_writer_is_refused_before_dispatch(tmp_path, dispatched, capsys, command, seat):
    """Defect class: an account that cannot apply is silently ignored."""
    with pytest.raises(SystemExit) as refused:
        _run(command, tmp_path, *seat, "--codex-account", "b-sub")
    assert refused.value.code == 2
    assert "--codex-account requires a codex writer" in capsys.readouterr().err
    assert dispatched == []


def test_codex_account_with_a_fake_seat_is_refused_before_dispatch(tmp_path, dispatched, capsys):
    """Defect class: a fake-seat run looks as if it used an account it never used (#14120)."""
    ran = tmp_path / "fake_seat_ran"
    fake_seat = tmp_path / "fake_seat.py"
    fake_seat.write_text(f"open({str(ran)!r}, 'w').close()\n", encoding="utf-8")
    with pytest.raises(SystemExit) as refused:
        _run("write", tmp_path, *SEATS["write"], "--codex-account", "b-sub", "--fake-seat", str(fake_seat))
    assert refused.value.code == 2
    assert "--fake-seat never uses a Codex account" in capsys.readouterr().err
    assert dispatched == []
    assert not ran.exists()
