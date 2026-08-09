from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_panchang_snapshot_endpoint_returns_all_five_angas():
    response = client.post(
        "/api/muhurat/panchang-snapshot",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "mode": "exact_time",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert 1 <= body["tithi_1_30"] <= 30
    assert 1 <= body["vara_1_7"] <= 7
    assert 1 <= body["nakshatra_1_27"] <= 27
    assert 1 <= body["yoga_1_27"] <= 27
    assert 1 <= body["karana_1_11"] <= 11
    assert 1 <= body["sukshma_tithi_1_15"] <= 15
    assert 1 <= body["moon_rashi_1_12"] <= 12
    assert body["location_source"] == "explicit_coordinates_and_timezone"


def test_panchang_snapshot_place_only_uses_legacy_city_table_offline():
    response = client.post(
        "/api/muhurat/panchang-snapshot",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "mode": "exact_time",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["location_source"] == "legacy_city_table"
    assert body["latitude"] == 19.076
    assert body["longitude"] == 72.8777


def test_tithi_evaluate_endpoint_returns_payload():
    response = client.post(
        "/api/muhurat/tithi-evaluate",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "general",
            "mode": "exact_time",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "verdict" in body
    assert "panchang" in body


def test_nakshatra_evaluate_with_birth_nakshatra_includes_tara_bala():
    response = client.post(
        "/api/muhurat/nakshatra-evaluate",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "general",
            "mode": "exact_time",
            "birth_nakshatra": "Ashwini",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["tara_bala"] is not None
    assert body["tara_bala"]["birth_nakshatra"] == "Ashwini"
    assert body["tara_bala"]["tara_name"]


def test_nakshatra_evaluate_endpoint_returns_payload():
    response = client.post(
        "/api/muhurat/nakshatra-evaluate",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "general",
            "mode": "exact_time",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "verdict" in body
    assert "panchang" in body


def test_vara_evaluate_endpoint_returns_payload():
    response = client.post(
        "/api/muhurat/vara-evaluate",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "general",
            "mode": "exact_time",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "verdict" in body
    assert "panchang" in body


def test_yoga_evaluate_endpoint_returns_payload():
    response = client.post(
        "/api/muhurat/yoga-evaluate",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "general",
            "mode": "exact_time",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "verdict" in body
    assert "panchang" in body
    assert "yoga" in body


def test_panchang_no_mode_invalid_birth_datetime_returns_engine_message_not_422():
    response = client.post(
        "/api/panchang",
        json={
            "birth_date": "1986-11-116 10:45 ",
            "birth_nakshatra": "",
            "birth_place": "Jammu",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "today_date": "2026-08-02T12:00:00",
            "use_birth_nak": "No",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "result" in body
    assert "Please provide a valid Date of Birth" in body["result"]
    assert body["details"] is None
