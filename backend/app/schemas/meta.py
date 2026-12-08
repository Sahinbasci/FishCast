"""Sağlık, meta ve iç uç şemaları."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.models.enums import DataQuality
from app.schemas.base import ApiModel


class HealthResponse(ApiModel):
    """`GET /health` yanıtı."""

    status: Literal["ok", "degraded"] = Field(description="`degraded`: veritabanına ulaşılamıyor")
    version: str = Field(description="Uygulama sürümü")
    timestamp: str = Field(description="Sunucu zamanı (UTC ISO 8601)")
    engine_version: str
    ruleset_version: str
    rules_count: int
    active_rules: int
    disabled_rules: int
    contract_version: str
    database: Literal["ok", "unavailable"]


class DataSourceAvailability(ApiModel):
    """Hangi veri kaynakları etkin?"""

    open_meteo: bool
    stormglass: bool
    rain_data: bool
    current_speed: bool
    wind_history_48h: bool


class MetaResponse(ApiModel):
    """`GET /_meta` — deploy doğrulaması için çalışma zamanı ayarları."""

    environment: str
    offline_mode: bool
    allow_trace_full: bool
    ruleset_version: str
    rules_count: int
    active_rules_count: int
    disabled_rules_count: int
    disabled_rule_ids: list[str]
    build_sha: str
    database_backend: Literal["sqlite", "postgresql", "other"]
    data_source_availability: DataSourceAvailability


class CalculateScoresResult(ApiModel):
    """`POST /internal/calculate-scores` yanıtı."""

    status: Literal["completed"]
    date: str
    spots_processed: int
    snapshots_written: int
    data_quality: DataQuality
    data_issues: list[str]
