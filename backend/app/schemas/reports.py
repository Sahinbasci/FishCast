"""Av raporu şemaları."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.models.enums import SpeciesId, TechniqueId
from app.schemas.base import ApiModel

IdentityType = Literal["user", "guest"]

_SIZE_PATTERN = r"^\d{1,3}cm$"


class ReportBase(ApiModel):
    """Rapor alanlarının ortak kısmı."""

    species: SpeciesId
    quantity: int = Field(ge=1, le=100, description="Yakalanan adet")
    avg_size: str = Field(pattern=_SIZE_PATTERN, description="Ortalama boy, örn. `18cm`")
    technique: TechniqueId
    bait: str | None = Field(default=None, max_length=64)
    notes: str | None = Field(default=None, max_length=500)
    photo_url: str | None = Field(default=None, max_length=500, description="Yalnızca https adresi")

    @field_validator("photo_url")
    @classmethod
    def _https_only(cls, value: str | None) -> str | None:
        """Base64 veya http adresleri kabul edilmez (INSTRUCTIONS.md § Fotoğraf)."""
        if value is not None and not value.startswith("https://"):
            raise ValueError("photoUrl bir https:// adresi olmalı")
        return value

    @field_validator("notes", "bait")
    @classmethod
    def _strip_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class ReportCreate(ReportBase):
    """`POST /reports` gövdesi."""

    spot_id: str = Field(max_length=64, examples=["tarabya"])

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "spotId": "tarabya",
                    "species": "istavrit",
                    "quantity": 12,
                    "avgSize": "18cm",
                    "technique": "capari",
                    "bait": None,
                    "notes": "Sabah akıntısında seri geldi.",
                }
            ]
        }
    }


class ReportUpdate(ApiModel):
    """`PATCH /reports/{id}` gövdesi — yalnızca gönderilen alanlar güncellenir."""

    species: SpeciesId | None = None
    quantity: int | None = Field(default=None, ge=1, le=100)
    avg_size: str | None = Field(default=None, pattern=_SIZE_PATTERN)
    technique: TechniqueId | None = None
    bait: str | None = Field(default=None, max_length=64)
    notes: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _required_fields_not_null(self) -> ReportUpdate:
        """Zorunlu alanlar `null` ile silinemez (yalnızca bait/notes boşaltılabilir)."""
        nulled = [
            name
            for name in ("species", "quantity", "avg_size", "technique")
            if name in self.model_fields_set and getattr(self, name) is None
        ]
        if nulled:
            raise ValueError(f"Bu alanlar boş bırakılamaz: {', '.join(nulled)}")
        return self


class ReportOut(ReportBase):
    """Sahibine gösterilen tam rapor."""

    id: str
    user_id: str = Field(description="Sahip kimliği (kullanıcı no ya da misafir kimliği)")
    identity_type: IdentityType
    display_name: str | None
    spot_id: str
    spot_name_tr: str | None = None
    timestamp: datetime
    created_at: datetime
    updated_at: datetime | None = None
    verified: bool = False


class ReportCreated(ApiModel):
    """`POST /reports` yanıtı."""

    id: str
    spot_id: str
    species: SpeciesId
    identity_type: IdentityType
    timestamp: datetime
    message: str = "Rapor başarıyla kaydedildi"


class UserReportsResponse(ApiModel):
    """`GET /reports/user` — kişinin kendi raporları (sayfalı)."""

    user_id: str
    identity_type: IdentityType
    display_name: str
    reports: list[ReportOut]
    total_count: int = Field(description="Filtreye uyan toplam rapor sayısı (sayfalamadan bağımsız)")
    limit: int
    offset: int


class SpotReportsAggregate(ApiModel):
    """Herkese açık mera özeti — kişisel veri ve tekil rapor içermez."""

    spot_id: str
    spot_name: str
    period: Literal["24h"] = "24h"
    total_reports: int
    species_counts: dict[str, int]
    technique_counts: dict[str, int]


class SpotReportsOwn(ApiModel):
    """Kimliği belli kişinin bu meradaki kendi raporları."""

    spot_id: str
    spot_name: str
    identity_type: IdentityType
    display_name: str
    reports: list[ReportOut]
    total_count: int


class LiveReportEvent(ApiModel):
    """Canlı akışta yayınlanan anonim rapor olayı."""

    id: str
    spot_id: str
    spot_name_tr: str
    species: SpeciesId
    quantity: int
    avg_size: str
    technique: TechniqueId
    timestamp: datetime


# --- İstatistikler ---


class SpotStat(ApiModel):
    """Bir meranın rapor/balık toplamı."""

    spot_id: str
    spot_name_tr: str
    reports: int
    fish: int


class UserStats(ApiModel):
    """`GET /reports/user/stats` — kişinin av günlüğü özeti."""

    total_reports: int
    total_fish: int
    active_days: int = Field(description="Rapor bırakılan farklı gün sayısı")
    largest_avg_size_cm: int | None = Field(description="Raporlardaki en büyük ortalama boy")
    first_report_at: datetime | None
    last_report_at: datetime | None
    species_counts: dict[str, int] = Field(description="Tür → toplam adet")
    technique_counts: dict[str, int] = Field(description="Teknik → rapor sayısı")
    top_spots: list[SpotStat] = Field(description="En çok rapor bırakılan 5 mera")


class DailyCount(ApiModel):
    """Bir günün rapor sayısı (İstanbul gününe göre)."""

    date: str
    reports: int
    fish: int


class CommunityStats(ApiModel):
    """`GET /stats/community` — anonim topluluk özeti (kişisel veri içermez)."""

    period_days: int
    total_reports: int
    total_fish: int
    active_spots: int
    species_counts: dict[str, int]
    technique_counts: dict[str, int]
    top_spots: list[SpotStat]
    daily: list[DailyCount] = Field(description="Dönemin her günü, eskiden yeniye (boş günler 0)")
