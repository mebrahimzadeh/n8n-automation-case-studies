# n8n Automation Case Studies

Five production-style n8n automations — lead follow-up, order-to-invoice,
booking/support, smart daily reporting, and competitor/SEO monitoring — with
importable workflow exports, a mock API, human approval for low-confidence
cases, run logging, evaluation, tests, and documented case studies.

> **Synthetic demo data.** Every record, message, and metric in this
> repository is synthetic. No real customer, sale, or result is claimed.
> Outbound messages are queued in a mock outbox labelled `Mock — not sent`.

## Workflows

| # | Workflow | Trigger | Human approval when |
|---|---|---|---|
| 1 | `01-lead-followup` | Webhook | LLM confidence < 0.75 |
| 2 | `02-order-to-invoice` | Webhook | Ambiguous items or unavailable stock |
| 3 | `03-booking-support` | Webhook | Sensitive/complaint intent |
| 4 | `04-smart-report` | Schedule 08:00 | — (numbers computed in code) |
| 5 | `05-competitor-seo-monitor` | Schedule twice daily | Always, before any draft is queued |
| — | `00-error-handler` | Error trigger | Logs failed run + queues mock alert |

## Architecture

```mermaid
flowchart LR
  A[Webhook / Schedule] --> B[n8n workflow]
  B --> C[Validate + normalize]
  C --> D[LLM structured output / deterministic mock]
  D --> E{Confidence / rules}
  E -->|OK| F[Mock CRM / Orders / Calendar API]
  E -->|Low| G[Human approval queue]
  F --> H[Message outbox mock]
  G --> H
  B --> I[(PostgreSQL run logs)]
  B --> J[Error workflow + alert mock]
  K[Demo dashboard] --> F
```

Money and KPI calculations are deterministic code (`mock-api/app/logic.py`),
never LLM output. The LLM only classifies, extracts, and narrates.

## Quick start

```bash
cp .env.example .env   # local-only values; never commit .env
docker compose up --build
python scripts/seed_demo_data.py
./scripts/import_workflows.sh
```

- n8n: http://localhost:5678 · mock API: http://localhost:8000/healthz
- Dashboard: http://localhost:3000 (workflows, runs, approvals, outbox, metrics)

Without Docker, the mock API and evaluation run directly:

```bash
cd mock-api && pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --port 8000
python -m pytest tests -q
cd .. && python scripts/run_eval.py
```

## Real local run (2026-12-30)

Executed for real without Docker: n8n 1.123.113 installed from npm, mock
API under uvicorn, all five workflows run (5 webhook calls + 2 manual
schedule-trigger runs; 6 executions success, 1 waiting for human approval).
Synthetic demo data throughout; messages queued as `Mock — not sent`.

- Run log: [docs/run-log-2026-12-30.md](docs/run-log-2026-12-30.md)
- Screenshots from that run were captured locally (lead/order canvases,
  executions, dashboard, approval queue, outbox, metrics) but the PNG files
  are not committed to this repo; what each capture showed is described in
  [docs/screenshots/README.md](docs/screenshots/README.md).
- No recorded demo video is published in this repo yet; the script is
  [docs/video-script.md](docs/video-script.md).

The run also fixed real export bugs (missing `webhookId`s, branch
connections on one output, v1 node versions executing as GET, missing
CORS); details in the run log. The Docker Compose path above was also
verified by the maintainer on 2026-12-30.

## Evaluation

Deterministic mock LLM on the synthetic labelled set (60 leads, 40 orders,
40 support messages). Full table and caveats: [docs/metrics.md](docs/metrics.md),
raw results in `eval-results.json`. Perfect scores reflect templated
synthetic data and a rule-based mock — contract correctness, not real-world
generalization. A real LLM provider must be evaluated separately.

## Case studies

- [Lead follow-up](case-studies/01-lead-followup.md)
- [Order to invoice](case-studies/02-order-to-invoice.md)
- [Booking and support](case-studies/03-booking-support.md)
- [Smart daily report](case-studies/04-smart-report.md)
- [Competitor / SEO monitoring](case-studies/05-competitor-seo-monitor.md)

Video script (2 minutes): [docs/video-script.md](docs/video-script.md).
Architecture notes: [docs/architecture.md](docs/architecture.md).

## Limitations

- All integrations are mocks: no real CRM, WhatsApp, accounting, or publishing.
- Workflow exports contain no credentials; HTTP nodes read `MOCK_API_BASE_URL`
  from the environment and retry at most twice with a 10s timeout.
- Manual-minutes-saved is a documented hypothetical, not a measured saving.
- Model prices come from env (`LLM_INPUT_PRICE_PER_1M`,
  `LLM_OUTPUT_PRICE_PER_1M`); set them from the provider's current pricing
  page and record the date when you do.

## License

MIT. Synthetic data only.
