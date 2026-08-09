from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_karana_evaluate_endpoint_returns_payload():
    response = client.post(
        "/api/muhurat/karana-evaluate",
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
    assert "karana" in body
    assert 1 <= body["karana"]["index_1_11"] <= 11


def test_karana_vishti_is_always_hard_rejected_across_a_lunar_month():
    # Rather than guessing a fixture date that happens to land in Vishti karana,
    # sweep a full lunar cycle (~30 days) and check the invariant on whichever
    # days actually land there: Vishti must always hard-reject, and the sweep
    # should encounter it at least once (each movable karana occurs 8x/month).
    seen_vishti = False
    for day in range(1, 31):
        response = client.post(
            "/api/muhurat/karana-evaluate",
            json={
                "datetime_local": f"2026-08-{day:02d}T10:30:00",
                "place": "Mumbai",
                "latitude": 19.076,
                "longitude": 72.8777,
                "timezone_offset_hours": 5.5,
                "activity": "marriage",
                "mode": "exact_time",
            },
        )
        assert response.status_code == 200
        body = response.json()
        if body["karana"]["name"] == "Vishti":
            seen_vishti = True
            assert body["verdict"] == "reject"
            assert any(r["rule_id"] == "KARANA_VISHTI_REJECT" for r in body["reasons"])

    assert seen_vishti, "expected at least one Vishti karana occurrence within a 30-day sweep"
