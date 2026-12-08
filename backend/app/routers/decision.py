"""Günlük karar çıktısı ve arşivi.

GET /decision/today   — Decision Output v1 (API_CONTRACTS.md)
GET /decision/outlook — Önümüzdeki günlerin tahmine dayalı görünümü
GET /decision/history — Arşivlenmiş günlerin özeti
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.concurrency import run_in_threadpool
from sqlmodel import col, select

from app.core.errors import ErrorResponse
from app.dependencies import CatalogDep, ConditionsDep, SessionDep, SettingsDep, resolve_trace_level
from app.models.tables import DailySnapshot
from app.schemas.decision import DecisionHistoryItem, DecisionResponse, OutlookResponse
from app.services.decision import generate_decision
from app.services.outlook import MAX_DAYS, OutlookUnavailableError
from app.services.reports import get_report_signals_map

router = APIRouter(prefix="/decision", tags=["Decision"])

TraceLevel = Literal["none", "minimal", "full"]


@router.get(
    "/today",
    response_model=DecisionResponse,
    response_model_exclude_unset=True,
    summary="Günlük karar çıktısı",
)
async def decision_today(
    catalog: CatalogDep,
    conditions: ConditionsDep,
    settings: SettingsDep,
    session: SessionDep,
    trace_level: Annotated[TraceLevel, Query(alias="traceLevel", description="Hata ayıklama ayrıntısı")] = "none",
) -> dict[str, Any]:
    """Bugün için 3 bölgenin (Avrupa, Anadolu, Tarihi Yarımada) en iyi merası, hedef türler,
    teknikler, en verimli zaman pencereleri ve NO-GO durumu."""
    signals = await run_in_threadpool(get_report_signals_map, session, [s.id for s in catalog.spots])
    applied = resolve_trace_level(trace_level, settings)
    decision = generate_decision(
        spots=catalog.spots,
        weather=conditions.weather,
        solunar_data=conditions.solunar,
        rules=catalog.rules,
        now=conditions.now,
        report_signals_map=signals,
        scoring_config=catalog.scoring_config,
        seasonality_config=catalog.seasonality_config,
        trace_level=applied,
    )
    if applied != trace_level:
        decision["meta"]["traceLevelRequested"] = trace_level
        decision["meta"]["traceLevelApplied"] = applied
    return decision


@router.get(
    "/outlook",
    response_model=OutlookResponse,
    response_model_exclude_unset=True,
    summary="Önümüzdeki günlerin görünümü",
    responses={503: {"model": ErrorResponse, "description": "Tahmin verisi alınamadı"}},
)
async def decision_outlook(
    request: Request,
    catalog: CatalogDep,
    settings: SettingsDep,
    days: Annotated[int, Query(ge=1, le=MAX_DAYS, description="Yarından başlayarak kaç gün")] = 3,
) -> dict[str, Any]:
    """Yarından başlayarak her gün için sabah, öğle ve akşam dilimlerinde aynı karar motorunu
    saatlik hava ve deniz **tahminiyle** çalıştırır. Sonuç 30 dakika önbellekte tutulur."""
    try:
        return await request.app.state.outlook.get(catalog, days, offline_mode=settings.offline_mode)
    except OutlookUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Tahmin verisi şu anda alınamıyor. Lütfen biraz sonra tekrar deneyin.",
        ) from exc


def _history_item(snapshot: DailySnapshot) -> DecisionHistoryItem:
    payload = snapshot.payload
    regions = []
    for region in payload.get("regions", []):
        spot = region["recommendedSpot"]
        top = spot["targets"][0] if spot.get("targets") else None
        regions.append(
            {
                "regionId": region["regionId"],
                "spotId": spot["spotId"],
                "nameTR": spot["nameTR"],
                "topSpeciesId": top["speciesId"] if top else None,
                "topScore0to100": top["score0to100"] if top else None,
            }
        )
    return DecisionHistoryItem.model_validate(
        {
            "date": snapshot.date,
            "generatedAt": payload["meta"]["generatedAt"],
            "dataQuality": payload["daySummary"]["dataQuality"],
            "isNoGo": payload["noGo"]["isNoGo"],
            "regions": regions,
        }
    )


@router.get("/history", response_model=list[DecisionHistoryItem], summary="Karar arşivi")
def decision_history(
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=60, description="Kaç gün")] = 14,
) -> list[DecisionHistoryItem]:
    """Günlük cron ile arşivlenen kararların özeti (yeniden eskiye)."""
    snapshots = session.exec(
        select(DailySnapshot)
        .where(col(DailySnapshot.kind) == "decision")
        .order_by(col(DailySnapshot.date).desc())
        .limit(limit)
    ).all()
    return [_history_item(s) for s in snapshots]
