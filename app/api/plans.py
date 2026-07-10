"""Plan (avto-band navbat) API — SellerHub shu yerga akt yuboradi.

`POST /v1/plans` SellerHub'dagi `store.enqueue(...)` chaqiruvining o'rnini
bosadi — endi HTTP orqali. Boshqa endpointlar admin panel / status polling
uchun. Hammasi API-key ostida (`X-Autoslot-Key`).
"""
from __future__ import annotations

from datetime import date

from flask import Blueprint, request, jsonify

from app.api.auth import require_api_key
from app.extensions import SessionLocal
from app.models import PostavkaGrabPlan
from app.engine import store

plans_bp = Blueprint("plans", __name__, url_prefix="/v1/plans")


def _parse_date(s):
    return date.fromisoformat(s) if s else None


@plans_bp.post("")
@require_api_key
def create_plan():
    """Aktni avto-band navbatiga qo'shadi/yangilaydi (UPSERT). SellerHub
    `postavki/routes.py`dagi enqueue payload'i shu yerga keladi.
    """
    d = request.get_json(silent=True) or {}
    try:
        shop = str(d["shop_uzum_id"])
        invoice_id = int(d["invoice_id"])
        volume = int(d.get("volume") or 0)
        max_date = _parse_date(d["max_date"])
    except (KeyError, ValueError, TypeError) as e:
        return jsonify(error=f"noto'g'ri payload: {e}"), 400
    if max_date is None:
        return jsonify(error="max_date shart"), 400

    # shop_name / owner_email payload'da kelishi mumkin (admin ko'rsatish uchun) —
    # store bu maydonlarni saqlamaydi (autoslot'da shops/users jadvali yo'q),
    # shuning uchun e'tiborsiz qoldiramiz. Kelajakda kerak bo'lsa qo'shiladi.
    with SessionLocal() as db:
        pid, action = store.enqueue(
            db,
            user_id=d.get("user_id"),
            shop_uzum_id=shop,
            invoice_id=invoice_id,
            invoice_number=d.get("invoice_number"),
            volume=volume,
            dim_group=d.get("dim_group"),
            pool_source=d.get("pool_source"),
            stock_id=d.get("stock_id"),
            max_date=max_date,
            min_date=_parse_date(d.get("min_date")),
            current_slot_ms=d.get("current_slot_ms"),
        )
        db.commit()
    return jsonify(id=pid, action=action, status="waiting"), 201


@plans_bp.get("")
@require_api_key
def list_plans():
    """Global navbat (admin panel / SellerHub status polling). ?status= ?shop= ?limit=."""
    status = request.args.get("status") or None
    shop = request.args.get("shop") or None
    try:
        limit = int(request.args.get("limit", "500"))
    except ValueError:
        limit = 500
    rows = store.list_for_admin(status=status, limit=limit)
    if shop:
        rows = [r for r in rows if str(r.get("shop_uzum_id")) == str(shop)]
    return jsonify(plans=rows, count=len(rows))


@plans_bp.get("/<int:pid>")
@require_api_key
def get_plan(pid: int):
    """Bitta rejaning holati (SellerHub polling)."""
    with SessionLocal() as db:
        r = db.get(PostavkaGrabPlan, pid)
        if not r:
            return jsonify(error="topilmadi"), 404
        return jsonify(
            id=r.id, status=r.status,
            shop_uzum_id=r.shop_uzum_id,
            invoice_id=r.invoice_id, invoice_number=r.invoice_number,
            booked_slot_ms=r.booked_slot_ms, error=r.error,
            attempts=r.attempts, timeout_count=r.timeout_count,
            failure_count=r.failure_count, priority=r.priority,
        )


@plans_bp.post("/<int:pid>/priority")
@require_api_key
def set_priority(pid: int):
    """ADMIN: navbat prioriteti (yuqori = oldin)."""
    d = request.get_json(silent=True) or {}
    try:
        val = store.set_priority(pid, int(d.get("priority", 0)))
    except (ValueError, TypeError):
        return jsonify(error="priority butun son bo'lishi kerak"), 400
    if val is None:
        return jsonify(error="topilmadi"), 404
    return jsonify(id=pid, priority=val)


@plans_bp.post("/<int:pid>/cancel")
@require_api_key
def cancel_plan(pid: int):
    """Enrollment'ni bekor qiladi (waiting/booking → canceled). Bu queue-admin
    amali (booking logikasi emas) — engine `store.py`ni verbatim saqlash uchun
    shu yerda bajariladi."""
    with SessionLocal() as db:
        r = db.get(PostavkaGrabPlan, pid)
        if not r:
            return jsonify(error="topilmadi"), 404
        if r.status in ("waiting", "booking"):
            r.status = "canceled"
            r.lease_until = None
            db.commit()
        return jsonify(id=pid, status=r.status)
