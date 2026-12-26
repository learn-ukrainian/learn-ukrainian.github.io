"""Word-order controls must follow the lesson's interface language."""

from types import SimpleNamespace

import pytest

from scripts.yaml_activities import ActivityParser, UnjumbleActivity, UnjumbleItem


@pytest.mark.parametrize("by_type", [False, True], ids=["parsed", "type-fallback"])
def test_unjumble_preserves_explicit_locale_and_leaves_live_locale_unset(by_type):
    parser = ActivityParser()
    activity = UnjumbleActivity(items=[UnjumbleItem(words=["two", "one"], answer="one two")])
    if by_type:
        activity = SimpleNamespace(**vars(activity))

    ukrainian = parser._activity_to_mdx(activity, True)
    english = parser._activity_to_mdx(activity, False)
    live = parser._activity_to_mdx(activity, None)

    assert "isUkrainian={true}" in ukrainian
    assert "isUkrainian={false}" in english
    assert "isUkrainian" not in live
