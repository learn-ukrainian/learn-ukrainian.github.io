from __future__ import annotations

import re

from scripts.build.linear_pipeline import assemble_mdx
from scripts.generate_mdx.core import backfill_missing_activity_ids
from scripts.yaml_activities import ActivityParser

_ACTIVITY_COMPONENT_RE = re.compile(
    r"<(?:Quiz|FillIn|MatchUp|TrueFalse|GroupSort|Unjumble|Observe|Order|Cloze|TranslationCritique)\b"
)


def _tab_item(mdx: str, label: str) -> str:
    start = mdx.index(f'<TabItem label="{label}">')
    end = mdx.index("</TabItem>", start)
    return mdx[start:end]


def test_assemble_mdx_v7_sources_render_four_tabs(tmp_path):
    module_dir = tmp_path / "module"
    module_dir.mkdir()
    plan_path = tmp_path / "plan.yaml"
    out_path = tmp_path / "out.mdx"

    plan_path.write_text(
        """
module: 1
level: a1
sequence: 1
slug: my-morning
title: Мій ранок
subtitle: Test
word_target: 100
content_outline:
  - section: Діалоги
    words: 50
    points: [Test]
references:
  - title: Караман Grade 10, p.176
""",
        encoding="utf-8",
    )
    (module_dir / "module.md").write_text(
        """# Мій ранок

**Діалог 1 — Будній ранок**

> **Ліна:** Коли ти прокидаєшся?
> **Настя:** Я прокидаюся о сьомій.

<!-- INJECT_ACTIVITY: act-1 -->

<!-- INJECT_ACTIVITY: act-3 -->
""",
        encoding="utf-8",
    )
    (module_dir / "activities.yaml").write_text(
        """
- id: act-1
  type: observe
  title: Inline observe
  instruction: Notice the pattern.
  prompt: What changes?
  examples:
    - text: мию → миюся
    - text: одягаю → одягаюся
- type: order
  title: Workbook order
  instruction: Put the actions in order.
  items: [прокидатися, вмиватися, снідати]
  correct_order: [0, 1, 2]
- id: act-3
  type: true-false
  title: Inline true false
  items:
    - statement: Настя прокидається о сьомій.
      correct: true
- id: act-2
  type: match-up
  title: Workbook match
  pairs:
    - left: прокидатися
      right: to wake up
- id: "  "
  type: fill-in
  title: Workbook fill
  items:
    - sentence: Я ___ о сьомій.
      answer: прокидаюся
- type: cloze
  title: Workbook cloze
  passage: "Я {прокидаюся|снідаю} о сьомій і {снідаю|сплю} після уроку."
  blanks:
    - id: 0
      answer: прокидаюся
      options: [прокидаюся, снідаю]
    - id:
      answer: снідаю
      options: [снідаю, сплю]
- type: translation-critique
  title: Workbook translation critique
  original: Я прокидаюся о сьомій.
  translations:
    - I wake up at seven.
    - I have breakfast at seven.
    - 7
  focus_points:
    - Чи точно передано дію?
""",
        encoding="utf-8",
    )
    (module_dir / "vocabulary.yaml").write_text(
        """
- lemma: прокидатися
  translation: to wake up
  pos: verb
  usage: Я прокидаюся о сьомій.
""",
        encoding="utf-8",
    )
    (module_dir / "resources.yaml").write_text(
        """
- title: Караман Grade 10, p.176
  source_ref: Караман Grade 10, p.176
  author: Караман
  pages: "176"
  description: Reflexive verbs with -ся.
  role: textbook
- title: "Morning routine wiki (wiki_query_id: wiki-123)"
  url: https://example.com/wiki
  role: wiki
  match_reason: "writer telemetry retrieved chunk_id: wiki-123"
  description: Background article.
  wiki_query_id: wiki-123
""",
        encoding="utf-8",
    )

    parsed_activities = ActivityParser().parse(module_dir / "activities.yaml")
    normalized_activities = backfill_missing_activity_ids(parsed_activities)
    normalized_ids = [activity.id for activity in normalized_activities]

    assert all(activity_id.strip() for activity_id in normalized_ids)
    assert normalized_ids == ["act-1", "act-2-order", "act-3", "act-2", "act-5", "act-6", "act-7"]
    assert len(normalized_ids) == len(set(normalized_ids))
    assert [activity.id for activity in backfill_missing_activity_ids(normalized_activities)] == normalized_ids
    cloze_activity = next(activity for activity in normalized_activities if activity.type == "cloze")
    assert [blank.id for blank in cloze_activity.blanks] == [0, 1]

    dict_activities = [
        {"id": 0, "type": "quiz"},
        {"type": "quiz"},
        {"id": "act-2", "type": "fill-in"},
    ]
    backfill_missing_activity_ids(dict_activities)
    assert dict_activities == [
        {"id": 0, "type": "quiz"},
        {"type": "quiz", "id": "act-2-quiz"},
        {"id": "act-2", "type": "fill-in"},
    ]

    mdx = assemble_mdx(module_dir, out_path, plan_path)

    assert "pipeline: linear-phase-4" in mdx
    assert "build_status: validated" in mdx
    assert "draft: true" not in mdx
    assert "<DialogueBox" in mdx
    assert "<VocabCard" in mdx
    # The fixture teaches one word: its meaning shows only on the deck back, so the deck stays.
    assert "<FlashcardDeck" in mdx
    assert mdx.index("<VocabCard") < mdx.index("<FlashcardDeck")

    lesson_tab = _tab_item(mdx, "Урок — Lesson")
    activities_tab = _tab_item(mdx, "Вправи — Activities")
    assert len(_ACTIVITY_COMPONENT_RE.findall(lesson_tab)) == 2
    assert len(_ACTIVITY_COMPONENT_RE.findall(activities_tab)) == 5
    assert "<Observe" in lesson_tab
    assert "<TrueFalse" in lesson_tab
    assert "<Observe" not in activities_tab
    assert "<TrueFalse" not in activities_tab
    assert "<Order" in activities_tab
    assert "<MatchUp" in activities_tab
    assert "<FillIn" in activities_tab
    assert "<Cloze" in activities_tab
    assert "<TranslationCritique" in activities_tab
    assert '"text": "7"' in activities_tab
    assert "### Inline observe\n\n*(див. вкладку «Урок» — see the Lesson tab)*" in activities_tab
    assert "### Inline true false\n\n*(див. вкладку «Урок» — see the Lesson tab)*" in activities_tab
    assert "*(see lesson tab)*" not in activities_tab
    assert "*(see lesson)*" not in activities_tab
    assert "INJECT_ACTIVITY" not in mdx
    assert "by Unknown" not in mdx
    assert "Караман" in mdx
    assert "Morning routine wiki" in mdx
    assert "Background article." in mdx
    assert "chunk_id" not in mdx
    assert "retrieved chunk" not in mdx
    assert "writer telemetry" not in mdx
    assert "wiki_query_id" not in mdx
    assert "vesum_query_id" not in mdx
    assert out_path.exists()
