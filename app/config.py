"""Auto-slot config — hammasi ENV'dan. VPS'ga ko'chirishda faqat ENV o'zgaradi."""
import os


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "").strip() or default)
    except (TypeError, ValueError):
        return default


# ── Database ──────────────────────────────────────────────────────────
DATABASE_URL = (os.environ.get("DATABASE_URL") or os.environ.get("DB_URL") or "").strip()
DB_POOL_SIZE = _int("DB_POOL_SIZE", 10)
DB_MAX_OVERFLOW = _int("DB_MAX_OVERFLOW", 20)
DB_POOL_RECYCLE_SECONDS = _int("DB_POOL_RECYCLE_SECONDS", 1800)
DB_PREPARE_THRESHOLD = (os.environ.get("DB_PREPARE_THRESHOLD") or "none").strip().lower()

# ── Servis identifikatsiyasi / xavfsizlik ─────────────────────────────
# SellerHub ↔ Auto-slot orasidagi umumiy sir (servis-to-servis auth).
AUTOSLOT_API_KEY = (os.environ.get("AUTOSLOT_API_KEY") or "").strip()
# Natijani qaytarish uchun SellerHub webhook'i (bo'sh bo'lsa faqat polling).
SELLERHUB_CALLBACK_URL = (os.environ.get("SELLERHUB_CALLBACK_URL") or "").strip()

# ── Uzum HTTP (SellerHub client.py bilan bir xil header'lar) ──────────
HTTP_ACCEPT_LANGUAGE = (os.environ.get("HTTP_ACCEPT_LANGUAGE") or "ru").strip()
HTTP_USER_AGENT = (
    os.environ.get("HTTP_USER_AGENT")
    or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
).strip()
# Requests connection-pool o'lchami (http_client _get_http_session ishlatadi).
HTTP_POOL_MAXSIZE = max(4, _int("HTTP_POOL_MAXSIZE", 128))

# ── Uzum admin token (VAQTINCHALIK bitta token) ───────────────────────
# HOZIR: ajratish bosqichida SellerHub bir tokenni push qiladi yoki shu ENV'ga
# qo'yiladi. KELAJAKDA: Auto-slot o'zining alohida Uzum akkauntidan oladi.
UZUM_ADMIN_TOKEN = (os.environ.get("UZUM_ADMIN_TOKEN") or "").strip()

# ── Autoslot O'Z avto-login'i (alohida Uzum akkaunt) ──────────────────
# Bu creds berilsa autoslot tokenini O'ZI oladi (login+parol → OAuth → DB),
# har kuni UZUM_LOGIN_HOUR (Toshkent) da yangilaydi. Bo'sh bo'lsa avto-login
# o'chiq — SellerHub push / UZUM_ADMIN_TOKEN ishlatiladi.
UZUM_LOGIN = (os.environ.get("UZUM_LOGIN") or "").strip()          # telefon/identifikator
UZUM_PASSWORD = (os.environ.get("UZUM_PASSWORD") or "").strip()
# OAuth2 client basic-auth (SellerHub bilan bir xil: "b2b-front:clientSecret").
UZUM_OAUTH_BASIC = (os.environ.get("UZUM_OAUTH_BASIC") or "YjJiLWZyb250OmNsaWVudFNlY3JldA==").strip()
try:
    UZUM_LOGIN_HOUR = min(23, max(0, int(os.environ.get("UZUM_LOGIN_HOUR", "23").strip() or "23")))
except ValueError:
    UZUM_LOGIN_HOUR = 23

# ── Fon (worker) rejimi ───────────────────────────────────────────────
# API container'da "0" (loop ishga tushmaydi), worker container'da "1".
BACKGROUND_WORKER_MODE = (os.environ.get("BACKGROUND_WORKER_MODE") or "0").strip() == "1"

# Ma'lumot papkasi (file-lock, logs, vaqtinchalik fayllar).
DATA_DIR = (os.environ.get("DATA_DIR") or "/app/data").strip()
