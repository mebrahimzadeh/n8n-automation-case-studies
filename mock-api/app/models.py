"""In-memory demo store. In Docker, PostgreSQL holds n8n state and the
demo schema is created by db/init.sql; the mock API keeps its synthetic
records in memory so the demo runs identically with or without a database.
Synthetic demo data only."""
from __future__ import annotations

import itertools
from datetime import datetime, timezone

from . import seed_data


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self) -> None:
        seed = seed_data.all_seed()
        self.inventory = {i["sku"]: dict(i) for i in seed["inventory"]}
        self.knowledge = seed["knowledge"]
        self.sales_daily = seed["sales_daily"]
        self.competitor_snapshots = seed["competitor_snapshots"]
        self.leads: list[dict] = []
        self.orders: list[dict] = []
        self.appointments: list[dict] = []
        self.approvals: list[dict] = []
        self.outbox: list[dict] = []
        self.runs: list[dict] = []
        self._ids = {k: itertools.count(1) for k in
                     ["leads", "orders", "appointments", "approvals", "outbox", "runs"]}

    def next_id(self, kind: str) -> int:
        return next(self._ids[kind])


store = Store()
