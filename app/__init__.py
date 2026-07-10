"""Auto-slot Flask app factory — FAQAT API qatlami.

Fon loop'lari (booking/monitor/allocator) bu yerda emas — ular `worker.py`
process'ida ishlaydi (BACKGROUND_WORKER_MODE=1). Bu SellerHub'ning gunicorn
vs worker.py bo'linishini aynan takrorlaydi.

Bosqich 1 (skelet): faqat health + auth middleware. Plan/token/callback
endpointlari 4-bosqichda qo'shiladi; engine 2-bosqichда ko'chiriladi.
"""
from __future__ import annotations

from flask import Flask


def create_app() -> Flask:
    app = Flask(__name__)

    # Health (auth talab qilinmaydi — infra probe'lari uchun).
    from app.api.health import health_bp
    app.register_blueprint(health_bp)

    # API-key ostidagi endpointlar (har view'da @require_api_key).
    from app.api.plans import plans_bp
    from app.api.tokens import tokens_bp
    app.register_blueprint(plans_bp)
    app.register_blueprint(tokens_bp)

    # TODO(bosqich-5): SellerHub callback qabul qiluvchi (booked/failed) — ehtimol
    # SellerHub tomonida; autoslot faqat callback YUBORADI (akt_hook orqali).

    return app
