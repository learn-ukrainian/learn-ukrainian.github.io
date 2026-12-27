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


APPROVAL = (
    "gemini-4-neon-high in Antigravity, final reading\nStep: final_read\nPage: a1/lesson-08\n"
    "Fingerprint: sha256-v2-b64:old\nVERDICT: APPROVED\n"
)
SETTLED = "MUST 1 (repaired): the caption now sits below the text."


def _open_musts(body: str) -> list[str]:
    return tr.check_open_conditions(issue_data={"body": "", "comments": [{"body": body}]})


@pytest.mark.parametrize("line", [
    SETTLED,
    "MUST 2 (declined): the prefix is not on the page.",
    "MUST 3 and 4 (repaired): 3 prints are named by subject.",
    "MUST 5, 6, and 7 (repaired): Exercise 7 hides the vowel, 2 of 3 cards stay.",
    "MUST 1 (repaired): this MUST is resolved.",
    "MUST 1 (repaired): Exercises 1 and 2 (both on the first screen) now have captions.",
    "MUST 2 (declined): the plan names it on p. 40: the caption stays.",
    "MUST 1 (repaired): the note now agrees with the alphabet card and Exercises 2, 4 (part 2).",
    "MUST 1 (repaired): the letters of 6 (16) January, 27 (new style) and at 8:30 are named.",
])
def test_settled_must_in_an_approval_is_not_open(line: str) -> None:
    """Defect class: an approval that lists the settled points blocks the page it approves."""
    assert _open_musts(f"{APPROVAL}\nAll replies are present.\n{line}\n".replace("\n", "\r\n")) == []


@pytest.mark.parametrize("body", [
    pytest.param(f"{APPROVAL.replace('APPROVED', 'CHANGES_REQUESTED')}\n{SETTLED}", id="changes-requested"),
    pytest.param(f"{APPROVAL}VERDICT: CHANGES_REQUESTED\n\n{SETTLED}", id="two-verdicts"),
    pytest.param(f"{APPROVAL.replace('APPROVED', 'APPROVED-LATER')}\n{SETTLED}", id="condition"),
    pytest.param(SETTLED, id="no-verdict"),
    pytest.param(f"The form is:\n\n```\n{APPROVAL}```\n\n{SETTLED}", id="verdict-in-code"),
    pytest.param("> " + APPROVAL.replace("\n", "\n> ") + f"\n\n{SETTLED}", id="quoted-verdict"),
    pytest.param(
        f"> Previous review:\nVERDICT: APPROVED\n\n```\nVERDICT: APPROVED\n```\n\n{SETTLED}", id="quotation-and-code"
    ),
    *(pytest.param(f"{APPROVAL}\n{line}", id=line) for line in (
        "MUST 1 (open): the caption", "MUST 1: the caption", "MUST (repaired): the caption",
        "MUST 1 is not (repaired)", "MUST 1 (not repaired): the caption", "MUST 1 (repaired) the caption",
        "MUST 1 (repaired), 2 (open): the caption", "MUST 1 (repaired) and 2 (declined): each has its own line.",
        "MUST 1 (repaired) and MUST 2 (open)", "MUST 1 (repaired), but MUST 2: add a gloss.",
        "MUST 1 (repaired) and 2 (declined) and 3: add a gloss.", "MUST 1 (repaired): fixed. MUST 2: a gloss",
        "MUST 1 (repaired): fixed. MUST: a gloss", "MUST 1 (repaired): the caption is fixed, the gloss is not (open)",
        "MUST 1 (repaired), 2 still needs a gloss.", "MUST 1 (repaired): fixed; 2: add a gloss.", "MUST 1 (repaired): fixed, 2 (partly): a gloss",
        "MUST 1 (repaired): caption fixed. MUST #2: add a gloss.", "MUST 1 (repaired): fixed. MUST #2 needs a gloss.",
        "MUST 1 (repaired): caption fixed, 2 (partially repaired): the gloss still needs a source.",
        "MUST 1 (repaired): fixed; 2 (to do): a gloss", "MUST 1 (repaired): fixed, but 2 (partly) needs a gloss.",
    )),
])
def test_must_without_a_settled_mark_in_an_approval_stays_open(body: str) -> None:
    """Defect class: an open point passes because its line or its comment looks almost like a settled one."""
    assert any("open MUST" in fault for fault in _open_musts(body))


def test_author_cannot_settle_a_must_in_the_description() -> None:
    """Defect class: the author's own description counts as the approval of a reviewer."""
    assert tr.check_open_conditions(issue_data={"body": f"{APPROVAL}\n{SETTLED}", "comments": []})
