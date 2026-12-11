"""Rules added to match 'Panchang and Muhurat.docx' (Sessions 1-9)."""

import datetime

from fastapi.testclient import TestClient

import astro_time
from activity_engine import FACTOR_WEIGHTS, weighted_score
from karana_engine import badra_position
from main import app
from my_day import evaluate_my_day
from nakshatra_engine import chandra_bala_house, evaluate_chandra_bala, nakshatra_gandanta
from tithi_engine import tithi_details, tithi_strength

client = TestClient(app)
DELHI = {"place": "New Delhi", "latitude": 28.6139, "longitude": 77.2090, "timezone_offset_hours": 5.5}


def test_tithi_strength_by_paksha():
    assert tithi_strength("Shukla", 3) == "adham"
    assert tithi_strength("Shukla", 8) == "madhya"
    assert tithi_strength("Shukla", 13) == "uttam"
    assert tithi_strength("Krishna", 3) == "uttam"
    assert tithi_strength("Krishna", 13) == "adham"


def test_tithi_groups():
    assert tithi_details(1, "Shukla")["group"] == "Nanda"
    assert tithi_details(17, "Krishna")["group"] == "Bhadra"  # Krishna Dwitiya
    assert tithi_details(30, "Krishna")["lord"] == "Pitru"


def test_badra_mukh_and_puchh_quarters_match_notes_table():
    # Shukla Chaturthi (tithi 4): mukh in quarter 1 (gati 0-5), puchh at end of quarter 4.
    assert badra_position(4, 2.0, 1)["in_mukh"]
    assert badra_position(4, 28.0, 1)["in_puchh"]
    # Shukla Ashtami: mukh in quarter 2 (gati 7.5-12.5), puchh end of quarter 1 (4.5-7.5).
    assert badra_position(8, 9.0, 1)["in_mukh"]
    assert badra_position(8, 5.0, 1)["in_puchh"]
    # Lok from Moon sign.
    assert badra_position(4, 20.0, 4)["lok"] == "Mrityu"
    assert badra_position(4, 20.0, 1)["lok"] == "Swarga"
    assert badra_position(4, 20.0, 6)["lok"] == "Patala"


def test_nakshatra_gandanta_only_at_junction():
    assert nakshatra_gandanta("Revati", 59.0)
    assert not nakshatra_gandanta("Revati", 30.0)
    assert nakshatra_gandanta("Ashwini", 1.0)
    assert not nakshatra_gandanta("Ashwini", 10.0)


def test_chandra_bala():
    assert chandra_bala_house(1, 8) == 8
    assert evaluate_chandra_bala(1, 8)["reasons"][0]["rule_id"] == "CHANDRA_BALA_CHANDRASHTAMA"
    assert evaluate_chandra_bala(1, 3)["chandra_bala"]["favourable"]
    assert evaluate_chandra_bala(None, 3) is None


def test_weighted_score_follows_session8_weights():
    # P2: points follow the order tithi, vara, nakshatra, yoga, karana
    assert [FACTOR_WEIGHTS[k] for k in ("tithi", "vara", "nakshatra", "yoga", "karana")] == [1, 4, 8, 16, 32]
    assert FACTOR_WEIGHTS["tara_bala"] == 160
    # Karana dominates tithi.
    a = weighted_score({"tithi": 100, "nakshatra": 50, "vara": 50, "yoga": 50, "karana": 0})
    b = weighted_score({"tithi": 0, "nakshatra": 50, "vara": 50, "yoga": 50, "karana": 100})
    assert b > a


def test_year_lord_matches_known_ugadi_dates():
    assert astro_time.year_lord(datetime.date(2026, 12, 10), 28.61, 77.21, 5.5)["chaitra_shukla_pratipada"] == "2026-03-19"
    assert astro_time.year_lord(datetime.date(2024, 6, 1), 28.61, 77.21, 5.5)["chaitra_shukla_pratipada"] == "2024-04-09"


def test_method1_matches_notes_worked_example():
    # Notes: janma Swati, today's Moon Shatabhisha (count 10), Friday (6), Navami (9):
    # 25 x 4 = 100, 100 mod 9 = 1.
    import findyourrdaymethod1 as f1
    count = f1.nakshatra_count("Swati", "Shatabhisha")
    assert count == 10
    assert ((count + 6 + 9) * 4) % 9 == 1


def test_day_details_endpoint():
    response = client.post("/api/panchang/day-details", json={"date": "2026-12-10", **DELHI})
    assert response.status_code == 200
    body = response.json()
    assert body["vara"]["english"] == "Thursday"
    assert body["tithis"] and body["nakshatras"] and body["yogas"] and body["karanas"]
    assert body["ritu"] == "Hemant" and body["ayana"] == "Dakshinayana"
    assert body["kaal"]["gulika_night"]["start"] > body["sunset"]
    assert len(body["muhurtas"]) == 30 and len(body["horas"]) == 24
    assert body["year"]["vikram_samvat"] == 2083


def test_windows_avoid_rahu_kaal():
    response = client.post("/api/muhurat/windows", json={"date": "2026-12-15", "category": "marriage_relationship", **DELHI})
    assert response.status_code == 200
    body = response.json()
    details = client.post("/api/panchang/day-details", json={"date": "2026-12-15", **DELHI}).json()
    rahu = details["kaal"]["rahu_kaal"]
    for w in body["windows"]:
        assert w["end"] <= rahu["start"][:16] or w["start"] >= rahu["end"][:16]


def test_search_with_birth_details_is_personalised_and_has_windows():
    response = client.post(
        "/api/muhurat/search",
        json={
            "category": "home_property",
            "date_from": "2026-12-11",
            "date_to": "2027-01-20",
            "birth_datetime_local": "1990-04-04T10:30:00",
            "birth_latitude": 32.7266,
            "birth_longitude": 74.8570,
            "birth_timezone_offset_hours": 5.5,
            "max_results": 5,
            **DELHI,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["personalised"] and body["birth"]["moon_rashi_1_12"]
    for r in body["results"]:
        assert r["chandra_bala"] is not None
        assert r["chandra_bala"]["house_from_birth_moon"] != 8


def test_my_day_endpoint():
    response = client.post(
        "/api/panchang/my-day",
        json={"datetime_local": "2026-12-10T10:00:00", "birth_nakshatra": "Swati", **DELHI},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["overall"] in {"Good day", "Mixed day", "Difficult day"}
    assert 1 <= body["method1"]["result_number"] <= 9
    assert 1 <= body["method2"]["result_number"] <= 8


def test_my_day_requires_birth():
    response = client.post("/api/panchang/my-day", json={**DELHI})
    assert response.status_code == 400
