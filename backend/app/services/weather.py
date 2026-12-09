"""FishCast weather service.

Open-Meteo (hava + deniz) ve isteğe bağlı Stormglass verilerini toplar, normalize eder.
Su verisi sırası: Stormglass (anahtar varsa) → Open-Meteo Marine (anahtarsız)
→ kalıcı önbellek (veritabanı) → MONTHLY_SEA_TEMP.
Hava verisi sırası: Open-Meteo → kalıcı önbellekteki son başarılı ölçüm (3 saat)
→ varsayılan değerler. Open-Meteo istekleri geçici hatalarda yeniden denenir.
dataQuality derivation: live/cached/fallback.

Units Table (INSTRUCTIONS.md):
    windSpeedKmh (km/h), windDirDeg (0-359°), pressureHpa (hPa),
    airTempC (°C), seaTempC (°C), waveHeightM (m), cloudCoverPct (0-100%).
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections import OrderedDict
from datetime import UTC, datetime
from typing import Any, Protocol
from zoneinfo import ZoneInfo

import anyio
import httpx

from app.models.enums import DataQuality, PressureTrend
from app.utils.clock import istanbul_now
from app.utils.http import get_json_with_retry
from app.utils.wind import degrees_to_cardinal_8

logger = logging.getLogger(__name__)

# --- Constants ---

ISTANBUL_LAT = 41.01
ISTANBUL_LNG = 28.98

# In-memory LRU cache for weather responses (avoids hammering external APIs)
# OrderedDict for O(1) eviction, asyncio.Lock for concurrency safety
_weather_cache: OrderedDict[str, tuple[float, WeatherData]] = OrderedDict()  # key → (bitiş zamanı, veri)
_CACHE_TTL_SECONDS = 600  # canlı veri: 10 dakika
# Canlı olmayan sonuç (önbellekten ya da varsayılan) kısa tutulur: sağlayıcı
# döner dönmez gerçek veriye geçilsin, tek bir başarısız istek 10 dk taşınmasın.
_DEGRADED_CACHE_TTL_SECONDS = 60
_MAX_CACHE_SIZE = 50  # Max entries; evict LRU when exceeded
_cache_lock = asyncio.Lock()


async def _cache_get(key: str) -> WeatherData | None:
    """Thread-safe LRU cache read with TTL check.

    On hit: moves entry to end (most-recently-used).
    On miss or expired: returns None.
    """
    now_ts = time.monotonic()
    async with _cache_lock:
        if key not in _weather_cache:
            return None
        expires_at, cached_data = _weather_cache[key]
        if now_ts >= expires_at:
            # Expired — remove
            del _weather_cache[key]
            return None
        # Hit — move to end (most recently used)
        _weather_cache.move_to_end(key)
        return cached_data


async def _cache_put(key: str, data: WeatherData, ttl_seconds: float = _CACHE_TTL_SECONDS) -> None:
    """Thread-safe LRU cache write with bounded size.

    If cache exceeds MAX_CACHE_SIZE, evicts least-recently-used (first) entry.
    """
    expires_at = time.monotonic() + ttl_seconds
    async with _cache_lock:
        # If key already exists, update and move to end
        if key in _weather_cache:
            _weather_cache[key] = (expires_at, data)
            _weather_cache.move_to_end(key)
        else:
            _weather_cache[key] = (expires_at, data)
        # Evict LRU entries (first in OrderedDict) if over limit
        while len(_weather_cache) > _MAX_CACHE_SIZE:
            _weather_cache.popitem(last=False)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
STORMGLASS_URL = "https://api.stormglass.io/v2/weather/point"

# SCORING_ENGINE.md § Su Sıcaklığı — aylık ortalama fallback
MONTHLY_SEA_TEMP: dict[int, float] = {
    1: 9.0, 2: 8.0, 3: 9.0, 4: 11.0, 5: 15.0, 6: 20.0,
    7: 24.0, 8: 25.0, 9: 23.0, 10: 19.0, 11: 15.0, 12: 11.0,
}

# INSTRUCTIONS.md § Wind Direction Derivation
_CARDINAL_DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
CARDINAL_TO_TR: dict[str, str] = {
    "N": "yıldız", "NE": "poyraz", "E": "gün_doğusu", "SE": "kıble",
    "S": "keşişleme", "SW": "lodos", "W": "gün_batısı", "NW": "karayel",
}


# --- Wind Direction ---

def deg_to_cardinal(deg: float) -> str:
    """Derece cinsinden rüzgar yönünü 8-yön kardinale çevirir.

    Delegates to canonical utils.wind.degrees_to_cardinal_8.

    Args:
        deg: Rüzgar yönü (0-359 derece).

    Returns:
        Kardinal yön string'i (N, NE, E, SE, S, SW, W, NW).
    """
    return degrees_to_cardinal_8(deg)


def cardinal_to_tr(cardinal: str) -> str:
    """Kardinal yönü Türkçe rüzgar adına çevirir.

    Args:
        cardinal: Kardinal yön (N, NE, etc.).

    Returns:
        Türkçe rüzgar adı (poyraz, lodos, etc.).
    """
    return CARDINAL_TO_TR.get(cardinal, cardinal)


# --- Pressure Trend ---

def derive_pressure_trend(change_3h_hpa: float) -> PressureTrend:
    """3 saatlik basınç değişiminden trend derive eder.

    Args:
        change_3h_hpa: 3 saatlik basınç değişimi (hPa).

    Returns:
        PressureTrend enum.
    """
    if change_3h_hpa < -0.5:
        return PressureTrend.falling
    elif change_3h_hpa > 0.5:
        return PressureTrend.rising
    return PressureTrend.stable


ISTANBUL_TZ = ZoneInfo("Europe/Istanbul")


def _compute_pressure_change_3h(
    pressure_hourly: list[float | None],
    now: datetime | None = None,
) -> float:
    """Compute 3-hour pressure change from Istanbul-local-indexed hourly data.

    Open-Meteo returns hourly arrays indexed by the timezone requested
    (Europe/Istanbul). We MUST use Istanbul local hour for correct indexing.

    Args:
        pressure_hourly: Hourly pressure values indexed 0-23 by Istanbul local time.
        now: Current datetime (for testing). Defaults to now in Istanbul TZ.

    Returns:
        Pressure change over last 3 hours (hPa). 0.0 if data insufficient.
    """
    if len(pressure_hourly) < 4:
        return 0.0

    if now is None:
        now = datetime.now(tz=ISTANBUL_TZ)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=UTC).astimezone(ISTANBUL_TZ)
    else:
        now = now.astimezone(ISTANBUL_TZ)

    istanbul_hour = now.hour
    now_idx = min(istanbul_hour, len(pressure_hourly) - 1)
    past_idx = max(0, now_idx - 3)

    current, past = pressure_hourly[now_idx], pressure_hourly[past_idx]
    if current is not None and past is not None:
        return current - past
    return 0.0


# --- Weather Data Model ---

class WeatherData:
    """Normalize edilmiş hava ve su verisi.

    Tüm field'lar INSTRUCTIONS.md Units Table'a uygun birimlerle.
    """

    def __init__(
        self,
        wind_speed_kmh: float,
        wind_dir_deg: int,
        pressure_hpa: float,
        pressure_change_3h_hpa: float,
        air_temp_c: float,
        cloud_cover_pct: float,
        sea_temp_c: float | None,
        wave_height_m: float | None,
        data_quality: DataQuality,
        data_issues: list[str],
        wind_speed_kmh_min: float | None = None,
        wind_speed_kmh_max: float | None = None,
        air_temp_c_min: float | None = None,
        air_temp_c_max: float | None = None,
    ):
        # Günün gerçek tahmin aralıkları (saatlik veriden); yoksa None
        self.wind_speed_kmh_min = wind_speed_kmh_min
        self.wind_speed_kmh_max = wind_speed_kmh_max
        self.air_temp_c_min = air_temp_c_min
        self.air_temp_c_max = air_temp_c_max
        self.wind_speed_kmh = wind_speed_kmh
        self.wind_dir_deg = wind_dir_deg
        self.wind_direction_cardinal = deg_to_cardinal(wind_dir_deg)
        self.wind_direction_tr = cardinal_to_tr(self.wind_direction_cardinal)
        self.pressure_hpa = pressure_hpa
        self.pressure_change_3h_hpa = pressure_change_3h_hpa
        self.pressure_trend = derive_pressure_trend(pressure_change_3h_hpa)
        self.air_temp_c = air_temp_c
        self.cloud_cover_pct = cloud_cover_pct
        self.sea_temp_c = sea_temp_c
        self.wave_height_m = wave_height_m
        self.data_quality = data_quality
        self.data_issues = data_issues

    def to_dict(self) -> dict[str, Any]:
        """API/arşiv serileştirmesi için dict döner."""
        return {
            "windSpeedKmh": round(self.wind_speed_kmh, 1),
            "windDirDeg": self.wind_dir_deg,
            "windDirectionCardinal": self.wind_direction_cardinal,
            "windDirectionTR": self.wind_direction_tr,
            "pressureHpa": round(self.pressure_hpa, 1),
            "pressureChange3hHpa": round(self.pressure_change_3h_hpa, 1),
            "pressureTrend": self.pressure_trend.value,
            "airTempC": round(self.air_temp_c, 1),
            "seaTempC": round(self.sea_temp_c, 1) if self.sea_temp_c is not None else None,
            "waveHeightM": round(self.wave_height_m, 2) if self.wave_height_m is not None else None,
            "cloudCoverPct": round(self.cloud_cover_pct, 0),
        }


# --- Open-Meteo Fetch ---

async def fetch_open_meteo(
    lat: float = ISTANBUL_LAT,
    lng: float = ISTANBUL_LNG,
) -> dict[str, Any] | None:
    """Open-Meteo API'den hava verisi çeker.

    Args:
        lat: Enlem.
        lng: Boylam.

    Returns:
        Normalize edilmiş hava verisi dict veya None (hata durumunda).
    """
    params: dict[str, str | float] = {
        "latitude": lat,
        "longitude": lng,
        "current": "temperature_2m,wind_speed_10m,wind_direction_10m,surface_pressure,cloud_cover",
        "hourly": "surface_pressure,temperature_2m,wind_speed_10m",
        "timezone": "Europe/Istanbul",
        "forecast_days": 1,
        "wind_speed_unit": "kmh",
    }
    try:
        data = await get_json_with_retry(OPEN_METEO_URL, params)
        current = data.get("current") or {}
        hourly = data.get("hourly") or {}
        if not isinstance(current.get("wind_speed_10m"), (int, float)):
            raise ValueError("yanıtta güncel rüzgâr verisi yok")

        wind_speed_kmh = current.get("wind_speed_10m", 0)
        wind_dir_deg = int(current.get("wind_direction_10m", 0))
        pressure_hpa = current.get("surface_pressure", 1013)
        air_temp_c = current.get("temperature_2m", 15)
        cloud_cover_pct = current.get("cloud_cover", 50)

        # pressureChange3hHpa: son 3 saatlik fark
        # Open-Meteo returns hourly data indexed by Istanbul local time
        # (timezone param = "Europe/Istanbul"), so we must use Istanbul hour.
        pressure_change_3h_hpa = _compute_pressure_change_3h(
            hourly.get("surface_pressure", [])
        )

        wind_min, wind_max = _min_max(hourly.get("wind_speed_10m"))
        temp_min, temp_max = _min_max(hourly.get("temperature_2m"))

        return {
            "windSpeedKmh": wind_speed_kmh,
            "windDirDeg": wind_dir_deg,
            "pressureHpa": pressure_hpa,
            "pressureChange3hHpa": pressure_change_3h_hpa,
            "airTempC": air_temp_c,
            "cloudCoverPct": cloud_cover_pct,
            "windSpeedKmhMin": wind_min,
            "windSpeedKmhMax": wind_max,
            "airTempCMin": temp_min,
            "airTempCMax": temp_max,
            "status": "ok",
        }
    except Exception as e:  # noqa: BLE001 — dış API sınırı: hata → varsayılan değerler
        logger.error("Open-Meteo fetch hatası: %s", e)
        return None


def _min_max(values: Any) -> tuple[float | None, float | None]:
    """Saatlik bir dizinin (None'lar hariç) en küçük ve en büyük değeri."""
    numbers = [v for v in (values or []) if isinstance(v, (int, float))]
    if not numbers:
        return None, None
    return min(numbers), max(numbers)


# --- Open-Meteo Marine Fetch (anahtarsız) ---

async def fetch_open_meteo_marine(
    lat: float = ISTANBUL_LAT,
    lng: float = ISTANBUL_LNG,
) -> dict[str, Any] | None:
    """Open-Meteo Marine API'den anlık su sıcaklığı ve dalga yüksekliği çeker.

    API anahtarı gerektirmez. `cell_selection=sea` kıyıya en yakın deniz
    hücresini seçer (Boğaz için Marmara girişi).

    Returns:
        {"seaTempC", "waveHeightM", "status"} veya None (hata / veri yok).
    """
    params: dict[str, str | float] = {
        "latitude": lat,
        "longitude": lng,
        "current": "sea_surface_temperature,wave_height",
        "timezone": "Europe/Istanbul",
        "cell_selection": "sea",
    }
    try:
        current = (await get_json_with_retry(OPEN_METEO_MARINE_URL, params)).get("current") or {}

        sea_temp = current.get("sea_surface_temperature")
        if not isinstance(sea_temp, (int, float)):
            return None
        wave_height = current.get("wave_height")
        return {
            "seaTempC": float(sea_temp),
            "waveHeightM": float(wave_height) if isinstance(wave_height, (int, float)) else None,
            "status": "ok",
        }
    except Exception as e:  # noqa: BLE001 — dış API sınırı: hata → önbellek/aylık ortalama
        logger.error("Open-Meteo Marine fetch hatası: %s", e)
        return None


# --- Stormglass Fetch ---

async def fetch_stormglass(
    api_key: str | None = None,
    lat: float = ISTANBUL_LAT,
    lng: float = ISTANBUL_LNG,
) -> dict[str, Any] | None:
    """Stormglass API'den su verisi çeker.

    Args:
        api_key: Stormglass API key.
        lat: Enlem.
        lng: Boylam.

    Returns:
        Su verisi dict veya None (hata veya key yoksa).
    """
    if not api_key:
        return None

    params: dict[str, str | float] = {
        "lat": lat,
        "lng": lng,
        "params": "waterTemperature,waveHeight",
    }
    headers = {"Authorization": api_key}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(STORMGLASS_URL, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        hours = data.get("hours", [])
        if not hours:
            return None

        latest = hours[0]
        sea_temp = latest.get("waterTemperature", {}).get("sg")
        wave_height = latest.get("waveHeight", {}).get("sg")

        return {
            "seaTempC": sea_temp,
            "waveHeightM": wave_height,
            "status": "ok",
        }
    except Exception as e:  # noqa: BLE001 — dış API sınırı: hata → önbellek/aylık ortalama
        logger.error("Stormglass fetch hatası: %s", e)
        return None


# --- Stormglass Cache (kalıcı, veritabanı tabanlı) ---

class SeaCache(Protocol):
    """Su verisi önbelleği arayüzü (bkz. app.services.cache_store.DbSeaCache)."""

    def get(self) -> dict[str, Any] | None:
        """Geçerli (süresi dolmamış) kaydı döner, yoksa None."""
        ...

    def set(self, sea_temp_c: float, wave_height_m: float | None) -> None:
        """Son başarılı ölçümü saklar."""
        ...


async def get_cached_stormglass(sea_cache: SeaCache | None) -> dict[str, Any] | None:
    """Önbellekten Stormglass verisini okur (bloklamamak için thread havuzunda)."""
    if sea_cache is None:
        return None
    try:
        return await anyio.to_thread.run_sync(sea_cache.get)
    except Exception as e:  # noqa: BLE001 — önbellek hatası hava verisini düşürmemeli
        logger.error("Stormglass cache okuma hatası: %s", e)
        return None


async def set_stormglass_cache(
    sea_cache: SeaCache | None, sea_temp_c: float, wave_height_m: float | None
) -> None:
    """Stormglass verisini önbelleğe yazar."""
    if sea_cache is None:
        return
    try:
        await anyio.to_thread.run_sync(sea_cache.set, sea_temp_c, wave_height_m)
    except Exception as e:  # noqa: BLE001 — önbellek hatası hava verisini düşürmemeli
        logger.error("Stormglass cache yazma hatası: %s", e)


class WeatherCache(Protocol):
    """Son başarılı hava ölçümü önbelleği (bkz. app.services.cache_store.DbWeatherCache)."""

    def get(self) -> dict[str, Any] | None:
        """Geçerli kaydı (`ageMinutes` alanıyla) döner, yoksa None."""
        ...

    def set(self, meteo: dict[str, Any]) -> None:
        """Son başarılı Open-Meteo ölçümünü saklar."""
        ...


async def _read_last_weather(weather_cache: WeatherCache | None) -> dict[str, Any] | None:
    if weather_cache is None:
        return None
    try:
        return await anyio.to_thread.run_sync(weather_cache.get)
    except Exception as e:  # noqa: BLE001 — önbellek hatası hava verisini düşürmemeli
        logger.error("Hava önbelleği okuma hatası: %s", e)
        return None


async def _write_last_weather(weather_cache: WeatherCache | None, meteo: dict[str, Any]) -> None:
    if weather_cache is None:
        return
    try:
        await anyio.to_thread.run_sync(weather_cache.set, meteo)
    except Exception as e:  # noqa: BLE001 — önbellek hatası hava verisini düşürmemeli
        logger.error("Hava önbelleği yazma hatası: %s", e)


# --- Offline Fixture ---

def _offline_weather() -> WeatherData:
    """Returns deterministic fixture weather data for OFFLINE_MODE.

    Zero external API calls. Used by smoke tests and CI.
    """
    month = istanbul_now().month
    return WeatherData(
        wind_speed_kmh=10.0,
        wind_dir_deg=45,
        pressure_hpa=1015.0,
        pressure_change_3h_hpa=-0.5,
        air_temp_c=15.0,
        cloud_cover_pct=40.0,
        sea_temp_c=MONTHLY_SEA_TEMP[month],
        wave_height_m=0.3,
        data_quality=DataQuality.fallback,
        data_issues=["OFFLINE_MODE: fixture verisi kullaniliyor"],
    )


# --- Composite Weather Fetch ---

async def get_weather(
    stormglass_api_key: str | None = None,
    sea_cache: SeaCache | None = None,
    lat: float = ISTANBUL_LAT,
    lng: float = ISTANBUL_LNG,
    offline_mode: bool = False,
    weather_cache: WeatherCache | None = None,
) -> WeatherData:
    """Tum hava ve su verilerini toplar, normalize eder.

    Provider priority:
        1. Hava: Open-Meteo (geçici hatalarda yeniden denenir) -> kalici onbellekteki
           son basarili olcum (3 saat, dataQuality=cached) -> default values
        2. Su: Stormglass (anahtar varsa) -> Open-Meteo Marine -> kalici onbellek
           -> MONTHLY_SEA_TEMP fallback

    Args:
        stormglass_api_key: Stormglass API key (opsiyonel).
        sea_cache: Su verisi icin kalici onbellek (opsiyonel).
        weather_cache: Son basarili hava olcumu icin kalici onbellek (opsiyonel).
        lat: Enlem.
        lng: Boylam.
        offline_mode: True ise external API cagrilmaz (fixture doner).

    Returns:
        WeatherData: Normalize edilmis hava verisi. ASLA None donmez.
    """
    # OFFLINE_MODE: return fixture, zero external calls
    if offline_mode:
        logger.info("OFFLINE_MODE: fixture weather verisi kullaniliyor")
        return _offline_weather()

    # In-memory LRU cache check
    cache_key = f"{lat:.2f}_{lng:.2f}"
    cached_data = await _cache_get(cache_key)
    if cached_data is not None:
        logger.info("Weather cache hit: %s", cache_key)
        return cached_data

    data_issues: list[str] = []
    quality_flags: list[str] = []

    # --- Open-Meteo ---
    meteo = await fetch_open_meteo(lat, lng)
    if meteo is not None:
        quality_flags.append("live")
        await _write_last_weather(weather_cache, meteo)
    else:
        # Sağlayıcı yanıt vermedi: önce yakın zamandaki son başarılı ölçüm
        last = await _read_last_weather(weather_cache)
        if last is not None:
            meteo = last
            age = int(last.get("ageMinutes", 0))
            data_issues.append(
                f"Hava verisi: {age} dk önceki ölçüm kullanılıyor — sağlayıcı geçici olarak yanıt vermiyor"
            )
            quality_flags.append("cached")
        else:
            # Son çare: varsayılan değerler
            meteo = {
                "windSpeedKmh": 10.0,
                "windDirDeg": 0,
                "pressureHpa": 1013.0,
                "pressureChange3hHpa": 0.0,
                "airTempC": 15.0,
                "cloudCoverPct": 50.0,
                "status": "fallback",
            }
            data_issues.append("Hava verisi alınamadı — varsayılan değerler kullanılıyor")
            quality_flags.append("fallback")

    # --- Su verisi: Stormglass (anahtar varsa) → Open-Meteo Marine (anahtarsız) ---
    sea_data = await fetch_stormglass(stormglass_api_key, lat, lng)
    if not (sea_data and sea_data.get("seaTempC") is not None):
        sea_data = await fetch_open_meteo_marine(lat, lng)
    sea_temp_c: float | None = None
    wave_height_m: float | None = None

    if sea_data and sea_data.get("seaTempC") is not None:
        # Live data
        sea_temp_c = sea_data["seaTempC"]
        wave_height_m = sea_data.get("waveHeightM")
        quality_flags.append("live")
        # Cache for future
        await set_stormglass_cache(sea_cache, sea_temp_c, wave_height_m)
    else:
        # Kalici onbellek
        cached = await get_cached_stormglass(sea_cache)
        if cached and cached.get("seaTempC") is not None:
            sea_temp_c = cached["seaTempC"]
            wave_height_m = cached.get("waveHeightM")
            data_issues.append("Su sıcaklığı: önbellekten geliyor (deniz verisi geçici olarak erişilemez)")
            quality_flags.append("cached")
        else:
            # MONTHLY_SEA_TEMP fallback
            month = istanbul_now().month
            sea_temp_c = MONTHLY_SEA_TEMP[month]
            wave_height_m = None
            data_issues.append(
                f"Su sıcaklığı: aylık ortalama ({sea_temp_c:.1f}°C) kullanılıyor — "
                "canlı deniz verisi alınamadı"
            )
            quality_flags.append("fallback")

    # --- dataQuality derivation ---
    if "fallback" in quality_flags:
        data_quality = DataQuality.fallback
    elif "cached" in quality_flags:
        data_quality = DataQuality.cached
    else:
        data_quality = DataQuality.live

    result = WeatherData(
        wind_speed_kmh=meteo["windSpeedKmh"],
        wind_dir_deg=meteo["windDirDeg"],
        pressure_hpa=meteo["pressureHpa"],
        pressure_change_3h_hpa=meteo["pressureChange3hHpa"],
        air_temp_c=meteo["airTempC"],
        cloud_cover_pct=meteo["cloudCoverPct"],
        sea_temp_c=sea_temp_c,
        wave_height_m=wave_height_m,
        data_quality=data_quality,
        data_issues=data_issues,
        wind_speed_kmh_min=meteo.get("windSpeedKmhMin"),
        wind_speed_kmh_max=meteo.get("windSpeedKmhMax"),
        air_temp_c_min=meteo.get("airTempCMin"),
        air_temp_c_max=meteo.get("airTempCMax"),
    )

    # Store in LRU cache (bounded, thread-safe); canlı olmayan sonuç kısa süre tutulur
    ttl = _CACHE_TTL_SECONDS if data_quality == DataQuality.live else _DEGRADED_CACHE_TTL_SECONDS
    await _cache_put(cache_key, result, ttl)

    return result
