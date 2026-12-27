"""Teacher readings must bind to what the reader saw, and settled points must read as settled."""

import json
from pathlib import Path

import pytest

from scripts.review import teacher_read as tr


def test_a2_check_accepts_explicit_plan_until_yaml_changes(tmp_path: Path) -> None:
    page = "a2/aspect-concept"
    plan = tmp_path / "curriculum/l2-uk-en/plans/a2/aspect-concept.yaml"
    plan.parent.mkdir(parents=True)
    plan.write_text("# Keep comments and spacing\nmodule: 8\n\n", encoding="utf-8")
    pin = tmp_path / "docs/workflow/tutor.sha256"
    pin.parent.mkdir(parents=True)
    pin.write_text("a" * 64, encoding="ascii")

    packet = tr.build_plan_packet(page, root=tmp_path, extra_plan=plan)
    assert packet == plan.read_text(encoding="utf-8")
    answer = {
        "fingerprint": "b" * 64,
        "tutor_sha256": "a" * 64,
        "plan_sha256": tr.sha256_bytes(packet.encode()),
        "must": [],
    }
    record = {**answer, "response": json.dumps(answer), "must_count": 0}
    assert tr._check_answers(page, record, tmp_path, None) == []

    plan.write_text("module: 9\n", encoding="utf-8")
    assert any("plan_sha256" in fault for fault in tr._check_answers(page, record, tmp_path, None))


SETTLED = "MUST 1 (repaired): the caption now sits below the text."


def _open_musts(body: str) -> list[str]:
    return tr.check_open_conditions(issue_data={"body": "", "comments": [{"body": body}]})


@pytest.mark.parametrize("line", [
    SETTLED,
    "MUST 2 (declined): the prefix is not on the page.",
    "MUST 3 and 4 (repaired): 3 prints are named by subject.",
    "MUST 5, 6, and 7 (repaired): Exercise 7 hides the vowel.",
    "MUST 1 (repaired) and 2 (declined): see the notes.",
])
def test_settled_must_in_an_approval_is_not_open(line: str) -> None:
    """Defect class: an approval that lists the settled points blocks the page it approves."""
    assert _open_musts(f"VERDICT: APPROVED\n\nAll replies are present.\n{line}\n") == []


@pytest.mark.parametrize("body", [
    pytest.param(f"VERDICT: CHANGES_REQUESTED\n\n{SETTLED}", id="changes-requested"),
    pytest.param(f"VERDICT: APPROVED\nVERDICT: CHANGES_REQUESTED\n\n{SETTLED}", id="two-verdicts"),
    pytest.param(f"VERDICT: APPROVED after one repair\n\n{SETTLED}", id="condition"),
    pytest.param(SETTLED, id="no-verdict"),
    pytest.param(f"> VERDICT: APPROVED\n\n{SETTLED}", id="quoted-verdict"),
    pytest.param(f"```\nVERDICT: APPROVED\n```\n\n{SETTLED}", id="verdict-in-code"),
    pytest.param(f"> VERDICT: APPROVED\n\n```\nVERDICT: APPROVED\n```\n\n{SETTLED}", id="quotation-and-code"),
    pytest.param(f"- > VERDICT: APPROVED\n\n{SETTLED}", id="quotation-in-a-list"),
    *(pytest.param(f"VERDICT: APPROVED\n\n{line}", id=line) for line in (
        "MUST 1 (open): the caption", "MUST 1: the caption", "MUST (repaired): the caption",
        "MUST 1 is not (repaired)", "MUST 1 (repaired), 2 (open): the caption",
        "MUST 1 (repaired) and MUST 2 (open)", "MUST 1 (repaired), but MUST 2 (open): add a gloss.",
        "MUST 1 (repaired): caption fixed. MUST 2 (open): add a gloss.", "MUST 1 (repaired): fixed, 2 (open): a gloss",
        "MUST 1 (repaired), 2 (partly): a gloss", "MUST 1 (repaired): fixed. MUST 2: a gloss",
        "MUST 1 (not repaired): the caption",
    )),
])
def test_must_without_a_settled_mark_in_an_approval_stays_open(body: str) -> None:
    """Defect class: an open point passes because its line or its comment looks almost like a settled one."""
    assert any("open MUST" in fault for fault in _open_musts(body))


def test_author_cannot_settle_a_must_in_the_description() -> None:
    """Defect class: the author's own description counts as the approval of a reviewer."""
    assert tr.check_open_conditions(issue_data={"body": f"VERDICT: APPROVED\n\n{SETTLED}", "comments": []})
