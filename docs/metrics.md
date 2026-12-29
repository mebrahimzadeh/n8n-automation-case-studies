# Evaluation metrics

Synthetic demo data, deterministic mock LLM (`LLM_PROVIDER=mock`).
These numbers measure the synthetic set only; no real customer outcome is claimed.
The mock LLM is rule-based and the synthetic messages are templated, so perfect scores show contract correctness, not real-world generalization. A real LLM must be evaluated separately.

| Metric | Result | Threshold | Pass |
|---|---:|---:|---|
| lead_accuracy | 1.0 | 0.85 | yes |
| hot_recall | 1.0 | 0.9 | yes |
| order_item_f1 | 1.0 | 0.9 | yes |
| clean_order_total_accuracy | 1.0 | 1.0 | yes |
| intent_accuracy | 1.0 | 0.9 | yes |
| human_handoff_recall | 1.0 | 0.95 | yes |
| hallucinated_numbers | 0 | 0 | yes |
| straight_through_rate_clean | 1.0 | 0.8 | yes |
| p95_ms | 0.007 | 5000 | yes |

Reproduce: `python scripts/seed_demo_data.py && python scripts/run_eval.py`

Manual-minutes-saved is a documented hypothetical per workflow (see `app/logic.py` MANUAL_MINUTES), not a measured real-world saving.
