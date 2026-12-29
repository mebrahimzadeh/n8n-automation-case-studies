from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException

from ..models import now_iso, store
from ..schemas import AppointmentIn

router = APIRouter(tags=["calendar"])
SLOT_HOURS = [9, 10, 11, 13, 14, 15, 16]


@router.get("/api/calendar/slots")
def slots(date: str):
    booked = {a["starts_at"] for a in store.appointments if a["status"] == "booked"}
    out = []
    for h in SLOT_HOURS:
        starts = f"{date}T{h:02d}:00:00"
        out.append({"starts_at": starts, "available": starts not in booked})
    return {"date": date, "slots": out, "data_label": "Synthetic demo data"}


@router.post("/api/appointments", status_code=201)
def create_appointment(body: AppointmentIn):
    try:
        start = datetime.fromisoformat(body.starts_at)
    except ValueError:
        raise HTTPException(422, {"code": "invalid_datetime", "message": "starts_at must be ISO datetime"})
    if start.hour not in SLOT_HOURS:
        raise HTTPException(422, {"code": "invalid_slot", "message": "outside synthetic slot hours"})
    if any(a["starts_at"] == body.starts_at and a["status"] == "booked" for a in store.appointments):
        raise HTTPException(409, {"code": "slot_taken", "message": "slot already booked"})
    row = {"id": store.next_id("appointments"), "customer_ref": body.customer_ref,
           "service": body.service, "starts_at": body.starts_at,
           "ends_at": (start + timedelta(minutes=45)).isoformat(),
           "status": "booked", "reminder_sent_at": None,
           "is_synthetic": True, "created_at": now_iso()}
    store.appointments.append(row)
    return row


@router.post("/api/appointments/{appointment_id}/remind")
def remind(appointment_id: int):
    for row in store.appointments:
        if row["id"] == appointment_id:
            row["reminder_sent_at"] = now_iso()
            store.outbox.append({
                "id": store.next_id("outbox"), "channel": "mock",
                "recipient_ref": row["customer_ref"], "template": "appointment_reminder",
                "body": f"یادآوری نوبت {row['starts_at']} (Mock — not sent)",
                "status": "queued_mock", "is_synthetic": True, "created_at": now_iso(),
            })
            return row
    raise HTTPException(404, {"code": "not_found", "message": "appointment not found"})
