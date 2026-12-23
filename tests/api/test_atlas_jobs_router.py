"""The Atlas job module loader and the host-load cache behind ``ATLAS_PROVIDER``."""

from __future__ import annotations

import asyncio
import json
import sys
import threading
import time
from types import ModuleType

import pytest

from scripts.lexicon.runner import atlas_job
from scripts.project_api import atlas_jobs_router as router_mod


@pytest.mark.parametrize("name", [None, "sqlite3", "scripts._sqlite3", "scripts.Bad", ".scripts.api", "scripts/a", "scripts.a:main"])
def test_jobs_loader_refuses_malformed_names(tmp_path, monkeypatch, name):
    path = tmp_path / "monitor_jobs.v1.json"
    path.write_text(json.dumps({"module": name}))
    monkeypatch.setattr(router_mod, "_MONITOR_JOBS_ENTRY_PATH", path)
    with pytest.raises(ImportError):
        router_mod._load_monitor_jobs()


def test_jobs_loader_refuses_bad_json_and_missing_module(tmp_path, monkeypatch):
    path = tmp_path / "monitor_jobs.v1.json"
    monkeypatch.setattr(router_mod, "_MONITOR_JOBS_ENTRY_PATH", path)
    path.write_text("{")
    with pytest.raises(json.JSONDecodeError):
        router_mod._load_monitor_jobs()
    path.write_text(json.dumps({"module": "scripts.lexicon.no_such_jobs_module"}))
    with pytest.raises(ModuleNotFoundError):
        router_mod._load_monitor_jobs()


def test_jobs_loader_reuses_module_and_refuses_foreign_cache(monkeypatch, tmp_path):
    name = "scripts.lexicon.monitor_jobs"
    pinned = router_mod.monitor_jobs
    assert router_mod._load_monitor_jobs() is pinned
    foreign = ModuleType(name)
    foreign.__file__ = str(tmp_path / "foreign.py")
    monkeypatch.setitem(sys.modules, name, foreign)
    with pytest.raises(ImportError, match="not a file in this checkout"):
        router_mod._load_monitor_jobs()
    assert router_mod.monitor_jobs is pinned


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ATLAS_JOB_REGISTRY", str(tmp_path))
    monkeypatch.setenv("ATLAS_RUN_ROOT", "/tmp/atlas-run-root")
    fake = atlas_job.FakeHostAdapter()
    atlas_job.set_host_adapter(fake)
    yield fake
    atlas_job.set_host_adapter(None)


def _load(*hosts: str, fresh: bool = False) -> dict[str, dict]:
    """Read several hosts at once, as the occupancy view does."""

    async def read() -> list[dict]:
        return await asyncio.gather(
            *(router_mod.ATLAS_PROVIDER.host_load_entry_async(host, fresh=fresh) for host in hosts)
        )

    try:
        return dict(zip(hosts, asyncio.run(read()), strict=True))
    finally:
        router_mod.clear_host_load_cache()


def test_load_dead_host_isolation(
    _isolate: atlas_job.FakeHostAdapter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    router_mod.clear_host_load_cache()
    live_host, dead_host = "job-box", "teach-box"
    original_host_load = _isolate.host_load

    def host_load(host: str) -> dict:
        if host == dead_host:
            raise ConnectionError("unreachable")
        return original_host_load(host)

    monkeypatch.setattr(_isolate, "host_load", host_load)
    router_mod.set_host_load_cache(live_host, _isolate.host_load(live_host))

    hosts = _load(live_host, dead_host)
    assert hosts[live_host]["status"] == "fresh"
    assert hosts[dead_host]["status"] == "unavailable"
    assert hosts[dead_host]["error"] == "unreachable"
    # Never zero-fill healthy metrics on unavailable host
    assert "cpu_count" not in hosts[dead_host]
    assert "mem" not in hosts[dead_host]


def test_load_awaits_missing_expired_and_fresh_probes(
    _isolate: atlas_job.FakeHostAdapter,
) -> None:
    router_mod.clear_host_load_cache()
    expired = _isolate.host_load("job-box")
    expired["cpu_count"] = 1
    router_mod.set_host_load_cache(
        "job-box",
        expired,
        mono_ts=time.monotonic() - router_mod.HOST_LOAD_MAX_STALE_S - 1.0,
    )

    hosts = _load("job-box", "teach-box")
    assert hosts["job-box"]["status"] == "fresh"
    assert hosts["job-box"]["cpu_count"] == 4
    assert hosts["teach-box"]["status"] == "fresh"
    assert hosts["teach-box"]["cpu_count"] == 4

    cached = _isolate.host_load("job-box")
    cached["cpu_count"] = 1
    router_mod.set_host_load_cache("job-box", cached)
    fresh_host = _load("job-box", fresh=True)["job-box"]
    assert fresh_host["status"] == "fresh"
    assert fresh_host["cpu_count"] == 4


def test_load_entry_awaits_an_inflight_probe(
    _isolate: atlas_job.FakeHostAdapter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    router_mod.clear_host_load_cache()
    probe_started = threading.Event()
    release_probe = threading.Event()
    calls = 0
    original_host_load = _isolate.host_load

    def host_load(host: str) -> dict:
        nonlocal calls
        calls += 1
        probe_started.set()
        assert release_probe.wait(timeout=1.0)
        return original_host_load(host)

    monkeypatch.setattr(_isolate, "host_load", host_load)

    async def exercise() -> dict:
        scheduled = router_mod._schedule_host_load_refresh("job-box")
        assert scheduled is not None
        assert await asyncio.to_thread(probe_started.wait, 1.0)

        waiting_entry = asyncio.create_task(router_mod._get_host_load_entry_async("job-box"))
        await asyncio.sleep(0)
        assert not waiting_entry.done()

        release_probe.set()
        return await waiting_entry

    try:
        entry = asyncio.run(exercise())
        assert calls == 1
        assert entry["status"] == "fresh"
        assert entry["cpu_count"] == 4
    finally:
        release_probe.set()
        router_mod.clear_host_load_cache()


def test_failed_probe_backoff_blocks_ordinary_read(
    _isolate: atlas_job.FakeHostAdapter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failed collect must not be retried by the next GET (#7074)."""
    router_mod.clear_host_load_cache()
    monkeypatch.setattr(router_mod, "HOST_LOAD_REFRESH_AFTER_S", 0.2)
    calls = 0

    def host_load(host: str) -> dict:
        del host
        nonlocal calls
        calls += 1
        raise RuntimeError("down")

    monkeypatch.setattr(_isolate, "host_load", host_load)
    router_mod.set_host_load_cache(
        "atlas-runner",
        {"cpu_count": 4, "loadavg": [0.1, 0.1, 0.1]},
        mono_ts=time.monotonic() - 1.0,
    )

    async def exercise() -> None:
        router_mod._get_host_load_entry("atlas-runner")
        task = router_mod._HOST_LOAD_TASKS.get("atlas-runner")
        assert task is not None
        await asyncio.shield(task)
        assert calls == 1
        router_mod._get_host_load_entry("atlas-runner")
        await asyncio.sleep(0.02)
        assert calls == 1
        assert router_mod._HOST_LOAD_TASKS.get("atlas-runner") in (None, task)

    try:
        asyncio.run(exercise())
    finally:
        router_mod.clear_host_load_cache()


def test_load_refresh_starts_inside_fresh_window(
    _isolate: atlas_job.FakeHostAdapter,
) -> None:
    router_mod.clear_host_load_cache()
    router_mod.set_host_load_cache(
        "atlas-runner",
        _isolate.host_load("atlas-runner"),
        mono_ts=time.monotonic() - 20.0,
    )

    async def exercise() -> tuple[dict, dict]:
        first = router_mod._get_host_load_entry("atlas-runner")
        task = router_mod._HOST_LOAD_TASKS.get("atlas-runner")
        assert task is not None
        await asyncio.shield(task)
        second = router_mod._get_host_load_entry("atlas-runner")
        return first, second

    try:
        first, second = asyncio.run(exercise())
        assert first["status"] == "fresh"
        assert 19.0 <= first["age_seconds"] <= 22.0
        assert second["status"] == "fresh"
        assert second["age_seconds"] < 5.0
    finally:
        router_mod.clear_host_load_cache()


def test_load_heartbeat_boundary_stays_fresh_while_probe_runs(
    _isolate: atlas_job.FakeHostAdapter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    router_mod.clear_host_load_cache()
    probe_started = threading.Event()
    release_probe = threading.Event()
    original_host_load = _isolate.host_load

    def host_load(host: str) -> dict:
        probe_started.set()
        assert release_probe.wait(timeout=1.0)
        return original_host_load(host)

    monkeypatch.setattr(_isolate, "host_load", host_load)
    router_mod.set_host_load_cache(
        "atlas-runner",
        original_host_load("atlas-runner"),
        mono_ts=time.monotonic() - 31.0,
    )

    async def exercise() -> dict:
        entry = router_mod._get_host_load_entry("atlas-runner")
        assert await asyncio.to_thread(probe_started.wait, 1.0)
        return entry

    try:
        entry = asyncio.run(exercise())
        assert entry["status"] == "fresh"
        assert 30.0 <= entry["age_seconds"] <= 33.0
        assert "cpu_count" in entry
    finally:
        release_probe.set()
        router_mod.clear_host_load_cache()


def test_load_stale_while_revalidate_cache_lifecycle(
    _isolate: atlas_job.FakeHostAdapter,
) -> None:
    router_mod.clear_host_load_cache()
    now_mono = time.monotonic()

    # 1. Fresh cache: age <= 30s
    router_mod.set_host_load_cache(
        "atlas-runner",
        _isolate.host_load("atlas-runner"),
        mono_ts=now_mono - 10.0,
    )
    entry = router_mod._get_host_load_entry("atlas-runner")
    assert entry["status"] == "fresh"
    assert 9.0 <= entry["age_seconds"] <= 12.0

    # 2. Stale cache: 30s < age <= 300s
    router_mod.set_host_load_cache(
        "atlas-runner",
        _isolate.host_load("atlas-runner"),
        mono_ts=now_mono - 60.0,
    )
    entry_stale = router_mod._get_host_load_entry("atlas-runner")
    assert entry_stale["status"] == "stale"
    assert 59.0 <= entry_stale["age_seconds"] <= 62.0
    assert "cpu_count" in entry_stale

    # 3. Expired cache: age > 300s -> unavailable
    router_mod.set_host_load_cache(
        "atlas-runner",
        _isolate.host_load("atlas-runner"),
        mono_ts=now_mono - 350.0,
    )
    entry_expired = router_mod._get_host_load_entry("atlas-runner")
    assert entry_expired["status"] == "unavailable"
    assert entry_expired["error"] == "unreachable"
