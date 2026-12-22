#!/usr/bin/env python3
"""Find mechanical mistakes in changed lesson, biography and history text before review.

Joins two existing checks (internal identifiers, seminar language lint) with the
character and punctuation mistakes that reviews found by hand (#14258). It reads only
new and changed lines. An error is certain; a warning is a suspicion and never blocks.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.audit import check_no_internal_ids as internal
from scripts.validate import lint_seminar_quality as seminar

# Of a history draft only draft.md is learner text; the files beside it are working papers with source identifiers.
SURFACES = re.compile(
    r"site/src/content/(?:docs|readings)/.+\.mdx"
    r"|site/src/data/bio/entries/[^/]+/entry\.json"
    r"|plans/history-drafts/.+/draft\.md"
    r"|curriculum/l2-uk-en/(?:lesson-plans|plans)/.+\.yaml"
    r"|curriculum/l2-uk-en/(?!_archive/)[^/]+/[^/]+/(?:module\.md|(?:activities|vocabulary|resources)\.yaml)"
)
SURFACE_DIRS = ("site/src/content", "site/src/data/bio/entries", "plans/history-drafts", "curriculum/l2-uk-en")

LATIN = "aceiopxyABCEHIKMOPTXY"
CYRILLIC = "асеіорхуАВСЕНІКМОРТХУ"
TO_CYRILLIC = str.maketrans(LATIN, CYRILLIC)
TO_LATIN = str.maketrans(CYRILLIC, LATIN)

ACUTE = "\u0301"
LOWER, UPPER = "а-щьюяґєії", "А-ЩЬЮЯҐЄІЇ"
UK = LOWER + UPPER
SPLIT_LETTER = re.compile("[иИ]\u0306|[іІ]\u0308")
INVISIBLE = re.compile("[\u00ad\u200b\u200c\u2060\ufeff\ufffd\ue000-\uf8ff]")
TWO_STRESSES = re.compile(f"[{UK}]+{ACUTE}[{UK}]+{ACUTE}[{UK}]*")
CUT_WORD = re.compile(rf"[{UK}][{LOWER}]+- (?!(?:та|чи|або|але|до|ні)\b)[{LOWER}]{{2,}}")
# Author's words and a colon, a quotation closed by ! ? or …, then the next sentence or the end of the value.
# Without the colon it is mostly a labelled block quotation, which needs no full stop.
NO_FULL_STOP = re.compile(rf"\w:\s*«[^«»]*[!?…]»(?=\s+[{UPPER}]|\s*(?:\",?)?\s*$)")
# Plans are working papers: source identifiers and tool names belong there.
PLAN = re.compile(r"(?:^|/)curriculum/l2-uk-en/(?:lesson-plans|plans)/")
TOOL_NAME = re.compile(r"\b(?:VESUM|ВЕСУМ|ULIF|УЛІФ|PULS)\b")

HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")
ESCAPE = re.compile(r"\\(?:u([0-9a-fA-F]{4})|(.))")


@dataclass(frozen=True)
class Finding:
    line: int
    level: str
    problem: str
    repair: str


def _plain(line: str, *, is_json: bool) -> str:
    """The text a reader sees: escapes decoded, tags, inline code and addresses blanked."""
    if is_json:
        line = ESCAPE.sub(lambda m: chr(int(m[1], 16)) if m[1] else " " if m[2] in "nrt" else m[2], line)
    else:
        line = re.sub(r"\\[nrt]", " ", line)
    return seminar._sanitize_text_line(re.sub(r"<[^>]+>", " ", line))


def _mixed_words(text: str) -> Iterator[tuple[str, str, str]]:
    for token, _severity, _note in seminar._scan_latin_in_cyrillic(text.replace(ACUTE, "")):
        for part in token.split("-"):
            if not seminar._ADJ_MIX.search(part):
                continue
            latin = {c for c in part if seminar._HAS_LAT.match(c)}
            cyrillic = {c for c in part if seminar._HAS_CYR.match(c)}
            if latin <= set(LATIN) and cyrillic <= set(CYRILLIC):
                yield "error", f"Latin and Cyrillic letters inside «{part}»", "retype the word in one alphabet"
            elif latin <= set(LATIN):
                yield "error", f"Latin letters inside «{part}»", f"retype it in Cyrillic: {part.translate(TO_CYRILLIC)}"
            elif cyrillic <= set(CYRILLIC):
                # Two letters do not prove the alphabet: «ZІ» is a numeral quoted from an edition. «VІ» is certain.
                latin_form = part.translate(TO_LATIN)
                level = "error" if len(part) > 2 or seminar._ROMAN_RE.fullmatch(latin_form) else "warning"
                yield level, f"Cyrillic letters inside «{part}»", f"retype it in Latin: {latin_form}"
            else:
                yield "warning", f"«{part}» mixes Latin and Cyrillic", "retype it, or keep it if the name is written so"


def _line_findings(text: str) -> Iterator[tuple[str, str, str]]:
    for m in SPLIT_LETTER.finditer(text):
        whole = unicodedata.normalize("NFC", m[0])
        yield "error", f"«{whole}» is stored as two characters", f"type the single letter {whole}"
    for m in INVISIBLE.finditer(text):
        around = text[max(0, m.start() - 12) : m.end() + 12].replace(m[0], "·").strip()
        yield "error", f"invisible or broken character U+{ord(m[0]):04X} at «{around}»", "delete it and check the word"
    yield from _mixed_words(text)
    if "\u00a0" in text:
        yield "warning", f"{text.count(chr(0xA0))} non-breaking space(s)", "use ordinary spaces"
    for m in TWO_STRESSES.finditer(text):
        yield "warning", f"two stress marks in «{m[0]}»", "if both readings are right, write them as two words"
    for m in CUT_WORD.finditer(text):
        yield "warning", f"«{m[0]}» looks cut by a line-end hyphen", f"join it: {m[0].replace('- ', '')}"
    for m in NO_FULL_STOP.finditer(text):
        yield "warning", f"no full stop after «…{m[0][-20:]}", "add it if the sentence ends here (Правопис § 164)"
    for rule in seminar.RUSSIANISMS:
        if rule.requires_context and not any(c in text for c in rule.requires_context):
            continue
        if hit := rule.pattern.search(text):
            yield "warning", f"possible Russianism «{hit[1]}»", rule.suggestion


def scan_text(text: str, path: Path, lines: set[int] | None = None) -> list[Finding]:
    """Findings on the given 1-based lines of ``text``; every line when ``lines`` is None."""
    is_plan = PLAN.search(path.as_posix())
    found = [
        Finding(f.line_no, "error", f"{f.kind}: {f.value}", "remove it or say it in words for the reader")
        for f in ([] if is_plan else internal.scan_text(text, path))
    ]
    for number, line in enumerate(text.splitlines(), start=1):
        if lines is not None and number not in lines:
            continue
        plain = _plain(line, is_json=path.suffix == ".json")
        found += [Finding(number, *f) for f in _line_findings(plain)]
        if not is_plan and (m := TOOL_NAME.search(plain)):
            found.append(
                Finding(number, "warning", f"tool name {m[0]}", "name the dictionary in words, or drop the note")
            )
    return sorted((f for f in found if lines is None or f.line in lines), key=lambda f: (f.line, f.level, f.problem))


def changed_lines(base: str) -> dict[str, set[int] | None]:
    """New and changed lines since the merge base, uncommitted work included; None for a whole new file."""
    merge_base = internal._git_output(["merge-base", base, "HEAD"]).strip()
    # diff-index ignores personal diff settings (prefixes, extra context) that would hide files or add old lines.
    diff = internal._git_output(
        ["-c", "core.quotepath=off", "diff-index", "-p", "-U0", merge_base, "--", *SURFACE_DIRS]
    )
    untracked = internal._git_output(["ls-files", "-z", "--others", "--exclude-standard"]).split("\0")
    changed: dict[str, set[int] | None] = {name: None for name in untracked if SURFACES.fullmatch(name)}
    path, in_header = "", False
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            path, in_header = "", True
        elif in_header and line.startswith("+++ "):
            path = line.removeprefix("+++ b/")
        elif hunk := HUNK.match(line):
            in_header = False
            if SURFACES.fullmatch(path):
                start, count = int(hunk[1]), int(hunk[2] or 1)
                changed[path] = (changed.get(path) or set()) | set(range(start, start + count))
    return changed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Find mechanical mistakes in lesson, biography and history text.\n"
        "Run it before you ask for a review. It does not judge facts, meaning or teaching.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python scripts/audit/check_lesson_text.py\n"
        "  .venv/bin/python scripts/audit/check_lesson_text.py --files plans/history-drafts/sofia-walls/draft.md\n"
        "Outputs: one line per finding on stdout (file:line: level: problem -> repair); no files are written.\n"
        "Exit codes: 0 no errors (warnings may be listed), 1 at least one error, 2 wrong use or git failure.\n"
        "Related: #14258, docs/research/2026-12-content-review-findings.md",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--changed-vs-base",
        metavar="REF",
        default="origin/main",
        help="Read only lines that are new or changed since the merge base with REF (default: origin/main)",
    )
    group.add_argument(
        "--files", nargs="+", type=Path, help="Read these files completely, e.g. a draft that is not in git yet"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.files:
            targets: dict[str, set[int] | None] = {str(p): None for p in args.files}
        else:
            targets = changed_lines(args.changed_vs_base)
        errors = warnings = 0
        for name, lines in sorted(targets.items()):
            path = PROJECT_ROOT / name
            for f in scan_text(path.read_text(encoding="utf-8"), path, lines):
                errors += f.level == "error"
                warnings += f.level == "warning"
                print(f"{name}:{f.line}: {f.level}: {f.problem} -> {f.repair}")
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"check_lesson_text: {exc}", file=sys.stderr)
        return 2
    print(f"{errors} error(s), {warnings} warning(s) in {len(targets)} file(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
