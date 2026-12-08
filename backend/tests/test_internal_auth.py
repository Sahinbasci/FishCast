"""İç uç kimlik doğrulaması ve /_meta testleri.

POST /internal/calculate-scores: INTERNAL_SECRET tanımlıysa `X-Internal-Secret`
ya da `Authorization: Bearer <secret>` (Vercel Cron) zorunludur. Tanımlı değilse
geliştirmede serbest, production'da kapalıdır.
"""

import pytest


@pytest.fixture
def secured(make_client):
    """INTERNAL_SECRET tanımlı istemci."""
    return make_client(internal_secret="my-secret-key-123")


class TestInternalAuth:
    """POST/GET /api/v1/internal/calculate-scores kimlik doğrulaması."""

    def test_missing_secret_when_required_returns_403(self, secured):
        resp = secured.post("/api/v1/internal/calculate-scores")
        assert resp.status_code == 403
        assert "X-Internal-Secret" in resp.json()["detail"]

    def test_wrong_secret_returns_403(self, secured):
        resp = secured.post(
            "/api/v1/internal/calculate-scores", headers={"X-Internal-Secret": "wrong-secret"}
        )
        assert resp.status_code == 403

    def test_correct_secret_proceeds(self, secured):
        resp = secured.post(
            "/api/v1/internal/calculate-scores", headers={"X-Internal-Secret": "my-secret-key-123"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "completed"
        assert data["spotsProcessed"] == 16
        assert data["snapshotsWritten"] == 1

    def test_vercel_cron_bearer_get_proceeds(self, secured):
        """Vercel Cron: GET + `Authorization: Bearer <CRON_SECRET>`."""
        resp = secured.get(
            "/api/v1/internal/calculate-scores", headers={"Authorization": "Bearer my-secret-key-123"}
        )
        assert resp.status_code == 200

    def test_no_internal_secret_dev_proceeds(self, client):
        resp = client.post("/api/v1/internal/calculate-scores")
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"

    def test_no_internal_secret_production_is_closed(self, make_client):
        prod = make_client(environment="production", offline_mode=False, secret_key="x" * 40)
        resp = prod.post("/api/v1/internal/calculate-scores")
        assert resp.status_code == 403

    def test_snapshot_feeds_history_and_is_upserted(self, client):
        """Aynı gün iki kez çalışırsa tek kayıt kalır; arşiv ucunda görünür."""
        client.post("/api/v1/internal/calculate-scores")
        client.post("/api/v1/internal/calculate-scores")
        history = client.get("/api/v1/decision/history").json()
        assert len(history) == 1
        day = history[0]
        assert len(day["regions"]) == 3
        assert {r["regionId"] for r in day["regions"]} == {"avrupa", "anadolu", "city_belt"}
        assert day["dataQuality"] == "fallback"


class TestMetaEndpoint:
    """GET /api/v1/_meta returns runtime configuration."""

    def test_meta_returns_200(self, client):
        """_meta endpoint should return HTTP 200."""
        resp = client.get("/api/v1/_meta")
        assert resp.status_code == 200

    def test_meta_contains_active_rules_count(self, client):
        """_meta should return activeRulesCount."""
        resp = client.get("/api/v1/_meta")
        data = resp.json()
        assert "activeRulesCount" in data
        assert isinstance(data["activeRulesCount"], int)
        assert data["activeRulesCount"] > 0

    def test_meta_contains_disabled_rules_count(self, client):
        """_meta should return disabledRulesCount."""
        resp = client.get("/api/v1/_meta")
        data = resp.json()
        assert "disabledRulesCount" in data
        assert isinstance(data["disabledRulesCount"], int)
        assert data["disabledRulesCount"] >= 0

    def test_meta_active_plus_disabled_equals_total(self, client):
        """activeRulesCount + disabledRulesCount == rulesCount."""
        resp = client.get("/api/v1/_meta")
        data = resp.json()
        total = data["rulesCount"]
        active = data["activeRulesCount"]
        disabled = data["disabledRulesCount"]
        assert active + disabled == total

    def test_meta_contains_disabled_rule_ids(self, client):
        """_meta should return disabledRuleIds list."""
        resp = client.get("/api/v1/_meta")
        data = resp.json()
        assert "disabledRuleIds" in data
        assert isinstance(data["disabledRuleIds"], list)
        # Known disabled rules
        disabled_ids = data["disabledRuleIds"]
        assert "post_poyraz_migration" in disabled_ids
        assert "after_rain_bonus" in disabled_ids
        assert "strong_current_warning" in disabled_ids

    def test_meta_contains_offline_mode(self, client):
        """_meta should reflect OFFLINE_MODE setting."""
        resp = client.get("/api/v1/_meta")
        data = resp.json()
        assert "offlineMode" in data
        # We set OFFLINE_MODE=true in the fixture
        assert data["offlineMode"] is True

    def test_meta_contains_build_sha(self, client):
        """_meta should contain buildSha."""
        resp = client.get("/api/v1/_meta")
        data = resp.json()
        assert "buildSha" in data

    def test_meta_contains_data_source_availability(self, client):
        """_meta should contain dataSourceAvailability."""
        resp = client.get("/api/v1/_meta")
        data = resp.json()
        assert "dataSourceAvailability" in data
        dsa = data["dataSourceAvailability"]
        assert "openMeteo" in dsa
        assert "stormglass" in dsa
        assert "rainData" in dsa
        # Rain data not yet available
        assert dsa["rainData"] is False

    def test_meta_contains_ruleset_version(self, client):
        """_meta should contain rulesetVersion."""
        resp = client.get("/api/v1/_meta")
        data = resp.json()
        assert "rulesetVersion" in data
        assert isinstance(data["rulesetVersion"], str)
