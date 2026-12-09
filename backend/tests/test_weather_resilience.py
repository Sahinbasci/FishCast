"""Hava sağlayıcısının geçici hatalarına dayanıklılık.

Üretimde görülen durum: Open-Meteo tek bir istekte 503 döndü, 36 sn sonra düzeldi;
ama uygulama yeniden denemediği ve başarısız sonucu 10 dk önbellekte tuttuğu için
kullanıcı 10 dk boyunca "Hava verisi alınamadı" gördü. Bu testler üç savunmayı sınar:
yeniden deneme, son başarılı ölçümün kullanılması ve canlı olmayan sonucun kısa tutulması.
"""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.db import create_db_engine, init_db, utcnow
from app.models.enums import DataQuality
from app.models.tables import CacheEntry
from app.services import outlook as outlook_module
from app.services import weather as weather_module
from app.services.cache_store import WEATHER_CACHE_KEY, DbWeatherCache
from app.services.weather import _weather_cache, get_weather
from app.utils import http as http_module
from app.utils.http import get_json_with_retry

URL = "https://api.example.test/v1/forecast"
METEO = {
    "windSpeedKmh": 15.1, "windDirDeg": 271, "pressureHpa": 1014.5, "pressureChange3hHpa": 1.0,
    "airTempC": 6.5, "cloudCoverPct": 99, "windSpeedKmhMin": 3.8, "windSpeedKmhMax": 25.0,
    "airTempCMin": 3.5, "airTempCMax": 7.4, "status": "ok",
}


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch):
    """Yeniden denemeler arasında gerçekten beklenmesin; sırayı ve sayıyı test ederiz."""
    monkeypatch.setattr(http_module, "RETRY_DELAYS_SECONDS", (0.0, 0.0))


@pytest.fixture(autouse=True)
def _clean_weather_cache():
    _weather_cache.clear()
    yield
    _weather_cache.clear()


def scripted_transport(*steps):
    """Her istekte sıradaki adımı uygular: int → o durum koduyla yanıt, Exception → yükselt."""
    calls: list[httpx.Request] = []
    queue = list(steps)

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        step = queue.pop(0)
        if isinstance(step, Exception):
            raise step
        return httpx.Response(step, json={"ok": step} if step == 200 else {"error": True}, request=request)

    return httpx.MockTransport(handler), calls


def patch_client(monkeypatch, transport):
    real_client = httpx.AsyncClient

    def factory(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(http_module.httpx, "AsyncClient", factory)


@pytest.mark.asyncio
class TestRetry:
    async def test_transient_503_is_retried(self, monkeypatch):
        transport, calls = scripted_transport(503, 200)
        patch_client(monkeypatch, transport)
        assert await get_json_with_retry(URL, {"a": 1}) == {"ok": 200}
        assert len(calls) == 2
        assert calls[0].url.params["a"] == "1"

    async def test_rate_limit_and_connection_errors_are_retried(self, monkeypatch):
        transport, calls = scripted_transport(429, httpx.ConnectError("bağlantı koptu"), 200)
        patch_client(monkeypatch, transport)
        assert await get_json_with_retry(URL, {}) == {"ok": 200}
        assert len(calls) == 3

    async def test_timeout_is_retried(self, monkeypatch):
        transport, calls = scripted_transport(httpx.ReadTimeout("yavaş"), 200)
        patch_client(monkeypatch, transport)
        assert await get_json_with_retry(URL, {}) == {"ok": 200}
        assert len(calls) == 2

    async def test_gives_up_after_three_attempts(self, monkeypatch):
        transport, calls = scripted_transport(503, 502, 503)
        patch_client(monkeypatch, transport)
        with pytest.raises(httpx.HTTPStatusError):
            await get_json_with_retry(URL, {})
        assert len(calls) == 3

    async def test_last_connection_error_is_raised(self, monkeypatch):
        transport, calls = scripted_transport(*(httpx.ConnectError("yok") for _ in range(3)))
        patch_client(monkeypatch, transport)
        with pytest.raises(httpx.ConnectError):
            await get_json_with_retry(URL, {})
        assert len(calls) == 3

    async def test_client_errors_are_not_retried(self, monkeypatch):
        """400 ya da 404 isteğin kendisinin hatalı olduğunu söyler; tekrar etmek düzeltmez."""
        transport, calls = scripted_transport(400)
        patch_client(monkeypatch, transport)
        with pytest.raises(httpx.HTTPStatusError):
            await get_json_with_retry(URL, {})
        assert len(calls) == 1

    async def test_waits_between_attempts(self, monkeypatch):
        monkeypatch.setattr(http_module, "RETRY_DELAYS_SECONDS", (0.4, 1.2))
        sleeps: list[float] = []

        async def fake_sleep(seconds: float) -> None:
            sleeps.append(seconds)

        monkeypatch.setattr(http_module.asyncio, "sleep", fake_sleep)
        transport, _ = scripted_transport(503, 503, 200)
        patch_client(monkeypatch, transport)
        await get_json_with_retry(URL, {})
        assert sleeps == [0.4, 1.2]

    async def test_open_meteo_fetch_survives_a_single_503(self, monkeypatch):
        """Üretimdeki olayın aynısı: ilk istek 503, ikincisi gerçek veri."""
        body = {
            "current": {"temperature_2m": 6.5, "wind_speed_10m": 15.1, "wind_direction_10m": 271,
                        "surface_pressure": 1014.5, "cloud_cover": 99},
            "hourly": {"surface_pressure": [1014.0] * 24, "temperature_2m": [5.0] * 24, "wind_speed_10m": [12.0] * 24},
        }
        responses = [httpx.Response(503), httpx.Response(200, json=body)]
        transport = httpx.MockTransport(lambda request: responses.pop(0))
        patch_client(monkeypatch, transport)
        meteo = await weather_module.fetch_open_meteo()
        assert meteo is not None and meteo["windSpeedKmh"] == 15.1

    async def test_open_meteo_response_without_current_data_is_a_failure(self, monkeypatch):
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"current": {}}))
        patch_client(monkeypatch, transport)
        assert await weather_module.fetch_open_meteo() is None


class TestDbWeatherCache:
    @pytest.fixture
    def engine(self):
        engine = create_db_engine("sqlite://")
        init_db(engine)
        return engine

    def test_roundtrip_keeps_only_weather_fields(self, engine):
        cache = DbWeatherCache(engine)
        assert cache.get() is None
        cache.set({**METEO, "unexpected": "x"})
        got = cache.get()
        assert got is not None
        assert got["windSpeedKmh"] == 15.1 and got["airTempCMax"] == 7.4
        assert got["status"] == "cached" and got["ageMinutes"] == 0
        assert "unexpected" not in got

    def test_reports_age_and_expires(self, engine):
        cache = DbWeatherCache(engine, ttl=timedelta(hours=3))
        cache.set(METEO)
        from sqlmodel import Session

        with Session(engine) as session:
            entry = session.get(CacheEntry, WEATHER_CACHE_KEY)
            entry.updated_at = utcnow() - timedelta(minutes=47)
            session.add(entry)
            session.commit()
        assert cache.get()["ageMinutes"] == 47

        with Session(engine) as session:
            entry = session.get(CacheEntry, WEATHER_CACHE_KEY)
            entry.updated_at = utcnow() - timedelta(hours=3, minutes=1)
            session.add(entry)
            session.commit()
        assert cache.get() is None

    def test_overwrites_previous_reading(self, engine):
        cache = DbWeatherCache(engine)
        cache.set(METEO)
        cache.set({**METEO, "windSpeedKmh": 30.0})
        assert cache.get()["windSpeedKmh"] == 30.0


class FakeWeatherCache:
    def __init__(self, stored=None, broken: bool = False):
        self.stored = stored
        self.broken = broken
        self.writes: list[dict] = []

    def get(self):
        if self.broken:
            raise RuntimeError("veritabanı yok")
        return self.stored

    def set(self, meteo):
        if self.broken:
            raise RuntimeError("veritabanı yok")
        self.writes.append(meteo)


SEA = {"seaTempC": 11.0, "waveHeightM": 0.4, "status": "ok"}


@pytest.mark.asyncio
class TestGetWeatherFallbackChain:
    async def test_live_reading_is_stored_for_later(self):
        cache = FakeWeatherCache()
        with patch.object(weather_module, "fetch_open_meteo", AsyncMock(return_value=METEO)), \
             patch.object(weather_module, "fetch_open_meteo_marine", AsyncMock(return_value=SEA)):
            weather = await get_weather(weather_cache=cache)
        assert weather.data_quality == DataQuality.live
        assert cache.writes == [METEO]

    async def test_provider_down_uses_recent_reading_instead_of_defaults(self):
        cache = FakeWeatherCache(stored={**METEO, "status": "cached", "ageMinutes": 12})
        with patch.object(weather_module, "fetch_open_meteo", AsyncMock(return_value=None)), \
             patch.object(weather_module, "fetch_open_meteo_marine", AsyncMock(return_value=SEA)):
            weather = await get_weather(weather_cache=cache)
        assert weather.data_quality == DataQuality.cached
        assert weather.wind_speed_kmh == 15.1 and weather.air_temp_c == 6.5
        assert weather.wind_speed_kmh_max == 25.0
        assert weather.data_issues == [
            "Hava verisi: 12 dk önceki ölçüm kullanılıyor — sağlayıcı geçici olarak yanıt vermiyor"
        ]
        assert cache.writes == []

    async def test_no_recent_reading_falls_back_to_defaults(self):
        with patch.object(weather_module, "fetch_open_meteo", AsyncMock(return_value=None)), \
             patch.object(weather_module, "fetch_open_meteo_marine", AsyncMock(return_value=SEA)):
            weather = await get_weather(weather_cache=FakeWeatherCache(stored=None))
        assert weather.data_quality == DataQuality.fallback
        assert "Hava verisi alınamadı — varsayılan değerler kullanılıyor" in weather.data_issues

    async def test_broken_cache_never_breaks_the_response(self):
        with patch.object(weather_module, "fetch_open_meteo", AsyncMock(return_value=None)), \
             patch.object(weather_module, "fetch_open_meteo_marine", AsyncMock(return_value=SEA)):
            weather = await get_weather(weather_cache=FakeWeatherCache(broken=True))
        assert weather.data_quality == DataQuality.fallback

        _weather_cache.clear()
        with patch.object(weather_module, "fetch_open_meteo", AsyncMock(return_value=METEO)), \
             patch.object(weather_module, "fetch_open_meteo_marine", AsyncMock(return_value=SEA)):
            weather = await get_weather(weather_cache=FakeWeatherCache(broken=True))
        assert weather.data_quality == DataQuality.live


@pytest.mark.asyncio
class TestInMemoryCacheTtl:
    async def test_degraded_result_is_kept_briefly_so_recovery_is_quick(self, monkeypatch):
        """Asıl hata: başarısız sonuç 10 dk tutuluyordu. Artık 60 sn sonra yeniden denenir."""
        clock = [1000.0]
        monkeypatch.setattr(weather_module.time, "monotonic", lambda: clock[0])
        meteo = AsyncMock(side_effect=[None, METEO])
        with patch.object(weather_module, "fetch_open_meteo", meteo), \
             patch.object(weather_module, "fetch_open_meteo_marine", AsyncMock(return_value=SEA)):
            first = await get_weather()
            assert first.data_quality == DataQuality.fallback

            clock[0] += 30  # hâlâ kısa önbellek süresinde
            assert (await get_weather()).data_quality == DataQuality.fallback
            assert meteo.await_count == 1

            clock[0] += 31  # 60 sn doldu → sağlayıcı yeniden denenir
            recovered = await get_weather()
        assert recovered.data_quality == DataQuality.live
        assert meteo.await_count == 2

    async def test_live_result_is_kept_for_ten_minutes(self, monkeypatch):
        clock = [1000.0]
        monkeypatch.setattr(weather_module.time, "monotonic", lambda: clock[0])
        meteo = AsyncMock(return_value=METEO)
        with patch.object(weather_module, "fetch_open_meteo", meteo), \
             patch.object(weather_module, "fetch_open_meteo_marine", AsyncMock(return_value=SEA)):
            await get_weather()
            clock[0] += 599
            await get_weather()
            assert meteo.await_count == 1
            clock[0] += 2
            await get_weather()
        assert meteo.await_count == 2


@pytest.mark.asyncio
class TestOutlookUsesRetry:
    async def test_hourly_forecast_survives_a_single_503(self, monkeypatch):
        body = {"hourly": {"wind_speed_10m": [10.0] * 48}}
        responses = [httpx.Response(503), httpx.Response(200, json=body)]
        patch_client(monkeypatch, httpx.MockTransport(lambda request: responses.pop(0)))
        assert await outlook_module.fetch_forecast(1) == body["hourly"]

    async def test_outlook_without_marine_data_is_cached_briefly(self, monkeypatch):
        from app.catalog import load_catalog

        catalog = load_catalog()
        weather, marine = outlook_module.offline_forecast(2)
        clock = [5000.0]
        monkeypatch.setattr(outlook_module.time, "monotonic", lambda: clock[0])
        service = outlook_module.OutlookService()
        forecast = AsyncMock(return_value=weather)
        marine_fetch = AsyncMock(side_effect=[None, marine])
        with patch.object(outlook_module, "fetch_forecast", forecast), \
             patch.object(outlook_module, "fetch_marine_forecast", marine_fetch):
            await service.get(catalog, 2, offline_mode=False)
            clock[0] += outlook_module.DEGRADED_CACHE_TTL_SECONDS - 1
            await service.get(catalog, 2, offline_mode=False)
            assert forecast.await_count == 1
            clock[0] += 2
            await service.get(catalog, 2, offline_mode=False)
            assert forecast.await_count == 2
            # Deniz verisi geldi: artık uzun süre önbellekte kalır
            clock[0] += outlook_module.DEGRADED_CACHE_TTL_SECONDS + 1
            await service.get(catalog, 2, offline_mode=False)
        assert forecast.await_count == 2
