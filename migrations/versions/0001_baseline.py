"""baseline — auto-slot 3 jadvali (SellerHub sxemasiga aynan mos)

Revision ID: 0001_baseline
Revises:
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "postavka_slot_watch",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("measured_at", sa.DateTime(), nullable=False),
        sa.Column("shop_uzum_id", sa.String(length=64), nullable=False),
        sa.Column("sku_id", sa.BigInteger(), nullable=True),
        sa.Column("dim_group", sa.String(length=32), nullable=True),
        sa.Column("pool_source", sa.String(length=32), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("earliest_slot_ms", sa.BigInteger(), nullable=True),
        sa.Column("slot_count", sa.Integer(), nullable=False),
        sa.Column("slots_json", sa.Text(), nullable=True),
    )
    op.create_index("ix_postavka_slot_watch_measured_at", "postavka_slot_watch", ["measured_at"])
    op.create_index("ix_postavka_slot_watch_shop_uzum_id", "postavka_slot_watch", ["shop_uzum_id"])

    op.create_table(
        "postavka_volume_event",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("detected_at", sa.DateTime(), nullable=False),
        sa.Column("shop_uzum_id", sa.String(length=64), nullable=False),
        sa.Column("slot_from_ms", sa.BigInteger(), nullable=False),
        sa.Column("slot_to_ms", sa.BigInteger(), nullable=True),
        sa.Column("freed_volume", sa.Integer(), nullable=False),
        sa.Column("total_volume", sa.Integer(), nullable=False),
    )
    op.create_index("ix_postavka_volume_event_detected_at", "postavka_volume_event", ["detected_at"])
    op.create_index("ix_postavka_volume_event_shop_uzum_id", "postavka_volume_event", ["shop_uzum_id"])
    op.create_index("ix_postavka_volume_event_slot_from_ms", "postavka_volume_event", ["slot_from_ms"])

    op.create_table(
        "postavka_grab_plan",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("shop_uzum_id", sa.String(length=64), nullable=False),
        sa.Column("invoice_id", sa.BigInteger(), nullable=False),
        sa.Column("invoice_number", sa.String(length=64), nullable=True),
        sa.Column("draft_size", sa.Integer(), nullable=False),
        sa.Column("target_day", sa.Date(), nullable=False),
        sa.Column("pool_source", sa.String(length=32), nullable=True),
        sa.Column("stock_id", sa.BigInteger(), nullable=True),
        sa.Column("dim_group", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("booked_slot_ms", sa.BigInteger(), nullable=True),
        sa.Column("error", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("booked_at", sa.DateTime(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("enabled_at", sa.DateTime(), nullable=True),
        sa.Column("max_date", sa.Date(), nullable=True),
        sa.Column("min_date", sa.Date(), nullable=True),
        sa.Column("lease_until", sa.DateTime(), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("current_slot_ms", sa.BigInteger(), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("timeout_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failure_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_attempt_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_postavka_grab_plan_shop_uzum_id", "postavka_grab_plan", ["shop_uzum_id"])
    op.create_index("ix_postavka_grab_plan_invoice_id", "postavka_grab_plan", ["invoice_id"])
    op.create_index("ix_postavka_grab_plan_target_day", "postavka_grab_plan", ["target_day"])
    op.create_index("ix_postavka_grab_plan_status", "postavka_grab_plan", ["status"])
    op.create_index("ix_postavka_grab_plan_user_id", "postavka_grab_plan", ["user_id"])
    op.create_index("ix_postavka_grab_plan_enabled_at", "postavka_grab_plan", ["enabled_at"])
    op.create_index("ix_postavka_grab_plan_max_date", "postavka_grab_plan", ["max_date"])
    op.create_index("ix_postavka_grab_plan_min_date", "postavka_grab_plan", ["min_date"])
    op.create_index("ix_postavka_grab_plan_priority", "postavka_grab_plan", ["priority"])
    # Hot-path: event kelganda nomzodlarni bitta range-scan bilan topish.
    op.create_index(
        "ix_grab_plan_hotpath",
        "postavka_grab_plan",
        ["status", "pool_source", "dim_group", "max_date"],
    )


def downgrade() -> None:
    op.drop_table("postavka_grab_plan")
    op.drop_table("postavka_volume_event")
    op.drop_table("postavka_slot_watch")
