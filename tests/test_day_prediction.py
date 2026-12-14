"""How is my day: the three personal methods and their combined verdict."""

from fastapi.testclient import TestClient

import day_prediction as dp
import main

client = TestClient(main.app)

DELHI = {"place": "New Delhi", "latitude": 28.6139, "longitude": 77.2090, "timezone_offset_hours": 5.5}
BIRTH = {"birth_datetime_local": "1986-11-16T10:45:00", "birth_place": "Jammu", "birth_latitude": 32.7266,
         "birth_longitude": 74.857, "birth_timezone_offset_hours": 5.5}


def test_uses_correct_birth_and_today_nakshatra_in_all_methods():
    d = client.post("/api/day-prediction", json={**DELHI, **BIRTH, "datetime_local": "2026-12-14T09:00:00"}).json()
    # Moon 26.66 deg Aries at birth = Bharani; 09:00 IST on 14 Dec 2026 = Shravana (not Dhanishta, the UTC reading)
    assert d["birth_nakshatra"] == "Bharani"
    assert d["today"]["moon_nakshatra"] == "Shravana"
    for m in d["methods"]:
        assert m["details"]["birth_nakshatra"] == "Bharani"
        assert m["details"]["current_moon_nakshatra"] == "Shravana"


def test_sample_day_outcomes_and_verdict():
    d = client.post("/api/day-prediction", json={**DELHI, **BIRTH, "datetime_local": "2026-12-14T09:00:00"}).json()
    by = {m["key"]: m for m in d["methods"]}
    assert (by["method1"]["number"], by["method1"]["outlook"]) == (4, "favourable")
    assert (by["method2"]["number"], by["method2"]["outlook"]) == (9, "unfavourable")
    assert by["method3"]["tara_name"] == "Vipat Tara" and by["method3"]["outlook"] == "unfavourable"
    assert (d["verdict"], d["favourable_count"], d["unfavourable_count"]) == ("careful", 1, 2)
    assert d["agreeing_methods"] == ["method2", "method3"]


def test_birth_nakshatra_only_is_enough():
    r = client.post("/api/day-prediction", json={**DELHI, "birth_nakshatra": "Rohini", "datetime_local": "2026-12-14T09:00:00"})
    assert r.status_code == 200 and r.json()["birth_nakshatra"] == "Rohini"


def test_birth_required():
    assert client.post("/api/day-prediction", json={**DELHI}).status_code == 400


def test_verdict_rules():
    assert dp._verdict(3, 0) == "excellent"
    assert dp._verdict(2, 1) == "good"
    assert dp._verdict(2, 0) == "good"          # Janma Tara (neutral) + two favourable
    assert dp._verdict(1, 1) == "mixed"
    assert dp._verdict(1, 2) == "careful"
    assert dp._verdict(0, 3) == "difficult"


def test_outlook_tables():
    assert [dp._number_outlook(n) for n in range(1, 10)] == [
        "unfavourable", "favourable", "unfavourable", "favourable", "favourable",
        "unfavourable", "unfavourable", "unfavourable", "unfavourable"]
    assert dp._tara_outlook("Very Auspicious (Wealth, Prosperity, Success)") == "favourable"
    assert dp._tara_outlook("Auspicious (Cooperation, Pleasant Relations)") == "favourable"
    assert dp._tara_outlook("Very Inauspicious (Death-like suffering, Heavy Crisis)") == "unfavourable"
    assert dp._tara_outlook("Medium / Mixed (Physical Health)") == "neutral"


def test_result_8_is_worded_gently():
    details = {"result_number": 8}
    shown = dp._shown({"result": "Death, fear, loss, major issue."}, details)
    assert "death" not in shown.lower()
    assert details["original_result"].startswith("Death")


def test_my_day_card_never_says_death():
    import my_day
    assert all("death" not in v.lower() for v in my_day.METHOD1_RESULTS.values())
    assert all("death" not in v.lower() for v in my_day.METHOD2_RESULTS.values())
