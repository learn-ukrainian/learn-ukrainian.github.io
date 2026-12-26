"""A2 teacher readings must bind to the plan the reader saw."""

import json
from pathlib import Path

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
