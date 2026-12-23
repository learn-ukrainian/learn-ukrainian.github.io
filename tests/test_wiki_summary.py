"""The compiled-article counts of the ``wiki`` section of ``GET /api/orient``."""

from __future__ import annotations

from pathlib import Path

import pytest
from lu_machinery.api.monitor_context import fixture_context

from scripts.project_api import orient, wiki_summary


@pytest.fixture
def two_tracks(tmp_path: Path, monkeypatch) -> Path:
    """A fixture project with the tracks ``hist`` and ``bio``, each with its own wiki domain."""
    for track in ("hist", "bio"):
        (tmp_path / "curriculum" / "l2-uk-en" / "plans" / track).mkdir(parents=True)
    (tmp_path / "wiki" / "periods").mkdir(parents=True)
    (tmp_path / "wiki" / "figures").mkdir()
    surface = wiki_summary.monitor_surface
    monkeypatch.setattr(surface, "wiki_track_domains", lambda: {"hist": ["periods"], "bio": ["figures"]})
    monkeypatch.setattr(surface, "load_wiki_progress", lambda: {"articles": {"figures/olha": {}}})
    slugs = {"hist": ["kyivan-rus", "olha", "missing"], "bio": ["olha"]}
    monkeypatch.setattr(surface, "list_discovery_slugs_readonly", lambda track: slugs[track])
    return tmp_path


def test_counts_only_articles_that_exist_and_prefers_the_track_domain(two_tracks: Path) -> None:
    """Defect classes: a recorded article without a file counts, or a namesake of another track wins."""
    (two_tracks / "wiki" / "periods" / "kyivan-rus.md").write_text("# Kyivan Rus\n", encoding="utf-8")
    (two_tracks / "wiki" / "periods" / "olha.md").write_text("# Olha\n", encoding="utf-8")
    (two_tracks / "wiki" / "periods" / "index.md").write_text("# Index\n", encoding="utf-8")

    result = orient.collect_wiki_orient_data(fixture_context(two_tracks))

    # bio's own article figures/olha.md is recorded but absent; periods/olha.md is not bio's.
    assert result == {
        "by_track": {
            "hist": {"compiled": 2, "total": 3, "pct": 66.7},
            "bio": {"compiled": 0, "total": 1, "pct": 0.0},
        }
    }


def test_counting_creates_no_discovery_files(tmp_path: Path, monkeypatch) -> None:
    """Defect class: reading the orient page writes discovery files into the curriculum."""
    curriculum = tmp_path / "curriculum" / "l2-uk-en"
    plans = curriculum / "plans" / "hist"
    plans.mkdir(parents=True)
    (plans / "plan-only.yaml").write_text("title: Plan Only\n", encoding="utf-8")
    monkeypatch.setattr("wiki.sources.CURRICULUM_DIR", curriculum)
    monkeypatch.setattr("wiki.state.load_progress", lambda: {"articles": {}})

    result = orient.collect_wiki_orient_data(fixture_context(tmp_path))

    assert result["by_track"]["hist"]["total"] == 1
    assert not (curriculum / "hist" / "discovery").exists()
