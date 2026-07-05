"""Guest report flow tests for local fallback persistence."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create test client with Firebase initialization disabled."""
    with patch("app.services.firebase.initialize_firebase"):
        from app.main import app
        with TestClient(app) as c:
            yield c


def test_guest_can_create_report_and_read_own_history(client: TestClient):
    """Guest mode should allow submit + own history without Firebase."""
    headers = {
        "X-Guest-Id": "guest_demo_001",
        "X-Guest-Name": "Misafir%20Bal%C4%B1k%C3%A7%C4%B1",
    }

    create_response = client.post(
        "/api/v1/reports",
        headers=headers,
        json={
            "spotId": "tarabya",
            "species": "istavrit",
            "quantity": 4,
            "avgSize": "18cm",
            "technique": "capari",
            "notes": "Sabah akışında kısa seri aldı.",
        },
    )

    assert create_response.status_code == 201
    assert create_response.json()["identityType"] == "guest"

    history_response = client.get("/api/v1/reports/user", headers=headers)
    assert history_response.status_code == 200
    payload = history_response.json()
    assert payload["identityType"] == "guest"
    assert payload["totalCount"] == 1
    assert payload["reports"][0]["spotId"] == "tarabya"


def test_guest_reports_feed_public_spot_aggregate(client: TestClient):
    """Guest reports should still appear in public 24h spot aggregates."""
    headers = {
        "X-Guest-Id": "guest_demo_002",
        "X-Guest-Name": "K%C4%B1y%C4%B1%20Avc%C4%B1s%C4%B1",
    }

    client.post(
        "/api/v1/reports",
        headers=headers,
        json={
            "spotId": "tarabya",
            "species": "cinekop",
            "quantity": 2,
            "avgSize": "15cm",
            "technique": "yemli_dip",
        },
    )

    aggregate_response = client.get("/api/v1/reports/spot/tarabya")
    assert aggregate_response.status_code == 200
    payload = aggregate_response.json()
    assert payload["totalReports"] >= 1
    assert payload["speciesCounts"]["cinekop"] >= 2
    assert payload["techniqueCounts"]["yemli_dip"] >= 1
