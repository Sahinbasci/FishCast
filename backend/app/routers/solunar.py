"""FishCast public solunar endpoint."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.solunar import compute_solunar

router = APIRouter()


class SolunarPeriodResponse(BaseModel):
    """Single solunar period window."""

    start: str = Field(description="Başlangıç saati (Europe/Istanbul, HH:MM)")
    end: str = Field(description="Bitiş saati (Europe/Istanbul, HH:MM)")


class SolunarResponse(BaseModel):
    """Public solunar payload for the current day."""

    date: str = Field(description="Hesaplanan gün (UTC tarih damgası)")
    timezone: str = Field(description="Gösterim zaman dilimi")
    major_periods: list[SolunarPeriodResponse] = Field(alias="majorPeriods")
    minor_periods: list[SolunarPeriodResponse] = Field(alias="minorPeriods")
    moon_phase: str = Field(alias="moonPhase")
    moon_illumination: float = Field(alias="moonIllumination")
    solunar_rating: float = Field(alias="solunarRating")

    model_config = {"populate_by_name": True}


@router.get(
    "/solunar/today",
    response_model=SolunarResponse,
    summary="Bugünün solunar özeti",
    description="İstanbul için major/minor periyotları ve ay fazı verisini döner.",
)
async def solunar_today() -> SolunarResponse:
    """Return the current day's Istanbul solunar data."""
    payload = compute_solunar()
    return SolunarResponse(
        date=datetime.now(tz=timezone.utc).date().isoformat(),
        timezone="Europe/Istanbul",
        majorPeriods=payload["majorPeriods"],
        minorPeriods=payload["minorPeriods"],
        moonPhase=payload["moonPhase"],
        moonIllumination=payload["moonIllumination"],
        solunarRating=payload["solunarRating"],
    )
