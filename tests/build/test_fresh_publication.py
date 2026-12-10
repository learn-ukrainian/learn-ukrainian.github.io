"""Rendered quote rights, verbatim excerpt, and visible attribution regressions."""

import html
import re

import pytest

from scripts.build.fresh.assemble import (
    AssemblerError,
    _render_urok_markdown,
    assemble_expanded_document,
    build_resursy_entries,
    build_resursy_tab,
)
from scripts.curriculum.evidence import publication
from scripts.curriculum.resolver.classify import classify_unit
from scripts.curriculum.resolver.inputs import Allowlist, ExpandedDocument

BOOK = "1-klas-bukvar-zaharijchuk-2025-1"


def render_quote(file=BOOK, quote="Synthetic exact excerpt", page=39):
    draft = {"steps": [{"id": "s1", "blocks": [{"kind": "quote", "ref": "T-001"}]}]}
    record = {"id": "T-001", "quote": quote, "source": {"kind": "textbook", "file": file, "page": page}}
    stressed = {"units": [{"tab": "urok", "step": "s1", "block": 0, "role": "record_print", "text": quote}]}
    return _render_urok_markdown(draft, stressed, {"texts": [record]}, {"words": []})


def test_rendered_quote_is_verbatim_and_attributed():
    quote = "Synthetic exact excerpt —  preserve  spacing!"
    markdown, units = render_quote(quote=quote)
    assert f"> {quote}\n>\n> — *Захарійчук, «Українська мова. Буквар», 1 клас, ч. 1, 2025, с. 37*" in markdown
    assert units.texts()[0] == quote


@pytest.mark.parametrize(
    "file,quote,page,code",
    [
        ("ulp-1-00-lesson-notes", "Synthetic excerpt", 39, "owned_quote_refused"),
        ("not-registered", "Synthetic excerpt", 39, "publication_right"),
        ("9-klas-tekhnolohiyi-bilenko-2026", "Synthetic excerpt", 39, "publication_right"),
        ("anna-ohoiko-500-verbs", "Synthetic excerpt", 39, "owned_quote_refused"),
        (BOOK, "x" * 801, 39, "publication_limit"),
        (BOOK, "Synthetic excerpt", None, "publication_attribution"),
    ],
)
def test_renderer_cannot_bypass_quote_admission(file, quote, page, code):
    with pytest.raises(AssemblerError) as caught:
        render_quote(file, quote, page)
    assert caught.value.code == code


@pytest.mark.parametrize(
    "file,citation",
    [
        (BOOK, "Захарійчук, «Українська мова. Буквар», 1 клас, ч. 1, 2025, с. 10"),
        ("1-klas-bukvar-zaharijchuk-2025-2", "Захарійчук, «Українська мова. Буквар», 1 клас, ч. 2, 2025, с. 10"),
        ("10-11-klas-mystectvo-nazarenko-2018", "Назаренко, «Мистецтво», 10–11 клас, 2018, с. 11"),
        ("5-klas-ukrmova-zabolotnyi-2023", "Заболотний, «Українська мова», 5 клас, 2022, с. 9"),
        ("7-klas-tekhnolohiyi-bilenko-2024", "Біленко, «Технології», 7 клас, 2023, с. 11"),
        (
            "9-klas-zarubizhna-literatura-kovbasenko-2026",
            "Ковбасенко, «Зарубіжна література», 9 клас, 2025, с. 11",
        ),
    ],
)
def test_quote_and_resources_show_same_human_citation(file, citation):
    markdown, _units = render_quote(file=file, page=12)
    assert citation in markdown
    pack = {
        "texts": [
            {
                "id": "T-001",
                "quote": "Synthetic excerpt",
                "source": {
                    "kind": "textbook",
                    "file": file,
                    "page": 12,
                    "work": "Spoofed English title",
                    "author": "Spoof",
                },
            }
        ]
    }
    tab = build_resursy_tab({"steps": [{"evidence": ["T-001"]}]}, pack)
    entry = tab["books"][0]
    assert entry["title"] == citation
    assert entry["pages"] == entry["author"] == ""
    assert file not in str(tab)


@pytest.mark.parametrize("file", ["9-klas-tekhnolohiyi-bilenko-2026", "uni-unregistered"])
def test_resources_omit_unconfirmed_title_with_warning(file):
    pack = {"texts": [{"id": "T-001", "source": {"kind": "textbook", "file": file, "page": 12}}]}
    warnings = []
    lesson = {"steps": [{"explains": ["T-001"]}]}
    assert build_resursy_entries(lesson, pack, warnings=warnings) == []
    assert build_resursy_tab(lesson, pack) == {}
    assert warnings == [{"code": "resource_citation_omitted", "record": "T-001", "reason": "citable_metadata_missing"}]


def test_bibliography_is_metadata_while_quote_prose_stays_checked():
    draft = {"status": "ok", "steps": [{"id": "s1", "blocks": [{"kind": "quote", "ref": "T-001"}]}]}
    pack = {"texts": [{"id": "T-001", "quote": "Цитата", "source": {"kind": "textbook", "file": BOOK, "page": 12}}]}
    plan = {
        "arc_ref": {"level": "a1", "position": 1},
        "lessons": [{"n": 1, "steps": [{"id": "s1", "evidence": ["T-001"]}]}],
    }
    expanded, provenance = assemble_expanded_document(draft, plan, pack, {"words": []}, "a1", "fixture", 1)
    document = ExpandedDocument.from_data(expanded)
    allowlist = Allowlist.from_records([])
    citation = next(unit for unit in document.units if unit.tab == "resursy")
    assert citation.text == "Захарійчук, «Українська мова. Буквар», 1 клас, ч. 1, 2025, с. 10"
    assert all(token.final == "skipped:vesum_exempt" for token in classify_unit(citation, allowlist))
    quote = next(unit for unit in document.units if unit.tab == "urok")
    assert all(token.needs_lookup for token in classify_unit(quote, allowlist))
    resource_span = next(span for span in provenance["spans"] if span["tab"] == "resursy")
    assert resource_span["ref"] == "T-001" and resource_span["source"] == "record"


def test_ulp_resource_renders_homepage_and_episode_without_private_text():
    from scripts.generate_mdx.resources import format_resources_for_mdx

    record = {
        "id": "T-001",
        "source": {"kind": "textbook", "file": "ulp-1-00-lesson-notes", "page": 12},
        "episode_url": "https://www.ukrainianlessons.com/episode1/",
        "quote": "PRIVATE QUOTE",
        "supports": "PRIVATE SUPPORTS",
    }
    # Two locked records cite one page: both stay in the data, the learner row prints once.
    pack = {"texts": [record, {**record, "id": "T-002"}]}
    resources = build_resursy_tab({"steps": [{"explains": ["T-001", "T-002"]}]}, pack)
    assert len(resources["books"]) == 2
    resources["audio"] = [
        {"role": "audio", "title": f"№ {number}", "url": f"https://example.com/{number}"} for number in (10, 1, 11, 2)
    ]
    rendered = format_resources_for_mdx(resources, True)
    assert re.findall(r"№ (\d+)", rendered) == ["1", "2", "10", "11"]
    assert html.unescape(rendered).count("Ukrainian Lessons Podcast, Season 1 lesson notes") == 1
    assert (
        "[Anna Ohoiko, «Ukrainian Lessons Podcast, Season 1 lesson notes»](https://www.ukrainianlessons.com/)"
        in html.unescape(rendered)
    )
    assert "[https://www.ukrainianlessons.com/episode1/](https://www.ukrainianlessons.com/episode1/)" in rendered
    assert "<https://www.ukrainianlessons.com/episode1/>" not in rendered
    assert "PRIVATE" not in rendered


def test_missing_resource_record_and_registry_still_fail(tmp_path, monkeypatch):
    from scripts.curriculum.evidence import publication

    with pytest.raises(AssemblerError, match="text_not_found"):
        build_resursy_tab({"steps": [{"explains": ["T-001"]}]}, {"texts": []})
    monkeypatch.setattr(publication, "REGISTRY_PATH", tmp_path / "absent")
    with pytest.raises(AssemblerError, match="publication_registry_unreadable"):
        build_resursy_tab(
            {"steps": [{"explains": ["T-001"]}]},
            {"texts": [{"id": "T-001", "source": {"kind": "textbook", "file": BOOK, "page": 12}}]},
        )


@pytest.mark.parametrize("slug,policy", list(publication.load_owned_rights().items()))
def test_rendered_owned_quote_and_resources_for_every_protected_slug(slug, policy):
    from scripts.generate_mdx.resources import format_resources_for_mdx

    with pytest.raises(AssemblerError) as caught:
        render_quote(file=slug)
    assert caught.value.code == "owned_quote_refused"
    lesson = {"steps": [{"explains": ["T-001"]}]}
    pack = {
        "texts": [
            {
                "id": "T-001",
                "quote": "PRIVATE_SENTINEL",
                "supports": "PRIVATE_SENTINEL",
                "source": {"kind": "textbook", "file": slug, "page": 1, "work": "PRIVATE_SENTINEL"},
            }
        ]
    }
    if policy["rights"] == "private_permission":
        with pytest.raises(AssemblerError) as caught:
            build_resursy_tab(lesson, pack)
        assert caught.value.code == "private_citation_refused"
    else:
        resources = build_resursy_tab(lesson, pack)
        rendered = format_resources_for_mdx(resources, True)
        assert resources["books"][0]["title"] in html.unescape(rendered)
        assert "PRIVATE_SENTINEL" not in rendered


@pytest.mark.parametrize("operation", ["quote", "resource"])
def test_rendering_fails_when_owned_rights_are_unreadable(tmp_path, monkeypatch, operation):
    monkeypatch.setattr(publication, "OWNED_RIGHTS_PATH", tmp_path / "absent")
    with pytest.raises(AssemblerError) as caught:
        if operation == "quote":
            render_quote()
        else:
            build_resursy_tab(
                {"steps": [{"evidence": ["T-001"]}]},
                {"texts": [{"id": "T-001", "source": {"file": BOOK, "kind": "textbook"}}]},
            )
    assert caught.value.code == "owned_rights_unreadable"
