"""Skor uçları, kalıcı Stormglass önbelleği ve proxy IP çözümleme."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from starlette.requests import Request

from app.core.ratelimit import RateLimitStore, client_ip
from app.db import create_db_engine, init_db, utcnow
from app.models.tables import CacheEntry
from app.services.cache_store import STORMGLASS_CACHE_KEY, DbSeaCache
from app.services.weather import _weather_cache, get_weather


class TestScoresEndpoints:
    def test_scores_today_lists_all_spots_with_top3(self, client):
        data = client.get("/api/v1/scores/today").json()
        assert len(data) == 16
        for spot in data:
            assert 0 <= spot["overallScore"] <= 100
            assert len(spot["topSpecies"]) <= 3
            scores = [s["score0to100"] for s in spot["topSpecies"]]
            assert scores == sorted(scores, reverse=True)

    def test_spot_detail_species_sorted_and_complete(self, client):
        data = client.get("/api/v1/scores/spot/bebek").json()
        assert data["spotId"] == "bebek"
        assert data["meta"]["timezone"] == "Europe/Istanbul"
        scores = [s["score0to100"] for s in data["speciesScores"]]
        assert scores == sorted(scores, reverse=True)
        assert "trace" not in data
        assert set(data["weather"]) >= {"windSpeedKmh", "pressureTrend", "seaTempC"}

    def test_spot_detail_trace_minimal(self, client):
        data = client.get("/api/v1/scores/spot/bebek?traceLevel=minimal").json()
        assert set(data["trace"]) == {"firedRulesCount", "activeRuleIds", "dataQuality"}

    def test_spot_detail_full_trace_downgraded_without_flag(self, client):
        data = client.get("/api/v1/scores/spot/bebek?traceLevel=full").json()
        assert data["meta"]["traceLevelApplied"] == "minimal"

    def test_spot_detail_unknown_spot_404(self, client):
        assert client.get("/api/v1/scores/spot/atlantis").status_code == 404


class TestDbSeaCache:
    @pytest.fixture
    def engine(self):
        engine = create_db_engine("sqlite://")
        init_db(engine)
        return engine

    def test_roundtrip(self, engine):
        cache = DbSeaCache(engine)
        assert cache.get() is None
        cache.set(14.5, 0.6)
        assert cache.get() == {"seaTempC": 14.5, "waveHeightM": 0.6, "status": "cached"}
        cache.set(15.0, None)  # üzerine yazar
        assert cache.get()["seaTempC"] == 15.0

    def test_expired_entry_ignored(self, engine):
        from sqlmodel import Session

        cache = DbSeaCache(engine, ttl=timedelta(hours=3))
        cache.set(14.5, 0.6)
        with Session(engine) as session:
            entry = session.get(CacheEntry, STORMGLASS_CACHE_KEY)
            entry.updated_at = utcnow() - timedelta(hours=4)
            session.add(entry)
            session.commit()
        assert cache.get() is None

    @pytest.mark.asyncio
    async def test_weather_uses_db_cache_when_stormglass_fails(self, engine):
        _weather_cache.clear()
        cache = DbSeaCache(engine)
        cache.set(13.2, 0.4)
        meteo = {
            "windSpeedKmh": 8.0, "windDirDeg": 45, "pressureHpa": 1016.0,
            "pressureChange3hHpa": 0.0, "airTempC": 12.0, "cloudCoverPct": 20.0, "status": "ok",
        }
        with patch("app.services.weather.fetch_open_meteo", new_callable=AsyncMock, return_value=meteo), \
             patch("app.services.weather.fetch_stormglass", new_callable=AsyncMock, return_value=None):
            weather = await get_weather(stormglass_api_key="k", sea_cache=cache)
        _weather_cache.clear()
        assert weather.sea_temp_c == 13.2
        assert weather.data_quality.value == "cached"


class TestClientIp:
    @staticmethod
    def _request(headers: dict[str, str]) -> Request:
        raw = [(k.lower().encode(), v.encode()) for k, v in headers.items()]
        return Request({"type": "http", "headers": raw, "client": ("10.0.0.1", 1234)})

    def test_ignores_proxy_headers_by_default(self):
        req = self._request({"X-Forwarded-For": "1.2.3.4"})
        assert client_ip(req, trust_proxy_headers=False) == "10.0.0.1"

    def test_uses_real_ip_then_forwarded_for_behind_proxy(self):
        assert client_ip(self._request({"X-Real-IP": "5.6.7.8"}), True) == "5.6.7.8"
        assert client_ip(self._request({"X-Forwarded-For": "1.2.3.4, 9.9.9.9"}), True) == "1.2.3.4"

    def test_store_window_expires(self, monkeypatch):
        store = RateLimitStore()
        clock = iter([0.0, 0.5, 61.0])
        monkeypatch.setattr("app.core.ratelimit.time.monotonic", lambda: next(clock))
        assert store.hit("k", 1, 60) == 0
        assert store.hit("k", 1, 60) > 0  # pencere dolu
        assert store.hit("k", 1, 60) == 0  # 60 sn sonra yeniden açık
