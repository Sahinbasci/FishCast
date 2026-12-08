"""Skor şemaları (`GET /scores/today`, `GET /scores/spot/{spotId}`)."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from app.models.enums import RegionId, SeasonStatus, SpeciesId, SpeciesMode
from app.schemas.base import ApiModel
from app.schemas.conditions import SolunarData, WeatherSnapshot
from app.schemas.decision import AvoidTechnique, DecisionMeta, TechniqueReco


class NoGoBasic(ApiModel):
    """Mera bazında NO-GO durumu."""

    is_no_go: bool
    reasons_tr: list[str]


class TopSpecies(ApiModel):
    """Özet listede gösterilen öne çıkan tür."""

    species_id: SpeciesId
    species_name_tr: str
    score_0to100: int = Field(ge=0, le=100)
    mode: SpeciesMode


class SpotScoreSummary(ApiModel):
    """Bir meranın bugünkü özet skoru."""

    spot_id: str
    spot_name: str
    region_id: RegionId
    overall_score: int = Field(ge=0, le=100)
    no_go: NoGoBasic
    weather: WeatherSnapshot | None = None
    top_species: list[TopSpecies]


class ScoreBreakdown(ApiModel):
    """Skorun bileşenleri (SCORING_ENGINE.md)."""

    pressure: float | None = None
    wind: float | None = None
    sea_temp: float | None = None
    solunar: float | None = None
    time: float | None = None
    season_adjustment: float | None = Field(default=None, description="v1.3+ otoriter sezon düzeltmesi")
    season_multiplier: float | None = Field(default=None, description="Kullanımdan kalktı, her zaman 1.0")
    rules_bonus: float | None = None
    spot_fit: int | None = Field(default=None, description="v1.7+ mera uyumu puanı (skora eklenir; − ya da +)")


class SpeciesScore(ApiModel):
    """Bir türün mera bazındaki ayrıntılı skoru."""

    species_id: SpeciesId
    species_name_tr: str
    score_0to100: int = Field(ge=0, le=100)
    suppressed_by_no_go: bool
    best_time: str | None
    confidence_0to1: float = Field(ge=0, le=1)
    season_status: SeasonStatus
    mode: SpeciesMode
    recommended_techniques: list[TechniqueReco]
    avoid_techniques: list[AvoidTechnique]
    breakdown: ScoreBreakdown | None = None
    spot_fit_reasons_tr: list[str] = Field(
        default_factory=list,
        description="v1.7+ mera uyumu puanının gerekçeleri (puan 0 ise boş)",
    )


class ActiveRule(ApiModel):
    """O gün tetiklenen bir kural."""

    rule_id: str
    category: str | None = None
    applied_bonus: float
    affected_species: list[str]
    message_tr: str


class SpotScoreDetail(ApiModel):
    """Bir meranın ayrıntılı skoru (speciesScores MAP → ARRAY dönüşümü yapılmış)."""

    spot_id: str
    date: str
    meta: DecisionMeta
    overall_score: int = Field(ge=0, le=100)
    no_go: NoGoBasic
    weather: WeatherSnapshot
    solunar: SolunarData
    species_scores: list[SpeciesScore] = Field(description="Skora göre azalan sırada")
    active_rules: list[ActiveRule]
    trace: dict[str, Any] | None = Field(default=None, description="Yalnızca traceLevel=minimal|full ise")
