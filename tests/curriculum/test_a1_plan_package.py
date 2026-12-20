"""Integrity of the approved A1 specifications, independently of lesson builds."""

import hashlib
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.reads_content

PACKAGE = Path(__file__).resolve().parents[2] / "plans/a1-plan-v5"


def test_package_has_no_missing_extra_or_modified_specs():
    """Catch silent edits, unlisted plan inputs and stale manifest rows."""
    files = sorted(path for path in PACKAGE.rglob("*") if path.is_file())
    manifest = PACKAGE / "SHA256SUMS"
    assert len(files) == 72
    files.remove(PACKAGE / "PROVENANCE.md")
    assert manifest.read_bytes() == b"".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  ./{path.relative_to(PACKAGE).as_posix()}\n".encode()
        for path in files
        if path != manifest
    )


def test_original_manifest_rejects_any_change_beyond_the_66_single_spaces():
    """Catch edits even when an updated checksum list agrees with changed prose."""
    approved = "341fdc1f094b36fc5ed71c7cb71b5262ed1ec86eac41dbcff99451bcb5940d16"
    manifest = PACKAGE / "SHA256SUMS"
    note = (PACKAGE / "PROVENANCE.md").read_text(encoding="utf-8")
    assert approved in note and hashlib.sha256(manifest.read_bytes()).hexdigest() in note
    original = hashlib.sha256()
    for row in manifest.read_text(encoding="utf-8").splitlines():
        _, name = row.split("  ./")
        data = (PACKAGE / name).read_bytes()
        if name.startswith("lessons/"):
            data, headings = re.subn(
                rb"^(## (?:Reading strip|Conversation and short reading))\n", rb"\1 \n", data, flags=re.MULTILINE
            )
            assert headings == 1
            if name in {"lessons/lesson-46.md", "lessons/lesson-56.md"}:
                data, recalls = re.subn(rb"^(1\. \*\*Recall\.\*\* .*)\n", rb"\1 \n", data, flags=re.MULTILINE)
                assert recalls == 1
        original.update(f"{hashlib.sha256(data).hexdigest()}  ./{name}\n".encode())
    assert original.hexdigest() == approved


def test_sequence_has_one_matching_spec_per_lesson():
    """Catch duplicate, reordered or misdirected writer links even after regenerating the manifest."""
    plan = (PACKAGE / "a1-plan-v5.md").read_text(encoding="utf-8")
    sequence = re.findall(r"^- \[L(\d+)\]\(([^)]+)\) · (.+)$", plan, re.MULTILINE)
    assert len(sequence) == 64
    for number, (label, target, title) in enumerate(sequence, 1):
        assert label == f"{number:02}"
        assert target == f"lessons/lesson-{label}.md"
        heading = (PACKAGE / target).read_text(encoding="utf-8").splitlines()[0]
        assert heading == f"# L{label} · {title.removesuffix('★').rstrip()}"


def test_legacy_generation_and_review_cannot_select_published_module_records():
    """Catch the naturalness protocol or legacy generator sending writers back to edition one."""
    from scripts.audit.review_plan import _retired_plan_refusal
    from scripts.generate_mdx.generate_plan_markdown import generate_plan_markdown

    root = PACKAGE.parents[1]
    protocol = (root / "agents_extensions/shared/protocols/a1-naturalness-scan.md").read_text()
    assert "plans/a1-plan-v5/a1-plan-v5.md" in protocol
    assert "curriculum/l2-uk-en/plans/a1" not in protocol
    assert "plans/a1-plan-v5/a1-plan-v5.md" in _retired_plan_refusal("a1", None)
    with pytest.raises(FileNotFoundError, match="retired"):
        generate_plan_markdown("a1", root)
