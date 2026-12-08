"""Tests for HTTP Cache-Control policy on public API endpoints."""

from __future__ import annotations

import pytest  # noqa: F401  (conftest fixture'ları: client)


class TestHttpCacheHeaders:
    def test_static_reference_data_is_long_cached(self, client):
        response = client.get("/api/v1/spots")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "public, max-age=3600, stale-while-revalidate=86400"

    def test_decision_is_short_cached(self, client):
        response = client.get("/api/v1/decision/today")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "public, max-age=60, stale-while-revalidate=180"

    def test_health_is_not_cached(self, client):
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"

    def test_auth_mutations_are_not_cached(self, client):
        response = client.post(
            "/api/v1/reports",
            json={
                "spotId": "tarabya",
                "species": "istavrit",
                "quantity": 1,
                "avgSize": "12cm",
                "technique": "capari",
                "bait": None,
                "notes": None,
                "photoUrl": None,
            },
        )
        assert response.status_code == 401
        assert response.headers["cache-control"] == "no-store"
