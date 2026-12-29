import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    r = client.get("/healthz")
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert "x-request-id" in r.headers


def test_lead_hot_and_low_confidence():
    r = client.post("/api/leads", json={
        "phone": "09120000001", "message": "همین هفته قرارداد می‌بندیم، پرداخت آماده است",
        "budget_toman": 900_000_000})
    assert r.status_code == 201
    assert r.json()["category"] == "hot" and r.json()["status"] == "new"
    r2 = client.post("/api/leads", json={"phone": "09120000002", "message": "سلام"})
    assert r2.json()["status"] == "needs_review"
    approvals = client.get("/api/approvals", params={"status": "pending"}).json()
    assert approvals["count"] >= 1


def test_order_clean_and_unavailable():
    inv = client.get("/api/inventory/SKU-002")
    assert inv.status_code == 200
    # find a stocked sku via seed volumes: try a few
    sku = None
    for i in range(1, 31):
        item = client.get(f"/api/inventory/SKU-{i:03d}").json()
        if item["stock_qty"] >= 3:
            sku = item["sku"]
            break
    assert sku
    r = client.post("/api/orders", json={"customer_ref": "cust-x", "raw_text": f"سفارش: 2 x {sku}"})
    assert r.status_code == 201 and r.json()["status"] == "ready_for_invoice"
    assert r.json()["total_toman"] > r.json()["subtotal_toman"]
    r2 = client.post("/api/orders", json={"customer_ref": "cust-y", "raw_text": "شاید 1 x SKU-001 نامشخص؟؟"})
    assert r2.json()["status"] == "needs_review" and r2.json()["invoice_no"] is None


def test_booking_and_remind():
    slots = client.get("/api/calendar/slots", params={"date": "2026-12-30"}).json()["slots"]
    free = next(s for s in slots if s["available"])
    r = client.post("/api/appointments", json={
        "customer_ref": "cust-z", "service": "consultation", "starts_at": free["starts_at"]})
    assert r.status_code == 201
    dup = client.post("/api/appointments", json={
        "customer_ref": "cust-z", "starts_at": free["starts_at"]})
    assert dup.status_code == 409
    rem = client.post(f"/api/appointments/{r.json()['id']}/remind")
    assert rem.status_code == 200 and rem.json()["reminder_sent_at"]
    outbox = client.get("/api/messages/outbox").json()
    assert outbox["label"] == "Mock — not sent"


def test_approval_decide_and_runs_metrics():
    a = client.post("/api/approvals", json={
        "workflow_name": "05-competitor-seo-monitor", "reason": "publish_draft_review",
        "payload": {"draft": "synthetic"}}).json()
    d = client.post(f"/api/approvals/{a['id']}/decide", json={"decision": "approved"})
    assert d.json()["status"] == "approved"
    run = client.post("/api/runs", json={
        "workflow_name": "01-lead-followup", "status": "success", "duration_ms": 120})
    assert run.status_code == 201 and run.json()["manual_minutes_saved"] == 6
    metrics = client.get("/api/metrics/summary").json()
    assert metrics["workflows"]["01-lead-followup"]["runs"] >= 1


def test_sales_and_competitors():
    sales = client.get("/api/sales/daily").json()
    assert sales["count"] == 270 and "summary_fa" in sales
    comp = client.get("/api/competitors/snapshots").json()
    assert comp["count"] == 30 and comp["latest_changes"]


def test_error_format():
    r = client.get("/api/inventory/SKU-999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "unknown_sku"
    assert "request_id" in r.json()


def test_cors_allows_local_dashboard():
    r = client.get("/api/runs", headers={"Origin": "http://localhost:3000"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"
