from fastapi import APIRouter, HTTPException

from .. import logic
from ..models import now_iso, store
from ..schemas import InvoiceIn, OrderIn

router = APIRouter(tags=["orders"])


@router.get("/api/inventory/{sku}")
def get_inventory(sku: str):
    item = store.inventory.get(sku.upper())
    if item is None:
        raise HTTPException(404, {"code": "unknown_sku", "message": f"{sku} not in synthetic inventory"})
    return {**item, "data_label": "Synthetic demo data"}


@router.post("/api/orders", status_code=201)
def create_order(body: OrderIn):
    extracted = logic.mock_extract_order_items(body.raw_text)
    items = extracted["items"]
    unavailable = [it["sku"] for it in items
                   if it["sku"] not in store.inventory
                   or store.inventory[it["sku"]]["stock_qty"] < it["qty"]]
    needs_review = extracted["confidence"] < 0.75 or bool(unavailable) or not items
    order = {
        "id": store.next_id("orders"), "customer_ref": body.customer_ref,
        "raw_text": body.raw_text, "items": items, "confidence": extracted["confidence"],
        "unavailable_skus": unavailable,
        "status": "needs_review" if needs_review else "ready_for_invoice",
        "subtotal_toman": None, "tax_toman": None, "total_toman": None, "invoice_no": None,
        "is_synthetic": True, "created_at": now_iso(),
    }
    if not needs_review:
        totals = logic.calculate_totals(items, store.inventory)
        order.update({k: totals[k] for k in ("subtotal_toman", "tax_toman", "total_toman")})
        order["lines"] = totals["lines"]
    else:
        store.approvals.append({
            "id": store.next_id("approvals"), "workflow_name": "02-order-to-invoice",
            "payload": {"order_id": order["id"], "unavailable_skus": unavailable},
            "reason": "low_confidence_or_unavailable", "status": "pending",
            "decided_by": None, "decided_at": None, "is_synthetic": True, "created_at": now_iso(),
        })
    store.orders.append(order)
    return order


@router.post("/api/invoices", status_code=201)
def create_invoice(body: InvoiceIn):
    unavailable = [it["sku"] for it in body.items
                   if it["sku"] not in store.inventory
                   or store.inventory[it["sku"]]["stock_qty"] < it["qty"]]
    if unavailable:
        raise HTTPException(409, {"code": "unavailable", "message": f"unavailable: {unavailable}"})
    totals = logic.calculate_totals(body.items, store.inventory)
    for it in body.items:
        store.inventory[it["sku"]]["stock_qty"] -= it["qty"]
    return {"invoice_no": f"INV-DEMO-{len(store.orders) + 1:04d}", "customer_ref": body.customer_ref,
            **totals, "is_synthetic": True, "created_at": now_iso()}
