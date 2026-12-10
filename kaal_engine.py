"""Day periods from the source notes (Session 9, Session 4 option 2, Session 5 hora).

Rahu Kaal, Yamaganda and Gulika split sunrise->sunset into 8 equal parts, with
the part fixed by weekday. Gulika also falls at night (sunset->next sunrise in
8 parts). The day and night are each split into 15 muhurtas, each ruled by a
nakshatra ("when you have only one day", Session 4).
"""

import datetime

from hora_engine import CHALDEAN_ORDER, PLANET_GUIDANCE, WEEKDAY_LORD
from nakshatra_engine import NAKSHATRA_TO_CLASSIFICATIONS

# vara_1_7: Sunday=1 .. Saturday=7. Values are the 1-based eighth of the day.
RAHU_PART = {1: 8, 2: 2, 3: 7, 4: 5, 5: 6, 6: 4, 7: 3}
YAMAGANDA_PART = {1: 5, 2: 4, 3: 3, 4: 2, 5: 1, 6: 7, 7: 6}
GULIKA_DAY_PART = {1: 7, 2: 6, 3: 5, 4: 4, 5: 3, 6: 2, 7: 1}
# Night Gulika (standard table; the notes only say Gulika "comes in day and night").
GULIKA_NIGHT_PART = {1: 3, 2: 2, 3: 1, 4: 7, 5: 6, 6: 5, 7: 4}

DAY_MUHURTA_NAKSHATRA = [
    "Ardra", "Ashlesha", "Anuradha", "Magha", "Dhanishta", "Purva Ashadha", "Uttara Ashadha",
    "Abhijit", "Rohini", "Jyeshtha", "Vishakha", "Mula", "Shatabhisha", "Uttara Phalguni", "Purva Phalguni",
]
NIGHT_MUHURTA_NAKSHATRA = [
    "Ardra", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati", "Ashwini", "Bharani", "Krittika",
    "Rohini", "Mrigashira", "Punarvasu", "Pushya", "Shravana", "Hasta", "Chitra", "Swati",
]

_SHUBH_CLASSES = {"dhruva", "chara", "laghu", "mridu"}
_ASHUBH_CLASSES = {"ugra", "daruna"}


def muhurta_nature(nakshatra: str) -> str:
    classes = set(NAKSHATRA_TO_CLASSIFICATIONS.get(nakshatra, []))
    if classes & _ASHUBH_CLASSES:
        return "ashubh"
    if classes & _SHUBH_CLASSES:
        return "shubh"
    return "mixed"


def _part(start: datetime.datetime, end: datetime.datetime, index_1_8: int) -> dict:
    span = (end - start) / 8
    s = start + span * (index_1_8 - 1)
    return {"start": s.isoformat(timespec="seconds"), "end": (s + span).isoformat(timespec="seconds")}


def day_periods(
    vara_1_7: int,
    sunrise: datetime.datetime,
    sunset: datetime.datetime,
    next_sunrise: datetime.datetime | None,
) -> dict:
    """All naive local datetimes."""
    out = {
        "rahu_kaal": _part(sunrise, sunset, RAHU_PART[vara_1_7]),
        "yamaganda": _part(sunrise, sunset, YAMAGANDA_PART[vara_1_7]),
        "gulika": _part(sunrise, sunset, GULIKA_DAY_PART[vara_1_7]),
        "gulika_night": _part(sunset, next_sunrise, GULIKA_NIGHT_PART[vara_1_7]) if next_sunrise else None,
    }
    muhurta = (sunset - sunrise) / 15
    abhijit_start = sunrise + muhurta * 7
    out["abhijit"] = {
        "start": abhijit_start.isoformat(timespec="seconds"),
        "end": (abhijit_start + muhurta).isoformat(timespec="seconds"),
        "avoid": vara_1_7 == 4,
    }
    return out


def muhurtas(sunrise: datetime.datetime, sunset: datetime.datetime, next_sunrise: datetime.datetime | None) -> list[dict]:
    items: list[dict] = []
    day_span = (sunset - sunrise) / 15
    for i, nak in enumerate(DAY_MUHURTA_NAKSHATRA):
        s = sunrise + day_span * i
        items.append({"number": i + 1, "part": "day", "nakshatra": nak, "nature": muhurta_nature(nak),
                      "start": s.isoformat(timespec="seconds"), "end": (s + day_span).isoformat(timespec="seconds")})
    if next_sunrise:
        night_span = (next_sunrise - sunset) / 15
        for i, nak in enumerate(NIGHT_MUHURTA_NAKSHATRA):
            s = sunset + night_span * i
            items.append({"number": i + 16, "part": "night", "nakshatra": nak, "nature": muhurta_nature(nak),
                          "start": s.isoformat(timespec="seconds"), "end": (s + night_span).isoformat(timespec="seconds")})
    return items


def horas(vara_1_7: int, sunrise: datetime.datetime, sunset: datetime.datetime, next_sunrise: datetime.datetime | None) -> list[dict]:
    lord = WEEKDAY_LORD[vara_1_7]
    start_idx = CHALDEAN_ORDER.index(lord)
    items: list[dict] = []
    day_span = (sunset - sunrise) / 12
    for n in range(1, 25):
        if n <= 12:
            s = sunrise + day_span * (n - 1)
            e = s + day_span
        else:
            if not next_sunrise:
                break
            night_span = (next_sunrise - sunset) / 12
            s = sunset + night_span * (n - 13)
            e = s + night_span
        planet = CHALDEAN_ORDER[(start_idx + n - 1) % 7]
        items.append({"number": n, "planet": planet, "start": s.isoformat(timespec="seconds"), "end": e.isoformat(timespec="seconds"),
                      "guidance": PLANET_GUIDANCE.get(planet, [])})
    return items
