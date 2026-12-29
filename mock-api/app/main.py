"""Mock API for the n8n automation case studies. Synthetic demo data only;
no real CRM, messaging, payment, or publishing integration exists here."""
from __future__ import annotations

import os
import time
import uuid
from collections import defaultdict

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import logic
from .models import store
from .routers import calendar, crm, messages, orders, runs

app = FastAPI(title="n8n automation mock API (Synthetic demo data)")
# The demo dashboard is served from a different local origin (port 3000);
# without CORS the browser blocks every dashboard fetch. Local origins only.
app.add_middleware(
    CORSMiddleware,
    # localhost plus private/LAN addresses on the demo ports only
    allow_origin_regex=(
        r"http://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+"
        r"|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+"
        r"|198\.19\.\d+\.\d+):(3000|5678)"
    ),
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)
app.include_router(crm.router)
app.include_router(orders.router)
app.include_router(calendar.router)
app.include_router(messages.router)
app.include_router(runs.router)

_hits: dict[str, list[float]] = defaultdict(list)
MAX_PAYLOAD = 64 * 1024


@app.middleware("http")
async def guard(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    if int(request.headers.get("content-length") or 0) > MAX_PAYLOAD:
        return JSONResponse(status_code=413, content={
            "error": {"code": "payload_too_large", "message": "payload over 64KiB"},
            "request_id": request_id})
    secret = os.getenv("WEBHOOK_SHARED_SECRET")
    if secret and request.method == "POST" and request.url.path.startswith("/api/"):
        if request.headers.get("x-webhook-secret") not in (None, secret):
            return JSONResponse(status_code=401, content={
                "error": {"code": "bad_webhook_secret", "message": "invalid shared secret"},
                "request_id": request_id})
    now = time.time()
    key = request.client.host if request.client else "local"
    _hits[key] = [t for t in _hits[key] if now - t < 60]
    if len(_hits[key]) > 600:
        return JSONResponse(status_code=429, content={
            "error": {"code": "rate_limited", "message": "too many requests"},
            "request_id": request_id})
    _hits[key].append(now)
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    return response


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"code": "error", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code,
                        content={"error": detail, "request_id": uuid.uuid4().hex[:12]})


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={
        "error": {"code": "validation_error", "message": "invalid payload", "details": str(exc.errors())},
        "request_id": uuid.uuid4().hex[:12]})


@app.get("/healthz")
def healthz():
    return {"status": "ok", "data_label": "Synthetic demo data"}


@app.get("/readyz")
def readyz():
    return {"status": "ready", "inventory_skus": len(store.inventory),
            "data_label": "Synthetic demo data"}


@app.get("/api/sales/daily")
def sales_daily(from_: str | None = None, to: str | None = None):
    rows = store.sales_daily
    if from_:
        rows = [r for r in rows if r["date"] >= from_]
    if to:
        rows = [r for r in rows if r["date"] <= to]
    kpis = logic.compute_kpis(rows)
    return {"items": rows, "count": len(rows), "kpis": kpis,
            "summary_fa": logic.manager_summary(kpis), "data_label": "Synthetic demo data"}


@app.get("/api/competitors/snapshots")
def competitor_snapshots():
    snaps = store.competitor_snapshots
    rounds = sorted({s["captured_at"] for s in snaps})
    changes = []
    if len(rounds) >= 2:
        changes = logic.diff_snapshots(
            [s for s in snaps if s["captured_at"] == rounds[-2]],
            [s for s in snaps if s["captured_at"] == rounds[-1]])
    return {"items": snaps, "count": len(snaps), "latest_changes": changes,
            "data_label": "Synthetic demo data"}


@app.post("/api/support/intent")
def support_intent(payload: dict):
    return {**logic.mock_detect_intent(payload.get("message", "")),
            "data_label": "Synthetic demo data"}
