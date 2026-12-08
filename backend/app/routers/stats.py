"""Anonim topluluk istatistikleri."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies import CatalogDep, SessionDep
from app.schemas.reports import CommunityStats
from app.services.reports import community_stats

router = APIRouter(prefix="/stats", tags=["Stats"])


@router.get("/community", response_model=CommunityStats, summary="Topluluk nabzı")
def community(
    session: SessionDep,
    catalog: CatalogDep,
    days: Annotated[int, Query(ge=1, le=30, description="Kaç günlük dönem (bugün dahil)")] = 7,
) -> CommunityStats:
    """Son günlerin toplu av özeti: en hareketli meralar, tür ve teknik dağılımı, günlük rapor sayıları.
    Yalnızca toplamlar döner; kişi ya da tekil rapor bilgisi içermez."""
    return CommunityStats.model_validate(community_stats(session, days, catalog.spot_names))
