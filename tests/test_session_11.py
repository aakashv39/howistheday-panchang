"""Session 11: choghadiya, planet conditions that cancel muhurat, sankranti window."""

import datetime

import kaal_engine as k
import planet_rules as pr
from muhurat_search import _evaluate_day, search_muhurat
from muhurat_window import find_windows

UTC = datetime.timezone.utc
DELHI = (28.6139, 77.209, 5.5)


def _names(vara):
    r, s, n = datetime.datetime(2027, 3, 7, 6, 40), datetime.datetime(2027, 3, 7, 18, 20), datetime.datetime(2027, 3, 8, 6, 39)
    c = k.choghadiyas(vara, r, s, n)
    return [x["name"] for x in c[:8]], [x["name"] for x in c[8:]]


def test_choghadiya_tables_match_the_standard_chart():
    assert _names(1) == (["Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg"],
                         ["Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg", "Shubh"])
    assert _names(2) == (["Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit"],
                         ["Char", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char"])
    assert _names(7) == (["Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit", "Kaal"],
                         ["Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh"])


def test_choghadiya_parts_are_equal_eighths():
    r, s, n = datetime.datetime(2027, 3, 7, 6, 0), datetime.datetime(2027, 3, 7, 18, 0), datetime.datetime(2027, 3, 8, 6, 0)
    c = k.choghadiyas(4, r, s, n)
    assert c[0]["start"] == "2027-03-07T06:00:00" and c[1]["start"] == "2027-03-07T07:30:00"
    assert c[8]["start"] == "2027-03-07T18:00:00" and c[-1]["end"] == "2027-03-08T06:00:00"


def test_choghadiya_effect_with_exceptions():
    assert k.choghadiya_effect("Sun", "general") == (None, "Udveg choghadiya")
    assert k.choghadiya_effect("Sun", "government office work")[0] == "Udveg choghadiya (suits this work)"
    assert k.choghadiya_effect("Mars", "start medicine treatment")[0] == "Rog choghadiya (suits this work)"
    assert k.choghadiya_effect("Saturn", "start business") == (None, "Kaal choghadiya")
    assert k.choghadiya_effect("Mercury", "start business")[0] == "Labh choghadiya (suits this work)"
    assert k.choghadiya_effect("Moon", "anything")[0] == "Amrit choghadiya"


def test_jupiter_sign_rules():
    now = pr.jupiter_state(datetime.datetime(2026, 12, 11, 6, tzinfo=UTC))
    assert now["in_leo"] and not now["leo_allowed"]
    assert pr.jupiter_state(datetime.datetime(2028, 4, 25, 6, tzinfo=UTC))["leo_allowed"]   # Sun in Aries
    assert pr.jupiter_state(datetime.datetime(2020, 6, 1, 6, tzinfo=UTC))["debilitated"]     # Jupiter in Makara
    assert not pr.jupiter_state(datetime.datetime(2027, 3, 1, 6, tzinfo=UTC))["in_leo"]      # back in Cancer


def test_moon_combust_three_days_around_new_moon():
    near = [c["planet"] for c in pr.combust_near(datetime.datetime(2026, 12, 11, 6, 30, tzinfo=UTC))]
    assert "Moon" in near                       # new moon 9 Dec 2026
    far = [c["planet"] for c in pr.combust_near(datetime.datetime(2026, 12, 24, 6, 30, tzinfo=UTC))]
    assert "Moon" not in far                    # full moon


def test_makar_sankranti_window_is_16_gati_each_side():
    w = pr.sankranti_windows(datetime.datetime(2027, 1, 14, 0, tzinfo=UTC), datetime.datetime(2027, 1, 15, 0, tzinfo=UTC))
    assert len(w) == 1
    moment = w[0]["moment"]
    assert datetime.datetime(2027, 1, 14, 14, 30, tzinfo=UTC) < moment < datetime.datetime(2027, 1, 14, 16, 30, tzinfo=UTC)
    assert w[0]["avoid_end"] - moment == datetime.timedelta(hours=6, minutes=24)


def test_windows_stay_out_of_the_sankranti_window():
    day = datetime.date(2027, 4, 14)            # Mesha sankranti 2027
    w = pr.sankranti_windows(datetime.datetime(2027, 4, 13, 18, tzinfo=UTC), datetime.datetime(2027, 4, 15, 0, tzinfo=UTC))
    assert w
    ist = datetime.timedelta(hours=5, minutes=30)
    a = (w[0]["avoid_start"] + ist).replace(tzinfo=None)
    b = (w[0]["avoid_end"] + ist).replace(tzinfo=None)
    for win in find_windows(day, *DELHI, activity="start business")["windows"]:
        s, e = datetime.datetime.fromisoformat(win["start"]), datetime.datetime.fromisoformat(win["end"])
        assert e <= a or s >= b


def test_search_rejects_days_while_jupiter_is_in_leo():
    day = _evaluate_day(datetime.date(2026, 12, 18), "Delhi", *DELHI, "start business", "sunrise_tithi", None)
    assert day["verdict"] == "reject" and not day["windows"]
    assert any("Jupiter in Leo" in r for r in day["reasons"])
    res = search_muhurat("start business", "2026-12-18", "2026-12-18", "Delhi", *DELHI, None, 5, "sunrise_tithi")
    assert res["results"] == []                 # rejected days are left out of the results


def test_clear_day_is_not_rejected_by_planet_rules():
    day = _evaluate_day(datetime.date(2027, 2, 18), "Delhi", *DELHI, "start business", "sunrise_tithi", None)
    assert not any("combust" in r or "Jupiter" in r for r in day["reasons"])
