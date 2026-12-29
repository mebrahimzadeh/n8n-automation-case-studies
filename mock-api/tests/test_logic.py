import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import logic, seed_data  # noqa: E402


def test_normalize_phone():
    assert logic.normalize_phone("09123456789") == "+989123456789"
    assert logic.normalize_phone("+98 912 345 6789") == "+989123456789"
    assert logic.normalize_phone("۰۹۱۲۳۴۵۶۷۸۹") == "+989123456789"
    try:
        logic.normalize_phone("123")
        assert False
    except ValueError:
        pass


def test_invoice_math_deterministic():
    inv = {"SKU-001": {"unit_price_toman": 10_000_000, "stock_qty": 5}}
    totals = logic.calculate_totals([{"sku": "SKU-001", "qty": 2}], inv)
    assert totals["subtotal_toman"] == 20_000_000
    assert totals["tax_toman"] == 2_000_000
    assert totals["total_toman"] == 22_000_000


def test_low_confidence_lead():
    out = logic.mock_score_lead("سلام", None)
    assert out["confidence"] < 0.75


def test_kpi_and_summary_numbers():
    seed = seed_data.all_seed()
    kpis = logic.compute_kpis(seed["sales_daily"])
    summary = logic.manager_summary(kpis)
    assert f"{kpis['revenue_toman']:,}" in summary
    assert kpis["anomalies"] or kpis["vs_7d_avg_pct"] is not None


def test_competitor_diff():
    seed = seed_data.all_seed()
    snaps = seed["competitor_snapshots"]
    rounds = sorted({s["captured_at"] for s in snaps})
    changes = logic.diff_snapshots(
        [s for s in snaps if s["captured_at"] == rounds[-2]],
        [s for s in snaps if s["captured_at"] == rounds[-1]])
    assert any(c["material"] for c in changes)


def test_seed_volumes():
    seed = seed_data.all_seed()
    assert len(seed["leads"]) == 60
    assert len(seed["orders"]) == 40
    assert len(seed["inventory"]) == 30
    assert len(seed["support_messages"]) == 40
    assert len(seed["knowledge"]) == 25
    assert len(seed["sales_daily"]) == 270
    assert len(seed["competitor_snapshots"]) == 30
    assert all(r["is_synthetic"] for r in seed["leads"])
