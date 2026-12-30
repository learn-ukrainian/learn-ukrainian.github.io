"""Tests for dashboard data generation and HTML validation."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# The learn-ukrainian pages live in the product package (Monitor split, C-4687).
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "generate_mdx"))


# ── Data parsing tests ──────────────────────────────────────────


class TestParseWordCount:
    def setup_method(self):
        from generate_playground_data import parse_word_count

        self.parse = parse_word_count

    def test_standard_format(self):
        count, target = self.parse("3375/3000 (raw: 3539)")
        assert count == 3375
        assert target == 3000


# ── HTML validation tests ───────────────────────────────────────


def _published_summary(*, total: int = 80, published_mdx: int = 55, research_done: int = 40) -> dict:
    return {
        "generated_at": "2026-08-18T16:20:00Z",
        "tracks": {
            "a1": {
                "total": total,
                "generated_md": 0,
                "published_mdx": published_mdx,
                "research_done": research_done,
                "audit_passing": 0,
                "content_done": 0,
                "audit_stale": 0,
                "reviewed": 0,
                "final_review_done": 0,
                "prompt_reviewed": 0,
                "is_seminar": False,
                "module_source": "curriculum.yaml",
            }
        },
    }


class TestOverviewLastGoodHonesty:
    """#7024: cold last-good + published_mdx must not report missing=total."""

    def setup_method(self):
        import scripts.project_api.dashboard_router as dashboard_router

        dashboard_router.reset_overview_state_for_tests()

    def teardown_method(self):
        import scripts.project_api.dashboard_router as dashboard_router

        dashboard_router.reset_overview_state_for_tests()

    def _client(self):
        from fastapi.testclient import TestClient
        from lu_machinery.api.main import app

        return TestClient(app, raise_server_exceptions=False)

    def test_cold_process_published_is_not_all_missing(self, monkeypatch, tmp_path):
        import scripts.project_api.dashboard_router as dashboard_router

        monkeypatch.setenv(
            dashboard_router.DASHBOARD_OVERVIEW_LAST_GOOD_ENV,
            str(tmp_path / "overview_last_good.json"),
        )
        monkeypatch.setattr(
            dashboard_router,
            "_peek_state_summary",
            lambda *_a, **_k: (_published_summary(), "hit", 0.0),
        )
        monkeypatch.setattr(dashboard_router, "_schedule_overview_refresh", lambda *_a, **_k: None)

        before = {
            "pass": 0,
            "missing": 1932,
            "total": 1932,
            "published_mdx": 0,
            "generated_md": 0,
        }
        resp = self._client().get("/api/dashboard/overview")
        assert resp.status_code == 200
        data = resp.json()
        totals = data["totals"]
        assert before["missing"] == before["total"]
        assert totals["pass"] == 0
        assert totals["published_mdx"] == 55
        assert totals["missing"] < totals["total"]
        assert totals["missing"] != totals["total"]
        a1 = next(track for track in data["tracks"] if track["id"] == "a1")
        assert a1["stats"]["missing"] == 80 - 55
        assert a1["stats"]["pass"] == 0
        assert a1["stats"]["research"]["total"] == 40
        assert data["meta"].get("track_scan") == "skipped"
        assert data["meta"].get("refreshing") is True

    def test_bounce_reloads_persisted_last_good(self, monkeypatch, tmp_path):
        import scripts.project_api.dashboard_router as dashboard_router

        last_good_path = tmp_path / "overview_last_good.json"
        monkeypatch.setenv(
            dashboard_router.DASHBOARD_OVERVIEW_LAST_GOOD_ENV,
            str(last_good_path),
        )
        payload = {
            "tracks": [
                {
                    "id": "a1",
                    "name": "A1",
                    "module_count": 80,
                    "published_mdx": 55,
                    "generated_md": 0,
                    "stats": {
                        "pass": 0,
                        "missing": 80,
                        "content_complete": 0,
                        "fail": 0,
                        "unaudited": 0,
                        "research": {"total": 40},
                    },
                }
            ],
            "totals": {
                "pass": 0,
                "missing": 80,
                "total": 80,
                "published_mdx": 0,
                "content_complete": 0,
                "fail": 0,
                "unaudited": 0,
            },
            "meta": {"track_scan": "hit", "source": "fs:dashboard-summary+state-summary"},
            "timestamp": "2026-08-18T16:21:47Z",
        }
        dashboard_router.persist_overview_last_good(payload)
        dashboard_router.simulate_overview_process_bounce_for_tests()
        monkeypatch.setattr(dashboard_router, "_schedule_overview_refresh", lambda *_a, **_k: None)
        monkeypatch.setattr(
            dashboard_router,
            "_peek_state_summary",
            lambda *_a, **_k: (_published_summary(), "hit", 0.0),
        )

        resp = self._client().get("/api/dashboard/overview")
        assert resp.status_code == 200
        data = resp.json()
        assert data["totals"]["pass"] == 0
        assert data["totals"]["published_mdx"] == 55
        assert data["totals"]["missing"] == 25
        assert data["totals"]["missing"] != data["totals"]["total"]
        assert data["meta"]["track_scan"] == "stale"
        assert not data["meta"].get("refreshing")

    def test_reset_never_leaves_a_slow_refresh_worker_writing(self, monkeypatch, tmp_path):
        """Defect class: a bounded join lets a slow refresh write after the reset returns."""
        import threading

        from lu_machinery.api.state_helpers import cache_get_with_age

        import scripts.project_api.dashboard_router as dashboard_router

        last_good_path = tmp_path / "overview_last_good.json"
        monkeypatch.setenv(dashboard_router.DASHBOARD_OVERVIEW_LAST_GOOD_ENV, str(last_good_path))
        release = threading.Event()
        payload = {
            "tracks": [{"id": "a1", "module_count": 1}],
            "totals": {"total": 1},
            "meta": {},
        }

        def slow_scan(_ctx=None):
            release.wait(timeout=30)
            return payload

        monkeypatch.setattr(dashboard_router, "_build_overview_payload_from_scans", slow_scan)
        dashboard_router._schedule_overview_refresh()
        worker = next(iter(dashboard_router._overview_refresh_threads.values()))
        assert worker.is_alive()
        # Outlasts any bounded join the reset could use; the worker is real and slow.
        releaser = threading.Timer(2.5, release.set)
        releaser.start()
        try:
            dashboard_router.reset_overview_state_for_tests()
            assert not worker.is_alive()
            worker.join()
            assert dashboard_router._overview_last_good_by_scope == {}
            assert dashboard_router._overview_disk_loaded_by_scope == {}
            assert cache_get_with_age(dashboard_router._overview_cache_key(), ttl=60.0) is None
        finally:
            releaser.cancel()
            release.set()
            worker.join()

    @pytest.mark.parametrize("cached", [False, True])
    @pytest.mark.parametrize("source_age", [30, 61, 46800, None])
    def test_source_age_not_cache_age_and_stale_source_labelled(self, monkeypatch, tmp_path, cached, source_age):
        """Defect class: a newly cached old snapshot reports age zero and fresh."""
        from datetime import UTC, datetime, timedelta

        import scripts.project_api.dashboard_router as dashboard_router

        now = datetime(2026, 11, 14, 6, 0, tzinfo=UTC)

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return now

        monkeypatch.setattr(dashboard_router, "datetime", Clock)
        monkeypatch.setenv(dashboard_router.DASHBOARD_OVERVIEW_LAST_GOOD_ENV, str(tmp_path / "last-good.json"))
        monkeypatch.setattr(dashboard_router, "_schedule_overview_refresh", lambda *_a, **_k: None)
        summary = _published_summary()
        generated_at = (now - timedelta(seconds=source_age)).isoformat() if source_age is not None else None
        payload = {
            "tracks": [{"id": "a1", "module_count": 80, "stats": {"missing": 25}}],
            "totals": {"total": 80},
            "meta": {"generated_at": generated_at, "age_s": 0.0},
        }
        # An unrelated, fresh state-summary cache must not reset the track scan age.
        monkeypatch.setattr(dashboard_router, "_peek_state_summary", lambda *_a, **_k: (summary, "hit", 0.0))
        if cached:
            monkeypatch.setattr(dashboard_router, "cache_get_with_age", lambda *_a, **_k: (payload, 0.0))
        else:
            dashboard_router.persist_overview_last_good(payload)
        response = self._client().get("/api/dashboard/overview")
        assert response.status_code == 200
        meta = response.json()["meta"]
        assert meta["generated_at"] == generated_at
        assert meta["age_s"] == source_age
        assert meta["stale"] is (not cached or source_age is None or source_age > 60)


def test_blocking_product_routes_are_sync_unless_they_await_more_than_a_thread():
    """Defect class: an async route with no await, or only asyncio.to_thread, blocked the loop.

    A route may stay async only when it awaits a websocket, the async cache,
    or another real await. FastAPI runs every other route on its threadpool.
    """
    import ast
    import inspect
    import textwrap

    from fastapi.routing import APIRoute

    from scripts.project_api.entry import ROUTERS

    failures: list[str] = []
    for mount in ROUTERS:
        for route in mount.router.routes:
            if not isinstance(route, APIRoute):
                continue
            endpoint = route.endpoint
            if not inspect.iscoroutinefunction(endpoint):
                continue
            tree = ast.parse(textwrap.dedent(inspect.getsource(endpoint)))
            names: list[str] = []
            for node in ast.walk(tree):
                if not isinstance(node, ast.Await) or not isinstance(node.value, ast.Call):
                    continue
                func = node.value.func
                if isinstance(func, ast.Attribute):
                    names.append(func.attr)
                elif isinstance(func, ast.Name):
                    names.append(func.id)
            if not names or set(names) <= {"to_thread"}:
                failures.append(f"{endpoint.__module__}.{endpoint.__name__} awaits {names or 'nothing'}")
    assert failures == []
