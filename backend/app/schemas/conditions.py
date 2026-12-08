"""Hava ve solunar şemaları (karar ve skor çıktılarında ortak)."""

from __future__ import annotations

from pydantic import Field

from app.models.enums import PressureTrend, WindCardinal
from app.schemas.base import ApiModel


class WeatherSnapshot(ApiModel):
    """Normalize edilmiş anlık hava/deniz verisi (INSTRUCTIONS.md § Units Table)."""

    wind_speed_kmh: float = Field(description="Rüzgar hızı (km/sa)")
    wind_dir_deg: float = Field(description="Rüzgar yönü (0–359°)")
    wind_direction_cardinal: WindCardinal
    wind_direction_tr: str = Field(description="Türkçe rüzgar adı (poyraz, lodos…)")
    pressure_hpa: float
    pressure_change_3h_hpa: float = Field(description="Son 3 saatteki basınç değişimi (hPa)")
    pressure_trend: PressureTrend
    air_temp_c: float
    sea_temp_c: float | None = None
    wave_height_m: float | None = None
    cloud_cover_pct: float


class SolunarPeriod(ApiModel):
    """Solunar zaman aralığı (İstanbul yerel saati, HH:MM)."""

    start: str = Field(examples=["06:30"])
    end: str = Field(examples=["08:30"])


class SolunarData(ApiModel):
    """Günün solunar (ay/güneş) verisi."""

    major_periods: list[SolunarPeriod]
    minor_periods: list[SolunarPeriod]
    moon_phase: str
    moon_illumination: float = Field(ge=0, le=1)
    solunar_rating: float = Field(ge=0, le=1)


class SolunarResponse(SolunarData):
    """`GET /solunar/today` yanıtı."""

    date: str = Field(description="Hesaplanan gün (YYYY-MM-DD)")
    timezone: str
