"""Response and containment regressions for artifact path handling (#9648)."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from lu_machinery.api import docs_router
from lu_machinery.api.monitor_context import MonitorContext, fixture_context, get_ctx

from scripts.project_api import artifacts_router


@pytest.fixture()
def artifact_context(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> MonitorContext:
    files = {
        "docs/handoffs/session.md": (
            "---\nclass: handoff\nstatus: green\ndate: 2026-10-01\n"
            "author: codex\ntitle: 'Session: one'\nkpi_summary: complete\n"
            "related_issues: '#9648, 42, invalid'\nrelated_prs: '11, 12'\n"
            "agents: 'codex, claude'\n---\n# Ignored title\n"
        ),
        "docs/proposals/report.HTML": (
            '<META name="report-class" content="proposal" />\n'
            '<meta name="report-date" content="2026-09-01">\n'
            '<meta name="report-title" content="Proposal">\n'
            '<meta name="report-author" content="team">\n'
            '<meta name="report-kpi-summary" content="ready">\n'
            '<meta name="report-related-issues" content="7, #8">\n'
        ),
        "docs/research/nested/notes.md": "# Plain notes\n\nNo frontmatter.\n",
        "audit/fallback.md": "---\nstatus: false\ntitle: null\n---\n# Fallback title\n",
        "docs/research/malformed.md": "---\ntitle: [broken\n---\n# Malformed title\n",
        "docs/research/long.md": "# Head title\n" + "body\n" * 2000 + "# Late title\n",
        "docs/archive/old.md": "# Excluded archive\n",
        "docs/resources/podcasts/raw/episode.md": "# Excluded raw source\n",
        "docs/research/.hidden.md": "# Hidden file\n",
        "docs/research/.hidden/note.md": "# Hidden directory\n",
        "docs/research/ignored.txt": "# Wrong extension\n",
    }
    for relative, content in files.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        os.utime(path, ns=(946684800000000000, 946684800000000000))

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 10, 3, tzinfo=UTC)

    # Only generated_at is request-time dependent; freeze it for byte comparison.
    monkeypatch.setattr(docs_router, "datetime", FrozenDatetime)
    return fixture_context(tmp_path)


@pytest.mark.parametrize(
    "query",
    [
        "",
        "?type=html",
        "?type=md",
        "?class=handoff&status=green&author=codex&date_from=2026-10-01",
        "?date_from=2026-09-01",
    ],
)
def test_artifacts_response_bytes_match_before_optimization(
    artifact_context: MonitorContext, monkeypatch: pytest.MonkeyPatch, query: str
) -> None:
    app = FastAPI()
    app.include_router(artifacts_router.router, prefix="/api/artifacts")
    app.dependency_overrides[get_ctx] = lambda: artifact_context
    with TestClient(app) as client:
        with monkeypatch.context() as baseline:
            # The original collector and parsers are unchanged. Restore its
            # original relative-path operation, including resolved containment,
            # to produce the pre-change response on exactly the same inputs.
            baseline.setattr(
                docs_router, "_relative_to_root", lambda path, root: path.relative_to(root).as_posix()
            )
            before = client.get(f"/api/artifacts/html{query}")
        after = client.get(f"/api/artifacts/html{query}")
    assert before.status_code == after.status_code == 200
    assert after.content == before.content
    if not query:
        assert after.json()["total"] == 6


def test_docs_resolved_containment_rejects_escape(tmp_path: Path) -> None:
    root = tmp_path / "approved"
    root.mkdir()
    outside = tmp_path / "approved-sibling"
    outside.mkdir()
    target = outside / "outside.md"
    target.write_text("outside", encoding="utf-8")
    link = root / "escape.md"
    link.symlink_to(target)
    for path in (link, target, root / ".." / "approved-sibling" / "outside.md"):
        with pytest.raises(HTTPException) as error:
            docs_router._assert_under_root(path, root)
        assert error.value.status_code == 403

    inside = root / "inside.md"
    inside.write_text("inside", encoding="utf-8")
    link.unlink()
    link.symlink_to(inside)
    docs_router._assert_under_root(link, root)
    logical_root = tmp_path / "logical"
    logical_root.symlink_to(root, target_is_directory=True)
    docs_router._assert_under_root(logical_root / "inside.md", logical_root)
    assert docs_router._relative_to_root(logical_root / "inside.md", logical_root) == "inside.md"


def test_artifacts_html_pages_newest_first_and_filters_search_on_server(
    artifact_context: MonitorContext,
) -> None:
    """Defect class: /api/artifacts/html ignored paging and search params, forcing a full-index page (#13446)."""
    app = FastAPI()
    app.include_router(artifacts_router.router, prefix="/api/artifacts")
    app.dependency_overrides[get_ctx] = lambda: artifact_context
    with TestClient(app) as client:
        page1 = client.get("/api/artifacts/html?limit=2&offset=0")
        page2 = client.get("/api/artifacts/html?limit=2&offset=2")
        searched = client.get("/api/artifacts/html?limit=10&q=proposal")
        filtered = client.get(
            "/api/artifacts/html?limit=10&class=handoff&status=green&author=codex&date_from=2026-10-01"
        )

    assert page1.status_code == page2.status_code == searched.status_code == filtered.status_code == 200
    body1, body2 = page1.json(), page2.json()
    assert body1["total"] == body1["index_total"] == 6
    assert len(body1["artifacts"]) == 2
    assert len(body2["artifacts"]) == 2
    assert {a["path"] for a in body1["artifacts"]}.isdisjoint({a["path"] for a in body2["artifacts"]})
    assert body1["artifacts"][0]["date"] >= body1["artifacts"][1]["date"] >= body2["artifacts"][0]["date"]
    assert "unknown" not in body1["facets"]["statuses"]
    assert "green" in body1["facets"]["statuses"]
    assert "handoff" in body1["facets"]["classes"]

    search_body = searched.json()
    assert search_body["total"] == 1
    assert search_body["index_total"] == 6
    assert search_body["artifacts"][0]["title"] == "Proposal"
    assert "handoff" in search_body["facets"]["classes"]

    filtered_body = filtered.json()
    assert filtered_body["total"] == 1
    assert filtered_body["artifacts"][0]["path"] == "docs/handoffs/session.md"
