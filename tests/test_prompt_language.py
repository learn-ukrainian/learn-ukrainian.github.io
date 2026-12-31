"""Every written page has one line in plans/prompt-language.tsv that names its prompt language.

Defect class: a new page lands without its line, or a line is doubled, has a wrong value,
or names a page that does not exist. Later we could not tell the texts apart.
"""

from __future__ import annotations

import csv
import subprocess
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
LIST_PATH = REPO_ROOT / "plans" / "prompt-language.tsv"
# kind -> (folder of the pages, file that makes a folder a page)
PAGES = {
    "a1": ("site/src/data/a1/lessons", "lesson.ts"),
    "history": ("site/src/data/history/lessons", "lesson.json"),
    "life": ("site/src/data/bio/entries", "entry.json"),
}


def pages_in_checkout() -> set[tuple[str, str]]:
    """Read the names from the Git index: it also lists the files that a sparse checkout leaves out."""
    found = set()
    for kind, (folder, page_file) in PAGES.items():
        listed = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", f":(glob){folder}/*/{page_file}"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        ).stdout.splitlines()
        assert listed, f"no {kind} page found under {folder}"
        found.update((kind, Path(path).parent.name) for path in listed)
    return found


def problems(text: str, pages: set[tuple[str, str]]) -> list[str]:
    lines = [line for line in text.splitlines() if not line.startswith("#")]
    rows = list(csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE))
    keys = [(row["kind"], row["slug"]) for row in rows]
    found = [f"missing line: {kind} {slug}" for kind, slug in sorted(pages - set(keys))]
    found += [
        f"line is there {count} times: {kind} {slug}" for (kind, slug), count in Counter(keys).items() if count > 1
    ]
    for key, row in zip(keys, rows, strict=True):
        name = " ".join(key)
        if row["prompt_language"] not in {"en", "uk"}:
            found.append(f"prompt_language must be en or uk: {name} has {row['prompt_language']!r}")
        if key not in pages and "draft" not in (row["note"] or ""):
            found.append(f"no page for this line, and its note does not say draft: {name}")
    return found


def test_every_page_has_one_valid_line() -> None:
    found = problems(LIST_PATH.read_text(encoding="utf-8"), pages_in_checkout())
    assert not found, "plans/prompt-language.tsv:\n" + "\n".join(found)


def test_check_names_each_kind_of_fault() -> None:
    header = "# comment\nkind\tslug\tprompt_language\twritten\tnote\n"
    good = "a1\tone\ten\t2026-12-30\t\na1\ttwo\tuk\t\tdraft, pull request #1\n"
    pages = {("a1", "one")}

    assert problems(header + good, pages) == []
    assert problems(header + good, pages | {("life", "new")}) == ["missing line: life new"]
    assert problems(header + good + "a1\tone\ten\t\t\n", pages) == ["line is there 2 times: a1 one"]
    assert problems(header + good.replace("\ten\t", "\tde\t"), pages) == [
        "prompt_language must be en or uk: a1 one has 'de'"
    ]
    assert problems(header + good + "a1\tgone\ten\t\t\n", pages) == [
        "no page for this line, and its note does not say draft: a1 gone"
    ]
