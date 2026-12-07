"""Repository path boundary for fresh build engine file access."""

from __future__ import annotations

import os
import re
import stat
from collections.abc import Collection
from contextlib import ExitStack
from pathlib import Path

SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
_ADAPT_SOURCE = re.compile(r"curriculum/l2-uk-en/a1-v1/[a-z0-9]+(?:-[a-z0-9]+)*/(?:module\.md|activities\.yaml)")


def public_diagnostic(message: str, repo_root: Path) -> str:
    """Keep repository-relative diagnostics; withhold external absolute paths."""
    root = str(repo_root.resolve())
    # Preserve HTTP(S) URL tokens before either path replacement, even when their URL
    # path happens to contain the repository root.
    parts = re.split(r"([A-Za-z][A-Za-z0-9+.-]*://[^\s\"'<>]+)", message)
    for index in range(len(parts)):
        if index % 2 and re.match(r"https?://", parts[index], re.IGNORECASE):
            continue
        part = re.sub(re.escape(root) + r"(?=/|$|[\s\"'<>()[\]{},;:])", ".", parts[index])
        # Exception messages may name files outside the repository (including home
        # directories). Their locations are never useful in tracked build state.
        parts[index] = re.sub(r"(?<![\w./])/(?:[^\s\"'<>()[\]{},;]+)", "<external-path>", part)
    return "".join(parts)


def validate_module(level: str, slug: str) -> None:
    """Reject malformed module identifiers before building any filesystem path."""
    from scripts.build.fresh.draft_schema import LEVELS

    if level not in LEVELS:
        raise ValueError(f"invalid_level: {level}")
    if not SLUG_RE.fullmatch(slug):
        raise ValueError(f"invalid_slug: {slug}")


def checked_path(repo_root: Path, relative: str | Path, allowed_root: str | Path) -> Path:
    """Build a literal repo path, then reject symlinks escaping its allowed root."""
    root = repo_root.resolve()
    rel = Path(relative)
    allowed = Path(allowed_root)
    if rel.is_absolute() or allowed.is_absolute() or ".." in rel.parts or ".." in allowed.parts:
        raise ValueError(f"path_outside_allowed_root: {relative}")
    path = (root / rel).resolve()
    boundary = root / allowed  # Keep this lexical: a symlink cannot redefine the allowed root.
    if not path.is_relative_to(boundary):
        raise ValueError(f"path_outside_allowed_root: {relative}")
    parts = path.relative_to(root).parts
    if ((parts[:2] == ("curriculum", "l2-uk-en") and len(parts) > 2
            and parts[2] not in {"lesson-plans", "evidence"})
            or "wiki" in parts or any(part.endswith("-v1") for part in parts)):
        raise ValueError(f"path_forbidden: {relative}")
    return path


def checked_existing_path(repo_root: Path, path: Path, allowed_root: str | Path) -> Path:
    """Check a path assembled by an engine helper without trusting its resolution."""
    try:
        relative = path.relative_to(repo_root.resolve())
    except ValueError as err:
        raise ValueError(f"path_outside_allowed_root: {path}") from err
    return checked_path(repo_root, relative, allowed_root)


def _read_literal_file(repo_root: Path, relative: Path) -> bytes:
    """Open a prevalidated relative path without following a link in any component."""
    with ExitStack() as opened:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        directory = os.open(repo_root.resolve(), flags)
        opened.callback(os.close, directory)
        for component in relative.parts[:-1]:
            directory = os.open(component, flags, dir_fd=directory)
            opened.callback(os.close, directory)
        descriptor = os.open(relative.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError(f"adapt_file_forbidden: {relative}")
            return stream.read()


def read_adapt_selection_file(repo_root: Path, relative: Path, evidence: Path) -> bytes:
    checked_path(repo_root, relative, evidence)
    return _read_literal_file(repo_root, relative)


def read_adapt_source(repo_root: Path, relative: str, listed: Collection[str]) -> bytes:
    """Read only a validated selection's earlier-edition lesson or activity file."""
    if relative not in listed:
        raise ValueError(f"adapt_source_unlisted: {relative}")
    if not _ADAPT_SOURCE.fullmatch(relative) or Path(relative).parts[3] in {"audit", "discovery", "plans", "wiki"}:
        raise ValueError(f"adapt_source_forbidden: {relative}")
    try:
        return _read_literal_file(repo_root, Path(relative))
    except OSError as err:
        raise ValueError(f"adapt_source_unreadable: {relative}: {err.strerror}") from err


def canary_state_dir(repo_root: Path, level: str, slug: str, directory: Path) -> Path | None:
    """Recognize the expected repository-relative shape for one anonymized draft."""
    base = repo_root / "curriculum/l2-uk-en/evidence" / level / "_state" / slug / "canary"
    if not directory.is_relative_to(base):
        return None
    labels = directory.relative_to(base).parts
    return directory if len(labels) == 2 and all(SLUG_RE.fullmatch(label) for label in labels) else None


def checked_scratch_path(repo_root: Path, path: Path, *, canary_dir: Path | None = None) -> Path:
    """Keep explicit canary inputs and outputs in the task's scratch directory."""
    scratch = Path(os.environ.get("LU_TASK_SCRATCH", ""))
    if not scratch.is_absolute() or not scratch.is_dir():
        raise ValueError("scratch_directory_required: LU_TASK_SCRATCH must name an existing absolute directory")
    root = scratch.resolve()
    resolved = path.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("path_outside_scratch: canary files must be inside LU_TASK_SCRATCH")
    if canary_dir is not None:
        if not path.is_relative_to(canary_dir) or resolved != path:
            raise ValueError("canary_path_invalid: use the draft directory and its own site subdirectory")
    elif resolved.is_relative_to(repo_root) and not resolved.is_relative_to(repo_root / "batch_state"):
        raise ValueError("scratch_path_invalid: use a path outside the checkout, under batch_state, or a canary draft")
    return resolved
