"""Deterministic business logic and the deterministic mock LLM.

Money and KPI calculations live here as plain code, never in an LLM.
The mock LLM is rule-based and fully deterministic so CI and evaluation
are reproducible. All data handled here is synthetic demo data.
"""
from __future__ import annotations

import hashlib
import re
import statistics
from datetime import date, timedelta

TAX_RATE = 0.10  # synthetic demo tax rate, documented in README

# ---------------------------------------------------------------- phone
_FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def normalize_phone(raw: str) -> str:
    """Normalize an Iranian-style synthetic phone number to +98 form."""
    s = (raw or "").translate(_FA_DIGITS)
    s = re.sub(r"[\s\-()]", "", s)
    if s.startswith("+98"):
        rest = s[3:]
    elif s.startswith("0098"):
        rest = s[4:]
    elif s.startswith("98") and len(s) == 12:
        rest = s[2:]
    elif s.startswith("0"):
        rest = s[1:]
    else:
        rest = s
    if not re.fullmatch(r"9\d{9}", rest or ""):
        raise ValueError("invalid_phone")
    return "+98" + rest


def mask_phone(normalized: str) -> str:
    return normalized[:5] + "***" + normalized[-2:]


# ---------------------------------------------------------------- mock LLM: leads
HOT_SIGNALS = ["همین هفته", "فوری", "خرید قطعی", "قرارداد", "پرداخت", "urgent", "buy now", "this week"]
COLD_SIGNALS = ["فقط تحقیق", "شاید بعدا", "قیمت کلی", "just researching", "maybe later", "curious"]


def mock_score_lead(message: str, budget_toman: int | None) -> dict:
    """Deterministic mock of `LLM: Score and Classify`."""
    text = (message or "").lower()
    score = 40
    if budget_toman:
        if budget_toman >= 500_000_000:
            score += 35
        elif budget_toman >= 100_000_000:
            score += 20
        elif budget_toman >= 20_000_000:
            score += 5
        else:
            score -= 10
    if any(s in text for s in HOT_SIGNALS):
        score += 25
    if any(s in text for s in COLD_SIGNALS):
        score -= 30
    score = max(0, min(100, score))
    category = "hot" if score >= 70 else "warm" if score >= 45 else "cold"
    # Ambiguous messages (no budget and no signal) get low confidence so
    # the workflow routes them to human approval instead of guessing.
    has_signal = any(s in text for s in HOT_SIGNALS + COLD_SIGNALS)
    confidence = 0.92 if (budget_toman and has_signal) else 0.82 if (budget_toman or has_signal) else 0.55
    return {
        "score": score,
        "category": category,
        "intent": "purchase" if category == "hot" else "inquiry",
        "next_action": {"hot": "call_today", "warm": "send_catalog", "cold": "nurture"}[category],
        "followup_message_fa": "سلام، ممنون از پیام‌تان. برای راهنمایی دقیق‌تر در خدمتم. (Synthetic demo data)",
        "confidence": confidence,
    }


# ---------------------------------------------------------------- mock LLM: orders
SKU_RE = re.compile(r"(\d+)\s*(?:x|×|عدد)?\s*(SKU-\d{3})", re.IGNORECASE)
SKU_RE_REV = re.compile(r"(SKU-\d{3})\s*(?:x|×)?\s*(\d+)", re.IGNORECASE)


def mock_extract_order_items(raw_text: str) -> dict:
    """Deterministic mock of `LLM: Extract Order Items`."""
    items: dict[str, int] = {}
    for qty, sku in SKU_RE.findall(raw_text or ""):
        items[sku.upper()] = items.get(sku.upper(), 0) + int(qty)
    if not items:
        for sku, qty in SKU_RE_REV.findall(raw_text or ""):
            items[sku.upper()] = items.get(sku.upper(), 0) + int(qty)
    ambiguous = any(w in (raw_text or "") for w in ["شاید", "نامشخص", "maybe", "unsure", "؟؟"])
    confidence = 0.95 if items and not ambiguous else 0.5 if items else 0.3
    return {
        "items": [{"sku": k, "qty": v} for k, v in sorted(items.items())],
        "confidence": confidence,
    }


def calculate_totals(items: list[dict], inventory: dict[str, dict]) -> dict:
    """Deterministic money calculation. Raises ValueError on unknown SKU."""
    lines = []
    subtotal = 0
    for it in items:
        inv = inventory.get(it["sku"])
        if inv is None:
            raise ValueError(f"unknown_sku:{it['sku']}")
        line_total = inv["unit_price_toman"] * it["qty"]
        subtotal += line_total
        lines.append({**it, "unit_price_toman": inv["unit_price_toman"], "line_total_toman": line_total})
    tax = round(subtotal * TAX_RATE)
    return {"lines": lines, "subtotal_toman": subtotal, "tax_toman": tax, "total_toman": subtotal + tax}


# ---------------------------------------------------------------- mock LLM: support
HUMAN_SIGNALS = ["شکایت", "عصبانی", "مدیر", "وکیل", "استرداد فوری", "complaint", "angry", "lawyer", "refund now"]
BOOKING_SIGNALS = ["نوبت", "رزرو", "وقت", "appointment", "book"]


def mock_detect_intent(message: str) -> dict:
    text = (message or "").lower()
    if any(s in text for s in HUMAN_SIGNALS):
        return {"intent": "human", "confidence": 0.96, "sensitive": True}
    if any(s in text for s in BOOKING_SIGNALS):
        return {"intent": "booking", "confidence": 0.9, "sensitive": False}
    return {"intent": "faq", "confidence": 0.85, "sensitive": False}


def grounded_answer(question: str, knowledge: list[dict]) -> dict:
    """Answer only from knowledge items; no invented facts."""
    q = (question or "").lower()
    best, best_overlap = None, 0
    for item in knowledge:
        words = set(re.findall(r"\w+", (item["question"] + " " + " ".join(item["tags"])).lower()))
        overlap = len(words & set(re.findall(r"\w+", q)))
        if overlap > best_overlap:
            best, best_overlap = item, overlap
    if best is None or best_overlap == 0:
        return {"answer": None, "source_id": None, "confidence": 0.4}
    return {"answer": best["answer"], "source_id": best["id"], "confidence": 0.9}


# ---------------------------------------------------------------- KPIs / report
def compute_kpis(rows: list[dict]) -> dict:
    """rows: sales_daily dicts sorted by date for one channel or all."""
    if not rows:
        return {"revenue_toman": 0, "orders_count": 0, "refunds_toman": 0,
                "ad_spend_toman": 0, "anomalies": [], "vs_7d_avg_pct": None}
    latest_date = max(r["date"] for r in rows)
    latest = [r for r in rows if r["date"] == latest_date]
    prior = [r for r in rows if r["date"] < latest_date]
    revenue = sum(r["revenue_toman"] for r in latest)
    by_date: dict[str, int] = {}
    for r in prior:
        by_date[r["date"]] = by_date.get(r["date"], 0) + r["revenue_toman"]
    last7 = [by_date[d] for d in sorted(by_date)[-7:]]
    avg7 = statistics.mean(last7) if last7 else None
    vs = round((revenue - avg7) / avg7 * 100, 2) if avg7 else None
    anomalies = []
    if vs is not None and abs(vs) >= 40:
        anomalies.append({"date": latest_date, "kind": "revenue_deviation", "vs_7d_avg_pct": vs})
    for r in latest:
        if r["revenue_toman"] and r["refunds_toman"] / r["revenue_toman"] > 0.15:
            anomalies.append({"date": latest_date, "channel": r["channel"], "kind": "high_refund_ratio"})
    return {
        "date": latest_date,
        "revenue_toman": revenue,
        "orders_count": sum(r["orders_count"] for r in latest),
        "refunds_toman": sum(r["refunds_toman"] for r in latest),
        "ad_spend_toman": sum(r["ad_spend_toman"] for r in latest),
        "vs_7d_avg_pct": vs,
        "anomalies": anomalies,
    }


def manager_summary(kpis: dict) -> str:
    """Narrative built only from computed KPIs; introduces no new numbers."""
    vs = kpis["vs_7d_avg_pct"]
    vs_text = f"{vs:+.2f}٪ نسبت به میانگین ۷ روز گذشته" if vs is not None else "بدون مبنای مقایسهٔ ۷روزه"
    return (
        f"گزارش روزانه {kpis['date']}: فروش {kpis['revenue_toman']:,} تومان، "
        f"{kpis['orders_count']} سفارش، بازپرداخت {kpis['refunds_toman']:,} تومان، "
        f"هزینهٔ تبلیغ {kpis['ad_spend_toman']:,} تومان؛ {vs_text}. "
        f"ناهنجاری‌ها: {len(kpis['anomalies'])}. (Synthetic demo data)"
    )


# ---------------------------------------------------------------- competitor diff
def diff_snapshots(old: list[dict], new: list[dict]) -> list[dict]:
    old_by_url = {s["url"]: s for s in old}
    changes = []
    for s in new:
        prev = old_by_url.get(s["url"])
        if prev is None:
            changes.append({"url": s["url"], "kind": "new_page", "material": True})
            continue
        if prev["price_toman"] != s["price_toman"]:
            pct = (s["price_toman"] - prev["price_toman"]) / prev["price_toman"] * 100 if prev["price_toman"] else 0
            changes.append({"url": s["url"], "kind": "price_change",
                            "old_price_toman": prev["price_toman"], "new_price_toman": s["price_toman"],
                            "change_pct": round(pct, 2), "material": abs(pct) >= 5})
        if prev["title"] != s["title"]:
            changes.append({"url": s["url"], "kind": "title_change",
                            "old_title": prev["title"], "new_title": s["title"], "material": True})
    return changes


# ---------------------------------------------------------------- misc
def input_hash(payload: object) -> str:
    return hashlib.sha256(repr(payload).encode()).hexdigest()[:16]


def estimated_cost_usd(input_tokens: int, output_tokens: int,
                       input_price_per_1m: float, output_price_per_1m: float) -> float:
    return round(input_tokens / 1e6 * input_price_per_1m + output_tokens / 1e6 * output_price_per_1m, 8)


MANUAL_MINUTES = {  # documented hypothetical manual time per run, for the savings estimate only
    "01-lead-followup": 6, "02-order-to-invoice": 12, "03-booking-support": 8,
    "04-smart-report": 45, "05-competitor-seo-monitor": 30,
}


def date_range(days: int, end: date) -> list[date]:
    return [end - timedelta(days=i) for i in range(days - 1, -1, -1)]
