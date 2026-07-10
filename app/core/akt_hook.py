"""Akt-kesh seam.

SellerHub'da band qilingandan keyin allocator/booking loop «Акт отправки» PDF
keshini yangilardi (`postavki.akt_cache.warm_one_async`). Bu jadval
(`postavki_invoice_akts`) SellerHub'DA QOLADI — Auto-slot'ga ko'chirilmaydi.

Yangi arxitekturada: band bo'lganda Auto-slot SellerHub'ga callback yuboradi,
SellerHub esa O'ZINING akt keshini yangilaydi.

Bosqich 2 (skelet): stub — hech nima qilmaydi, faqat log. Callback 4-5
bosqichda ulanadi (SELLERHUB_CALLBACK_URL). Interfeys engine kutgani bilan
bir xil: `warm_one_async(shop_uzum_id, invoice_id, date_updated=None)`.
"""
from __future__ import annotations


def warm_one_async(shop_uzum_id, invoice_id, date_updated=None) -> None:
    # TODO(bosqich-4): SellerHub callback'iga akt-refresh signalini qo'shish
    # (booked callback ichida) — SellerHub o'z akt_cache.warm_one_async'ini
    # chaqiradi. Hozircha no-op.
    print(f"[autoslot.akt_hook] stub warm_one_async shop={shop_uzum_id} "
          f"invoice={invoice_id} (callback 4-bosqichda ulanadi)")
