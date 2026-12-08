"""Av raporu iş mantığı (SQLModel).

Eski `report_store.py` (ham sqlite3 + Firestore yedeği) yerine geçer.
Tüm fonksiyonlar senkron'dur; FastAPI bunları thread havuzunda çalıştırır
(`def` endpoint'ler) ya da `run_in_threadpool` ile çağrılırlar.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from urllib.parse import unquote

from sqlalchemy import Integer, cast, func
from sqlmodel import Session, col, select

from app.db import utcnow
from app.models.tables import CatchReport, User
from app.schemas.reports import ReportCreate, ReportUpdate
from app.services.decision import TECHNIQUE_NAME_TR
from app.utils.clock import ISTANBUL_TZ, istanbul_now

GUEST_DEFAULT_NAME = "Misafir Balıkçı"


@dataclass(frozen=True, slots=True)
class Identity:
    """İşlemi yapan kişi: kayıtlı kullanıcı ya da misafir."""

    id: str
    type: Literal["user", "guest"]
    display_name: str
    user_id: int | None = None

    @classmethod
    def from_user(cls, user: User) -> Identity:
        return cls(id=str(user.id), type="user", display_name=user.display_name, user_id=user.id)

    @classmethod
    def from_guest(cls, guest_id: str | None, guest_name: str | None) -> Identity | None:
        """Misafir başlıklarından kimlik üretir; geçerli kimlik yoksa None."""
        if not guest_id or not guest_id.strip():
            return None
        name = unquote(guest_name).strip()[:80] if guest_name else ""
        return cls(id=guest_id.strip()[:64], type="guest", display_name=name or GUEST_DEFAULT_NAME)


def _owner_filter(identity: Identity) -> Any:
    return (col(CatchReport.identity_type) == identity.type) & (col(CatchReport.owner_id) == identity.id)


def create_report(session: Session, data: ReportCreate, identity: Identity) -> CatchReport:
    """Yeni rapor kaydeder."""
    now = utcnow()
    report = CatchReport(
        identity_type=identity.type,
        owner_id=identity.id,
        user_id=identity.user_id,
        display_name=identity.display_name,
        spot_id=data.spot_id,
        species=data.species.value,
        quantity=data.quantity,
        avg_size=data.avg_size,
        technique=data.technique.value,
        bait=data.bait,
        notes=data.notes,
        photo_url=data.photo_url,
        timestamp=now,
        created_at=now,
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return report


def list_reports_for_identity(
    session: Session,
    identity: Identity,
    *,
    spot_id: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[Sequence[CatchReport], int]:
    """Kişinin raporlarını (yeniden eskiye) ve toplam sayısını döner."""
    condition = _owner_filter(identity)
    if spot_id is not None:
        condition = condition & (col(CatchReport.spot_id) == spot_id)
    total = session.exec(select(func.count()).select_from(CatchReport).where(condition)).one()
    rows = session.exec(
        select(CatchReport)
        .where(condition)
        .order_by(col(CatchReport.timestamp).desc(), col(CatchReport.id))
        .offset(offset)
        .limit(limit)
    ).all()
    return rows, total


def get_owned_report(session: Session, report_id: str, identity: Identity) -> CatchReport | None:
    """Rapor bu kişiye aitse döner; değilse None (varlığını da sızdırmaz)."""
    report = session.get(CatchReport, report_id)
    if report is None or report.identity_type != identity.type or report.owner_id != identity.id:
        return None
    return report


def update_report(session: Session, report: CatchReport, patch: ReportUpdate) -> CatchReport:
    """Yalnızca gönderilen alanları günceller."""
    changes = patch.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(report, field, value.value if hasattr(value, "value") else value)
    if changes:
        report.updated_at = utcnow()
        session.add(report)
        session.commit()
        session.refresh(report)
    return report


def delete_report(session: Session, report: CatchReport) -> None:
    """Raporu siler."""
    session.delete(report)
    session.commit()


def summarize_reports(spot_id: str, rows: Iterable[CatchReport]) -> dict[str, Any]:
    """Bir meranın raporlarından anonim topluluk sinyali üretir."""
    species_counts: dict[str, int] = {}
    technique_counts: dict[str, int] = {}
    natural_reports = 0
    total_reports = 0

    for report in rows:
        total_reports += 1
        species_counts[report.species] = species_counts.get(report.species, 0) + report.quantity
        technique_counts[report.technique] = technique_counts.get(report.technique, 0) + 1
        if report.bait or report.technique == "yemli_dip":
            natural_reports += 1

    natural_bait_bias = total_reports > 0 and natural_reports >= max(1, round(total_reports * 0.45))

    notes: list[str] = []
    if total_reports > 0:
        notes.append(f"Son 24 saatte {total_reports} topluluk raporu geldi.")
        top_technique = max(technique_counts.items(), key=lambda item: (item[1], item[0]))[0]
        notes.append(f"En çok sinyal {TECHNIQUE_NAME_TR.get(top_technique, top_technique)} ile üretildi.")
        if natural_bait_bias:
            notes.append("Doğal yemli düzen öne çıkıyor.")

    return {
        "spotId": spot_id,
        "totalReports": total_reports,
        "speciesCounts": species_counts,
        "techniqueCounts": technique_counts,
        "naturalBaitBias": natural_bait_bias,
        "notesTR": notes,
    }


def _recent_reports(session: Session, spot_ids: Sequence[str], hours: int) -> Sequence[CatchReport]:
    cutoff = utcnow() - timedelta(hours=hours)
    return session.exec(
        select(CatchReport).where(
            col(CatchReport.spot_id).in_(spot_ids),
            col(CatchReport.timestamp) >= cutoff,
        )
    ).all()


def aggregate_spot_reports(session: Session, spot_id: str, *, hours: int = 24) -> dict[str, Any]:
    """Tek meranın son `hours` saatlik özeti."""
    return summarize_reports(spot_id, _recent_reports(session, [spot_id], hours))


def get_report_signals_map(
    session: Session, spot_ids: Sequence[str], *, hours: int = 24
) -> dict[str, dict[str, Any]]:
    """Tüm meraların topluluk sinyalleri — tek sorguda (eskiden mera başına 1 sorgu)."""
    grouped: dict[str, list[CatchReport]] = {spot_id: [] for spot_id in spot_ids}
    for report in _recent_reports(session, spot_ids, hours):
        grouped[report.spot_id].append(report)
    return {spot_id: summarize_reports(spot_id, rows) for spot_id, rows in grouped.items()}


def reports_created_after(
    session: Session, after: datetime, *, limit: int = 50
) -> Sequence[CatchReport]:
    """Canlı akış için: `after` anından sonra oluşturulan raporlar (eskiden yeniye)."""
    return session.exec(
        select(CatchReport)
        .where(col(CatchReport.created_at) > after)
        .order_by(col(CatchReport.created_at), col(CatchReport.id))
        .limit(limit)
    ).all()


# --- İstatistikler ---

COMMUNITY_ROW_CAP = 5000


def _top_spots(counts: dict[str, list[int]], spot_names: dict[str, str], limit: int = 5) -> list[dict[str, Any]]:
    ranked = sorted(counts.items(), key=lambda item: (-item[1][0], -item[1][1], item[0]))[:limit]
    return [
        {"spotId": spot_id, "spotNameTR": spot_names.get(spot_id, spot_id), "reports": reports, "fish": fish}
        for spot_id, (reports, fish) in ranked
    ]


def user_stats(session: Session, identity: Identity, spot_names: dict[str, str]) -> dict[str, Any]:
    """Kişinin tüm raporlarının özeti — toplamlar veritabanında hesaplanır."""
    owner = _owner_filter(identity)
    size_cm = cast(func.replace(col(CatchReport.avg_size), "cm", ""), Integer)
    total_reports, total_fish, first_at, last_at = session.exec(
        select(
            func.count(),
            func.coalesce(func.sum(col(CatchReport.quantity)), 0),
            func.min(col(CatchReport.timestamp)),
            func.max(col(CatchReport.timestamp)),
        ).where(owner)
    ).one()
    active_days, largest = session.exec(
        select(
            func.count(func.distinct(func.date(col(CatchReport.timestamp)))),
            func.max(size_cm),
        ).where(owner)
    ).one()

    species = session.exec(
        select(col(CatchReport.species), func.sum(col(CatchReport.quantity))).where(owner).group_by(col(CatchReport.species))
    ).all()
    techniques = session.exec(
        select(col(CatchReport.technique), func.count()).where(owner).group_by(col(CatchReport.technique))
    ).all()
    spots = session.exec(
        select(col(CatchReport.spot_id), func.count(), func.sum(col(CatchReport.quantity)))
        .where(owner)
        .group_by(col(CatchReport.spot_id))
    ).all()

    return {
        "totalReports": total_reports,
        "totalFish": int(total_fish),
        "activeDays": active_days,
        "largestAvgSizeCm": largest,
        "firstReportAt": _as_utc(first_at),
        "lastReportAt": _as_utc(last_at),
        "speciesCounts": {name: int(count) for name, count in species},
        "techniqueCounts": {name: int(count) for name, count in techniques},
        "topSpots": _top_spots({spot: [int(n), int(fish)] for spot, n, fish in spots}, spot_names),
    }


def _as_utc(value: datetime | str | None) -> datetime | None:
    """Toplama (min/max) sonuçları tip dönüştürücüden geçmez; UTC bilgisini elle ekler."""
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def community_stats(session: Session, days: int, spot_names: dict[str, str]) -> dict[str, Any]:
    """Son `days` günün anonim topluluk özeti (günler İstanbul saatine göre)."""
    today = istanbul_now().date()
    start_day = today - timedelta(days=days - 1)
    cutoff = datetime.combine(start_day, datetime.min.time(), tzinfo=ISTANBUL_TZ)
    rows = session.exec(
        select(CatchReport)
        .where(col(CatchReport.timestamp) >= cutoff)
        .order_by(col(CatchReport.timestamp).desc())
        .limit(COMMUNITY_ROW_CAP)
    ).all()

    species: dict[str, int] = {}
    techniques: dict[str, int] = {}
    spots: dict[str, list[int]] = {}
    daily = {(start_day + timedelta(days=i)).isoformat(): [0, 0] for i in range(days)}
    for report in rows:
        species[report.species] = species.get(report.species, 0) + report.quantity
        techniques[report.technique] = techniques.get(report.technique, 0) + 1
        entry = spots.setdefault(report.spot_id, [0, 0])
        entry[0] += 1
        entry[1] += report.quantity
        day = report.timestamp.astimezone(ISTANBUL_TZ).date().isoformat()
        if day in daily:
            daily[day][0] += 1
            daily[day][1] += report.quantity

    return {
        "periodDays": days,
        "totalReports": len(rows),
        "totalFish": sum(r.quantity for r in rows),
        "activeSpots": len(spots),
        "speciesCounts": species,
        "techniqueCounts": techniques,
        "topSpots": _top_spots(spots, spot_names),
        "daily": [{"date": day, "reports": n, "fish": fish} for day, (n, fish) in daily.items()],
    }
