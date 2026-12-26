"""A2 language boundary for generated lesson and workbook content."""

from generate_mdx import generate_mdx
from generate_mdx.converters import CALLOUT_MAP
from yaml_activities import TrueFalseActivity, TrueFalseItem


def test_a2_headings_controls_and_rubrics_switch_at_module_eight() -> None:
    lesson = "# Sample\n\n## Summary\n\n> [!rubric]\n> 1 point\n"
    for module, ukrainian in ((7, False), (8, True), (9, True)):
        activity = TrueFalseActivity(items=[TrueFalseItem("1 + 1 = 2", True)])
        mdx = generate_mdx(lesson, module, level="a2", yaml_activities=[activity])
        title = "uk_title" if ukrainian else "title"
        assert CALLOUT_MAP["summary"][title] in mdx
        assert CALLOUT_MAP["rubric"][title] in mdx
        assert f"isUkrainian={{{str(ukrainian).lower()}}}" in mdx
