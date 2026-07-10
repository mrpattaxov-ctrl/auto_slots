"""Auto-slot servisining o'z jadvallari.

MUHIM: bu 3 ta jadval SellerHub `models.py`dan VERBATIM ko'chirildi
(PostavkaSlotWatch, PostavkaVolumeEvent, PostavkaGrabPlan). Sxema bir belgi
o'zgarmasin — biznes logika (queue, atomic-claim, hot-path indeks) shu sxemaga
tayanadi. Faqat `shops`/`users`/`postavki_invoice_akts` KO'CHIRILMADI — ular
SellerHub'da qoladi, kerakli ma'lumot API payload'i orqali keladi.
"""
from datetime import datetime, date

from sqlalchemy import BigInteger, String, Integer, Date, DateTime, Text, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


# --- FBO slot-kuzatuvi (Faza 0 — premissa sinovi, read-only) ---
class PostavkaSlotWatch(Base):
    """Har qator = bitta o'lchov: ma'lum tovar-miqdori uchun o'sha lahzada
    Uzum FBO'da eng erta bo'sh slot qachon edi. Worker har N daqiqada yozadi.
    HECH NARSA yaratmaydi/o'zgartirmaydi (faqat time-slot o'qiydi).
    """
    __tablename__ = "postavka_slot_watch"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    measured_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    shop_uzum_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    sku_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    dim_group: Mapped[str | None] = mapped_column(String(32), nullable=True)
    pool_source: Mapped[str | None] = mapped_column(String(32), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    earliest_slot_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    slot_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    slots_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class PostavkaVolumeEvent(Base):
    """Har qator = bitta «hajm bo'shashi» hodisasi: ma'lum timeslotning bo'sh
    HAJMI (sig'imi) oshgan lahza. READ-ONLY analitika.
    """
    __tablename__ = "postavka_volume_event"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    shop_uzum_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    slot_from_ms: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    slot_to_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    freed_volume: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_volume: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class PostavkaGrabPlan(Base):
    """Har qator = bitta «avto-band» rejasi. Markaziy QUEUE — barcha
    user/do'kon avto-slot aktlari shu yerda. «vaqt + hajm» navbat logikasi va
    atomic-claim shu sxemaga tayanadi.
    """
    __tablename__ = "postavka_grab_plan"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    shop_uzum_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    invoice_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    invoice_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    draft_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    target_day: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    pool_source: Mapped[str | None] = mapped_column(String(32), nullable=True)
    stock_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    dim_group: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="waiting", index=True)
    booked_slot_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    error: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    booked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ── Avto-slot QUEUE kengaytmasi ───────────────────────────────────────
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    enabled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    max_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    min_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    current_slot_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0", index=True)

    # ── Booking-processor metrikalari (10ms non-blocking loop) ────────────
    timeout_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_grab_plan_hotpath", "status", "pool_source", "dim_group", "max_date"),
    )


class ServiceConfig(Base):
    """Umumiy key/value — API va worker ALOHIDA process/container bo'lgani uchun
    ular orasida ma'lumot almashish nuqtasi. Asosiy kalit: `uzum_admin_token`
    (SellerHub `POST /v1/tokens` orqali push qiladi → worker DB'dan o'qiydi).
    """
    __tablename__ = "service_config"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
