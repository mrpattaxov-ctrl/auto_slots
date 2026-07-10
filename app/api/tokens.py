"""Token push API — SellerHub Uzum tokenini shu yerga yuboradi.

`POST /v1/tokens {"token": "..."}` → `service_config` DB'ga yoziladi. Worker
(alohida process) undan o'qib Uzum'ga murojaat qiladi. TTL ~30s.

⚠️ VAQTINCHALIK: hozir SellerHub bilan bir token. VPS'da autoslot o'zining
alohida Uzum akkauntidan oladi (o'sha payt bu endpoint o'sha akkaunt tokenini
oladi yoki autoslot o'zi login qiladi).
"""
from __future__ import annotations

from flask import Blueprint, request, jsonify

from app.api.auth import require_api_key
from app.core import auth_helpers

tokens_bp = Blueprint("tokens", __name__, url_prefix="/v1/tokens")


@tokens_bp.post("")
@require_api_key
def push_token():
    d = request.get_json(silent=True) or {}
    token = (d.get("token") or "").strip()
    if not token:
        return jsonify(error="token shart"), 400
    auth_helpers.set_admin_token(token)
    # Xavfsizlik: tokenning o'zini qaytarmaymiz — faqat uzunligi (tasdiq uchun).
    return jsonify(status="ok", token_len=len(token)), 200
