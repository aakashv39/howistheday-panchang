"""How is my day: the three personal day methods, combined into one verdict.

Method 1 (findyourrdaymethod1), Method 2 (findyourrdaymethod2) and Method 3 / Navtara
Chakra (findyourrdaymethod3) take the user's birth details and today's Moon and give
an outcome for the day. The formulas are unchanged; this module only feeds them
correctly:
  - the birth nakshatra is worked out once from the birth date, time, place and
    time zone (resolve_birth) and given to all three methods, and
  - "now" is passed with the place's own UTC offset, so the methods do not guess the
    time zone from longitude (which read Indian times as UTC).

Each outcome is marked favourable / unfavourable / neutral, and the day's verdict is
the side most methods agree on.
"""

import datetime
from dataclasses import asdict

import findyourrdaymethod1 as f1
from findyourrdaymethod2 import calculate_prediction_method2
from findyourrdaymethod3 import calculate_prediction_method3
from panchang_calculator import build_panchang_snapshot

# Methods 1 and 2 share f1.RESULTS (1-9): Happiness (2), Profit (4), Overall good (5).
FAVOURABLE_NUMBERS = {2, 4, 5}

# Customer-facing wording: the notes' text for 8 mentions death, which we never show as a
# forecast. The original text stays in details["original_result"].
GENTLE_RESULTS = {8: "Fear, loss or a major problem is possible. Be very careful today."}

VERDICTS = {
    # (favourable, unfavourable) -> (key, title, advice)
    "excellent": ("Excellent day", "All three methods agree: a favourable day. Go ahead with important work."),
    "good": ("Good day", "Most methods point to a favourable day. Good for planned work."),
    "mixed": ("Mixed day", "The methods do not agree. Keep to routine work and avoid big risks."),
    "careful": ("Be careful today", "Most methods point to a difficult day. Postpone risky or important decisions if you can."),
    "difficult": ("Difficult day", "All three methods agree: a difficult day. Stay patient and avoid new beginnings."),
}


def _number_outlook(n: int | None) -> str:
    if n is None:
        return "neutral"
    return "favourable" if n in FAVOURABLE_NUMBERS else "unfavourable"


def _tara_outlook(nature: str | None) -> str:
    text = (nature or "").lower()
    if text.startswith("very auspicious") or text.startswith("auspicious"):
        return "favourable"
    if "inauspicious" in text:
        return "unfavourable"
    return "neutral"  # Janma Tara: "Medium / Mixed"


def _shown(result: dict, details: dict) -> str | None:
    n = details.get("result_number")
    if n in GENTLE_RESULTS:
        details["original_result"] = result.get("result")
        return GENTLE_RESULTS[n]
    return result.get("result")


def _verdict(fav: int, unfav: int) -> str:
    if fav == 3:
        return "excellent"
    if unfav == 3:
        return "difficult"
    if fav > unfav:
        return "good"
    if unfav > fav:
        return "careful"
    return "mixed"


def evaluate_day_prediction(
    birth: dict,
    datetime_local: str | None,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
) -> dict:
    snap = asdict(build_panchang_snapshot(datetime_local, place, latitude, longitude, timezone_offset_hours, "exact_time"))
    offset = float(snap["source_timezone_offset_hours"])
    local = datetime.datetime.fromisoformat(snap["source_datetime_used"]).replace(tzinfo=None)
    now = local.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=offset)))
    lat = latitude if latitude is not None else snap.get("latitude")
    lon = longitude if longitude is not None else snap.get("longitude")
    birth_nak = birth["nakshatra"]

    r1 = f1.calculate_prediction(None, birth_nak, None, place, now, "Yes", lat, lon)
    r2 = calculate_prediction_method2(None, birth_nak, None, place, now, "Yes", lat, lon)
    r3 = calculate_prediction_method3(None, birth_nak, place, now, "Yes", lat, lon)
    d1, d2, d3 = (r.get("details") or {} for r in (r1, r2, r3))

    methods = [
        {"key": "method1", "name": "Method 1", "number": d1.get("result_number"), "result": _shown(r1, d1),
         "outlook": _number_outlook(d1.get("result_number")), "details": d1},
        {"key": "method2", "name": "Method 2", "number": d2.get("result_number"), "result": _shown(r2, d2),
         "outlook": _number_outlook(d2.get("result_number")), "details": d2},
        {"key": "method3", "name": "Navtara Chakra", "number": d3.get("navtara_position"), "result": r3.get("result"),
         "tara_name": d3.get("tara_name"), "tara_hindi_name": d3.get("tara_hindi_name"),
         "outlook": _tara_outlook(d3.get("tara_nature")), "details": d3},
    ]
    fav = sum(m["outlook"] == "favourable" for m in methods)
    unfav = sum(m["outlook"] == "unfavourable" for m in methods)
    key = _verdict(fav, unfav)
    title, advice = VERDICTS[key]
    side = "favourable" if key in ("excellent", "good") else "unfavourable" if key in ("careful", "difficult") else None

    return {
        "version": "1.0.0",
        "verdict": key,
        "title": title,
        "advice": advice,
        "favourable_count": fav,
        "unfavourable_count": unfav,
        "agreeing_methods": [m["key"] for m in methods if side and m["outlook"] == side],
        "birth_nakshatra": birth_nak,
        "today": {
            "datetime_local": snap["source_datetime_used"],
            "timezone_offset_hours": offset,
            "moon_nakshatra": snap["nakshatra_name"],
            "tithi": f"{snap['paksha']} {snap['tithi_name']}",
            "weekday": snap["vara_name"],
        },
        "methods": methods,
    }
