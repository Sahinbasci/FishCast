"""Veritabanı tabloları (SQLModel).

İlişkiler:
    User 1 ── N CatchReport     (kullanıcının av raporları; misafir raporlarında user_id boş)
    User 1 ── N FavoriteSpot    (kullanıcının favori meraları)

Ayrıca:
    CacheEntry     — Stormglass gibi kotası düşük kaynaklar için kalıcı önbellek
    DailySnapshot  — Günlük karar çıktısının arşivi (cron ile yazılır)
"""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, Column, Index, UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel

from app.db import UTCDateTime, utcnow


def _report_id() -> str:
    return uuid4().hex


class User(SQLModel, table=True):
    """Kayıtlı kullanıcı."""

    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True, max_length=254)
    display_name: str = Field(max_length=80)
    hashed_password: str = Field(max_length=255)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)

    reports: list["CatchReport"] = Relationship(back_populates="user")
    favorites: list["FavoriteSpot"] = Relationship(back_populates="user", cascade_delete=True)


class CatchReport(SQLModel, table=True):
    """Av raporu. Sahibi ya kayıtlı kullanıcı ya da misafir kimliğidir."""

    __tablename__ = "catch_reports"
    __table_args__ = (
        Index("ix_catch_reports_spot_time", "spot_id", "timestamp"),
        Index("ix_catch_reports_owner_time", "identity_type", "owner_id", "timestamp"),
    )

    id: str = Field(default_factory=_report_id, primary_key=True, max_length=32)
    identity_type: str = Field(max_length=10, description="'user' veya 'guest'")
    owner_id: str = Field(max_length=64, description="Kullanıcı kimliği (metin) ya da misafir kimliği")
    user_id: int | None = Field(default=None, foreign_key="users.id", ondelete="SET NULL", index=True)
    display_name: str | None = Field(default=None, max_length=80)

    spot_id: str = Field(max_length=64)
    species: str = Field(max_length=32)
    quantity: int
    avg_size: str = Field(max_length=10)
    technique: str = Field(max_length=32)
    bait: str | None = Field(default=None, max_length=64)
    notes: str | None = Field(default=None, max_length=500)
    photo_url: str | None = Field(default=None, max_length=500)

    timestamp: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)
    created_at: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)
    updated_at: datetime | None = Field(default=None, sa_type=UTCDateTime)
    verified: bool = Field(default=False)

    user: User | None = Relationship(back_populates="reports")


class FavoriteSpot(SQLModel, table=True):
    """Kullanıcının favorilediği mera (bileşik birincil anahtar)."""

    __tablename__ = "favorite_spots"

    user_id: int = Field(foreign_key="users.id", primary_key=True, ondelete="CASCADE")
    spot_id: str = Field(primary_key=True, max_length=64)
    created_at: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)

    user: User = Relationship(back_populates="favorites")


class CacheEntry(SQLModel, table=True):
    """Anahtar-değer önbelleği (JSON değer + güncellenme zamanı)."""

    __tablename__ = "cache_entries"

    key: str = Field(primary_key=True, max_length=100)
    value: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)


class DailySnapshot(SQLModel, table=True):
    """Belirli bir günün hesaplanmış karar çıktısı (arşiv)."""

    __tablename__ = "daily_snapshots"
    __table_args__ = (UniqueConstraint("date", "kind", name="uq_daily_snapshots_date_kind"),)

    id: int | None = Field(default=None, primary_key=True)
    date: str = Field(max_length=10, index=True, description="YYYY-MM-DD (İstanbul)")
    kind: str = Field(max_length=20, description="'decision'")
    payload: dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    generated_at: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)
