# Auto-slot — mustaqil mikroservis

Uzum FBO yetkazib berish slotlarini avtomatik band qiluvchi tizim. Ilgari
SellerHub ichida edi — endi alohida servis sifatida ajratilmoqda.

**Qat'iy shart:** biznes logika (booker/allocator/monitor/queue/atomic-claim/
retry/priority) bir baytga ham o'zgarmaydi. Faqat SellerHub'dan ajratiladi.

To'liq arxitektura: SellerHub'dagi `autoslot-architecture` artefaktiga qarang.

## Struktura

```
app/
  api/       # tashqi chegara: health (+ keyin plans/tokens/callback)
  engine/    # BIZNES LOGIKA — SellerHub'dan verbatim (2-bosqichda)
  loops/     # fon threadlar — app.py'dan lift (3-bosqichda)
  core/      # Uzum client (2-bosqichda)
  models.py  # 3 jadval (verbatim sxema)
api_server.py  # gunicorn API entry
worker.py      # fon loop threadlar (BACKGROUND_WORKER_MODE=1)
migrations/    # Alembic baseline
```

## Konteynerlar

| Container | Vazifa |
|---|---|
| `autoslot-api` | Flask/gunicorn — plan qabul qiladi, health |
| `autoslot-worker` | booking/monitor loop threadlari (singleton) |
| `autoslot-db` | PostgreSQL — o'z bazasi |

## Ishga tushirish (lokal)

```bash
cp .env.example .env          # AUTOSLOT_API_KEY ni o'zgartiring
docker compose build
docker compose run --rm autoslot-api alembic upgrade head   # baza sxemasi
docker compose up -d
curl http://127.0.0.1:8000/healthz     # {"status":"ok"}
curl http://127.0.0.1:8000/readyz      # {"status":"ready","db":"ok"}
```

## VPS'ga ko'chirish

```bash
docker compose -f docker-compose.yml -f docker-compose.vps.yml up -d
```
SellerHub tomonida faqat bitta ENV o'zgaradi:
`AUTOSLOT_URL=http://autoslot-api:8000` → `https://autoslot.domain.com`.

## ⚠️ TOKEN — MUHIM ESLATMA

- **HOZIR (ajratish bosqichi):** vaqtincha SellerHub bilan **bitta token**
  ishlatiladi (SellerHub `/v1/tokens` orqali push qiladi).
- **KELAJAKDA (VPS'ga ajratganda):** Auto-slot **O'ZINING ALOHIDA Uzum
  seller akkauntidan** token oladi. SellerHub bilan **HECH QACHON bitta
  tokenda ishlamaydi.**
- **Ajratishdan oldin qilinadigan ish:** (1) yangi Uzum seller akkaunt ochib/
  ulash, (2) Auto-slot tokenni o'sha akkauntdan olishini sozlash. Token
  yangilash arxitekturasi SellerHub'nikiga o'xshaydi.

## Bosqichlar

1. ✅ **Skelet** — Dockerfile, compose, Alembic baseline, health API.
2. ⬜ **Engine ko'chirish** — `postavki/autoslot/*` + client → `engine/`, `core/`.
3. ⬜ **Loops lift** — `app.py`'dagi 4 loop → `loops/`, `worker.py` spawn qiladi.
4. ⬜ **API qatlam** — `/v1/plans`, `/v1/tokens`, callback, admin proxy.
5. ⬜ **SellerHub client** — `store.enqueue` → HTTP; callback qabul qilish.
6. ⬜ **Lokal E2E** — ikki compose yonma-yon, dry booking.
7. ⬜ **VPS** — vps compose + reverse-proxy + TLS + alohida token.
