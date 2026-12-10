"""End of Session 10: weekday + tithi + nakshatra days, Kul / Akul / Kulakul, lagna rules."""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import lagna_rules as lr  # noqa: E402
import special_rules as sr  # noqa: E402
from muhurat_search import _evaluate_day, _special_at_sunrise  # noqa: E402
from panchang_details import build_day_details  # noqa: E402

DELHI = (28.6139, 77.209, 5.5)


def test_weekday_tithi_nakshatra_needs_all_three():
    assert sr.vara_tithi_nakshatra(1, 5, "Hasta") == {"tithi_base": 5, "nakshatra": "Hasta", "especially": None}
    assert sr.vara_tithi_nakshatra(5, 9, "Pushya")["especially"] == "marriage"
    assert sr.vara_tithi_nakshatra(7, 11, "Rohini")["especially"] == "travel"
    assert sr.vara_tithi_nakshatra(1, 5, "Chitra") is None
    assert sr.vara_tithi_nakshatra(2, 5, "Hasta") is None


def test_search_rejects_a_weekday_tithi_nakshatra_day():
    day = datetime.date(2027, 4, 15)  # Thursday, Krishna/Shukla Navami with Pushya at sunrise
    assert _special_at_sunrise(day, *DELHI)["vara_tithi_nakshatra"]["nakshatra"] == "Pushya"
    result = _evaluate_day(day, "Delhi", *DELHI, "marriage wedding", "sunrise_tithi", None)
    assert result["verdict"] == "reject"
    assert any("above all marriage" in r for r in result["reasons"])


def test_kul_akul_groups_cover_every_nakshatra_once():
    assert set(sr.KUL_NAKSHATRA) == set(sr.NAKSHATRAS_28)
    counts = {g: list(sr.KUL_NAKSHATRA.values()).count(g) for g in ("Kul", "Akul", "Kulakul")}
    assert counts == {"Kul": 12, "Akul": 12, "Kulakul": 4}
    ashwini = 1.0
    assert sr.kul_akul(3, 4, ashwini) == {"vara": "Kul", "tithi": "Kul", "nakshatra": "Kul", "overall": "Kul"}
    mula = 18 * sr.NAK_SPAN + 1.0
    assert sr.kul_akul(4, 2, mula)["overall"] == "Kulakul"
    assert sr.kul_akul(3, 1, mula)["overall"] == "Mixed"


def test_kul_akul_effect_on_conflict_and_settlement_work():
    akul = {"overall": "Akul"}
    kul = {"overall": "Kul"}
    assert sr.kul_akul_effect(akul, "court legal case")[0] == "Akul: success, victory"
    assert sr.kul_akul_effect(kul, "settle a dispute")[1] == "Kul: leads to conflict"
    assert sr.kul_akul_effect(akul, "griha pravesh") == (None, None)


def _signs(**over):
    base = {p: 1 for p in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu")}
    base["Ketu"] = 7
    base.update(over)
    return base


def test_prishthodaya_blocked_and_shirshodaya_preferred():
    blocks, _c, _b = lr.evaluate(1, _signs(), "general", False)          # Mesha, lord Mars in 1
    assert "Prishthodaya lagna (Mesha)" in blocks
    blocks, _c, bonuses = lr.evaluate(5, _signs(Sun=5), "general", False)  # Simha, lord Sun in 1
    assert not blocks and "Shirshodaya lagna" in bonuses
    assert lr.describe(12)["rising"] == "ubhayodaya"


def test_lagna_lord_in_trik_or_trishadaya_is_blocked():
    blocks, _c, _b = lr.evaluate(5, _signs(Sun=10), "general", False)    # Sun in 6th from Simha
    assert "Lagna lord Sun in house 6" in blocks


def test_lagna_suits_the_work():
    _b, _c, bonuses = lr.evaluate(7, _signs(Venus=7), "journey travel", False)   # Tula, movable, air
    assert "Movable lagna for moving work" in bonuses
    _b, _c, bonuses = lr.evaluate(11, _signs(Saturn=11), "marriage wedding", False)  # Kumbha, fixed
    assert "Fixed lagna for lasting work" in bonuses
    _b, _c, bonuses = lr.evaluate(5, _signs(Sun=5), "war fighting", False)       # fire, male
    assert "Fire sign suits the work" in bonuses and "Male sign for action work" in bonuses
    _b, _c, bonuses = lr.evaluate(5, _signs(Sun=5, Jupiter=9, Venus=6), "general", False)
    assert "Jupiter in kendra/trikona" in bonuses


def test_day_details_list_lagnas_and_kul_akul():
    d = build_day_details(datetime.date(2026, 12, 10), 32.7266, 74.857, 5.5, "Jammu")
    lagnas = d["special"]["lagnas"]
    assert lagnas[0]["start"] == d["sunrise"][:16] or lagnas[0]["start"].startswith(d["sunrise"][:13])
    assert all(a["end"] == b["start"] for a, b in zip(lagnas, lagnas[1:]))
    assert {lg["sign"] for lg in lagnas} == set(lr.SIGNS)
    assert d["special"]["kul_akul"]["overall"] in {"Kul", "Akul", "Kulakul", "Mixed"}
