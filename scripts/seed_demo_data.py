#!/usr/bin/env python3
"""Write deterministic synthetic seed files (seed 42). Synthetic demo data."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mock-api"))
from app import seed_data  # noqa: E402


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def main() -> None:
    seed = seed_data.all_seed()
    write_jsonl(ROOT / "data/synthetic/leads.jsonl", seed["leads"])
    write_jsonl(ROOT / "data/synthetic/orders.jsonl", seed["orders"])
    write_jsonl(ROOT / "data/synthetic/support_messages.jsonl", seed["support_messages"])
    write_jsonl(ROOT / "data/synthetic/competitor_snapshots.jsonl", seed["competitor_snapshots"])
    write_jsonl(ROOT / "data/eval/lead_labels.jsonl", seed["lead_labels"])
    write_jsonl(ROOT / "data/eval/order_labels.jsonl", seed["order_labels"])
    sales = ROOT / "data/synthetic/sales_daily.csv"
    with sales.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(seed["sales_daily"][0].keys()))
        writer.writeheader()
        writer.writerows(seed["sales_daily"])
    print("seeded synthetic demo data:",
          {k: len(v) for k, v in seed.items()})


if __name__ == "__main__":
    main()
