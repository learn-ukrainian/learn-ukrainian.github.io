"""Tests for wiki source migration."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.reads_content

_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_project_root, "scripts"))


@pytest.mark.parametrize(
    ("body", "meta_sources", "expected"),
    [
        ("Source 50: `11-klas-istoriya-ukr-galimov-2024_s0238`", [], ["11-klas-istoriya-ukr-galimov-2024_s0238"]),
        ("Source 50: `11-клас-istoriya-ukr-galimov-2024_s0238`", [], ["11-klas-istoriya-ukr-galimov-2024_s0238"]),
        ("Джерело: 11-klas-ukrajinska-mova-voron-2019_s0340", [], ["11-klas-ukrajinska-mova-voron-2019_s0340"]),
        ("Джерело: 2", ["ext-foo-1", "11-klas-ukrmova-avramenko-2019_s0075"], ["11-klas-ukrmova-avramenko-2019_s0075"]),
        (
            "Source 6: 10-klas-ukrajinska-mova-zabolotnij-2018_s0213; Source 10: 11-klas-ukrajinska-mova-avramenko-2019_s0256",
            [],
            ["10-klas-ukrajinska-mova-zabolotnij-2018_s0213", "11-klas-ukrajinska-mova-avramenko-2019_s0256"],
        ),
        (
            "Джерела: 9-klas-ukrajinska-mova-voron-2017_s0104, 11-klas-ukrajinska-mova-voron-2019_s0288",
            [],
            ["9-klas-ukrajinska-mova-voron-2017_s0104", "11-klas-ukrajinska-mova-voron-2019_s0288"],
        ),
        (
            "Source 30, 31",
            ["ext-foo-1"] * 29 + ["11-klas-ukrmova-avramenko-2019_s0030", "11-klas-ukrmova-avramenko-2019_s0031"],
            ["11-klas-ukrmova-avramenko-2019_s0030", "11-klas-ukrmova-avramenko-2019_s0031"],
        ),
        (
            "Перефразовано з Source 14",
            ["ext-foo-1"] * 13 + ["11-klas-ukrmova-avramenko-2019_s0014"],
            ["11-klas-ukrmova-avramenko-2019_s0014"],
        ),
        ("Адаптовано з Джерела: `5-klas-ukrmova-uhor-2022-1_s0037`", [], ["5-klas-ukrmova-uhor-2022-1_s0037"]),
        ("Джерело: ``", [], ["unknown"]),
        (
            "напр., адаптований уривок з Source 5",
            ["ext-foo-1"] * 4 + ["ext-ulp_youtube-99"],
            ["ext-ulp_youtube-99"],
        ),
        (
            "Source 34: *лінгвістика* (наук.) — *мовознавство* (публ.)",
            ["ext-foo-1"] * 33 + ["ext-style-example-34"],
            ["ext-style-example-34"],
        ),
    ],
)
def test_resolve_legacy_citation_body_variants(
    body: str,
    meta_sources: list[str],
    expected: list[str],
) -> None:
    from wiki.migrate_sources import _resolve_legacy_citation_body

    files, warning = _resolve_legacy_citation_body(body, meta_sources)
    assert warning is None
    assert files == expected


def test_rewrite_mixed_parenthetical_preserves_prose() -> None:
    from wiki.migrate_sources import LegacyCitationMatch, _render_citation_replacement

    citation = LegacyCitationMatch(
        start=0,
        end=0,
        raw="(напр., адаптований уривок з Source 5)",
        body="напр., адаптований уривок з Source 5",
        files=["ext-ulp_youtube-99"],
        warning=None,
    )

    replacement = _render_citation_replacement(
        citation,
        {"ext-ulp_youtube-99": "S5"},
        ["ext-foo-1"] * 4 + ["ext-ulp_youtube-99"],
        {5: "ext-ulp_youtube-99"},
    )

    assert replacement == "(напр., адаптований уривок з [S5])"


def test_migrate_then_verify_roundtrip(tmp_path: Path) -> None:
    from wiki.migrate_sources import migrate_article, verify_articles
    from wiki.sources_schema import registry_path_for, save_sources_registry

    article_path = tmp_path / "wiki" / "periods" / "demo.md"
    article_path.parent.mkdir(parents=True)
    article_path.write_text(
        "# Demo\n\n"
        "<!-- wiki-meta\n"
        "slug: demo\n"
        "domain: periods\n"
        "tracks: [hist]\n"
        "sources: [ext-foo-1, 11-klas-ukrmova-avramenko-2019_s0075]\n"
        "compiled: 2026-04-18\n"
        "-->\n\n"
        "Факт один (Джерело: 2). Факт два (Source 1: `ext-foo-1`).\n",
        encoding="utf-8",
    )

    result = migrate_article(article_path)
    article_path.write_text(result.updated_text, encoding="utf-8")
    save_sources_registry(registry_path_for(article_path), result.registry, article_path=article_path)

    assert "[S1]" in result.updated_text or "[S2]" in result.updated_text
    assert "sources:" not in result.updated_text
    assert verify_articles([article_path]) == []


def test_parse_wiki_meta_defaults_missing_generated_by_model_to_unknown() -> None:
    from wiki.migrate_sources import parse_wiki_meta

    meta, _ = parse_wiki_meta(
        "<!-- wiki-meta\n"
        "slug: demo\n"
        "domain: periods\n"
        "tracks: [hist]\n"
        "compiled: 2026-04-18\n"
        "-->\n"
    )

    assert meta["generated_by_model"] == "unknown"


def test_render_diff_replaces_legacy_citations(tmp_path: Path, monkeypatch) -> None:
    from wiki import migrate_sources

    wiki_dir = tmp_path / "wiki"
    periods_dir = wiki_dir / "periods"
    periods_dir.mkdir(parents=True)
    article_path = periods_dir / "demo.md"
    article_path.write_text(
        "# Demo\n\n"
        "<!-- wiki-meta\nslug: demo\ndomain: periods\ntracks: [hist]\n"
        "sources: [11-klas-istoriya-ukr-galimov-2024_s0238]\ncompiled: 2026-04-18\n-->\n\n"
        "Речення (Source 50: `11-klas-istoriya-ukr-galimov-2024_s0238`).\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(migrate_sources, "WIKI_DIR", wiki_dir)
    result = migrate_sources.migrate_article(article_path)
    diff = migrate_sources.render_diff(result)

    assert "[S1]" in diff
    assert "(Source 50:" not in result.updated_text


def test_rerun_preserves_existing_registry_for_short_citations(tmp_path: Path) -> None:
    from wiki.migrate_sources import migrate_article, verify_articles
    from wiki.sources_schema import WikiSourceEntry, WikiSourcesRegistry, registry_path_for, save_sources_registry

    article_path = tmp_path / "wiki" / "periods" / "demo.md"
    article_path.parent.mkdir(parents=True)
    article_path.write_text(
        "# Demo\n\n"
        "<!-- wiki-meta\n"
        "slug: demo\n"
        "domain: periods\n"
        "tracks: [hist]\n"
        "compiled: 2026-04-18\n"
        "-->\n\n"
        "Факт [S1].\n",
        encoding="utf-8",
    )
    save_sources_registry(
        registry_path_for(article_path),
        WikiSourcesRegistry(
            sources=[
                WikiSourceEntry(id="S1", file="ext-foo-1", type="external"),
            ]
        ),
        article_path=article_path,
    )

    result = migrate_article(article_path)
    article_path.write_text(result.updated_text, encoding="utf-8")
    save_sources_registry(registry_path_for(article_path), result.registry, article_path=article_path)

    assert [entry.id for entry in result.registry.sources] == ["S1"]
    assert [entry.file for entry in result.registry.sources] == ["ext-foo-1"]
    assert verify_articles([article_path]) == []


def test_rerun_backfills_missing_short_citation_registry_entries(tmp_path: Path) -> None:
    from wiki.migrate_sources import migrate_article, verify_articles

    article_path = tmp_path / "wiki" / "periods" / "demo.md"
    article_path.parent.mkdir(parents=True)
    article_path.write_text(
        "# Demo\n\n"
        "<!-- wiki-meta\n"
        "slug: demo\n"
        "domain: periods\n"
        "tracks: [hist]\n"
        "compiled: 2026-04-18\n"
        "-->\n\n"
        "Факт [S1] і факт [S2].\n",
        encoding="utf-8",
    )

    result = migrate_article(article_path)
    article_path.write_text(result.updated_text, encoding="utf-8")

    assert [entry.id for entry in result.registry.sources] == ["S1", "S2"]
    assert [entry.file for entry in result.registry.sources] == [
        "unknown-citation-s1",
        "unknown-citation-s2",
    ]
    from wiki.sources_schema import registry_path_for, save_sources_registry

    save_sources_registry(registry_path_for(article_path), result.registry, article_path=article_path)
    assert verify_articles([article_path]) == []


def test_dry_run_on_real_articles_from_multiple_domains() -> None:
    from wiki.migrate_sources import migrate_article, render_diff

    candidate_paths = [
        Path(_project_root) / "wiki" / "grammar" / "a2" / "dative-nouns.md",
        Path(_project_root) / "wiki" / "periods" / "afhanistan.md",
        Path(_project_root) / "wiki" / "figures" / "ahatanhel-krymskyi.md",
        Path(_project_root) / "wiki" / "mastery" / "c2" / "capstone-topic-selection.md",
    ]
    if not all(path.exists() for path in candidate_paths):
        pytest.skip("Expected real wiki fixture articles are not available in this checkout")

    results = [migrate_article(path) for path in candidate_paths]
    diffs = [render_diff(result) for result in results]
    assert all("(Source " not in result.updated_text for result in results)
    assert all("[S" in result.updated_text or "[S" in diff for result, diff in zip(results, diffs, strict=True))


def test_core_a1_refused(tmp_path: Path, monkeypatch, capsys) -> None:
    """Defect class: a legacy tool reads obsolete core A1 input."""
    from scripts.build.v7_build import core_a1_refusal
    from wiki import migrate_sources

    wiki_dir = tmp_path / "wiki"
    a1_article = wiki_dir / "pedagogy" / "a1" / "sounds-letters-and-hello.md"
    a1_article.parent.mkdir(parents=True)
    a1_article.write_text(
        "# A1\n\n<!-- wiki-meta\nslug: sounds-letters-and-hello\ndomain: pedagogy/a1\n"
        "tracks: [a1, a2]\ncompiled: 2026-04-26\n-->\n\nТекст [S1].\n",
        encoding="utf-8",
    )
    a2_article = wiki_dir / "grammar" / "a2" / "dative-nouns.md"
    a2_article.parent.mkdir(parents=True)
    a2_article.write_text(
        "# A2\n\n<!-- wiki-meta\nslug: dative-nouns\ndomain: grammar/a2\n"
        "tracks: [a2]\ncompiled: 2026-04-26\n-->\n\nТекст [S1].\n",
        encoding="utf-8",
    )
    meta_only_a1 = tmp_path / "misc" / "demo.md"
    meta_only_a1.parent.mkdir(parents=True)
    meta_only_a1.write_text(
        "# Misc\n\n<!-- wiki-meta\nslug: demo\ndomain: pedagogy\ntracks: [a1]\n-->\n\nТекст.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(migrate_sources, "WIKI_DIR", wiki_dir)

    for bad_track in ("a1", "A1", "a1-v1", "folk/../a1"):
        rc = migrate_sources.main(["--dry-run", "--track", bad_track])
        assert rc == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        expected = core_a1_refusal(bad_track, "all", tool="wiki_migrate_sources")
        assert expected is not None
        assert captured.err.strip() == expected

    # Sibling .sources.yaml symlink into pedagogy/a1 must also be refused before opening.
    a1_reg_target = wiki_dir / "pedagogy" / "a1" / "linked.sources.yaml"
    a1_reg_target.write_text("sources: []\n", encoding="utf-8")
    sym_article = wiki_dir / "grammar" / "a2" / "linked.md"
    sym_article.write_text(
        "# Linked\n\n<!-- wiki-meta\nslug: linked\ndomain: grammar/a2\ntracks: [a2]\n-->\n\nТекст.\n",
        encoding="utf-8",
    )
    sym_article.with_suffix(".sources.yaml").symlink_to(a1_reg_target)

    # All-tracks scan and --track a2 both exclude pedagogy/a1 (even when tracks lists [a1, a2]) and symlinked A1 sidecars.
    assert migrate_sources.iter_wiki_articles(track=None) == [a2_article]
    assert migrate_sources.iter_wiki_articles(track="a2") == [a2_article]

    with pytest.raises(ValueError, match="wiki_migrate_sources: refused"):
        migrate_sources.iter_wiki_articles(track="a1")
    for path in (a1_article, meta_only_a1, sym_article):
        with pytest.raises(ValueError, match="wiki_migrate_sources: refused"):
            migrate_sources.migrate_article(path)
        with pytest.raises(ValueError, match="wiki_migrate_sources: refused"):
            migrate_sources.verify_articles([path])

    assert migrate_sources.main(["--dry-run", "--track", "a2"]) == 0
    assert "dative-nouns.md" in capsys.readouterr().out
