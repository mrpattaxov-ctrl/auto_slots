"""Autoslot O'Z Uzum tokenini oladi — mustaqil avto-login.

SellerHub'ning `_uzum_auto_login` mexanizmi (OAuth2 password grant) autoslot
uchun moslashtirildi: o'z login+paroli (env `UZUM_LOGIN`/`UZUM_PASSWORD`) bilan
Uzum seller'ga kiradi, tokenni oladi va `service_config` DB'ga saqlaydi
(`auth_helpers.set_admin_token`). Startда bir marta + har kuni soat
`UZUM_LOGIN_HOUR` (default 23:00, Toshkent) da yangilaydi.

Bu — autoslot'ning O'Z Uzum akkauntiga o'tish qadami: creds berilsa autoslot
tokenini O'ZI boshqaradi (SellerHub push kerak emas). Creds YO'Q bo'lsa loop
ishga tushmaydi — SellerHub push / `UZUM_ADMIN_TOKEN` ishlatiladi.

Eslatma: Uzum access_token qisqa yashashi mumkin (SellerHub har 90 daqiqada
yangilaydi). Agar kunduzi 401 ko'rilsa, `UZUM_LOGIN_HOUR` yetarli emas —
tez-tez yangilash kerak bo'ladi. Hozir talab bo'yicha kuniga 1 marta (23:00).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode

from app.config import (
    UZUM_LOGIN, UZUM_PASSWORD, UZUM_OAUTH_BASIC, UZUM_LOGIN_HOUR,
)
from app.core import auth_helpers

_TASHKENT = timezone(timedelta(hours=5))  # UTC+5, DST yo'q


def has_credentials() -> bool:
    return bool(UZUM_LOGIN and UZUM_PASSWORD)


def auto_login() -> bool:
    """O'z login+parol bilan Uzum'ga kirib token oladi va DB'ga saqlaydi.
    SellerHub `_uzum_auto_login` bilan bir xil OAuth oqim. -> True muvaffaqiyatда.
    """
    if not has_credentials():
        print("[autoslot.login] UZUM_LOGIN/UZUM_PASSWORD yo'q — avto-login o'tkazildi")
        return False
    try:
        form_data = urlencode({
            "grant_type": "password",
            "username": UZUM_LOGIN.strip(),
            "password": UZUM_PASSWORD.strip(),
        }).encode()
        req = Request(
            "https://api-seller.uzum.uz/api/oauth/token",
            method="POST",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": f"Basic {UZUM_OAUTH_BASIC}",
            },
            data=form_data,
        )
        with urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode())

        token = body.get("access_token") or ""
        if not token:
            print("[autoslot.login] OAuth OK, lekin access_token yo'q:", list(body.keys()))
            return False
        if not token.startswith("Bearer "):
            token = f"Bearer {token}"

        auth_helpers.set_admin_token(token)   # → service_config DB (worker + api ko'radi)
        expires_in = body.get("expires_in", "?")
        print(f"[autoslot.login] Token yangilandi {datetime.utcnow().isoformat()} "
              f"(expires_in={expires_in}s)")
        return True
    except HTTPError as e:
        resp_body = e.read().decode(errors="ignore")
        print(f"[autoslot.login] HTTP {e.code}: {resp_body[:300]}")
        return False
    except Exception as e:
        print(f"[autoslot.login] Xato: {e!r}")
        return False


def _seconds_until_next(hour: int) -> float:
    """Toshkent vaqtida keyingi `hour`:00 gacha soniya."""
    now = datetime.now(_TASHKENT)
    target = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if target <= now:
        target = target + timedelta(days=1)
    return (target - now).total_seconds()


def token_refresh_loop():
    """Startда darhol bir marta login + har kuni UZUM_LOGIN_HOUR (Toshkent) da
    yangilaydi. Creds yo'q bo'lsa darhol chiqadi (no-op)."""
    import time as _t
    if not has_credentials():
        print("[autoslot.login] refresh loop o'chiq (UZUM_LOGIN/PASSWORD yo'q — "
              "SellerHub push / UZUM_ADMIN_TOKEN ishlatiladi)")
        return
    print(f"[autoslot.login] refresh loop started — startда + har kuni {UZUM_LOGIN_HOUR}:00 (Toshkent)")
    auto_login()   # startда darhol
    while True:
        sleep_sec = _seconds_until_next(UZUM_LOGIN_HOUR)
        nxt = (datetime.now(_TASHKENT) + timedelta(seconds=sleep_sec)).isoformat()
        print(f"[autoslot.login] keyingi yangilash: {nxt} (~{sleep_sec/3600:.1f} soat)")
        _t.sleep(max(60.0, sleep_sec))
        auto_login()
