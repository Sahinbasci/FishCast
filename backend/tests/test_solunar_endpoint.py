"""Public solunar endpoint tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_solunar_today_returns_public_payload(client: TestClient):
    """GET /solunar/today should expose array-based solunar data."""
    response = client.get("/api/v1/solunar/today")

    assert response.status_code == 200
    payload = response.json()
    assert payload["timezone"] == "Europe/Istanbul"
    assert isinstance(payload["majorPeriods"], list)
    assert isinstance(payload["minorPeriods"], list)
    assert "moonPhase" in payload
    assert "moonIllumination" in payload
    assert "solunarRating" in payload
