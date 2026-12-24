"""Scan the commit messages and branch names a cloud session is about to publish.

On our own hosts lu_machinery.opsec scans them with private rules, which must not leave those hosts. This scan
applies the public rules: the release's credential patterns and those of scripts/audit/lint_opsec_leaks.py. The
private rules run when one of our hosts takes the branch over (docs/runbooks/cloud-agents.md).

A finding names the place and the rule, never the text. Exit codes: 0 clean, 1 finding or unreadable input.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lu_machinery.opsec.prepublish import CREDENTIAL_TOKEN_PATTERN, normalize_for_scan

from scripts.audit.lint_opsec_leaks import check_content

# The name under which lint_opsec_leaks.py scans published text: every one of its public rules applies.
PUBLICATION = "docs/runbooks/publication.txt"


def findings(text: str) -> list[tuple[int, str]]:
    """``(line, rule)`` of every finding in ``text``."""
    text = normalize_for_scan(text)
    found = [
        (text.count("\n", 0, match.start()) + 1, "Credential token")
        for match in CREDENTIAL_TOKEN_PATTERN.finditer(text)
    ]
    return found + [(line, rule) for line, _matched, rule in check_content(text, PUBLICATION)]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, check=True, text=True, timeout=60).stdout


def public_main(destination: str) -> str:
    """The commit the destination names as its main now, with its history fetched.

    The answer itself carries the ID. FETCH_HEAD and the tracking refs are shared: another fetch can change them.
    """
    main = "refs/heads/main"
    # Git also lists refs that merely end in this name.
    tips = [line.split()[0] for line in git("ls-remote", destination, main).splitlines() if line.split()[1] == main]
    if not tips:
        sys.exit("cloud message scan: refused. The destination has no main to compare with.")
    git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", destination, main)
    return tips[0]


def outgoing(updates: str, destination: str) -> list[tuple[str, str]]:
    """``(place, text)`` of every ref name and of every commit message that is not in the destination's main.

    Only main as the destination has it now excludes a commit. The tracking refs of the clone do not: they keep
    commits that the remote has dropped since. A failed fetch refuses the push.
    """
    texts = []
    public = ""
    for update in updates.splitlines():
        if not update:
            continue
        _local_ref, local_sha, remote_ref, _remote_sha = update.split()
        if not local_sha.strip("0"):
            continue  # A deletion publishes no text.
        if not remote_ref.startswith("refs/heads/"):
            sys.exit("cloud message scan: refused. A cloud session pushes branches only; a tag has text of its own.")
        texts.append(("branch name", remote_ref))
        if not public:
            public = public_main(destination)
        for sha in git("rev-list", local_sha, f"^{public}").split():
            texts.append((f"commit {sha[:12]}", git("log", "-1", "--format=%an <%ae>%n%B", sha)))
    return texts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", type=Path, help="the message file Git gives the commit-msg hook")
    source.add_argument("--push", metavar="URL", help="scan the ref updates on standard input, pushed to URL")
    args = parser.parse_args()
    texts = (
        outgoing(sys.stdin.read(), args.push)
        if args.push
        else [("commit message", args.file.read_text(encoding="utf-8"))]
    )
    failed = False
    for place, text in texts:
        for line, rule in findings(text):
            print(f"cloud message scan: {place} line {line}: {rule} (text withheld)", file=sys.stderr)
            failed = True
    if failed:
        print("cloud message scan: refused. Reword the message or name.", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
