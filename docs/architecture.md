# Architecture

Synthetic demo data throughout. n8n workflows call a FastAPI mock API over
HTTP (`MOCK_API_BASE_URL` from env). PostgreSQL 16 holds n8n state (schema
`n8n`) and the documented demo schema (`db/init.sql`); the mock API keeps
synthetic records in memory so behaviour is identical without a database.
The dashboard is a static page reading the mock API (runs, approvals,
outbox, metrics). Money/KPI/diff calculations are deterministic code in
`mock-api/app/logic.py`; the LLM layer is a deterministic rule-based mock
in CI and an OpenAI-compatible provider only when env configures one.
Low-confidence, ambiguous, unavailable, or sensitive cases go to the human
approval queue. Outbound messages land in a mock outbox (`Mock — not sent`).
