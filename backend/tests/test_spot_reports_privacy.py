"""Mera raporlarında gizlilik: herkese yalnızca özet, sahibine kendi raporları.

GET /reports/spot/{id}:
- Kimliksiz: totalReports / speciesCounts / techniqueCounts — tekil rapor YOK
- Kimlikli: yalnızca kişinin kendi ham raporları
"""

from __future__ import annotations

from tests.conftest import REPORT_PAYLOAD, register_and_login


def _seed(client):
    """İki farklı kişiden üç rapor oluşturur."""
    alice = register_and_login(client, "alice@example.com")
    bob = {"X-Guest-Id": "guest_bob"}
    client.post("/api/v1/reports", json={**REPORT_PAYLOAD, "quantity": 5}, headers=alice)
    client.post(
        "/api/v1/reports", json={**REPORT_PAYLOAD, "quantity": 3, "technique": "yemli_dip"}, headers=bob
    )
    client.post(
        "/api/v1/reports", json={**REPORT_PAYLOAD, "species": "cinekop", "quantity": 2}, headers=alice
    )
    return alice, bob


class TestSpotReportsPrivacy:
    def test_public_spot_reports_returns_aggregates_only(self, client):
        _seed(client)
        response = client.get("/api/v1/reports/spot/tarabya")

        assert response.status_code == 200
        data = response.json()
        assert data["period"] == "24h"
        assert data["totalReports"] == 3
        assert data["speciesCounts"] == {"istavrit": 8, "cinekop": 2}
        assert data["techniqueCounts"] == {"capari": 2, "yemli_dip": 1}
        # Tekil rapor ya da kişi bilgisi sızmamalı
        assert "reports" not in data
        assert "displayName" not in data

    def test_authed_spot_reports_returns_own_list(self, client):
        alice, _ = _seed(client)
        response = client.get("/api/v1/reports/spot/tarabya", headers=alice)

        assert response.status_code == 200
        data = response.json()
        assert data["totalCount"] == 2
        assert {r["species"] for r in data["reports"]} == {"istavrit", "cinekop"}
        assert all(r["identityType"] == "user" for r in data["reports"])
        assert "speciesCounts" not in data

    def test_guest_sees_only_own_reports(self, client):
        _, bob = _seed(client)
        data = client.get("/api/v1/reports/spot/tarabya", headers=bob).json()
        assert data["totalCount"] == 1
        assert data["reports"][0]["technique"] == "yemli_dip"

    def test_public_spot_reports_invalid_spot_returns_404(self, client):
        response = client.get("/api/v1/reports/spot/nonexistent_spot")
        assert response.status_code == 404

    def test_public_spot_reports_empty_returns_zero_aggregates(self, client):
        data = client.get("/api/v1/reports/spot/tarabya").json()
        assert data["totalReports"] == 0
        assert data["speciesCounts"] == {}
        assert data["techniqueCounts"] == {}
