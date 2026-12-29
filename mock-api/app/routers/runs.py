import os
import statistics

from fastapi import APIRouter

from .. import logic
from ..models import now_iso, store
from ..schemas import RunIn

router = APIRouter(tags=["runs"])


@router.post("/api/runs", status_code=201)
def log_run(body: RunIn):
    cost = logic.estimated_cost_usd(
        body.input_tokens, body.output_tokens,
        float(os.getenv("LLM_INPUT_PRICE_PER_1M", "0")),
        float(os.getenv("LLM_OUTPUT_PRICE_PER_1M", "0")),
    )
    row = {"id": store.next_id("runs"), "workflow_name": body.workflow_name,
           "execution_ref": body.execution_ref, "input_hash": logic.input_hash(body.input_payload),
           "status": body.status, "started_at": now_iso(), "finished_at": now_iso(),
           "duration_ms": body.duration_ms, "llm_model": body.llm_model,
           "input_tokens": body.input_tokens, "output_tokens": body.output_tokens,
           "estimated_cost_usd": cost,
           "manual_minutes_saved": logic.MANUAL_MINUTES.get(body.workflow_name, 0) if body.status == "success" else 0,
           "error_code": body.error_code, "is_synthetic": True}
    store.runs.append(row)
    return row


@router.get("/api/runs")
def list_runs(workflow_name: str | None = None, status: str | None = None):
    rows = store.runs
    if workflow_name:
        rows = [r for r in rows if r["workflow_name"] == workflow_name]
    if status:
        rows = [r for r in rows if r["status"] == status]
    return {"items": rows, "count": len(rows), "data_label": "Synthetic demo data"}


def _pct(values: list[int], q: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    return s[min(len(s) - 1, int(q * len(s)))]


@router.get("/api/metrics/summary")
def metrics_summary():
    by_workflow: dict[str, dict] = {}
    for name in logic.MANUAL_MINUTES:
        rows = [r for r in store.runs if r["workflow_name"] == name]
        durations = [r["duration_ms"] for r in rows]
        by_workflow[name] = {
            "runs": len(rows),
            "success_rate": round(sum(r["status"] == "success" for r in rows) / len(rows), 4) if rows else None,
            "p50_ms": statistics.median(durations) if durations else None,
            "p95_ms": _pct(durations, 0.95),
            "estimated_cost_usd": round(sum(r["estimated_cost_usd"] for r in rows), 8),
            "manual_minutes_saved": sum(r["manual_minutes_saved"] for r in rows),
        }
    return {"workflows": by_workflow, "total_runs": len(store.runs),
            "pending_approvals": sum(a["status"] == "pending" for a in store.approvals),
            "outbox_queued_mock": len(store.outbox), "data_label": "Synthetic demo data"}
