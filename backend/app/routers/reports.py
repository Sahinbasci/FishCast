"""FishCast reports endpoints.

POST /reports — av raporu ekle (Firebase auth veya misafir kimliği).
GET /reports/user — kullanıcının ya da misafirin raporları.
GET /reports/spot/{spotId} — public: aggregate-only (24h), auth/guest: own reports.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from app.models.enums import SpeciesId, TechniqueId
from app.services.firebase import get_auth_user, get_firestore_db
from app.services.report_store import (
    aggregate_spot_reports,
    build_identity,
    list_reports_for_identity,
    save_report,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def _attach_spot_labels(
    reports: list[dict[str, Any]],
    spots: list[Any],
) -> list[dict[str, Any]]:
    """Enrich raw reports with human-readable spot names for the UI."""
    spot_name_map = {spot.id: spot.name for spot in spots}
    return [
        {
            **report,
            "spotNameTR": spot_name_map.get(report.get("spotId", ""), report.get("spotId")),
        }
        for report in reports
    ]


class ReportCreate(BaseModel):
    """Av raporu oluşturma modeli (API_CONTRACTS.md)."""
    spot_id: str = Field(alias="spotId")
    species: SpeciesId
    quantity: int = Field(ge=1, le=100)
    avg_size: str = Field(alias="avgSize", pattern=r"^\d+cm$")
    technique: TechniqueId
    bait: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=500)
    photo_url: Optional[str] = Field(alias="photoUrl", default=None)

    model_config = {"populate_by_name": True}


@router.post(
    "/reports",
    summary="Av raporu ekle",
    description="Yeni av raporu gönderir. Firebase auth ya da misafir kimliği kabul edilir.",
    status_code=201,
)
async def create_report(
    report: ReportCreate,
    request: Request,
    authorization: Optional[str] = Header(None),
    x_guest_id: Optional[str] = Header(None, alias="X-Guest-Id"),
    x_guest_name: Optional[str] = Header(None, alias="X-Guest-Name"),
) -> dict[str, Any]:
    """Yeni av raporu oluşturur.

    Args:
        report: Rapor verisi.
        authorization: Bearer token header.

    Returns:
        Oluşturulan rapor bilgisi.

    Raises:
        HTTPException: Auth hatası (401), spot bulunamadı (404).
    """
    # Auth check
    user = await get_auth_user(authorization)
    identity = build_identity(user, x_guest_id, x_guest_name)
    if identity is None:
        raise HTTPException(
            status_code=401,
            detail="Rapor göndermek için giriş yapın ya da misafir modunu açın",
        )

    # Spot validation
    spots = request.app.state.spots
    spot = next((s for s in spots if s.id == report.spot_id), None)
    if spot is None:
        raise HTTPException(status_code=404, detail=f"Mera bulunamadı: {report.spot_id}")

    now = datetime.now(tz=timezone.utc)

    # Build report document
    # timestamp: native datetime — Firestore stores as Timestamp type
    report_doc = {
        "userId": identity["id"],
        "identityType": identity["type"],
        "displayName": identity["displayName"],
        "spotId": report.spot_id,
        "species": report.species.value,
        "quantity": report.quantity,
        "avgSize": report.avg_size,
        "technique": report.technique.value,
        "bait": report.bait,
        "notes": report.notes,
        "photoUrl": report.photo_url,
        "timestamp": now,
        "createdAt": now,
        "verified": False,
        "weatherSnapshot": {},  # Will be filled if weather available
    }

    db = get_firestore_db()
    report_id = save_report(report_doc, db=db)
    logger.info(
        "Rapor kaydedildi: %s (spot: %s, kimlik: %s)",
        report_id,
        report.spot_id,
        identity["type"],
    )

    return {
        "id": report_id,
        "spotId": report.spot_id,
        "species": report.species.value,
        "identityType": identity["type"],
        "timestamp": now.isoformat(),
        "message": "Rapor başarıyla kaydedildi",
    }


@router.get(
    "/reports/user",
    summary="Kullanici raporlari",
    description="Oturum açmış kullanıcının ya da misafirin tüm raporlarını döner.",
)
async def get_user_reports(
    request: Request,
    authorization: Optional[str] = Header(None),
    x_guest_id: Optional[str] = Header(None, alias="X-Guest-Id"),
    x_guest_name: Optional[str] = Header(None, alias="X-Guest-Name"),
) -> dict[str, Any]:
    """Kullanıcının kendi av raporlarını döner."""
    user = await get_auth_user(authorization)
    identity = build_identity(user, x_guest_id, x_guest_name)
    if identity is None:
        raise HTTPException(
            status_code=401,
            detail="Raporlarınızı görmek için giriş yapın ya da misafir modunu açın",
        )

    db = get_firestore_db()
    reports = list_reports_for_identity(
        identity["id"],
        identity["type"],
        db=db,
        limit=100,
    )
    reports = _attach_spot_labels(reports, request.app.state.spots)

    return {
        "userId": identity["id"],
        "identityType": identity["type"],
        "displayName": identity["displayName"],
        "reports": reports,
        "totalCount": len(reports),
    }


@router.get(
    "/reports/spot/{spot_id}",
    summary="Mera raporlari",
    description="Public: son 24 saatlik aggregate özet. Auth/misafir: kendi raporları.",
)
async def get_spot_reports(
    spot_id: str,
    request: Request,
    authorization: Optional[str] = Header(None),
    x_guest_id: Optional[str] = Header(None, alias="X-Guest-Id"),
    x_guest_name: Optional[str] = Header(None, alias="X-Guest-Name"),
) -> dict[str, Any]:
    """Meranin av rapor ozetini veya kullanici raporlarini doner.

    Public (no auth): Aggregate-only summary (24h) — totalReports,
    speciesCounts, techniqueCounts. No raw per-report data.

    Auth: User's own raw reports for this spot.

    Args:
        spot_id: Mera kimligi.

    Returns:
        Aggregate ozet (public) veya rapor listesi (auth, own only).
    """
    # Spot validation
    spots = request.app.state.spots
    spot = next((s for s in spots if s.id == spot_id), None)
    if spot is None:
        raise HTTPException(status_code=404, detail=f"Mera bulunamadı: {spot_id}")

    user = await get_auth_user(authorization)
    identity = build_identity(user, x_guest_id, x_guest_name)
    db = get_firestore_db()

    if identity is None:
        # === PUBLIC: aggregate-only (privacy-safe) ===
        summary = aggregate_spot_reports(spot_id, db=db)

        return {
            "spotId": spot_id,
            "spotName": spot.name,
            "period": "24h",
            "totalReports": summary["totalReports"],
            "speciesCounts": summary["speciesCounts"],
            "techniqueCounts": summary["techniqueCounts"],
        }
    else:
        # === AUTH: user's own reports for this spot ===
        reports = list_reports_for_identity(
            identity["id"],
            identity["type"],
            db=db,
            spot_id=spot_id,
            limit=50,
        )
        reports = _attach_spot_labels(reports, spots)

        return {
            "spotId": spot_id,
            "spotName": spot.name,
            "identityType": identity["type"],
            "displayName": identity["displayName"],
            "reports": reports,
            "totalCount": len(reports),
        }
