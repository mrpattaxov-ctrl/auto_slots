"""Umumiy extensions: DB engine + session factory.

SellerHub `extensions.py`dan moslashtirildi (PgBouncer txn-mode uchun
prepared-statement o'chirish ham ko'chirildi — kelajakda PgBouncer qo'shsak
tayyor tursin).
"""
from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.config import (
    DATABASE_URL,
    DB_POOL_SIZE,
    DB_MAX_OVERFLOW,
    DB_POOL_RECYCLE_SECONDS,
    DB_PREPARE_THRESHOLD,
)

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL (yoki DB_URL) shart. PostgreSQL — yagona qo'llab-quvvatlanadigan baza."
    )

try:
    PARSED_DB_URL = make_url(DATABASE_URL)
except Exception as exc:  # pragma: no cover
    raise RuntimeError(f"Yaroqsiz DATABASE_URL/DB_URL: {exc}") from exc

if not PARSED_DB_URL.drivername.startswith("postgresql"):
    raise RuntimeError("PostgreSQL shart. DATABASE_URL PostgreSQL driver'idan foydalanishi kerak.")

DB_URL_DISPLAY = PARSED_DB_URL.render_as_string(hide_password=True)

engine = create_engine(
    DATABASE_URL,
    future=True,
    pool_pre_ping=True,
    pool_size=DB_POOL_SIZE,
    max_overflow=DB_MAX_OVERFLOW,
    pool_recycle=DB_POOL_RECYCLE_SECONDS,
)


def _resolve_prepare_threshold(raw: str):
    if raw in ("", "none", "off", "disable", "disabled", "null"):
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


_PREPARE_THRESHOLD = _resolve_prepare_threshold(DB_PREPARE_THRESHOLD)


@event.listens_for(engine, "connect")
def _disable_psycopg_prepared_statements(dbapi_connection, connection_record):
    try:
        dbapi_connection.prepare_threshold = _PREPARE_THRESHOLD
    except Exception:
        pass


SessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)
