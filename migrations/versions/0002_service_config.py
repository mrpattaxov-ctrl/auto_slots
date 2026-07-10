"""service_config — API↔worker umumiy key/value (token uchun)

Revision ID: 0002_service_config
Revises: 0001_baseline
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_service_config"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "service_config",
        sa.Column("key", sa.String(length=64), primary_key=True),
        sa.Column("value", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("service_config")
