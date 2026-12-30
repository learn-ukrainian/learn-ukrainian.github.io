from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from lu_machinery.api import docs_router
from lu_machinery.api.main import app
from lu_machinery.api.monitor_context import fixture_context, production_context


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def controlled_docs_tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    safe_root = tmp_path / "safe-root"
    outside_root = tmp_path / "outside-root"
    safe_root.mkdir()
    outside_root.mkdir()

    (safe_root / "file.html").write_text("<!doctype html><title>safe</title>", encoding="utf-8")
    (safe_root / "script.py").write_text("print('blocked')", encoding="utf-8")
    (safe_root / "deploy.sh").write_text("echo blocked", encoding="utf-8")
    (safe_root / "config.env").write_text("SECRET=blocked", encoding="utf-8")
    (safe_root / ".hidden.html").write_text("hidden", encoding="utf-8")
    (outside_root / "secret.html").write_text("secret outside root", encoding="utf-8")
    (safe_root / "escape.html").symlink_to(outside_root / "secret.html")

    dashboards = tmp_path / "dashboards"
    dashboards.mkdir()
    (dashboards / "artifacts.html").write_text("<!doctype html><title>Artifacts</title>", encoding="utf-8")

    ctx = fixture_context(tmp_path).with_roots(effective_roots={"safe": safe_root}, dashboards_dir=dashboards)
    monkeypatch.setattr(app.state, "ctx", ctx)

    return {"safe": safe_root, "outside": outside_root}


@pytest.fixture()
def controlled_client(controlled_docs_tree: dict[str, Path]) -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


def _first_allowed_file(root_path: Path) -> Path:
    candidates = [
        path
        for path in root_path.rglob("*")
        if path.is_file()
        and path.suffix.lower() in docs_router._MIME_TYPES
        and not any(part.startswith(".") for part in path.relative_to(root_path).parts)
    ]
    candidates.sort(key=lambda path: (path.suffix.lower() != ".html", path.as_posix()))
    if not candidates:
        pytest.skip(f"no allowed documentation artifact under {root_path} (likely empty root post-cleanup)")
    return candidates[0]


@pytest.mark.parametrize("root_key", list(docs_router.build_allowed_roots(Path("."))))
def test_docs_router_serves_allowed_root_files(client: TestClient, root_key: str):
    ctx = production_context()
    root_path = ctx.roots.effective_roots[root_key]
    file_path = _first_allowed_file(root_path)
    artifact_path = f"/artifacts/{root_key}/{file_path.relative_to(root_path).as_posix()}"

    response = client.get(quote(artifact_path, safe="/"))

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(docs_router._MIME_TYPES[file_path.suffix.lower()])
    assert response.headers["cache-control"] == "max-age=300, must-revalidate"


def test_docs_router_includes_proposals_and_poc(client: TestClient):
    """Keep proposals and proof-of-concept reports in the public file roots."""
    response = client.get("/files/")
    assert response.status_code == 200
    paths = {root["path"] for root in response.json()["roots"]}
    assert {"docs/proposals", "docs/poc"} <= paths


def test_docs_router_serves_symlinked_root_with_logical_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    real_docs_root = tmp_path / "real-docs"
    reports_root = real_docs_root / "reports"
    logical_root = tmp_path / "runtime" / "release" / ("a" * 40)
    dashboards_root = logical_root / "dashboards"
    reports_root.mkdir(parents=True)
    logical_root.mkdir(parents=True)
    dashboards_root.mkdir()
    (reports_root / "report.md").write_text("# Report\n", encoding="utf-8")
    (dashboards_root / "artifacts.html").write_text(
        "<!doctype html><title>Artifacts</title>", encoding="utf-8"
    )

    (logical_root / "docs").symlink_to(real_docs_root, target_is_directory=True)

    roots = {"docs/reports": logical_root / "docs" / "reports"}
    ctx = fixture_context(logical_root).with_roots(effective_roots=roots, dashboards_dir=dashboards_root)
    monkeypatch.setattr(app.state, "ctx", ctx)

    client = TestClient(app, raise_server_exceptions=False)

    root_response = client.get("/artifacts/?format=json")
    assert root_response.status_code == 200
    assert root_response.json()["roots"] == [
        {"id": "docs/reports", "path": "docs/reports", "exists": True}
    ]

    listing_response = client.get("/artifacts/docs/reports?format=json")
    assert listing_response.status_code == 200
    listing = listing_response.json()
    assert listing["items"][0]["path"] == "docs/reports/report.md"


@pytest.mark.parametrize(
    "path",
    [
        "/artifacts/../../../etc/passwd",
        "/artifacts/..%2f..%2f..%2fetc/passwd",
        "/artifacts/%2e%2e/%2e%2e/%2e%2e/etc/passwd",
    ],
)
def test_docs_router_blocks_traversal_variants(controlled_client: TestClient, path: str):
    response = controlled_client.get(path)

    assert response.status_code in {403, 404}
    assert response.status_code < 500


def test_docs_router_blocks_symlink_escape(controlled_client: TestClient):
    response = controlled_client.get("/artifacts/safe/escape.html")

    assert response.status_code in {403, 404}
    assert "secret outside root" not in response.text


@pytest.mark.parametrize("filename", ["script.py", "deploy.sh", "config.env"])
def test_docs_router_blocks_forbidden_extensions(controlled_client: TestClient, filename: str):
    response = controlled_client.get(f"/artifacts/safe/{filename}")

    assert response.status_code in {403, 404}


def test_docs_router_blocks_unapproved_root(controlled_client: TestClient):
    response = controlled_client.get("/artifacts/scripts/api/main.py")

    assert response.status_code in {403, 404}


def test_docs_router_blocks_hidden_file(controlled_client: TestClient):
    response = controlled_client.get("/artifacts/safe/.hidden.html")

    assert response.status_code in {403, 404}
    assert "hidden" not in response.text


# ── New tests for MD artifact support (#2106) ──
