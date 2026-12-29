# Order to invoice — case study

> Synthetic demo data. No real customer or result is claimed.

## Problem
Text orders must be retyped into invoices; ambiguous items and out-of-stock lines cause wrong invoices.

## What was built
Structured item extraction, inventory checks, deterministic totals (10% synthetic tax) in code, invoice creation only when every line is available and confidence is high; otherwise human approval and no invoice.

## Tools/stack
n8n (pinned `n8nio/n8n:1.70.3`), PostgreSQL 16, FastAPI mock API, Python 3.12,
deterministic mock LLM for CI (`LLM_PROVIDER=mock`), Docker Compose, pytest.

## My role
Designed and built the workflow, mock API contract, synthetic data,
evaluation, and documentation end to end.

## Result/metrics
See `docs/metrics.md` and `eval-results.json` (synthetic labelled set,
rule-based mock; perfect scores show contract correctness, not real-world
generalization). Manual-minutes-saved is a documented hypothetical.

## Failure handling
Shared `00-error-handler` workflow, HTTP timeout 10s with at most 2 retries,
low-confidence or sensitive cases routed to human approval, failed runs
logged with an error code and a mock alert queued.

## How to run
`docker compose up --build`, then `./scripts/import_workflows.sh`; or run the
mock API directly with uvicorn and `python scripts/run_eval.py`.

## Limitations
Mock integrations only; messages are queued, never sent; no real CRM,
messaging, payment, or publishing. Workflow export: `workflows/02-order-to-invoice.json`
(no credentials).
