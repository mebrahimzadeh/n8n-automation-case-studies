from fastapi import APIRouter

from ..models import now_iso, store
from ..schemas import MessageIn

router = APIRouter(tags=["messages"])


@router.post("/api/messages/outbox", status_code=201)
def queue_message(body: MessageIn):
    row = {"id": store.next_id("outbox"), "channel": body.channel,
           "recipient_ref": body.recipient_ref, "template": body.template,
           "body": body.body, "status": "queued_mock", "label": "Mock — not sent",
           "is_synthetic": True, "created_at": now_iso()}
    store.outbox.append(row)
    return row


@router.get("/api/messages/outbox")
def list_outbox():
    return {"items": store.outbox, "count": len(store.outbox),
            "label": "Mock — not sent", "data_label": "Synthetic demo data"}
