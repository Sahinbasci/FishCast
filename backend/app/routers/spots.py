"""Meralar (16 İstanbul kıyı merası) — açılışta spots.json'dan yüklenir."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.core.errors import RESPONSES_404
from app.dependencies import CatalogDep, ValidSpotDep
from app.models.enums import RegionId, Shore, SpeciesId
from app.models.spot import SpotOut

router = APIRouter(prefix="/spots", tags=["Spots"])


@router.get("", response_model=list[SpotOut], summary="Meraları listele")
async def list_spots(
    catalog: CatalogDep,
    region_id: Annotated[RegionId | None, Query(alias="regionId", description="Bölge filtresi")] = None,
    shore: Annotated[Shore | None, Query(description="Kıyı yakası filtresi")] = None,
    species: Annotated[SpeciesId | None, Query(description="Bu türün öncelikli olduğu meralar")] = None,
) -> list[SpotOut]:
    """Tüm meralar; bölge, yaka ve hedef türe göre filtrelenebilir."""
    return [
        spot
        for spot in catalog.spots
        if (region_id is None or spot.region_id == region_id)
        and (shore is None or spot.shore == shore)
        and (species is None or species in spot.primary_species)
    ]


@router.get("/{spot_id}", response_model=SpotOut, summary="Mera ayrıntısı", responses=RESPONSES_404)
async def get_spot(spot: ValidSpotDep) -> SpotOut:
    """Tek bir meranın tüm bilgileri (koordinat, rüzgar maruziyeti, teknik uygunluğu…)."""
    return spot
