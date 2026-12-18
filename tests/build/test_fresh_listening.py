"""A1 media-backed choices: admission, key mutations, and rendered pack URLs."""

from __future__ import annotations

import copy
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from scripts.build.fresh import assemble, runner
from scripts.build.fresh.draft_schema import validate_draft
from scripts.build.fresh.listening import model_target, printed_listening_target, scored_listening_urls
from scripts.curriculum.evidence import lesson_lock
from scripts.curriculum.resolver.inputs import Allowlist
from scripts.generate_mdx.resources import format_resources_for_mdx
from tests.build.test_fresh_assemble import (
    make_draft,
    make_pack,
    make_plan,
    make_plan_lesson,
    make_text_record,
    make_video_record,
    make_word_record,
    make_words_store,
    seed_publication_registry,
)
from tests.build.test_fresh_runner import _fixture, _run_contract
from tests.curriculum.resolver.evidence_helpers import receipt_sources  # noqa: F401


def _listening_fixture(*, letter: bool = False):
    draft, plan, pack, words = _fixture()
    value, target = ("Д", "Д") if letter else ("слово", "W-1")
    pack["videos"] = [
        make_video_record(
            1,
            "https://www.youtube.com/watch?v=g4Bh-lqzd48",
            "Ukrainian Lessons Podcast",
            use=f"Pronunciation model for {value} before its rows.",
        )
    ]
    pack["videos"][0]["models"] = {
        "letters": [value] if letter else [],
        "words": [] if letter else [target],
        "segment": None,
    }
    lesson = plan["lessons"][0]
    lesson["videos"] = [{"evidence": "V-1", "use": "Listen before choosing."}]
    lesson["steps"][0]["evidence"].append("V-1")
    lesson["steps"][0]["practice"] = ["a1"]
    lesson["activities"] = [{"id": "a1", "type": "quiz", "placement": "inline", "focus": "Listen and choose."}]
    draft["steps"][0]["blocks"] += [{"kind": "video", "ref": "V-1"}, {"kind": "activity", "ref": "a1"}]
    if letter:
        pack["texts"] = [make_text_record(1, "Бачу Д, д. Чую [д].")]
        lesson["steps"][0]["evidence"].append("T-1")
        draft["steps"][0]["blocks"][0]["explains"].append("T-1")
        lesson["inventory"]["phonetics"] = {"letters": ["Д", "З", "Б"], "sounds": []}
        options = ["Д", "З", "Б"]
    else:
        other = make_word_record(2, "книга", gloss_en="book")
        words["words"].append(other)
        lesson["inventory"]["vocabulary"]["core"].append(
            {"lemma": other["lemma"], "evidence": other["id"], "forms": [other["forms"][0]["tags"]]}
        )
        draft["steps"][0]["blocks"][0]["text"] += "книга"
        options = ["слово", "книга"]
    item = {
        "kind": "listening",
        "question": "Listen, then choose.",
        "options": options,
        "correct": 0,
        "target_record": target,
        "host": {"kind": "video", "ref": "V-1"},
        "explanation": "Choose the printed model you heard.",
        "option_why": ["This matches the model.", *["This differs from the model."] * (len(options) - 1)],
    }
    if not letter:
        item["option_records"] = ["W-1", "W-2"]
    draft["activities"] = [{"id": "a1", "instruction": "Listen and choose.", "items": [item]}]
    return draft, plan, pack, words


def _check(tmp_path, fixture):
    draft, plan, pack, words = fixture
    lesson = plan["lessons"][0]
    allowlist = Allowlist.from_records(
        words["words"], letters=set(lesson["inventory"].get("phonetics", {}).get("letters", []))
    )
    return runner.check_7_a1_choices(
        draft,
        lesson,
        words,
        SimpleNamespace(tokens=[]),
        state_dir=tmp_path,
        lesson_n=1,
        pack=pack,
        allowlist=allowlist,
        vesum_lookup=lambda forms: {form: [] for form in forms},
    )


@pytest.mark.parametrize("letter", [False, True])
def test_listening_word_and_primer_letter_are_admitted(tmp_path, letter):
    fixture = _listening_fixture(letter=letter)
    draft = fixture[0]
    assert not validate_draft(draft, "a1", activity_types={"a1": "quiz"})
    assert _check(tmp_path, fixture)["status"] == "passed"


@pytest.mark.parametrize("letter", [False, True])
@pytest.mark.parametrize("declaration", ["absent", "target", "wrong_target"])
def test_listening_admission_requires_target_model(tmp_path, letter, declaration):
    """Every scored binding needs its target declared by its host, regardless of pack prose."""
    fixture = _listening_fixture(letter=letter)
    draft, _, pack, _ = fixture
    video = pack["videos"][0]
    video["use"] = "Arbitrary source prose: never a model declaration."
    if declaration == "absent":
        video.pop("models")
    elif declaration == "wrong_target":
        video["models"] = {"letters": ["З"] if letter else [], "words": [] if letter else ["W-2"], "segment": None}
    assert not validate_draft(draft, "a1", activity_types={"a1": "quiz"})
    result = _check(tmp_path, fixture)
    if declaration == "target":
        assert result["status"] == "passed", result
    else:
        assert result["status"] == "failed", result
        expected = "listening_model_undeclared" if declaration == "absent" else "listening_model_unverified"
        assert (result["code"], result["layer"]) == (expected, "pack")


@pytest.mark.parametrize("letter", [False, True])
def test_listening_ignores_free_text_when_models_are_declared(tmp_path, letter):
    fixture = _listening_fixture(letter=letter)
    fixture[2]["videos"][0]["use"] = "An arbitrary description with no model prefix."
    fixture[2]["texts"] = []
    assert _check(tmp_path, fixture)["status"] == "passed"


@pytest.mark.parametrize(
    ("target", "distractor"),
    [
        ("щ", "ш"),
        ("щ", "ч"),
        ("я", "й"),
        ("я", "а"),
        ("ю", "й"),
        ("ю", "у"),
        ("є", "й"),
        ("є", "е"),
        ("ї", "й"),
        ("ї", "і"),
    ],
)
def test_listening_refuses_contained_sound_distractors(tmp_path, target, distractor):
    fixture = _listening_fixture(letter=True)
    draft, plan, pack, _ = fixture
    item = draft["activities"][0]["items"][0]
    item.update(target_record=target.upper(), options=[target.upper(), distractor, "б"])
    plan["lessons"][0]["inventory"]["phonetics"]["letters"] = [target, distractor, "б"]
    pack["videos"][0]["models"]["letters"] = [target]
    assert not validate_draft(draft, "a1", activity_types={"a1": "quiz"})
    result = _check(tmp_path, fixture)
    assert (result["code"], result["layer"]) == ("listening_key_not_unique", "writer")


@pytest.mark.parametrize(("target", "options"), [("дж", ["дж", "д", "ж"]), ("дз", ["дз", "д", "з"])])
def test_listening_digraphs_are_single_sounds(tmp_path, target, options):
    fixture = _listening_fixture(letter=True)
    draft, plan, pack, _ = fixture
    draft["activities"][0]["items"][0].update(target_record=target, options=options)
    plan["lessons"][0]["inventory"]["phonetics"]["letters"] = options
    pack["videos"][0]["models"]["letters"] = [target]
    assert not validate_draft(draft, "a1", activity_types={"a1": "quiz"})
    assert _check(tmp_path, fixture)["status"] == "passed"


@pytest.mark.parametrize("target", ["ь", "Ь", "'", "’", "ʼ", "T-1"])
def test_listening_refuses_soundless_targets_and_prose_record_ids(target):
    _, _, pack, words = _listening_fixture(letter=True)
    pack["videos"][0]["models"]["letters"] = [target]
    assert model_target(target, "V-1", pack, words) == (None, "listening_target_invalid")


def test_listening_models_can_declare_multiple_letters_and_words():
    _, _, pack, words = _listening_fixture()
    pack["videos"][0]["models"]["letters"] = ["А", "О"]
    assert model_target("а", "V-1", pack, words) == ("а", None)
    assert model_target("О", "V-1", pack, words) == ("О", None)
    assert model_target("W-1", "V-1", pack, words) == ("слово", None)
    assert model_target("У", "V-1", pack, words) == (None, "listening_model_unverified")
    words["words"].append({**copy.deepcopy(words["words"][0]), "id": "W-3"})
    assert model_target("W-3", "V-1", pack, words) == (None, "listening_model_unverified")


@pytest.mark.parametrize(
    ("mutation", "code", "layer"),
    [
        ("wrong_key", "listening_key_not_unique", "writer"),
        ("duplicate_target", "listening_key_not_unique", "writer"),
        ("unlisted", "listening_host_ineligible", "writer"),
        ("late", "listening_host_ineligible", "writer"),
        ("absent", "listening_host_ineligible", "writer"),
        ("wrong_ref", "listening_host_ineligible", "writer"),
        ("untaught", "listening_letter_not_taught", "writer"),
        ("wrong_model", "listening_model_unverified", "pack"),
        ("missing_models", "listening_model_undeclared", "pack"),
        ("missing_video", "listening_video_missing", "pack"),
        ("unplanned_target", "listening_target_not_planned", "writer"),
    ],
)
def test_listening_refuses_mutations(tmp_path, mutation, code, layer):
    fixture = _listening_fixture(letter=True)
    draft, plan, pack, _words = fixture
    lesson, item, blocks = plan["lessons"][0], draft["activities"][0]["items"][0], draft["steps"][0]["blocks"]
    if mutation == "wrong_key":
        item["correct"] = 1
    elif mutation == "duplicate_target":
        item["options"][1] = item["options"][0].lower()
    elif mutation == "unlisted":
        lesson["videos"] = []
    elif mutation == "late":
        blocks[1], blocks[2] = blocks[2], blocks[1]
    elif mutation == "absent":
        blocks.pop(1)
    elif mutation == "wrong_ref":
        item["host"]["ref"] = "V-2"
    elif mutation == "untaught":
        item["options"][1] = "Ж"
    elif mutation == "wrong_model":
        pack["videos"][0]["models"]["letters"] = ["З"]
    elif mutation == "missing_models":
        pack["videos"][0].pop("models")
    elif mutation == "missing_video":
        pack["videos"] = []
    elif mutation == "unplanned_target":
        lesson["inventory"]["phonetics"]["letters"].remove("Д")
    result = _check(tmp_path, fixture)
    assert (result["code"], result["layer"]) == (code, layer)


@pytest.mark.parametrize("workbook", [False, True])
def test_host_order_and_consolidation(tmp_path, workbook):
    fixture = _listening_fixture(letter=True)
    draft, plan, _pack, _words = fixture
    if workbook:
        plan["lessons"][0]["activities"][0]["placement"] = "workbook"
        plan["lessons"][0]["steps"][0]["practice"] = []
        plan["lessons"][0]["consolidation"] = ["a1"]
        draft["consolidation"]["activities"] = ["a1"]
        draft["steps"][0]["blocks"].pop()
    assert _check(tmp_path, fixture)["status"] == "passed"


@pytest.mark.parametrize("mutation", ["bindings", "untaught", "mismatch", "invalid_form"])
def test_listening_word_options_are_bound_to_taught_records(tmp_path, mutation):
    fixture = _listening_fixture()
    item = fixture[0]["activities"][0]["items"][0]
    if mutation == "bindings":
        item.pop("option_records")
    elif mutation == "untaught":
        item["option_records"][1] = "W-999"
    elif mutation == "mismatch":
        fixture[3]["words"].append({**copy.deepcopy(fixture[3]["words"][0]), "id": "W-3"})
        item["option_records"][0] = "W-3"
    elif mutation == "invalid_form":
        item["options"][1] = "book"
    assert _check(tmp_path, fixture)["status"] == "failed"


def test_video_opening_requires_attested_word_model():
    draft, plan, pack, words = _listening_fixture()
    draft["steps"][0]["blocks"][1]["target_record"] = "W-1"
    assert not validate_draft(draft, "a1", activity_types={"a1": "quiz"})
    row, _ = runner.check_4_activities(draft, plan["lessons"][0], words, pack, level="a1")
    assert row["status"] == "passed"
    pack["videos"][0]["models"]["words"] = []
    row, _ = runner.check_4_activities(draft, plan["lessons"][0], words, pack, level="a1")
    assert (row["code"], row["layer"]) == ("listening_model_unverified", "pack")


@pytest.mark.parametrize("mutation", ["url", "target_form", "description"])
def test_model_metadata_does_not_admit_unproved_words(mutation):
    _, _, pack, words = _listening_fixture()
    if mutation == "url":
        pack["videos"][0].pop("url")
    elif mutation == "target_form":
        words["words"][0]["forms"][0]["learner"] = False
    else:
        pack["videos"][0].pop("models")
        pack["videos"][0]["use"] = "Pronunciation model for слово."
    assert model_target("W-1", "V-1", pack, words)[1]


@pytest.mark.parametrize("channel", [True, False])
@pytest.mark.site_toolchain
def test_listening_renderer_keeps_host_beside_options_and_is_shippable(tmp_path: Path, monkeypatch, channel):
    draft, plan, pack, words = _listening_fixture()
    if not channel:
        pack["videos"][0].pop("channel")
    (tmp_path / "sample-slug.yaml").write_text(yaml.safe_dump(plan, allow_unicode=True))

    def render_fixture(level, slug, **kwargs):
        # The fixture proves island props through real Node evaluation. A full
        # repository Astro build is reserved for CI and the requested live rebuild.
        return assemble.check_11_render(level, slug, **{**kwargs, "astro_build": False})

    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, render_check=render_fixture)
    assert report["passed"] is True, report
    assert report["checks"][-1]["details"]["verify_shippable"]["shippable"] is True
    mdx = (tmp_path / "site" / "1.mdx").read_text()
    # Both the step's model and the quiz's item host resolve to the locked media URL.
    if channel:
        assert '<YouTubeVideo client:only="react" url="https://www.youtube.com/watch?v=g4Bh-lqzd48"' in mdx
    else:
        assert "[Unknown]" not in mdx
        assert "[V-1]" not in mdx
    quiz = next(line for line in mdx.splitlines() if line.startswith("<Quiz "))
    host = {"kind": "video", "ref": "V-1", "url": "https://www.youtube.com/watch?v=g4Bh-lqzd48"}
    if channel:
        host["label"] = "Ukrainian Lessons Podcast"
    assert assemble.component_props_from_jsx(quiz)["questions"][0]["host"] == host
    assert '"target_record": "W-1"' in mdx
    assert "[№ 1](https://www.youtube.com/watch?v=g4Bh-lqzd48)" in mdx


def test_hosted_audio_bounds_reach_the_teaching_block_and_listening_quiz(tmp_path, monkeypatch):
    """Defect class: losing pack bounds or credit when a hosted quiz resolves its media."""
    draft, plan, pack, words = _listening_fixture()
    clip = pack["videos"][0]
    clip["url"] = "https://e786f826.delivery.rocketcdn.me/fixture.mp3"
    clip["checked"] = {
        "http_status": 200, "final_url": clip["url"], "content_type": "audio/mpeg", "date": "2026-12-15",
    }
    clip["models"]["segment"] = "0.12–0.27"
    clip["audio_source"] = {"author": "Anna Ohoiko", "url": "https://www.ukrainianlessons.com/ph-essential/"}
    clip["title"] = "A title that gives away the answer"
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed"] is True, report
    mdx = (tmp_path / "site" / "1.mdx").read_text()
    teach = next(line for line in mdx.splitlines() if line.startswith("<ClipPlayer "))
    quiz = next(line for line in mdx.splitlines() if line.startswith("<Quiz "))
    quiz_host = assemble.component_props_from_jsx(quiz)["questions"][0]["host"]
    assert quiz_host == {
        "kind": "audio", "ref": "V-1", "url": clip["url"], "label": clip["channel"],
        "audioStart": 0.12, "audioEnd": 0.27,
        "credit": {"text": "Audio: Anna Ohoiko, Ukrainian Lessons Podcast", "url": clip["audio_source"]["url"]},
    }
    assert f'audioUrl={{"{clip["url"]}"}} audioStart={{0.12}} audioEnd={{0.27}}' in teach
    teach_props = assemble.component_props_from_jsx(teach)
    assert teach_props["sourceEpisode"] == quiz_host["credit"]["text"]
    assert teach_props["sourceUrl"] == quiz_host["credit"]["url"]
    assert clip["title"] not in mdx


def test_closing_read_keeps_bounded_publisher_model_and_cues_behind_check(tmp_path, monkeypatch):
    """Defect class: the recap omits its recording, loses its interval or reveals it in another tab."""
    from scripts.build.fresh.a1_trial import A1TrialLesson
    from scripts.build.fresh.listening import closing_reading, printed_closing_reading_answer
    from scripts.build.fresh.record_choices import ChoiceError, materialize_activities
    from tests.build.test_fresh_recap_contract import task

    word = make_word_record(1, "мама", gloss_en="mother")
    word["forms"][0]["stressed"] = "ма́ма"
    words = make_words_store(words=[word])
    url = "https://example.test/word.mp3"
    video = make_video_record(1, url, "Publisher")
    video.update(
        models={"words": ["W-1"], "segment": "0.12–0.65"},
        checked={"http_status": 200, "content_type": "audio/mpeg", "final_url": url},
        audio_source={"author": "Speaker", "url": "https://example.test/source"},
    )
    fragment = make_video_record(2, f"{url}#t=2,3", "Publisher")
    alias = make_video_record(3, "https://cdn.example.test/other-path.mp3", "Publisher")
    for duplicate in (fragment, alias):
        duplicate.update(
            title="Another clip", checked=video["checked"].copy(),
            audio_source={"author": "Speaker", "url": "https://example.test/other-source"},
        )
    pack = {"videos": [video, fragment, alias], "texts": [make_text_record(1, "мама")]}
    closing = {**task(), "response_mode": "spoken", "learner_reads": [{"ref": "T-1", "words": ["мама"]}]}
    lesson = make_plan_lesson(
        1, [{"id": "s1", "kind": "recap", "task": closing, "evidence": ["T-1"], "practice": ["a1"]}],
        incidental_words=[word],
        videos=[{"evidence": entry["id"], "use": "Check the reading."} for entry in pack["videos"]],
        activities=[{"id": "a1", "type": "observe", "placement": "inline", "practice": [{}, {}]}],
    )
    plan = {"arc_ref": {"position": 1}, "lessons": [lesson]}
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "activity", "ref": "a1"}]}],
        activities=[{"id": "a1", "instruction": "Read.", "examples": ["{{gloss:W-1}}", "Two beats."], "prompt": "Try again."}],
    )
    trial = A1TrialLesson("sample-slug", 1, "opener", "trial.yaml", "digest", "test", "review", True, True, True, True)
    seed_publication_registry(tmp_path)
    monkeypatch.setattr(assemble, "planned_state", lambda *a, **kw: SimpleNamespace(
        letters={"м": 1, "а": 1}, cumulative_core_count=0, waiver=None,
    ))
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        lesson_lock, "compute_lesson_lock", lambda *a, **kw: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]},
    )
    expanded, provenance = assemble.assemble_expanded_document(
        draft, plan, pack, words, "a1", "sample-slug", 1, trial=trial, repo_root=tmp_path,
    )

    def render():
        return assemble.check_9_stress_and_render(
            expanded, draft, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
            trial=trial, repo_root=tmp_path, provenance_doc=provenance,
        )

    result = render()
    assert result.passed, result.to_dict()
    mdx = result.artifacts["mdx"]
    resources = mdx.split('<TabItem label="Ресурси — Resources">', 1)[1].split("</TabItem>", 1)[0]
    assert "№ " not in resources and "Another clip" not in resources
    assert all(entry["url"] not in resources for entry in pack["videos"])
    assert not any(unit["block"].startswith("res_V-") for unit in expanded["units"])
    jsx = next(line for line in mdx.splitlines() if line.startswith("<Observe "))
    assert mdx.index("мама") < mdx.index(jsx) and mdx.count(url) == 1
    props = assemble.component_props_from_jsx(jsx)
    assert props["examples"] == ["ма́ма (mother)", "Two beats."]
    assert all(row["closingRead"] and row["afterCheck"] for row in props["practice"])
    assert props["practice"][0]["audio"] == {
        "src": url, "audioStart": 0.12, "audioEnd": 0.65,
        "credit": {"text": "Audio: Speaker, Publisher", "url": "https://example.test/source"},
    }
    reading = closing_reading(lesson, pack, words, ["мама"])
    for tab in ("Lesson", "Vocabulary", "Activities", "Resources"):
        page = f'---\ntitle: Test\n---\n<TabItem label="{tab}">\n{jsx}\n\n'
        assert printed_closing_reading_answer(page + "</TabItem>", reading) is None
        for leak in ("ма́ма", "It means mother.", f"[Play]({url})", "[Credit](https://example.test/source)"):
            assert printed_closing_reading_answer(page + leak + "\n</TabItem>", reading) is not None
    with pytest.raises(ChoiceError, match="closing_cue_requires_guided_host"):
        lesson["activities"][0]["practice"][1] = {"host": {"kind": "video", "ref": "V-1"}}
        materialize_activities(draft, lesson, pack, words, trial=True)
    lesson["activities"][0]["practice"][1] = {}
    del video["models"]["segment"]
    assert "audio_range_missing" in render().reason
    video["models"]["segment"] = "1–0"
    assert "audio_range_invalid" in render().reason
    video["checked"]["http_status"] = 404
    with pytest.raises(ChoiceError, match="practice_clip_unverified"):
        materialize_activities(draft, lesson, pack, words, trial=True)
    video["models"]["words"] = ["W-2"]
    with pytest.raises(ChoiceError, match="closing_comparison_unavailable"):
        materialize_activities(draft, lesson, pack, words, trial=True)


def test_letter_carrier_prints_and_plays_only_beside_its_letter(tmp_path, monkeypatch):
    """Defect class: an unreadable example word returns in Vocabulary or Resources without its letter cue."""
    from scripts.build.fresh.a1_trial import A1TrialLesson

    # A carrier, a readable letter word, an ordinary word, and a carrier no step plays.
    models = {1: ("яблуко", ["Я", "Л"]), 2: ("мала", ["Л"]), 3: ("риба", []), 4: ("морква", ["М"])}
    records = [make_word_record(n, lemma, gloss_en=f"gloss {n}") for n, (lemma, _letters) in models.items()]
    words = make_words_store(words=records)
    clips = []
    for number, (_lemma, letters) in models.items():
        url = f"https://example.test/clip-{number}.mp3"
        clip = make_video_record(number, url, "Publisher")
        clip.update(
            models={"letters": letters, "words": [f"W-{number}"], "segment": "0.0–1.5"},
            checked={"http_status": 200, "content_type": "audio/mpeg", "final_url": url, "date": "2026-12-18"},
            audio_source={"author": "Speaker", "url": "https://example.test/source"},
        )
        clips.append(clip)
    pack = make_pack(videos=clips)
    lesson = make_plan_lesson(
        1,
        [{"id": "s1", "kind": "teach", "evidence": [],
          "introduces": {"letters": ["А", "М", "Л"], "grammar": [], "vocabulary": []}}],
        incidental_words=records,
        videos=[{"evidence": clip["id"], "use": "Hear it."} for clip in clips],
    )
    letters = frozenset("амл")
    lesson["inventory"]["phonetics"] = {"letters": ["А", "М", "Л"], "sounds": []}
    plan = {"arc_ref": {"position": 1}, "lessons": [lesson]}
    spelled = "{{uk:я}}{{uk:б}}**{{uk:л}}**{{uk:у}}{{uk:к}}{{uk:о}}"
    draft = make_draft(steps=[{"id": "s1", "blocks": [
        {"kind": "video", "ref": "V-1", "lead_in": spelled},
        {"kind": "video", "ref": "V-2"},
        {"kind": "video", "ref": "V-3"},
    ]}])
    trial = A1TrialLesson("sample-slug", 1, "opener", "trial.yaml", "digest", "test", "review", True, True, True, True)
    seed_publication_registry(tmp_path)
    monkeypatch.setattr(assemble, "planned_state", lambda *a, **kw: SimpleNamespace(
        letters={}, cumulative_core_count=0, waiver=None,
    ))
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        lesson_lock, "compute_lesson_lock", lambda *a, **kw: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]},
    )

    def tabs(trial, known_letters=letters):
        expanded, provenance = assemble.assemble_expanded_document(
            draft, plan, pack, words, "a1", "sample-slug", 1, trial=trial, repo_root=tmp_path, known_letters=known_letters,
        )
        result = assemble.check_9_stress_and_render(
            expanded, draft, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
            trial=trial, repo_root=tmp_path, provenance_doc=provenance, known_letters=known_letters,
        )
        assert result.passed, result.to_dict()
        mdx = result.artifacts["mdx"]
        return mdx, *(
            mdx.split(f'<TabItem label="{label}">', 1)[1].split("</TabItem>", 1)[0]
            for label in ("Урок — Lesson", "Словник — Vocabulary", "Ресурси — Resources")
        )

    mdx, taught, vocabulary, resources = tabs(trial)
    assert "яб**л**уко" in taught
    player = next(line for line in taught.splitlines() if "clip-1.mp3" in line)
    assert player.startswith("<ClipPlayer ") and "audioStart={0.0} audioEnd={1.5}" in player
    assert assemble.component_props_from_jsx(player)["sourceUrl"] == "https://example.test/source"
    # One player on the whole page, and no printed word or gloss outside the introduction.
    assert mdx.count(clips[0]["url"]) == 1
    assert "яблуко" not in mdx and "gloss 1" not in mdx
    # A readable letter word, an ordinary word and a recording no step plays keep both entries.
    for number in (2, 3, 4):
        assert models[number][0] in vocabulary
        assert clips[number - 1]["url"] in resources

    # Once its letters are taught the same word is ordinary vocabulary. Other lessons never change.
    for page in (tabs(trial, frozenset("амлябуко")), tabs(None)):
        assert "яблуко" in page[2] and clips[0]["url"] in page[3]


def test_scored_clip_title_hidden_on_resources():
    """A learner cannot read a scored answer in a Resources link, whichever route binds its clip.

    Defect class: a binding route missing from ``scored_listening_urls`` leaves that clip's model text
    and meaning in Resources (the L1.6 after-Check milk clip and recap cat clip).
    """
    titles = [
        "Dictation answer", "Option answer", "Other option", "Guided model", "Duplicate title",
        "After-Check answer", "Feature host answer", "Recap object", "Legacy host answer", "Unused clip",
        "Teaching model", "Warm-up video", "Comparison model", "Letter answer",
    ]
    clips = []
    for number, title in enumerate(titles, 1):
        url = f"/audio/a1/clip-{number if number != 5 else 1}.mp3"
        clip = make_video_record(number, url, "Audio publisher")
        clip.update(title=title, audio_source={"author": "Speaker", "url": "https://example.test/credits"})
        clips.append(clip)
    milk = make_word_record(6, "молоко")
    words = make_words_store(words=[milk, make_word_record(11, "мама")])
    clips[5]["models"] = {"letters": [], "words": ["W-6"], "segment": None}
    clips[10]["models"] = {"letters": [], "words": ["W-11"], "segment": None}
    clips[7]["models"] = {"letters": [], "words": ["W-8"], "segment": None}
    clips[12]["models"] = {"letters": [], "words": ["W-13"], "segment": None}
    clips[13]["models"] = {"letters": ["Ч"], "words": [], "segment": None}
    lesson = {
        "videos": [{"evidence": clip["id"]} for clip in clips],
        "activities": [
            {"id": "a1", "practice": [
                {"host": {"kind": "video", "ref": "V-1"}},
                {"host": {"kind": "video", "ref": "V-4"}, "guided": True},
            ]},
            {"id": "a2", "item_kinds": [{"kind": "listening", "options_from": "clips", "option_records": ["V-2", "V-3"]}]},
            # A guided hostless row plays its comparison clip after Check: the clip says the written answer.
            {"id": "a3", "type": "observe", "practice": [{"guided": True}, {"guided": True}]},
            {"id": "a4", "item_kinds": [
                {"kind": "feature", "options_from": "syllable-counts", "host": {"kind": "video", "ref": "V-7"}},
                # A letter item keys on its target clip's modelled letter; the clip is bound only as the target.
                {"kind": "letter", "options_from": "letters", "target_record": "V-14", "option_records": ["Ч", "Ш"]},
            ]},
            {"id": "a5"},
        ],
        "steps": [
            {"id": "s1", "kind": "practice", "evidence": ["V-11"]},
            # A task step binds the clips that model a word it uses. Its model-less warm-up and a comparison
            # clip modelling a word the step does not use keep their titles.
            {"id": "s2", "kind": "recap", "evidence": ["V-8", "V-12", "V-13", "W-6"], "task": {"id": "label"},
             "uses": {"vocabulary": ["W-8"]}},
        ],
    }
    draft = {"activities": [
        {"id": "a3", "examples": ["Своє слово", "молоко́"]},
        {"id": "a5", "items": [{"kind": "image", "host": {"kind": "video", "ref": "V-9"}}]},
    ]}
    pack = make_pack(videos=clips)

    scored = scored_listening_urls(lesson, pack, draft, words)
    entries = assemble.build_resursy_entries(lesson, pack, adapt_letters=set(), scored_urls=scored)
    rendered = format_resources_for_mdx({"audio": [entry for _, _, entry in entries]})
    # Resources numbers each entry by its citation order: step evidence (V-11, V-8, V-12, V-13), then the videos.
    order = ["V-11", "V-8", "V-12", "V-13", "V-1", "V-2", "V-3", "V-4", "V-5", "V-6", "V-7", "V-9", "V-10", "V-14"]
    assert [rid for rid, _, _ in entries] == order
    for number in (1, 2, 3, 5, 6, 7, 8, 9, 14):
        url = clips[number - 1]["url"]
        assert f'<a href={{"{url}"}}>№ {order.index(f"V-{number}") + 1}</a>' in rendered
        assert titles[number - 1] not in rendered
    for number in (4, 10, 11, 12, 13):
        assert f'<a href={{"/audio/a1/clip-{number}.mp3"}}>{titles[number - 1]}</a>' in rendered
    assert rendered.count('<a href={"https://example.test/credits"}>Audio: Speaker, Audio publisher</a>') == 14

    trial_entries = assemble.build_resursy_entries(lesson, pack, scored_urls=scored, trial=True)
    assert [rid for rid, _, _ in trial_entries] == ["V-11", "V-12", "V-13", "V-4", "V-10"]
    assert [entry["title"] for _, _, entry in trial_entries] == [titles[n - 1] for n in (11, 12, 13, 4, 10)]

    # The comparison clip and the legacy item host are bound only through the draft; the plan alone cannot name them.
    assert scored_listening_urls(lesson, pack) == scored - {clips[5]["url"], clips[8]["url"]}


def test_formula_record_as_listening_video_target_admitted_by_model_target_and_check_4():
    """Defect class (4): a formula record as a listening target refused."""
    from scripts.build.fresh.listening import matching_model

    draft, plan, pack, words = _listening_fixture()
    formula = {
        "id": "W-294",
        "kind": "formula",
        "text": "Бувай!",
        "gloss_en": "bye",
        "parts": [{"form": "Бувай", "word": "W-265"}],
    }
    words["words"].append(formula)
    pack["videos"][0]["models"] = {"letters": [], "words": ["W-1", "W-294"], "segment": "0–0.98"}
    draft["steps"][0]["blocks"][1]["target_record"] = "W-294"

    assert model_target("W-294", "V-1", pack, words) == ("Бувай!", None)
    assert matching_model("W-294", pack["videos"][0], words) is True
    row, _ = runner.check_4_activities(draft, plan["lessons"][0], words, pack, level="a1")
    assert row["status"] == "passed", row

    # Formula absent from video models.words must fail with listening_model_unverified.
    pack["videos"][0]["models"]["words"] = ["W-1"]
    assert model_target("W-294", "V-1", pack, words) == (None, "listening_model_unverified")
    assert matching_model("W-294", pack["videos"][0], words) is False
    row, _ = runner.check_4_activities(draft, plan["lessons"][0], words, pack, level="a1")
    assert (row["code"], row["layer"]) == ("listening_model_unverified", "pack")

    # Malformed formula (missing parts or empty text) must fail with listening_target_invalid.
    pack["videos"][0]["models"]["words"] = ["W-1", "W-294"]
    formula["parts"] = []
    assert model_target("W-294", "V-1", pack, words) == (None, "listening_target_invalid")
    row, _ = runner.check_4_activities(draft, plan["lessons"][0], words, pack, level="a1")
    assert (row["code"], row["layer"]) == ("listening_target_invalid", "pack")


def test_scored_listening_target_not_printed_outside_check_model(tmp_path, monkeypatch):
    """Reject printed dictation answers and keep numbered Resources titles out of Vocabulary."""
    word = make_word_record(1, "мама")
    words = make_words_store(words=[word])
    clip = make_video_record(1, "/audio/a1/letter-a.mp3", "Audio publisher")
    clip.update(
        title="Mom",
        models={"letters": ["А"], "words": ["W-1"], "segment": None},
        audio_source={"author": "Speaker", "url": "https://example.test/credits"},
    )
    (tmp_path / "site/public/audio/a1").mkdir(parents=True)
    (tmp_path / "site/public/audio/a1/letter-a.mp3").write_bytes(b"ID3")
    pack = make_pack(videos=[clip])
    lesson = make_plan_lesson(
        1,
        [
            {
                "id": "s1",
                "kind": "teach",
                "introduces": {"letters": ["А"], "grammar": [], "vocabulary": []},
                "practice": ["a1"],
            }
        ],
        core_words=[word],
        videos=[{"evidence": "V-1", "use": "By ear"}],
        activities=[
            {
                "id": "a1",
                "type": "observe",
                "placement": "inline",
                "focus": "Write the first two responses, then echo the clip as the Asker.",
                "practice": [
                    {"host": {"kind": "video", "ref": "V-1"}},
                    {},
                    {"host": {"kind": "video", "ref": "V-1"}, "guided": True},
                ],
            }
        ],
    )
    lesson["inventory"]["phonetics"] = {"letters": ["А"], "sounds": []}
    plan = make_plan(lessons=[lesson])
    monkeypatch.setattr(
        assemble, "planned_state", lambda *a, **kw: SimpleNamespace(letters={}, cumulative_core_count=0, waiver=None)
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        lesson_lock, "compute_lesson_lock", lambda *a, **kw: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]}
    )
    seed_publication_registry(tmp_path)

    def render(after_activity):
        draft = make_draft(
            steps=[
                {
                    "id": "s1",
                    "blocks": [
                        {"kind": "video", "ref": "V-1", "target_record": "W-1"},
                        {"kind": "activity", "ref": "a1"},
                        {"kind": "prose", "text": "Asker. Play the clip and echo it.", "explains": ["W-1"]},
                        *after_activity,
                    ],
                }
            ]
        )
        draft["activities"] = [
            {
                "id": "a1",
                "instruction": "Write the letters in rows 1 and 2. Play the clip and echo it in row 3.",
                "examples": ["А а", "А", "Asker"],
                "prompt": "Compare your letter and take the other role.",
            }
        ]
        draft["inputs"]["adapt_sha256"] = "a" * 64
        expanded, provenance = assemble.assemble_expanded_document(
            draft,
            plan,
            pack,
            words,
            "a1",
            "sample-slug",
            1,
            repo_root=tmp_path,
            ear_only_words=frozenset({"W-1"}),
            adapt_letters=frozenset({"а"}),
        )
        assert {unit["tab"]: unit["text"] for unit in expanded["units"] if unit["block"] in {"audio_V-1", "res_V-1"}} == {
            "slovnyk": "Mom",
            "resursy": "№ 1",
        }
        return assemble.check_9_stress_and_render(
            expanded,
            draft,
            plan,
            pack,
            words,
            {"tokens": []},
            "a1",
            "sample-slug",
            1,
            repo_root=tmp_path,
            provenance_doc=provenance,
            ear_only_words=frozenset({"W-1"}),
        )

    clean = render([])
    assert clean.passed, clean.to_dict()
    assert "Asker. Play the clip and echo it." in clean.artifacts["mdx"]
    mdx = clean.artifacts["mdx"]
    vocabulary = mdx.split('<TabItem label="Словник — Vocabulary">', 1)[1].split("</TabItem>", 1)[0]
    resources = mdx.split('<TabItem label="Ресурси — Resources">', 1)[1].split("</TabItem>", 1)[0]
    assert "**Mom**" in vocabulary
    assert 'src={"/audio/a1/letter-a.mp3"} aria-label={"Mom"}' in vocabulary
    assert '<a href={"/audio/a1/letter-a.mp3"}>№ 1</a>' in resources
    observe = next(line for line in mdx.splitlines() if line.startswith("<Observe ") and "practice=" in line)
    assert observe.count('"guided": true') == 1

    # A credit may contain the answer itself. The emitted blind row reveals it with the model.
    credited = observe.replace("Audio: Speaker", "Audio: А а", 1)
    assert printed_listening_target(mdx.replace(observe, credited), lesson, {"a1": [credited]}) is None

    # If the renderer puts that credit before Check, fail even when the credit does not spell the answer.
    early_credit = observe.replace('{"audio":', '{"guided": true, "audio":', 1)
    leak = printed_listening_target(mdx.replace(observe, early_credit), lesson, {"a1": [early_credit]})
    assert leak is not None
    assert (leak.code, leak.layer, leak.activity, leak.item) == (
        "blind_practice_credit_visible", "engine", "a1", "dictation row 1",
    )
    assert "is visible before Check" in leak.reason("test lesson")

    leaked = render([{"kind": "prose", "text": "Cover the printed answer below: А а.", "explains": ["W-1"]}])
    assert not leaked.passed
    assert (leaked.check, leaked.code, leaked.layer, leaked.activity) == (9, "listening_target_printed", "writer", "a1")
    assert leaked.reason.startswith(
        "listening_target_printed: a1/sample-slug lesson 1, activity a1 dictation row 1: its answer 'А а' is printed at "
    )
    assert "'Cover the printed answer below: А а.'" in leaked.reason

    build_resources = assemble.build_resursy_entries

    def restore_answer_title(*args, **kwargs):
        entries = build_resources(*args, **kwargs)
        if kwargs.get("warnings") is not None:
            entries[0][2]["title"] = "А а"
        return entries

    monkeypatch.setattr(assemble, "build_resursy_entries", restore_answer_title)
    leaked = render([])
    assert (leaked.check, leaked.passed, leaked.code, leaked.token) == (
        9, False, "scored_listening_resource_title", "V-1",
    )


def test_dialogue_audio_obeys_listening_leak_checks():
    """Defect class: a dialogue line plays a scored dictation, after-Check, listening-quiz, or recap
    recording before the learner's first try while printed_listening_target ignores DialogueBox audio.
    """
    from scripts.build.fresh.listening import DIALOGUE_AUDIO_LEAK

    def build_mdx(audio_url: str, activity_tag: str, *, line_text: str = "Привіт!", same_tab: bool = False) -> str:
        exchanges = [{"speaker": "Оксана", "text": line_text, "audioUrl": audio_url}]
        payload = str(exchanges).replace("'", '"')
        dlg = (
            '<DialogueBox\n'
            '  client:only="react"\n'
            '  title="Dialogue"\n'
            f"  exchanges={{JSON.parse('{payload}')}}\n"
            '/>'
        )
        if same_tab:
            return (
                '---\ntitle: "Test"\n---\n'
                '<TabItem label="Урок — Lesson">\n'
                f"{dlg}\n\n{activity_tag}\n"
                "</TabItem>\n"
            )
        return (
            '---\ntitle: "Test"\n---\n'
            '<TabItem label="Урок — Lesson">\n'
            f"{dlg}\n"
            "</TabItem>\n"
            '<TabItem label="Вправи — Activities">\n'
            f"{activity_tag}\n"
            "</TabItem>\n"
        )

    # 1. Cross-tab dictation row whose clip matches a DialogueBox line's audioUrl fails closed.
    observe_dictation = (
        '<Observe client:only="react" examples={JSON.parse(`["А а"]`)} '
        'practice={JSON.parse(`[{"audio":{"src":"/audio/a1/dict.mp3"}}]`)} />'
    )
    lesson_dict = {
        "activities": [{"id": "a1", "type": "observe", "practice": [{"host": {"kind": "video", "ref": "V-1"}}]}]
    }
    leak = printed_listening_target(build_mdx("/audio/a1/dict.mp3", observe_dictation), lesson_dict, {"a1": [observe_dictation]})
    assert leak is not None
    assert (leak.code, leak.activity, leak.item) == (DIALOGUE_AUDIO_LEAK, "a1", "dictation row 1")
    assert "exposes a scored recording" in leak.reason("a1/l1")

    # Different clip and unrelated text passes.
    assert (
        printed_listening_target(build_mdx("/audio/a1/greeting.mp3", observe_dictation), lesson_dict, {"a1": [observe_dictation]})
        is None
    )

    # 2. Hostless after-Check comparison clip played by a DialogueBox line fails closed.
    observe_after_check = (
        '<Observe client:only="react" examples={JSON.parse(`["мама"]`)} '
        'practice={JSON.parse(`[{"audio":{"src":"/audio/a1/mama.mp3"},"afterCheck":true}]`)} />'
    )
    lesson_after_check = {"activities": [{"id": "a1", "type": "observe", "practice": [{}]}]}
    leak = printed_listening_target(
        build_mdx("/audio/a1/mama.mp3", observe_after_check), lesson_after_check, {"a1": [observe_after_check]}
    )
    assert leak is not None
    assert (leak.code, leak.activity, leak.item) == (DIALOGUE_AUDIO_LEAK, "a1", "practice row 1")

    # 3. Listening quiz host clip played by a DialogueBox line fails closed.
    quiz_listening = (
        '<Quiz client:only="react" questions={JSON.parse(`[{"question":"Listen.","options":'
        '[{"text":"Привіт","correct":true},{"text":"Бувай","correct":false}],'
        '"host":{"kind":"audio","ref":"V-1","url":"/audio/a1/q1.mp3","audioStart":1,"audioEnd":2}}]`)} />'
    )
    lesson_quiz = {"activities": [{"id": "a1", "type": "quiz"}]}
    leak = printed_listening_target(
        build_mdx("/audio/a1/q1.mp3", quiz_listening), lesson_quiz, {"a1": [quiz_listening]}
    )
    assert leak is not None
    assert (leak.code, leak.activity, leak.item) == (DIALOGUE_AUDIO_LEAK, "a1", "listening item 1")

    # 4. Scored URL from recap/task passed via scored_urls is also caught.
    leak = printed_listening_target(
        build_mdx("/audio/a1/recap.mp3", ""), {"activities": []}, {}, scored_urls={"/audio/a1/recap.mp3"}
    )
    assert leak is not None
    assert leak.code == DIALOGUE_AUDIO_LEAK
