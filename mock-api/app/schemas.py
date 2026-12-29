from __future__ import annotations

from pydantic import BaseModel, Field


class LeadIn(BaseModel):
    source: str = "web_form"
    full_name: str = "Synthetic Lead"
    phone: str
    message: str = ""
    product_interest: str | None = None
    budget_toman: int | None = None


class LeadPatch(BaseModel):
    status: str | None = None
    owner: str | None = None


class OrderIn(BaseModel):
    customer_ref: str
    raw_text: str


class InvoiceIn(BaseModel):
    customer_ref: str
    items: list[dict]


class AppointmentIn(BaseModel):
    customer_ref: str
    service: str = "consultation"
    starts_at: str


class ApprovalIn(BaseModel):
    workflow_name: str
    payload: dict = Field(default_factory=dict)
    reason: str


class ApprovalDecide(BaseModel):
    decision: str  # approved | rejected
    decided_by: str = "demo-operator"


class MessageIn(BaseModel):
    channel: str = "mock"
    recipient_ref: str
    template: str = "generic"
    body: str


class RunIn(BaseModel):
    workflow_name: str
    execution_ref: str | None = None
    status: str = "success"
    duration_ms: int = 0
    llm_model: str = "mock-deterministic"
    input_tokens: int = 0
    output_tokens: int = 0
    error_code: str | None = None
    input_payload: dict = Field(default_factory=dict)
