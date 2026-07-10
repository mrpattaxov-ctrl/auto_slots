"""Servis-to-servis autentifikatsiya: API-key.

SellerHub har so'rovga `X-Autoslot-Key` header'ini qo'shadi. VPS'da bu TLS
ustidan ketadi + kelajakda HMAC(body) qo'shiladi. Health endpoint'lari
himoyalanmaydi (infra probe'lari uchun).
"""
from __future__ import annotations

from functools import wraps

from flask import request, jsonify

from app.config import AUTOSLOT_API_KEY


def require_api_key(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not AUTOSLOT_API_KEY:
            # Kalit sozlanmagan bo'lsa — xavfsiz tomonga: rad et.
            return jsonify(error="AUTOSLOT_API_KEY sozlanmagan"), 503
        supplied = (request.headers.get("X-Autoslot-Key") or "").strip()
        if supplied != AUTOSLOT_API_KEY:
            return jsonify(error="unauthorized"), 401
        return fn(*args, **kwargs)

    return wrapper
