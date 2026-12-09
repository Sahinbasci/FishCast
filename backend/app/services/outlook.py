"""Önümüzdeki günler görünümü (outlook).

Open-Meteo'nun saatlik hava ve deniz tahminini alır; her gün için üç dilimde
(sabah, öğle, akşam) **aynı karar motorunu** çalıştırır. Yeni bir skor mantığı
yoktur: `generate_decision` o saatin tahmin verisiyle çağrılır.

Bu bir tahmindir: gün uzaklaştıkça belirsizlik artar (`confidence0to1`).
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import UTC, datetime, timedelta
from typing import Any

from app.catalog import Catalog
from app.core.versions import CONTRACT_VERSION, TIMEZONE
from app.models.enums import DataQuality
from app.services.decision import generate_decision
from app.services.solunar import compute_solunar
from app.services.weather import (
    ISTANBUL_LAT,
    ISTANBUL_LNG,
    MONTHLY_SEA_TEMP,
    OPEN_METEO_MARINE_URL,
    OPEN_METEO_URL,
    WeatherData,
    cardinal_to_tr,
    deg_to_cardinal,
)
from app.utils.clock import ISTANBUL_TZ, istanbul_now
from app.utils.http import get_json_with_retry

logger = logging.getLogger(__name__)

MAX_DAYS = 5
CACHE_TTL_SECONDS = 30 * 60
# Deniz tahmini alınamadıysa görünüm (aylık ortalamayla) kısa tutulur; kaynak dönünce tamamlanır
DEGRADED_CACHE_TTL_SECONDS = 2 * 60

# (kimlik, Türkçe etiket, yerel saat)
SLOTS: list[tuple[str, str, int]] = [("sabah", "Sabah", 7), ("ogle", "Öğle", 13), ("aksam", "Akşam", 19)]
DAYTIME_HOURS = range(6, 22)
GO_THRESHOLD = 70
# Tahmin güveni: yarın → 0.8, sonraki her gün 0.12 düşer (sezgisel, bilimsel iddia yok)
CONFIDENCE_BY_DAY = [0.8, 0.68, 0.56, 0.44, 0.32]

_HOURLY_WEATHER = "temperature_2m,wind_speed_10m,wind_direction_10m,surface_pressure,cloud_cover"
_HOURLY_MARINE = "sea_surface_temperature,wave_height"


async def _fetch_hourly(url: str, hourly: str, days: int, extra: dict[str, str] | None = None) -> dict[str, list[Any]] | None:
    params: dict[str, str | float] = {
        "latitude": ISTANBUL_LAT,
        "longitude": ISTANBUL_LNG,
        "hourly": hourly,
        "timezone": TIMEZONE,
        "forecast_days": days + 1,
        **(extra or {}),
    }
    try:
        return (await get_json_with_retry(url, params)).get("hourly") or None
    except Exception as e:  # noqa: BLE001 — dış API sınırı: hata → görünüm üretilemez / yedek
        logger.error("Outlook tahmin verisi alınamadı (%s): %s", url, e)
        return None


async def fetch_forecast(days: int) -> dict[str, list[Any]] | None:
    """Saatlik hava tahmini (bugün 00:00'dan başlar, İstanbul saati)."""
    return await _fetch_hourly(OPEN_METEO_URL, _HOURLY_WEATHER, days, {"wind_speed_unit": "kmh"})


async def fetch_marine_forecast(days: int) -> dict[str, list[Any]] | None:
    """Saatlik deniz tahmini (su sıcaklığı, dalga)."""
    return await _fetch_hourly(OPEN_METEO_MARINE_URL, _HOURLY_MARINE, days, {"cell_selection": "sea"})


def offline_forecast(days: int) -> tuple[dict[str, list[Any]], dict[str, list[Any]]]:
    """OFFLINE_MODE için deterministik tahmin: sakin, hafif poyrazlı günler."""
    hours = (days + 1) * 24
    month = istanbul_now().month
    weather: dict[str, list[Any]] = {
        "temperature_2m": [12.0 + (h % 24) / 4 for h in range(hours)],
        "wind_speed_10m": [8.0 + (h % 24) / 3 for h in range(hours)],
        "wind_direction_10m": [45] * hours,
        "surface_pressure": [1015.0 - (h % 24) / 20 for h in range(hours)],
        "cloud_cover": [40] * hours,
    }
    marine: dict[str, list[Any]] = {
        "sea_surface_temperature": [MONTHLY_SEA_TEMP[month]] * hours,
        "wave_height": [0.3] * hours,
    }
    return weather, marine


def _at(series: dict[str, list[Any]] | None, key: str, index: int) -> float | None:
    values = (series or {}).get(key) or []
    value = values[index] if 0 <= index < len(values) else None
    return float(value) if isinstance(value, (int, float)) else None


def _weather_at(
    forecast: dict[str, list[Any]], marine: dict[str, list[Any]] | None, index: int, month: int
) -> WeatherData | None:
    """Tahmin dizilerinden belirli bir saatin `WeatherData`'sını kurar."""
    wind = _at(forecast, "wind_speed_10m", index)
    direction = _at(forecast, "wind_direction_10m", index)
    pressure = _at(forecast, "surface_pressure", index)
    air_temp = _at(forecast, "temperature_2m", index)
    if wind is None or direction is None or pressure is None or air_temp is None:
        return None

    past_pressure = _at(forecast, "surface_pressure", index - 3)
    cloud_cover = _at(forecast, "cloud_cover", index)
    sea_temp = _at(marine, "sea_surface_temperature", index)
    issues: list[str] = []
    quality = DataQuality.live
    if sea_temp is None:
        sea_temp = MONTHLY_SEA_TEMP[month]
        quality = DataQuality.fallback
        issues.append(f"Su sıcaklığı tahmini yok — aylık ortalama ({sea_temp:.1f}°C) kullanıldı")

    return WeatherData(
        wind_speed_kmh=wind,
        wind_dir_deg=int(direction) % 360,
        pressure_hpa=pressure,
        pressure_change_3h_hpa=(pressure - past_pressure) if past_pressure is not None else 0.0,
        air_temp_c=air_temp,
        cloud_cover_pct=cloud_cover if cloud_cover is not None else 50.0,
        sea_temp_c=sea_temp,
        wave_height_m=_at(marine, "wave_height", index),
        data_quality=quality,
        data_issues=issues,
    )


def _lead(decision: dict[str, Any]) -> dict[str, Any] | None:
    """Kararın en yüksek skorlu bölgesinden tek satırlık öneri."""
    best: dict[str, Any] | None = None
    for region in decision["regions"]:
        spot = region["recommendedSpot"]
        if not spot["targets"]:
            continue
        target = spot["targets"][0]
        if best is None or target["score0to100"] > best["score0to100"]:
            technique = spot["recommendedTechniques"][0] if spot["recommendedTechniques"] else None
            best = {
                "spotId": spot["spotId"],
                "nameTR": spot["nameTR"],
                "regionId": region["regionId"],
                "speciesId": target["speciesId"],
                "speciesNameTR": target["speciesNameTR"],
                "score0to100": target["score0to100"],
                "techniqueId": technique["techniqueId"] if technique else None,
                "techniqueNameTR": technique["techniqueNameTR"] if technique else None,
            }
    return best


def _day_range(forecast: dict[str, list[Any]], key: str, day_offset: int) -> tuple[float | None, float | None]:
    values = [v for h in DAYTIME_HOURS if (v := _at(forecast, key, day_offset * 24 + h)) is not None]
    return (min(values), max(values)) if values else (None, None)


def build_outlook(
    catalog: Catalog,
    forecast: dict[str, list[Any]],
    marine: dict[str, list[Any]] | None,
    days: int,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Yarından başlayarak `days` günün görünümünü üretir."""
    now = now or istanbul_now()
    today = now.astimezone(ISTANBUL_TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    result: list[dict[str, Any]] = []

    for day_offset in range(1, days + 1):
        day_start = today + timedelta(days=day_offset)
        slots: list[dict[str, Any]] = []
        issues: list[str] = []
        quality = DataQuality.live

        for slot_id, label, hour in SLOTS:
            weather = _weather_at(forecast, marine, day_offset * 24 + hour, day_start.month)
            if weather is None:
                continue
            moment = day_start.replace(hour=hour)
            decision = generate_decision(
                spots=catalog.spots,
                weather=weather,
                solunar_data=compute_solunar(moment),
                rules=catalog.rules,
                now=moment,
                report_signals_map={},
                scoring_config=catalog.scoring_config,
                seasonality_config=catalog.seasonality_config,
                telemetry=False,
            )
            if weather.data_quality is not DataQuality.live:
                quality = weather.data_quality
                issues = weather.data_issues
            is_no_go = decision["noGo"]["isNoGo"]
            slots.append(
                {
                    "slot": slot_id,
                    "labelTR": label,
                    "timeLocal": f"{hour:02d}:00",
                    "isNoGo": is_no_go,
                    "reasonsTR": decision["noGo"]["reasonsTR"],
                    "lead": None if is_no_go else _lead(decision),
                    "windSpeedKmh": round(weather.wind_speed_kmh, 1),
                    "windDirectionTR": cardinal_to_tr(deg_to_cardinal(weather.wind_dir_deg)),
                    "airTempC": round(weather.air_temp_c, 1),
                    "seaTempC": round(weather.sea_temp_c, 1) if weather.sea_temp_c is not None else None,
                }
            )

        if not slots:
            continue

        open_slots = [s for s in slots if s["lead"] is not None]
        best = max(open_slots, key=lambda s: s["lead"]["score0to100"]) if open_slots else None
        if best is None:
            status = "nogo"
        elif best["lead"]["score0to100"] >= GO_THRESHOLD:
            status = "go"
        else:
            status = "marginal"

        wind_min, wind_max = _day_range(forecast, "wind_speed_10m", day_offset)
        temp_min, temp_max = _day_range(forecast, "temperature_2m", day_offset)
        result.append(
            {
                "date": day_start.date().isoformat(),
                "status": status,
                "bestSlot": best["slot"] if best else None,
                "confidence0to1": CONFIDENCE_BY_DAY[min(day_offset - 1, len(CONFIDENCE_BY_DAY) - 1)],
                "windSpeedKmhMin": round(wind_min) if wind_min is not None else None,
                "windSpeedKmhMax": round(wind_max) if wind_max is not None else None,
                "airTempCMin": round(temp_min) if temp_min is not None else None,
                "airTempCMax": round(temp_max) if temp_max is not None else None,
                "dataQuality": quality.value,
                "dataIssues": issues,
                "slots": slots,
            }
        )
    return result


class OutlookUnavailableError(Exception):
    """Tahmin verisi alınamadı."""


class OutlookService:
    """Görünümü üretir ve uygulama örneği başına 30 dk önbellekte tutar."""

    def __init__(self) -> None:
        self._cache: dict[tuple[int, str], tuple[float, dict[str, Any]]] = {}  # anahtar → (bitiş, görünüm)

    async def get(self, catalog: Catalog, days: int, *, offline_mode: bool) -> dict[str, Any]:
        now = istanbul_now()
        key = (days, now.date().isoformat())
        cached = self._cache.get(key)
        if cached and time.monotonic() < cached[0]:
            return cached[1]

        marine: dict[str, list[Any]] | None
        if offline_mode:
            forecast, marine = offline_forecast(days)
        else:
            # İki tahmin isteği eşzamanlı gider; deniz tahmini isteğe bağlıdır (yoksa aylık ortalama)
            fetched, marine = await asyncio.gather(fetch_forecast(days), fetch_marine_forecast(days))
            if fetched is None:
                raise OutlookUnavailableError
            forecast = fetched

        payload = {
            "meta": {
                "contractVersion": CONTRACT_VERSION,
                "generatedAt": datetime.now(tz=UTC).isoformat(),
                "timezone": TIMEZONE,
            },
            "days": build_outlook(catalog, forecast, marine, days, now),
        }
        # Yalnızca bugünün girdileri tutulur (gün değişince eski görünüm atılır)
        self._cache = {k: v for k, v in self._cache.items() if k[1] == key[1]}
        ttl = CACHE_TTL_SECONDS if marine else DEGRADED_CACHE_TTL_SECONDS
        self._cache[key] = (time.monotonic() + ttl, payload)
        return payload
