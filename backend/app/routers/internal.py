"""İç uçlar: zamanlanmış hesaplama ve deploy doğrulaması.

POST /internal/calculate-scores — günlük kararı hesaplar ve arşivler (GET: Vercel Cron)
GET  /_meta                     — çalışma zamanı ayarları (deploy guard)
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from sqlmodel import col, select

from app.core.errors import ErrorResponse
from app.core.versions import RULESET_VERSION
from app.db import utcnow
from app.dependencies import CatalogDep, ConditionsDep, SessionDep, SettingsDep, verify_internal_secret
from app.models.tables import DailySnapshot
from app.schemas.meta import CalculateScoresResult, DataSourceAvailability, MetaResponse
from app.services.decision import generate_decision
from app.services.reports import get_report_signals_map

router = APIRouter(tags=["Internal"])


@router.post(
    "/internal/calculate-scores",
    response_model=CalculateScoresResult,
    summary="Günlük kararı hesapla ve arşivle",
    dependencies=[Depends(verify_internal_secret)],
    responses={403: {"model": ErrorResponse, "description": "İç erişim anahtarı geçersiz"}},
)
def calculate_scores(
    catalog: CatalogDep,
    conditions: ConditionsDep,
    session: SessionDep,
) -> CalculateScoresResult:
    """Cron (Vercel Cron / Cloud Scheduler) tarafından çağrılır.

    O günün kararını üretir ve `daily_snapshots` tablosuna yazar (varsa günceller).
    Böylece `GET /decision/history` geçmiş günleri gösterebilir.
    """
    signals = get_report_signals_map(session, [s.id for s in catalog.spots])
    decision = generate_decision(
        spots=catalog.spots,
        weather=conditions.weather,
        solunar_data=conditions.solunar,
        rules=catalog.rules,
        now=conditions.now,
        report_signals_map=signals,
        scoring_config=catalog.scoring_config,
        seasonality_config=catalog.seasonality_config,
    )

    date_str = conditions.now.date().isoformat()
    snapshot = session.exec(
        select(DailySnapshot).where(col(DailySnapshot.date) == date_str, col(DailySnapshot.kind) == "decision")
    ).first() or DailySnapshot(date=date_str, kind="decision", payload={})
    snapshot.payload = decision
    snapshot.generated_at = utcnow()
    session.add(snapshot)
    session.commit()

    return CalculateScoresResult(
        status="completed",
        date=date_str,
        spots_processed=len(catalog.spots),
        snapshots_written=1,
        data_quality=conditions.weather.data_quality,
        data_issues=conditions.weather.data_issues,
    )


# Vercel Cron yalnızca GET isteği atar; aynı işlevi GET ile de sunuyoruz.
router.add_api_route(
    "/internal/calculate-scores",
    calculate_scores,
    methods=["GET"],
    response_model=CalculateScoresResult,
    dependencies=[Depends(verify_internal_secret)],
    operation_id="calculate_scores_cron",
    summary="Günlük kararı hesapla (cron, GET)",
)


def _database_backend(url: str) -> Literal["sqlite", "postgresql", "other"]:
    if url.startswith("sqlite"):
        return "sqlite"
    if url.startswith("postgresql"):
        return "postgresql"
    return "other"


@router.get("/_meta", response_model=MetaResponse, summary="Deploy meta bilgisi")
async def get_meta(catalog: CatalogDep, settings: SettingsDep) -> MetaResponse:
    """Deploy sonrası güvenlik değişmezlerini doğrulamak için (ör. production'da offlineMode=false)."""
    return MetaResponse(
        environment=settings.environment,
        offline_mode=settings.offline_mode,
        allow_trace_full=settings.allow_trace_full,
        ruleset_version=RULESET_VERSION,
        rules_count=len(catalog.rules),
        active_rules_count=len(catalog.active_rules),
        disabled_rules_count=len(catalog.disabled_rules),
        disabled_rule_ids=[r["id"] for r in catalog.disabled_rules],
        build_sha=settings.git_sha,
        database_backend=_database_backend(settings.database_url),
        data_source_availability=DataSourceAvailability(
            open_meteo=not settings.offline_mode,
            stormglass=settings.stormglass_api_key is not None and not settings.offline_mode,
            rain_data=False,
            current_speed=False,
            wind_history_48h=False,
        ),
    )
