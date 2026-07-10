"""Health / readiness / metrics.

- /healthz  — liveness: process tirikmi (DB'ga tegmaydi).
- /readyz   — readiness: DB ulanishi bor-yo'qligini tekshiradi. (Token +
              loop-heartbeat tekshiruvlari 3-4 bosqichda qo'shiladi.)
- /metrics  — Prometheus matni. Queue chuqurligi 4-bosqichda to'ldiriladi.
"""
from __future__ import annotations

from flask import Blueprint, jsonify, Response
from sqlalchemy import text

health_bp = Blueprint("health", __name__)


@health_bp.get("/healthz")
def healthz():
    return jsonify(status="ok", service="autoslot"), 200


@health_bp.get("/readyz")
def readyz():
    from app.extensions import engine
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        return jsonify(status="not-ready", db=str(exc)), 503
    # Token mavjudligi (push qilinganmi) — Uzum chaqiruvlari uchun shart.
    try:
        from app.core import auth_helpers
        token = "present" if auth_helpers._get_admin_token() else "absent"
    except Exception:
        token = "unknown"
    return jsonify(status="ready", db="ok", token=token), 200


@health_bp.get("/metrics")
def metrics():
    # Bosqich-1 stub. 4-bosqichda queue depth / booked / failed qo'shiladi.
    lines = [
        "# HELP autoslot_up Servis ishlayaptimi",
        "# TYPE autoslot_up gauge",
        "autoslot_up 1",
    ]
    return Response("\n".join(lines) + "\n", mimetype="text/plain")
