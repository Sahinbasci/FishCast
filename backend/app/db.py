"""Veritabanı motoru ve oturum yönetimi (SQLModel / SQLAlchemy).

Yerelde SQLite dosyası (`backend/.runtime/fishcast.db`), production'da
Postgres (Neon) kullanılır. Şema Alembic migration'larıyla yönetilir
(`app/migrations`); uygulama açılışta `run_migrations` ile günceller.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import Request
from sqlalchemy import DateTime, Engine, event, inspect, text
from sqlalchemy.pool import NullPool, StaticPool
from sqlalchemy.types import TypeDecorator
from sqlmodel import Session, create_engine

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


MIGRATIONS_DIR = Path(__file__).parent / "migrations"
BASELINE_REVISION = "0001"
# Postgres'te aynı anda açılan instance'ların migration'ı sırayla çalıştırması için kilit anahtarı
_MIGRATION_LOCK_KEY = 4_815_162_342


def run_migrations(engine: Engine) -> None:
    """Şemayı Alembic ile en güncel sürüme getirir (uygulama açılışında çağrılır).

    - Boş veritabanı: tüm migration'lar sırayla uygulanır.
    - API 2.0'dan kalan veritabanı (tablolar `create_all` ile kurulmuş, sürüm kaydı yok):
      mevcut şema ilk migration'a denk olduğundan o sürüme *damgalanır*, sonra yenileri uygulanır.
    - Güncel veritabanı: hiçbir şey yapılmaz.

    Tek bir işlem (transaction) içinde çalışır. Postgres'te işlem süresince tutulan
    bir "advisory lock", sunucusuz ortamda aynı anda soğuk başlayan instance'ların
    aynı migration'ı iki kez çalıştırmasını engeller.
    """
    # Alembic eklentilerini içe aktarılırken kaydeder ve her birini INFO ile loglar;
    # açılış logları sade kalsın diye seviye içe aktarmadan ÖNCE yükseltilir.
    logging.getLogger("alembic.runtime.plugins").setLevel(logging.WARNING)

    from alembic import command
    from alembic.config import Config

    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))

    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _MIGRATION_LOCK_KEY})
        config.attributes["connection"] = connection

        existing = set(inspect(connection).get_table_names())
        if "alembic_version" not in existing and "users" in existing:
            logger.info("Sürüm kaydı olmayan mevcut şema bulundu; %s sürümüne damgalanıyor", BASELINE_REVISION)
            command.stamp(config, BASELINE_REVISION)
        command.upgrade(config, "head")


def init_db(engine: Engine) -> None:
    """Geriye dönük uyum için: `run_migrations` ile aynı."""
    run_migrations(engine)


def get_session(request: Request) -> Iterator[Session]:
    """İstek başına bir veritabanı oturumu açar ve sonunda kapatır."""
    with Session(request.app.state.engine) as session:
        yield session
