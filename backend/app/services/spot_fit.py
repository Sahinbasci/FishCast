"""Mera uyumu: skoru meraya özgü kılan bileşen.

Hava ve solunar verisi bütün İstanbul için aynıdır; kurallar tetiklenmediği sakin
günlerde bu yüzden 16 meranın skoru eşitlenir. Mera uyumu, kataloğun zaten bildiği
mera özelliklerini (derinlik, akıntı, zemin, pelajik geçiş, ana türler, rüzgâr
korunağı) türün habitat tercihiyle eşleştirir ve skora sınırlı bir puan ekler.

Balıkçılık bilgisi kodda değil `scoring_config.yaml` → `spotFit` altındadır; bu modül
yalnızca eşleştirir, toplar ve sınırlar. Saf fonksiyondur: aynı girdi, aynı çıktı.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Nedenlerde gösterilen etiketler (sunum metni; balıkçılık bilgisi değil)
_DEPTH_LABEL_TR = {"shallow": "Sığ su", "medium": "Orta derinlik", "deep": "Derin su"}
_CURRENT_LABEL_TR = {"low": "Zayıf akıntı", "medium": "Orta akıntı", "high": "Güçlü akıntı"}
_FEATURE_LABEL_TR = {
    "kayalık": "Kayalık zemin",
    "kumlu": "Kumlu zemin",
    "sakin": "Sakin su",
    "aydınlatmalı": "Aydınlatmalı kıyı",
    "korunaklı": "Korunaklı kıyı",
    "gece_uygun": "Gece avına uygun",
    "doğal": "Doğal kıyı",
    "rüzgara_açık": "Rüzgâra açık",
}
_MAX_REASONS = 4


@dataclass(frozen=True)
class SpotFit:
    """Bir türün bir meradaki uyum puanı ve Türkçe gerekçeleri."""

    points: int = 0
    reasons_tr: list[str] = field(default_factory=list)


NO_FIT = SpotFit()


def _angular_distance(a: float, b: float) -> float:
    """İki yön arasındaki en kısa açı (0-180°)."""
    diff = abs(a - b) % 360
    return 360 - diff if diff > 180 else diff


def _is_within(wind_dir_deg: float, directions: list[int], tolerance_deg: float) -> bool:
    return any(_angular_distance(wind_dir_deg, direction) <= tolerance_deg for direction in directions)


def wind_exposure_points(spot: Any, weather: Any, config: dict[str, Any]) -> tuple[int, str | None]:
    """Rüzgârın bu meraya etkisi: kıyıya vuruyorsa ceza, arkadan esiyorsa küçük artı.

    Etki rüzgâr hızıyla (minWindKmh → fullEffectKmh arasında doğrusal) ve meranın
    korunaksızlığıyla (1 - shelterScore) ölçeklenir.
    """
    exposure = getattr(spot, "wind_exposure", None)
    if exposure is None:
        return 0, None

    min_wind = float(config.get("minWindKmh", 10))
    full_wind = float(config.get("fullEffectKmh", 25))
    wind = float(weather.wind_speed_kmh)
    if wind < min_wind or full_wind <= min_wind:
        return 0, None
    strength = min(1.0, (wind - min_wind) / (full_wind - min_wind))
    tolerance = float(config.get("toleranceDeg", 45))

    if _is_within(weather.wind_dir_deg, exposure.onshore_dirs_deg, tolerance):
        openness = 1.0 - float(exposure.shelter_score_0to1)
        points = round(float(config.get("onshorePenalty", -4)) * strength * openness)
        return (points, "Rüzgâr kıyıya vuruyor") if points else (0, None)

    if _is_within(weather.wind_dir_deg, exposure.offshore_dirs_deg, tolerance):
        points = round(float(config.get("offshoreBonus", 2)) * strength)
        return (points, "Rüzgâr arkadan esiyor") if points else (0, None)

    return 0, None


def static_fit_parts(species_id: str, spot: Any, config: dict[str, Any]) -> list[tuple[int, str]]:
    """Havadan bağımsız uyum parçaları: ana tür sırası ve habitat eşleşmeleri."""
    parts: list[tuple[int, str]] = []

    # Katalogdaki ana türler: sıra ne kadar öndeyse o kadar puan
    primary = [s.value if hasattr(s, "value") else s for s in (getattr(spot, "primary_species", None) or [])]
    rank_points = config.get("primarySpeciesPoints", [])
    if species_id in primary:
        rank = primary.index(species_id)
        if rank < len(rank_points) and rank_points[rank]:
            parts.append((int(rank_points[rank]), "Bu meranın ana türlerinden"))

    habitat = config.get("habitat", {}).get(species_id, {})

    depth = getattr(spot, "depth", None)
    if isinstance(depth, str):
        points = int(habitat.get("depth", {}).get(depth, 0))
        if points:
            parts.append((points, _DEPTH_LABEL_TR.get(depth, depth)))

    current = getattr(spot, "current_exposure", None)
    if isinstance(current, str):
        points = int(habitat.get("current", {}).get(current, 0))
        if points:
            parts.append((points, _CURRENT_LABEL_TR.get(current, current)))

    corridor_points = int(habitat.get("pelagicCorridor", 0))
    if corridor_points and getattr(spot, "pelagic_corridor", False) is True:
        parts.append((corridor_points, "Pelajik geçiş hattı"))

    feature_prefs = habitat.get("features", {})
    for feature in getattr(spot, "features", None) or []:
        points = int(feature_prefs.get(feature, 0)) if isinstance(feature, str) else 0
        if points:
            parts.append((points, _FEATURE_LABEL_TR.get(feature, feature)))

    return parts


def compute_baselines(spots: list[Any], scoring_config: dict[str, Any] | None) -> dict[str, int]:
    """Her tür için statik uyumun tüm meralardaki ortalaması (tam sayıya yuvarlanmış).

    `scoring_config.yaml` → `spotFit.baseline` bu değerleri taşır; katalog ya da
    tercihler değişince yeniden hesaplanması gerekir (bir test eşitliği denetler).
    """
    config = (scoring_config or {}).get("spotFit") or {}
    baselines: dict[str, int] = {}
    for species_id in config.get("habitat", {}):
        totals = [sum(points for points, _ in static_fit_parts(species_id, spot, config)) for spot in spots]
        baselines[species_id] = round(sum(totals) / len(totals)) if totals else 0
    return baselines


def compute_spot_fit(
    species_id: str,
    spot: Any,
    weather: Any,
    scoring_config: dict[str, Any] | None,
) -> SpotFit:
    """Türün bu meradaki uyum puanını hesaplar.

    puan = (ana tür sırası + habitat eşleşmeleri) − türün İstanbul ortalaması + rüzgâr etkisi

    Ortalama çıkarıldığı için puan görelidir: bir türün şehir geneli ortalama skoru
    değişmez, meralar onun çevresinde ayrışır. Sonuç `maxPenalty`..`maxBonus`
    aralığına sınırlanır. Gerekçeler puanın yönüyle uyumlu parçalardan seçilir.
    """
    config = (scoring_config or {}).get("spotFit")
    if not config:
        return NO_FIT

    parts = static_fit_parts(species_id, spot, config)
    baseline = int(config.get("baseline", {}).get(species_id, 0))

    # Anlık rüzgârın meraya etkisi (türden bağımsız)
    wind_points, wind_reason = wind_exposure_points(spot, weather, config.get("windExposure", {}))
    if wind_points and wind_reason:
        parts.append((wind_points, wind_reason))

    total = sum(points for points, _ in parts) - baseline
    total = max(int(config.get("maxPenalty", -8)), min(int(config.get("maxBonus", 8)), total))
    if total == 0:
        return NO_FIT

    # Puanın yönünü açıklayan parçalar; en etkilisi önce, eşitlikte metne göre (kararlı çıktı)
    same_direction = [part for part in parts if (part[0] > 0) == (total > 0)]
    ordered = sorted(same_direction, key=lambda part: (-abs(part[0]), part[1]))
    reasons = [label for _, label in ordered[:_MAX_REASONS]]
    if not reasons:
        reasons = ["Türün aradığı özellikler bu merada az"] if total < 0 else ["Tür için ortalamanın üstünde bir mera"]
    return SpotFit(points=total, reasons_tr=reasons)
