"""Anti-rot guard for #5740 — every test subprocess call must be bounded.

Background: a timeout-less ``subprocess.*`` hang held a CI runner for 357 minutes
(run ``30109965086``) because three guards were missing at once: call-site
``timeout=``, job ``timeout-minutes``, and ``pytest-timeout``. Job caps landed in
PR #5735; ``pytest-timeout`` is pinned in ``pyproject.toml`` and ``uv.lock`` and enforced via
``pyproject.toml`` (``timeout = 120``, ``timeout_method = "thread"``) plus the
CI pytest invocation. This module keeps the *call-site* fence from regrowing and
proves a hang fails fast *and names the test*.

``subprocess.Popen`` cannot take ``timeout=`` at construction; callers must bound
``.wait()`` / ``.communicate()`` (or an equivalent deadline). The AST guard in
``scripts/ci/subprocess_timeout_guard.py`` covers ``run`` / ``check_output`` /
``call`` / ``check_call`` only. Scripts/ keys include a call-shape hash so a
different timeout-less call cannot rotate into a vacated qualname slot (#7213).
"""

from __future__ import annotations

import ast
import gc
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from lu_machinery.ci import subprocess_timeout_guard as guard
from lu_machinery.ci.subprocess_timeout_guard import (
    ALLOWLIST_KEY_PARTS,
    SHAPE_HASH_HEX_LEN,
    SORT_ADVICE,
    STALE_PREAMBLE,
    TESTS_TIMEOUT_PREAMBLE,
    UNALLOWLISTED_PREAMBLE,
    compare_allowlist,
    format_stale_line,
    format_unallowlisted_line,
    load_allowlist,
    main,
    parse_allowlist_key,
    scan_scripts,
    sort_allowlist_entries,
    timeout_less_calls,
    timeout_less_calls_from_source,
    validate_allowlist_entry,
)
from lu_machinery.hygiene.lint_source_db_writable_connects import _without_cyclic_gc

from tests.project_python import project_python

pytestmark = [pytest.mark.repo_invariant, pytest.mark.repo_wide]

_REPO_ROOT = Path(__file__).resolve().parents[1]
_TESTS_ROOT = _REPO_ROOT / "tests"
_SCRIPTS_ROOT = _REPO_ROOT / "scripts"
_ALLOWLIST_PATH = _SCRIPTS_ROOT / "ci" / "subprocess_timeout_allowlist.txt"

# Documented per-test budget (must stay aligned with pyproject + ci.yml).
_EXPECTED_PYTEST_TIMEOUT_SECONDS = 120
_EXPECTED_TIMEOUT_METHOD = "thread"


def test_pytest_timeout_budget_is_documented_in_pyproject() -> None:
    """The 120s per-test budget must stay explicit in tool.pytest.ini_options."""
    # Avoid importing tomllib only for this — pyproject is small; parse lightly.
    text = (_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "timeout = 120" in text
    assert 'timeout_method = "thread"' in text or "timeout_method = 'thread'" in text
    assert '"pytest-timeout>=' in text
    lock = (_REPO_ROOT / "uv.lock").read_text(encoding="utf-8")
    assert '\nname = "pytest-timeout"\n' in lock


def test_ci_pytest_invokes_timeout_flags() -> None:
    ci = (_REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "--timeout=120" in ci
    assert "--timeout-method=thread" in ci


def test_no_timeout_less_subprocess_calls_under_tests() -> None:
    """Fail CI when a new ``subprocess.run``/``check_*``/``call`` lacks ``timeout=``."""
    offenders: list[str] = []
    for path in sorted(_TESTS_ROOT.rglob("*.py")):
        try:
            hits = timeout_less_calls(path)
        except SyntaxError as exc:
            offenders.append(f"{path}: syntax error while scanning ({exc})")
            continue
        for hit in hits:
            offenders.append(f"{path.relative_to(_REPO_ROOT)}:{hit.lineno} {hit.name}")

    assert not offenders, (
        "Timeout-less subprocess calls under tests/ (issue #5740). "
        "Pass an explicit timeout= (typically 30 for git fixtures, 60–120 for "
        "heavier scripts). Popen must bound wait()/communicate() instead.\n" + "\n".join(offenders)
    )


def test_subprocess_timeout_allowlist_is_sorted_and_valid() -> None:
    """Allowlist may be empty (endgame). Non-empty rows must be shaped and C-sorted (#7213)."""
    assert _ALLOWLIST_PATH.is_file(), f"allowlist not found at {_ALLOWLIST_PATH}"
    entries = load_allowlist(_ALLOWLIST_PATH)
    assert entries == sort_allowlist_entries(entries), SORT_ADVICE
    for entry in entries:
        validate_allowlist_entry(entry, _REPO_ROOT)


def test_cached_parse_identity_is_hashable_in_project_interpreter(tmp_path: Path) -> None:
    path = tmp_path / "calls.py"
    path.write_text("import subprocess\nsubprocess.run(['same'])\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent("""\
            import ast
            import sys
            from pathlib import Path
            from lu_machinery.ci.test_source_cache import parse_test_source, read_test_source

            path = Path(sys.argv[1])
            source = read_test_source(path)
            tree = parse_test_source(path)
            assert isinstance(hash((source, tree)), int)
            assert parse_test_source(path) is tree
            assert ast.parse(source) != tree
            print("hashable key; reused parse identity")
            """), str(path)],
        cwd=_REPO_ROOT, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "hashable key; reused parse identity\n"


def test_cached_findings_refresh_after_edit_and_cannot_be_mutated(tmp_path: Path) -> None:
    path = tmp_path / "calls.py"
    source = "import subprocess\nsubprocess.run(['old'])\n"
    path.write_text(source, encoding="utf-8")
    tree = guard.parse_test_source(path)
    expected = timeout_less_calls_from_source(source)
    first = timeout_less_calls(path)
    second = timeout_less_calls(path)
    assert len(expected) == 1
    assert isinstance(first, list) and isinstance(second, list)
    assert first == second == expected
    assert first is not second
    assert guard.parse_test_source(path) is tree
    first.clear()
    third = timeout_less_calls(path)
    assert third == second == expected
    assert third is not second

    path.write_text("import subprocess\nsubprocess.run(['new'], timeout=30)\n", encoding="utf-8")
    assert timeout_less_calls(path) == []
    assert guard.parse_test_source(path) is not tree
    changed_source = "import subprocess\nsubprocess.run(['other'])\n"
    path.write_text(changed_source, encoding="utf-8")
    changed = timeout_less_calls(path)
    assert len(changed) == 1
    assert changed == timeout_less_calls_from_source(changed_source)
    assert changed[0].shape_hash != expected[0].shape_hash


@pytest.mark.parametrize(("collision_source", "expected_name"), [
    (
        'import subprocess as Popen\nPopen.call(["echo"])\nfrom subprocess import *\n',
        "subprocess.call",
    ),
    (
        'from subprocess import call as Popen\nPopen(["echo"])\nfrom subprocess import *\n',
        "subprocess.call",
    ),
    (
        'from subprocess import *\nrun(["echo"])\n\ndef hide():\n'
        '    from subprocess import getoutput as run\n',
        "subprocess.run",
    ),
], ids=["defect-module-alias", "defect-callable-alias", "defect-local-import"])
def test_cached_findings_preserve_syntax_errors_and_path_identity(
    tmp_path: Path, collision_source: str, expected_name: str
) -> None:
    """Wildcard imports must not hide unbounded calls or suppress syntax errors."""
    good = tmp_path / "good.py"
    broken = tmp_path / "broken.py"
    source = (
        "from subprocess import *\n"
        "run(['same'])\ncheck_output(['same'])\ncall(['same'])\ncheck_call(['same'])\n"
        "run(['safe'], timeout=30)\ncheck_output(['safe'], timeout=30)\n"
        "call(['safe'], timeout=30)\ncheck_call(['safe'], timeout=30)\n"
        "Popen(['same'])\n"
    )
    good.write_text(source, encoding="utf-8")
    broken.write_text(source, encoding="utf-8")
    hits = timeout_less_calls_from_source(source)
    assert [(hit.lineno, hit.name, hit.qualname) for hit in hits] == [
        (2, "subprocess.run", "<module>"),
        (3, "subprocess.check_output", "<module>"),
        (4, "subprocess.call", "<module>"),
        (5, "subprocess.check_call", "<module>"),
    ]
    assert timeout_less_calls(good) == timeout_less_calls(broken) == hits
    good.write_text(collision_source, encoding="utf-8")
    collision_hits = timeout_less_calls_from_source(collision_source)
    assert [(hit.lineno, hit.name, hit.qualname) for hit in collision_hits] == [
        (2, expected_name, "<module>"),
    ]
    assert timeout_less_calls(good) == collision_hits
    assert guard._collect_aliases(ast.parse(source))["Popen"] == {"Popen"}
    broken.write_text("import subprocess\nsubprocess.call(\n", encoding="utf-8")
    with pytest.raises(SyntaxError) as exc:
        timeout_less_calls(broken)
    assert exc.value.filename == str(broken)


@pytest.mark.parametrize("root", [_SCRIPTS_ROOT, _TESTS_ROOT], ids=["scripts", "tests"])
def test_cached_findings_equal_uncached_findings_on_full_tree(root: Path) -> None:
    for path in sorted(root.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        expected = timeout_less_calls_from_source(source, filename=str(path))
        assert timeout_less_calls(path) == expected, path
        assert timeout_less_calls(path) == expected, path


# Import shapes the former line-anchored prefilter skipped (#10782).
_NON_LINE_ANCHORED_IMPORTS = {
    "nested-block": "if True: import subprocess\nsubprocess.run(['echo'])\n",
    "semicolon": "x = 1; import subprocess\nsubprocess.run(['echo'])\n",
    "backslash-continuation": "import \\\nsubprocess\nsubprocess.run(['echo'])\n",
    "from-import-after-semicolon": "x = 1; from subprocess import run\nrun(['echo'])\n",
    "nfkc-normalised-identifier": "import \uff53ubprocess\nsubprocess.run(['echo'])\n",
    "module-alias": "import subprocess as sp\nsp.run(['echo'])\n",
    "comma-separated-modules": "import os, subprocess as sp\nsp.call(['echo'])\n",
    "from-import-alias": "from subprocess import check_output as execute\nexecute(['echo'])\n",
    "from-import-continuation": "from \\\nsubprocess import check_call\ncheck_call(['echo'])\n",
    "comma-separated-functions": (
        "from subprocess import run, call, check_output, check_call\ncheck_output(['echo'])\n"
    ),
    "parenthesized-from-import": "from subprocess import (\nrun as execute,\ncall,\n)\nexecute(['echo'])\n",
    "nfkc-module-and-call": "import \uff53ubprocess as sp\nsp.\uff52un(['echo'])\n",
    "nfkc-from-import": "from \uff53ubprocess import run as execute\nexecute(['echo'])\n",
}


@pytest.mark.parametrize("source", _NON_LINE_ANCHORED_IMPORTS.values(), ids=_NON_LINE_ANCHORED_IMPORTS.keys())
def test_non_line_anchored_subprocess_imports_are_reported_by_both_entry_points(
    source: str, tmp_path: Path
) -> None:
    from_source = timeout_less_calls_from_source(source)
    path = tmp_path / "calls.py"
    path.write_text(source, encoding="utf-8")
    from_path = timeout_less_calls(path)
    assert len(from_source) == 1
    assert from_path == from_source


@pytest.mark.parametrize("source", _NON_LINE_ANCHORED_IMPORTS.values(), ids=_NON_LINE_ANCHORED_IMPORTS.keys())
def test_non_line_anchored_subprocess_import_fails_the_cli(
    source: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    test_file = tmp_path / "tests" / "test_shape.py"
    test_file.parent.mkdir(parents=True)
    test_file.write_text(source, encoding="utf-8")
    assert main([str(test_file), "--root", str(tmp_path)]) == 1
    assert "tests/test_shape.py" in capsys.readouterr().err


def test_prefilter_still_skips_sources_that_cannot_import_subprocess() -> None:
    assert timeout_less_calls_from_source("import os\nos.system('true')\n") == []
    assert timeout_less_calls_from_source("") == []


@pytest.mark.parametrize("source", [
    "",
    "import os\nos.system('true')\n",
    "import subprocess_timeout_guard\nsubprocess_timeout_guard.run()\n",
    "from my_subprocess import run\nrun()\n",
    "import subprocess2\nsubprocess2.call()\n",
    "label = '\u2603'\n",
    "import \uff53ubprocess_helper\n",
])
def test_prefilter_skips_ast_parsing_for_irrelevant_sources(
    source: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "irrelevant.py"
    path.write_text(source, encoding="utf-8")
    assert guard.timeout_less_calls_from_tree(ast.parse(source)) == []

    def unexpected_parse(*args, **kwargs):
        pytest.fail("irrelevant source reached the AST parser")

    monkeypatch.setattr(guard.ast, "parse", unexpected_parse)
    monkeypatch.setattr(guard, "parse_test_source", unexpected_parse)
    assert timeout_less_calls_from_source(source) == []
    assert timeout_less_calls(path) == []


def test_prefilter_preserves_candidate_syntax_errors(tmp_path: Path) -> None:
    """Keep parse errors visible and scan local wildcard ASTs rejected by compile."""
    source = "import subprocess\nsubprocess.run(\n"
    path = tmp_path / "broken.py"
    path.write_text(source, encoding="utf-8")
    with pytest.raises(SyntaxError) as from_source:
        timeout_less_calls_from_source(source, filename=str(path))
    with pytest.raises(SyntaxError) as from_path:
        timeout_less_calls(path)
    assert from_source.value.filename == from_path.value.filename == str(path)

    local_wildcard = "def helper():\n    from subprocess import *\n    run(['echo'])\n"
    with pytest.raises(SyntaxError, match=r"import \* only allowed at module level"):
        compile(local_wildcard, str(path), "exec")
    path.write_text(local_wildcard, encoding="utf-8")
    hits = timeout_less_calls_from_source(local_wildcard)
    assert [(hit.lineno, hit.name, hit.qualname) for hit in hits] == [(3, "subprocess.run", "helper")]
    assert timeout_less_calls(path) == hits


@pytest.mark.parametrize("raw", [b"# invalid UTF-8: \xff\n", b"import subprocess\n# \xff\n"])
def test_prefilter_does_not_swallow_encoding_errors(raw: bytes, tmp_path: Path) -> None:
    path = tmp_path / "bad_encoding.py"
    path.write_bytes(raw)
    with pytest.raises(UnicodeDecodeError):
        timeout_less_calls(path)


def test_prefilter_does_not_swallow_missing_files(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        timeout_less_calls(tmp_path / "missing.py")


@pytest.mark.parametrize("root", [_SCRIPTS_ROOT, _TESTS_ROOT], ids=["scripts", "tests"])
@_without_cyclic_gc
def test_prefilter_findings_equal_unfiltered_ast_findings_on_full_tree(root: Path) -> None:
    """The prefilter may only skip files the AST visitor would not flag (#10782)."""
    # Reuse #10746's GC scope while the independent per-file ASTs are released.
    for path in sorted(root.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        unfiltered = guard.timeout_less_calls_from_tree(ast.parse(source, filename=str(path)))
        assert timeout_less_calls(path) == unfiltered, path
        assert timeout_less_calls_from_source(source, filename=str(path)) == unfiltered, path


@pytest.mark.parametrize("enabled", [False, True])
def test_full_tree_prefilter_boundary_preserves_literal_findings_and_gc_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, enabled: bool
) -> None:
    """GC deferral must retain positive findings and safe siblings at all entry points."""
    positive = tmp_path / "positive.py"
    positive.write_text(
        "import subprocess as sp\nfrom subprocess import call as invoke\n"
        "def helper():\n    sp.run(['unsafe'])\n    invoke(['also-unsafe'])\n"
        "    sp.run(['safe'], timeout=30)\n",
        encoding="utf-8",
    )
    (tmp_path / "safe.py").write_text("import os\nos.getcwd()\n", encoding="utf-8")
    observed = {"tree": [], "path": [], "source": []}

    def recording(entry, scan):
        def run(*args, **kwargs):
            assert gc.isenabled() is False
            hits = scan(*args, **kwargs)
            observed[entry].append([(hit.lineno, hit.name, hit.qualname) for hit in hits])
            return hits
        return run

    monkeypatch.setattr(guard, "timeout_less_calls_from_tree", recording("tree", guard.timeout_less_calls_from_tree))
    monkeypatch.setitem(globals(), "timeout_less_calls", recording("path", timeout_less_calls))
    monkeypatch.setitem(globals(), "timeout_less_calls_from_source", recording("source", timeout_less_calls_from_source))
    was_enabled = gc.isenabled()
    (gc.enable if enabled else gc.disable)()
    try:
        test_prefilter_findings_equal_unfiltered_ast_findings_on_full_tree(tmp_path)
        assert gc.isenabled() is enabled
        positive_hits = [(4, "subprocess.run", "helper"), (5, "subprocess.call", "helper")]
        assert observed["path"] == observed["source"] == [positive_hits, []]
        # The oracle visits both files; the candidate also reaches each real API's visitor.
        assert observed["tree"] == [positive_hits, positive_hits, positive_hits, []]
    finally:
        (gc.enable if was_enabled else gc.disable)()


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("failure", ["tree", "path", "source", "syntax", "encoding", "missing", "interrupt"])
def test_full_tree_prefilter_boundary_rejects_lost_findings_and_restores_gc_on_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, enabled: bool, failure: str
) -> None:
    """Each entry point must reject a lost literal violation; errors must restore GC."""
    path = tmp_path / "positive.py"
    path.write_text("import subprocess\nsubprocess.run(['unsafe'])\n", encoding="utf-8")
    error = AssertionError
    if failure in {"tree", "path", "source"}:
        def lost_findings(*args, **kwargs):
            return []
        if failure == "tree":
            # Replace only the oracle's first invocation, leaving API visitors real.
            original = guard.timeout_less_calls_from_tree
            def lost_oracle(tree):
                monkeypatch.setattr(guard, "timeout_less_calls_from_tree", original)
                return []
            monkeypatch.setattr(guard, "timeout_less_calls_from_tree", lost_oracle)
        else:
            name = "timeout_less_calls" if failure == "path" else "timeout_less_calls_from_source"
            monkeypatch.setitem(globals(), name, lost_findings)
    elif failure == "syntax":
        path.write_text("import subprocess\nsubprocess.run(\n", encoding="utf-8")
        error = SyntaxError
    elif failure == "encoding":
        path.write_bytes(b"# invalid UTF-8: \xff\n")
        error = UnicodeDecodeError
    else:
        original_read = guard.read_test_source
        def interrupted_read(source_path):
            if failure == "interrupt":
                raise KeyboardInterrupt("scan interrupted")
            source_path.unlink()
            return original_read(source_path)
        monkeypatch.setattr(guard, "read_test_source", interrupted_read)
        error = KeyboardInterrupt if failure == "interrupt" else FileNotFoundError
    was_enabled = gc.isenabled()
    (gc.enable if enabled else gc.disable)()
    try:
        with pytest.raises(error):
            test_prefilter_findings_equal_unfiltered_ast_findings_on_full_tree(tmp_path)
        assert gc.isenabled() is enabled
    finally:
        (gc.enable if was_enabled else gc.disable)()


def test_cached_findings_reuse_the_visitor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "calls.py"
    source = "import subprocess\nsubprocess.run(['same'])\n"
    path.write_text(source, encoding="utf-8")
    expected = timeout_less_calls_from_source(source)
    assert len(expected) == 1
    calls = []
    original = guard.timeout_less_calls_from_tree

    def counted(tree):
        calls.append(tree)
        return original(tree)

    monkeypatch.setattr(guard, "timeout_less_calls_from_tree", counted)
    assert timeout_less_calls(path) == expected
    assert timeout_less_calls(path) == expected
    assert len(calls) == 1


def test_no_unallowlisted_timeout_less_subprocess_calls_under_scripts() -> None:
    """Fail CI on unallowlisted timeout-less subprocess calls in scripts/ and reject stale allowlist entries (#7176)."""
    allowlist_entries = load_allowlist(_ALLOWLIST_PATH)
    actual_hits, scan_errors = scan_scripts(_SCRIPTS_ROOT, _REPO_ROOT)
    if scan_errors:
        pytest.fail("Syntax errors encountered while scanning scripts/:\n" + "\n".join(scan_errors))

    unallowlisted, stale_entries = compare_allowlist(allowlist_entries, actual_hits)
    errors: list[str] = []
    if unallowlisted:
        errors.append(UNALLOWLISTED_PREAMBLE + "\n".join(unallowlisted))
    if stale_entries:
        errors.append(STALE_PREAMBLE + "\n".join(stale_entries))

    assert not errors, "\n\n".join(errors)


_ROTATION_BEFORE = textwrap.dedent(
    """\
    import subprocess

    def helper():
        subprocess.run(["git", "status"], check=False)
        subprocess.run(["sleep", "999"], check=False)
    """
)

_ROTATION_AFTER = textwrap.dedent(
    """\
    import subprocess

    def helper():
        subprocess.run(["git", "status"], check=False, timeout=30)
        subprocess.run(["other", "cmd"], check=False)
    """
)


def test_call_shape_hash_is_location_independent_and_argument_sensitive() -> None:
    """F4: same call text keeps its hash after a line shift; a different argv does not."""
    moved = textwrap.dedent(
        """\
        import subprocess

        def helper():
            x = 1
            subprocess.run(["git", "status"], check=False)
        """
    )
    original = timeout_less_calls_from_source(_ROTATION_BEFORE)
    shifted = timeout_less_calls_from_source(moved)
    assert len(original) == 2
    assert len(shifted) == 1
    # First original call is the git-status site; moving it must keep the shape.
    assert shifted[0].shape_hash == original[0].shape_hash
    assert shifted[0].lineno != original[0].lineno
    assert original[0].shape_hash != original[1].shape_hash
    assert original[0].qualname == "helper"
    assert len(original[0].shape_hash) == SHAPE_HASH_HEX_LEN


def test_rotated_call_under_same_qualname_cannot_reuse_old_key() -> None:
    """F4: bounding one site and adding a different timeout-less call fails both ways."""
    before = timeout_less_calls_from_source(_ROTATION_BEFORE)
    after = timeout_less_calls_from_source(_ROTATION_AFTER)
    rel = "scripts/demo.py"
    before_keys = [hit.allowlist_key(rel) for hit in before]
    after_keys = [hit.allowlist_key(rel) for hit in after]
    assert len(before_keys) == 2
    assert len(after_keys) == 1
    # Old count-only key would have been path::helper::subprocess.run with count 2→1.
    # The remaining after-call must not share a shape with either before-call.
    assert after_keys[0] not in before_keys

    unallowlisted, stale = compare_allowlist(before_keys, {after_keys[0]: after})
    assert len(unallowlisted) == 1
    assert after_keys[0] in unallowlisted[0]
    assert unallowlisted[0].startswith(after_keys[0])
    stale_keys = {line.split(" ", 1)[0] for line in stale}
    assert set(before_keys) == stale_keys


def test_unallowlisted_line_is_paste_ready_key() -> None:
    """F3: the unallowlisted line starts with path::qualname::callee::shape."""
    hits = timeout_less_calls_from_source(_ROTATION_BEFORE)
    key = hits[0].allowlist_key("scripts/demo.py")
    path, qualname, callee, shape = parse_allowlist_key(key)
    assert (path, qualname, callee) == ("scripts/demo.py", "helper", "subprocess.run")
    assert len(shape) == SHAPE_HASH_HEX_LEN
    line = format_unallowlisted_line(key, lineno=hits[0].lineno, actual_count=1, allowed_count=0)
    assert line.startswith(key)
    assert line.split("  #", 1)[0] == key
    assert key.count("::") == ALLOWLIST_KEY_PARTS - 1
    assert "path::qualname::callee::shape" in UNALLOWLISTED_PREAMBLE
    with pytest.raises(ValueError, match="path::qualname::callee::shape"):
        parse_allowlist_key("scripts/demo.py::helper::subprocess.run")


def test_stale_message_mentions_rename_case() -> None:
    """F3: stale-entry copy names the rename / qualname-move case."""
    assert "renamed" in STALE_PREAMBLE
    assert "qualname" in STALE_PREAMBLE
    line = format_stale_line(
        "scripts/old.py::gone::subprocess.run::0123456789abcdef",
        allowed_count=1,
        actual_count=0,
    )
    assert line.startswith("scripts/old.py::gone::subprocess.run::0123456789abcdef")


def test_empty_allowlist_is_valid_endgame() -> None:
    """F7: burning down to zero keys must not fail CI."""
    unallowlisted, stale = compare_allowlist([], {})
    assert unallowlisted == []
    assert stale == []
    entries = load_allowlist(_ALLOWLIST_PATH)
    # File may still hold SKIP rows today; empty is legal once they go.
    assert entries == sort_allowlist_entries(entries)


def test_allowlist_sort_advice_is_c_locale() -> None:
    """F7: sort advice must not depend on the operator's libc locale."""
    assert "LC_ALL=C" in SORT_ADVICE
    # Byte order, not locale-aware str collation.
    assert sort_allowlist_entries(["b::x", "a::x", "A::x"]) == ["A::x", "a::x", "b::x"]


def test_deliberately_hanging_test_is_named_by_pytest_timeout(tmp_path: Path) -> None:
    """Prove pytest-timeout fails fast and names the hanging nodeid (#5740 AC).

    Runs an isolated child pytest so the hang cannot stall this suite. The child
    uses a 0.25-second budget; we allow a generous outer bound so flake from
    process startup does not become another hang.
    """
    hang_dir = tmp_path / "hang_suite"
    hang_dir.mkdir()
    hang_test = hang_dir / "test_intentional_hang.py"
    hang_test.write_text(
        textwrap.dedent(
            """\
            import time

            def test_intentional_forever_sleep():
                time.sleep(3600)
            """
        ),
        encoding="utf-8",
    )

    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("PYTEST_") and key not in {"PYTEST_CURRENT_TEST", "PYTEST_ADDOPTS"}
    }

    completed = subprocess.run(
        [
            str(project_python()),
            "-m",
            "pytest",
            str(hang_test),
            "-p",
            "no:xdist",
            "-p",
            "timeout",
            "--timeout=0.25",
            f"--timeout-method={_EXPECTED_TIMEOUT_METHOD}",
            "-o",
            "addopts=",
            # Count only the test function. A budget that ends in a slow setup races pytest's
            # output capture, and the whole report can be lost.
            "-o",
            "timeout_func_only=true",
            "-q",
            "--tb=line",
        ],
        cwd=str(_REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )

    combined = f"{completed.stdout}\n{completed.stderr}"
    assert completed.returncode != 0, "hanging test must fail under pytest-timeout, not pass/skip:\n" + combined
    assert "test_intentional_forever_sleep" in combined, (
        "pytest-timeout must name the hanging test in its output "
        f"(budget={_EXPECTED_PYTEST_TIMEOUT_SECONDS}s documented; child used 0.25s):\n" + combined
    )
    # Either Failed: Timeout / +++ Timeout / Failed: Timeout >… depending on version.
    assert "timeout" in combined.lower(), "expected a timeout failure signal in child pytest output:\n" + combined


def test_cli_fails_on_timeout_less_test_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI fails on a temp tests/ file with a timeout-less subprocess.run (#8750)."""
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir(parents=True)
    test_file = tests_dir / "test_unbounded.py"
    test_file.write_text(
        textwrap.dedent(
            """\
            import subprocess

            def test_unbounded():
                subprocess.run(["echo", "hi"])
            """
        ),
        encoding="utf-8",
    )

    exit_code = main([str(test_file), "--root", str(tmp_path)])
    assert exit_code == 1
    err = capsys.readouterr().err
    assert TESTS_TIMEOUT_PREAMBLE.strip() in err
    assert "tests/test_unbounded.py:4 subprocess.run" in err


def test_cli_passes_on_bounded_test_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI passes on a temp tests/ file when timeout= is specified (#8750)."""
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir(parents=True)
    test_file = tests_dir / "test_bounded.py"
    test_file.write_text(
        textwrap.dedent(
            """\
            import subprocess

            def test_bounded():
                subprocess.run(["echo", "hi"], timeout=30)
            """
        ),
        encoding="utf-8",
    )

    exit_code = main([str(test_file), "--root", str(tmp_path)])
    assert exit_code == 0
    err = capsys.readouterr().err
    assert err == ""


def test_cli_fails_on_unallowlisted_scripts_call_and_passes_when_allowlisted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """CLI fails on unallowlisted scripts/ call and passes on allowlisted one (#8750)."""
    scripts_dir = tmp_path / "scripts"
    scripts_dir.mkdir(parents=True)
    script_file = scripts_dir / "tool.py"
    script_file.write_text(
        textwrap.dedent(
            """\
            import subprocess

            def do_work():
                subprocess.run(["echo", "hi"])
            """
        ),
        encoding="utf-8",
    )

    # 1. Unallowlisted call fails with exit code 1 and paste-ready key
    exit_code = main([str(script_file), "--root", str(tmp_path)])
    assert exit_code == 1
    err = capsys.readouterr().err
    assert UNALLOWLISTED_PREAMBLE.strip() in err
    assert "scripts/tool.py::do_work::subprocess.run::" in err

    # Extract the paste-ready key printed in stderr
    match = re.search(r"(scripts/tool\.py::do_work::subprocess\.run::[0-9a-f]{16})", err)
    assert match is not None, f"Expected paste-ready key in stderr: {err}"
    allowlist_key = match.group(1)

    # 2. Allowlisted call passes with exit code 0
    allowlist_file = tmp_path / "scripts" / "ci" / "subprocess_timeout_allowlist.txt"
    allowlist_file.parent.mkdir(parents=True, exist_ok=True)
    allowlist_file.write_text(f"{allowlist_key}\n", encoding="utf-8")

    exit_code = main([str(script_file), "--root", str(tmp_path)])
    assert exit_code == 0
    assert capsys.readouterr().err == ""


def test_cli_without_paths_agrees_with_repo_tests_on_main(capsys: pytest.CaptureFixture[str]) -> None:
    """CLI without paths agrees with repo tests on current main (both clean) (#8750)."""
    exit_code = main([])
    assert exit_code == 0
    assert capsys.readouterr().err == ""


def test_cli_help_standard(capsys: pytest.CaptureFixture[str]) -> None:
    """CLI meets the --help standard (cli-help-standard.md) (#8750)."""
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "Check Python files under tests/ and scripts/ for timeout-less subprocess calls." in out
    assert "Examples:" in out
    assert "Outputs:" in out
    assert "Exit codes:" in out
    assert "Related:" in out


def test_cli_syntax_error_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI exits 2 on Python syntax errors in checked files (#8750)."""
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir(parents=True)
    bad_file = tests_dir / "test_syntax.py"
    bad_file.write_text("def broken(: pass\n", encoding="utf-8")

    exit_code = main([str(bad_file), "--root", str(tmp_path)])
    assert exit_code == 2
    err = capsys.readouterr().err
    assert "syntax error while scanning" in err


def test_cli_missing_path_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI exits 2 on non-existent file paths (#8750)."""
    missing = tmp_path / "tests" / "missing.py"
    exit_code = main([str(missing), "--root", str(tmp_path)])
    assert exit_code == 2
    err = capsys.readouterr().err
    assert "path does not exist" in err
