"""A built lesson for the mechanical planter, using the existing engine fixtures."""

from pathlib import Path

from scripts.build.fresh import assemble, manifest, runner
from scripts.build.fresh.cli import _compute_input_hashes
from scripts.curriculum.evidence import lesson_lock, lock
from scripts.curriculum.learner_state.planned import planned_state
from tests.build.test_fresh_assemble import seed_publication_registry
from tests.build.test_fresh_e3b2 import _fixture as manifest_fixture
from tests.build.test_fresh_runner import _complete_a1_choice_fixture, _FixtureSources
from tests.build.test_fresh_runner import _fixture as draft_fixture
from tests.curriculum.resolver.evidence_helpers import receipt_source_paths
from tests.review.seeds.test_manifest import _state_at

LEVEL = "a1"
SLUG = "fixture-module"
STATE = Path(f"curriculum/l2-uk-en/evidence/{LEVEL}/_state/{SLUG}")
PAGE = Path(f"site/src/content/docs/{LEVEL}/{SLUG}/1.mdx")
run_lesson = runner.run_lesson


def build_lesson(tmp_path, monkeypatch, *, with_order=False):
    from scripts.review.seeds import plant

    source = tmp_path / "source"
    seeded = tmp_path / ".worktrees/dispatch/test/copy"
    _, _, plans, evidence, state, pages = manifest_fixture(source)
    draft, plan, pack, words = draft_fixture()
    plan.update(module=SLUG, slug=SLUG)
    pack["module"] = draft["lesson"]["module"] = f"{LEVEL}/{SLUG}"
    entry = plan["lessons"][0]
    entry["activities"] = [
        {"id": "a1", "type": "quiz", "placement": "inline", "focus": "Identify the word in the quote"},
    ]
    entry["steps"][0]["practice"] = ["a1"]
    draft["steps"][0]["blocks"].append({"kind": "activity", "ref": "a1"})
    draft["activities"] = [
        {
            "id": "a1",
            "instruction": "Read the quote.",
            "items": [
                {
                    "question": "What does the quote contain?",
                    "options": ["One word", "Two words"],
                    "correct": 0,
                    "answer": "One word",
                    "explanation": "Count the words in the quote.",
                    "option_why": ["The quote contains a single word.", "There is only one word in the quote."],
                }
            ],
        },
    ]
    _complete_a1_choice_fixture(draft, plan, pack, words)
    entry["steps"][0]["evidence"].remove("W-1")
    draft["steps"][0]["blocks"][0]["explains"] = ["T-1"]
    if with_order:
        entry["activities"].append({"id": "a2", "type": "order", "placement": "inline", "focus": "Sort the steps"})
        entry["steps"][0]["practice"].append("a2")
        draft["steps"][0]["blocks"].append({"kind": "activity", "ref": "a2"})
        draft["activities"].append(
            {
                "id": "a2",
                "instruction": "Put the steps in order.",
                "items": ["Check your answer.", "Read the sentence."],
                "correct_order": [1, 0],
                "explanation": "Read the sentence before checking your answer.",
            }
        )
    (plans / f"{SLUG}.yaml").write_bytes(lock.yaml_bytes(plan))
    lock.write(evidence / f"{SLUG}.yaml", lock.yaml_bytes(pack))
    lock.write(evidence / "_words.yaml", lock.yaml_bytes(words))
    record = words["words"][0]
    (evidence / "_base.request.yaml").write_bytes(
        lock.yaml_bytes({"words": [{"lemma": record["lemma"], "pos": record["pos"]}]})
    )
    lesson_lock.write_lesson_lock(LEVEL, SLUG, repo_root=source)
    planned = planned_state(LEVEL, 1, 1, plans_dir=plans, evidence_dir=evidence)
    inputs = _compute_input_hashes(lesson_lock.resolve_paths(LEVEL, SLUG, repo_root=source), 1, planned)
    draft["inputs"].update(inputs, style_card_sha256=manifest.sha256(source / "docs/style-cards/a1.md"))
    (state / "lesson-1.writer.yaml").write_text("model: gpt-6.2-sol\n", encoding="ascii")
    (state / "lesson-1.draft.yaml").write_bytes(lock.yaml_bytes(draft))

    _, vesum = receipt_source_paths(tmp_path)
    monkeypatch.setenv("VESUM_DB_PATH", str(vesum))

    def fixture_run(*args, **kwargs):
        return run_lesson(
            *args,
            **kwargs,
            sources=_FixtureSources(),
            render_check=lambda level, slug, **kw: assemble.check_11_render(
                level, slug, **{**kw, "astro_build": False}
            ),
        )

    monkeypatch.setattr(runner, "run_lesson", fixture_run)

    report = runner.run_lesson(
        LEVEL,
        SLUG,
        1,
        draft=draft,
        plan=plan,
        pack=pack,
        words=words,
        repo_root=source,
        state_dir=state,
        plans_dir=plans,
        evidence_dir=evidence,
        site_dir=pages,
        expected_inputs=draft["inputs"],
    )
    assert report["manifest_sha256"], report
    seeded.mkdir(parents=True)
    (seeded / ".git").write_text("gitdir: ../../../../git-worktree\n", encoding="ascii")
    monkeypatch.setattr(plant, "REPO_ROOT", seeded)
    monkeypatch.setattr(plant, "main_checkout_root", lambda root: tmp_path)
    seed_publication_registry(seeded)
    for path in (source / "schemas").glob("*.json"):
        dest = seeded / "schemas" / path.name
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(path.read_bytes())
    _state_at(monkeypatch, tmp_path)
    return source, seeded
