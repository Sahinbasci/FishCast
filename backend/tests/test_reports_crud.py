"""Rapor CRUD, sahiplik, sayfalama ve doğrulama testleri."""

from __future__ import annotations

from tests.conftest import GUEST_HEADERS, REPORT_PAYLOAD, register_and_login


def _create(client, headers, **overrides):
    resp = client.post("/api/v1/reports", json={**REPORT_PAYLOAD, **overrides}, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


class TestOwnership:
    def test_owner_can_read_report_with_spot_name(self, client, auth_headers):
        report_id = _create(client, auth_headers, notes="  Akıntı iyiydi  ")
        resp = client.get(f"/api/v1/reports/{report_id}", headers=auth_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["spotNameTR"] == "Tarabya"
        assert body["notes"] == "Akıntı iyiydi"  # boşluklar kırpılır
        assert body["timestamp"].endswith(("Z", "+00:00"))  # saat dilimi bilgili UTC

    def test_other_user_gets_404_not_403(self, client, auth_headers):
        """Başkasının raporu için 404: raporun var olduğu bile sızdırılmaz."""
        report_id = _create(client, auth_headers)
        intruder = register_and_login(client, "kotu@example.com")
        assert client.get(f"/api/v1/reports/{report_id}", headers=intruder).status_code == 404
        assert client.patch(f"/api/v1/reports/{report_id}", json={"quantity": 99}, headers=intruder).status_code == 404
        assert client.delete(f"/api/v1/reports/{report_id}", headers=intruder).status_code == 404

    def test_guest_cannot_touch_user_report(self, client, auth_headers):
        report_id = _create(client, auth_headers)
        assert client.delete(f"/api/v1/reports/{report_id}", headers=GUEST_HEADERS).status_code == 404


class TestUpdateDelete:
    def test_partial_update_changes_only_sent_fields(self, client, auth_headers):
        report_id = _create(client, auth_headers, notes="ilk not")
        resp = client.patch(f"/api/v1/reports/{report_id}", json={"quantity": 9}, headers=auth_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["quantity"] == 9
        assert body["notes"] == "ilk not"
        assert body["updatedAt"] is not None

    def test_clearing_notes_is_allowed(self, client, auth_headers):
        report_id = _create(client, auth_headers, notes="silinecek")
        body = client.patch(f"/api/v1/reports/{report_id}", json={"notes": None}, headers=auth_headers).json()
        assert body["notes"] is None

    def test_null_required_field_rejected_422(self, client, auth_headers):
        report_id = _create(client, auth_headers)
        resp = client.patch(f"/api/v1/reports/{report_id}", json={"species": None}, headers=auth_headers)
        assert resp.status_code == 422

    def test_delete_then_404(self, client):
        report_id = _create(client, GUEST_HEADERS)
        assert client.delete(f"/api/v1/reports/{report_id}", headers=GUEST_HEADERS).status_code == 204
        assert client.get(f"/api/v1/reports/{report_id}", headers=GUEST_HEADERS).status_code == 404


class TestListing:
    def test_pagination_with_total_count(self, client, auth_headers):
        for qty in range(1, 6):
            _create(client, auth_headers, quantity=qty)
        page = client.get("/api/v1/reports/user?limit=2&offset=1", headers=auth_headers).json()
        assert page["totalCount"] == 5
        assert page["limit"] == 2 and page["offset"] == 1
        assert len(page["reports"]) == 2
        # yeniden eskiye: son eklenen (qty=5) ilk sırada, offset=1 → 4 ve 3
        assert [r["quantity"] for r in page["reports"]] == [4, 3]

    def test_limit_out_of_range_422(self, client, auth_headers):
        assert client.get("/api/v1/reports/user?limit=1000", headers=auth_headers).status_code == 422

    def test_user_and_guest_histories_are_isolated(self, client, auth_headers):
        _create(client, auth_headers)
        _create(client, GUEST_HEADERS)
        _create(client, GUEST_HEADERS)
        assert client.get("/api/v1/reports/user", headers=auth_headers).json()["totalCount"] == 1
        guest = client.get("/api/v1/reports/user", headers=GUEST_HEADERS).json()
        assert guest["totalCount"] == 2
        assert guest["displayName"] == "Misafir Balıkçı"


class TestValidation:
    def test_http_photo_url_rejected(self, client, auth_headers):
        resp = client.post(
            "/api/v1/reports", json={**REPORT_PAYLOAD, "photoUrl": "http://x.com/a.jpg"}, headers=auth_headers
        )
        assert resp.status_code == 422

    def test_bad_size_format_rejected(self, client, auth_headers):
        resp = client.post("/api/v1/reports", json={**REPORT_PAYLOAD, "avgSize": "20 cm"}, headers=auth_headers)
        assert resp.status_code == 422

    def test_unknown_species_rejected(self, client, auth_headers):
        resp = client.post("/api/v1/reports", json={**REPORT_PAYLOAD, "species": "hamsi"}, headers=auth_headers)
        assert resp.status_code == 422

    def test_report_create_rate_limited(self, make_client):
        client = make_client(rate_limit_enabled=True)
        codes = [client.post("/api/v1/reports", json=REPORT_PAYLOAD, headers=GUEST_HEADERS).status_code for _ in range(21)]
        assert codes[:20] == [201] * 20
        assert codes[20] == 429


class TestCommunitySignals:
    def test_reports_flow_into_decision_signals(self, client):
        for _ in range(3):
            _create(client, GUEST_HEADERS, technique="yemli_dip", bait="midye")
        decision = client.get("/api/v1/decision/today").json()
        signals = {
            r["recommendedSpot"]["spotId"]: r["recommendedSpot"]["reportSignals24h"] for r in decision["regions"]
        }
        if "tarabya" in signals:  # Tarabya bölgenin en iyi merası seçildiyse
            assert signals["tarabya"]["totalReports"] == 3
            assert signals["tarabya"]["naturalBaitBias"] is True
        aggregate = client.get("/api/v1/reports/spot/tarabya").json()
        assert aggregate["techniqueCounts"] == {"yemli_dip": 3}
