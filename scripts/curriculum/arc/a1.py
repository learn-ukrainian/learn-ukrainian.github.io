"""Read the approved A1 sequence directly. No generated second copy lives in the curriculum."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

PLAN = "plans/a1-plan-v5/a1-plan-v5.md"
PACKAGE_MANIFEST = "e8081d76ec4b50b21fa3f448cd3a64e5747ce02a336b3121751b8fbf0010efbb"
LESSON = re.compile(r"^- \[L(\d{2})\]\((lessons/lesson-\d{2}\.md)\) · (.+)$")
BANKS = {
    "**Use in taught contexts, including returns** — ": "use_alone",
    "**Recognise with support** — ": "recognise",
}


def _package(directory: Path) -> tuple[dict[str, str], list[dict[str, str]]]:
    manifest = (directory / "SHA256SUMS").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != PACKAGE_MANIFEST:
        raise ValueError("A1 SHA256SUMS differs from the approved package")
    documents = {}
    sources = []
    for row in manifest.decode().splitlines():
        digest, name = row.split("  ./")
        raw = (directory / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"{name} differs from the approved A1 package")
        documents[name] = raw.decode()
        sources.append({"path": f"{Path(PLAN).parent}/{name}", "sha256": digest})
    return documents, sources


def _lesson(text: str, source: str) -> dict:
    text = re.sub(r"<!--.*?-->", lambda match: "\n" * match.group().count("\n"), text, flags=re.DOTALL)
    words = []
    refs = []
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("[Physical lines]"):
            ranges = line.split(") ", 1)[1].split(".", 1)[0]
            for span in ranges.split(", "):
                ends = span.split("–")
                refs.append([int(ends[0]), int(ends[-1])])
        for prefix, tier in BANKS.items():
            if line.startswith(prefix):
                for form in line.removeprefix(prefix).split(" · "):
                    if form != "—":
                        words.append({"form": form, "tier": tier, "source": source, "line": number})
    return {"standard_line_refs": refs, "history": {"words": words}}


def active_arc(directory: Path) -> dict:
    """Project the flat lesson order, explicit teaching banks and Standard references."""
    documents, sources = _package(directory)
    progression = [
        line.split("|") for line in documents["learner-progression.md"].splitlines()
        if line.startswith("| [L")
    ]
    positions: list[dict] = []
    phase = 0
    for number, line in enumerate(documents[Path(PLAN).name].splitlines(), 1):
        if line.startswith("### "):
            phase += 1
        match = LESSON.fullmatch(line)
        if not match:
            continue
        label, name, job = match.groups()
        position = len(positions) + 1
        if label != f"{position:02}" or name != f"lessons/lesson-{label}.md":
            raise ValueError(f"out-of-order A1 specification at line {number}")
        row = progression[position - 1]
        inventory = row[4].strip()
        entry_core = int(row[2].split("→")[0])
        record = {
            "position": position, "slug": Path(name).stem, "est_lessons": 1,
            "entry_core": entry_core,
            "job": job.removesuffix("★").rstrip(), "phase": f"A1.{phase}", "plan_line": number,
            "inventory_text": None if inventory == "—" else inventory,
            "skills_text": "—", "skills": [],
            **_lesson(documents[name], f"{Path(PLAN).parent}/{name}"),
        }
        if inventory != "—":
            record["letters"] = [letter.upper() if letter != "ь" else letter for letter in inventory.split(" · ")]
        positions.append(record)
    if len(positions) != 64 or len(progression) != len(positions):
        raise ValueError("A1 sequence and learner progression must cover all 64 lessons")
    return {
        "arc_schema": 1, "level": "a1",
        "source": {**sources[0], "section_details": sources[1:]},
        "est_lessons_total": len(positions), "positions": positions,
    }
