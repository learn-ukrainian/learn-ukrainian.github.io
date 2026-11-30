"""Synthetic exact-match, integrity, provenance, book-meaning and product regressions."""

import copy
import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from scripts.build.fresh import assemble, runner
from scripts.curriculum.evidence import codes, pack, sense_cli, sources, verify, words
from scripts.curriculum.evidence import reference_sense_v1 as matcher
from scripts.curriculum.evidence import sense_bindings as bindings
from scripts.curriculum.validate import a1_reference
from scripts.ingest import build_ohoiko_a1_reference as extractor
from scripts.ingest import prove_ohoiko_a1_reference as proof
from scripts.review.receipts import ledger

FIXTURE = json.loads((Path(__file__).parent / "fixtures/reference_sense_synthetic.json").read_text())
WORD = {"id": "W-001", "lemma": "synthetic", "pos": "noun"}
BOOK = FIXTURE["private"]  # the synthetic extracted book entry
VESUM_ENTRY = {"source": "vesum", "entry_id": 7}


def row(value, index=1, *, word="synthetic", pos="noun"):
    return {"id": index, "word": word, "pos": pos, "translations": json.dumps(value), "text": "", "source": "synthetic"}


@pytest.mark.parametrize(
    "value,expected",
    [
        (" To GO (verb). ", "go"),
        ("to go (figurative)", "go (figurative)"),
        ("GO [intransitive]", "go"),
        ("to go (mechanical)", "go (mechanical)"),
    ],
)
def test_normalization_closed_grammar(value, expected):
    assert matcher.normalize(value, "verb") == expected
    assert matcher.normalize("to go", "noun") == "to go"
    assert matcher.normalize("e\u0301", "noun") == "é"
    for label in matcher.GRAMMATICAL_ANNOTATIONS:
        assert matcher.normalize(f"target ({label})", "noun") == "target"
    assert matcher.normalize("target (unlisted grammar)", "noun") == "target (unlisted grammar)"


@pytest.mark.parametrize(
    "dictionary,meaning,reason",
    [
        (["arm, lever (mechanical)"], "arm", "reference_no_match"),
        (["arm (anatomical)"], "arm (mechanical)", "reference_no_match"),
        (["target (figurative)"], "target", "reference_no_match"),
        (["target, goal"], "target, goal", "reference_multi_head"),
        (["target"], "tar", "reference_no_match"),
        (["targets"], "target", "reference_no_match"),
        (["target (one), goal (two)"], "target", "reference_no_match"),
        (["TARGET", "target"], "target", "reference_ambiguous"),
        (["target", "other"], "target / absent", "reference_multi_head"),
    ],
)
def test_exact_only_and_qualifier_scope(dictionary, meaning, reason):
    result = matcher.select(WORD, [row(dictionary)], meaning)
    assert result.gloss is None
    assert result.reason == reason


def test_same_visible_span_tie_and_multihead_one_span():
    result = matcher.select(WORD, [row(["target"], 7), row(["target"], 3)], "TARGET.")
    assert result.ref["id"] == 3
    assert result.ref["span_index"] == 0
    assert matcher.select(WORD, [row(["target / goal"])], "target, goal").reason == "reference_multi_head"
    assert matcher.select(WORD, [row(["target / goal (mechanical)"])], "target (mechanical)").gloss == "target"


def test_lemma_pos_homonym_and_kaikki_gates():
    assert not matcher.candidates(WORD, [row(["target"], word="other"), row(["target"], pos="verb")])
    entries = [
        {"id": n, "canonical_headword": "synthetic", "homonym_index": n, "grammatical_label": "іменник чоловічого роду"}
        for n in [1, 2]
    ]
    assert matcher.select(WORD, [row(["other", "target"])], "target", ulif_entries=entries).ref["span_index"] == 1
    assert (
        matcher.select(WORD, [row(["target", "TARGET (noun)"])], "target", ulif_entries=entries).reason
        == "reference_ambiguous"
    )
    assert (
        matcher.select(WORD, [], "target", {"pos": ["noun"], "glosses": ["target"]}).reason == "reference_kaikki_only"
    )


def test_span_indexes_follow_existing_parser():
    r = row(["one, two; three (a definition)", "four"])
    pool = matcher.candidates(WORD, [r])
    expected = [
        span
        for s in json.loads(r["translations"])
        for part in sources._sub_senses(s)
        for span in sources._sense_spans(part)
    ]
    assert [span for span, _ in matcher.row_spans(r)] == expected
    assert [c["span"] for c in pool] == ["one", "two", "three", "four"]
    assert all(c["atom_index"] == 0 for c in pool)
    assert [c["span_index"] for c in pool] == list(range(len(expected)))


@pytest.fixture
def bound(tmp_path, monkeypatch, synthetic_sources, synthetic_vesum):
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(FIXTURE["inventory"]))
    monkeypatch.setattr(a1_reference, "INVENTORY_PATH", inventory)
    with sqlite3.connect(synthetic_sources) as db:
        db.execute("UPDATE dmklinger_uk_en SET translations=? WHERE id=2", (json.dumps(FIXTURE["translations"]),))
    api = sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum)
    pool = api.gloss_rows([("synthetic", "noun")]).raw[("synthetic", "noun")]
    result = matcher.select(WORD, pool, BOOK["meaning"])
    assert result.ref
    b = bindings.reference_binding(WORD, result.ref, BOOK)
    bindings.write(tmp_path / bindings.BINDINGS, "a1", {WORD["id"]: b})
    yield tmp_path, api, b
    api.close()


@pytest.mark.parametrize(
    "field,value",
    [("row_sha256", "0" * 64), ("span_index", 0), ("span", "invented"), ("atom_index", 1), ("locator", "p999#1")],
)
def test_public_binding_mutations_withhold(bound, field, value):
    root, api, b = bound
    b = {**b, field: value}
    bindings.write(root / bindings.BINDINGS, "a1", {WORD["id"]: b})
    context = bindings.Context.read("a1", root)
    assert (
        context.select(WORD, api.gloss_rows([("synthetic", "noun")]).raw[("synthetic", "noun")], None).reason
        == "reference_binding_invalid"
    )


def test_missing_invalid_and_nonmember_fallback(bound):
    root, api, _b = bound
    pool = api.gloss_rows([("synthetic", "noun")]).raw[("synthetic", "noun")]
    context = bindings.Context("a1", {}, bindings.public_entries(a1_reference.INVENTORY_PATH))
    # A reference member without a binding takes the plain first meaning (#9543).
    assert context.members(WORD)
    fallback = context.select(WORD, pool, None)
    assert (fallback.gloss, fallback.reason) == (sources.select_gloss(WORD, pool, None).gloss, None)
    assert fallback.gloss == "first translation"
    context.invalid = True
    assert context.select(WORD, pool, None).reason == "reference_binding_invalid"
    assert context.select({**WORD, "lemma": "outsider"}, [], None).reason == "reference_binding_invalid"
    assert bindings.Context("a2", {}, []).select(WORD, [row(["target"])], None).gloss == "target"
    path = root / bindings.BINDINGS
    path.write_text(path.read_text() + "# mutation\n")
    assert bindings.Context.read("a1", root).invalid


@pytest.mark.parametrize("method", ["a1_reference_meaning.v1", "reviewed.v1"])
def test_builder_verifier_pack_gate_render_and_immersion_same_string(bound, monkeypatch, capsys, method):
    root, api, b = bound
    if method == "reviewed.v1":
        # A plausible but fabricated reviewer block passes only the public row
        # checks. CI must never imply it verified the nonexistent local review.
        b = {k: v for k, v in b.items() if k not in {"inventory", "locator", "meaning", "credit"}}
        b.update(
            method=method,
            reviewer={
                "task_id": "fabricated-review",
                "model": "claude-opus-5-5",
                "family": "anthropic",
                "harness": "claude",
                "author_model": "gpt-6.1-sol",
                "date": "2026-10-03",
                "candidates_sha256": "a" * 64,
                "result_sha256": "b" * 64,
            },
        )
        bindings.write(root / bindings.BINDINGS, "a1", {WORD["id"]: b})
    # Synthetic forms use a deterministic synthetic stress oracle, as the
    # existing builder/verifier fixtures do. This asserts no linguistic fact.
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "t" * 64},
        },
    )
    req = root / "request.yaml"
    req.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {"lemma": "synthetic", "pos": "noun", "want": "new", "entry": {"source": "vesum", "entry_id": 10}}
                ],
            }
        )
    )
    store = words.build_words("a1", req, evidence_dir=root, sources_instance=api, mcp_commit="a" * 40)["store"]
    record = store["words"][0]
    assert record["gloss_en"] == b["span"] == "target"
    result = verify.verify_words_store("a1", evidence_dir=root, plans_dir=root, sources_instance=api)
    assert not result["errors"], result
    assert any(bindings.CI_NOTICE in w for w in result["warnings"])
    unchecked = "W-001:book_meaning" if method == matcher.METHOD else "W-001:review_provenance"
    assert unchecked in result["not_checked"]
    plan = {"vocabulary": {"core": ["W-001"]}}
    context = bindings.Context.read("a1", root)
    assert verify.verify_plan_glosses(plan, store, "a1/synthetic", api, binding_context=context) == []
    plans_dir = root / "plans"
    plans_dir.mkdir()
    (plans_dir / "synthetic.yaml").write_text(yaml.safe_dump(plan))
    pack_request = root / "pack-request.yaml"
    pack_request.write_text(yaml.safe_dump({"request_schema": 1, "module": "a1/synthetic"}))
    pack.build_pack("a1", "synthetic", pack_request, evidence_dir=root, sources_instance=api, offline=True)
    verified_pack = verify.verify_pack(
        "a1", "synthetic", evidence_dir=root, plans_dir=plans_dir, sources_instance=api, offline=True
    )
    assert not verified_pack["errors"], verified_pack
    assert unchecked in verified_pack["not_checked"]
    assert any(bindings.CI_NOTICE in w for w in verified_pack["warnings"])
    if method == "reviewed.v1":
        with monkeypatch.context() as patched:
            patched.setattr(sources, "Sources", lambda **kw: api)
            assert verify.main(["a1", "--evidence-dir", str(root), "--plans-dir", str(root), "--json"]) == 0
            cli_words = json.loads(capsys.readouterr().out)
            assert unchecked in cli_words["not_checked"]
            assert any(bindings.CI_NOTICE in w for w in cli_words["warnings"])
            assert (
                verify.main_pack(
                    [
                        "a1",
                        "synthetic",
                        "--evidence-dir",
                        str(root),
                        "--plans-dir",
                        str(plans_dir),
                        "--offline",
                        "--json",
                    ]
                )
                == 0
            )
            cli_pack = json.loads(capsys.readouterr().out)
            assert unchecked in cli_pack["not_checked"]
            assert any(bindings.CI_NOTICE in w for w in cli_pack["warnings"])
    record["sense_gloss"] = "unchecked override must be ignored"
    rendered = assemble.render_unit_piece("{{gloss:W-001}}", assemble.gloss_replacer(store))
    assert rendered == "synthetic (target)"
    count = runner.check_6_count({"units": [{"tab": "urok", "role": "gloss_ref", "text": "{{gloss:W-001}}"}]}, store)
    assert count["details"]["urok_tokens"] == 2
    from types import SimpleNamespace

    from tests.build.test_fresh_render_coverage import check_render, maximal_draft

    draft, page_plan, page_pack, _page_words = maximal_draft("a1")
    page_inputs = json.loads(
        json.dumps([draft, page_plan, page_pack])
        .replace("W-1", "W-001")
        .replace("W-2", "W-002")
        .replace("noun:inanim:m:v_naz", "noun:inanim:f:v_naz")
    )
    page_words = {"words": [record, {**record, "id": "W-002"}]}
    monkeypatch.setattr(assemble.lesson_lock, "check_lesson_lock", lambda *a, **k: (True, ""))
    monkeypatch.setattr(
        assemble.lesson_lock, "compute_lesson_lock", lambda *a, **k: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]}
    )
    monkeypatch.setattr(assemble, "atlas_href_for", lambda *a, **k: None)
    monkeypatch.setattr(
        assemble, "planned_state", lambda *a, **k: SimpleNamespace(waiver=None, cumulative_core_count=2)
    )
    rendered_page, _ = check_render((*page_inputs, page_words), "a1")
    assert rendered_page.passed, rendered_page
    assert "synthetic (target)" in rendered_page.artifacts["mdx"]
    assert "unchecked override" not in rendered_page.artifacts["mdx"]
    record["gloss_en"] = "wrong"
    assert verify.verify_plan_glosses(plan, store, "a1/synthetic", api, binding_context=context)


def test_pack_verify_checks_the_local_sense_proof_when_present(bound, monkeypatch, tmp_path_factory):
    """Defect class: honest packs blocked, or the pass condition widened (#12114 AC-03).

    A cited gloss bound to the book is a CI notice warning without the extracted meanings file,
    ``ok`` when its recorded meaning equals the book's, and a failure when a present file does
    not verify.
    """
    root, api, _b = bound
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "t" * 64},
        },
    )
    request = root / "request.yaml"
    request.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {"lemma": "synthetic", "pos": "noun", "want": "new", "entry": {"source": "vesum", "entry_id": 10}}
                ],
            }
        )
    )
    words.build_words("a1", request, evidence_dir=root, sources_instance=api, mcp_commit="a" * 40)
    plans_dir = root / "plans"
    plans_dir.mkdir()
    (plans_dir / "synthetic.yaml").write_text(yaml.safe_dump({"vocabulary": {"core": ["W-001"]}}))
    pack_request = root / "pack-request.yaml"
    pack_request.write_text(yaml.safe_dump({"request_schema": 1, "module": "a1/synthetic"}))
    pack.build_pack("a1", "synthetic", pack_request, evidence_dir=root, sources_instance=api, offline=True)

    def verified(meanings: Path) -> dict:
        return verify.verify_pack(
            "a1",
            "synthetic",
            evidence_dir=root,
            plans_dir=plans_dir,
            sources_instance=api,
            offline=True,
            reference_meanings=meanings,
        )

    absent = verified(tmp_path_factory.mktemp("no-book") / "meanings.jsonl")
    assert absent["status"] == "warning" and not absent["errors"], absent
    assert "W-001:book_meaning" in absent["not_checked"]
    assert any(bindings.CI_NOTICE in w for w in absent["warnings"])

    book = tmp_path_factory.mktemp("book") / "meanings.jsonl"
    book.write_text(json.dumps(BOOK) + "\n")
    present = verified(book)
    assert present["status"] == "ok", present
    assert "W-001:book_meaning" not in present["not_checked"]

    book.write_text(json.dumps(BOOK) * 2 + "\n")  # a file that does not cover the inventory once
    unreadable = verified(book)
    assert unreadable["status"] == "failed"
    assert [e for e in unreadable["errors"] if e.startswith(f"{codes.SENSE_PROOF_INVALID}: a1/synthetic W-001: ")]


def test_reference_meanings_require_the_whole_inventory(bound):
    root, _api, _b = bound
    inventory = bindings.public_entries(a1_reference.INVENTORY_PATH)
    p = root / "meanings.jsonl"
    with pytest.raises(ValueError, match="reference_meanings_missing"):
        bindings.reference_meanings(p, inventory)
    p.write_text(json.dumps(BOOK) + "\n")
    assert list(bindings.reference_meanings(p, inventory)) == [BOOK["locator"]]
    p.write_text(p.read_text() * 2)
    with pytest.raises(ValueError, match="coverage"):
        bindings.reference_meanings(p, inventory)
    p.write_text(json.dumps({**BOOK, "meaning": " "}) + "\n")
    with pytest.raises(ValueError, match="reference_meanings_entry_invalid"):
        bindings.reference_meanings(p, inventory)


def test_book_selection_is_sanitized_and_binds_the_choosing_entry(bound):
    _root, api, _b = bound
    store = {"level": "a1", "words": [WORD, {**WORD, "id": "W-002", "lemma": "outsider"}]}
    inventory = bindings.public_entries(a1_reference.INVENTORY_PATH)
    book = {BOOK["locator"]: {**BOOK, "meaning": "Unrelated."}}
    selected, decisions = sense_cli.select_store(store, inventory, book, api)
    assert decisions == [
        {"word": "W-001", "match": "dictionary", "locator": BOOK["locator"]},
        {"word": "W-002", "reason": "reference_non_member"},
    ]
    binding = selected["W-001"]
    assert (binding["method"], binding["gloss"], binding["match"]) == ("ohoiko_reference", "unrelated", "dictionary")
    assert (binding["locator"], binding["meaning"]) == (BOOK["locator"], "Unrelated.")
    assert binding["credit"] == "Anna Ohoiko, Oho! Ukrainian Grammar & Workbook A1"
    # Without an equal candidate her own first meaning is the gloss; the binding records that meaning.
    selected, decisions = sense_cli.select_store(
        store, inventory, {BOOK["locator"]: BOOK}, api
    )
    assert decisions[0] == {"word": "W-001", "match": "book", "locator": BOOK["locator"]}
    assert (selected["W-001"]["gloss"], selected["W-001"]["match"]) == ("TARGET", "book")
    assert selected["W-001"]["meaning"] == "TARGET"


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True, timeout=30).stdout


def span(text, font="ArialMT", size=9, x=50, y=100):
    return {
        "text": text,
        "font": font,
        "size": size,
        "bbox": [x, y, x + len(text), y + 10],
        "chars": [{"c": c, "bbox": [x + i, y, x + i + 1, y + 10]} for i, c in enumerate(text)],
    }


def line(*spans, y=100):
    return {"bbox": [50, y, 200, y + 10], "spans": list(spans)}


def test_private_wrapped_and_multi_entry_accounting_and_independent_boundaries():
    first = line(
        span("alpha", "Arial-BoldMT"),
        span(", ч., "),
        span("beta", "Arial-BoldMT"),
        span(", ж., "),
        span("target", "Arial-ItalicMT"),
    )
    continuation = line(span("continued", "Arial-ItalicMT", y=110), y=110)
    second = line(
        span("gamma", "Arial-BoldMT", y=120), span(", ч., ", y=120), span("next", "Arial-ItalicMT", y=120), y=120
    )
    rows, accounting = extractor.private_glossary([first, continuation, second], 200)
    expected = proof.raw_glossary_meanings([first, continuation, second], 200)
    assert [r["meaning"].strip() for r in rows] == ["target continued", "target continued", "next"]
    assert [m for _, m in expected] == [r["meaning"].strip() for r in rows]
    assert len(accounting) == 3
    assert accounting[1]["classification"] == "continuation"
    mutation = copy.deepcopy(first)
    mutation["spans"][-1] = span("changed", "Arial-ItalicMT")
    assert proof.raw_glossary_meanings([mutation, continuation, second], 200) != expected


def test_private_output_repository_guard(tmp_path):
    with pytest.raises(ValueError, match="inside_repository"):
        extractor.write_private(Path.cwd() / "private.jsonl", [BOOK], Path.cwd())
    output = tmp_path / "outside.jsonl"
    extractor.write_private(output, [BOOK], Path.cwd())
    assert output.stat().st_mode & 0o777 == 0o600


@pytest.fixture
def review_dispatch(tmp_path):
    from scripts.review.prompts.render import render_prompt
    from tests.review.test_prompts import _setup_lexical_fixture

    tasks = tmp_path / "tasks"
    tasks.mkdir()
    pool = bindings.candidate_list(WORD, [row(["target"])])
    subject = {"word": "W-001", "candidates_sha256": bindings.digest(pool), **pool[0]}
    verdict = {"verdict": "APPROVE", "subject": subject}
    result = tmp_path / "review.result"
    result.write_text(json.dumps(verdict))
    manifest_path, manifest, _ = _setup_lexical_fixture(tmp_path)
    packet_path = tmp_path / manifest["inputs"]["candidates"]["path"]
    packet_path.write_text(json.dumps({"word": WORD["id"], "lemma": WORD["lemma"], "pos": WORD["pos"],
                                      "candidates": pool, "candidates_sha256": bindings.digest(pool)}))
    manifest["inputs"]["candidates"]["sha256"] = hashlib.sha256(packet_path.read_bytes()).hexdigest()
    manifest_path.write_text(yaml.safe_dump(manifest))
    prompt_file = tmp_path / "review.prompt"
    _, prompt_sha, _ = render_prompt(manifest_path, repo_root=tmp_path, output_path=prompt_file,
                                     review_id="review-test", attempt_id="attempt-test", review_access="isolated")
    manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    task = {
        "task_id": "review-test",
        "status": "done",
        "review_profile": "ukrainian",
        "review_author_model": "gpt-6.1-sol",
        "effort": "high",
        "mode": "read-only",
        "options": {"review_attempt": str(manifest_path)},
        "prompt_file": str(prompt_file),
        "prompt_sha256": prompt_sha,
        "review_contract": {"input_root": str(tmp_path), "templates": ["lexical-review.md.j2"],
                            "review_id": "review-test", "attempt_id": "attempt-test", "prompt_sha256": prompt_sha,
                            "machinery_dependencies": json.loads(Path(f"{prompt_file}.files_read.json").read_text())[
                                "render_contract"]["machinery_dependencies"]},
        "model": "gemini-4-neon-high",
        "agent": "agy",
        "finished_at": "2026-10-03T00:00:00Z",
        "result_file": str(result),
        "result_sha256": hashlib.sha256(result.read_bytes()).hexdigest(),
        "review_attempt": {"review_id": "review-test", "attempt_id": "attempt-test", "manifest_sha256": manifest_sha},
    }
    record = tasks / "review-test.json"
    record.write_text(json.dumps(task))
    ledger_path = tmp_path / "review-receipts/review-test/attempt-test.jsonl"
    ledger_path.parent.mkdir(parents=True)
    ledger.append(
        ledger_path,
        review_id="review-test",
        attempt_id="attempt-test",
        manifest_sha256=manifest_sha,
        tool="verify_words",
        server_version="fixture",
        arguments={"words": ["synthetic"]},
        snapshots={},
        status="ok",
        result="synthetic proof",
    )
    for tool, arguments, result_text in [
        ("query_cefr_level", {"query": "synthetic"}, "No results in PULS CEFR"),
        ("check_russian_shadow", {"word": "synthetic"}, '{"matches_russian":false}'),
    ]:
        ledger.append(
            ledger_path,
            review_id="review-test",
            attempt_id="attempt-test",
            manifest_sha256=manifest_sha,
            tool=tool,
            server_version="fixture",
            arguments=arguments,
            snapshots={},
            status="ok",
            result=result_text,
        )
    return tasks, pool, record, result, task, verdict


def test_reviewed_binding_derives_identity_and_approving_subject(review_dispatch):
    tasks, pool, _record, _result, task, _verdict = review_dispatch
    bound = bindings.reviewed_binding(WORD, pool, 1, 0, "review-test", tasks, "gpt-6.1-sol")
    assert bound["reviewer"]["family"] == "google"
    assert bound["reviewer"]["model"] == task["model"]
    assert bound["span"] == "target"


def test_lexical_history_keeps_recorded_core_but_rejects_tampering(review_dispatch, monkeypatch, tmp_path):
    """Defect class: a rules edit invalidates durable lexical proof, or archived context admits forged bytes."""
    from lu_machinery.lib import rules_core
    from lu_machinery.review.render_contract import ReviewContractError, check_launch_contract, check_render_contract

    from scripts.review.prompts.render import REPO_ROOT, render_prompt

    tasks, pool, task_path, _result, task, _verdict = review_dispatch
    core = tmp_path / "rules" / "core.md"
    core.parent.mkdir()
    core.write_text("Original trusted rules\n")
    # The product renderer and sense bindings read the installed release's trusted core.
    release_path = rules_core.machinery_path
    monkeypatch.setattr(rules_core, "machinery_path", lambda rel:
                        core if rel == rules_core.CORE_REL else release_path(rel))
    prompt_path = Path(task["prompt_file"])
    manifest = Path(task["options"]["review_attempt"])
    original, sha, _ = render_prompt(manifest, repo_root=tmp_path, output_path=prompt_path,
                                    review_id="review-test", attempt_id="attempt-test", review_access="isolated")
    task["prompt_sha256"] = task["review_contract"]["prompt_sha256"] = sha
    task["review_contract"]["machinery_dependencies"] = json.loads(
        Path(f"{prompt_path}.files_read.json").read_text())["render_contract"]["machinery_dependencies"]
    task_path.write_text(json.dumps(task))
    expected = bindings.reviewed_binding(WORD, pool, 1, 0, "review-test", tasks, "gpt-6.1-sol")
    core.write_text("Changed trusted rules\n")
    assert bindings.reviewed_binding(WORD, pool, 1, 0, "review-test", tasks, "gpt-6.1-sol") == expected
    with pytest.raises(ReviewContractError, match="review_rules_core_changed"):
        check_render_contract(prompt_path, original, REPO_ROOT)
    with pytest.raises(ReviewContractError, match="review_rules_core_changed"):
        check_launch_contract(task["review_contract"], REPO_ROOT, Path(sys.executable))
    for changed in (original.replace("Original trusted rules", "Tampered trusted rules", 1), original + "\nforged body"):
        altered = json.loads(json.dumps(task))
        prompt_path.write_text(changed)
        altered["prompt_sha256"] = altered["review_contract"]["prompt_sha256"] = hashlib.sha256(changed.encode()).hexdigest()
        task_path.write_text(json.dumps(altered))
        with pytest.raises(ValueError, match="review_prompt_unproven"):
            bindings.reviewed_binding(WORD, pool, 1, 0, "review-test", tasks, "gpt-6.1-sol")


@pytest.mark.parametrize(
    "mutation",
    [
        "failed",
        "running",
        "unrelated",
        "model",
        "hash",
        "word",
        "row",
        "span_index",
        "atom_index",
        "span",
        "candidates",
        "verdict",
        "mcp",
        "prompt",
        "contract",
        "ledger",
    ],
)
def test_reviewed_binding_rejects_incomplete_unrelated_or_stale(review_dispatch, mutation):
    tasks, pool, record, result, task, verdict = review_dispatch
    if mutation in {"failed", "running"}:
        task["status"] = mutation
    elif mutation == "unrelated":
        task["review_profile"] = "code"
    elif mutation == "model":
        task["model"] = "gpt-6.1-sol"
    elif mutation == "hash":
        task["result_sha256"] = "0" * 64
    elif mutation == "mcp":
        task["review_attempt"] = {}
    elif mutation == "prompt":
        Path(task["prompt_file"]).write_text("not the exact render")
        task["prompt_sha256"] = hashlib.sha256(Path(task["prompt_file"]).read_bytes()).hexdigest()
        task["review_contract"]["prompt_sha256"] = task["prompt_sha256"]
    elif mutation == "contract":
        task.pop("review_contract")
    elif mutation == "ledger":
        (tasks.parent / "review-receipts/review-test/attempt-test.jsonl").unlink()
    else:
        field = {"word": "word", "row": "row_sha256", "candidates": "candidates_sha256"}.get(mutation, mutation)
        if mutation == "verdict":
            verdict["verdict"] = "REJECT"
        else:
            verdict["subject"][field] = "changed"
        result.write_text(json.dumps(verdict))
        task["result_sha256"] = hashlib.sha256(result.read_bytes()).hexdigest()
    record.write_text(json.dumps(task))
    reason = {
        "failed": "review_not_done_or_unrelated", "running": "review_not_done_or_unrelated",
        "unrelated": "review_not_done_or_unrelated", "model": "review_family_invalid",
        "hash": "review_result_changed", "mcp": "review_sources_unproven", "ledger": "review_sources_unproven",
        "prompt": "review_prompt_unproven", "contract": "review_prompt_unproven",
    }.get(mutation, "review_subject_stale_or_unapproved")
    with pytest.raises(ValueError, match=f"^{reason}$"):
        bindings.reviewed_binding(WORD, pool, 1, 0, "review-test", tasks, "gpt-6.1-sol")


@pytest.mark.parametrize("command", ["select", "bind"])
def test_cli_help_exits(command, capsys):
    with pytest.raises(SystemExit) as result:
        sense_cli.main(["--help"], command=command)
    assert result.value.code == 0
    assert "Exit codes" in capsys.readouterr().out


@pytest.mark.parametrize("mode", ["dry", "write", "check", "stale_meaning", "missing_meanings"])
def test_select_cli_writes_and_checks_book_bindings(bound, monkeypatch, capsys, mode):
    root, api, _b = bound
    (root / "_words.yaml").write_text(yaml.safe_dump({"level": "a1", "words": [WORD]}))
    meanings = root / "meanings.jsonl"
    if mode != "missing_meanings":
        meanings.write_text(json.dumps(BOOK) + "\n")
    monkeypatch.setattr(sources, "Sources", lambda **kw: api)
    book, _decisions = sense_cli.select_store(
        {"level": "a1", "words": [WORD]},
        bindings.public_entries(a1_reference.INVENTORY_PATH),
        {BOOK["locator"]: BOOK},
        api,
    )
    if mode != "write":
        bindings.write(root / bindings.BINDINGS, "a1", book)
    if mode == "stale_meaning":
        bindings.write(root / bindings.BINDINGS, "a1", {"W-001": {**book["W-001"], "meaning": "OTHER"}})
    args = ["a1", "--evidence-dir", str(root), "--reference-meanings", str(meanings)]
    args += {"write": ["--write"], "dry": []}.get(mode, ["--check"])
    assert sense_cli.main(args) == int(mode in {"stale_meaning", "missing_meanings"})
    output = json.loads(capsys.readouterr().out)
    if mode == "stale_meaning":
        assert output == {"status": "failed", "reason": "reference_binding_reselection_failed"}
    elif mode == "missing_meanings":
        assert output == {"status": "failed", "reason": "reference_meanings_missing"}
    else:
        assert output["decisions"] == [{"word": "W-001", "match": "book", "locator": BOOK["locator"]}]
        assert bindings.load(root / bindings.BINDINGS, "a1") == book


@pytest.mark.parametrize("atom_index", [0, 1])
def test_bind_cli_candidate_list_and_review(bound, review_dispatch, monkeypatch, capsys, atom_index):
    from scripts.review.prompts.render import render_prompt

    root, api, _b = bound
    # The approving subject must match the API's complete current list.
    tasks, _pool, record, result, task, verdict = review_dispatch
    pool = bindings.candidate_list(WORD, api.gloss_rows([("synthetic", "noun")]).raw[("synthetic", "noun")])
    selected = next(c for c in pool if c["span"] == ("target" if atom_index == 0 else "goal"))
    verdict["subject"] = {"word": "W-001", "candidates_sha256": bindings.digest(pool), **selected}
    result.write_text(json.dumps(verdict))
    task["result_sha256"] = hashlib.sha256(result.read_bytes()).hexdigest()
    manifest_path = Path(task["options"]["review_attempt"])
    manifest = yaml.safe_load(manifest_path.read_text())
    packet_path = Path(task["review_contract"]["input_root"]) / manifest["inputs"]["candidates"]["path"]
    packet = json.loads(packet_path.read_text())
    packet.update(candidates=pool, candidates_sha256=bindings.digest(pool))
    packet_path.write_text(json.dumps(packet))
    manifest["inputs"]["candidates"]["sha256"] = hashlib.sha256(packet_path.read_bytes()).hexdigest()
    manifest_path.write_text(yaml.safe_dump(manifest))
    _, prompt_sha, _ = render_prompt(manifest_path, repo_root=Path(task["review_contract"]["input_root"]),
                                     output_path=Path(task["prompt_file"]), review_id="review-test",
                                     attempt_id="attempt-test", review_access="isolated")
    task["prompt_sha256"] = task["review_contract"]["prompt_sha256"] = prompt_sha
    task["review_attempt"]["manifest_sha256"] = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    receipt_path = tasks.parent / "review-receipts/review-test/attempt-test.jsonl"
    receipts = ledger.records(receipt_path)
    receipt_path.unlink()
    receipt_path.with_name(receipt_path.name + ".sha256").unlink()
    for receipt in receipts:
        ledger.append(receipt_path, **task["review_attempt"], **{
            k: receipt[k] for k in ("tool", "server_version", "arguments", "snapshots", "status", "result")
        })
    record.write_text(json.dumps(task))
    (root / "_words.yaml").write_text(yaml.safe_dump({"level": "a1", "words": [WORD]}))
    monkeypatch.setattr(sources, "Sources", lambda **kw: api)
    monkeypatch.setattr(sense_cli, "tasks_dir", lambda: tasks)
    args = ["a1", "--evidence-dir", str(root), "--word", "W-001"]
    assert sense_cli.main([*args, "--candidates"], command="bind") == 0
    assert json.loads(capsys.readouterr().out) == {
        "word": WORD["id"], "lemma": WORD["lemma"], "pos": WORD["pos"],
        "candidates_sha256": bindings.digest(pool), "candidates": pool,
    }
    assert (
        sense_cli.main(
            [
                *args,
                "--row-id",
                "2",
                "--span-index",
                "1",
                "--atom-index",
                str(atom_index),
                "--review-task",
                "review-test",
                "--author-model",
                "gpt-6.1-sol",
            ],
            command="bind",
        )
        == 0
    )
    assert bindings.load(root / bindings.BINDINGS, "a1")["W-001"]["method"] == "reviewed.v1"
    meanings = root / "meanings.jsonl"
    meanings.write_text(json.dumps(BOOK) + "\n")
    assert sense_cli.main(["a1", "--evidence-dir", str(root), "--reference-meanings", str(meanings), "--check"]) == 0


def test_extraction_and_proof_private_modes_synthetic_document(tmp_path, monkeypatch, capsys):
    lexical_line = line(span("alpha", "Arial-BoldMT"), span(", ч., "), span("target", "Arial-ItalicMT"))
    repeated_line = line(
        span("alpha", "Arial-BoldMT", y=120), span(", ч., ", y=120), span("other", "Arial-ItalicMT", y=120), y=120
    )
    appendix_left = line(span("аа", "Arial-BoldMT", 10, x=80, y=400), y=400)
    appendix_left["bbox"] = [80, 400, 100, 410]
    appendix_right = {"bbox": [280, 400, 320, 410], "spans": [span("бб", "Arial-BoldMT", 10, x=280, y=400)]}
    appendix_meaning = {"bbox": [480, 400, 530, 410], "spans": [span("target", "Arial-ItalicMT", 10, x=480, y=400)]}

    class Page:
        def __init__(self, index):
            self.index = index

        def get_text(self, mode):
            lines = (
                [lexical_line, repeated_line]
                if self.index == 199
                else [appendix_left, appendix_right, appendix_meaning]
                if self.index == 216
                else []
            )
            return {"blocks": [{"lines": lines}]}

    class Document:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def __getitem__(self, index):
            return Page(index)

    monkeypatch.setattr(extractor.pymupdf, "open", lambda _: Document())
    public = [
        extractor.headword_fields("alpha", "noun", 200),
        extractor.headword_fields("alpha", "noun", 200),
        extractor.headword_fields("аа", "verb", 217, "vp-001"),
        extractor.headword_fields("бб", "verb", 217, "vp-001"),
    ]
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump({"sources": [{"headwords": public}]}))
    output = tmp_path / "private.jsonl"
    args = ["--pdf", str(tmp_path / "fake.pdf"), "--inventory", str(inventory)]
    assert extractor.main([*args, "--private-meanings", str(output)]) == 0
    assert proof.main([*args, "--meanings", str(output)]) == 0
    report = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert report["actual_entries"] == 4 and report["unexplained_differences"] == 0
    rows = [json.loads(l) for l in output.read_text().splitlines()]
    rows[0]["meaning"], rows[1]["meaning"] = rows[1]["meaning"], rows[0]["meaning"]
    output.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert proof.main([*args, "--meanings", str(output)]) == 1
    swapped = json.loads(capsys.readouterr().out)
    assert swapped["unexplained_differences"] == 0 and len(swapped["mismatch_locators"]) == 2
    rows[0]["meaning"], rows[1]["meaning"] = rows[1]["meaning"], rows[0]["meaning"]
    rows[0]["meaning"] = "wrong"
    output.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert proof.main([*args, "--meanings", str(output)]) == 1
    assert "wrong" not in capsys.readouterr().out


def test_cli_does_not_echo_untrusted_exception_text(bound, monkeypatch, capsys):
    root, _api, _b = bound
    monkeypatch.setattr(Path, "read_text", lambda *a, **k: (_ for _ in ()).throw(ValueError("privateword")))
    assert sense_cli.main(["a1", "--evidence-dir", str(root), "--reference-meanings", "meanings"]) == 1
    assert "privateword" not in capsys.readouterr().out


def test_private_output_symlink_leaf_cannot_write_inside_git(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    outside = tmp_path / "private.jsonl"
    link = repo / "private.jsonl"
    link.symlink_to(outside)
    with pytest.raises(ValueError, match="inside_repository"):
        extractor.write_private(link, [BOOK], repo)
    assert not outside.exists()


@pytest.mark.parametrize(
    "mutation", ["unqualified", "author_missing", "cursor_unknown", "unrelated_sources", "unavailable_sources"]
)
def test_review_role_author_and_sources_provenance_rejected(review_dispatch, mutation):
    tasks, pool, record, _result, task, _verdict = review_dispatch
    if mutation == "unqualified":
        task["model"] = "claude-sonnet-5-5"
    elif mutation == "author_missing":
        task.pop("review_author_model")
    elif mutation == "cursor_unknown":
        task["agent"] = "cursor"
    elif mutation == "unrelated_sources":
        other = {**WORD, "lemma": "unrelated"}
        with pytest.raises(ValueError, match="review_subject_stale_or_unapproved"):
            bindings.reviewed_binding(other, pool, 1, 0, "review-test", tasks, "gpt-6.1-sol")
        return
    else:
        attempt = {**task["review_attempt"], "attempt_id": "unavailable"}
        task["review_attempt"] = attempt
        ledger_path = tasks.parent / "review-receipts/review-test/unavailable.jsonl"
        ledger.append(
            ledger_path,
            review_id="review-test",
            attempt_id="unavailable",
            manifest_sha256="a" * 64,
            tool="verify_words",
            server_version="fixture",
            arguments={"words": ["synthetic"]},
            snapshots={},
            status="ok",
            result='{"status":"unavailable"}',
        )
    record.write_text(json.dumps(task))
    with pytest.raises(ValueError):
        bindings.reviewed_binding(WORD, pool, 1, 0, "review-test", tasks, "gpt-6.1-sol")


@pytest.mark.parametrize("change", ["keep", "invalidate", "unbind"])
def test_partial_build_revalidates_carried_reference_gloss(bound, monkeypatch, synthetic_vesum, change):
    root, api, b = bound
    with sqlite3.connect(synthetic_vesum) as db:
        db.execute(
            "INSERT INTO forms_all VALUES (?,?,?,?,?,?,?,?)",
            (5, 50, "outsider", "outsider", "noun", "noun:inanim:f:v_naz", "", "synthetic"),
        )
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "t" * 64},
        },
    )
    req = root / "request.yaml"
    req.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {"lemma": "synthetic", "pos": "noun", "want": "new", "entry": {"source": "vesum", "entry_id": 10}}
                ],
            }
        )
    )
    if change == "unbind":
        # A reference member that was never bound is carried with its plain gloss.
        bindings.write(root / bindings.BINDINGS, "a1", {})
    words.build_words("a1", req, evidence_dir=root, sources_instance=api, mcp_commit="a" * 40)
    # The second request owns another word, so the existing gloss must be rechecked.
    if change == "invalidate":
        bindings.write(root / bindings.BINDINGS, "a1", {"W-001": {**b, "span_index": 0}})
    req.write_text(
        yaml.safe_dump(
            {"request_schema": 1, "level": "a1", "words": [{"lemma": "outsider", "pos": "noun", "want": "new"}]}
        )
    )
    result = words.build_words("a1", req, evidence_dir=root, sources_instance=api, mcp_commit="a" * 40)
    carried = next(w for w in result["store"]["words"] if w["id"] == "W-001")
    if change == "invalidate":
        assert "gloss_en" not in carried and "gloss_ref" not in carried
        assert any(d["word_id"] == "W-001" and d["reason"] == "reference_binding_invalid" for d in result["unglossed"])
    elif change == "unbind":
        # The unbound member takes the plain first meaning; no empty basis/ref fields (#9543).
        assert carried["gloss_en"] == "first translation"
        assert carried["gloss_ref"]["id"] == 1 and "span" not in carried["gloss_ref"]
        assert "gloss_basis" not in carried
    else:
        assert carried["gloss_en"] == carried["gloss_ref"]["span"] == b["span"]


@pytest.mark.parametrize(
    "dictionary,meaning,display,index",
    [
        ("stadium (venue where sporting events are held)", "stadium", "stadium", 0),
        ("egg (an oval object laid by a bird)", "egg", "egg", 0),
        ("fox (Vulpes)", "fox", "fox", 0),
        ("page (one side of a leaf of a book)", "page", "page", 0),
        ("(possessive) our, ours", "our", "our", 0),
        ("(possessive) our, ours", "ours", "ours", 0),
        ("to go (transitive)", "go", "to go", 0),
        ("Target / Goal (an intended destination)", "goal", "Goal", 1),
        ("target (countable), goal", "goal", "goal", 0),
    ],
)
def test_definition_grammar_and_exact_source_atom(dictionary, meaning, display, index):
    word = {**WORD, "pos": "verb"} if dictionary.startswith("to ") else WORD
    result = matcher.select(word, [row([dictionary], pos=word["pos"])], meaning)
    assert result.gloss == result.ref["span"] == display
    assert result.ref["atom_index"] == index
    assert display in dictionary


@pytest.mark.parametrize("label", sorted(matcher.GRAMMATICAL_ANNOTATIONS))
@pytest.mark.parametrize("shape", ["({label}) target, goal", "target ({label}), goal", "target / goal ({label})"])
def test_grammatical_labels_ignored_at_every_position(label, shape):
    text = shape.format(label=label)
    assert matcher.select(WORD, [row([text])], "target").gloss == "target"
    assert matcher.select(WORD, [row([text])], "goal").gloss == "goal"


@pytest.mark.parametrize("labels", [matcher.RESTRICTING_LABELS, matcher.TOPIC_LABELS])
def test_closed_restricting_and_domain_labels_require_reference_label(labels):
    for label, canonical in labels.items():
        for text in (f"({label}) target", f"target ({label})", f"target (({label}) an intended destination)"):
            assert matcher.select(WORD, [row([text])], "target").reason == "reference_no_match"
            selected = matcher.select(WORD, [row([text])], f"target ({canonical})")
            assert selected.gloss == "target", (label, text)
            assert selected.candidates[0]["labels"] == (canonical,)


@pytest.mark.parametrize(
    "dictionary,meaning",
    [
        ("(historical) circus (in ancient Rome)", "circus"),
        ("venom ((figurative) malice)", "malice"),
        ("venom ((figurative) malice)", "venom"),
        ("(mechanics) tooth (of a gear)", "tooth"),
        ("(historical) target, goal (old usage)", "target"),
        ("(historical) target, goal (old usage)", "goal"),
        ("(historical) target; goal (old usage)", "goal"),
        ("target / goal (mechanical)", "target"),
        ("target (anatomical)", "target (mechanical)"),
        ("billion (short scale)", "billion"),
        ("billion (long scale)", "billion (short scale)"),
        ("target (sports)", "target (music)"),
    ],
)
def test_driver_observed_restrictions_cannot_escape_group(dictionary, meaning):
    assert matcher.select(WORD, [row([dictionary])], meaning).reason == "reference_no_match"


def test_unrestricted_definition_wins_over_historical_circus():
    result = matcher.select(
        WORD, [row(["(historical) circus (in ancient Rome)", "circus (company that performs acrobatics)"])], "circus"
    )
    assert result.gloss == "circus"
    assert result.ref["span_index"] == 1
    assert result.candidates[0]["definitions"] == ("company that performs acrobatics",)


@pytest.mark.parametrize(
    "text",
    [
        "(unknown label) target",
        "(possessive, invented-label) target",
        "target (rare, invented-label)",
        "target ((rare, invented-label) a destination)",
        "target ((unknown label) a destination)",
    ],
)
def test_unknown_labels_excluded_and_counted(text):
    report = {}
    assert matcher.candidates(WORD, [row([text])], report=report) == []
    assert report == {"unknown_label_spans": 1}
    assert matcher.select(WORD, [row([text])], "target").reason == "reference_no_match"


@pytest.mark.parametrize(
    "text", ["target (one), goal (two)", "target (historical), goal", "target (broken", "((rare) target"]
)
def test_uncertain_scope_is_not_split(text):
    assert matcher.atoms(text, "noun") == ()
    assert not matcher.candidates(WORD, [row([text])])


def test_atom_provenance_rederived_and_missing_index_refused():
    dictionary = row(["target / Goal (an intended destination)"])
    result = matcher.select(WORD, [dictionary], "goal")
    b = bindings.reference_binding(WORD, result.ref, BOOK)
    context = bindings.Context("a1", {"W-001": b}, [{"lemma": "synthetic", "locator": b["locator"]}])
    assert context.select(WORD, [dictionary], None).gloss == "Goal"
    b["atom_index"] = 0
    assert context.select(WORD, [dictionary], None).reason == "reference_binding_invalid"
    b.pop("atom_index")
    assert context.select(WORD, [dictionary], None).reason == "reference_binding_invalid"


def test_definitions_are_evidence_but_same_display_and_labels_collapse():
    result = matcher.select(
        WORD, [row(["target (first definition)"], 7), row(["target (second definition)"], 3)], "target"
    )
    assert result.ref["id"] == 3
    assert result.gloss == "target"
    assert result.candidates[0]["definitions"] == ("second definition",)
    assert matcher.select(WORD, [row(["Target", "target"])], "target").reason == "reference_ambiguous"


def test_atoms_only_split_documented_separators():
    assert matcher.source_atoms("target / goal, aim; object") == ("target", "goal", "aim", "object")
    assert matcher.atoms("target or goal", "noun") == ("target or goal",)
    assert matcher.select(WORD, [row(["target or goal"])], "target").reason == "reference_no_match"


def test_row_parsing_invalid_and_non_string_entries():
    assert matcher.row_spans(row("not-json")) == []
    assert matcher.row_spans({"translations": "bad JSON"}) == []
    assert matcher.row_spans(row([None, "target"])) == [("target", "target")]
    assert matcher.classify("(rare)").reason == "uncertain_scope"


def test_unreadable_book_meaning_takes_the_plain_first_meaning(bound):
    _root, api, _b = bound
    book = {BOOK["locator"]: {**BOOK, "meaning": "(unknown label) target"}}
    selected, decisions = sense_cli.select_store(
        {"level": "a1", "words": [WORD]}, bindings.public_entries(a1_reference.INVENTORY_PATH), book, api
    )
    assert (selected, decisions) == ({}, [{"word": "W-001", "reason": "reference_no_gloss"}])


@pytest.mark.parametrize(
    "label",
    [
        "familiar",
        "childish",
        "endearing",
        "endearment",
        "proscribed",
        "jocular",
        "technical",
        "colloq",
        "colloquial",
        "colloquially",
        "obsolescent",
        "uncommon",
        "rude",
        "taboo",
        "polite",
        "non standard",
        "figuratively",
        "archaically",
        "dialectally",
    ],
)
def test_shared_register_vocabulary_restricts_reference_selection(label):
    assert sources._REGISTER_LABEL.fullmatch(label)
    assert sources._register_note(label)
    assert matcher.select(WORD, [row([f"target ({label} address)"])], "target").reason == "reference_no_match"
    assert matcher.select(WORD, [row([f"target ({label})"])], f"target ({label})").gloss == "target"


@pytest.mark.parametrize("label", sorted(matcher.TOPIC_LABELS))
def test_topic_colon_prefix_must_match_reference_labels(label):
    assert matcher.select(WORD, [row([f"{label}: target"])], "target").reason == "reference_no_match"
    result = matcher.select(WORD, [row([f"{label}: target"])], f"target ({label})")
    assert result.gloss == "target"
    assert matcher.classify("unknown-topic: target").reason == "unknown_label"


@pytest.mark.parametrize("label", [*sorted(matcher.TOPIC_LABELS), "unknown-topic"])
@pytest.mark.parametrize("prefix", [False, True])
def test_topic_senses_compete_but_cannot_be_selected_bare(label, prefix):
    labelled = f"{label}: target" if prefix else f"target ({label})"
    result = matcher.select(WORD, [row([labelled, "target (an unrelated definition)"])], "target")
    expected = "reference_ambiguous" if label != "unknown-topic" or prefix else None
    assert result.reason == expected
    alone = matcher.select(WORD, [row([labelled])], "target")
    assert alone.reason == (None if label == "unknown-topic" and not prefix else "reference_no_match")
    if label == "unknown-topic" and prefix:
        assert matcher.candidates(WORD, [row([labelled])]) == []


@pytest.mark.parametrize("label", sorted(set(matcher.RESTRICTING_LABELS.values()) - set(matcher.TOPIC_LABELS.values())))
def test_register_mismatch_does_not_compete(label):
    assert matcher.select(WORD, [row([f"target ({label})", "target"])], "target").gloss == "target"
    assert matcher.select(WORD, [row([f"anatomy: target ({label})", "target"])], "target").gloss == "target"
    assert matcher.select(WORD, [row([f"{label}: target", "target"])], "target").gloss == "target"


@pytest.mark.parametrize("label", ["ukraine", "us", "uk"])
def test_region_names_only_restrict_whole_edge_or_nested_labels(label):
    assert matcher.classify(f"target (capital city of {label})").labels == ()
    assert matcher.select(WORD, [row([f"target (capital city of {label})"])], "target").gloss == "target"
    for text in (f"({label}) target", f"target ({label})", f"target (({label}) a destination)"):
        assert matcher.select(WORD, [row([text])], "target").reason == "reference_no_match"
        assert matcher.select(WORD, [row([text])], f"target ({label})").gloss == "target"


@pytest.mark.parametrize("second", [False, True])
def test_multiple_book_entries_first_equal_candidate_wins(bound, second):
    _root, api, _b = bound
    entry = {"lemma": "synthetic", "stressed": "synthetic", "pos": "noun"}
    inventory = [{**entry, "locator": str(i)} for i in range(2)]
    meanings = ("absent", "unrelated") if second else ("absent", "missing")
    book = {str(i): {"locator": str(i), "printed_label": "synthetic", "meaning": m} for i, m in enumerate(meanings)}
    selected, decisions = sense_cli.select_store({"level": "a1", "words": [WORD]}, inventory, book, api)
    if second:
        assert decisions == [{"word": "W-001", "match": "dictionary", "locator": "1"}]
        assert selected["W-001"]["gloss"] == "unrelated"
    else:
        # No meaning equals a candidate: the first entry's own meaning is the gloss.
        assert decisions == [{"word": "W-001", "match": "book", "locator": "0"}]
        assert selected["W-001"]["gloss"] == "absent"


@pytest.fixture
def book_bound(bound):
    """The committed ohoiko_reference binding for the synthetic member (her own gloss, no equal candidate)."""
    root, api, _b = bound
    selected, _decisions = sense_cli.select_store(
        {"level": "a1", "words": [WORD]},
        bindings.public_entries(a1_reference.INVENTORY_PATH),
        {BOOK["locator"]: BOOK},
        api,
    )
    bindings.write(root / bindings.BINDINGS, "a1", selected)
    return root, api, selected["W-001"]


def test_book_binding_records_basis_and_public_locator(book_bound):
    root, api, binding = book_bound
    pool = api.gloss_rows([("synthetic", "noun")]).raw[("synthetic", "noun")]
    context = bindings.Context.read("a1", root)
    result = context.select(WORD, pool, None)
    assert (result.gloss, result.source, result.ref) == ("TARGET", "ohoiko_reference", None)
    assert result.basis == {
        "method": "ohoiko_reference",
        "binding": "_sense_bindings.yaml#W-001",
        "locator": binding["locator"],
    }
    # The request's meaning and the note's lead precede the book; then no basis is recorded.
    for word in ({**WORD, "meaning": "goal"}, {**WORD, "note": "Unrelated: synthetic"}):
        first = context.select(word, pool, None)
        assert first.basis is None and first.gloss in {"goal", "unrelated"}
    # A locator outside the lemma's printed entries, or another credit, is a stale binding.
    for stale in ({"locator": "p999 other#1"}, {"credit": "Someone else, Another book"}):
        bindings.write(root / bindings.BINDINGS, "a1", {"W-001": {**binding, **stale}})
        assert bindings.Context.read("a1", root).select(WORD, pool, None).reason == "reference_binding_invalid"


def test_book_binding_whose_meaning_the_book_does_not_print_fails(book_bound, tmp_path):
    """Defect class: a wrong Ohoiko gloss passes.

    A book binding records the meaning it was chosen from; when that recorded meaning differs
    from the book's extracted meaning at its locator, or the gloss, match or locator is not what
    the book's meanings select, the book check must fail, not pass.
    """
    _root, api, binding = book_bound
    meanings = tmp_path / "meanings.jsonl"
    meanings.write_text(json.dumps(BOOK) + "\n")
    inventory = bindings.public_entries(a1_reference.INVENTORY_PATH)
    proof = bindings.LocalProof("a1", inventory, meanings, lambda: tmp_path)
    assert binding["meaning"] == BOOK["meaning"]
    assert proof.check(WORD, binding, api) is True
    assert proof.check(WORD, {**binding, "meaning": "a different meaning"}, api) is False
    # The right meaning beside a gloss the book does not select is still a wrong Ohoiko gloss.
    for wrong in ({"gloss": "goal"}, {"gloss": "goal", "match": "dictionary"}, {"match": "dictionary"}):
        assert proof.check(WORD, {**binding, **wrong}, api) is False, wrong


def test_book_choice_verbs_ulif_pins_and_pos_compatibility():
    verb = {"id": "W-002", "lemma": "synthetic", "pos": "verb"}
    rows = [row(["act (to perform a role)", "to play a musical instrument"], pos="verb")]
    assert bindings.book_choice(verb, rows, None, ["to sing"]) == ({"gloss": "to sing", "match": "book"}, 0)
    assert bindings.book_choice(verb, rows, None, ["to sing", "to act"]) == (
        {"gloss": "to act", "match": "dictionary"},
        1,
    )
    pinned = {"lemma": "замок", "pos": "noun", "ulif": {"key": ["замо́к", 2]}}
    homonyms = [row(["castle"], 1, word="за́мок"), row(["lock"], 2, word="замо́к")]
    assert bindings.book_choice(pinned, homonyms, None, ["castle"]) is None
    assert bindings.book_choice(pinned, homonyms, None, ["lock"]) == ({"gloss": "lock", "match": "dictionary"}, 0)
    assert bindings.book_choice(WORD, [], None, []) is None
    assert bindings.printed_headword("лише́.") == "лише"
    assert bindings.compatible_pos("adv", "part") and bindings.compatible_pos("unlabelled", "noun")
    assert not bindings.compatible_pos("verb", "noun") and not bindings.compatible_pos("adv", "noun")


def test_book_binding_and_store_schema_shapes(book_bound):
    root, _api, binding = book_bound
    schema = json.loads((Path(bindings.ROOT) / "schemas/evidence-sense-bindings-v1.schema.json").read_text())
    from jsonschema import Draft202012Validator

    check = Draft202012Validator(schema)
    document = yaml.safe_load((root / bindings.BINDINGS).read_text())
    assert not list(check.iter_errors(document))
    for mutated in (
        {**binding, "id": 1},
        {k: v for k, v in binding.items() if k != "locator"},
        {k: v for k, v in binding.items() if k != "meaning"},
        {k: v for k, v in binding.items() if k != "credit"},
        {**binding, "commitment": "0" * 64},
        {**binding, "match": "x"},
    ):
        assert list(check.iter_errors({**document, "bindings": [mutated]}))
    words_schema = json.loads((Path(bindings.ROOT) / "schemas/evidence-words-v1.schema.json").read_text())
    word_check = Draft202012Validator({**words_schema["$defs"]["word"], "$defs": words_schema["$defs"]})
    base = {"id": "W-001", "lemma": "synthetic", "pos": "noun", "entry": "unresolved", "ulif": "pending", "forms": []}
    base["candidates"] = []
    book = {
        **base,
        "gloss_en": "TARGET",
        "gloss_source": "ohoiko_reference",
        "gloss_basis": {"method": "ohoiko_reference", "binding": "_sense_bindings.yaml#W-001", "locator": "p1#1"},
    }
    meaning = {**base, "meaning": "near", "gloss_en": "near", "gloss_source": "request_meaning"}
    assert not list(word_check.iter_errors(book)) and not list(word_check.iter_errors(meaning))
    assert list(word_check.iter_errors({**book, "gloss_basis": {**book["gloss_basis"], "locator": None}}))
    assert list(word_check.iter_errors({k: v for k, v in meaning.items() if k != "meaning"}))
    assert list(
        word_check.iter_errors({**base, "gloss_basis": {"method": "reviewed.v1", "binding": "x", "locator": "p1"}})
    )
