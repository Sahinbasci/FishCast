"""Veritabanı motoru ve oturum yönetimi (SQLModel / SQLAlchemy).

Yerelde SQLite dosyası (`backend/.runtime/fishcast.db`), production'da
Postgres (Neon) kullanılır. Şema `SQLModel.metadata.create_all` ile kurulur.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import Request
from sqlalchemy import DateTime, Engine, event
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.pool import NullPool, StaticPool
from sqlalchemy.types import TypeDecorator
from sqlmodel import Session, SQLModel, create_engine

logger = logging.getLogger(__name__)


def utcnow() -> datetime:
    """Saat dilimi bilgili (UTC) şimdiki zaman."""
    return datetime.now(tz=UTC)


class UTCDateTime(TypeDecorator[datetime]):
    """Her zaman UTC saklayan ve saat dilimi bilgili döndüren DateTime tipi.

    SQLite saat dilimi tutmaz; bu tip yazarken UTC'ye çevirir, okurken
    UTC bilgisini geri ekler. Postgres'te `timestamptz` olarak çalışır.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        value = value.astimezone(UTC)
        return value.replace(tzinfo=None) if dialect.name == "sqlite" else value

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def create_db_engine(database_url: str) -> Engine:
    """Ayardaki adrese göre uygun havuz ayarlarıyla motor oluşturur."""
    if database_url.startswith("sqlite"):
        in_memory = database_url in {"sqlite://", "sqlite:///:memory:"}
        if not in_memory:
            db_path = database_url.split("sqlite:///", 1)[-1]
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool if in_memory else None,
        )

        @event.listens_for(engine, "connect")
        def _sqlite_pragmas(dbapi_connection: Any, _record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            if not in_memory:
                cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

        return engine

    # Sunucusuz ortamda (Vercel) bağlantıyı Neon'un kendi havuzlayıcısı (PgBouncer) yönetir.
    # PgBouncer işlem (transaction) modunda sunucu taraflı hazır ifadeler güvenilir değildir;
    # psycopg'nin otomatik "prepare" özelliği kapatılır.
    return create_engine(
        database_url,
        poolclass=NullPool,
        pool_pre_ping=True,
        connect_args={"prepare_threshold": None},
    )


def init_db(engine: Engine) -> None:
    """Tabloları (yoksa) oluşturur."""
    # Tablo sınıflarının metadata'ya kaydolması için import gerekli.
    from app.models import tables  # noqa: F401

    try:
        SQLModel.metadata.create_all(engine)
    except (ProgrammingError, IntegrityError):
        # Sunucusuz ortamda aynı anda soğuk başlayan iki instance aynı tabloyu
        # oluşturmaya çalışabilir; ikinci deneme mevcut tabloları görüp geçer.
        logger.warning("Şema kurulumu yarışı algılandı, yeniden deneniyor", exc_info=True)
        SQLModel.metadata.create_all(engine)


def get_session(request: Request) -> Iterator[Session]:
    """İstek başına bir veritabanı oturumu açar ve sonunda kapatır."""
    with Session(request.app.state.engine) as session:
        yield session
