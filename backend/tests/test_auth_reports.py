"""Rapor uçlarının kimlik doğrulama gereksinimleri (JWT).

Eski Firebase testlerinin aynı senaryoları: token yok → 401, geçersiz/süresi
dolmuş/yanlış imzalı token → 401, geçerli token → 201.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt

from tests.conftest import REPORT_PAYLOAD, make_settings


class TestReportAuth:
    def test_post_report_no_auth_returns_401(self, client):
        response = client.post("/api/v1/reports", json=REPORT_PAYLOAD)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"

    def test_post_report_invalid_token_returns_401(self, client):
        response = client.post(
            "/api/v1/reports", json=REPORT_PAYLOAD, headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401

    def test_invalid_token_does_not_fall_back_to_guest(self, client):
        """Bozuk token + misafir başlığı → sessizce misafire düşmez, 401 döner."""
        response = client.post(
            "/api/v1/reports",
            json=REPORT_PAYLOAD,
            headers={"Authorization": "Bearer broken", "X-Guest-Id": "guest_x"},
        )
        assert response.status_code == 401

    def test_get_user_reports_no_auth_returns_401(self, client):
        response = client.get("/api/v1/reports/user")
        assert response.status_code == 401

    def test_post_report_with_valid_auth_succeeds(self, client, auth_headers):
        response = client.post("/api/v1/reports", json=REPORT_PAYLOAD, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["spotId"] == "tarabya"
        assert data["species"] == "istavrit"
        assert data["identityType"] == "user"

    def test_post_report_invalid_spot_returns_404(self, client, auth_headers):
        response = client.post(
            "/api/v1/reports", json={**REPORT_PAYLOAD, "spotId": "nonexistent_spot"}, headers=auth_headers
        )
        assert response.status_code == 404

    def _forge(self, *, secret: str, sub: str = "1", exp_delta: timedelta = timedelta(hours=1)) -> str:
        now = datetime.now(tz=UTC)
        payload = {"sub": sub, "iat": int(now.timestamp()), "exp": int((now + exp_delta).timestamp())}
        return jwt.encode(payload, secret, algorithm="HS256")

    def test_expired_token_returns_401(self, client, auth_headers):
        secret = make_settings().secret_key.get_secret_value()
        token = self._forge(secret=secret, exp_delta=timedelta(seconds=-10))
        response = client.post(
            "/api/v1/reports", json=REPORT_PAYLOAD, headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401

    def test_token_signed_with_wrong_key_returns_401(self, client, auth_headers):
        token = self._forge(secret="attacker-controlled-secret-key-value-123456")
        response = client.post(
            "/api/v1/reports", json=REPORT_PAYLOAD, headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401

    def test_token_for_deleted_user_returns_401(self, client):
        secret = make_settings().secret_key.get_secret_value()
        token = self._forge(secret=secret, sub="9999")
        response = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401
