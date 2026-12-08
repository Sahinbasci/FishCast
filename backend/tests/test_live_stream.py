"""SSE canlı rapor akışı (`GET /reports/live`)."""

from __future__ import annotations

import json

import pytest

from tests.conftest import GUEST_HEADERS, REPORT_PAYLOAD


def _events(raw: str) -> list[dict[str, str]]:
    """`text/event-stream` gövdesini olay sözlüklerine ayırır."""
    events = []
    for block in raw.strip().split("\n\n"):
        event: dict[str, str] = {}
        for line in block.splitlines():
            if line.startswith(":") or ":" not in line:
                continue
            key, _, value = line.partition(":")
            event[key] = value.removeprefix(" ")
        if event:
            events.append(event)
    return events


@pytest.fixture
def live_client(make_client):
    """Akışın test içinde kısa sürede bitmesi için kısa ömürlü bağlantı."""
    return make_client(live_poll_seconds=0.02, live_max_seconds=0.15)


def _read_stream(client, headers=None) -> tuple[str, str]:
    with client.stream("GET", "/api/v1/reports/live", headers=headers or {}) as resp:
        assert resp.status_code == 200
        return resp.headers["content-type"], resp.read().decode()


def test_stream_starts_with_ready_event(live_client):
    content_type, raw = _read_stream(live_client)
    assert content_type.startswith("text/event-stream")
    events = _events(raw)
    assert events[0]["event"] == "ready"
    assert json.loads(events[0]["data"]) == {"backlog": 0}
    assert events[0]["retry"] == "3000"


def test_backlog_reports_are_streamed_anonymously(live_client):
    for species in ("istavrit", "lufer"):
        live_client.post("/api/v1/reports", json={**REPORT_PAYLOAD, "species": species}, headers=GUEST_HEADERS)

    events = _events(_read_stream(live_client)[1])
    reports = [e for e in events if e.get("event") == "report"]
    assert [json.loads(e["data"])["species"] for e in reports] == ["istavrit", "lufer"]
    payload = json.loads(reports[0]["data"])
    assert payload["spotNameTR"] == "Tarabya"
    # Kişi bilgisi yayınlanmaz
    assert not {"userId", "displayName", "notes"} & set(payload)
    assert reports[0]["id"] == payload["id"]


def test_last_event_id_resumes_after_that_report(live_client):
    ids = []
    for species in ("istavrit", "cinekop", "palamut"):
        resp = live_client.post("/api/v1/reports", json={**REPORT_PAYLOAD, "species": species}, headers=GUEST_HEADERS)
        ids.append(resp.json()["id"])

    events = _events(_read_stream(live_client, headers={"Last-Event-ID": ids[0]})[1])
    streamed = [e["id"] for e in events if e.get("event") == "report"]
    assert streamed == ids[1:]
