"""Solunar (ay/güneş) verisi."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.versions import TIMEZONE
from app.schemas.conditions import SolunarResponse
from app.services.solunar import compute_solunar
from app.utils.clock import istanbul_today_iso

router = APIRouter(prefix="/solunar", tags=["Solunar"])


@router.get("/today", response_model=SolunarResponse, summary="Bugünün solunar özeti")
async def solunar_today() -> SolunarResponse:
    """İstanbul için major/minor av periyotları, ay evresi ve aydınlanma oranı."""
    payload = compute_solunar()
    return SolunarResponse.model_validate({**payload, "date": istanbul_today_iso(), "timezone": TIMEZONE})
