"""Monitor health, the proxy overview and the Teacher route boundary."""

import importlib.metadata

import pytest
from fastapi.testclient import TestClient
from lu_machinery.api.main import app
from lu_machinery.api.monitor_context import fixture_context

pytestmark = pytest.mark.reads_content

client = TestClient(app, raise_server_exceptions=False)

@pytest.fixture
def curriculum_client(tmp_path, monkeypatch):
    ctx = fixture_context(tmp_path)
    ctx.roots.curriculum_root.mkdir(parents=True)
    (ctx.roots.curriculum_root / "curriculum.yaml").write_text(
        "levels:\n"
        "  a1:\n"
        "    modules: [hello, goodbye]\n"
        "  hist:\n"
        "    type: track\n"
        "    modules: [history-intro]\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(app.state, "ctx", ctx)
    return client


# ==================== Endpoint tests ====================


class TestHealthEndpoint:
    """GET /api/health returns server status."""

    def test_has_required_fields(self):
        data = client.get("/api/health").json()
        assert data["status"] == "ok"
        assert "version" in data
        assert data["machinery_version"] == importlib.metadata.version("lu-machinery")
        assert "uptime_seconds" in data
        assert isinstance(data["uptime_seconds"], int)
        assert "instance" in data
        instance = data["instance"]
        assert isinstance(instance["host"], str)
        assert instance["host"]
        assert isinstance(instance["git_sha"], str)
        assert len(instance["git_sha"]) == 40
        assert instance["checkout_sha"] == instance["git_sha"]
        assert "serving_mode" in instance
        assert "serving_sha" in instance
        assert "codexbar" in data
        assert "scheduler_running" in data["codexbar"]
        assert data["codexbar"]["cache_ttl_s"] == 810.0

    def test_health_respects_lu_monitor_host_id(self, monkeypatch):
        monkeypatch.setenv("LU_MONITOR_HOST_ID", "host-explicit")
        data = client.get("/api/health").json()
        assert data["instance"]["host"] == "host-explicit"
        assert "serving_mode" in data["instance"]
        assert "checkout_sha" in data["instance"]

    @pytest.mark.parametrize("non_opaque_host_id", ["teacher.example.org", "host-job"])
    def test_health_never_echoes_a_non_opaque_lu_monitor_host_id(self, monkeypatch, non_opaque_host_id):
        # A real host name (a live FQDN) or a retired batch-host role
        # (RETIRED_HOST_IDS) must never leave /api/health verbatim, unlike a
        # freshly minted opaque id, which dashboards are designed to show.
        monkeypatch.setenv("LU_MONITOR_HOST_ID", non_opaque_host_id)
        data = client.get("/api/health").json()
        assert data["instance"]["host"] == "local"


class TestOrientPipelineSummary:
    """Orient still returns the summary that drives the proxy overview."""

    def test_has_freshness_meta_and_dossier_fields(self, curriculum_client):
        data = curriculum_client.get("/api/orient?sections=pipeline").json()["pipeline"]["summary"]
        meta = data["meta"]
        assert meta["source"] == "fs:plans+orchestration+artifacts+research"
        assert meta["cache"] in {"hit", "miss"}
        assert meta["stale_after_s"] == 60.0
        assert "dossier_done" in data["totals"]
        assert "published_mdx" in data["totals"]
        assert data["tracks"]["hist"]["profile"] == "seminar"
        assert data["tracks"]["hist"]["is_seminar"] is True


class TestDashboardOverviewEndpoint:
    """GET /api/dashboard/overview returns tracks."""

    def test_has_tracks_and_totals(self, curriculum_client):
        data = curriculum_client.get("/api/dashboard/overview").json()
        assert "tracks" in data
        assert "totals" in data
        assert "timestamp" in data

    def test_track_counts_match_state_summary(self, curriculum_client):
        summary = curriculum_client.get("/api/orient?sections=pipeline").json()["pipeline"]["summary"]
        overview = curriculum_client.get("/api/dashboard/overview").json()

        overview_counts = {track["id"]: track["module_count"] for track in overview["tracks"]}
        summary_counts = {track: stats["total"] for track, stats in summary["tracks"].items()}

        assert overview_counts == summary_counts
        # Retired aliases must not reappear once roster is manifest-derived (#5245).
        assert "lit-doc" not in overview_counts
        assert "lit-crimea" not in overview_counts
        assert "hist" in overview_counts
        assert overview_counts["hist"] == summary_counts["hist"]


# ==================== Router mounting tests ====================


class TestRouterMounting:
    """All routers are properly mounted in the app.

    Uses the generated OpenAPI spec to reliably detect mounted paths
    (app.routes introspection misses prefixed sub-router paths).
    """

    def _route_paths(self) -> set[str]:
        # OpenAPI paths are the source of truth for what the app actually serves.
        spec = app.openapi()
        return set(spec.get("paths", {}).keys())

    def test_hramatka_not_mounted_on_public_monitor(self):
        paths = self._route_paths()
        assert not any(p.startswith("/api/hramatka") for p in paths)


class TestPublicMonitorSurfacesAndBoundaries:
    """Validate status codes for public Monitor surfaces, legacy aliases, and service boundaries."""

    def test_hramatka_readyz_returns_404(self):
        resp = client.get("/api/hramatka/readyz")
        assert resp.status_code == 404
