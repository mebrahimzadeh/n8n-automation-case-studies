#!/usr/bin/env python3
"""Evaluation against the spec thresholds, deterministic mock LLM.

Writes eval-results.json and docs/metrics.md. Synthetic demo data only;
these numbers measure the synthetic set, not any real customer outcome.
"""
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mock-api"))
from app import logic, seed_data  # noqa: E402

THRESHOLDS = {
    "lead_accuracy": 0.85, "hot_recall": 0.90, "order_item_f1": 0.90,
    "clean_order_total_accuracy": 1.00, "intent_accuracy": 0.90,
    "human_handoff_recall": 0.95, "hallucinated_numbers": 0,
    "straight_through_rate_clean": 0.80, "p95_ms": 5000,
}


def main() -> int:
    seed = seed_data.all_seed()
    inv = {i["sku"]: i for i in seed["inventory"]}
    durations = []

    def timed(fn, *args):
        t0 = time.perf_counter()
        out = fn(*args)
        durations.append((time.perf_counter() - t0) * 1000)
        return out

    # leads
    labels = {l["id"]: l["category"] for l in seed["lead_labels"]}
    correct = hot_total = hot_hit = 0
    for lead in seed["leads"]:
        pred = timed(logic.mock_score_lead, lead["message"], lead["budget_toman"])["category"]
        correct += pred == labels[lead["id"]]
        if labels[lead["id"]] == "hot":
            hot_total += 1
            hot_hit += pred == "hot"

    # orders
    olabels = {l["id"]: l for l in seed["order_labels"]}
    tp = fp = fn_ = 0
    clean_total_ok = clean_total_n = 0
    straight = clean_n = 0
    for order in seed["orders"]:
        lab = olabels[order["id"]]
        ext = timed(logic.mock_extract_order_items, order["raw_text"])
        pred = {(i["sku"], i["qty"]) for i in ext["items"]}
        gold = {(i["sku"], i["qty"]) for i in lab["items"]}
        tp += len(pred & gold); fp += len(pred - gold); fn_ += len(gold - pred)
        unavailable = [i["sku"] for i in ext["items"]
                       if i["sku"] not in inv or inv[i["sku"]]["stock_qty"] < i["qty"]]
        needs_review = ext["confidence"] < 0.75 or bool(unavailable) or not ext["items"]
        if lab["kind"] == "clean":
            clean_n += 1
            straight += not needs_review
            gold_totals = logic.calculate_totals(lab["items"], inv)
            pred_totals = logic.calculate_totals(ext["items"], inv)
            clean_total_n += 1
            clean_total_ok += gold_totals["total_toman"] == pred_totals["total_toman"]
        else:
            assert needs_review, f"ambiguous/unavailable order {order['id']} must go to approval"
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn_) if tp + fn_ else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0

    # support intent
    intent_ok = human_total = human_hit = 0
    for msg in seed["support_messages"]:
        pred = timed(logic.mock_detect_intent, msg["message"])["intent"]
        intent_ok += pred == msg["expected_intent"]
        if msg["expected_intent"] == "human":
            human_total += 1
            human_hit += pred == "human"

    # report: every number in the summary must come from computed KPIs
    kpis = logic.compute_kpis(seed["sales_daily"])
    summary = logic.manager_summary(kpis)
    allowed = {str(kpis[k]) for k in ("revenue_toman", "orders_count", "refunds_toman", "ad_spend_toman")}
    allowed |= {f"{kpis[k]:,}" for k in ("revenue_toman", "refunds_toman", "ad_spend_toman")}
    allowed |= {str(len(kpis["anomalies"])), "7", "۷"}
    if kpis["vs_7d_avg_pct"] is not None:
        allowed.add(f"{abs(kpis['vs_7d_avg_pct']):.2f}")
    found = {n.rstrip(".") for n in re.findall(r"\d[\d,]*\.?\d*", summary.replace(kpis["date"], ""))}
    hallucinated = len([n for n in found if n not in allowed])

    durations_sorted = sorted(durations)
    p95 = durations_sorted[min(len(durations_sorted) - 1, int(0.95 * len(durations_sorted)))]
    results = {
        "data_label": "Synthetic demo data",
        "llm_provider": "mock-deterministic",
        "lead_accuracy": round(correct / len(seed["leads"]), 4),
        "hot_recall": round(hot_hit / hot_total, 4),
        "order_item_f1": round(f1, 4),
        "clean_order_total_accuracy": round(clean_total_ok / clean_total_n, 4),
        "intent_accuracy": round(intent_ok / len(seed["support_messages"]), 4),
        "human_handoff_recall": round(human_hit / human_total, 4),
        "hallucinated_numbers": hallucinated,
        "straight_through_rate_clean": round(straight / clean_n, 4),
        "p95_ms": round(p95, 3),
        "thresholds": THRESHOLDS,
    }
    checks = {
        "lead_accuracy": results["lead_accuracy"] >= THRESHOLDS["lead_accuracy"],
        "hot_recall": results["hot_recall"] >= THRESHOLDS["hot_recall"],
        "order_item_f1": results["order_item_f1"] >= THRESHOLDS["order_item_f1"],
        "clean_order_total_accuracy": results["clean_order_total_accuracy"] >= 1.0,
        "intent_accuracy": results["intent_accuracy"] >= THRESHOLDS["intent_accuracy"],
        "human_handoff_recall": results["human_handoff_recall"] >= THRESHOLDS["human_handoff_recall"],
        "hallucinated_numbers": hallucinated == 0,
        "straight_through_rate_clean": results["straight_through_rate_clean"] >= 0.80,
        "p95_ms": p95 < 5000,
    }
    results["checks"] = checks
    results["all_passed"] = all(checks.values())
    (ROOT / "eval-results.json").write_text(json.dumps(results, indent=2) + "\n")
    lines = ["# Evaluation metrics", "",
             "Synthetic demo data, deterministic mock LLM (`LLM_PROVIDER=mock`).",
             "These numbers measure the synthetic set only; no real customer outcome is claimed.",
             "The mock LLM is rule-based and the synthetic messages are templated, so perfect scores "
             "show contract correctness, not real-world generalization. A real LLM must be evaluated separately.", "",
             "| Metric | Result | Threshold | Pass |", "|---|---:|---:|---|"]
    for key, ok in checks.items():
        lines.append(f"| {key} | {results[key]} | {THRESHOLDS[key]} | {'yes' if ok else 'NO'} |")
    lines += ["", "Reproduce: `python scripts/seed_demo_data.py && python scripts/run_eval.py`",
              "", "Manual-minutes-saved is a documented hypothetical per workflow "
              "(see `app/logic.py` MANUAL_MINUTES), not a measured real-world saving."]
    (ROOT / "docs/metrics.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(results, indent=2))
    return 0 if results["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
