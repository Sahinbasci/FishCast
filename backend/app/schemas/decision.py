"""Decision Output v1 şemaları (`GET /decision/today`).

Alanlar API_CONTRACTS.md ve frontend'deki Zod şemalarıyla birebir uyumludur.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.models.enums import DataQuality, PressureTrend, RegionId, SpeciesId, SpeciesMode, TechniqueId
from app.schemas.base import ApiModel


class DecisionMeta(ApiModel):
    """Çıktı üst bilgisi."""

    contract_version: str = Field(examples=["1.5.0"])
    generated_at: str = Field(description="Üretim zamanı (UTC, ISO 8601)")
    timezone: str = Field(examples=["Europe/Istanbul"])
    trace_level_requested: str | None = Field(default=None, description="Sadece trace seviyesi düşürüldüyse")
    trace_level_applied: str | None = None


class DaySummary(ApiModel):
    """Günün genel koşul özeti."""

    wind_speed_kmh_min: float
    wind_speed_kmh_max: float
    wind_dir_deg: float
    wind_direction_tr: str
    pressure_hpa: float
    pressure_change_3h_hpa: float
    pressure_trend: PressureTrend
    air_temp_c_min: float
    air_temp_c_max: float
    sea_temp_c: float | None
    cloud_cover_pct: float | None
    wave_height_m: float | None
    data_quality: DataQuality = Field(description="live | cached | fallback")
    data_issues: list[str] = Field(description="Veri kalitesiyle ilgili Türkçe uyarılar")


class BestWindow(ApiModel):
    """Günün en verimli zaman penceresi."""

    start_local: str = Field(examples=["06:30"])
    end_local: str = Field(examples=["08:30"])
    score_0to100: int = Field(ge=0, le=100)
    confidence_0to1: float = Field(ge=0, le=1)
    reasons_tr: list[str]


class DecisionTarget(ApiModel):
    """Bir mera için hedef tür önerisi."""

    species_id: SpeciesId
    species_name_tr: str
    score_0to100: int = Field(ge=0, le=100)
    confidence_0to1: float = Field(ge=0, le=1)
    mode: SpeciesMode = Field(description="chasing (aktif) | selective (seçici) | holding (pasif)")
    best_window_index: int | None = Field(description="`bestWindows` dizisindeki ilgili pencere")


class TechniqueReco(ApiModel):
    """Önerilen teknik."""

    technique_id: TechniqueId
    technique_name_tr: str
    setup_hint_tr: str | None = None


class AvoidTechnique(ApiModel):
    """Kaçınılması gereken teknik ve nedeni."""

    technique_id: TechniqueId
    technique_name_tr: str
    reason_tr: str


class ReportSignals(ApiModel):
    """Son 24 saatin topluluk rapor özeti (kişisel veri içermez)."""

    spot_id: str | None = None
    total_reports: int = Field(ge=0)
    species_counts: dict[str, int] = Field(default_factory=dict)
    technique_counts: dict[str, int] = Field(default_factory=dict)
    natural_bait_bias: bool = False
    notes_tr: list[str] = Field(default_factory=list)


class RecommendedSpot(ApiModel):
    """Bölge için seçilen en iyi mera."""

    spot_id: str
    name_tr: str
    spot_wind_band_kmh_min: float
    spot_wind_band_kmh_max: float
    why_tr: list[str] = Field(description="Neden bu mera? (en fazla 3 madde)")
    targets: list[DecisionTarget]
    recommended_techniques: list[TechniqueReco]
    avoid_techniques: list[AvoidTechnique]
    report_signals_24h: ReportSignals | None


class RegionDecision(ApiModel):
    """Bir bölgenin (Avrupa / Anadolu / Tarihi Yarımada) kararı."""

    region_id: RegionId
    recommended_spot: RecommendedSpot


class ShelteredException(ApiModel):
    """NO-GO gününde bile dikkatle avlanılabilecek korunaklı mera."""

    spot_id: str
    spot_name_tr: str | None = None
    allowed_techniques: list[str]
    warning_level: str
    message_tr: str


class NoGo(ApiModel):
    """Denize çıkılmaması gereken gün bilgisi (tek otorite: `nogo_extreme_wind` kuralı)."""

    is_no_go: bool
    reasons_tr: list[str]
    sheltered_exceptions: list[ShelteredException] | None = None


class HealthNormalized(ApiModel):
    """Normalize edilmiş ham girdiler (hata ayıklama için)."""

    wind_speed_kmh_raw: float
    wind_cardinal_derived: str
    pressure_trend_derived: str


class HealthBlock(ApiModel):
    """Karar çıktısının veri sağlığı."""

    status: Literal["good", "degraded", "bad"]
    reasons_code: list[str] | None = None
    reasons_tr: list[str] | None = None
    reasons: list[str] | None = Field(default=None, description="`reasonsTR` için geriye dönük uyumlu takma ad")
    normalized: HealthNormalized


class DecisionResponse(ApiModel):
    """`GET /decision/today` — günün ana ürün çıktısı."""

    meta: DecisionMeta
    day_summary: DaySummary
    best_windows: list[BestWindow]
    regions: list[RegionDecision]
    no_go: NoGo
    health: HealthBlock | None = None


class HistoryRegion(ApiModel):
    """Arşivdeki bir bölgenin özet kararı."""

    region_id: RegionId
    spot_id: str
    name_tr: str
    top_species_id: SpeciesId | None = None
    top_score_0to100: int | None = None


class DecisionHistoryItem(ApiModel):
    """Arşivlenmiş bir günün karar özeti."""

    date: str = Field(examples=["2026-12-08"])
    generated_at: str
    data_quality: DataQuality
    is_no_go: bool
    regions: list[HistoryRegion]


# --- Önümüzdeki günler görünümü (GET /decision/outlook) ---


class OutlookLead(ApiModel):
    """Bir zaman dilimi için tek satırlık öneri."""

    spot_id: str
    name_tr: str
    region_id: RegionId
    species_id: SpeciesId
    species_name_tr: str
    score_0to100: int = Field(ge=0, le=100)
    technique_id: TechniqueId | None = None
    technique_name_tr: str | None = None


class OutlookSlot(ApiModel):
    """Günün bir dilimi (sabah / öğle / akşam) için tahmine dayalı karar özeti."""

    slot: Literal["sabah", "ogle", "aksam"]
    label_tr: str
    time_local: str = Field(examples=["07:00"])
    is_no_go: bool
    reasons_tr: list[str]
    lead: OutlookLead | None = Field(description="NO-GO diliminde `null`")
    wind_speed_kmh: float
    wind_direction_tr: str
    air_temp_c: float
    sea_temp_c: float | None


class OutlookDay(ApiModel):
    """Bir günün görünümü."""

    date: str = Field(examples=["2026-12-09"])
    status: Literal["go", "marginal", "nogo"] = Field(
        description="En iyi dilime göre: skor ≥ 70 → go, altı → marginal, tüm dilimler NO-GO → nogo"
    )
    best_slot: Literal["sabah", "ogle", "aksam"] | None
    confidence_0to1: float = Field(ge=0, le=1, description="Gün uzaklaştıkça düşen tahmin güveni (sezgisel)")
    wind_speed_kmh_min: float | None
    wind_speed_kmh_max: float | None
    air_temp_c_min: float | None
    air_temp_c_max: float | None
    data_quality: DataQuality
    data_issues: list[str]
    slots: list[OutlookSlot]


class OutlookResponse(ApiModel):
    """`GET /decision/outlook` — yarından başlayan günlerin görünümü."""

    meta: DecisionMeta
    days: list[OutlookDay]
