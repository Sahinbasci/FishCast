"""Report persistence and aggregation helpers.

Firestore is used when available. SQLite provides a durable local fallback so
reporting, community signals, and "my catches" continue to work without any
cloud configuration.
"""

from __future__ import annotations

import logging
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import unquote

logger = logging.getLogger(__name__)

_LOCAL_CONN: sqlite3.Connection | None = None
_LOCAL_DB_PATH: str | None = None
_LOCAL_LOCK = threading.Lock()

TECHNIQUE_NAMES_TR = {
    "capari": "Çapari",
    "kursun_arkasi": "Kurşun Arkası",
    "spin": "Spin",
    "lrf": "LRF",
    "surf": "Surf",
    "yemli_dip": "Yemli Dip",
    "shore_jig": "Shore Jig",
}


def _default_local_path() -> str:
    if os.getenv("PYTEST_CURRENT_TEST"):
        return ":memory:"

    custom_path = os.getenv("LOCAL_REPORTS_DB_PATH")
    if custom_path:
        return custom_path

    return str(Path(__file__).resolve().parent.parent.parent / ".runtime" / "reports.sqlite3")


def _ensure_local_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (
            id TEXT PRIMARY KEY,
            identity_type TEXT NOT NULL,
            user_id TEXT NOT NULL,
            display_name TEXT,
            spot_id TEXT NOT NULL,
            species TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            avg_size TEXT NOT NULL,
            technique TEXT NOT NULL,
            bait TEXT,
            notes TEXT,
            photo_url TEXT,
            timestamp TEXT NOT NULL,
            created_at TEXT NOT NULL,
            verified INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_reports_user_time "
        "ON reports(user_id, timestamp DESC)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_reports_spot_time "
        "ON reports(spot_id, timestamp DESC)"
    )
    conn.commit()


def initialize_report_store(db_path: str | None = None, reset: bool = False) -> str:
    """Initialize the local SQLite fallback store."""
    global _LOCAL_CONN, _LOCAL_DB_PATH

    resolved_path = db_path or _default_local_path()

    with _LOCAL_LOCK:
        needs_reopen = (
            _LOCAL_CONN is None
            or _LOCAL_DB_PATH != resolved_path
            or reset
        )

        if not needs_reopen:
            return resolved_path

        if _LOCAL_CONN is not None:
            try:
                _LOCAL_CONN.close()
            except sqlite3.Error:
                logger.warning("Yerel rapor veritabani kapatilamadi", exc_info=True)
            finally:
                _LOCAL_CONN = None

        if resolved_path != ":memory:":
            Path(resolved_path).parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(resolved_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        if resolved_path != ":memory:":
            conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        _ensure_local_schema(conn)

        if reset:
            conn.execute("DELETE FROM reports")
            conn.commit()

        _LOCAL_CONN = conn
        _LOCAL_DB_PATH = resolved_path

    logger.info("Yerel rapor deposu hazir: %s", resolved_path)
    return resolved_path


def close_report_store() -> None:
    """Close the local SQLite store if it is open."""
    global _LOCAL_CONN, _LOCAL_DB_PATH

    with _LOCAL_LOCK:
        if _LOCAL_CONN is None:
            return
        try:
            _LOCAL_CONN.close()
        except sqlite3.Error:
            logger.warning("Yerel rapor veritabani kapatilamadi", exc_info=True)
        finally:
            _LOCAL_CONN = None
            _LOCAL_DB_PATH = None


def _get_local_conn() -> sqlite3.Connection:
    if _LOCAL_CONN is None:
        initialize_report_store()
    assert _LOCAL_CONN is not None
    return _LOCAL_CONN


def build_identity(
    auth_user: Optional[dict[str, Any]],
    guest_id: Optional[str] = None,
    guest_name: Optional[str] = None,
) -> Optional[dict[str, str]]:
    """Resolve the acting identity from Firebase auth or guest headers."""
    if auth_user is not None:
        display_name = (
            auth_user.get("name")
            or auth_user.get("displayName")
            or auth_user.get("email")
            or "Kullanıcı"
        )
        return {
            "id": str(auth_user["uid"]),
            "type": "firebase",
            "displayName": str(display_name)[:80],
        }

    if guest_id and guest_id.strip():
        safe_id = guest_id.strip()[:64]
        decoded_name = unquote(guest_name) if guest_name else "Misafir Balıkçı"
        safe_name = decoded_name.strip()[:80] or "Misafir Balıkçı"
        return {
            "id": safe_id,
            "type": "guest",
            "displayName": safe_name,
        }

    return None


def _serialize_timestamp(value: Any) -> str:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _to_report_payload(record: dict[str, Any]) -> dict[str, Any]:
    payload = dict(record)
    payload["timestamp"] = _serialize_timestamp(payload.get("timestamp"))
    payload["createdAt"] = _serialize_timestamp(payload.get("createdAt"))
    payload["verified"] = bool(payload.get("verified", False))
    return payload


def _row_to_report(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "userId": row["user_id"],
        "identityType": row["identity_type"],
        "displayName": row["display_name"],
        "spotId": row["spot_id"],
        "species": row["species"],
        "quantity": row["quantity"],
        "avgSize": row["avg_size"],
        "technique": row["technique"],
        "bait": row["bait"],
        "notes": row["notes"],
        "photoUrl": row["photo_url"],
        "timestamp": row["timestamp"],
        "createdAt": row["created_at"],
        "verified": bool(row["verified"]),
    }


def save_report(record: dict[str, Any], db: Any = None) -> str:
    """Persist a report document using Firestore or local SQLite fallback."""
    payload = _to_report_payload(record)
    report_id = payload.get("id") or f"local_{uuid.uuid4().hex}"
    payload["id"] = report_id

    if db is not None:
        try:
            doc_ref = db.collection("reports").document(report_id)
            fire_payload = dict(record)
            fire_payload["id"] = report_id
            doc_ref.set(fire_payload)
            return report_id
        except Exception:
            logger.warning("Firestore rapor yazimi basarisiz, yerel depoya dusuluyor", exc_info=True)

    conn = _get_local_conn()
    with _LOCAL_LOCK:
        conn.execute(
            """
            INSERT OR REPLACE INTO reports (
                id, identity_type, user_id, display_name, spot_id, species,
                quantity, avg_size, technique, bait, notes, photo_url,
                timestamp, created_at, verified
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report_id,
                payload.get("identityType", "guest"),
                payload["userId"],
                payload.get("displayName"),
                payload["spotId"],
                payload["species"],
                int(payload["quantity"]),
                payload["avgSize"],
                payload["technique"],
                payload.get("bait"),
                payload.get("notes"),
                payload.get("photoUrl"),
                payload["timestamp"],
                payload["createdAt"],
                1 if payload.get("verified") else 0,
            ),
        )
        conn.commit()

    return report_id


def list_reports_for_identity(
    identity_id: str,
    identity_type: str,
    db: Any = None,
    *,
    spot_id: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Return the latest reports for a user or guest identity."""
    if db is not None:
        try:
            query = db.collection("reports").where("userId", "==", identity_id)
            if spot_id:
                query = query.where("spotId", "==", spot_id)
            docs = query.order_by("timestamp", direction="DESCENDING").limit(limit).stream()
            reports = []
            for doc in docs:
                data = doc.to_dict()
                data.setdefault("identityType", identity_type)
                reports.append(_to_report_payload(data))
            return reports
        except Exception:
            logger.warning("Firestore rapor okuma basarisiz, yerel depoya dusuluyor", exc_info=True)

    conn = _get_local_conn()
    sql = (
        "SELECT * FROM reports WHERE user_id = ? AND identity_type = ? "
    )
    params: list[Any] = [identity_id, identity_type]
    if spot_id:
        sql += "AND spot_id = ? "
        params.append(spot_id)
    sql += "ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)

    with _LOCAL_LOCK:
        rows = conn.execute(sql, params).fetchall()

    return [_row_to_report(row) for row in rows]


def _summarize_rows(spot_id: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    species_counts: dict[str, int] = {}
    technique_counts: dict[str, int] = {}
    natural_reports = 0

    for report in rows:
        species = report.get("species", "unknown")
        quantity = int(report.get("quantity") or 1)
        technique = report.get("technique", "unknown")
        bait = report.get("bait")

        species_counts[species] = species_counts.get(species, 0) + quantity
        technique_counts[technique] = technique_counts.get(technique, 0) + 1

        if bait or technique == "yemli_dip":
            natural_reports += 1

    total_reports = len(rows)
    natural_bait_bias = total_reports > 0 and natural_reports >= max(1, round(total_reports * 0.45))

    notes: list[str] = []
    if total_reports > 0:
        notes.append(f"Son 24 saatte {total_reports} topluluk raporu geldi.")
        if technique_counts:
            top_technique = max(
                technique_counts.items(),
                key=lambda item: (item[1], item[0]),
            )[0]
            notes.append(
                f"En çok sinyal {TECHNIQUE_NAMES_TR.get(top_technique, top_technique)} ile üretildi."
            )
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


def aggregate_spot_reports(
    spot_id: str,
    db: Any = None,
    *,
    hours: int = 24,
) -> dict[str, Any]:
    """Aggregate the latest reports for a spot."""
    cutoff = datetime.now(tz=timezone.utc) - timedelta(hours=hours)

    if db is not None:
        try:
            docs = (
                db.collection("reports")
                .where("spotId", "==", spot_id)
                .where("timestamp", ">=", cutoff)
                .stream()
            )
            rows = [_to_report_payload(doc.to_dict()) for doc in docs]
            return _summarize_rows(spot_id, rows)
        except Exception:
            logger.warning("Firestore spot aggregate basarisiz, yerel depoya dusuluyor", exc_info=True)

    conn = _get_local_conn()
    with _LOCAL_LOCK:
        rows = conn.execute(
            "SELECT * FROM reports WHERE spot_id = ? AND timestamp >= ? ORDER BY timestamp DESC",
            (spot_id, cutoff.isoformat()),
        ).fetchall()

    return _summarize_rows(spot_id, [_row_to_report(row) for row in rows])


def get_report_signals_map(
    spot_ids: list[str],
    db: Any = None,
    *,
    hours: int = 24,
) -> dict[str, dict[str, Any]]:
    """Build report signal summaries for a batch of spots."""
    return {
        spot_id: aggregate_spot_reports(spot_id, db=db, hours=hours)
        for spot_id in spot_ids
    }
