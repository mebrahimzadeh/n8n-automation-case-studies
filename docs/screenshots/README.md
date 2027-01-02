# Screenshots

Screenshots captured locally during the run on 2026-12-30 (n8n 1.123.113
from npm + mock-api under uvicorn, no Docker). The PNG files themselves are
not committed to this repo; the list below describes what each capture
showed. Full detail:
[../run-log-2026-12-30.md](../run-log-2026-12-30.md). Synthetic demo data
only; outbound messages are `Mock — not sent`.

- `01-n8n-lead-canvas.png` — 01-lead-followup canvas
- `02-n8n-order-canvas.png` — 02-order-to-invoice canvas
- `03-n8n-executions.png` — executions list (6 success, 1 waiting)
- `04-dashboard-home.png` — dashboard workflow cards
- `05-dashboard-approvals.png` — human approval queue (4 pending)
- `06-dashboard-outbox.png` — message outbox, `Mock — not sent`
- `07-dashboard-metrics.png` — metrics from logged runs

Capture method: sandboxed Chromium with Playwright route interception
forwarding to the real local servers (see run log). The "Connection lost"
banner on the n8n canvas is because the editor push websocket was not
proxied; the workflows and executions are real.
