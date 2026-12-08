"""Alembic ortamı.

İki şekilde çalışır:
- Uygulama açılışında: `app.db.run_migrations` hazır bir bağlantıyı
  `config.attributes["connection"]` ile verir (aynı işlem içinde çalışır).
- Komut satırından (`alembic upgrade head`): bağlantı ayarlardan kurulur.
"""

from __future__ import annotations

from alembic import context
from sqlalchemy import Connection
from sqlmodel import SQLModel

from app.models import tables  # noqa: F401 — tabloların metadata'ya kaydolması için

target_metadata = SQLModel.metadata


def _run(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,  # SQLite'ta ALTER TABLE için
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connection = context.config.attributes.get("connection")
    if connection is not None:
        _run(connection)
        return

    from app.core.config import get_settings
    from app.db import create_db_engine

    settings = get_settings()
    engine = create_db_engine(settings.database_url_unpooled or settings.database_url)
    with engine.begin() as conn:
        _run(conn)
    engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Çevrimdışı (SQL çıktısı) modu desteklenmiyor; `alembic upgrade head` kullanın.")
run_migrations_online()
