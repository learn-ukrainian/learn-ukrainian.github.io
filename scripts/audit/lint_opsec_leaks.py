#!/usr/bin/env python3
"""Lint repository files and git diffs for Operational Security (OPSEC) leaks.

Scans tracked files, staged files, or specified git ranges for sensitive
infrastructure metadata that MUST NOT appear in the public repository
(learn-ukrainian/learn-ukrainian.github.io), public PRs, or public docs.

Forbidden items:
1. Raw IPv4 addresses (excluding loopback 127.0.0.1, 0.0.0.0, RFC 5737 doc IPs, public DNS, section headers)
2. Private Key headers (PKCS#1, PKCS#8, OPENSSH, RSA, EC, DSA, ENCRYPTED)
3. Raw SSH password-less auth method disclosure

Safe exclusions:
- RFC 1918 matches inside exact, live-verified public lab-pilot streams only
- Loopback / Localhost (127.0.0.1, 0.0.0.0)
- Standard Public DNS Resolvers (1.1.1.1, 1.0.0.1, 8.8.8.8, 8.8.4.4, 9.9.9.9, 4.2.2.2)
- Standard RFC 5737 Documentation IPs (e.g. 203.0.113.7, 198.51.100.4)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import zipfile
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

DEFAULT_GIT_TIMEOUT_SECONDS: float = 30.0
MAX_PUBLICATION_RETRY_WAIT_SECONDS = 60

# Regex to match IPv4 addresses: X.X.X.X where each X is 1-3 digits
_IPV4_RE = re.compile(r"\b(?P<ip>(?:[0-9]{1,3}\.){3}[0-9]{1,3})\b")

# Keywords indicating section / document hierarchy citations rather than network IP addresses (exact whole-word tokens)
_SECTION_CITATION_KEYWORDS = {"§", "section", "standard_ref", "textbook_ref", "chapter", "paragraph", "ref:", "title:", "pages:", "version", "semver"}

# Line heading context pattern (e.g. "### 4.1.3.1", "- 4.2.4.1", "1.2.3.4 Section Title", "| 4.1.3.1 |")
_SECTION_LINE_RE = re.compile(r"^\s*(?:[§#\*|-]|\d+\.)\s*(?:\d+\.){3}\d+|\|\s*(?:\d+\.){3}\d+\s*\|")

# Safe allowlist of four-octet IPs (loopback, public DNS, standard testing)
_SAFE_IP_ALLOWLIST = {
    "127.0.0.1",
    "127.0.1.1",
    "0.0.0.0",
    "1.1.1.1",
    "1.0.0.1",
    "8.8.8.8",
    "8.8.4.4",
    "9.9.9.9",
    "4.2.2.2",
}

# Forbidden Private Key & SSH / Auth / Credential patterns (dynamically built to avoid self-triggering)
_BEGIN_PRIV = "-----BEGIN " + "PRIVATE KEY-----"
_PWLESS_SSH = "passwordless " + "SSH"

_FORBIDDEN_PATTERNS = [
    (re.compile(r"-----BEGIN\s+(?:[A-Z0-9_-]+\s+)?PRIVATE\s+KEY-----", re.IGNORECASE), "Private Key Header (PKCS#1/PKCS#8/OpenSSH/RSA/EC/DSA/Encrypted)"),
    (re.compile(r"passwordless\s+SSH", re.IGNORECASE), "Raw SSH auth method disclosure"),
]

# Personal identifiers scrubbed from public learner-facing content.  Match the
# name stems rather than only their nominative forms: Ukrainian declension can
# produce Альони, Альоні, Альону, Альоною, or Альоно.  The leading word boundary
# prevents an embedded substring such as батальона from being treated as a name.
_SCRUBBED_PERSONAL_IDENTIFIER_TOKENS = ("alona", "альона")
_PERSONAL_IDENTIFIER_PATTERNS = tuple(
    (
        token,
        re.compile(
            rf"(?<!\w){re.escape(stem)}\w*\b",
            re.IGNORECASE,
        ),
    )
    for token, stem in (("alona", "alona"), ("альона", "альон"))
)

# This is deliberately exact rather than a broad directory exemption.  Tests
# exercise the detector directly, so no public learner-facing file is allowed
# to carry a regression marker.
_PERSONAL_IDENTIFIER_PATH_ALLOWLIST: frozenset[str] = frozenset()

_PUBLIC_PERSONAL_IDENTIFIER_ROOTS = (
    # All files that may be shipped by the static site, including pages, their
    # supporting source, and already-built public assets.
    Path("site/src"),
    Path("site/public"),
    Path("docs"),
)

# Category D: Private tracker citations in public documentation and agent rules
_PRIVATE_TRACKER_PATTERN = re.compile(
    r"\b(?:private|infra[-_]private)(?:[_\s]+(?:operational|infrastructure|infra|dataset|task|qa|tracking|coordination|hramatka))*(?:[_\s]+(?:issue|issues|tracker|repo|repository|ticket|tickets|board|hramatka)){0,2}[_\s:=(\[]*#[0-9]+\b",
    re.IGNORECASE,
)

_PUBLIC_AGENT_DOC_ROOTS = (
    Path("agents_extensions"),
    Path("docs/runbooks"),
    Path("docs/best-practices"),
    Path("docs/audits"),
    Path(".claude"),
    Path(".agent"),
    Path(".gemini"),
    Path(".codex"),
)

# File extensions to skip (strictly binary / generated / virtual environment files)
_SKIP_EXTENSIONS = {
    ".db", ".db-journal", ".sqlite", ".sqlite3", ".pyc", ".png", ".jpg", ".jpeg",
    ".gif", ".webp", ".zip", ".tar", ".gz", ".7z", ".pdf", ".mp3", ".wav", ".ogg",
    ".lock"
}

# Public content trees and test files scanned (F001 fix: preserve scripts/audit/ via filter_rel_paths)
_SKIP_PATH_SUBSTRINGS = [
    ".git/",
    ".venv/",
    "node_modules/",
    "data/sources.db",
    "data/vesum.db",
    "wiki/.state/",
    "docs/references/external/",
    "uv.lock",
    "audit/",
    "_archive/",
]


def is_rfc1918(p0: int, p1: int) -> bool:
    """Return True if IP is in RFC 1918 private address ranges."""
    if p0 == 10:
        return True
    if p0 == 172 and 16 <= p1 <= 31:
        return True
    return p0 == 192 and p1 == 168


def is_section_citation(line: str, filename: str, p0: int, p1: int, p2: int, p3: int) -> bool:
    """Return True if a 4-part number is a document section citation, network base address, or semver string."""
    # Network base address or major version block (e.g. 120.0.0.0, 131.0.0.0)
    if p1 == 0 and p2 == 0 and p3 == 0:
        return True

    # State Standard section codes / semver strings / outline numbering (e.g. 4.1.3.1, 1.4.1.2)
    if p0 <= 15 and p0 != 10 and p1 <= 30 and p2 <= 30 and p3 <= 30:
        line_lower = line.lower()
        if any(kw in line_lower for kw in _SECTION_CITATION_KEYWORDS):
            return True
        if _SECTION_LINE_RE.search(line):
            return True
        if "#" in line or '"""' in line or "'''" in line or "//" in line:
            return True
        if '"' in line or "'" in line or "`" in line or ":" in line or "-" in line or "(" in line or "[" in line:
            return True
        if filename.endswith(".md") or filename.endswith(".mdx") or filename.endswith(".yaml") or filename.endswith(".yml") or filename.endswith(".txt"):
            return True

    return False


def is_public_personal_identifier_path(filename: str) -> bool:
    """Return whether a path is a learner-facing tree protected from name leaks."""
    normalized = Path(filename.replace("\\", "/"))
    return any(normalized.is_relative_to(root) for root in _PUBLIC_PERSONAL_IDENTIFIER_ROOTS)


def check_personal_identifiers(content: str, filename: str) -> list[tuple[int, str, str]]:
    """Return scrubbed personal-name findings in public learner-facing content only."""
    normalized_filename = filename.replace("\\", "/")
    if (
        normalized_filename in _PERSONAL_IDENTIFIER_PATH_ALLOWLIST
        or not is_public_personal_identifier_path(normalized_filename)
    ):
        return []

    findings: list[tuple[int, str, str]] = []
    for line_number, line in enumerate(unicodedata.normalize("NFC", content).splitlines(), 1):
        for token, pattern in _PERSONAL_IDENTIFIER_PATTERNS:
            if pattern.search(line):
                findings.append((line_number, token, "Scrubbed personal identifier"))
    return findings


def is_public_agent_doc_path(filename: str) -> bool:
    """Return whether a path is public agent documentation or rule content."""
    normalized = Path(filename.replace("\\", "/"))
    return any(normalized.is_relative_to(root) for root in _PUBLIC_AGENT_DOC_ROOTS)


def check_private_tracker_citations(content: str, filename: str) -> list[tuple[int, str, str]]:
    """Return private tracker citation leaks in public agent documentation and rules."""
    normalized_filename = filename.replace("\\", "/")
    if not is_public_agent_doc_path(normalized_filename):
        return []

    findings: list[tuple[int, str, str]] = []
    lines = content.splitlines()
    for idx, line in enumerate(lines, 1):
        for match in _PRIVATE_TRACKER_PATTERN.finditer(line):
            findings.append((idx, match.group(0), "Private tracker citation disclosure (Category D OPSEC leak)"))
    return findings


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("ambiguous JSON")
    return obj


def _string_paths(value: object, path: tuple = ()) -> Iterator[tuple]:
    """Yield every JSON string in wire order, including object keys."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield ()  # key
            yield from _string_paths(child, (*path, key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _string_paths(child, (*path, index))
    elif isinstance(value, str):
        yield path


def _lab_api(endpoint: str) -> bytes:
    return subprocess.run(
        ["gh", "api", "--hostname", "github.com", endpoint],
        capture_output=True, check=True, timeout=15, cwd=REPO_ROOT,
    ).stdout


class _ProofRefused(ValueError):
    """Fixed, safe reason. Never print data from Git, gh, the archive or the seed."""


def _lab_repository() -> str:
    # The dispatcher sets GIT_DIR and GIT_WORK_TREE to the checkout being scanned.
    origin = publication_git("remote", "get-url", "--all", "origin").removesuffix("\n")
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
        r"([a-zA-Z0-9-]+/[a-zA-Z0-9_][a-zA-Z0-9_.-]*?)(?:\.git)?", origin,
    )
    if not match or publication_git("remote", "get-url", "--push", "--all", "origin") != origin + "\n":
        raise _ProofRefused("unverified repository")
    return match[1]


_LAB_WORKFLOW = ".github/workflows/lab-pilot.yml"


@lru_cache(maxsize=2)
def _hosted_artifact(repository: str, artifact_id: int) -> tuple[bytes, str, str, int, int, int]:
    """Share successful downloads within a scan. Never cache a submitted proof or verdict."""
    repo = f"repos/{repository}"
    public = json.loads(_lab_api(repo))
    if public["private"] is not False or public["visibility"] != "public" or public["full_name"] != repository:
        raise _ProofRefused("repository is not public")
    endpoint = f"{repo}/actions/artifacts/{artifact_id}"
    try:
        artifact = json.loads(_lab_api(endpoint))
    except subprocess.CalledProcessError:
        raise _ProofRefused("artifact missing or unavailable") from None
    if artifact["expired"] is not False:
        raise _ProofRefused("expired artifact")
    workflow = artifact["workflow_run"]
    if artifact["id"] != artifact_id:
        raise _ProofRefused("wrong artifact")
    if workflow["repository_id"] != public["id"] or workflow["head_repository_id"] != public["id"]:
        raise _ProofRefused("artifact from another repository")
    name = re.fullmatch(r"lab-run-v1-([1-9][0-9]*)-([1-9][0-9]*)-([a-f0-9]{64})", artifact["name"])
    if not name or not 0 < artifact["size_in_bytes"] <= 16 * 1024 * 1024:
        raise _ProofRefused("invalid lab artifact")
    attempt, job_id = int(name[1]), int(name[2])
    run_id = workflow["id"]
    if type(run_id) is not int or run_id <= 0:
        raise _ProofRefused("invalid run")
    run = json.loads(_lab_api(f"{repo}/actions/runs/{run_id}/attempts/{attempt}"))
    if any(run[key]["id"] != public["id"] or run[key]["full_name"] != repository
           or run[key]["private"] is not False for key in ("repository", "head_repository")):
        raise _ProofRefused("run from another or private repository")
    branch = public["default_branch"]
    if (not isinstance(branch, str) or not branch or run["head_branch"] != branch
            or workflow["head_branch"] != branch or run["event"] not in ("push", "schedule")):
        raise _ProofRefused("untrusted lab workflow ref or event")
    job = json.loads(_lab_api(f"{repo}/actions/jobs/{job_id}"))
    if (run["id"] != run_id or run["run_attempt"] != attempt or run["path"] != _LAB_WORKFLOW
            or job["id"] != job_id or job["run_id"] != run_id or job["run_attempt"] != attempt
            or job["runner_group_id"] != 0 or job["runner_group_name"] != "GitHub Actions"
            or job["conclusion"] != "success" or run["conclusion"] != "success"):
        raise _ProofRefused("unverified hosted lab job")

    raw = _lab_api(f"{endpoint}/zip")
    if len(raw) != artifact["size_in_bytes"] or artifact["digest"] != "sha256:" + hashlib.sha256(raw).hexdigest():
        raise _ProofRefused("artifact digest mismatch")
    return raw, artifact["digest"], name[3], run_id, attempt, job_id


def _hosted_lab_record(repository: str, artifact_id: int, proof: str, statement: str, local: dict) -> dict:
    """Bind each submitted manifest, index and statement to the verified archive."""
    raw, digest, manifest_digest, run_id, attempt, job_id = _hosted_artifact(repository, artifact_id)
    if local["archive_digest"] != digest:
        raise _ProofRefused("artifact digest mismatch")
    directory = Path(proof).stem
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if len(set(archive.namelist())) != len(archive.infolist()):
            raise _ProofRefused("ambiguous archive")

        def member(path: str) -> bytes:
            info = archive.getinfo(path)
            if info.file_size > 4 * 1024 * 1024 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise _ProofRefused("unsupported archive member")
            return archive.read(info)

        manifest = member("manifest.sha256")
        index_bytes = member(f"{directory}/index.json")
        row = member(f"{directory}/{statement}.json")
    if (manifest != local["manifest"].encode() or hashlib.sha256(manifest).hexdigest() != manifest_digest
            or f"{hashlib.sha256(index_bytes).hexdigest()}  {directory}/index.json".encode() not in manifest.splitlines()):
        raise _ProofRefused("invalid lab manifest")
    index = json.loads(index_bytes, object_pairs_hook=_unique_object)
    if (index != local["proofs"][proof] or index["schema"] != "kubedojo.lab_run.v1" or index["repository"] != repository
            or index["proof"] != proof or index["run_id"] != run_id or index["job_id"] != job_id
            or index["workflow_path"] != _LAB_WORKFLOW or index["run_attempt"] != attempt
            or index["statements"][statement] != hashlib.sha256(row).hexdigest()):
        raise _ProofRefused("invalid lab statement")
    record = json.loads(row, object_pairs_hook=_unique_object)
    if not isinstance(record, dict):
        raise _ProofRefused("invalid lab record")
    return record


def _verify_lab_stream(seed: dict, uri: str, stream: str, text: str) -> None:
    source = seed["sources"][uri]
    ref = source["lab_run"]
    artifact_id, proof, statement = ref["artifact_id"], ref["proof"], ref["statement"]
    if (type(artifact_id) is not int or artifact_id <= 0
            or not re.fullmatch(r"scripts/labs/proofs/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*\.json", proof)
            or not re.fullmatch(r"b[1-9][0-9]*[sv][1-9][0-9]*", statement)
            or ref["scope"] != stream or source["retrieval_uri"] != uri
            or uri != f"lab-run://{artifact_id}/{proof}/{statement}/{stream}"):
        raise _ProofRefused("invalid stream reference")
    repository = _lab_repository()
    local = seed["lab_runs"][str(artifact_id)]
    index = local["proofs"][proof]
    if index["repository"] != repository:
        raise _ProofRefused("another repository")
    hosted = _hosted_lab_record(repository, artifact_id, proof, statement, local)
    if text.encode() != hosted[stream]["text"].encode():
        raise _ProofRefused("stream bytes differ")
    if source["observation"] != hosted:
        raise _ProofRefused("observation differs")


def _is_seed(filename: str) -> bool:
    return re.fullmatch(r"docs/citation-seeds/[^/]+\.json", filename) is not None


def _lab_positions(content: str, filename: str) -> dict[int, str]:
    """Map private address offsets to proof verdicts. Only an empty reason permits a match."""
    if not _is_seed(filename) or "lab-run://" not in content:
        return {}
    positions = {}
    try:
        seed = json.loads(content, object_pairs_hook=_unique_object)
        if seed["schema_version"] != 2:
            return {}
        # Walk the *original* string tokens. Reserialization or a search for the
        # value could also excuse a copy in prose, even on the same line.
        decoder = json.JSONDecoder()
        end = 0
        for path in _string_paths(seed):
            start = content.index('"', end)
            text, end = decoder.raw_decode(content, start)
            if (len(path) != 5 or path[0] != "sources" or path[2] != "observation"
                    or path[3] not in ("stdout", "stderr") or path[4] != "text"):
                continue
            offsets = [m.start() for m in _IPV4_RE.finditer(content, start + 1, end - 1)
                       if is_rfc1918(*map(int, m["ip"].split(".")[:2]))]
            if not offsets:
                continue
            try:
                _verify_lab_stream(seed, path[1], path[3], text)
                reason = ""
            except _ProofRefused as exc:
                reason = str(exc)
            except (OSError, subprocess.SubprocessError, RuntimeError, zipfile.BadZipFile, zlib.error, EOFError):
                reason = "hosted proof unavailable"
            except (KeyError, TypeError, ValueError, AttributeError):
                reason = "invalid hosted proof"
            positions.update(dict.fromkeys(offsets, reason))
    except (KeyError, TypeError, ValueError, RecursionError):
        return {}
    return positions


def check_content(
    content: str,
    filename: str,
    *,
    include_infrastructure: bool = True,
    exact_blob: bool = True,
) -> list[tuple[int, str, str]]:
    """Scan string content line by line for OPSEC leaks.

    Returns list of (line_num, match_str, description).
    """
    findings: list[tuple[int, str, str]] = []
    if not include_infrastructure:
        return check_personal_identifiers(content, filename)

    # Keep the existing lossy scan for malformed files, but never trust a stream
    # after discarding bytes, or a disk fallback for a missing Git blob.
    if _is_seed(filename) and re.search(r"[\udc80-\udcff]", content):
        content = content.encode(errors="surrogateescape").decode(errors="ignore")
        exact_blob = False
    lines = content.splitlines()
    lab_positions = _lab_positions(content, filename) if exact_blob else {}
    line_starts = [0]
    if lab_positions:
        for part in content.splitlines(keepends=True):
            line_starts.append(line_starts[-1] + len(part))

    is_linter_itself = filename.replace("\\", "/").endswith("lint_opsec_leaks.py")

    for idx, line in enumerate(lines, 1):
        # Sol F001 / Fable F003: Precise self-scanning exemption on linter's own pattern definition constants
        if is_linter_itself and ("_FORBIDDEN_PATTERNS" in line or "_BEGIN_PRIV" in line or "_PWLESS_SSH" in line or "is_rfc1918" in line or "_SAFE_IP_ALLOWLIST" in line):
            continue

        # 1. Check for IPv4 addresses
        for match in _IPV4_RE.finditer(line):
            ip_str = match.group("ip")
            if ip_str in _SAFE_IP_ALLOWLIST:
                continue
            parts = ip_str.split(".")
            if all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
                p0, p1, p2, p3 = (int(x) for x in parts)

                if is_rfc1918(p0, p1):
                    reason = "RFC 1918 Private IPv4 address"
                    if lab_positions:
                        refusal = lab_positions.get(line_starts[idx - 1] + match.start(), "outside recorded stream")
                        if not refusal:
                            continue
                        reason += f" ({refusal})"
                    findings.append((idx, ip_str, reason))
                    continue

                # Skip RFC 5737 documentation blocks (192.0.2.x, 198.51.100.x, 203.0.113.x)
                if (p0 == 192 and p1 == 0 and p2 == 2) or \
                   (p0 == 198 and p1 == 51 and p2 == 100) or \
                   (p0 == 203 and p1 == 0 and p2 == 113):
                    continue

                # Document section hierarchy / paragraph citation / semver check
                if is_section_citation(line, filename, p0, p1, p2, p3):
                    continue

                findings.append((idx, ip_str, "Raw IPv4 address"))

        # 2. Check forbidden key / credential patterns
        for pattern, desc in _FORBIDDEN_PATTERNS:
            if pattern.search(line):
                findings.append((idx, line.strip(), desc))

    return (
        findings
        + check_personal_identifiers(content, filename)
        + check_private_tracker_citations(content, filename)
    )


def get_git_content(rel_path: str, rev: str = "") -> str | None:
    """Read exact blob content from git index or revision using 'git show <rev>:<path>'."""
    try:
        git_target = f":{rel_path}" if rev == "" else f"{rev}:{rel_path}"
        res = subprocess.run(
            ["git", "show", git_target],
            capture_output=True,
            cwd=REPO_ROOT,
            check=True,
            timeout=DEFAULT_GIT_TIMEOUT_SECONDS,
        )
        return res.stdout.decode("utf-8", errors="surrogateescape" if _is_seed(rel_path) else "ignore")
    except (subprocess.CalledProcessError, UnicodeDecodeError, subprocess.TimeoutExpired):
        return None


def run_git_nul_separated(cmd: list[str]) -> list[str]:
    """Sol F003: Run git command returning NUL-separated path bytes to handle quoted Unicode paths cleanly."""
    res = subprocess.run(cmd, capture_output=True, cwd=REPO_ROOT, check=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS)
    raw_paths = res.stdout.split(b"\x00")
    decoded: list[str] = []
    for raw in raw_paths:
        if not raw:
            continue
        try:
            decoded.append(raw.decode("utf-8"))
        except UnicodeDecodeError:
            decoded.append(raw.decode("utf-8", errors="ignore"))
    return decoded


def run_git_lines(cmd: list[str]) -> list[str]:
    """Run a git command whose output is one record per line."""
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=REPO_ROOT, check=True, timeout=DEFAULT_GIT_TIMEOUT_SECONDS)
    return [line for line in res.stdout.splitlines() if line]


def get_diff_range_head(diff_range: str) -> str:
    """Return the revision containing files at the right side of a git range."""
    for separator in ("...", ".."):
        if separator in diff_range:
            return diff_range.rsplit(separator, 1)[1]
    return "HEAD"


def get_files_changed_in_commit_range(
    commit_range: str,
    *,
    apply_infrastructure_skips: bool = True,
) -> tuple[list[tuple[str, str]], str]:
    """Select each touched path at the commit that contains its published bytes."""
    commits = run_git_lines(["git", "rev-list", commit_range])
    selected: list[tuple[str, str]] = []
    for commit in commits:
        paths = run_git_nul_separated(
            [
                "git",
                "diff-tree",
                "--root",
                "-r",
                "-m",
                "--no-commit-id",
                "--no-renames",
                "--name-only",
                "--diff-filter=ACMRT",
                "-z",
                commit,
            ]
        )
        # A merge can delete a path relative to one parent while changing it
        # relative to another. Only blobs present in this commit can be read.
        commit_paths = set(run_git_nul_separated(["git", "ls-tree", "-rz", "--name-only", commit]))
        selected.extend(
            (path, commit)
            for path in filter_rel_paths(
                sorted(set(paths) & commit_paths),
                apply_infrastructure_skips=apply_infrastructure_skips,
            )
        )
    return selected, f"git commit range ({commit_range})"


def get_files_to_check(
    diff_range: str | None = None,
    staged_only: bool = False,
    scan_all: bool = False,
    *,
    apply_infrastructure_skips: bool = True,
) -> tuple[list[str], str, str]:
    """Return tuple of (list_of_relative_path_strings, mode_description, rev_target)."""
    if scan_all:
        cmd = ["git", "ls-files", "-z"]
        paths = run_git_nul_separated(cmd)
        return filter_rel_paths(paths, apply_infrastructure_skips=apply_infrastructure_skips), "all tracked files (--all)", "HEAD"

    if staged_only:
        cmd = ["git", "diff", "--cached", "-z", "--name-only", "--diff-filter=ACMRT"]
        paths = run_git_nul_separated(cmd)
        return filter_rel_paths(paths, apply_infrastructure_skips=apply_infrastructure_skips), "staged git index (:path)", ""

    if diff_range:
        rev_target = get_diff_range_head(diff_range)
        cmd = ["git", "diff", "-z", "--name-only", "--diff-filter=ACMRT", diff_range]
        paths = run_git_nul_separated(cmd)
        return filter_rel_paths(paths, apply_infrastructure_skips=apply_infrastructure_skips), f"git diff ({diff_range})", rev_target

    # Sol F004 / Fable F007: Explicit pre-push ref environment check
    pre_push_local = os.environ.get("PRE_PUSH_LOCAL_REF") or os.environ.get("PRE_COMMIT_TO_REF", "")
    pre_push_remote = os.environ.get("PRE_PUSH_REMOTE_REF") or os.environ.get("PRE_COMMIT_FROM_REF", "")
    if pre_push_local and pre_push_remote and pre_push_remote != "0" * 40:
        range_spec = f"{pre_push_remote}..{pre_push_local}"
        cmd = ["git", "diff", "-z", "--name-only", "--diff-filter=ACMRT", range_spec]
        paths = run_git_nul_separated(cmd)
        return filter_rel_paths(paths, apply_infrastructure_skips=apply_infrastructure_skips), f"pre-push range ({range_spec})", pre_push_local

    # Default logic: staged > feature branch diff > HEAD~1..HEAD
    cmd_staged = ["git", "diff", "--cached", "-z", "--name-only", "--diff-filter=ACMRT"]
    staged_paths = run_git_nul_separated(cmd_staged)
    if staged_paths:
        return filter_rel_paths(staged_paths, apply_infrastructure_skips=apply_infrastructure_skips), "staged git index (:path)", ""

    # Feature branch diff mode
    try:
        branch_res = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            cwd=REPO_ROOT,
            check=True,
            timeout=DEFAULT_GIT_TIMEOUT_SECONDS,
        )
        curr_branch = branch_res.stdout.strip()
        if curr_branch and curr_branch != "main":
            cmd = ["git", "diff", "-z", "--name-only", "--diff-filter=ACMRT", "origin/main..HEAD"]
            paths = run_git_nul_separated(cmd)
            if paths:
                return filter_rel_paths(paths, apply_infrastructure_skips=apply_infrastructure_skips), "git diff (origin/main..HEAD)", "HEAD"
    except Exception:
        pass

    # Default commit range check for push/local
    cmd = ["git", "diff", "-z", "--name-only", "--diff-filter=ACMRT", "HEAD~1..HEAD"]
    paths = run_git_nul_separated(cmd)
    return filter_rel_paths(paths, apply_infrastructure_skips=apply_infrastructure_skips), "recent commit (HEAD~1..HEAD)", "HEAD"


def filter_rel_paths(
    paths: list[str], *, apply_infrastructure_skips: bool = True
) -> list[str]:
    """Filter paths by extension and, for infrastructure scans, skip patterns."""
    valid_paths: list[str] = []
    for rel_str in paths:
        path_obj = Path(rel_str)
        if path_obj.suffix.lower() in _SKIP_EXTENSIONS:
            continue
        normalized = rel_str.replace("\\", "/")
        if (
            apply_infrastructure_skips
            and not normalized.startswith("scripts/audit/")
            and any(sub in normalized for sub in _SKIP_PATH_SUBSTRINGS)
        ):
            continue
        valid_paths.append(rel_str)
    return valid_paths


def get_public_personal_identifier_paths(revision: str = "") -> list[str]:
    """Return all tracked learner-facing files that must be free of scrubbed names."""
    command = ["git", "ls-files", "-z"]
    if revision:
        command = ["git", "ls-tree", "-rz", "--name-only", revision]
    paths = run_git_nul_separated(command)
    return [path for path in paths if is_public_personal_identifier_path(path)]


_PUBLICATION_INPUT_ERRORS = (
    KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError, RuntimeError,
)


class PublicationInputError(RuntimeError):
    """Name the failed stage, with a redacted cause for live metadata failures."""

    def __init__(self, stage: str, error: Exception):
        cause = ""
        if stage == "live PR fetch":
            # Keep direct, stdlib-only script execution working too.
            if str(REPO_ROOT) not in sys.path:
                sys.path.insert(0, str(REPO_ROOT))
            from lu_machinery.secret_redactor import REDACTION, URL_PATTERN, redact_text, redact_value

            message = str(error)
            # Also remove held secrets whose shape the pattern redactor cannot know.
            redacted_env = redact_value(dict(os.environ))
            for name, value in os.environ.items():
                if value and redacted_env[name] == REDACTION:
                    message = message.replace(value, REDACTION)
            # A query or an arbitrary header may carry secrets without a token name.
            message = URL_PATTERN.sub("[REDACTED_URL]", message)
            message = re.sub(
                r"(?im)(?:\b(?:authorization|proxy-authorization|cookie|set-cookie|x-[\w-]+)|^(?!gh:)[a-z][\w-]*)\s*:[^\r\n]*",
                "[REDACTED_HEADER]", message,
            )
            message = redact_text(message) or ""
            cause = ": " + " ".join(message.split()) if message else ""
        super().__init__(f"{stage} ({type(error).__name__}{cause})")


@contextmanager
def publication_stage(stage: str):
    try:
        yield
    except PublicationInputError:
        raise
    except _PUBLICATION_INPUT_ERRORS as error:
        raise PublicationInputError(stage, error) from None


def publication_git(*args: str) -> str:
    """Capture Git output so failures never print submitted messages or refs."""
    return subprocess.run(
        ["git", *args], cwd=REPO_ROOT, capture_output=True, check=True,
        timeout=DEFAULT_GIT_TIMEOUT_SECONDS,
    ).stdout.decode("utf-8")


def publication_sha(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError("invalid publication SHA")
    return value


def publication_messages(base: object, head: object, *, new_branch: bool = False) -> str:
    base, head = publication_sha(base), publication_sha(head)
    if head == "0" * 40 or (base == head and not new_branch):
        raise ValueError("empty publication range")
    if publication_git("rev-parse", "--is-shallow-repository").strip() != "false":
        raise ValueError("incomplete publication history")
    with publication_stage("git verify head"):
        publication_git("cat-file", "-e", f"{head}^{{commit}}")
    if base == "0" * 40 and new_branch:
        span = head
    else:
        with publication_stage("git verify base"):
            publication_git("cat-file", "-e", f"{base}^{{commit}}")
            publication_git("merge-base", base, head)
        span = f"{base}..{head}"
    with publication_stage("commit-message read"):
        return publication_git("log", "--format=%B%x00", span)


def current_publication_pr(repository: str, number: int) -> dict:
    # Direct script execution also works in a clean stdlib-only checkout.
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from lu_machinery.common import github_client

    command = ["gh", "api", "-X", "GET", f"repos/{repository}/pulls/{number}"]
    for attempt in range(2):
        result = github_client.run(command, fresh=True, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            break
        refusal = github_client.refusal_of(result)
        if refusal is None:
            detail = (result.stderr or "").strip() or "no error message"
            raise ValueError(f"current publication metadata unavailable (exit {result.returncode}): {detail}")
        reset = refusal.reset_at
        if attempt or type(reset) is not int or reset <= 0:
            raise refusal
        # The client records expiry in whole seconds, rounded down.
        now = time.time()
        if reset + 1 > now + MAX_PUBLICATION_RETRY_WAIT_SECONDS:
            raise refusal
        print("OPSEC publication: retrying live PR fetch after GitHub rate limit", flush=True)
        time.sleep(max(0.0, reset + 1 - now))
    pr = json.loads(result.stdout)
    if not isinstance(pr, dict) or type(pr.get("number")) is not int or pr["number"] != number:
        raise ValueError("invalid current publication metadata")
    print("OPSEC publication: fetched current PR metadata")
    return pr


def publication_pr_texts(pr: dict, *, live: bool = False) -> list[tuple[str, str]]:
    title, body, branch = pr["title"], pr["body"], pr["head"]["ref"]
    if not isinstance(title, str) or not title or not isinstance(branch, str) or not branch:
        raise ValueError("missing publication field")
    if body is not None and not isinstance(body, str):
        raise ValueError("invalid publication body")
    base, head = publication_sha(pr["base"]["sha"]), publication_sha(pr["head"]["sha"])
    if live:
        for role, sha in (("base", base), ("head", head)):
            with publication_stage(f"git verify {role}"):
                try:
                    publication_git("cat-file", "-e", f"{sha}^{{commit}}")
                except subprocess.CalledProcessError:
                    with publication_stage(f"git fetch {role}"):
                        publication_git("fetch", "--no-tags", "--quiet", "origin", sha)
    return [("title", title), ("body", body or ""), ("branch", branch),
            ("commit", publication_messages(base, head))]


def publication_texts(payload: dict, event: str) -> list[tuple[str, str]]:
    """Read all required event and live fields without replacing event evidence."""
    if event == "push":
        ref = payload["ref"]
        if not isinstance(ref, str) or not ref.startswith(("refs/heads/", "refs/tags/")):
            raise ValueError("invalid push ref")
        publication_git("check-ref-format", ref)
        before, after = publication_sha(payload["before"]), publication_sha(payload["after"])
        if after == "0" * 40 and payload.get("deleted") is True:
            with publication_stage("git verify base"):
                publication_git("cat-file", "-e", f"{before}^{{commit}}")
            return [("branch", ref)]
        new_branch = before == "0" * 40
        # A force push withdraws `before`, so no fetched ref carries it; the branch
        # is then scanned from the same base a new branch uses.
        rebase = new_branch
        if not new_branch:
            try:
                publication_git("cat-file", "-e", f"{before}^{{commit}}")
            except subprocess.CalledProcessError:
                rebase = True
        if rebase:
            default = payload["repository"]["default_branch"]
            if not isinstance(default, str) or not default:
                raise ValueError("invalid default branch")
            publication_git("check-ref-format", f"refs/heads/{default}")
            if ref != f"refs/heads/{default}":
                with publication_stage("git verify base"):
                    bases = publication_git("merge-base", "--all", f"refs/remotes/origin/{default}", after).split()
                    if len(bases) != 1:
                        raise ValueError("new branch range unavailable")
                    before = publication_sha(bases[0])
            elif not new_branch:
                raise ValueError("default branch base unavailable")
        return [("branch", ref), ("commit", publication_messages(before, after, new_branch=rebase))]
    if event not in {"pull_request", "merge_group"}:
        raise ValueError("unsupported publication event")
    repository = payload["repository"]["full_name"]
    if not isinstance(repository, str) or not re.fullmatch(r"[\w.-]+/[\w.-]+", repository, re.ASCII):
        raise ValueError("invalid publication repository")
    if event == "pull_request":
        if payload["action"] not in {"opened", "synchronize", "reopened", "edited"}:
            raise ValueError("unsupported publication action")
        pr = payload["pull_request"]
        number = pr["number"]
        if type(number) is not int or number < 1:
            raise ValueError("invalid publication PR")
        texts = publication_pr_texts(pr)
        with publication_stage("live PR fetch"):
            live_pr = current_publication_pr(repository, number)
            live_texts = publication_pr_texts(live_pr, live=True)
        return texts + live_texts
    if payload["action"] != "checks_requested":
        raise ValueError("unsupported queue action")
    group = payload["merge_group"]
    base, head = publication_sha(group["base_sha"]), publication_sha(group["head_sha"])
    texts = [("commit", publication_messages(base, head))]
    with publication_stage("queue-chain read"):
        publication_git("merge-base", "--is-ancestor", base, head)
        chain = publication_git("rev-list", "--first-parent", f"{base}..{head}").split()
        if not chain:
            raise ValueError("empty queue chain")
    # Same squash-chain convention as check_agent_attribution, without its
    # Markdown dependency. Every queue member, not just the ref's PR, is read.
    for sha in chain:
        with publication_stage("queue-chain read"):
            if len(publication_git("rev-list", "--parents", "-n", "1", sha).split()) != 2:
                raise ValueError("unsupported queue commit")
            subject = publication_git("log", "-1", "--format=%s", sha).strip()
            match = re.search(r"\(#([1-9][0-9]*)\)$", subject)
            if not match:
                raise ValueError("queue PR unavailable")
        with publication_stage("live PR fetch"):
            texts.extend(publication_pr_texts(current_publication_pr(repository, int(match[1])), live=True))
    ref = group["head_ref"]
    if not isinstance(ref, str) or not ref.startswith("refs/heads/gh-readonly-queue/"):
        raise ValueError("invalid queue ref")
    publication_git("check-ref-format", ref)
    texts.append(("branch", ref))
    return texts


def scan_publication_event(event_file: str) -> int:
    try:
        payload = json.loads(Path(event_file).read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("invalid event")
        texts = publication_texts(payload, os.environ.get("GITHUB_EVENT_NAME", ""))
        failed = False
        for field, text in texts:
            for line, _matched, rule in check_content(text, "docs/runbooks/publication.txt"):
                print(f"OPSEC publication: {field} line={line} rule={rule}")
                failed = True
        return int(failed)
    except _PUBLICATION_INPUT_ERRORS as error:
        failure = error if isinstance(error, PublicationInputError) else PublicationInputError("event parse", error)
        print(f"OPSEC publication: required input unavailable or invalid: {failure}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    _hosted_artifact.cache_clear()
    parser = argparse.ArgumentParser(
        description="Lint committed or staged files for OPSEC leaks.\nUse commit ranges to check historical content before publication.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n  lint_opsec_leaks.py --staged\n  lint_opsec_leaks.py --commit-range origin/main..HEAD\n"
        "Outputs: redacted findings on stdout; no files written.\n"
        "Exit codes: 0 clean; 1 leaks or unreadable Git data; 2 invalid arguments.\n"
        "Event scanning: --event-file event.json reads GITHUB_EVENT_NAME and current PR metadata; requires gh.\n"
        "Related: docs/runbooks/pre-push-gate.md; #10579; #10524.",
    )
    parser.add_argument("diff_range", nargs="?", help="Git diff range (e.g. origin/main...HEAD)")
    parser.add_argument("--staged", action="store_true", help="Inspect staged git index blobs")
    parser.add_argument("--all", action="store_true", help="Explicitly scan all tracked files in repo")
    parser.add_argument("--event-file", help="Scan publication fields from a GitHub event JSON file; default: file scanning")
    parser.add_argument(
        "--commit-range",
        help="Scan each commit's touched blobs, e.g. origin/main..HEAD; default: push refs when available",
    )
    parser.add_argument(
        "--public-identifiers",
        action="store_true",
        help="Scan learner-facing files for scrubbed personal identifiers only",
    )
    parser.add_argument(
        "--revision",
        help="Read --public-identifiers files from this git revision instead of HEAD",
    )
    args = parser.parse_args(argv)
    if args.event_file is not None:
        if any((args.diff_range, args.commit_range, args.staged, args.all, args.public_identifiers, args.revision)):
            parser.error("--event-file cannot be combined with file-scanning options")
        return scan_publication_event(args.event_file)

    if args.public_identifiers and (args.staged or args.all):
        parser.error("--public-identifiers cannot be combined with --staged or --all")
    if args.commit_range and (args.diff_range or args.staged or args.all):
        parser.error("--commit-range cannot be combined with a diff range, --staged, or --all")
    if args.revision and not args.public_identifiers:
        parser.error("--revision requires --public-identifiers")
    if args.revision and (args.diff_range or args.commit_range):
        parser.error("--revision cannot be combined with a diff range or --commit-range")

    commit_range = args.commit_range
    if not any((commit_range, args.diff_range, args.public_identifiers, args.staged, args.all)):
        local = os.environ.get("PRE_PUSH_LOCAL_REF") or os.environ.get("PRE_COMMIT_TO_REF", "")
        remote = os.environ.get("PRE_PUSH_REMOTE_REF") or os.environ.get("PRE_COMMIT_FROM_REF", "")
        if local and remote and remote != "0" * 40:
            commit_range = f"{remote}..{local}"

    try:
        if commit_range:
            selected, mode_str = get_files_changed_in_commit_range(
                commit_range, apply_infrastructure_skips=not args.public_identifiers
            )
            if args.public_identifiers:
                selected = [(path, rev) for path, rev in selected if is_public_personal_identifier_path(path)]
        elif args.public_identifiers:
            if args.diff_range:
                changed_paths, diff_mode, rev_target = get_files_to_check(
                    args.diff_range, apply_infrastructure_skips=False
                )
                rel_paths = [
                    path for path in changed_paths if is_public_personal_identifier_path(path)
                ]
                mode_str = f"changed learner-facing files (--public-identifiers; {diff_mode})"
            else:
                rel_paths = get_public_personal_identifier_paths(args.revision or "HEAD")
                mode_str = "all tracked learner-facing files (--public-identifiers)"
                rev_target = args.revision or "HEAD"
        else:
            rel_paths, mode_str, rev_target = get_files_to_check(args.diff_range, staged_only=args.staged, scan_all=args.all)
        if not commit_range:
            selected = [(path, rev_target) for path in rel_paths]
    except Exception as exc:
        print(f"💥 Fail-closed git error: {exc}", file=sys.stderr)
        return 1

    total_findings = 0

    print(f"🔒 Checking {len(selected)} file versions for OPSEC leaks (mode: {mode_str})...")

    for rel_path, rev_target in selected:
        content = get_git_content(rel_path, rev=rev_target)
        exact_blob = content is not None

        if content is None:
            if commit_range:
                print(f"💥 Fail-closed unreadable selected blob: {rev_target}:{rel_path}", file=sys.stderr)
                total_findings += 1
                continue
            disk_path = REPO_ROOT / rel_path
            if not disk_path.is_file():
                print(f"💥 Fail-closed unreadable selected file: {rel_path}", file=sys.stderr)
                total_findings += 1
                continue
            try:
                content = disk_path.read_text(encoding="utf-8", errors="ignore")
            except OSError as exc:
                print(f"💥 Fail-closed unreadable selected file: {rel_path}: {exc}", file=sys.stderr)
                total_findings += 1
                continue

        findings = check_content(
            content,
            rel_path,
            include_infrastructure=not args.public_identifiers,
            exact_blob=exact_blob,
        )

        if findings:
            total_findings += len(findings)
            print(f"\n❌ OPSEC LEAK DETECTED in [{rel_path}] at {rev_target or 'index'}:")
            for line_num, _match_str, desc in findings:
                print(f"   Line {line_num}: [{desc}] (value redacted)")

    if total_findings > 0:
        print(f"\n💥 Total OPSEC leaks found: {total_findings}")
        print("Please remove OPSEC-sensitive infrastructure details and scrubbed identifiers before submitting!")
        return 1

    print("✅ OPSEC check passed. Zero leaks detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
