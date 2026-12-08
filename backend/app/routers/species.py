"""Balık türleri (9 tür: 6 Tier 1 skorlanır, 3 Tier 2 bilgi amaçlı)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from app.core.errors import RESPONSES_404
from app.dependencies import CatalogDep
from app.models.enums import SpeciesId
from app.models.species_model import SpeciesOut

router = APIRouter(prefix="/species", tags=["Species"])


@router.get("", response_model=list[SpeciesOut], summary="Türleri listele")
async def list_species(
    catalog: CatalogDep,
    tier: Annotated[int | None, Query(ge=1, le=2, description="1 = skorlanır, 2 = yalnızca bilgi")] = None,
) -> list[SpeciesOut]:
    """Tüm türler; isteğe bağlı tier filtresiyle."""
    return [s for s in catalog.species if tier is None or s.tier == tier]


@router.get("/{species_id}", response_model=SpeciesOut, summary="Tür ayrıntısı", responses=RESPONSES_404)
async def get_species(
    catalog: CatalogDep,
    species_id: Annotated[str, Path(description="Tür kimliği", examples=["lufer"])],
) -> SpeciesOut:
    """Sezon, ideal su sıcaklığı, teknikler, yemler ve ipuçları."""
    match = next((s for s in catalog.species if s.id.value == species_id), None)
    if match is None:
        valid = ", ".join(e.value for e in SpeciesId)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Tür bulunamadı: {species_id} (geçerli: {valid})"
        )
    return match
