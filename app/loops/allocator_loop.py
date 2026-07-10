"""Avto-slot allokator loop — app.py'dan VERBATIM lift (3-bosqich). Biznes logika o'zgarmagan.
Faqat import yo'llari + telegram helper manbai moslashtirildi.
"""
from __future__ import annotations

import os

from app.loops.notify import _send_telegram_chat, _send_admin_telegram


def _postavka_allocator_loop():
    """Avto-slot ALLOKATOR konsumeri (Bosqich 4+).

    `bus`'dan SlotFreedEvent oqimini doimiy iste'mol qiladi: event kelganda
    bucket+kunni kutayotgan nomzodlarni topadi → (B5) «vaqt+hajm» tanlaydi →
    (B6) atomic-claim + parallel band qiladi. HOZIR (B4) faqat nomzodlarni
    topib loglaydi (band qilmaydi). Monitor (slot-watch loop) `bus`'ga publish
    qiladi — bu loop o'sha process ichida drain qiladi (navbat to'lmasin).
    O'chirish: POSTAVKA_AUTOSLOT_LOOP=0.
    """
    from app.engine import allocator
    if os.environ.get("POSTAVKA_AUTOSLOT_LOOP", "1").strip().lower() in ("0", "false", "no"):
        print("[autoslot] allokator loop o'chiq (POSTAVKA_AUTOSLOT_LOOP=0)")
        return
    # Telegram bildirishnoma (DI) — slot-watch bilan bir chatga (band/sinov xabari).
    tg_chat = os.environ.get("POSTAVKA_SLOT_WATCH_TG_CHAT", "110575962").strip()
    allocator.set_notifier(lambda text: _send_telegram_chat(tg_chat, text) if tg_chat
                           else _send_admin_telegram(text))
    allocator.run()  # bus.consume_forever — bloklaydi (daemon thread)
