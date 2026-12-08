"""Sağlık kontrolü."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.versions import APP_VERSION, CONTRACT_VERSION, ENGINE_VERSION, RULESET_VERSION
from app.dependencies import CatalogDep, SessionDep
from app.schemas.meta import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Sistem sağlık kontrolü")
def health_check(catalog: CatalogDep, session: SessionDep) -> HealthResponse:
    """API, veritabanı ve kural seti durumu. Uptime izleme araçları için uygundur."""
    try:
        session.exec(text("SELECT 1"))  # type: ignore[call-overload]
        database = "ok"
    except SQLAlchemyError:
        logger.exception("Sağlık kontrolü: veritabanına ulaşılamadı")
        database = "unavailable"

    active = len(catalog.active_rules)
    return HealthResponse(
        status="ok" if database == "ok" else "degraded",
        version=APP_VERSION,
        timestamp=datetime.now(tz=UTC).isoformat(),
        engine_version=ENGINE_VERSION,
        ruleset_version=RULESET_VERSION,
        rules_count=len(catalog.rules),
        active_rules=active,
        disabled_rules=len(catalog.rules) - active,
        contract_version=CONTRACT_VERSION,
        database=database,
    )
