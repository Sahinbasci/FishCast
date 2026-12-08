"""Alembic migration'ları: kurulum, eski şemanın damgalanması, sürüklenme (drift) ve Postgres.

Postgres testleri yalnızca `TEST_POSTGRES_URL` tanımlıysa çalışır (CI'da bir Postgres servisiyle).
Production Postgres kullandığı için bu testler SQLite'ın yakalayamayacağı farkları yakalar.
"""

from __future__ import annotations

import os

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlmodel import SQLModel

from app.db import BASELINE_REVISION, create_db_engine, run_migrations
from app.main import create_app
from app.models import tables  # noqa: F401
from tests.conftest import GUEST_HEADERS, REPORT_PAYLOAD, make_settings, register_and_login

EXPECTED_TABLES = {"users", "catch_reports", "favorite_spots", "cache_entries", "daily_snapshots"}
POSTGRES_URL = os.getenv("TEST_POSTGRES_URL")


def _version(engine) -> str:
    with engine.connect() as conn:
        return conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()


def _drift(engine) -> list:
    with engine.connect() as conn:
        context = MigrationContext.configure(conn, opts={"compare_type": True})
        return compare_metadata(context, SQLModel.metadata)


class TestMigrationsSqlite:
    def test_fresh_database_gets_all_tables_and_head_revision(self):
        engine = create_db_engine("sqlite://")
        run_migrations(engine)
        assert set(inspect(engine).get_table_names()) >= EXPECTED_TABLES
        assert _version(engine) == BASELINE_REVISION

    def test_migrations_match_models_exactly(self):
        """Modellerde yapılan bir değişiklik migration'sız kalırsa bu test kırılır."""
        engine = create_db_engine("sqlite://")
        run_migrations(engine)
        assert _drift(engine) == []

    def test_running_twice_is_a_no_op(self):
        engine = create_db_engine("sqlite://")
        run_migrations(engine)
        run_migrations(engine)
        assert _version(engine) == BASELINE_REVISION

    def test_legacy_create_all_database_is_stamped_and_keeps_data(self):
        """API 2.0 veritabanı: tablolar var, sürüm kaydı yok → damgalanır, veri korunur."""
        engine = create_db_engine("sqlite://")
        SQLModel.metadata.create_all(engine)
        with engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO users (email, display_name, hashed_password, is_active, created_at) "
                "VALUES ('eski@example.com', 'Eski', 'x', 1, '2026-12-01 10:00:00')"
            ))
        run_migrations(engine)
        assert _version(engine) == BASELINE_REVISION
        with engine.connect() as conn:
            assert conn.execute(text("SELECT count(*) FROM users")).scalar_one() == 1

    def test_file_database_survives_restart(self, tmp_path):
        url = f"sqlite:///{tmp_path / 'app.db'}"
        with TestClient(create_app(make_settings(database_url=url))) as first:
            assert first.post("/api/v1/reports", json=REPORT_PAYLOAD, headers=GUEST_HEADERS).status_code == 201
        with TestClient(create_app(make_settings(database_url=url))) as second:
            assert second.get("/api/v1/reports/user", headers=GUEST_HEADERS).json()["totalCount"] == 1


@pytest.mark.skipif(not POSTGRES_URL, reason="TEST_POSTGRES_URL tanımlı değil")
class TestPostgres:
    """Gerçek Postgres üzerinde migration'lar ve uçtan uca API akışı."""

    @pytest.fixture
    def clean_url(self):
        engine = create_db_engine(POSTGRES_URL)
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
        engine.dispose()
        return POSTGRES_URL

    def test_migrations_apply_and_match_models(self, clean_url):
        engine = create_db_engine(clean_url)
        run_migrations(engine)
        run_migrations(engine)
        assert set(inspect(engine).get_table_names()) >= EXPECTED_TABLES
        assert _drift(engine) == []
        engine.dispose()

    def test_legacy_schema_is_stamped(self, clean_url):
        engine = create_db_engine(clean_url)
        SQLModel.metadata.create_all(engine)
        run_migrations(engine)
        assert _version(engine) == BASELINE_REVISION
        engine.dispose()

    def test_full_api_flow(self, clean_url):
        settings = make_settings(database_url=clean_url, database_url_unpooled=clean_url)
        with TestClient(create_app(settings)) as client:
            assert client.get("/api/v1/health").json()["database"] == "ok"
            auth = register_and_login(client)
            for quantity, size in ((5, "18cm"), (2, "31cm")):
                payload = {**REPORT_PAYLOAD, "quantity": quantity, "avgSize": size}
                assert client.post("/api/v1/reports", json=payload, headers=auth).status_code == 201
            client.post("/api/v1/reports", json=REPORT_PAYLOAD, headers=GUEST_HEADERS)

            stats = client.get("/api/v1/reports/user/stats", headers=auth).json()
            assert (stats["totalReports"], stats["totalFish"], stats["largestAvgSizeCm"]) == (2, 7, 31)
            assert stats["activeDays"] == 1 and stats["lastReportAt"]

            community = client.get("/api/v1/stats/community").json()
            assert community["totalReports"] == 3 and community["daily"][-1]["reports"] == 3

            assert client.get("/api/v1/reports/spot/tarabya").json()["totalReports"] == 3
            assert client.put("/api/v1/users/me/favorites/bebek", headers=auth).status_code == 201
            assert client.post("/api/v1/internal/calculate-scores").status_code == 200
            assert len(client.get("/api/v1/decision/history").json()) == 1
            assert client.get("/api/v1/decision/today").status_code == 200
            assert client.delete("/api/v1/users/me", headers=auth).status_code == 204
            assert client.get("/api/v1/stats/community").json()["totalReports"] == 1
