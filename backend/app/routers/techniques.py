"""Avlanma teknikleri (7 teknik)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.core.errors import RESPONSES_404
from app.dependencies import CatalogDep
from app.models.technique import TechniqueOut

router = APIRouter(prefix="/techniques", tags=["Techniques"])


@router.get("", response_model=list[TechniqueOut], summary="Teknikleri listele")
async def list_techniques(catalog: CatalogDep) -> list[TechniqueOut]:
    """Çapari, LRF, spin, shore jig, surf, yemli dip, kurşun arkası."""
    return catalog.techniques


@router.get("/{technique_id}", response_model=TechniqueOut, summary="Teknik ayrıntısı", responses=RESPONSES_404)
async def get_technique(
    catalog: CatalogDep,
    technique_id: Annotated[str, Path(description="Teknik kimliği", examples=["lrf"])],
) -> TechniqueOut:
    """Açıklama, hedef türler ve kullanım ipuçları."""
    match = next((t for t in catalog.techniques if t.id.value == technique_id), None)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Teknik bulunamadı: {technique_id}")
    return match
