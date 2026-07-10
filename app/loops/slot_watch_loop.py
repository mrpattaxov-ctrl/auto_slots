"""FBO slot-kuzatuvi loop — app.py'dan VERBATIM lift (3-bosqich). Biznes logika o'zgarmagan.
Faqat import yo'llari + telegram helper manbai moslashtirildi.
"""
from __future__ import annotations

import os

from app.loops.notify import _send_telegram_chat, _send_admin_telegram


def _postavka_slot_watch_loop():
    """FBO slot-kuzatuvi (Faza 0 — premissa sinovi, READ-ONLY).

    Har POSTAVKA_SLOT_WATCH_INTERVAL_MIN daqiqada (default 10) belgilangan
    do'kon(lar) uchun bir nechta tovar-miqdori bo'yicha bo'sh slotlarni
    o'qiydi va `postavka_slot_watch` jadvaliga yozadi. Har
    POSTAVKA_SLOT_WATCH_DIGEST_MIN daqiqada (default 60) batafsil xulosani
    admin Telegramiga yuboradi.

    Maqsad: «Uzum FBO slotlari vaqt o'tib o'zi bo'shaydimi?» savoliga isbot.
    HECH NARSA yaratmaydi/o'zgartirmaydi — 3-martalik `set` budjetiga tegmaydi.
    Butun loop'ni o'chirish: POSTAVKA_SLOT_WATCH_LOOP=0.
    Do'konlar: POSTAVKA_SLOT_WATCH_SHOPS="51948" (vergul bilan).
    """
    import time as _t
    from app.engine import slot_watch, slot_volume
    from app.engine import monitor as autoslot_monitor
    # Avto-slot: bo'shashni `bus`'ga publish qilish (Bosqich 4). Off: =0.
    autoslot_publish = os.environ.get("POSTAVKA_AUTOSLOT_PUBLISH", "1").strip().lower() not in ("0", "false", "no")

    # ✅ QAYTA YOQILDI (Abdulaziz, 2026-06-19): kechagi pauza «bot-himoya» deb
    # NOTO'G'RI taxmin qilingani uchun edi. Asl sabab `timeFrom=now` (Uzum endi
    # KELAJAK timeFrom talab qiladi) — `postavki/client.py`'da tuzatildi. Kuzatuvchi
    # read-only (hech narsa band qilmaydi) → ban xavfi yo'q. Favqulodda yana
    # to'xtatish kerak bo'lsa: env POSTAVKA_SLOT_WATCH_PAUSED=1.
    if os.environ.get("POSTAVKA_SLOT_WATCH_PAUSED", "0").strip().lower() in ("1", "true", "yes"):
        print("[SlotWatch] ⏸ PAUSED — POSTAVKA_SLOT_WATCH_PAUSED=1")
        return

    # Interval: POSTAVKA_SLOT_WATCH_INTERVAL_SEC (sekund) berilsa daqiqadan ustun —
    # sub-daqiqalik tez poll uchun (bo'shagan slotni tezroq ushlash, Abdulaziz
    # 2026-06-26). ⚠️ Har poll = LADDER uzunligicha time-slot so'rovi: masalan
    # 1 sek + 15 pog'ona = ~15 so'rov/sek portal token'iga → 429 xavfi. Avval
    # controlled probe/log bilan tasdiqlanglar. Default = daqiqa (xavfsiz).
    # Default 1 sek (Abdulaziz 2026-06-26 — bo'shagan slotni darhol ushlash uchun
    # eng tez poll). Sekinlashtirish: POSTAVKA_SLOT_WATCH_INTERVAL_SEC=10 (yoki
    # _MIN=1) env bilan — kodga tegmasdan. To'liq o'chirish: ..._LOOP=0 / _PAUSED=1.
    try:
        interval_sec = int(os.environ.get("POSTAVKA_SLOT_WATCH_INTERVAL_SEC", "1").strip() or "1")
    except Exception:
        interval_sec = 1
    if interval_sec <= 0:
        try:
            interval_sec = max(1, int(os.environ.get("POSTAVKA_SLOT_WATCH_INTERVAL_MIN", "1").strip() or "1")) * 60
        except Exception:
            interval_sec = 60
    try:
        digest_min = max(1, int(os.environ.get("POSTAVKA_SLOT_WATCH_DIGEST_MIN", "30").strip() or "30"))
    except Exception:
        digest_min = 30
    shops = [s.strip() for s in os.environ.get("POSTAVKA_SLOT_WATCH_SHOPS", "51948").split(",") if s.strip()]
    # Xulosа yuboriladigan Telegram chat id (admin hisобига bog'liq emas).
    tg_chat = os.environ.get("POSTAVKA_SLOT_WATCH_TG_CHAT", "110575962").strip()

    # POYGA RADARI (Abdulaziz 2026-07-06): tez detekt + parallel o'lchov rejimi.
    # =1 → har poll 1 yengil so'rov (slot chiqsa parallel 15-o'lchov), radar_sec
    # (0.4s) cadence. Default OFF = eski 15-narvon xulqi. Buzilsa → =0 qaytar.
    fast_radar = os.environ.get("POSTAVKA_FAST_RADAR", "0").strip().lower() not in ("0", "false", "no", "")
    # CHUQUR-PARALLEL SINOV (Abdulaziz 2026-07-06): fast-radardan USTUN. =1 → har
    # poll 15-narvonni PARALLEL o'lchaydi (detekt-darvozasiz) → «mavjud slot
    # kattalashди» (o'sish) ham tutiladi. ⚠️ ~37.5 so'rov/s (IP-blok tezligidan
    # ~10× baland) — faqat SINOV; 403 kelsa cooldown himoya qiladi. Qaytar: =0.
    deep_parallel = os.environ.get("POSTAVKA_DEEP_PARALLEL", "0").strip().lower() not in ("0", "false", "no", "")
    # PIPELINE-RADAR SINOV (Abdulaziz 2026-07-06): eng USTUN rejim. =1 → har
    # POSTAVKA_PIPELINE_INTERVAL_SEC (0.2s)'da YANGI 15-narvon o'lchov SUBMIT qiladi
    # (oldingisini KUTMASDAN, ustma-ust) → ~0.2s resolution. 0.2s×15 = ~75 so'rov/s.
    # ⚠️ FAQAT SINOV: 75/s uzoq ketsa ban. 403-cooldown himoya. Qaytarish: =0.
    pipeline_radar = os.environ.get("POSTAVKA_PIPELINE_RADAR", "0").strip().lower() not in ("0", "false", "no", "")
    try:
        pipeline_interval = max(0.05, float(os.environ.get("POSTAVKA_PIPELINE_INTERVAL_SEC", "0.2").strip() or "0.2"))
    except Exception:
        pipeline_interval = 0.2
    try:
        radar_sec = max(0.1, float(os.environ.get("POSTAVKA_FAST_RADAR_SEC", "0.4").strip() or "0.4"))
    except Exception:
        radar_sec = 0.4
    # DETECT-ONLY (Abdulaziz 2026-07-08): bitta qty-checker (DETECT_Q, masalan 50),
    # har _INTERVAL_SEC (10ms)'da SUBMIT (kutmasdan) → ~100/s uzluksiz. 15-narvon YO'Q.
    # 600ms KESISH YO'Q — so'rov erkin ishlaydi, _TIMEOUT_SEC (15s)'da reap; agar
    # _WATCHDOG_SEC (10s)'dan uzoq osilsa → Telegramга ALERT (bir marta).
    detect_only = os.environ.get("POSTAVKA_DETECT_ONLY", "0").strip().lower() not in ("0", "false", "no", "")
    try:
        detect_interval = max(0.005, float(os.environ.get("POSTAVKA_DETECT_ONLY_INTERVAL_SEC", "0.01").strip() or "0.01"))
    except Exception:
        detect_interval = 0.01
    try:
        detect_watchdog = max(1.0, float(os.environ.get("POSTAVKA_DETECT_WATCHDOG_SEC", "10").strip() or "10"))
    except Exception:
        detect_watchdog = 10.0
    try:
        detect_reap = max(detect_watchdog + 2, float(os.environ.get("POSTAVKA_DETECT_ONLY_TIMEOUT_SEC", "15").strip() or "15"))
    except Exception:
        detect_reap = 15.0
    detect_max_inflight = 400   # pile-up guard: shundan ko'p uchsa yangi SUBMIT o'tkaziladi

    if detect_only:
        _poll_once = None
        _poll_nap = detect_interval
        mode_label = (f"DETECT-ONLY qty={slot_volume._DETECT_Q} "
                      f"({detect_interval}s≈{1/detect_interval:.0f}/s, reap {detect_reap:.0f}s, alert {detect_watchdog:.0f}s)")
    elif pipeline_radar:
        _poll_once = None  # pipeline shoxobchasi SUBMIT qiladi (sync chaqirmaydi)
        _poll_nap = pipeline_interval
        mode_label = f"PIPELINE ({pipeline_interval}s = ~{15 / pipeline_interval:.0f} so'rov/s)"
    elif deep_parallel:
        _poll_once = slot_volume.poll_deep_parallel_once
        _poll_nap = radar_sec
        mode_label = "DEEP-PARALLEL"
    elif fast_radar:
        _poll_once = slot_volume.poll_fast_once
        _poll_nap = radar_sec
        mode_label = "FAST-RADAR"
    else:
        _poll_once = slot_volume.poll_volume_once
        _poll_nap = interval_sec
        mode_label = "ladder"
    # Fixed-rate pacing (tsikl aynan _poll_nap): so'rov/submit vaqti tsikldan
    # ayriladi → tezlik nishondan OSHMAYDI (ban-cheklov).
    _fixed_rate = deep_parallel or fast_radar
    _submit_mode = pipeline_radar or detect_only   # don't-wait SUBMIT shoxobchasi
    # Pipeline/detect-only pool. detect-only → ISSIQ (fast-read) thread'lar, reap
    # timeout bilan (600ms YO'Q); pipeline → oddiy 64-pool.
    _pipeline_pool = None
    _pending = []  # (future, submit_monotonic, shop) — watchdog + tartib uchun
    if _submit_mode:
        from concurrent.futures import ThreadPoolExecutor as _TPE
        if detect_only:
            _pipeline_pool = _TPE(max_workers=min(detect_max_inflight, 128),
                                  thread_name_prefix="detectonly",
                                  initializer=slot_volume.client.enable_fast_read,
                                  initargs=(detect_reap,))
        else:
            _pipeline_pool = _TPE(max_workers=64)

    print(f"[SlotWatch] loop started — mode={mode_label}, "
          f"every {_poll_nap}s, digest every {digest_min} min, shops={shops}, tg={tg_chat or 'admin'}")
    # Digest SOATGA moslangan: epoch'ni digest_min'lik «bucket»larga bo'lamiz
    # (digest_min=30 → har soat :00 va :30; UTC↔Toshkent farqi butun soat
    # bo'lgani uchun chegaralar ikkala mintaqada ham aynan tushadi). Bucket
    # o'zgarganda yuboramiz → restart/qotish bo'lsa ham digest baribir keyingi
    # :00/:30 chegarasiga to'g'ri keladi (taymer «loop boshidan» surilmaydi).
    last_digest_bucket = None
    err_state: dict[str, bool] = {}  # do'kon → hozir xatomi (signalni bir marta yuborish uchun)

    def _alert(msg: str):
        try:
            (_send_telegram_chat(tg_chat, msg) if tg_chat else _send_admin_telegram(msg))
        except Exception as _te:
            print(f"[SlotWatch] signal yuborilmadi: {_te!r}")

    # 403 (IP-blok) / xato COOLDOWN: ketma-ket xatoda poll orasidagi uyqu
    # bosqichma-bosqich oshadi (60s → 5daq → 15daq) — bloklangan IP «sovisin».
    # Aks holda har interval_sec'da urish WAF blokini TIRIK saqlaydi (2026-07-03
    # Abdulaziz: 1s poll ~5 soatda IP-blok → WiFi/IP almashguncha 403 davom etdi).
    # Muvaffaqiyatda darhol normal interval'ga qaytadi.
    consec_err = 0
    cooldown_steps = (60, 300, 900)

    while True:
        iter_error = False
        cycle_start = _t.monotonic()   # fixed-rate pacing (FAST-RADAR aniq 2.5/s)
        try:
            if _submit_mode:
                _submit_fn = (slot_volume.poll_detect_only if detect_only
                              else slot_volume.poll_pipeline_measure)
                # Pile-up guard: juda ko'p uchayotgan bo'lsa yangi SUBMIT qilmaymiz
                # (osilib qolgan so'rovlar thread/xotirani bosmasin).
                if len(_pending) < detect_max_inflight:
                    for s in shops:
                        def _pub(evs, pool, dim, _shop=s):
                            autoslot_monitor.publish_freed(
                                evs, pool_source=pool, dim_group=dim, source_shop_id=_shop)
                        _now_m = _t.monotonic()
                        _fut = _pipeline_pool.submit(
                            _submit_fn, s, (_pub if autoslot_publish else None), _now_m)
                        _pending.append((_fut, _now_m, s))
                elif detect_only:
                    print(f"[SlotWatch] pile-up guard: {len(_pending)} so'rov uchmoqda — SUBMIT o'tkazildi")
                # WATCHDOG (detect-only): _watchdog (10s) dan uzoq osilgan so'rov →
                # Telegram alert (har so'rovga BIR marta) = «nimadir jiddiy buzildi».
                if detect_only:
                    _now_m = _t.monotonic()
                    for _fut, _t0, _sh in _pending:
                        if (not _fut.done()) and (_now_m - _t0) >= detect_watchdog and not getattr(_fut, "_wd_alerted", False):
                            _fut._wd_alerted = True
                            _alert(f"⚠️ Slot-so'rov {_now_m - _t0:.0f}s dan beri javob bermayapti "
                                   f"(do'kon {_sh}). Odatda ~0.2s — nimadir sekinlashgan/qotgan.")
                # Tugaganlarni yig'ib event/xatoni tekshiramiz (bloklanmaymiz).
                done = [it for it in _pending if it[0].done()]
                _pending = [it for it in _pending if not it[0].done()]
                nev = 0
                for _fut, _t0, _sh in done:
                    try:
                        n, err_msg = _fut.result()
                        if err_msg:
                            iter_error = True
                            print(f"[SlotWatch] detect o'lchov XATO: {err_msg}")
                        else:
                            nev += n
                    except Exception as e:
                        print(f"[SlotWatch] detect future ERROR: {e!r}")
                if nev:
                    print(f"[SlotWatch] {nev} ta yangi bo'shagan slot ({len(_pending)} uchmoqda)")
            else:
                for s in shops:
                    err_msg = None
                    try:
                        def _publish(evs, pool, dim, _shop=s):
                            autoslot_monitor.publish_freed(
                                evs, pool_source=pool, dim_group=dim, source_shop_id=_shop)
                        n, err_msg = _poll_once(
                            s, on_events=(_publish if autoslot_publish else None))
                        print(f"[SlotWatch] shop={s} volume poll — {n} ta yangi event" + (f" — XATO: {err_msg}" if err_msg else ""))
                    except Exception as e:
                        err_msg = f"poll crash: {e!r}"[:140]
                        print(f"[SlotWatch] shop={s} poll ERROR: {e!r}")
                    # Xato/ban/429 → Telegramga QISQA signal (faqat holat o'zgarganda — spam yo'q).
                    if err_msg:
                        iter_error = True
                    was_err = err_state.get(s, False)
                    if err_msg and not was_err:
                        err_state[s] = True
                        _alert(f"⚠️ Slot-kuzatuv xato\nDo'kon {s}: {err_msg}")
                    elif not err_msg and was_err:
                        err_state[s] = False
                        _alert(f"✅ Slot-kuzatuv tiklandi (do'kon {s})")
            bucket = int(_t.time() // (digest_min * 60))
            if last_digest_bucket is None:
                last_digest_bucket = bucket  # boshlang'ich — darhol yubormaymiz, keyingi :00/:30 ni kutamiz
            elif bucket != last_digest_bucket:
                last_digest_bucket = bucket
                for s in shops:
                    try:
                        name = s
                        text = slot_volume.build_volume_digest(s, name)
                        if text:
                            sent = _send_telegram_chat(tg_chat, text) if tg_chat else _send_admin_telegram(text)
                            if sent:
                                print(f"[SlotWatch] shop={s} digest sent to Telegram")
                    except Exception as e:
                        print(f"[SlotWatch] shop={s} digest ERROR: {e!r}")
        except Exception as e:
            iter_error = True
            print(f"[SlotWatch] unexpected error: {e!r}")
        # Cooldown: xatosiz → normal interval; ketma-ket xatoda uyqu oshadi
        # (bloklangan IP hammalamaslik uchun). Muvaffaqiyatda 0 ga qaytadi.
        if iter_error:
            consec_err += 1
            nap = cooldown_steps[min(consec_err - 1, len(cooldown_steps) - 1)]
            if consec_err == 1:
                print(f"[SlotWatch] xato aniqlandi — cooldown {nap}s "
                      f"(IP-blok bo'lishi mumkin; hammalamaslik uchun sekinlashtiramiz)")
        else:
            if consec_err:
                print(f"[SlotWatch] tiklandi — normal interval {_poll_nap}s")
            consec_err = 0
            if _submit_mode or _fixed_rate:
                # Fixed-rate: bir TSIKL aynan _poll_nap bo'lsin. So'rov/submit qancha
                # vaqt olsa, shuncha kam uxlaymiz → aniq nishon-tezlik. Submit rejimda
                # (pipeline/detect-only) SUBMIT deyarli oniy → nap ≈ interval.
                nap = max(0.0, _poll_nap - (_t.monotonic() - cycle_start))
            else:
                nap = _poll_nap
        _t.sleep(nap)
