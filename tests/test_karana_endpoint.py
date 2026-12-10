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


def test_karana_vishti_follows_badra_lok_and_mukh_rules_across_a_lunar_month():
    # Session 8: Badra (Vishti) is rejected in Mrityu lok or in Badra Mukh; in
    # Swarga/Patala lok it is only a caution. Sweep a lunar month (each movable
    # karana occurs 8x/month) and check the rule on whichever instants land there.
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
            badra = body["badra"]
            moon_rashi = body["panchang"]["moon_rashi_1_12"]
            expected_lok = {4: "Mrityu", 5: "Mrityu", 11: "Mrityu", 12: "Mrityu",
                            6: "Patala", 7: "Patala", 9: "Patala", 10: "Patala"}.get(moon_rashi, "Swarga")
            assert badra["lok"] == expected_lok
            ids = {r["rule_id"] for r in body["reasons"]}
            if badra["lok"] == "Mrityu" or badra["in_mukh"]:
                assert body["verdict"] == "reject"
                assert ids & {"BADRA_MRITYU_LOK", "BADRA_MUKH"}
            else:
                assert body["verdict"] != "reject"
                assert any(w["rule_id"] == "BADRA_OTHER_LOK" for w in body["warnings"])

    assert seen_vishti, "expected at least one Vishti karana occurrence within a 30-day sweep"
