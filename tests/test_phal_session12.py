import datetime

import phal
from muhurat_search import search_muhurat
from vara_yogas import vara_yogas

DELHI = (28.6139, 77.209, 5.5)


def test_phal_weights_and_order():
    assert phal.ELEMENTS[:7] == ("tithi", "vara", "nakshatra", "yoga", "karana", "tara_bala", "chandra_bala")
    assert [phal.WEIGHTS[e] for e in phal.ELEMENTS] == [1, 4, 8, 16, 32, 160, 100, 100]   # P2: points follow the order


def test_phal_score_full_half_none():
    st = phal.new_state()
    assert phal.score(st, personal=False)["points"] == 161
    assert phal.score(st, personal=True)["points"] == 421
    phal.mark(st, "lagna", "bad", "Prishthodaya lagna")
    phal.mark(st, "yoga", "care", "Shool yoga")
    phal.mark(st, "yoga", "good", "ignored")        # never raises a status
    res = phal.score(st, personal=False)
    assert res["points"] == 161 - 100 - 8          # yoga 16, half
    assert res["grade"] == "Weak"
    yoga = next(e for e in res["elements"] if e["element"] == "yoga")
    assert yoga["status"] == "care" and yoga["why"] == ["Shool yoga"]


def test_session12_good_cancels_bad_and_two_bad_drop():
    # Friday (6) + Nanda tithi 1 = Siddha; Friday + Revati = Amrit Siddhi
    assert vara_yogas(6, 1, "Revati")["effect"] == "good"
    # Sunday (1) + Dwadashi = Krakach + Dagdha (+ Hutashan for travel): drop
    r = vara_yogas(1, 12, "Ashwini")
    assert r["effect"] == "drop" and "Krakach yoga" in r["bad"] and "Dagdha yoga" in r["bad"]
    # one bad yoga is a dosha: Wednesday + Pratipada = Samvartak
    assert vara_yogas(4, 1, "Ashwini") == {"good": [], "bad": ["Samvartak yoga", "Mrityu (weekday-nakshatra) yoga"], "effect": "drop"}
    assert vara_yogas(4, 1, "Bharani")["effect"] == "dosha"
    # a good and a bad yoga: count only the good one
    assert vara_yogas(1, 4, "Hasta")["effect"] == "good"      # Vish yoga + Amrit Siddhi


def test_amrit_siddhi_exceptions():
    assert vara_yogas(5, 2, "Pushya", "marriage")["good"] == []
    assert vara_yogas(5, 2, "Pushya", "start business")["good"] == ["Amrit Siddhi yoga"]
    assert vara_yogas(7, 2, "Rohini", "travel")["effect"] == "dosha"


def test_options_exist_when_strict_search_finds_nothing():
    res = search_muhurat("marriage", "2026-12-12", "2026-12-31", "Delhi", *DELHI, None, 5, "sunrise_tithi")
    assert res["results"] == []                         # Jupiter in Leo: no clean day
    assert res["options"], "the user still gets the best available times"
    pts = [o["points"] for o in res["options"]]
    assert pts == sorted(pts, reverse=True)
    assert all(o["max"] == 161 and o["day_doshas"] for o in res["options"])


def test_options_with_birth_details_use_tara_and_chandra_bala():
    res = search_muhurat("marriage", "2027-02-15", "2027-02-28", "Delhi", *DELHI, None, 5, "sunrise_tithi",
                         birth={"nakshatra": "Rohini", "moon_rashi_1_12": 2})
    assert res["options"] and all(o["max"] == 421 for o in res["options"])
    assert {e["element"] for e in res["options"][0]["elements"]} >= {"tara_bala", "chandra_bala"}
    for o in res["options"]:
        assert datetime.date.fromisoformat(o["date"]) >= datetime.date(2027, 2, 15)
