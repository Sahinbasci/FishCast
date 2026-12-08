"""initial schema — API 2.0 tabloları

users, catch_reports, favorite_spots, cache_entries, daily_snapshots.
API 2.0'da bu tablolar `create_all` ile kurulmuştu; o veritabanları bu
sürüme "damgalanır" (bkz. app.db.run_migrations), yeniden oluşturulmaz.

Revision ID: 0001
Revises:
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels = None
depends_on = None

UTC_DATETIME = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("display_name", sa.String(length=80), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", UTC_DATETIME, nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "catch_reports",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("identity_type", sa.String(length=10), nullable=False),
        sa.Column("owner_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("display_name", sa.String(length=80), nullable=True),
        sa.Column("spot_id", sa.String(length=64), nullable=False),
        sa.Column("species", sa.String(length=32), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("avg_size", sa.String(length=10), nullable=False),
        sa.Column("technique", sa.String(length=32), nullable=False),
        sa.Column("bait", sa.String(length=64), nullable=True),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("photo_url", sa.String(length=500), nullable=True),
        sa.Column("timestamp", UTC_DATETIME, nullable=False),
        sa.Column("created_at", UTC_DATETIME, nullable=False),
        sa.Column("updated_at", UTC_DATETIME, nullable=True),
        sa.Column("verified", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_catch_reports_owner_time", "catch_reports", ["identity_type", "owner_id", "timestamp"])
    op.create_index("ix_catch_reports_spot_time", "catch_reports", ["spot_id", "timestamp"])
    op.create_index("ix_catch_reports_user_id", "catch_reports", ["user_id"])

    op.create_table(
        "favorite_spots",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("spot_id", sa.String(length=64), nullable=False),
        sa.Column("created_at", UTC_DATETIME, nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "spot_id"),
    )

    op.create_table(
        "cache_entries",
        sa.Column("key", sa.String(length=100), nullable=False),
        sa.Column("value", sa.JSON(), nullable=False),
        sa.Column("updated_at", UTC_DATETIME, nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )

    op.create_table(
        "daily_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("date", sa.String(length=10), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("generated_at", UTC_DATETIME, nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("date", "kind", name="uq_daily_snapshots_date_kind"),
    )
    op.create_index("ix_daily_snapshots_date", "daily_snapshots", ["date"])


def downgrade() -> None:
    op.drop_index("ix_daily_snapshots_date", table_name="daily_snapshots")
    op.drop_table("daily_snapshots")
    op.drop_table("cache_entries")
    op.drop_table("favorite_spots")
    op.drop_index("ix_catch_reports_user_id", table_name="catch_reports")
    op.drop_index("ix_catch_reports_spot_time", table_name="catch_reports")
    op.drop_index("ix_catch_reports_owner_time", table_name="catch_reports")
    op.drop_table("catch_reports")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
