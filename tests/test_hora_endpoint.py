from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_hora_evaluate_endpoint_returns_payload():
    response = client.post(
        "/api/muhurat/hora-evaluate",
        json={
            "datetime_local": "2026-08-01T10:30:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "urgent work",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "current_hora" in body
    assert body["current_hora"]["planet"] in {
        "Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon",
    }
    assert body["recommended_planet"] == "Mercury"
    assert all(entry["planet"] == "Mercury" for entry in body["upcoming_favorable_horas"])


def test_hora_evaluate_monday_first_hora_is_moon():
    # Doc guidance: "somvar ko phela hora hamesha moon ka hota hai" (Monday's
    # first hora is always Moon's). 2026-08-03 is a Monday.
    response = client.post(
        "/api/muhurat/hora-evaluate",
        json={
            "datetime_local": "2026-08-03T00:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "general",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["weekday_lord"] == "Moon"
