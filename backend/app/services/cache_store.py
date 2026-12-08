"""Veritabanı tabanlı kalıcı önbellek.

Stormglass'ın ücretsiz kotası günde 10 istektir; son başarılı su sıcaklığı
ölçümü 3 saat boyunca buradan kullanılır. Bellek içi önbellekten farkı:
sunucu yeniden başlasa da (ya da sunucusuz ortamda yeni instance açılsa da)
veri korunur.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy import Engine
from sqlmodel import Session

from app.db import utcnow
from app.models.tables import CacheEntry

STORMGLASS_CACHE_KEY = "stormglass_latest"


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
