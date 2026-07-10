"""Auto-slot testlari uchun pytest konfiguratsiyasi.

SellerHub conftest'idan moslashtirildi. Engine modullari (`store`, `slot_*`)
import paytida `app.extensions`ni tortadi, u esa create_engine'ni chaqiradi —
bare test muhitida (Postgres driver'siz) uziladi. Shu sabab `app.extensions`ni
soxta modul bilan almashtiramiz: `SessionLocal = None`. Testlar o'z in-memory
SQLite sessiyasini yaratib `store`/`allocator`ga uzatadi — global SessionLocal'ga
tegmaydi.
"""
from __future__ import annotations

import os
import sys
import types
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test_autoslot")

# Loyiha ildizini import yo'liga qo'sh (pytest qayerdan ishga tushmasin).
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# `app.extensions`ni stub qil — engine importlari uni tortadi, lekin testlar
# SessionLocal'ni CHAQIRMAYDI (o'z sessiyasini uzatadi).
if "app.extensions" not in sys.modules:
    import app  # noqa: F401 — `app` paketi mavjudligini ta'minlash
    _ext = types.ModuleType("app.extensions")
    _ext.SessionLocal = None
    _ext.engine = None
    sys.modules["app.extensions"] = _ext
