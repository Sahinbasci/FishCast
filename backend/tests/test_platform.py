"""Platform katmanı: ayarlar, middleware, hata biçimi, OpenAPI, sözleşme bütünlüğü."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.base import to_api_alias
from app.utils.clock import istanbul_now
from tests.conftest import make_settings


class TestAliasGenerator:
    @pytest.mark.parametrize(
        ("field", "alias"),
        [
            ("score_0to100", "score0to100"),
            ("confidence_0to1", "confidence0to1"),
            ("report_signals_24h", "reportSignals24h"),
            ("pressure_change_3h_hpa", "pressureChange3hHpa"),
            ("air_temp_c_min", "airTempCMin"),
            ("why_tr", "whyTR"),
            ("species_name_tr", "speciesNameTR"),
            ("is_no_go", "isNoGo"),
            ("spot_id", "spotId"),
            ("date", "date"),
        ],
    )
    def test_matches_api_contract(self, field, alias):
        assert to_api_alias(field) == alias


class TestSettings:
    def test_cors_origins_split_and_trimmed(self):
        s = make_settings(cors_allowed_origins=" https://a.com, ,https://b.com ")
        assert s.cors_allowed_origins == ["https://a.com", "https://b.com"]

    def test_cors_origins_from_env(self, monkeypatch):
        monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://x.com,https://y.com")
        assert Settings(_env_file=None).cors_allowed_origins == ["https://x.com", "https://y.com"]

    @pytest.mark.parametrize(
        "url", ["postgres://u:p@host/db", "postgresql://u:p@host/db", "postgresql+psycopg://u:p@host/db"]
    )
    def test_postgres_url_normalized_to_psycopg(self, url):
        assert make_settings(database_url=url).database_url == "postgresql+psycopg://u:p@host/db"

    def test_production_requires_strong_secret(self):
        with pytest.raises(ValidationError, match="SECRET_KEY"):
            make_settings(environment="production", offline_mode=False)
        with pytest.raises(ValidationError, match="SECRET_KEY"):
            make_settings(environment="production", offline_mode=False, secret_key="short")

    def test_production_forbids_offline_mode(self):
        with pytest.raises(ValidationError, match="OFFLINE_MODE"):
            make_settings(environment="production", offline_mode=True, secret_key="x" * 40)


class TestClock:
    def test_istanbul_now_is_timezone_aware_utc_plus_3(self):
        now = istanbul_now()
        assert now.tzinfo is not None
        assert now.utcoffset() == timedelta(hours=3)


class TestMiddleware:
    def test_request_id_generated(self, client):
        resp = client.get("/api/v1/health")
        assert len(resp.headers["x-request-id"]) == 32
        assert float(resp.headers["x-process-time-ms"]) >= 0

    def test_valid_incoming_request_id_echoed(self, client):
        resp = client.get("/api/v1/health", headers={"X-Request-ID": "trace-abc-12345"})
        assert resp.headers["x-request-id"] == "trace-abc-12345"

    def test_malicious_incoming_request_id_replaced(self, client):
        resp = client.get("/api/v1/health", headers={"X-Request-ID": "x\r\nSet-Cookie: a=b"})
        assert resp.headers["x-request-id"] != "x\r\nSet-Cookie: a=b"

    def test_security_headers_on_every_response(self, client):
        for path in ("/api/v1/health", "/api/v1/spots/nonexistent", "/docs"):
            headers = client.get(path).headers
            assert headers["x-content-type-options"] == "nosniff"
            assert headers["x-frame-options"] == "DENY"
            assert headers["referrer-policy"] == "strict-origin-when-cross-origin"

    def test_error_responses_not_cached(self, client):
        resp = client.get("/api/v1/spots/nonexistent")
        assert resp.status_code == 404
        assert resp.headers["cache-control"] == "no-store"

    def test_cors_preview_regex(self, make_client):
        client = make_client()
        resp = client.get("/api/v1/health", headers={"Origin": "https://fish-cast-git-dev-sahin.vercel.app"})
        assert resp.headers.get("access-control-allow-origin") == "https://fish-cast-git-dev-sahin.vercel.app"
        resp = client.get("/api/v1/health", headers={"Origin": "https://evil-fish-cast.vercel.app"})
        assert "access-control-allow-origin" not in resp.headers


class TestHealthAndDocs:
    def test_health_reports_database_ok(self, client):
        body = client.get("/api/v1/health").json()
        assert body["status"] == "ok"
        assert body["database"] == "ok"
        assert body["version"] == "2.2.0"

    def test_openapi_has_oauth2_and_tag_docs(self, client):
        spec = client.get("/openapi.json").json()
        schemes = spec["components"]["securitySchemes"]
        assert schemes["OAuth2PasswordBearer"]["flows"]["password"]["tokenUrl"] == "/api/v1/auth/token"
        assert {t["name"] for t in spec["tags"]} >= {"Decision", "Reports", "Auth", "Users"}

    def test_every_json_operation_documents_response_schema(self, client):
        """Her uç `/docs`'ta bir yanıt şeması göstermeli (eski sürümde çoğu boştu)."""
        spec = client.get("/openapi.json").json()
        missing = []
        for path, ops in spec["paths"].items():
            for method, op in ops.items():
                ok = op["responses"].get("200") or op["responses"].get("201")
                if ok is None:
                    continue  # 204 vb.
                content = ok.get("content", {})
                if "text/event-stream" in content:
                    continue
                schema = content.get("application/json", {}).get("schema", {})
                if not schema or schema == {}:
                    missing.append(f"{method.upper()} {path}")
        assert missing == []

    def test_docs_page_served(self, client):
        assert client.get("/docs").status_code == 200


class TestContractIntegrity:
    """response_model katmanı motorun ürettiği hiçbir alanı düşürmemeli/eklememeli."""

    @staticmethod
    def _keys(obj, prefix=""):
        keys = set()
        if isinstance(obj, dict):
            for k, v in obj.items():
                keys.add(f"{prefix}.{k}")
                keys |= TestContractIntegrity._keys(v, f"{prefix}.{k}")
        elif isinstance(obj, list):
            for v in obj:
                keys |= TestContractIntegrity._keys(v, f"{prefix}[]")
        return keys

    @pytest.mark.parametrize("trace", ["none", "minimal", "full"])
    def test_decision_response_preserves_engine_output(self, make_client, monkeypatch, trace):
        import app.routers.decision as decision_router

        captured = {}
        original = decision_router.generate_decision

        def spy(**kwargs):
            out = original(**kwargs)
            captured["raw"] = json.loads(json.dumps(out))
            return out

        monkeypatch.setattr(decision_router, "generate_decision", spy)
        api = make_client(allow_trace_full=True).get(f"/api/v1/decision/today?traceLevel={trace}").json()
        assert self._keys(api) == self._keys(captured["raw"])

    def test_trace_downgrade_is_reported_in_meta(self, client):
        meta = client.get("/api/v1/decision/today?traceLevel=full").json()["meta"]
        assert meta["traceLevelRequested"] == "full"
        assert meta["traceLevelApplied"] == "minimal"

    def test_optional_meta_fields_absent_not_null(self, client):
        """Frontend Zod `.optional()` null kabul etmez: alan hiç olmamalı."""
        meta = client.get("/api/v1/decision/today").json()["meta"]
        assert "traceLevelRequested" not in meta

    def test_invalid_trace_level_422(self, client):
        assert client.get("/api/v1/decision/today?traceLevel=verbose").status_code == 422


class TestDeploymentSettings:
    def test_cron_secret_is_accepted_as_internal_secret(self, monkeypatch):
        monkeypatch.delenv("INTERNAL_SECRET", raising=False)
        monkeypatch.setenv("CRON_SECRET", "vercel-cron-secret-123456")
        s = Settings(_env_file=None)
        assert s.internal_secret is not None
        assert s.internal_secret.get_secret_value() == "vercel-cron-secret-123456"

    def test_vercel_commit_sha_used_as_build_sha(self, monkeypatch):
        monkeypatch.delenv("GIT_SHA", raising=False)
        monkeypatch.setenv("VERCEL_GIT_COMMIT_SHA", "abc123")
        assert Settings(_env_file=None).git_sha == "abc123"

    def test_neon_unpooled_url_read_and_normalized(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL_UNPOOLED", "postgres://u:p@direct/db?sslmode=require")
        s = Settings(_env_file=None)
        assert s.database_url_unpooled == "postgresql+psycopg://u:p@direct/db?sslmode=require"

    def test_schema_created_through_unpooled_engine(self, make_client, tmp_path):
        db = tmp_path / "pooled.db"
        client = make_client(database_url=f"sqlite:///{db}", database_url_unpooled=f"sqlite:///{db}")
        assert client.get("/api/v1/health").json()["database"] == "ok"
        assert client.post("/api/v1/reports", json={
            "spotId": "bebek", "species": "istavrit", "quantity": 1, "avgSize": "12cm", "technique": "lrf",
        }, headers={"X-Guest-Id": "g1"}).status_code == 201
