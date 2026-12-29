import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = {
    "01-lead-followup.json": ["Webhook: Lead Intake", "Validate Lead", "Normalize Phone",
        "LLM: Score and Classify", "Parse Structured Output", "IF: Confidence >= 0.75",
        "HTTP: Create CRM Lead", "Assign Owner", "HTTP: Queue Follow-up Message",
        "HTTP: Log Run", "HTTP: Create Approval", "Wait for Approval"],
    "02-order-to-invoice.json": ["Webhook: Order Message", "LLM: Extract Order Items",
        "Validate Items", "Loop: Check Inventory", "IF: All Available", "Calculate Totals",
        "HTTP: Create Invoice", "HTTP: Queue Confirmation", "HTTP: Log Run", "Create Approval"],
    "03-booking-support.json": ["Webhook: Support Message", "LLM: Detect Intent", "Switch Intent",
        "HTTP: Search Knowledge", "LLM: Grounded Answer", "HTTP: Get Slots",
        "LLM: Extract Booking Details", "IF: Slot Valid", "HTTP: Create Appointment",
        "Schedule Reminder", "Queue Confirmation", "Create Approval"],
    "04-smart-report.json": ["Schedule: Daily 08:00", "HTTP: Fetch Sales",
        "Code: Compute KPIs and Anomalies", "LLM: Write Manager Summary",
        "Render Report Payload", "HTTP: Queue Report Message", "HTTP: Log Run"],
    "05-competitor-seo-monitor.json": ["Schedule: Twice Daily", "HTTP: Fetch Snapshots",
        "Code: Diff Snapshots", "IF: Material Change", "LLM: Summarize and Draft",
        "Create Approval", "Queue Publish Draft"],
    "00-error-handler.json": ["Error Trigger", "Normalize Error",
        "HTTP: Log Failed Run", "HTTP: Queue Alert"],
}
SECRET_RE = re.compile(r'"credentials"|api[_-]?key|password|bearer\s+[a-z0-9]', re.I)


def test_workflows_contract():
    for filename, required in REQUIRED.items():
        text = (ROOT / "workflows" / filename).read_text(encoding="utf-8")
        data = json.loads(text)
        names = [n["name"] for n in data["nodes"]]
        for name in required:
            assert name in names, f"{filename} missing node {name}"
        assert not SECRET_RE.search(text), f"{filename} contains a credential-like string"
        if filename != "00-error-handler.json":
            assert data["settings"]["errorWorkflow"] == "00-error-handler"
        for node in data["nodes"]:
            if node["type"] == "n8n-nodes-base.httpRequest":
                assert node["parameters"]["options"]["timeout"] == 10000
                assert node["retryOnFail"] is True
                assert node["maxTries"] == 3  # initial try + at most 2 retries
