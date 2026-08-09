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
    assert body["navtara_bal"] is None


def test_activity_evaluate_without_birth_nakshatra_omits_navtara_bal():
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
    assert response.json()["navtara_bal"] is None


def test_activity_evaluate_with_birth_nakshatra_includes_navtara_bal():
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
    navtara = body["navtara_bal"]
    assert navtara is not None
    assert navtara["birth_nakshatra"] == "Ashwini"
    assert 1 <= navtara["navtara_count_1_27"] <= 27
    if navtara["bad_day"]:
        assert any(r["rule_id"] == "NAVTARA_BAL_BAD_DAY" for r in body["reason_ids"])
