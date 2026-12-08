"""Önümüzdeki günler görünümü, istatistik uçları, canlı deniz verisi ve gün aralıkları."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest

from app.catalog import load_catalog
from app.services import outlook as outlook_service
from app.services.outlook import build_outlook, offline_forecast
from app.services.weather import _min_max, _weather_cache, get_weather
from app.utils.clock import ISTANBUL_TZ
from tests.conftest import GUEST_HEADERS, REPORT_PAYLOAD, register_and_login

NOW = datetime(2026, 12, 8, 10, 0, tzinfo=ISTANBUL_TZ)


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


class TestOutlookEngine:
    def test_builds_requested_days_with_three_slots(self, catalog):
        forecast, marine = offline_forecast(3)
        days = build_outlook(catalog, forecast, marine, 3, NOW)
        assert [d["date"] for d in days] == ["2026-12-09", "2026-12-10", "2026-12-11"]
        for day in days:
            assert [s["slot"] for s in day["slots"]] == ["sabah", "ogle", "aksam"]
            assert day["status"] in {"go", "marginal"}
            assert day["bestSlot"] in {"sabah", "ogle", "aksam"}
            assert day["dataQuality"] == "live"

    def test_confidence_drops_with_distance(self, catalog):
        forecast, marine = offline_forecast(3)
        confidences = [d["confidence0to1"] for d in build_outlook(catalog, forecast, marine, 3, NOW)]
        assert confidences == sorted(confidences, reverse=True)
        assert confidences[0] > confidences[-1]

    def test_storm_day_is_no_go_with_reasons_and_no_lead(self, catalog):
        forecast, marine = offline_forecast(1)
        forecast["wind_speed_10m"] = [45.0] * len(forecast["wind_speed_10m"])
        (day,) = build_outlook(catalog, forecast, marine, 1, NOW)
        assert day["status"] == "nogo"
        assert day["bestSlot"] is None
        assert all(s["isNoGo"] and s["lead"] is None and s["reasonsTR"] for s in day["slots"])
        assert day["windSpeedKmhMax"] == 45

    def test_only_evening_storm_keeps_day_open(self, catalog):
        """Tek dilimde fırtına günü kapatmaz; en iyi dilim açık olanlardan seçilir."""
        forecast, marine = offline_forecast(1)
        forecast["wind_speed_10m"][24 + 19] = 50.0
        (day,) = build_outlook(catalog, forecast, marine, 1, NOW)
        evening = day["slots"][2]
        assert evening["isNoGo"] is True
        assert day["status"] != "nogo"
        assert day["bestSlot"] in {"sabah", "ogle"}

    def test_missing_marine_forecast_falls_back_to_monthly_average(self, catalog):
        forecast, _ = offline_forecast(1)
        (day,) = build_outlook(catalog, forecast, None, 1, NOW)
        assert day["dataQuality"] == "fallback"
        assert "aylık ortalama" in day["dataIssues"][0]
        assert day["slots"][0]["seaTempC"] == 11.0  # Aralık ortalaması

    def test_pressure_change_uses_three_hours_before_slot(self, catalog):
        forecast, marine = offline_forecast(1)
        weather = outlook_service._weather_at(forecast, marine, 24 + 7, 12)
        expected = forecast["surface_pressure"][31] - forecast["surface_pressure"][28]
        assert weather.pressure_change_3h_hpa == pytest.approx(expected)

    def test_zero_cloud_cover_is_not_replaced_by_default(self, catalog):
        forecast, marine = offline_forecast(1)
        forecast["cloud_cover"] = [0] * len(forecast["cloud_cover"])
        assert outlook_service._weather_at(forecast, marine, 31, 12).cloud_cover_pct == 0


class TestOutlookEndpoint:
    def test_default_three_days_and_medium_cache(self, client):
        resp = client.get("/api/v1/decision/outlook")
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["days"]) == 3
        assert body["meta"]["timezone"] == "Europe/Istanbul"
        assert resp.headers["cache-control"] == "public, max-age=600, stale-while-revalidate=1800"
        lead = body["days"][0]["slots"][0]["lead"]
        assert {"spotId", "nameTR", "speciesNameTR", "score0to100", "techniqueNameTR"} <= set(lead)

    def test_optional_meta_fields_are_absent_not_null(self, client):
        """Frontend şeması `.optional()` alanlarda null kabul etmez (bkz. /decision/today)."""
        body = client.get("/api/v1/decision/outlook").json()
        assert set(body["meta"]) == {"contractVersion", "generatedAt", "timezone"}
        # Açıkça null olan alanlar ise korunur
        assert "bestSlot" in body["days"][0] and "lead" in body["days"][0]["slots"][0]

    def test_days_bounds(self, client):
        assert len(client.get("/api/v1/decision/outlook?days=5").json()["days"]) == 5
        assert client.get("/api/v1/decision/outlook?days=0").status_code == 422
        assert client.get("/api/v1/decision/outlook?days=6").status_code == 422

    def test_result_is_cached_per_app(self, client, monkeypatch):
        calls = []
        original = outlook_service.build_outlook
        monkeypatch.setattr(outlook_service, "build_outlook", lambda *a, **k: calls.append(1) or original(*a, **k))
        client.get("/api/v1/decision/outlook")
        client.get("/api/v1/decision/outlook")
        assert len(calls) == 1

    def test_forecast_outage_returns_503(self, make_client):
        live = make_client(offline_mode=False)
        with patch("app.services.outlook.fetch_forecast", new_callable=AsyncMock, return_value=None):
            resp = live.get("/api/v1/decision/outlook")
        assert resp.status_code == 503
        assert "Tahmin verisi" in resp.json()["detail"]


def _report(client, headers, **overrides):
    resp = client.post("/api/v1/reports", json={**REPORT_PAYLOAD, **overrides}, headers=headers)
    assert resp.status_code == 201, resp.text


class TestUserStats:
    def test_requires_identity(self, client):
        assert client.get("/api/v1/reports/user/stats").status_code == 401

    def test_empty_stats(self, client, auth_headers):
        body = client.get("/api/v1/reports/user/stats", headers=auth_headers).json()
        assert body["totalReports"] == 0 and body["totalFish"] == 0
        assert body["firstReportAt"] is None and body["largestAvgSizeCm"] is None
        assert body["topSpots"] == [] and body["speciesCounts"] == {}

    def test_aggregates_own_reports_only(self, client, auth_headers):
        _report(client, auth_headers, quantity=5, avgSize="18cm")
        _report(client, auth_headers, quantity=2, avgSize="31cm", species="lufer", technique="spin", spotId="bebek")
        _report(client, auth_headers, quantity=1, avgSize="9cm")
        _report(client, GUEST_HEADERS, quantity=50)  # başkasının raporu sayılmamalı

        body = client.get("/api/v1/reports/user/stats", headers=auth_headers).json()
        assert body["totalReports"] == 3
        assert body["totalFish"] == 8
        assert body["activeDays"] == 1
        assert body["largestAvgSizeCm"] == 31
        assert body["speciesCounts"] == {"istavrit": 6, "lufer": 2}
        assert body["techniqueCounts"] == {"capari": 2, "spin": 1}
        assert [(s["spotId"], s["reports"], s["fish"]) for s in body["topSpots"]] == [("tarabya", 2, 6), ("bebek", 1, 2)]
        assert body["topSpots"][0]["spotNameTR"] == "Tarabya"
        assert body["lastReportAt"].endswith(("Z", "+00:00"))

    def test_guest_gets_own_stats(self, client):
        _report(client, GUEST_HEADERS, quantity=4)
        body = client.get("/api/v1/reports/user/stats", headers=GUEST_HEADERS).json()
        assert (body["totalReports"], body["totalFish"]) == (1, 4)


class TestCommunityStats:
    def test_empty_period_has_zero_filled_days(self, client):
        body = client.get("/api/v1/stats/community?days=7").json()
        assert body["totalReports"] == 0 and body["activeSpots"] == 0
        assert len(body["daily"]) == 7
        assert all(d["reports"] == 0 for d in body["daily"])
        assert body["daily"] == sorted(body["daily"], key=lambda d: d["date"])

    def test_aggregates_everyone_anonymously(self, client):
        alice = register_and_login(client, "alice@example.com")
        _report(client, alice, quantity=5)
        _report(client, GUEST_HEADERS, quantity=3, spotId="bebek", technique="lrf")
        _report(client, GUEST_HEADERS, quantity=2, spotId="bebek", species="cinekop")

        resp = client.get("/api/v1/stats/community")
        body = resp.json()
        assert body["periodDays"] == 7
        assert (body["totalReports"], body["totalFish"], body["activeSpots"]) == (3, 10, 2)
        assert body["topSpots"][0] == {"spotId": "bebek", "spotNameTR": "Bebek", "reports": 2, "fish": 5}
        assert body["speciesCounts"] == {"istavrit": 8, "cinekop": 2}
        assert body["daily"][-1]["reports"] == 3  # bugün
        # Kişisel veri sızmaz
        assert "alice" not in resp.text and "guest_test" not in resp.text
        assert resp.headers["cache-control"].startswith("public, max-age=60")

    def test_days_bounds(self, client):
        assert client.get("/api/v1/stats/community?days=0").status_code == 422
        assert client.get("/api/v1/stats/community?days=31").status_code == 422


METEO = {
    "windSpeedKmh": 12.0, "windDirDeg": 225, "pressureHpa": 1016.0, "pressureChange3hHpa": -0.4,
    "airTempC": 9.0, "cloudCoverPct": 30.0, "windSpeedKmhMin": 4.0, "windSpeedKmhMax": 27.6,
    "airTempCMin": 5.2, "airTempCMax": 12.7, "status": "ok",
}


class TestLiveMarineAndRanges:
    def test_min_max_ignores_missing_values(self):
        assert _min_max([3, None, 9.5, "x", 1]) == (1, 9.5)
        assert _min_max([]) == (None, None)
        assert _min_max(None) == (None, None)

    @pytest.mark.asyncio
    async def test_marine_api_gives_live_quality_without_stormglass_key(self):
        _weather_cache.clear()
        marine = {"seaTempC": 11.3, "waveHeightM": 0.12, "status": "ok"}
        with patch("app.services.weather.fetch_open_meteo", new_callable=AsyncMock, return_value=METEO), \
             patch("app.services.weather.fetch_open_meteo_marine", new_callable=AsyncMock, return_value=marine):
            weather = await get_weather(stormglass_api_key=None)
        _weather_cache.clear()
        assert weather.data_quality.value == "live"
        assert weather.data_issues == []
        assert (weather.sea_temp_c, weather.wave_height_m) == (11.3, 0.12)

    @pytest.mark.asyncio
    async def test_stormglass_preferred_when_key_works(self):
        _weather_cache.clear()
        marine = AsyncMock(return_value={"seaTempC": 99.0, "waveHeightM": 9.0})
        with patch("app.services.weather.fetch_open_meteo", new_callable=AsyncMock, return_value=METEO), \
             patch("app.services.weather.fetch_stormglass", new_callable=AsyncMock, return_value={"seaTempC": 12.5, "waveHeightM": 0.4}), \
             patch("app.services.weather.fetch_open_meteo_marine", marine):
            weather = await get_weather(stormglass_api_key="key")
        _weather_cache.clear()
        assert weather.sea_temp_c == 12.5
        marine.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_real_day_ranges_reach_day_summary(self, catalog):
        from app.services.decision import generate_decision
        from app.services.solunar import compute_solunar

        _weather_cache.clear()
        with patch("app.services.weather.fetch_open_meteo", new_callable=AsyncMock, return_value=METEO):
            weather = await get_weather()
        _weather_cache.clear()
        summary = generate_decision(
            spots=catalog.spots, weather=weather, solunar_data=compute_solunar(NOW), rules=catalog.rules, now=NOW,
            scoring_config=catalog.scoring_config, seasonality_config=catalog.seasonality_config, telemetry=False,
        )["daySummary"]
        assert (summary["windSpeedKmhMin"], summary["windSpeedKmhMax"]) == (4, 28)
        assert (summary["airTempCMin"], summary["airTempCMax"]) == (5, 13)

    def test_without_hourly_data_old_estimate_is_kept(self, client):
        """OFFLINE fixture'da saatlik veri yok: eski ±tahmin aralığı korunur (geriye dönük uyum)."""
        summary = client.get("/api/v1/decision/today").json()["daySummary"]
        assert (summary["windSpeedKmhMin"], summary["windSpeedKmhMax"]) == (7, 15)
