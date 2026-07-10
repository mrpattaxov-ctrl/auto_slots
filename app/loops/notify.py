"""Telegram helper'lar — app.py'dan lift (3-bosqich).

`_send_telegram_chat` va `_tg_config` VERBATIM ko'chirildi. `_send_admin_telegram`
MOSLASHTIRILDI: autoslot'da `User` jadvali yo'q (admin telegram_id manbai yo'q),
shuning uchun no-op (False qaytaradi). Loop'lar odatda
`_send_telegram_chat(POSTAVKA_SLOT_WATCH_TG_CHAT, ...)` ishlatadi — env chat id,
admin yozuvsiz; admin-fallback faqat tg_chat bo'sh bo'lganda urinadi.
"""
from __future__ import annotations

import os

from app.config import DATA_DIR

_TELEGRAM_CONFIG_PATH = os.path.join(DATA_DIR, "telegram_config.json")


def _tg_config() -> dict:
    # Environment variables take priority. Falls back to on-disk JSON for
    # legacy/dev setups that update the token via the admin UI.
    env_token = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    env_username = (os.environ.get("TELEGRAM_BOT_USERNAME") or "").strip()
    if env_token:
        return {"bot_token": env_token, "bot_username": env_username}
    try:
        import json
        with open(_TELEGRAM_CONFIG_PATH) as f:
            return json.load(f)
    except Exception:
        return {}


def _send_telegram_chat(chat_id: str, text: str) -> bool:
    """Send a plain Markdown message to an explicit Telegram chat id.

    Best-effort — returns False (and logs) if the bot isn't configured or the
    chat id is empty. Used by background loops (e.g. postavka slot-watcher,
    which targets POSTAVKA_SLOT_WATCH_TG_CHAT — no admin record needed).
    """
    try:
        import telebot as _tb
        import time as _t
    except Exception as e:
        print(f"[Telegram] telebot import failed: {e!r}")
        return False

    cfg = _tg_config()
    token = (cfg.get("bot_token") or "").strip()
    chat_id = (str(chat_id) if chat_id else "").strip()
    if not token or not chat_id:
        return False

    # O'zgaruvchan tarmoq (O'zbekistonda Telegram tez-tez sekinlashadi) tufayli
    # api.telegram.org ga ulanish timeout bo'lishi mumkin — shu sabab bir necha
    # marta qayta urinamiz (orasida qisqa kutib). Best-effort: hammasi tushsa False.
    attempts = 4
    for i in range(attempts):
        try:
            _tb.TeleBot(token, threaded=False).send_message(chat_id, text, parse_mode="Markdown")
            if i:
                print(f"[Telegram] yuborildi ({i + 1}-urinishda)")
            return True
        except Exception as e:
            print(f"[Telegram] chat send urinish {i + 1}/{attempts} muvaffaqiyatsiz: {e!r}"[:180])
            if i < attempts - 1:
                _t.sleep(2 * (i + 1))  # 2s, 4s, 6s backoff
    return False


def _send_admin_telegram(text: str) -> bool:
    """SellerHub'da admin User.telegram_id'ga yuborardi. Autoslot'da User jadvali
    yo'q → no-op (False). Loop'lar tg_chat (env) ishlatadi; bu faqat fallback.
    """
    print("[Telegram] _send_admin_telegram: autoslot'da admin yozuvi yo'q (no-op)")
    return False
