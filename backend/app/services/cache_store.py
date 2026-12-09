"""Veritabanı tabanlı kalıcı önbellek.

Son başarılı su ve hava ölçümleri 3 saat boyunca buradan kullanılır; sağlayıcı
geçici olarak yanıt vermediğinde kullanıcı varsayılan değerler yerine yakın
zamandaki gerçek ölçümü görür. Bellek içi önbellekten farkı: sunucu yeniden
başlasa da (ya da sunucusuz ortamda yeni instance açılsa da) veri korunur ve
bütün instance'lar aynı kaydı paylaşır.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy import Engine
from sqlmodel import Session

from app.db import utcnow
from app.models.tables import CacheEntry

STORMGLASS_CACHE_KEY = "stormglass_latest"
WEATHER_CACHE_KEY = "open_meteo_latest"
# Son ölçümden saklanan alanlar (Open-Meteo normalize çıktısı)
_WEATHER_FIELDS = (
    "windSpeedKmh", "windDirDeg", "pressureHpa", "pressureChange3hHpa", "airTempC", "cloudCoverPct",
    "windSpeedKmhMin", "windSpeedKmhMax", "airTempCMin", "airTempCMax",
)


class DbSeaCache:
    """`weather.SeaCache` protokolünün veritabanı uygulaması."""

    def __init__(self, engine: Engine, ttl: timedelta = timedelta(hours=3)) -> None:
        self.engine = engine
        self.ttl = ttl

    def get(self) -> dict[str, Any] | None:
        """TTL içindeyse son ölçümü döner."""
        with Session(self.engine) as session:
            entry = session.get(CacheEntry, STORMGLASS_CACHE_KEY)
            if entry is None or utcnow() - entry.updated_at >= self.ttl:
                return None
            return {**entry.value, "status": "cached"}

    def set(self, sea_temp_c: float, wave_height_m: float | None) -> None:
        """Son ölçümü yazar (varsa günceller)."""
        with Session(self.engine) as session:
            entry = session.get(CacheEntry, STORMGLASS_CACHE_KEY) or CacheEntry(
                key=STORMGLASS_CACHE_KEY, value={}
            )
            entry.value = {"seaTempC": sea_temp_c, "waveHeightM": wave_height_m}
            entry.updated_at = utcnow()
            session.add(entry)
            session.commit()


class DbWeatherCache:
    """`weather.WeatherCache` protokolünün veritabanı uygulaması (son başarılı hava ölçümü)."""

    def __init__(self, engine: Engine, ttl: timedelta = timedelta(hours=3)) -> None:
        self.engine = engine
        self.ttl = ttl

    def get(self) -> dict[str, Any] | None:
        """TTL içindeyse son ölçümü, kaç dakika önce alındığıyla (`ageMinutes`) döner."""
        with Session(self.engine) as session:
            entry = session.get(CacheEntry, WEATHER_CACHE_KEY)
            if entry is None:
                return None
            age = utcnow() - entry.updated_at
            if age >= self.ttl:
                return None
            return {**entry.value, "status": "cached", "ageMinutes": int(age.total_seconds() // 60)}

    def set(self, meteo: dict[str, Any]) -> None:
        """Son ölçümü yazar (varsa günceller)."""
        value = {field: meteo.get(field) for field in _WEATHER_FIELDS}
        with Session(self.engine) as session:
            entry = session.get(CacheEntry, WEATHER_CACHE_KEY) or CacheEntry(key=WEATHER_CACHE_KEY, value={})
            entry.value = value
            entry.updated_at = utcnow()
            session.add(entry)
            session.commit()
