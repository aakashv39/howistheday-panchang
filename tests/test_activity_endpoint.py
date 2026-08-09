from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_activity_evaluate_endpoint_returns_final_verdict():
    response = client.post(
        "/api/muhurat/activity-evaluate",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "marriage",
            "mode": "exact_time",
            "strict_mode": True,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "verdict" in body
    assert "score" in body
    assert "factor_results" in body
    assert body["factor_results"]["yoga"]["status"] == "implemented"
    assert body["factor_results"]["karana"]["status"] == "implemented"
    assert body["tara_bala"] is None


def test_activity_evaluate_without_birth_nakshatra_omits_tara_bala():
    response = client.post(
        "/api/muhurat/activity-evaluate",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "marriage",
            "mode": "exact_time",
            "strict_mode": True,
        },
    )
    assert response.status_code == 200
    assert response.json()["tara_bala"] is None


def test_activity_evaluate_with_birth_nakshatra_includes_tara_bala():
    response = client.post(
        "/api/muhurat/activity-evaluate",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "activity": "marriage",
            "mode": "exact_time",
            "strict_mode": True,
            "birth_nakshatra": "Ashwini",
        },
    )
    assert response.status_code == 200
    body = response.json()
    tara_bala = body["tara_bala"]
    assert tara_bala is not None
    assert tara_bala["birth_nakshatra"] == "Ashwini"
    assert 1 <= tara_bala["navtara_position"] <= 9
    assert tara_bala["tara_name"]
    if not tara_bala["favourable"]:
        assert any(r["rule_id"] == "TARA_BALA_UNFAVOURABLE" for r in body["reason_ids"])
