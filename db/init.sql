CREATE SCHEMA IF NOT EXISTS n8n;
CREATE SCHEMA IF NOT EXISTS demo;
-- Demo tables mirror the spec data model. The mock API keeps synthetic
-- records in memory; these tables document the production shape.
CREATE TABLE IF NOT EXISTS demo.leads (id serial PRIMARY KEY, source text, full_name text, phone_masked text, message text, product_interest text, budget_toman bigint, score int, category text, owner text, status text, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS demo.orders (id serial PRIMARY KEY, customer_ref text, raw_text text, items_json jsonb, subtotal_toman bigint, tax_toman bigint, total_toman bigint, invoice_no text, status text, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS demo.inventory (sku text PRIMARY KEY, title text, stock_qty int, unit_price_toman bigint, updated_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS demo.appointments (id serial PRIMARY KEY, customer_ref text, service text, starts_at timestamptz, ends_at timestamptz, status text, reminder_sent_at timestamptz);
CREATE TABLE IF NOT EXISTS demo.knowledge_items (id serial PRIMARY KEY, topic text, question text, answer text, tags text[]);
CREATE TABLE IF NOT EXISTS demo.sales_daily (date date, channel text, orders_count int, revenue_toman bigint, refunds_toman bigint, ad_spend_toman bigint);
CREATE TABLE IF NOT EXISTS demo.competitor_snapshots (id serial PRIMARY KEY, competitor text, url text, title text, price_toman bigint, captured_at timestamptz, change_summary text);
CREATE TABLE IF NOT EXISTS demo.approval_queue (id serial PRIMARY KEY, workflow_name text, payload_json jsonb, reason text, status text, decided_by text, decided_at timestamptz);
CREATE TABLE IF NOT EXISTS demo.message_outbox (id serial PRIMARY KEY, channel text, recipient_ref text, template text, body text, status text, created_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS demo.workflow_runs (id serial PRIMARY KEY, workflow_name text, execution_ref text, input_hash text, status text, started_at timestamptz, finished_at timestamptz, duration_ms int, llm_model text, input_tokens int, output_tokens int, estimated_cost_usd numeric, manual_minutes_saved int, error_code text);
