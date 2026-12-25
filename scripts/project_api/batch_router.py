"""Active module builds (``/api/batch/active``) and the batch heartbeat websocket."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from lu_machinery.api.monitor_context import MonitorContext, get_ctx

router = APIRouter()


@router.get("/api/batch/active")
def get_active_orchestration(ctx: MonitorContext = Depends(get_ctx)):
    active: list[dict[str, Any]] = []
    if not ctx.roots.curriculum_root.exists():
        return active
    for track_dir in ctx.roots.curriculum_root.iterdir():
        if not track_dir.is_dir():
            continue
        orch_dir = track_dir / "orchestration"
        if not orch_dir.exists():
            continue
        for module_dir in orch_dir.iterdir():
            if not module_dir.is_dir():
                continue
            latest_mtime = 0.0
            for f in module_dir.iterdir():
                if f.is_file():
                    latest_mtime = max(latest_mtime, f.stat().st_mtime)
            if (datetime.now().timestamp() - latest_mtime) < 900:
                active.append(
                    {
                        "slug": module_dir.name,
                        "track": track_dir.name,
                        "seconds_ago": int(datetime.now().timestamp() - latest_mtime),
                    }
                )
    return active


# ==================== WEBSOCKET ====================


@router.websocket("/ws/batch")
async def batch_websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_json({"type": "heartbeat"})
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        pass
