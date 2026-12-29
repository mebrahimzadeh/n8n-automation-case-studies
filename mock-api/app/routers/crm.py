from fastapi import APIRouter, HTTPException

from .. import logic
from ..models import now_iso, store
from ..schemas import ApprovalDecide, ApprovalIn, LeadIn, LeadPatch

router = APIRouter(tags=["crm"])


@router.post("/api/leads", status_code=201)
def create_lead(body: LeadIn):
    try:
        phone = logic.normalize_phone(body.phone)
    except ValueError:
        raise HTTPException(422, {"code": "invalid_phone", "message": "phone cannot be normalized"})
    scored = logic.mock_score_lead(body.message, body.budget_toman)
    needs_review = scored["confidence"] < 0.75
    lead = {
        "id": store.next_id("leads"), "source": body.source, "full_name": body.full_name,
        "phone_masked": logic.mask_phone(phone), "message": body.message,
        "product_interest": body.product_interest, "budget_toman": body.budget_toman,
        "score": scored["score"], "category": scored["category"],
        "owner": "sales-a" if scored["category"] == "hot" else "sales-b",
        "status": "needs_review" if needs_review else "new",
        "confidence": scored["confidence"], "next_action": scored["next_action"],
        "followup_message_fa": scored["followup_message_fa"],
        "is_synthetic": True, "created_at": now_iso(),
    }
    store.leads.append(lead)
    if needs_review:
        store.approvals.append({
            "id": store.next_id("approvals"), "workflow_name": "01-lead-followup",
            "payload": {"lead_id": lead["id"]}, "reason": "low_confidence",
            "status": "pending", "decided_by": None, "decided_at": None,
            "is_synthetic": True, "created_at": now_iso(),
        })
    return lead


@router.get("/api/leads")
def list_leads(status: str | None = None, category: str | None = None):
    rows = store.leads
    if status:
        rows = [r for r in rows if r["status"] == status]
    if category:
        rows = [r for r in rows if r["category"] == category]
    return {"items": rows, "count": len(rows), "data_label": "Synthetic demo data"}


@router.patch("/api/leads/{lead_id}")
def patch_lead(lead_id: int, body: LeadPatch):
    for lead in store.leads:
        if lead["id"] == lead_id:
            if body.status:
                lead["status"] = body.status
            if body.owner:
                lead["owner"] = body.owner
            return lead
    raise HTTPException(404, {"code": "not_found", "message": "lead not found"})


@router.get("/api/knowledge/search")
def search_knowledge(q: str = ""):
    result = logic.grounded_answer(q, store.knowledge)
    return {**result, "data_label": "Synthetic demo data"}


@router.post("/api/approvals", status_code=201)
def create_approval(body: ApprovalIn):
    row = {"id": store.next_id("approvals"), "workflow_name": body.workflow_name,
           "payload": body.payload, "reason": body.reason, "status": "pending",
           "decided_by": None, "decided_at": None, "is_synthetic": True, "created_at": now_iso()}
    store.approvals.append(row)
    return row


@router.get("/api/approvals")
def list_approvals(status: str | None = None):
    rows = [r for r in store.approvals if not status or r["status"] == status]
    return {"items": rows, "count": len(rows), "data_label": "Synthetic demo data"}


@router.post("/api/approvals/{approval_id}/decide")
def decide_approval(approval_id: int, body: ApprovalDecide):
    if body.decision not in ("approved", "rejected"):
        raise HTTPException(422, {"code": "invalid_decision", "message": "decision must be approved or rejected"})
    for row in store.approvals:
        if row["id"] == approval_id:
            row["status"] = body.decision
            row["decided_by"] = body.decided_by
            row["decided_at"] = now_iso()
            return row
    raise HTTPException(404, {"code": "not_found", "message": "approval not found"})
