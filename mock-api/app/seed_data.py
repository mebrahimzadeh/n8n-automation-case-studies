"""Synthetic seed data generation, fixed seed 42. Synthetic demo data only."""
from __future__ import annotations

import random
from datetime import date, timedelta

SEED = 42
PRODUCTS = ["مبلمان", "میز", "صندلی", "کتابخانه", "تخت", "کمد"]


def inventory() -> list[dict]:
    rng = random.Random(SEED)
    return [
        {"sku": f"SKU-{i:03d}", "title": f"{PRODUCTS[i % len(PRODUCTS)]} مدل {i}",
         "stock_qty": rng.randint(0, 40), "unit_price_toman": rng.randrange(2, 90) * 1_000_000,
         "is_synthetic": True}
        for i in range(1, 31)
    ]


def leads() -> tuple[list[dict], list[dict]]:
    rng = random.Random(SEED + 1)
    rows, labels = [], []
    plan = [("hot", 20), ("warm", 25), ("cold", 15)]
    sources = ["web_form", "telegram_mock", "instagram_mock"]
    idx = 0
    for category, count in plan:
        for _ in range(count):
            idx += 1
            if category == "hot":
                budget = rng.randrange(500, 1500) * 1_000_000
                msg = f"برای خرید {rng.choice(PRODUCTS)} همین هفته قرارداد می‌بندیم، پرداخت آماده است."
            elif category == "warm":
                budget = rng.randrange(80, 450) * 1_000_000
                msg = f"دربارهٔ {rng.choice(PRODUCTS)} اطلاعات و قیمت می‌خواهم."
            else:
                budget = rng.choice([None, rng.randrange(1, 15) * 1_000_000])
                msg = "فقط تحقیق می‌کنم، شاید بعدا خریدم."
            rows.append({
                "id": idx, "source": sources[idx % 3], "full_name": f"Synthetic Lead {idx}",
                "phone": f"0912{idx:07d}", "message": msg,
                "product_interest": rng.choice(PRODUCTS), "budget_toman": budget,
                "is_synthetic": True,
            })
            labels.append({"id": idx, "category": category})
    return rows, labels


def orders(inv: list[dict]) -> tuple[list[dict], list[dict]]:
    rng = random.Random(SEED + 2)
    in_stock = [i for i in inv if i["stock_qty"] >= 5]
    out_stock = [i for i in inv if i["stock_qty"] == 0] or inv[:1]
    rows, labels = [], []
    for idx in range(1, 41):
        if idx <= 30:
            kind = "clean"
            chosen = rng.sample(in_stock, rng.randint(1, 3))
            items = [{"sku": c["sku"], "qty": rng.randint(1, 3)} for c in chosen]
            text = "سفارش: " + "، ".join(f"{it['qty']} x {it['sku']}" for it in items)
        elif idx <= 35:
            kind = "ambiguous"
            c = rng.choice(in_stock)
            items = [{"sku": c["sku"], "qty": 1}]
            text = f"شاید 1 x {c['sku']} نامشخص است؟؟"
        else:
            kind = "out_of_stock"
            c = out_stock[idx % len(out_stock)]
            items = [{"sku": c["sku"], "qty": 2}]
            text = f"سفارش: 2 x {c['sku']}"
        rows.append({"id": idx, "customer_ref": f"cust-{idx:03d}", "raw_text": text, "is_synthetic": True})
        labels.append({"id": idx, "kind": kind, "items": items})
    return rows, labels


def knowledge() -> list[dict]:
    topics = [
        ("ساعات کاری", "ساعت کاری شما چیست؟", "شنبه تا پنجشنبه ۹ تا ۱۷. (Synthetic demo data)"),
        ("ارسال", "زمان ارسال چقدر است؟", "ارسال مصنوعی نمونه: ۲ تا ۴ روز کاری."),
        ("گارانتی", "گارانتی دارید؟", "گارانتی نمونهٔ دمو ۱۲ ماه است."),
        ("پرداخت", "روش پرداخت چیست؟", "پرداخت نمونه فقط در محیط دمو شبیه‌سازی می‌شود."),
        ("بازگشت", "شرایط بازگشت کالا چیست؟", "بازگشت نمونه تا ۷ روز با شرایط دمو."),
    ]
    rows = []
    for i in range(25):
        topic, q, a = topics[i % len(topics)]
        rows.append({"id": i + 1, "topic": topic, "question": q, "answer": a,
                     "tags": [topic], "is_synthetic": True})
    return rows


def support_messages() -> list[dict]:
    rows = []
    for i in range(1, 41):
        if i <= 10:
            msg, intent = "شکایت دارم، خیلی عصبانی‌ام، مدیر را می‌خواهم.", "human"
        elif i <= 25:
            msg, intent = "برای فردا نوبت رزرو می‌خواهم.", "booking"
        else:
            msg, intent = "ساعت کاری شما چیست؟", "faq"
        rows.append({"id": i, "customer_ref": f"cust-{i:03d}", "message": msg,
                     "expected_intent": intent, "is_synthetic": True})
    return rows


def sales_daily(end: date = date(2026, 12, 28)) -> list[dict]:
    rng = random.Random(SEED + 3)
    rows = []
    anomaly_days = {10, 25, 40, 55, 70, 88}  # 6 intentional anomalies
    for offset in range(89, -1, -1):
        d = end - timedelta(days=offset)
        for channel in ["web", "store", "instagram_mock"]:
            base = rng.randrange(40, 120) * 1_000_000
            orders_count = rng.randint(5, 40)
            refunds = int(base * rng.uniform(0.01, 0.05))
            if (89 - offset) in anomaly_days and channel == "web":
                base = int(base * 2.2)
                refunds = int(base * 0.25)
            rows.append({"date": d.isoformat(), "channel": channel, "orders_count": orders_count,
                         "revenue_toman": base, "refunds_toman": refunds,
                         "ad_spend_toman": rng.randrange(1, 10) * 1_000_000, "is_synthetic": True})
    return rows


def competitor_snapshots() -> list[dict]:
    rng = random.Random(SEED + 4)
    rows = []
    base_prices = [rng.randrange(10, 200) * 1_000_000 for _ in range(10)]
    for round_no, captured in enumerate(["2026-12-20T08:00:00", "2026-12-24T08:00:00", "2026-12-28T08:00:00"]):
        for page in range(10):
            price = base_prices[page]
            title = f"Synthetic competitor page {page + 1}"
            if round_no == 2 and page in (1, 4):
                price = int(price * 0.9)
            if round_no == 2 and page == 7:
                title += " — updated"
            rows.append({"id": round_no * 10 + page + 1, "competitor": f"competitor-{page % 3}",
                         "url": f"https://example.invalid/competitor/{page + 1}", "title": title,
                         "price_toman": price, "captured_at": captured, "is_synthetic": True})
    return rows


def all_seed() -> dict:
    inv = inventory()
    lead_rows, lead_labels = leads()
    order_rows, order_labels = orders(inv)
    return {
        "inventory": inv, "leads": lead_rows, "lead_labels": lead_labels,
        "orders": order_rows, "order_labels": order_labels,
        "knowledge": knowledge(), "support_messages": support_messages(),
        "sales_daily": sales_daily(), "competitor_snapshots": competitor_snapshots(),
    }
