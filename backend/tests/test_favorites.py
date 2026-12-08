"""Favori meralar."""

from __future__ import annotations


class TestFavorites:
    def test_requires_login(self, client):
        assert client.get("/api/v1/users/me/favorites").status_code == 401
        assert client.put("/api/v1/users/me/favorites/bebek").status_code == 401

    def test_put_is_idempotent_201_then_200(self, client, auth_headers):
        first = client.put("/api/v1/users/me/favorites/bebek", headers=auth_headers)
        second = client.put("/api/v1/users/me/favorites/bebek", headers=auth_headers)
        assert first.status_code == 201
        assert second.status_code == 200
        assert first.json()["spotName"] == "Bebek"
        assert len(client.get("/api/v1/users/me/favorites", headers=auth_headers).json()) == 1

    def test_list_and_delete(self, client, auth_headers):
        for spot in ("bebek", "tarabya"):
            client.put(f"/api/v1/users/me/favorites/{spot}", headers=auth_headers)
        favorites = client.get("/api/v1/users/me/favorites", headers=auth_headers).json()
        assert {f["spotId"] for f in favorites} == {"bebek", "tarabya"}
        assert all(f["regionId"] in {"avrupa", "anadolu", "city_belt"} for f in favorites)

        assert client.delete("/api/v1/users/me/favorites/bebek", headers=auth_headers).status_code == 204
        assert client.delete("/api/v1/users/me/favorites/bebek", headers=auth_headers).status_code == 404
        remaining = client.get("/api/v1/users/me/favorites", headers=auth_headers).json()
        assert [f["spotId"] for f in remaining] == ["tarabya"]

    def test_unknown_spot_404(self, client, auth_headers):
        resp = client.put("/api/v1/users/me/favorites/atlantis", headers=auth_headers)
        assert resp.status_code == 404
        assert "Mera bulunamadı" in resp.json()["detail"]
