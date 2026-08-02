from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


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
