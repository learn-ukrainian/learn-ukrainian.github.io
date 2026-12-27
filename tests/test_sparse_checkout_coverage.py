"""Every CI job with a partial checkout lists the repository files that it needs.

Defect class: a program that a job starts imports a module, or a step names a file, that the
job's ``sparse-checkout`` list leaves out, so the job fails only once it runs in CI (#9932).

Jobs are found from the workflow files. For each one the test takes the files that its steps name
and, for the Python programs that they start, everything these import from this repository.
A data file that such a program opens itself is not seen, unless a step names it too. Code that
cannot be followed makes the job unproven: it must stand in ``UNPROVEN`` or use a full checkout.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
import textwrap
from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]

RELEASE = "runs the installed lu_machinery release, whose reads of repository files are not visible here"
OTHER = "starts a program that is not Python"

# This list may only get shorter. A new job whose needs cannot be proven uses a full checkout (#13021).
UNPROVEN = {
    "cache-hygiene.yml: import-check": {RELEASE},
    "cache-hygiene.yml: prune": {RELEASE},
    "ci.yml: ci-gate": {RELEASE},
    "ci.yml: hydrate-release-assets": {OTHER},
    "ci.yml: pr-scope": {RELEASE},
    "ci.yml: pytest-report": {RELEASE},
    "ci.yml: queue-metadata-scan": {RELEASE},
    "ci.yml: refresh-pytest-durations": {RELEASE},
    "coverage-ref.yml: prepare": {RELEASE},
    "stale-branch-cleanup.yml: cleanup": {RELEASE},
}

_START = re.compile(
    # A path to Python or a variable such as $PYTHON_BIN, quoted or not.
    r"""(?<![\w./${}-])["']?(?:[\w./${}-]*/)?(?:python[\d.]*|\$\{?\w*PY(?:THON)?(?:_BIN)?\}?)["']?(?=\s)"""
    r"""(?:\s+-[A-Za-z]*[IBEPsSuOq])*\s+(?:"""
    r"""-m\s+(?P<module>[\w.]+)"""
    r"""|-c\s+(?:'(?P<single>[^']*)'|"(?P<double>[^"]*)")"""
    r"""|-(?=\s)[^\n]*?<<-?\s*['"]?(?P<tag>\w+)['"]?[^\n]*\n(?P<heredoc>.*?)\n[ \t]*(?P=tag)(?=\n|$)"""
    r"""|["']?(?P<file>[\w./-]+\.py)\b"""
    r"""|(?P<unread>\S+))""",
    re.DOTALL,
)
_OTHER_START = re.compile(
    r"(?:^|[;&|(!`]|\b(?:then|do|else|if|exec|sudo|env))[ \t]*"
    r"(?:node|npm|npx|make|uv|bash|sh|source|pytest|ruff|mypy|pre-commit)[ \t]",
    re.MULTILINE,
)
_PYTHON_LEFT = re.compile(r"""(?:^|[\s/"'(|;&])python[\d.]*["']?(?=$|[\s;|&)])""")
_OTHER_SOURCE = (".sh", ".js", ".mjs", ".cjs", ".ts")
_SCRIPTED_CHECKOUT = re.compile(r"\bgit\b[^\n]*\s(?:sparse-checkout|--sparse)\b")
_CHOOSES_MODULE = {"import_module", "__import__", "run_module", "run_path", "spec_from_file_location"}


class _Repository:
    def __init__(self, root: Path, scratch: Path) -> None:
        self.root = root
        self.rules = scratch / "sparse-checkout-rules"
        self.files = self._git("ls-files", "-z")
        sources = [path.removesuffix(".py").split("/") for path in self.files if path.endswith(".py")]
        # Every name under which some folder on sys.path could offer a module of this repository.
        self.names = {part for source in sources for part in source} - sys.stdlib_module_names

    def _git(self, *command: str, paths: str = "") -> frozenset[str]:
        listed = subprocess.run(
            ["git", *command], cwd=self.root, input=paths, capture_output=True, text=True, check=True, timeout=30
        )
        return frozenset(filter(None, listed.stdout.split("\0")))

    def selected(self, patterns: str) -> frozenset[str]:
        """The files that Git itself keeps for this list."""
        self.rules.write_text(patterns, encoding="utf-8")
        command = ("sparse-checkout", "check-rules", "-z", "--no-cone", "--rules-file", str(self.rules))
        return self._git(*command, paths="\0".join(self.files))

    def module(self, name: str, folders: tuple[str, ...]) -> str | None:
        path = name.replace(".", "/")
        candidates = (f"{folder}{path}{end}" for folder in folders for end in (".py", "/__init__.py"))
        return next((candidate for candidate in candidates if candidate in self.files), None)

    def action(self, uses: str) -> str | None:
        """The action file of ``./path``; a nested checkout puts its own folder before the path."""
        parts = uses.removeprefix("./").split("/") if uses.startswith("./") else []
        found = ("/".join([*parts[start:], "action.yml"]) for start in range(len(parts)))
        return next((path for path in found if path in self.files), None)

    def steps(self, steps: list[dict], inputs: dict[str, object] | None = None) -> Iterator[dict]:
        """The steps of a job, each followed by those of the action of this repository that it uses."""
        for step in steps:
            if not _may_run(str(step.get("if", "")), inputs or {}):
                continue
            yield step
            if action := self.action(str(step.get("uses", ""))):
                spec = yaml.safe_load((self.root / action).read_text(encoding="utf-8"))
                defaults = {name: (value or {}).get("default") for name, value in (spec.get("inputs") or {}).items()}
                yield from self.steps(spec["runs"].get("steps", []), defaults | step.get("with", {}))


def _may_run(condition: str, inputs: dict[str, object]) -> bool:
    """False only when a comparison with a known action input already rules the step out."""
    for part in condition.split("&&") if "||" not in condition else ():
        match = re.fullmatch(r"\s*inputs\.([\w-]+)\s*([!=]=)\s*'([^']*)'\s*", part)
        value = inputs.get(match[1], "${{") if match else "${{"
        value = str(value).lower() if isinstance(value, bool) else str(value)
        if match and "${{" not in value and (value == match[3]) != (match[2] == "=="):
            return False
    return True


def _is_partial(step: dict) -> bool:
    listed = str(step.get("uses", "")).startswith("actions/checkout@") and step.get("with", {}).get("sparse-checkout")
    return bool(listed or _SCRIPTED_CHECKOUT.search(str(step.get("run", ""))))


def _imports(tree: ast.AST, package: list[str]) -> Iterator[tuple[str, str | None]]:
    """``(module, name)`` of each import, those inside functions included; ``name`` is None for ``import``."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.If) and ast.unparse(node.test) in ("TYPE_CHECKING", "typing.TYPE_CHECKING"):
            yield from _imports(ast.Module(node.orelse, []), package)
            continue
        if isinstance(node, ast.Import):
            yield from ((alias.name, None) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            module = ".".join([*base, *filter(None, [node.module])])
            yield from ((module, alias.name) for alias in node.names)
        yield from _imports(node, package)


class _Job:
    """What a job with a partial checkout needs from it, and why that may be incomplete."""

    def __init__(self, repository: _Repository, steps: list[dict]) -> None:
        self.repository = repository
        self.missing: dict[str, str] = {}
        self.unproven: set[str] = set()
        self.seen: set[str] = set()
        # Folder of each checkout -> the repository files in it.
        self.checkouts: dict[str, frozenset[str]] = {}
        for step in steps:
            self._step(step)

    def _step(self, step: dict) -> None:
        options, uses, script = step.get("with", {}), str(step.get("uses", "")), str(step.get("run", ""))
        if uses.startswith("actions/checkout@"):
            self._checkout(options)
            return
        if self.repository.action(uses):
            self._need(uses.removeprefix("./").rstrip("/") + "/action.yml", "is the action that a step uses")
        if _SCRIPTED_CHECKOUT.search(script):
            self.unproven.add("makes its partial checkout in a script")
        script = re.sub(r"\\\n\s*", " ", re.sub(r"(?m)^\s*#.*$", "", script))
        for text in (script, *map(str, options.values())):
            for name in re.findall(r"[\w.@+/-]+", text):
                self._need(name.removeprefix("./"), "is named in a step")
        whole = self.repository.files
        if any(folder and folder in script and files is not whole for folder, files in self.checkouts.items()):
            self.unproven.add("uses a second, partial checkout in a script")
        if self.checkouts.get("") is whole:
            return
        for start in _START.finditer(script):
            self._python(start)
        rest = _START.sub(" ", script)
        names = {name.removeprefix("./") for name in re.findall(r"[\w./-]+", rest)}
        if (
            step.get("shell", "bash") not in ("bash", "sh")
            or _PYTHON_LEFT.search(rest)
            or _OTHER_START.search(rest)
            or any(name.endswith(_OTHER_SOURCE) for name in names & whole)
        ):
            self.unproven.add(OTHER)

    def _checkout(self, options: dict) -> None:
        folder = str(options.get("path", ".")).strip("/")
        patterns = str(options.get("sparse-checkout", ""))
        files = self.repository.files
        if patterns.strip():
            if "${{" in patterns or str(options.get("sparse-checkout-cone-mode", True)).lower() != "false":
                self.unproven.add("its list is computed or in cone mode; set sparse-checkout-cone-mode: false")
            files = self.repository.selected(patterns)
        self.checkouts["" if folder == "." else f"{folder}/"] = files

    def _need(self, path: str, why: str) -> bool:
        """True when the checkout holds this file; a repository file that it leaves out is recorded."""
        folder = max((folder for folder in self.checkouts if path.startswith(folder)), key=len, default="")
        name = path.removeprefix(folder)
        present = name in self.checkouts.get(folder, frozenset())
        if name in self.repository.files and not present:
            self.missing.setdefault(name, why)
        return present

    def _python(self, start: re.Match[str]) -> None:
        code = next((start[group] for group in ("single", "double", "heredoc") if start[group] is not None), None)
        module, path = start["module"], (start["file"] or "").removeprefix("./")
        if code is not None:
            self._follow(textwrap.dedent(code), "a step's own code", [], ("",))
        elif path in self.repository.files:
            self._module(path, "is started by a step", ("", f"{path.rpartition('/')[0]}/"))
        elif module and self.repository.module(module, ("",)):
            main = f"{module}.__main__"
            started = main if self.repository.module(main, ("",)) else module
            self._follow(f"import {started}", "python -m in a step", [], ("",))
        elif module and module.split(".")[0] == "lu_machinery":
            self.unproven.add(RELEASE)
        elif module != "pip":
            self.unproven.add(f"starts Python with {module or path or start['unread']}, which cannot be followed")

    def _module(self, path: str, why: str, folders: tuple[str, ...]) -> None:
        if self._need(path, why) and path not in self.seen:
            self.seen.add(path)
            source = (self.repository.root / path).read_text(encoding="utf-8")
            self._follow(source, path, path.split("/")[:-1], folders)

    def _follow(self, source: str, origin: str, package: list[str], folders: tuple[str, ...]) -> None:
        tree = ast.parse(source)
        why = f"is imported by {origin}"
        for module, name in _imports(tree, package):
            if module.split(".")[0] == "lu_machinery":
                self.unproven.add(RELEASE)
            path = self.repository.module(f"{module}.{name}", folders) if name else None
            if path := path or self.repository.module(module, folders):
                self._module(path, why, folders)
            elif module.split(".")[0] in self.repository.names:
                self.unproven.add(f"{origin} imports {module}, which is not found from the folders known here")
            # Importing a.b.c runs a and a.b when the checkout has them. Without them Python
            # still finds a.b.c, so a left-out __init__.py alone is not a missing file.
            parts = module.split(".")
            for end in range(1, len(parts) + (name is not None)):
                parent = self.repository.module(".".join(parts[:end]), folders)
                if parent and parent in self.checkouts.get("", frozenset()):
                    self._module(parent, why, folders)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and ast.unparse(node.func).rpartition(".")[2] in _CHOOSES_MODULE:
                self.unproven.add(f"{origin} chooses a module at run time")


def _partial_jobs(root: Path, scratch: Path) -> dict[str, _Job]:
    repository = _Repository(root, scratch)
    jobs = {}
    for path in sorted((root / ".github" / "workflows").glob("*.y*ml")):
        for name, job in yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"].items():
            steps = list(repository.steps(job.get("steps", [])))
            if any(map(_is_partial, steps)):
                jobs[f"{path.name}: {name}"] = _Job(repository, steps)
    return jobs


@pytest.fixture(scope="module")
def partial_jobs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, _Job]:
    return _partial_jobs(ROOT, tmp_path_factory.mktemp("rules"))


def test_every_partial_checkout_holds_what_its_job_needs(partial_jobs: dict[str, _Job]) -> None:
    """Fails when a job's list leaves out a file that its steps or their imports need (#9932)."""
    assert partial_jobs, "no job with a partial checkout was found; the search is broken"
    missing = [f"{job}: {path} {why}" for job, found in partial_jobs.items() for path, why in found.missing.items()]
    assert not missing, "add these files to the job's sparse-checkout list:\n" + "\n".join(missing)


def test_jobs_that_cannot_be_proven_are_listed(partial_jobs: dict[str, _Job]) -> None:
    """Fails when a new job with a partial checkout runs code whose needs nobody can read."""
    assert {job: found.unproven for job, found in partial_jobs.items() if found.unproven} == UNPROVEN, (
        "remove a job from UNPROVEN once it is proven; give a new unproven job a full checkout"
    )


@pytest.mark.parametrize(
    ("run", "listed", "missing", "unproven"),
    [
        # The case of #9932: a listed program imports a new shared module that the list lacks.
        ("python3 -m app.ci.split", "app/ci/", {"app/common/client.py"}, False),
        ("python3 app/ci/split.py", "app/ci/", {"app/common/client.py"}, False),
        ("python3 - <<'PY'\nfrom app.ci import split\nPY", "app/ci/", {"app/common/client.py"}, False),
        ("python3 -m app.ci.split", "app/\n!app/common/", {"app/common/client.py"}, False),
        ("python3 -m app.ci.split", "app/ci/\napp/common/client.py", set(), False),
        ("cp app/data.json out.json", "app/ci/", {"app/data.json"}, False),
        ("npm run build", "app/ci/", set(), True),
        ('python3 "$SCRIPT"', "app/ci/", set(), True),
        ('"${RUNNER_TEMP}/venv/bin/python" -m app.ci.split', "app/ci/", {"app/common/client.py"}, False),
        ('"$LU_PYTHON" -m app.ci.split', "app/ci/", {"app/common/client.py"}, False),
        # The program reaches the module through another folder on sys.path.
        ("python3 -c 'import sys; sys.path.insert(0, \"app\"); import common.client'", "app/ci/", set(), True),
        # python -m runs the package's own __init__.py first.
        ("python3 -m app.plain", "app/*.py", {"app/common/client.py"}, False),
    ],
)
def test_a_left_out_file_or_unreadable_program_is_reported(
    tmp_path: Path, run: str, listed: str, missing: set[str], unproven: bool
) -> None:
    """Fails when the check itself goes blind and passes a job like the one of #9932."""
    step = {"uses": "actions/checkout@0", "with": {"sparse-checkout": listed, "sparse-checkout-cone-mode": False}}
    files = {
        ".github/workflows/new.yml": yaml.safe_dump({"jobs": {"new": {"steps": [step, {"run": run}]}}}),
        "app/__init__.py": "from app.common import client\n",
        "app/plain.py": "",
        "app/ci/split.py": "def main():\n    from app.common import client\n",
        "app/common/__init__.py": "",
        "app/common/client.py": "import json\n",
        "app/data.json": "{}",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    for command in (["init", "-q"], ["add", "."]):
        subprocess.run(["git", *command], cwd=tmp_path, check=True, timeout=30)
    job = _partial_jobs(tmp_path, tmp_path)["new.yml: new"]
    assert set(job.missing) == missing
    assert bool(job.unproven) == unproven
