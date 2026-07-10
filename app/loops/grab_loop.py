"""Avto-slot grabber loop — app.py'dan VERBATIM lift (3-bosqich). Biznes logika o'zgarmagan.
Faqat import yo'llari + telegram helper manbai moslashtirildi.
"""
from __future__ import annotations

import os

from app.loops.notify import _send_telegram_chat, _send_admin_telegram


def _postavka_grab_loop():
    """Avto-slot grabber (Faza 2D — накладной-bo'yicha, cross-shop).

    Har POSTAVKA_GRAB_INTERVAL_SEC soniyada (default 5) barcha do'kon bo'yicha
    `waiting` avto-band rejalarni ko'rib chiqadi: har draft накладнойning O'Z
    bo'sh slotlarini so'rab (`time-slot/get`), maqsad-kunда slot bo'lsa band
    qiladi. Rejim env `POSTAVKA_SLOT_GRAB_MODE` (off/dry/live, default dry —
    band qilmaydi, faqat loglaydi). O'chirish: POSTAVKA_GRAB_LOOP=0.
    """
    import time as _t
    from app.engine import slot_grabber

    if os.environ.get("POSTAVKA_GRAB_LOOP", "1").strip().lower() in ("0", "false", "no"):
        print("[SlotGrab] grab loop o'chiq (POSTAVKA_GRAB_LOOP=0)")
        return
    try:
        interval = max(2, int(os.environ.get("POSTAVKA_GRAB_INTERVAL_SEC", "5").strip() or "5"))
    except Exception:
        interval = 5
    print(f"[SlotGrab] grab loop started — every {interval}s, mode={slot_grabber.grab_mode()}")
    while True:
        try:
            n = slot_grabber.run_grab_cycle()
            if n:
                print(f"[SlotGrab] cycle — {n} ta rejaга mos slot topildi")
        except Exception as e:
            print(f"[SlotGrab] cycle ERROR: {e!r}")
        _t.sleep(interval)
