# Competitor / SEO monitoring — case study

> Synthetic demo data. No real customer or result is claimed.

## Problem
Competitor price/title changes are spotted late; auto-publishing content without review is risky.

## What was built
Twice-daily snapshot diff in code, material-change gate, LLM summary and draft, mandatory human approval before a mock publish draft is queued. Nothing is published.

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
messaging, payment, or publishing. Workflow export: `workflows/05-competitor-seo-monitor.json`
(no credentials).
