"""Tithi Pravesh (Tithi Pravesh.docx, classes 1-4)."""

import datetime

from fastapi.testclient import TestClient

import main
import tithi_pravesh as tp

client = TestClient(main.app)

BIRTH = {"birth_datetime_local": "1986-11-16T10:45:00", "birth_place": "Jammu", "birth_latitude": 32.7266,
         "birth_longitude": 74.857, "birth_timezone_offset_hours": 5.5}


def _elong(utc):
    return tp._elong(tp._jd(utc))


def test_tp_moment_returns_the_birth_elongation_with_the_sun_in_or_near_its_sign():
    b = datetime.datetime(1986, 11, 16, 5, 15)
    for year in (2024, 2025, 2026, 2027):
        t, _ = tp.tp_moment(b, year)
        assert abs(((_elong(t) - _elong(b)) + 180) % 360 - 180) < 1e-4
        assert abs((t - b.replace(year=year)).days) <= 31


def test_api_sections_and_same_tithi():
    r = client.post("/api/tithi-pravesh", json={**BIRTH, "year": 2026})
    assert r.status_code == 200
    d = r.json()
    assert d["panchang"]["tithi"]["name"] == d["birth"]["tithi"]
    for key in ("tithi_pravesh", "tp_chart", "panchang", "tithi_group", "dagdha_rashis", "amsha", "nakshatra_trend",
                "vaar_lord", "hora_lord", "lagna_lords", "important_month", "months", "remedy"):
        assert key in d
    assert d["nakshatra_trend"]["deity"] in ("Brahma", "Vishnu", "Rudra")
    assert 12 <= len(d["months"]) <= 13
    im = d["important_month"]
    assert im["month"] == d["tp_chart"]["planets"][d["panchang"]["hora"]["lord"]]["house"]


def test_important_days_are_2_5_days_per_house():
    d = client.post("/api/tithi-pravesh", json={**BIRTH, "year": 2026}).json()
    im = d["important_month"]
    start = datetime.datetime.fromisoformat(im["month_starts_local"])
    frm = datetime.datetime.fromisoformat(im["days_from_local"])
    assert abs((frm - start).total_seconds() / 86400 - (im["hora_lord_house_in_month_chart"] - 1) * 2.5) < 0.01


def test_dagdha_rashi_table_and_amsha_names():
    assert tp.DAGDHA_RASHI[1] == (7, 10) and tp.DAGDHA_RASHI[14] == (3, 6, 9, 12)
    assert tp.AMSHA[2][0] == "Dhanamsha" and tp.AMSHA[10][0] == "Karmamsha"


def test_functional_nature_examples():
    assert tp.functional_nature(2, "Saturn") == "benefic"      # Taurus: 9th + 10th lord
    assert tp.functional_nature(5, "Saturn") == "malefic"      # Leo: 6th + 7th lord
    assert tp.functional_nature(1, "Mars") == "benefic"        # Aries: lagna lord (also 8th)
    assert tp.functional_nature(10, "Sun") == "neutral"        # Capricorn: 8th lord, no blemish for the Sun


def test_current_place_and_default_year():
    d = client.post("/api/tithi-pravesh", json={**BIRTH, "for_date": "2026-12-17", "place": "New Delhi",
                                               "latitude": 28.6139, "longitude": 77.209, "timezone_offset_hours": 5.5}).json()
    assert d["tithi_pravesh"]["place"] == "New Delhi"
    assert d["tithi_pravesh"]["moment_local"] <= "2026-12-17T23:59" < d["tithi_pravesh"]["next_tithi_pravesh_local"]


def test_birth_datetime_required():
    assert client.post("/api/tithi-pravesh", json={"birth_place": "Jammu"}).status_code == 422
