"""Session 9 (Dur Muhurtam, Panchak) and Session 10 rules of "Panchang and Muhurat.docx"."""

import datetime

import kaal_engine
import muhurat_search
import special_rules as sr

D = datetime.datetime
RISE, SET, NEXT = D(2026, 1, 4, 6, 0), D(2026, 1, 4, 18, 0), D(2026, 1, 5, 6, 0)  # 12 h day: 48-min muhurtas


def _starts(vara):
    return [d["start"][11:16] for d in kaal_engine.dur_muhurtas(vara, RISE, SET, NEXT)]


def test_dur_muhurtam_matches_the_hours_in_the_notes():
    assert _starts(1) == ["16:24"]                    # Sunday: 10h24m after sunrise
    assert _starts(2) == ["12:24", "14:48"]           # Monday: 6h24m and 8h48m
    assert _starts(3) == ["08:24", "23:36"]           # Tuesday: 2h24m, and 5h36m after sunset
    assert _starts(4) == ["11:36"]                    # Wednesday: 5h36m
    assert _starts(5) == ["10:00", "14:48"]           # Thursday: 4h and 8h48m
    assert _starts(6) == ["08:24", "14:48"]           # Friday: 2h24m and 8h48m
    assert _starts(7) == ["06:00", "06:48"]           # Saturday: the first 96 minutes


def test_kulik_kaal_vela_yamghant_kantak_parts():
    p = kaal_engine.day_periods(1, RISE, SET, NEXT)   # Sunday
    assert (p["kulik"]["muhurta"], p["kulik"]["end"][11:16]) == (14, "17:12")  # ends 11.2 h after sunrise
    assert p["kaal_vela"]["muhurta"] == 8 and p["yamghant"]["muhurta"] == 10 and p["kantak"]["muhurta"] == 6
    wed = kaal_engine.day_periods(4, RISE, SET, NEXT)
    assert (wed["kulik"]["muhurta"], wed["kaal_vela"]["muhurta"], wed["yamghant"]["muhurta"], wed["kantak"]["muhurta"]) == (8, 2, 4, 14)


def _sun_at(degree_in_sign, sign=7):
    return sign * 30.0 + degree_in_sign + 0.5


def test_baan_panchak_needs_remainder_5_and_its_weekday():
    assert sr.baan_panchak(_sun_at(8), 1)["name"] == "Rog"       # 8+6 = 14 -> 5, Sunday
    assert sr.baan_panchak(_sun_at(17), 1)["name"] == "Rog"
    assert sr.baan_panchak(_sun_at(8), 2) is None                # right degree, wrong day
    assert sr.baan_panchak(_sun_at(2), 3)["name"] == "Agni"      # 2+3, Tuesday
    assert sr.baan_panchak(_sun_at(4), 7)["name"] == "Raj"       # 4+1, Saturday
    assert sr.baan_panchak(_sun_at(6), 3)["name"] == "Chor"      # 6+8, Tuesday
    assert sr.baan_panchak(_sun_at(1), 4)["name"] == "Mrityu"    # 1+4, Wednesday
    assert sr.baan_panchak(_sun_at(3), 3) is None


def test_moon_panchak_is_aquarius_and_pisces():
    assert not sr.moon_panchak(299.9)
    assert sr.moon_panchak(300.0) and sr.moon_panchak(359.9)
    assert not sr.moon_panchak(0.1)


def test_aadal_vidal_ravi_counted_from_the_sun_with_abhijit():
    span = 360.0 / 27.0
    sun = 0.5  # Ashwini = 1
    def at(count):  # Moon in the count-th nakshatra (no Abhijit before U. Ashadha)
        return sr.sun_moon_yoga(sun, (count - 1) * span + 1.0)
    assert at(2)["aadal"] and at(7)["aadal"] and at(14)["aadal"]
    assert at(3)["vidal"] and at(17)["vidal"]
    assert at(4)["ravi"] and at(20)["ravi"]
    # 6, 10 and 13 are both Vidal and Ravi; 9 is Aadal and Ravi: Ravi wins.
    for c in (6, 9, 10, 13):
        r = at(c)
        assert r["ravi"] and not r["aadal"] and not r["vidal"] and r["name"] == "Ravi"
    assert sr.sun_moon_yoga(sun, 277.0)["count_from_sun"] == 22          # Abhijit counts
    assert sr.sun_moon_yoga(sun, 359.0)["count_from_sun"] == 28 and sr.sun_moon_yoga(sun, 359.0)["aadal"]


def test_tripushkar_and_dwipushkar():
    assert sr.pushkar_yoga(1, 2, "Krittika") == "Tripushkar"
    assert sr.pushkar_yoga(7, 12, "Purva Bhadrapada") == "Tripushkar"
    assert sr.pushkar_yoga(3, 7, "Chitra") == "Dwipushkar"
    assert sr.pushkar_yoga(2, 2, "Krittika") is None      # Monday
    assert sr.pushkar_yoga(1, 3, "Krittika") is None      # not a Bhadra tithi
    assert sr.pushkar_yoga(1, 2, "Rohini") is None


def test_holashtak():
    assert sr.is_holashtak("Phalguna", 8) and sr.is_holashtak("Phalguna", 15)
    assert not sr.is_holashtak("Phalguna", 7) and not sr.is_holashtak("Phalguna", 16)
    assert not sr.is_holashtak("Magha", 10)


def test_eclipse_nakshatras_for_six_months():
    found = sr.grahan_nakshatras(datetime.date(2026, 12, 10))
    assert {(e["type"], e["date"]) for e in found} == {("solar", "2026-08-12"), ("lunar", "2026-08-28")}
    later = {(e["type"], e["date"]) for e in sr.grahan_nakshatras(datetime.date(2027, 2, 13))}
    assert ("solar", "2026-08-12") not in later                     # more than 6 months ago
    assert ("lunar", "2026-08-28") in later and ("solar", "2027-02-06") in later


def test_malefic_nakshatras_include_ketu_opposite_rahu():
    items = sr.malefic_nakshatras(datetime.date(2026, 12, 10))
    planets = {i["planet"] for i in items}
    assert planets == {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}


def test_search_rejects_holashtak_days():
    # Holi 2027 (Phalgun Purnima) is 22 March; Holashtak covers the 8 days before it.
    out = muhurat_search.search_muhurat("marriage", "2027-03-15", "2027-03-21", "Delhi", 28.61, 77.21, 5.5,
                                        None, 10, "sunrise_tithi")
    assert out["results"] == []  # every day rejected
    day = muhurat_search._evaluate_day(datetime.date(2027, 3, 18), "Delhi", 28.61, 77.21, 5.5,
                                       "marriage", "sunrise_tithi", None)
    assert day["verdict"] == "reject" and day["windows"] == []
    assert day["reasons"][0].startswith("Holashtak")
