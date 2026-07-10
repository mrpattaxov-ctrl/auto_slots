"""Auto-slot fon worker — loop threadlarni ishga tushiradi.

3-bosqich: 4 loop app.py'dan `app/loops/`ga lift qilindi va shu yerda spawn
qilinadi (SellerHub worker.py uslubida: har biri ENV-guard ostida, daemon
thread). Loop tanalarining o'zi ham ichki guard'ni qayta tekshiradi.

Rejim (ENV):
  POSTAVKA_BOOKING_LOOP=1   + POSTAVKA_BOOKING_MODE=dry|live|off   (aktiv Gen-2)
  POSTAVKA_SLOT_WATCH_LOOP  (monitor, default 0)
  POSTAVKA_GRAB_LOOP        (Gen-0 grabber, default 0)
  POSTAVKA_AUTOSLOT_LOOP    (allokator konsumeri, default 0)

TOKEN: hozircha SellerHub'dan vaqtincha (UZUM_ADMIN_TOKEN ENV). Auto-login
scheduler ISHGA TUSHIRILMAYDI — autoslot'ning o'z Uzum akkaunti hali yo'q
(VPS'ga ajratganda qo'shiladi).
"""
from __future__ import annotations

import os
import sys
import time
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _on(name: str, default: str = "1") -> bool:
    return os.environ.get(name, default).strip().lower() not in ("0", "false", "no")


print(f"[autoslot-worker] Ishga tushdi (PID {os.getpid()})")

from app.loops.booking_loop import _postavka_booking_loop
from app.loops.slot_watch_loop import _postavka_slot_watch_loop
from app.loops.grab_loop import _postavka_grab_loop
from app.loops.allocator_loop import _postavka_allocator_loop
from app.core.uzum_login import token_refresh_loop

threads: list[threading.Thread] = []


def _spawn(fn, name: str):
    t = threading.Thread(target=fn, daemon=True, name=name)
    t.start()
    threads.append(t)
    print(f"[autoslot-worker] Started: {name}")


# FBO slot-kuzatuvi (monitor). Default 0.
if _on("POSTAVKA_SLOT_WATCH_LOOP", "0"):
    _spawn(_postavka_slot_watch_loop, "postavka-slot-watch")

# Avto-slot allokator konsumeri (bus). Default 0.
if _on("POSTAVKA_AUTOSLOT_LOOP", "0"):
    _spawn(_postavka_allocator_loop, "postavka-allocator")

# Gen-0 grabber. Default 0.
if _on("POSTAVKA_GRAB_LOOP", "0"):
    _spawn(_postavka_grab_loop, "postavka-grab")

# Avto-band protsessori (aktiv Gen-2). Default 1.
if _on("POSTAVKA_BOOKING_LOOP", "1"):
    _spawn(_postavka_booking_loop, "postavka-booking")

# Autoslot O'Z avto-login'i (UZUM_LOGIN/PASSWORD berilsa) — o'z tokenini olib
# har kuni 23:00 (Toshkent) yangilaydi. Creds yo'q → loop o'zi darhol chiqadi.
_spawn(token_refresh_loop, "autoslot-token-refresh")

print(f"[autoslot-worker] {len(threads)} loop thread ishlayapti.")

while True:
    time.sleep(60)
    alive = [t.name for t in threads if t.is_alive()]
    dead = [t.name for t in threads if not t.is_alive()]
    if dead:
        print(f"[autoslot-worker] OGOHLANTIRISH: o'lgan threadlar: {dead}, tirik: {alive}")
    else:
        print(f"[autoslot-worker] Heartbeat OK — {len(alive)} thread tirik")
