"""Mera skorları.

GET /scores/today           — 16 meranın özet skoru
GET /scores/spot/{spotId}   — tek meranın ayrıntılı skoru (speciesScores MAP → ARRAY)
"""

from __future__ import annotations

from datetime import UTC
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query
from fastapi.concurrency import run_in_threadpool

from app.core.errors import RESPONSES_404
from app.core.versions import CONTRACT_VERSION, TIMEZONE
from app.dependencies import (
    CatalogDep,
    ConditionsDep,
    SessionDep,
    SettingsDep,
    ValidSpotDep,
    resolve_trace_level,
)
from app.schemas.scores import SpotScoreDetail, SpotScoreSummary
from app.services.decision import SPECIES_NAME_TR, compute_spot_scores
from app.services.reports import get_report_signals_map
from app.services.scoring import compute_water_mass_proxy
from app.services.solunar import compute_daylight

router = APIRouter(prefix="/scores", tags=["Scores"])

TraceLevel = Literal["none", "minimal", "full"]


def _sorted_species(species_scores: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Skora göre azalan, eşitlikte tür kimliğine göre artan sıralama."""
    return sorted(species_scores.items(), key=lambda item: (-item[1]["score"], item[0]))


@router.get(
    "/today",
    response_model=list[SpotScoreSummary],
    response_model_exclude_unset=True,
    summary="Bugünün tüm mera özet skorları",
)
async def scores_today(catalog: CatalogDep, conditions: ConditionsDep, session: SessionDep) -> list[dict[str, Any]]:
    """Her mera için genel skor, NO-GO durumu ve öne çıkan 3 tür."""
    signals = await run_in_threadpool(get_report_signals_map, session, [s.id for s in catalog.spots])
    weather = conditions.weather.to_dict()
    # Gün ışığı ve su kütlesi bağlamı bütün meralar için aynıdır: bir kez hesaplanır
    daylight = compute_daylight(conditions.now)
    water_mass = compute_water_mass_proxy(
        conditions.weather.wind_direction_cardinal, conditions.weather.wind_speed_kmh, catalog.scoring_config
    )
    result: list[dict[str, Any]] = []
    for spot in catalog.spots:
        scores = compute_spot_scores(
            spot=spot,
            weather=conditions.weather,
            solunar_data=conditions.solunar,
            rules=catalog.rules,
            now=conditions.now,
            report_signals=signals.get(spot.id),
            scoring_config=catalog.scoring_config,
            seasonality_config=catalog.seasonality_config,
            daylight_data=daylight,
            water_mass_proxy=water_mass,
        )
        result.append(
            {
                "spotId": spot.id,
                "spotName": spot.name,
                "regionId": spot.region_id.value,
                "overallScore": scores["overallScore"],
                "noGo": scores["noGo"],
                "weather": weather,
                "topSpecies": [
                    {
                        "speciesId": sp_id,
                        "speciesNameTR": SPECIES_NAME_TR.get(sp_id, sp_id),
                        "score0to100": data["score"],
                        "mode": data["mode"],
                    }
                    for sp_id, data in _sorted_species(scores["speciesScores"])[:3]
                ],
            }
        )
    return result


@router.get(
    "/spot/{spot_id}",
    response_model=SpotScoreDetail,
    response_model_exclude_unset=True,
    summary="Tek mera ayrıntılı skoru",
    responses=RESPONSES_404,
)
async def score_spot_detail(
    spot: ValidSpotDep,
    catalog: CatalogDep,
    conditions: ConditionsDep,
    settings: SettingsDep,
    session: SessionDep,
    trace_level: Annotated[TraceLevel, Query(alias="traceLevel")] = "none",
) -> dict[str, Any]:
    """Türlerin ayrıntılı skorları (bileşen kırılımıyla), tetiklenen kurallar, hava ve solunar."""
    signals = await run_in_threadpool(get_report_signals_map, session, [spot.id])
    applied = resolve_trace_level(trace_level, settings)
    result = compute_spot_scores(
        spot=spot,
        weather=conditions.weather,
        solunar_data=conditions.solunar,
        rules=catalog.rules,
        now=conditions.now,
        report_signals=signals.get(spot.id),
        scoring_config=catalog.scoring_config,
        seasonality_config=catalog.seasonality_config,
        trace_level=applied,
    )

    species_array = [
        {
            "speciesId": sp_id,
            "speciesNameTR": SPECIES_NAME_TR.get(sp_id, sp_id),
            "score0to100": data["score"],
            "suppressedByNoGo": data["suppressedByNoGo"],
            "bestTime": data.get("bestTime"),
            "confidence0to1": data["confidence0to1"],
            "seasonStatus": data["seasonStatus"],
            "mode": data["mode"],
            "recommendedTechniques": data.get("recommendedTechniques", []),
            "avoidTechniques": data.get("avoidTechniques", []),
            "breakdown": data.get("breakdown"),
            "spotFitReasonsTR": data.get("spotFitReasonsTR", []),
        }
        for sp_id, data in _sorted_species(result["speciesScores"])
    ]

    meta: dict[str, Any] = {
        "contractVersion": CONTRACT_VERSION,
        "generatedAt": conditions.now.astimezone(UTC).isoformat(),
        "timezone": TIMEZONE,
    }
    if applied != trace_level:
        meta["traceLevelRequested"] = trace_level
        meta["traceLevelApplied"] = applied

    response: dict[str, Any] = {
        "spotId": spot.id,
        "date": conditions.now.date().isoformat(),
        "meta": meta,
        "overallScore": result["overallScore"],
        "noGo": result["noGo"],
        "weather": conditions.weather.to_dict(),
        "solunar": conditions.solunar,
        "speciesScores": species_array,
        "activeRules": result["activeRules"],
    }
    if "trace" in result:
        response["trace"] = result["trace"]
    return response
