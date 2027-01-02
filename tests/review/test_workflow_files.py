"""Contracts shared by the publishing check and Monitor for lives and history lessons."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, date, datetime
from itertools import pairwise
from pathlib import Path

import pytest
from lu_machinery.api import page_life

from scripts.review import teacher_read as tr
from tests.review.test_teacher_read import VALID_ROLES, VALID_TUTOR_SHA, VALID_VERDICTS, _answer

pytestmark = pytest.mark.parametrize("route", ["bio", "hist"])


def test_source_pack_is_one_unpublished_page_and_uses_the_public_route(
    tmp_path: Path, route: str
) -> None:
    """A loose discovery pattern can turn the pack folder itself into a second page."""
    page = f"{route}/story"
    workflow = tr.workflow_path_for_page(page)
    target = tr.workflow_path_for_page(page, tmp_path)
    target.parent.mkdir(parents=True)
    target.write_bytes(workflow.read_bytes())
    drafts = "history" if route == "hist" else "bio"
    pack = tmp_path / f"plans/{drafts}-drafts/story-sources/sources.md"
    pack.parent.mkdir(parents=True)
    pack.write_text("One claim")
    # Some collectors also kept their scene list beside the pack.
    pack.with_name("scenes.md").write_text("First scene")
    flows, errors, reason = page_life.load_workflows(tmp_path)
    assert not errors and reason is None
    (flow,) = flows
    assert page_life.discover_pages(tmp_path, flow) == ["story"]
    assert tr.public_pages(tmp_path) == []
    assert tmp_path / flow["steps"][0]["proof"]["path"].format(slug="story") == pack
    assert flow["url_template"].format(slug="story") == f"/{page}/"
    source = tr.story_source_path(page, tmp_path)
    assert tmp_path / flow["pages"]["page_file"].format(slug="story") == source
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps({"published": True, "title": "Story"}))
    assert tr.public_pages(tmp_path) == [page]
    assert page_life.discover_pages(tmp_path, flow) == ["story"]


def test_repaired_text_cannot_keep_stale_checks_or_bypass_review(route: str) -> None:
    """Lost prerequisites or redo links can leave a source correction with an old approval."""
    page = f"{route}/story"
    workflow = json.loads(tr.workflow_path_for_page(page).read_text())
    steps = workflow["steps"]
    by_id = {step["id"]: step for step in steps}
    order = list(by_id)
    assert order[order.index("language_check"):] == [
        "language_check", "source_check", "teacher_read", "teacher_repairs", "teacher_reread",
        "final_read", "publish", "version", "live_check",
    ]
    assert by_id["source_check"]["proof"]["path"].format(slug="story") == f"site/src/data/source-checks/{page}.json"
    assert by_id["language_check"]["proof"]["path"].format(slug="story") == f"site/src/data/language-checks/{page}.json"
    assert by_id["source_check"]["proof"]["min_checkers"] == 2
    assert {"language_check", "source_check", "teacher_reread", "final_read", "publish", "version", "live_check"} <= set(
        by_id["teacher_repairs"]["redo"]["invalidates"]
    )
    assert "language_check" in by_id["source_check"]["redo"]["invalidates"]
    for index, (earlier, later) in enumerate(pairwise(steps)):
        assert set(order[index + 1:]) <= set(earlier["redo"]["invalidates"])
        times = {step["id"]: "2026-12-26T10:00:00Z" for step in steps}
        times[earlier["id"]] = "2026-12-26T11:00:00Z"
        faults = tr.validate_step_order(workflow, times, page=page)
        assert any(
            f"step '{later['id']}'" in fault and f"before earlier needed step '{earlier['id']}'" in fault
            for fault in faults
        )
    assert by_id["live_check"]["required_for_publish"] is False
    assert {s["id"] for s in steps if not s["required_for_publish"]} == {"version", "live_check"}


def test_workflow_does_not_backdate_proofs_or_block_unchanged_public_text(
    tmp_path: Path, route: str
) -> None:
    """A new workflow must preserve the baseline exemption only for identical learner text."""
    page = f"{route}/story"
    workflow = tr.workflow_path_for_page(page, tmp_path)
    workflow.parent.mkdir(parents=True)
    workflow.write_bytes(tr.workflow_path_for_page(page).read_bytes())
    source = tr.story_source_path(page, tmp_path)
    source.parent.mkdir(parents=True)
    published = "2026-12-25T04:00:00Z"
    data = {"published": True, "title": "Story", "whats_new": {"published": published}}
    source.write_text(json.dumps(data))
    baseline = tr.waiting_path(tmp_path)
    baseline.parent.mkdir(parents=True)
    baseline.write_text(json.dumps({page: tr.extract_page_content(page, root=tmp_path).fingerprint}))
    for step in json.loads(workflow.read_text())["steps"]:
        assert date.fromisoformat(step["required_since"]) > date.fromisoformat(published[:10])
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None) == ([], 1)
    source.write_text(json.dumps({**data, "title": "Changed story"}))
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=None)
    assert any("learner text changed" in fault for fault in faults)


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=ci", "-c", "user.email=ci@example.com", *args],
        cwd=root, check=True, capture_output=True, timeout=30,
    )


def _page(root: Path, page: str, *, title: str, published: str, public: bool = True) -> None:
    source = tr.story_source_path(page, root)
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(json.dumps({"published": public, "title": title, "whats_new": {"published": published}}))


def _base(root: Path, page: str, **kwargs: object) -> None:
    target = tr.workflow_path_for_page(page, root)
    target.parent.mkdir(parents=True)
    target.write_bytes(tr.workflow_path_for_page(page).read_bytes())
    _page(root, page, title="Story", **kwargs)
    _git(root, "init", "-b", "main")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "base")


def _record(root: Path, page: str, **kwargs: object) -> None:
    _, faults = tr.record_reading(
        page, model="gemini-4-neon", tutor_sha256=VALID_TUTOR_SHA, date_str="2026-12-26", could_count=0,
        must=[], response=_answer(root, page), root=root, **kwargs,
    )
    assert faults == []


def _steps(page: str) -> list[dict]:
    steps = json.loads(tr.workflow_path_for_page(page).read_text())["steps"]
    return [step for step in steps if step["required_for_publish"]]


def _finish(root: Path, page: str, *, without: str | None = None) -> None:
    """Leave every proof the approved workflow asks for, except those of one step."""
    times = {}
    for minute, step in enumerate(_steps(page)):
        if step["id"] == without:
            continue
        times[step["id"]] = f"2026-12-26T05:{minute:02d}:00Z"
        if step["proof"]["kind"] == "file":
            proof = root / step["proof"]["path"].format(slug=page.split("/")[1])
            proof.parent.mkdir(parents=True, exist_ok=True)
            if not proof.exists():
                proof.write_text("proof")
    _record(root, page, step_timestamps=times, verdicts=VALID_VERDICTS, **VALID_ROLES)


@pytest.mark.parametrize("published", ["2026-12-25T04:00:00Z", "2026-12-26T01:00:00.000+02:00"])
def test_correction_owes_only_the_steps_in_force_when_the_page_went_public(
    tmp_path: Path, route: str, published: str
) -> None:
    """Steps approved after publication can block every later correction of a public page."""
    page = f"{route}/story"
    _base(tmp_path, page, published=published)
    _page(tmp_path, page, title="Corrected story", published=published)
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert faults == [f"{page}: public page has no teacher-read record in plans/teacher-reads/{page}.json"]
    _record(tmp_path, page)
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert any("writer" in fault for fault in faults)
    _record(tmp_path, page, writer=VALID_ROLES["writer"])
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 1)


@pytest.mark.parametrize(
    ("public", "published"), [(True, "2026-12-26T00:00:00Z"), (False, "2026-12-25T04:00:00Z")]
)
def test_page_published_under_the_workflow_cannot_claim_the_exemption(
    tmp_path: Path, route: str, public: bool, published: str
) -> None:
    """A new page with an older announcement, or a date changed back later, can skip the approved steps."""
    page = f"{route}/story"
    _base(tmp_path, page, published=published, public=public)
    _page(tmp_path, page, title="Corrected story", published="2026-12-25T04:00:00Z")
    _record(tmp_path, page)
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert {step["id"] for step in _steps(page) if any(f"required step '{step['id']}'" in fault for fault in faults)} == {
        step["id"] for step in _steps(page)
    }
    # With every step done, the old date alone would still free the page from its source record and its next correction.
    # The site accepts offsets and fractions of a second too.
    for old in ("2026-12-25T04:00:00Z", "2026-12-25T04:00:00.000Z", "2026-12-26T01:00:00+02:00", "soon"):
        _page(tmp_path, page, title="Corrected story", published=old)
        _finish(tmp_path, page)
        faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
        assert len(faults) == 1 and "'whats_new.published'" in faults[0], old
    _page(tmp_path, page, title="Corrected story", published="2026-12-25T23:00:00.000-02:00")
    _finish(tmp_path, page)
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 1)


def test_new_page_is_refused_without_any_one_approved_step(tmp_path: Path, route: str) -> None:
    """A page can go public although one approved step was never done."""
    page = f"{route}/story"
    _base(tmp_path, page, published="2026-12-26T04:00:00Z", public=False)
    _page(tmp_path, page, title="Story", published="2026-12-26T04:00:00Z")
    _finish(tmp_path, page)
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 1)
    for step in _steps(page):
        _finish(tmp_path, page, without=step["id"])
        # After a text change, both teacher steps still need their own proof.
        if step["id"] in ("teacher_repairs", "teacher_reread"):
            record = tr.record_path(page, tmp_path)
            data = json.loads(record.read_text())
            data["before_fingerprint"] = "0" * 64
            record.write_text(json.dumps(data))
        faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
        assert any(f"missing required step '{step['id']}'" in fault for fault in faults), step["id"]


@pytest.mark.parametrize("case", [
    "clean", "letter", "must", "other-text", "reader", "missing-part", "before", "stale-tutor",
    "writer", "editor", "hydrogen-wrote", "sonnet-wrote", "sonnet-edited", "unproved-stand-in", "stand-in",
])
def test_only_a_clean_first_teacher_reading_counts_as_the_rereading(
    tmp_path: Path, route: str, case: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """A stale, incomplete, MUST-bearing or non-independent reading can bypass the rereading."""
    page = f"{route}/story"
    published = "2026-12-26T04:00:00Z"
    _base(tmp_path, page, published=published, public=False)
    _page(tmp_path, page, title="Story", published=published)
    _finish(tmp_path, page)
    path = tr.record_path(page, tmp_path)
    record = json.loads(path.read_text())
    times = record["step_timestamps"]
    del times["teacher_repairs"], times["teacher_reread"]
    other = tr._fingerprint_payload(page, ["Other text"])
    if case == "letter":
        _page(tmp_path, page, title="Store", published=published)
    elif case == "must":
        point = {"place": "title", "issue": "typo", "quote": "Story"}
        record.update(response=_answer(tmp_path, page, [point]), must_count=1,
                      must=[{"place": "title", "issue": "typo", "status": "declined", "proof": "Title matches sources.md:4"}])
    elif case == "other-text":
        record["response"] = _answer(tmp_path, page, fingerprint=other) + "\n" + record["response"]
    elif case == "reader":
        record["model"] = "gpt-6.2-sol"
    elif case == "missing-part":
        record["task"] = ["part-1", "part-2"]
    elif case == "before":
        record["before_fingerprint"] = other
    elif case == "stale-tutor":
        record["tutor_sha256"] = "0" * 64
    elif case in ("writer", "editor"):
        del record[case]
    elif case == "hydrogen-wrote":
        record.update(writer="gemini-4-hydrogen", reviewer="claude-opus-5-6")
    elif case in ("stand-in", "unproved-stand-in", "sonnet-wrote", "sonnet-edited"):
        record.update(model="claude-opus-5-6", writer="gemini-4-hydrogen", reviewer="claude-opus-5-6")
        if case == "sonnet-wrote":
            record.update(writer="claude-sonnet-5-6", editor="gemini-4-neon", reviewer="gpt-6.2-sol")
        elif case == "sonnet-edited":
            record.update(writer="gemini-4-neon", editor="claude-sonnet-5-6", reviewer="gpt-6.2-sol")
        if case != "unproved-stand-in":
            drafts = "history" if route == "hist" else "bio"
            notes = tmp_path / f"plans/{drafts}-drafts/story/changes.md"
            notes.write_text(f"Writer: {record['writer']}\nEditor: {record['editor']}\n")
    fault = case not in ("clean", "stand-in")
    record["response_sha256"] = tr.sha256_bytes(record["response"].encode())
    path.write_text(json.dumps(record))
    assert tr.main(["check", "--no-dist", "--base-ref", "main"], root=tmp_path) == (1 if fault else 0)
    capsys.readouterr()

    # Ask before ordering the final reading.
    del times["final_read"], times["publish"]
    path.write_text(json.dumps(record))
    for step, action in (("teacher_repairs", "skip"), ("teacher_reread", "skip"), ("final_read", "run")):
        code = tr.main(["check-step", page, "--step", step], root=tmp_path)
        decision = json.loads(capsys.readouterr().out)
        if fault:
            assert decision["action"] != "skip"
            if step == "final_read":
                assert code == 1 and "teacher_reread" in decision["missing"]
        else:
            assert code == 0 and decision["action"] == action


@pytest.mark.parametrize(("step", "missing"), [
    ("teacher_read", "source_check"),
    ("teacher_repairs", "teacher_read"),
    ("teacher_reread", "teacher_read"),
    ("final_read", "teacher_reread"),
])
def test_completed_json_cannot_transfer_a_clean_reading_to_revised_text(
    tmp_path: Path, route: str, step: str, missing: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """A claimed current digest can make an old clean reading unlock the revised page."""
    page = f"{route}/story"
    published = "2026-12-26T04:00:00Z"
    _base(tmp_path, page, published=published)
    _record(tmp_path, page, **VALID_ROLES, step_timestamps={"teacher_read": "2026-12-26T05:00:00Z"})
    # Changing a history title also changes the plan, masking a stale text fingerprint.
    source = tr.story_source_path(page, tmp_path)
    source.write_text(json.dumps({**json.loads(source.read_text()), "text": "Another sentence."}))
    current = tr.extract_page_content(page, root=tmp_path).fingerprint
    completed = tmp_path / "completed.json"
    completed.write_text(json.dumps({"teacher_read": [current, None]}))
    code = tr.main(["check-step", page, "--step", step, "--completed-json", str(completed)], root=tmp_path)
    decision = json.loads(capsys.readouterr().out)
    assert (code, decision["action"]) == (1, "wait")
    assert missing in decision["missing"]


@pytest.mark.parametrize("source", ["record", "completed-json"])
def test_repairs_cannot_start_from_a_stale_reading(
    tmp_path: Path, route: str, source: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Checking only for the presence of teacher_read lets repairs run on unread text."""
    page = f"{route}/story"
    published = "2026-12-26T04:00:00Z"
    _base(tmp_path, page, published=published)
    args = ["check-step", page, "--step", "teacher_repairs"]
    if source == "record":
        _record(tmp_path, page, **VALID_ROLES, step_timestamps={"teacher_read": "2026-12-26T05:00:00Z"})
    else:
        completed = tmp_path / "completed.json"
        completed.write_text(json.dumps({"teacher_read": [tr.extract_page_content(page, root=tmp_path).fingerprint, None]}))
        args.extend(["--completed-json", str(completed)])
    _page(tmp_path, page, title="Revised story", published=published)
    code = tr.main(args, root=tmp_path)
    assert code == 1 and "teacher_read" in json.loads(capsys.readouterr().out)["missing"]


@pytest.mark.parametrize("count", [0, 1])
def test_must_count_cannot_replace_or_contradict_the_reading(
    tmp_path: Path, route: str, count: int, capsys: pytest.CaptureFixture[str]
) -> None:
    """A claimed completion without a record or a new MUST can let final review start too early."""
    page = f"{route}/story"
    _base(tmp_path, page, published="2026-12-26T04:00:00Z")
    if count:
        _record(tmp_path, page, **VALID_ROLES, step_timestamps={"teacher_read": "2026-12-26T05:00:00Z"})
    completed = tmp_path / "completed.json"
    completed.write_text(json.dumps({"teacher_read": [tr.extract_page_content(page, root=tmp_path).fingerprint, None]}))
    code = tr.main(["check-step", page, "--step", "final_read", "--completed-json", str(completed),
                    "--teacher-must-count", str(count)], root=tmp_path)
    assert code == 1 and "teacher_reread" in json.loads(capsys.readouterr().out)["missing"]


def _publish(root: Path, page: str, *, pull_request: int | None, body: str = "", posted: str = "2026-12-26T06:00:00Z",
             thread: str = "issues/14150") -> list[str]:
    """Set the time and place of the final review, then run the check that opens its comment."""
    path = tr.record_path(page, root)
    data = json.loads(path.read_text())
    url = f"https://github.com/learn-ukrainian/learn-ukrainian.github.io/{thread}#issuecomment-1"
    data["verdicts"] = {"final_read": url}
    data["step_timestamps"] |= {"final_read": posted, "publish": "2026-12-26T09:00:00Z"}
    path.write_text(json.dumps(data))
    head = f"gemini-4-neon-high in Antigravity, final reading\nStep: final_read\nPage: {page}\nFingerprint: {data['fingerprint']}\nVERDICT: APPROVED\n"
    comment = {"body": f"{head}\n{body}", "created_at": posted}
    return tr.check_all(root=root, no_dist=True, base_ref="main", verify_comments=True, pull_request=pull_request,
                        comment_fetcher=lambda _: comment, now=datetime(2026, 12, 26, 12, tzinfo=UTC))[0]


def test_hidden_page_returns_only_with_a_final_review_of_this_publication(
    tmp_path: Path, route: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A page that was hidden for a reason goes public again on the approval from before."""
    page = f"{route}/story"
    times = {"published": "2026-12-26T04:00:00Z"}

    def commit(stamp: str, **kwargs: object) -> None:
        monkeypatch.setenv("GIT_COMMITTER_DATE", stamp)
        _page(tmp_path, page, **times, **kwargs)
        _git(tmp_path, "add", str(tr.story_source_path(page, tmp_path)))
        _git(tmp_path, "commit", "-m", stamp)

    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-26T01:00:00Z")
    _base(tmp_path, page, **times)
    commit("2026-12-26T05:30:00Z", title="Corrected story")
    commit("2026-12-26T07:00:00Z", title="Corrected story", public=False)
    _page(tmp_path, page, title="Corrected story", **times)
    _finish(tmp_path, page)
    # The switch was turned off after this review, yet the text is the same: only the pull request is missing.
    assert [f for f in _publish(tmp_path, page, pull_request=77) if "pull request #77" in f]
    assert [f for f in _publish(tmp_path, page, pull_request=77, body="Publishes in #770") if "#77 " in f]
    assert [f for f in _publish(tmp_path, page, pull_request=None, body="#77") if "--pull-request" in f]
    assert _publish(tmp_path, page, pull_request=77, body="Publishes in #77") == []
    assert _publish(tmp_path, page, pull_request=77, thread="pull/77") == []
    early = _publish(tmp_path, page, pull_request=77, body="#77", posted="2026-12-26T05:20:00Z")
    assert len(early) == 1 and "older than the last change of the text (2026-12-26T05:30:00Z)" in early[0]


def test_correction_of_a_public_page_needs_no_new_publication_review(tmp_path: Path, route: str) -> None:
    """A small correction of a public page owes a review as if the page had been hidden."""
    page = f"{route}/story"
    _base(tmp_path, page, published="2026-12-26T04:00:00Z")
    _page(tmp_path, page, title="Corrected story", published="2026-12-26T04:00:00Z")
    _finish(tmp_path, page)
    assert _publish(tmp_path, page, pull_request=77) == []


def test_hidden_page_from_before_the_check_loses_its_exemption(tmp_path: Path, route: str) -> None:
    """A page on the list of old public pages can be hidden and return without any final review."""
    page = f"{route}/story"
    old = {"published": "2026-12-25T04:00:00Z"}
    _page(tmp_path, page, title="Story", **old)
    baseline = tr.waiting_path(tmp_path)
    baseline.parent.mkdir(parents=True)
    baseline.write_text(json.dumps({page: tr.extract_page_content(page, root=tmp_path).fingerprint}))
    _base(tmp_path, page, **old)
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 1)
    _page(tmp_path, page, title="Story", public=False, **old)
    _git(tmp_path, "commit", "-am", "hide")
    _page(tmp_path, page, title="Story", **old)
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert len(faults) == 1 and "goes from hidden to public" in faults[0]


def test_checks_repeated_after_a_repair_keep_the_first_reading_but_need_a_reread(route: str) -> None:
    """True times of repeated checks can refuse a repaired page, or a reading before the only check can pass."""
    page = f"{route}/story"
    workflow = json.loads(tr.workflow_path_for_page(page).read_text())
    times = {step["id"]: f"2026-12-26T{hour:02d}:00:00Z" for hour, step in enumerate(workflow["steps"])}
    repaired = times["teacher_repairs"]
    times |= {"language_check": repaired.replace("00:00Z", "10:00Z"), "source_check": repaired.replace("00:00Z", "20:00Z")}

    def early(times: dict[str, str], *, text_repaired: bool = True) -> set[str]:
        faults = tr.validate_step_order(workflow, times, page=page, text_repaired=text_repaired)
        return {fault.split("'")[1] for fault in faults}

    assert early(times) == set()
    assert early(times, text_repaired=False) == {"teacher_read"}
    late = times["teacher_reread"].replace("00:00Z", "30:00Z")
    assert early({**times, "source_check": late}) == {"teacher_reread"}
    assert early({**times, "source_check": late, "teacher_repairs": late}) == {"teacher_reread"}
    assert "teacher_read" in early({**times, "teacher_repairs": times["teacher_reread"]})


def test_reading_without_a_repair_cannot_come_before_the_source_check(tmp_path: Path, route: str) -> None:
    """A clean reading made before the only source check can pass as if a repair had repeated that check."""
    page = f"{route}/story"
    _base(tmp_path, page, published="2026-12-26T04:00:00Z", public=False)
    _page(tmp_path, page, title="Story", published="2026-12-26T04:00:00Z")
    _finish(tmp_path, page)
    record = tr.record_path(page, tmp_path)
    data = json.loads(record.read_text())
    data["step_timestamps"]["source_check"] = data["step_timestamps"]["teacher_repairs"]
    # The fingerprint of an older draft is no proof that a reading came before the change.
    data["before_fingerprint"] = "0" * 64
    record.write_text(json.dumps(data))
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert len(faults) == 1 and "step 'teacher_read'" in faults[0]
    data["response"] = _answer(tmp_path, page, fingerprint="0" * 64) + "\n" + data["response"]
    data["response_sha256"] = tr.sha256_bytes(data["response"].encode())
    record.write_text(json.dumps(data))
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 1)


def test_malformed_need_is_reported_by_the_full_check(tmp_path: Path, route: str) -> None:
    """A need that is not a step name can end the check with a traceback instead of its fault."""
    page = f"{route}/story"
    _base(tmp_path, page, published="2026-12-25T04:00:00Z", public=False)
    _page(tmp_path, page, title="Story", published="2026-12-26T04:00:00Z")
    target = tr.workflow_path_for_page(page, tmp_path)
    workflow = json.loads(target.read_text())
    workflow["steps"][1]["needs"] = [{"id": "sources"}]
    target.write_text(json.dumps(workflow))
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert any("'scenes'" in fault and "needs" in fault for fault in faults)


def test_a_later_start_of_a_step_needs_the_owner(tmp_path: Path, route: str) -> None:
    """Moving the first day of a step switches it off for new pages without any decision."""
    page = f"{route}/story"
    _base(tmp_path, page, published="2026-12-25T04:00:00Z")
    target = tr.workflow_path_for_page(page, tmp_path)
    workflow = json.loads(target.read_text())
    assert tr.check_workflows(root=tmp_path, base_ref="main") == []
    workflow["steps"][3]["required_since"] = "2027-12-26"
    target.write_text(json.dumps(workflow))
    faults = tr.check_workflows(root=tmp_path, base_ref="main")
    assert len(faults) == 1 and "step 'fact_check' moved 'required_since' later" in faults[0]


def test_writing_steps_may_share_a_commit_time_but_checks_and_earlier_steps_may_not(route: str) -> None:
    """Defect class: equal commit times for writing steps fail, or an earlier writing step or same-time check passes."""
    page = f"{route}/story"
    workflow = json.loads(tr.workflow_path_for_page(page).read_text())
    steps = workflow["steps"]
    writing_ids = {"sources", "scenes", "draft", "fact_check", "edit", "additions", "render", "hidden_page"}
    base_times = {step["id"]: f"2026-12-26T{hour:02d}:00:00Z" for hour, step in enumerate(steps)}

    # Equal timestamps across one-commit writing groups (first writer and second writer) pass.
    grouped = {
        **base_times,
        "scenes": "2026-12-26T03:08:31Z",
        "draft": "2026-12-26T03:08:31Z",
        "fact_check": "2026-12-26T03:08:31Z",
        "edit": "2026-12-26T03:48:06Z",
        "additions": "2026-12-26T03:48:06Z",
        "hidden_page": "2026-12-26T03:48:06Z",
    }
    if "render" in grouped:
        grouped["render"] = "2026-12-26T03:48:06Z"
    assert tr.validate_step_order(workflow, grouped, page=page) == []

    # Even all writing steps sharing one commit time pass.
    all_writing_equal = {
        sid: ("2026-12-26T03:00:00Z" if sid in writing_ids else ts)
        for sid, ts in base_times.items()
    }
    assert tr.validate_step_order(workflow, all_writing_equal, page=page) == []

    # An earlier writing step still fails; every non-writing step at the same time as its needed step still fails.
    for step in steps:
        sid = step["id"]
        for dep in step["needs"]:
            if sid in writing_ids:
                earlier_hour = int(base_times[dep][11:13])
                earlier_ts = f"2026-12-26T{earlier_hour - 1:02d}:59:59Z" if earlier_hour else "2026-12-25T23:59:59Z"
                faults = tr.validate_step_order(workflow, {**base_times, sid: earlier_ts}, page=page)
                assert any(
                    f"step '{sid}'" in f and f"before earlier needed step '{dep}'" in f for f in faults
                ), (sid, dep, faults)
            else:
                same = {**base_times, sid: base_times[dep]}
                faults = tr.validate_step_order(workflow, same, page=page)
                assert any(
                    f"step '{sid}'" in f and f"at the same time as earlier needed step '{dep}'" in f for f in faults
                ), (sid, dep, faults)
