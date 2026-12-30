"""Route and page contracts for the product half of the Monitor API (Monitor split, C-4687).

The machinery registry in ``lu_machinery.api.route_contracts`` owns the contract
types (OpenAPI serves the merged route table). These declarations cover the product
routes and pages and join that registry through the product contribution.
"""

from __future__ import annotations

from lu_machinery.api.route_contracts import PageContract, RouteContract

ROUTE_CONTRACTS: tuple[RouteContract, ...] = (
    RouteContract(
        "/api/dashboard/overview",
        "exact",
        "http",
        "Curriculum overview for the local proxy.",
        "Curriculum manifest, cached orient summary and background module scans.",
        "The overview reuses the 60-second orient summary. Its metadata reports the age and availability of the track scan.",
        ("local proxy",),
        "The file-backed curriculum commands provide track and module detail.",
        "medium if consumers treat it as canonical fresh state",
        "keep until the local proxy migrates",
    ),
    RouteContract(
        "/ws/batch",
        "exact",
        "websocket",
        "Legacy batch heartbeat stream.",
        "API process heartbeat loop.",
        "Sends {'type':'heartbeat'} every 5s while connected; no persisted state or cache.",
        ("legacy live monitors",),
        "Overlaps newer polling dashboards.",
        "medium because WebSockets are not visible in OpenAPI",
        "retain until websocket consumers are audited (NOTE: compat_keep; websocket heartbeat retained for legacy monitors)",
    ),
)

PAGE_CONTRACTS: tuple[PageContract, ...] = ()
