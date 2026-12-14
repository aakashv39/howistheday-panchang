"""Session 4: "Panchang ke basis mein aaj ka din kaise jayega mera".

Method 1: birth-to-today nakshatra count + weekday (Sunday=1) + tithi (1-15),
          x4, divide by 9, remainder (0 -> 9).
Method 2: nakshatra count + weekday + tithi (1-30 from Shukla Pratipada) + Sun's
          sign (Aries=1), divide by 8, remainder (0 -> 8).
"If both give a good result it is a good day; one good and one bad is a mixed day."
Navtara (Tara Bala) and Chandra Bala are added for context.
"""

import datetime
from dataclasses import asdict

import findyourrdaymethod1 as f1
from nakshatra_engine import evaluate_chandra_bala, evaluate_tara_bala
from panchang_calculator import build_panchang_snapshot

# 1..9, from the notes' "Remainder" table. Customer-facing: 8 ("Death, ...") is worded
# gently, as in day_prediction; we never show death as a forecast.
METHOD1_RESULTS = {**f1.RESULTS, 8: "Fear, loss or a major problem is possible. Be very careful today."}
METHOD1_GOOD = {2, 4, 5}

METHOD2_RESULTS = {
    1: "Pain, problems, unhappiness.",
    2: "Success and gain.",
    3: "Travel.",
    4: "Loss of power.",
    5: "Monetary gain.",
    6: "Happiness.",
    7: "Monetary losses.",
    8: "Accident, fear, anxiety; be careful.",
}
METHOD2_GOOD = {2, 5, 6}
METHOD2_NEUTRAL = {3}


def evaluate_my_day(
    birth: dict,
    datetime_local: str | None,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
) -> dict:
    snap = asdict(build_panchang_snapshot(datetime_local, place, latitude, longitude, timezone_offset_hours, "exact_time"))
    birth_nak = birth["nakshatra"]
    current_nak = snap["nakshatra_name"]
    nak_count = f1.nakshatra_count(birth_nak, current_nak)
    weekday = int(snap["vara_1_7"])
    tithi_15 = int(snap["tithi_in_paksha_1_15"])
    tithi_30 = int(snap["tithi_1_30"])
    sun_sign = int(float(snap["sun_longitude"]) / 30.0) + 1

    m1_total = nak_count + weekday + tithi_15
    m1 = (m1_total * 4) % 9 or 9
    m2_total = nak_count + weekday + tithi_30 + sun_sign
    m2 = m2_total % 8 or 8

    m1_good = m1 in METHOD1_GOOD
    m2_state = "good" if m2 in METHOD2_GOOD else ("neutral" if m2 in METHOD2_NEUTRAL else "bad")
    if m1_good and m2_state == "good":
        overall = "Good day"
    elif not m1_good and m2_state == "bad":
        overall = "Difficult day"
    else:
        overall = "Mixed day"

    tara = evaluate_tara_bala(birth_nak, current_nak)
    chandra = evaluate_chandra_bala(birth.get("moon_rashi_1_12"), int(snap["moon_rashi_1_12"]))

    return {
        "version": "1.0.0",
        "overall": overall,
        "birth_nakshatra": birth_nak,
        "birth_moon_rashi": birth.get("moon_rashi_name"),
        "today": {
            "datetime_local": snap["source_datetime_used"],
            "moon_nakshatra": current_nak,
            "tithi": f"{snap['paksha']} {snap['tithi_name']}",
            "weekday": snap["vara_name"],
        },
        "method1": {
            "result_number": m1,
            "result": METHOD1_RESULTS[m1],
            "good": m1_good,
            "working": {"nakshatra_count": nak_count, "weekday": weekday, "tithi": tithi_15,
                        "total": m1_total, "x4": m1_total * 4},
        },
        "method2": {
            "result_number": m2,
            "result": METHOD2_RESULTS[m2],
            "state": m2_state,
            "working": {"nakshatra_count": nak_count, "weekday": weekday, "tithi": tithi_30,
                        "sun_sign": sun_sign, "total": m2_total},
        },
        "tara_bala": tara["tara_bala"] if tara else None,
        "chandra_bala": chandra["chandra_bala"] if chandra else None,
    }
