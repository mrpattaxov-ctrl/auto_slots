"""Token seam — Auto-slot Uzum tokenini QAYERDAN oladi.

╔══════════════════════════════════════════════════════════════════════╗
║ TOKEN REJASI (foydalanuvchi tasdiqladi)                                ║
║                                                                        ║
║  HOZIR (ajratish bosqichi): SellerHub `POST /v1/tokens` orqali token   ║
║  push qiladi → `service_config` DB jadvaliga yoziladi. API va WORKER   ║
║  ALOHIDA process — shuning uchun DB umumiy nuqta: API yozadi, worker   ║
║  o'qiydi (qisqa TTL kesh bilan, 10ms loop DB'ni bosmasin).             ║
║  Fallback: `UZUM_ADMIN_TOKEN` ENV.                                     ║
║                                                                        ║
║  KELAJAKDA (VPS'ga ajratganda): Auto-slot O'ZINING ALOHIDA Uzum seller ║
║  akkauntidan token oladi. SellerHub bilan HECH QACHON bitta tokenda    ║
║  ishlamaydi. → Ajratishdan oldin yangi Uzum akkaunt ochib ulash kerak. ║
╚══════════════════════════════════════════════════════════════════════╝

Interfeys `client.py` kutgani bilan bir xil: `_get_admin_token() -> str`.
"""
from __future__ import annotations

import threading
import time

from app.config import UZUM_ADMIN_TOKEN

_TOKEN_KEY = "uzum_admin_token"
_TTL_SEC = 30.0  # worker DB'dan har ~30s da qayta o'qiydi (token soatlab yashaydi)

_lock = threading.Lock()
_cache = {"token": "", "ts": 0.0}


def _read_db_token() -> str:
    """`service_config`dan tokenni o'qiydi. DB yo'q/xato → bo'sh (env fallback)."""
    try:
        from app.extensions import SessionLocal
        from app.models import ServiceConfig
        if not SessionLocal:
            return ""
        with SessionLocal() as db:
            row = db.get(ServiceConfig, _TOKEN_KEY)
            return (row.value or "").strip() if row else ""
    except Exception as e:
        print(f"[auth] token DB o'qish xato: {e!r}")
        return ""


def set_admin_token(token: str) -> None:
    """SellerHub push qilganda (`POST /v1/tokens`) chaqiriladi — DB'ga yozadi
    (worker o'qishi uchun) va shu process keshini darhol yangilaydi."""
    token = (token or "").strip()
    try:
        from app.extensions import SessionLocal
        from app.models import ServiceConfig
        if SessionLocal:
            with SessionLocal() as db:
                row = db.get(ServiceConfig, _TOKEN_KEY)
                if row:
                    row.value = token
                else:
                    db.add(ServiceConfig(key=_TOKEN_KEY, value=token))
                db.commit()
    except Exception as e:
        print(f"[auth] token DB yozish xato: {e!r}")
    with _lock:
        _cache["token"] = token
        _cache["ts"] = time.time()


def _get_admin_token() -> str:
    """Uzum portal API tokeni. Barcha Uzum chaqiruvlari shuni ishlatadi.

    Kesh (TTL 30s) → DB (`service_config`) → `UZUM_ADMIN_TOKEN` ENV.
    10ms booking loop ~100/s chaqiradi — TTL DB'ni ~30s da bir marta o'qishga
    tushiradi, qolgani keshdan.
    """
    now = time.time()
    with _lock:
        if _cache["ts"] > 0 and (now - _cache["ts"]) < _TTL_SEC:
            return _cache["token"]
    tok = _read_db_token() or UZUM_ADMIN_TOKEN
    with _lock:
        _cache["token"] = tok
        _cache["ts"] = now
    return tok
