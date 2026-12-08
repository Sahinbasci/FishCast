"""Kayıt, giriş, profil ve hız sınırı testleri."""

from __future__ import annotations

from tests.conftest import register_and_login


def _register(client, email="yeni@example.com", password="guclu-parola-1", name="Yeni Balıkçı"):
    return client.post(
        "/api/v1/auth/register", json={"email": email, "password": password, "displayName": name}
    )


class TestRegister:
    def test_register_returns_public_user_without_password(self, client):
        resp = _register(client)
        assert resp.status_code == 201
        body = resp.json()
        assert body["email"] == "yeni@example.com"
        assert body["displayName"] == "Yeni Balıkçı"
        assert "id" in body and "createdAt" in body
        assert not any("password" in key.lower() for key in body)

    def test_duplicate_email_is_case_insensitive_409(self, client):
        assert _register(client, email="Ali@Example.com").status_code == 201
        resp = _register(client, email="ali@example.COM")
        assert resp.status_code == 409
        assert "zaten kayıtlı" in resp.json()["detail"]

    def test_short_password_422_with_turkish_summary(self, client):
        resp = _register(client, password="123")
        assert resp.status_code == 422
        body = resp.json()
        assert body["detail"].startswith("İstek doğrulanamadı")
        assert "password" in body["detail"]
        assert isinstance(body["errors"], list) and body["errors"]

    def test_invalid_email_422(self, client):
        assert _register(client, email="not-an-email").status_code == 422


class TestLogin:
    def test_login_returns_bearer_token_usable_on_me(self, client):
        headers = register_and_login(client, "me@example.com")
        me = client.get("/api/v1/users/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == "me@example.com"

    def test_token_response_follows_oauth2_spec(self, client):
        _register(client)
        resp = client.post("/api/v1/auth/token", data={"username": "yeni@example.com", "password": "guclu-parola-1"})
        body = resp.json()
        assert body["token_type"] == "bearer"
        assert body["expires_in"] > 0
        assert body["access_token"].count(".") == 2  # JWT

    def test_login_email_is_case_insensitive(self, client):
        _register(client)
        resp = client.post("/api/v1/auth/token", data={"username": " YENI@example.com ", "password": "guclu-parola-1"})
        assert resp.status_code == 200

    def test_wrong_password_401(self, client):
        _register(client)
        resp = client.post("/api/v1/auth/token", data={"username": "yeni@example.com", "password": "yanlis-parola"})
        assert resp.status_code == 401
        assert resp.headers["www-authenticate"] == "Bearer"

    def test_unknown_email_401_same_message(self, client):
        _register(client)
        wrong_pw = client.post("/api/v1/auth/token", data={"username": "yeni@example.com", "password": "x" * 10})
        unknown = client.post("/api/v1/auth/token", data={"username": "yok@example.com", "password": "x" * 10})
        assert unknown.status_code == 401
        assert unknown.json() == wrong_pw.json()  # e-postanın kayıtlı olup olmadığı sızmaz

    def test_me_without_token_401(self, client):
        assert client.get("/api/v1/users/me").status_code == 401


class TestProfileUpdate:
    def test_update_display_name(self, client, auth_headers):
        resp = client.patch("/api/v1/users/me", json={"displayName": "  Boğaz   Kurdu "}, headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["displayName"] == "Boğaz Kurdu"

    def test_password_change_requires_current_password(self, client, auth_headers):
        resp = client.patch("/api/v1/users/me", json={"newPassword": "yeni-parola-456"}, headers=auth_headers)
        assert resp.status_code == 400
        resp = client.patch(
            "/api/v1/users/me",
            json={"currentPassword": "yanlis", "newPassword": "yeni-parola-456"},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_password_change_then_login_with_new_password(self, client, auth_headers):
        resp = client.patch(
            "/api/v1/users/me",
            json={"currentPassword": "gizli-parola-123", "newPassword": "yeni-parola-456"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        old = client.post("/api/v1/auth/token", data={"username": "balikci@example.com", "password": "gizli-parola-123"})
        new = client.post("/api/v1/auth/token", data={"username": "balikci@example.com", "password": "yeni-parola-456"})
        assert old.status_code == 401
        assert new.status_code == 200


class TestRateLimit:
    def test_login_rate_limited_with_retry_after(self, make_client):
        client = make_client(rate_limit_enabled=True)
        statuses = [
            client.post("/api/v1/auth/token", data={"username": "a@example.com", "password": "yanlis-parola"}).status_code
            for _ in range(11)
        ]
        assert statuses[:10] == [401] * 10
        assert statuses[10] == 429
        limited = client.post("/api/v1/auth/token", data={"username": "a@example.com", "password": "x" * 8})
        assert limited.status_code == 429
        assert int(limited.headers["retry-after"]) >= 1
        assert "saniye sonra" in limited.json()["detail"]

    def test_rate_limits_are_scoped_per_endpoint(self, make_client):
        client = make_client(rate_limit_enabled=True)
        for _ in range(11):
            client.post("/api/v1/auth/token", data={"username": "a@example.com", "password": "yanlis-parola"})
        # Giriş sınırı dolsa da kayıt ucu etkilenmez
        assert _register(client).status_code == 201


class TestAccountDeletion:
    def test_delete_me_removes_user_reports_and_favorites(self, client, auth_headers):
        client.put("/api/v1/users/me/favorites/bebek", headers=auth_headers)
        client.post(
            "/api/v1/reports",
            json={"spotId": "tarabya", "species": "istavrit", "quantity": 3, "avgSize": "15cm", "technique": "lrf"},
            headers=auth_headers,
        )
        assert client.delete("/api/v1/users/me", headers=auth_headers).status_code == 204
        # Token artık geçersiz, raporlar topluluk özetinden de silindi
        assert client.get("/api/v1/users/me", headers=auth_headers).status_code == 401
        assert client.get("/api/v1/reports/spot/tarabya").json()["totalReports"] == 0
        # Aynı e-postayla yeniden kayıt olunabilir
        assert register_and_login(client)
