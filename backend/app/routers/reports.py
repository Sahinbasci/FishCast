"""Av raporları: oluşturma, listeleme, güncelleme, silme ve canlı akış.

Kimlik: `Authorization: Bearer <token>` (kayıtlı kullanıcı) ya da
`X-Guest-Id` / `X-Guest-Name` başlıkları (misafir modu).

Gizlilik: herkese açık uçlar yalnızca anonim özet döner; tekil raporları
yalnızca sahibi görebilir.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Annotated

import anyio
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlmodel import Session

from app.core.errors import RESPONSES_401, RESPONSES_404, RESPONSES_429
from app.core.ratelimit import RateLimiter
from app.db import utcnow
from app.dependencies import (
    CatalogDep,
    IdentityDep,
    RequiredIdentityDep,
    SessionDep,
    SettingsDep,
    ValidSpotDep,
)
from app.models.tables import CatchReport
from app.schemas.reports import (
    LiveReportEvent,
    ReportCreate,
    ReportCreated,
    ReportOut,
    ReportUpdate,
    SpotReportsAggregate,
    SpotReportsOwn,
    UserReportsResponse,
    UserStats,
)
from app.services import reports as report_service

router = APIRouter(prefix="/reports", tags=["Reports"])

LIVE_BACKLOG = timedelta(hours=6)


def _to_out(report: CatchReport, spot_names: dict[str, str]) -> ReportOut:
    return ReportOut.model_validate(
        {
            "id": report.id,
            "user_id": report.owner_id,
            "identity_type": report.identity_type,
            "display_name": report.display_name,
            "spot_id": report.spot_id,
            "spot_name_tr": spot_names.get(report.spot_id, report.spot_id),
            "species": report.species,
            "quantity": report.quantity,
            "avg_size": report.avg_size,
            "technique": report.technique,
            "bait": report.bait,
            "notes": report.notes,
            "photo_url": report.photo_url,
            "timestamp": report.timestamp,
            "created_at": report.created_at,
            "updated_at": report.updated_at,
            "verified": report.verified,
        }
    )


@router.post(
    "",
    response_model=ReportCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Av raporu ekle",
    responses={**RESPONSES_401, **RESPONSES_404, **RESPONSES_429},
    dependencies=[Depends(RateLimiter(times=20, seconds=60, scope="report-create"))],
)
def create_report(
    data: ReportCreate,
    identity: RequiredIdentityDep,
    session: SessionDep,
    catalog: CatalogDep,
) -> ReportCreated:
    """Yeni av raporu kaydeder. Rapor, ilgili meranın topluluk sinyallerine ve canlı akışa düşer."""
    if catalog.get_spot(data.spot_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Mera bulunamadı: {data.spot_id}")
    report = report_service.create_report(session, data, identity)
    return ReportCreated(
        id=report.id,
        spot_id=report.spot_id,
        species=data.species,
        identity_type=identity.type,
        timestamp=report.timestamp,
    )


@router.get(
    "/user",
    response_model=UserReportsResponse,
    summary="Raporlarım",
    responses=RESPONSES_401,
)
def list_my_reports(
    identity: RequiredIdentityDep,
    session: SessionDep,
    catalog: CatalogDep,
    limit: Annotated[int, Query(ge=1, le=100, description="Sayfa boyutu")] = 50,
    offset: Annotated[int, Query(ge=0, description="Atlanacak kayıt sayısı")] = 0,
) -> UserReportsResponse:
    """Oturumdaki kullanıcının ya da misafirin raporları (yeniden eskiye, sayfalı)."""
    rows, total = report_service.list_reports_for_identity(session, identity, limit=limit, offset=offset)
    names = catalog.spot_names
    return UserReportsResponse(
        user_id=identity.id,
        identity_type=identity.type,
        display_name=identity.display_name,
        reports=[_to_out(r, names) for r in rows],
        total_count=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/user/stats",
    response_model=UserStats,
    summary="Av günlüğü istatistiklerim",
    responses=RESPONSES_401,
)
def my_report_stats(identity: RequiredIdentityDep, session: SessionDep, catalog: CatalogDep) -> UserStats:
    """Kişinin tüm raporlarının özeti: toplamlar, tür ve teknik dağılımı, en çok gittiği meralar."""
    return UserStats.model_validate(report_service.user_stats(session, identity, catalog.spot_names))


@router.get(
    "/spot/{spot_id}",
    response_model=SpotReportsAggregate | SpotReportsOwn,
    summary="Mera raporları",
    responses=RESPONSES_404,
)
def spot_reports(
    spot: ValidSpotDep,
    identity: IdentityDep,
    session: SessionDep,
    catalog: CatalogDep,
) -> SpotReportsAggregate | SpotReportsOwn:
    """Anonim istek → son 24 saatin **özet** sayıları (kişisel veri yok).
    Kimlikli istek → kişinin bu meradaki **kendi** raporları."""
    if identity is None:
        summary = report_service.aggregate_spot_reports(session, spot.id)
        return SpotReportsAggregate(
            spot_id=spot.id,
            spot_name=spot.name,
            total_reports=summary["totalReports"],
            species_counts=summary["speciesCounts"],
            technique_counts=summary["techniqueCounts"],
        )

    rows, total = report_service.list_reports_for_identity(session, identity, spot_id=spot.id, limit=50)
    names = catalog.spot_names
    return SpotReportsOwn(
        spot_id=spot.id,
        spot_name=spot.name,
        identity_type=identity.type,
        display_name=identity.display_name,
        reports=[_to_out(r, names) for r in rows],
        total_count=total,
    )


@router.get(
    "/live",
    response_class=EventSourceResponse,
    summary="Canlı rapor akışı (SSE)",
    responses={200: {"description": "`text/event-stream` — her yeni rapor bir `report` olayıdır"}},
)
async def live_reports(
    request: Request,
    settings: SettingsDep,
    catalog: CatalogDep,
    last_event_id: Annotated[
        str | None, Header(alias="Last-Event-ID", max_length=64, description="Tarayıcı yeniden bağlanırken gönderir")
    ] = None,
) -> AsyncIterator[ServerSentEvent]:
    """Server-Sent Events ile yeni av raporlarını anlık yayınlar (anonim: kişi bilgisi yok).

    Tarayıcıda: `new EventSource("/api/v1/reports/live")` ve `report` olayını dinleyin.
    Bağlantı birkaç dakikada bir kapanır; tarayıcı `Last-Event-ID` ile kaldığı yerden devam eder.
    """
    engine = request.app.state.engine
    names = catalog.spot_names

    def initial_cursor() -> tuple[object, list[CatchReport]]:
        with Session(engine) as session:
            resume = session.get(CatchReport, last_event_id) if last_event_id else None
            since = resume.created_at if resume else utcnow() - LIVE_BACKLOG
            backlog = list(report_service.reports_created_after(session, since, limit=20))
            return since, backlog

    def fetch_after(since: object) -> list[CatchReport]:
        with Session(engine) as session:
            return list(report_service.reports_created_after(session, since, limit=50))  # type: ignore[arg-type]

    def to_event(report: CatchReport) -> ServerSentEvent:
        payload = LiveReportEvent(
            id=report.id,
            spot_id=report.spot_id,
            spot_name_tr=names.get(report.spot_id, report.spot_id),
            species=report.species,  # type: ignore[arg-type]
            quantity=report.quantity,
            avg_size=report.avg_size,
            technique=report.technique,  # type: ignore[arg-type]
            timestamp=report.timestamp,
        )
        return ServerSentEvent(data=payload.model_dump(mode="json", by_alias=True), event="report", id=report.id)

    cursor, backlog = await run_in_threadpool(initial_cursor)
    yield ServerSentEvent(event="ready", data={"backlog": len(backlog)}, retry=3000)
    for report in backlog:
        yield to_event(report)
        cursor = report.created_at

    deadline = anyio.current_time() + settings.live_max_seconds
    while anyio.current_time() < deadline:
        if await request.is_disconnected():
            return
        await anyio.sleep(settings.live_poll_seconds)
        for report in await run_in_threadpool(fetch_after, cursor):
            yield to_event(report)
            cursor = report.created_at


@router.get(
    "/{report_id}",
    response_model=ReportOut,
    summary="Rapor ayrıntısı",
    responses={**RESPONSES_401, **RESPONSES_404},
)
def get_report(report_id: str, identity: RequiredIdentityDep, session: SessionDep, catalog: CatalogDep) -> ReportOut:
    """Yalnızca sahibi görebilir; başkasının raporu için de 404 döner (varlığı sızdırılmaz)."""
    report = report_service.get_owned_report(session, report_id, identity)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rapor bulunamadı.")
    return _to_out(report, catalog.spot_names)


@router.patch(
    "/{report_id}",
    response_model=ReportOut,
    summary="Raporu güncelle",
    responses={**RESPONSES_401, **RESPONSES_404},
)
def update_report(
    report_id: str,
    patch: ReportUpdate,
    identity: RequiredIdentityDep,
    session: SessionDep,
    catalog: CatalogDep,
) -> ReportOut:
    """Kısmi güncelleme: yalnızca gönderilen alanlar değişir."""
    report = report_service.get_owned_report(session, report_id, identity)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rapor bulunamadı.")
    report = report_service.update_report(session, report, patch)
    return _to_out(report, catalog.spot_names)


@router.delete(
    "/{report_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Raporu sil",
    responses={**RESPONSES_401, **RESPONSES_404},
)
def delete_report(report_id: str, identity: RequiredIdentityDep, session: SessionDep) -> None:
    """Raporu kalıcı olarak siler."""
    report = report_service.get_owned_report(session, report_id, identity)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rapor bulunamadı.")
    report_service.delete_report(session, report)
