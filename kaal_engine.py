"""Day periods from the source notes (Session 9, Session 4 option 2, Session 5 hora).

Rahu Kaal, Yamaganda and Gulika split sunrise->sunset into 8 equal parts, with
the part fixed by weekday. Gulika also falls at night (sunset->next sunrise in
8 parts). The day and night are each split into 15 muhurtas, each ruled by a
nakshatra ("when you have only one day", Session 4).

Session 9 Dur Muhurtam and Session 10 Kulik / Kaal Vela / Yamghant / Kantak are
whole day muhurtas (1/15 of sunrise->sunset, about 48 minutes), daytime only,
except one Dur Muhurtam at night on Tuesday.
"""

import datetime

from hora_engine import CHALDEAN_ORDER, PLANET_GUIDANCE, WEEKDAY_LORD
from nakshatra_engine import NAKSHATRA_TO_CLASSIFICATIONS

# vara_1_7: Sunday=1 .. Saturday=7. Values are the 1-based eighth of the day.
RAHU_PART = {1: 8, 2: 2, 3: 7, 4: 5, 5: 6, 6: 4, 7: 3}
YAMAGANDA_PART = {1: 5, 2: 4, 3: 3, 4: 2, 5: 1, 6: 7, 7: 6}
GULIKA_DAY_PART = {1: 7, 2: 6, 3: 5, 4: 4, 5: 3, 6: 2, 7: 1}
# Night Gulika (standard table; the notes only say Gulika "comes in day and night").
# Night table is a choice: see C8 in DOC_CLARIFICATIONS.md.
GULIKA_NIGHT_PART = {1: 3, 2: 2, 3: 1, 4: 7, 5: 6, 6: 5, 7: 4}

# Open questions S10-2, S10-3 in DOC_CLARIFICATIONS.md.
# Dur Muhurtam (Session 9): the notes give hours after sunrise in 48-minute muhurtas,
# e.g. Sunday 10h24m = 13 muhurtas -> the 14th. Tuesday's second one is 5h36m after
# sunset -> the 8th night muhurta. ("day"/"night", 1-based muhurta of that half.)
DUR_MUHURTA = {
    1: [("day", 14)],
    2: [("day", 9), ("day", 12)],
    3: [("day", 4), ("night", 8)],
    4: [("day", 8)],
    5: [("day", 6), ("day", 12)],
    6: [("day", 4), ("day", 12)],
    7: [("day", 1), ("day", 2)],
}
# Session 10: 1-based day muhurta to avoid (daytime only). Kulik Sunday 14th: see S10-1.
KULIK_MUHURTA = {1: 14, 2: 12, 3: 10, 4: 8, 5: 6, 6: 4, 7: 2}
KAAL_VELA_MUHURTA = {1: 8, 2: 6, 3: 4, 4: 2, 5: 14, 6: 12, 7: 10}
YAMGHANT_MUHURTA = {1: 10, 2: 8, 3: 6, 4: 4, 5: 2, 6: 14, 7: 12}
KANTAK_MUHURTA = {1: 6, 2: 4, 3: 2, 4: 14, 5: 12, 6: 10, 7: 8}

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


def _muhurta(start: datetime.datetime, end: datetime.datetime, number_1_15: int) -> dict:
    span = (end - start) / 15
    s = start + span * (number_1_15 - 1)
    return {"start": s.isoformat(timespec="seconds"), "end": (s + span).isoformat(timespec="seconds"),
            "muhurta": number_1_15}


def dur_muhurtas(vara_1_7: int, sunrise: datetime.datetime, sunset: datetime.datetime,
                 next_sunrise: datetime.datetime | None) -> list[dict]:
    out = []
    for half, number in DUR_MUHURTA[vara_1_7]:
        if half == "day":
            out.append({**_muhurta(sunrise, sunset, number), "part": "day"})
        elif next_sunrise:
            out.append({**_muhurta(sunset, next_sunrise, number), "part": "night"})
    return out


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
    out["dur_muhurtam"] = dur_muhurtas(vara_1_7, sunrise, sunset, next_sunrise)
    out["kulik"] = _muhurta(sunrise, sunset, KULIK_MUHURTA[vara_1_7])
    out["kaal_vela"] = _muhurta(sunrise, sunset, KAAL_VELA_MUHURTA[vara_1_7])
    out["yamghant"] = _muhurta(sunrise, sunset, YAMGHANT_MUHURTA[vara_1_7])
    out["kantak"] = _muhurta(sunrise, sunset, KANTAK_MUHURTA[vara_1_7])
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


# ── Session 11: Choghadiya ────────────────────────────────────────────────────
# Day and night are each split into 8 parts (about 4 gati each). Planets other than
# Rahu and Ketu rule them. The first day part belongs to the weekday lord, and so
# does the 8th. The day runs in CHOGHADIYA_ORDER; the night starts with the 6th
# day choghadiya and moves 5 places each time (S11-1, S11-2).
CHOGHADIYA_ORDER = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]
NIGHT_STEP = 5
CHOGHADIYA = {
    "Moon": {"name": "Amrit", "nature": "shubh", "meaning": "very auspicious",
             "good_for": ["all auspicious work"]},
    "Jupiter": {"name": "Shubh", "nature": "shubh", "meaning": "auspicious, highly benefic",
                "good_for": ["investment", "long-term planning", "education", "long-term work"]},
    "Mercury": {"name": "Labh", "nature": "shubh", "meaning": "auspicious, gain",
                "good_for": ["business dealing", "training", "education", "financial decisions", "trading"]},
    "Venus": {"name": "Char", "nature": "shubh", "meaning": "auspicious, movement",
              "good_for": ["travel", "movement", "ongoing or continuous work"]},
    "Sun": {"name": "Udveg", "nature": "ashubh", "meaning": "anxiety, obstacles, restlessness",
            "good_for": ["government work"], "avoid": ["important or big decisions", "interviews"]},
    "Saturn": {"name": "Kaal", "nature": "ashubh", "meaning": "delay and struggle, work repeats",
               "good_for": [], "avoid": ["new work"]},
    "Mars": {"name": "Rog", "nature": "ashubh", "meaning": "health issues, conflicts",
             "good_for": ["defeating enemies", "taking medicine", "treatment"], "avoid": ["new work"]},
}
# Activity words that turn an ashubh choghadiya into a suitable one (S11-3)
CHOGHADIYA_EXCEPTIONS = {
    "Sun": ("government", "govt", "sarkari", "official"),
    "Mars": ("medicine", "treatment", "surgery", "operation", "enemy", "enemies", "court", "police", "competition"),
}
# Activity words that a shubh choghadiya especially suits
CHOGHADIYA_SUITS = {
    "Jupiter": ("invest", "education", "study", "learning", "long-term", "planning", "property", "marriage"),
    "Mercury": ("business", "trade", "trading", "shop", "training", "finance", "financial", "money", "deal"),
    "Venus": ("travel", "journey", "trip", "vehicle", "movement", "transport"),
}


def choghadiyas(vara_1_7: int, sunrise: datetime.datetime, sunset: datetime.datetime,
                next_sunrise: datetime.datetime | None) -> list[dict]:
    first = CHOGHADIYA_ORDER.index(WEEKDAY_LORD[vara_1_7])
    items: list[dict] = []
    day_span = (sunset - sunrise) / 8
    for i in range(8):
        planet = CHOGHADIYA_ORDER[(first + i) % 7]
        s = sunrise + day_span * i
        items.append({"number": i + 1, "part": "day", "planet": planet, **CHOGHADIYA[planet],
                      "start": s.isoformat(timespec="seconds"), "end": (s + day_span).isoformat(timespec="seconds")})
    if next_sunrise:
        night_span = (next_sunrise - sunset) / 8
        idx = first + 5                                   # the 6th day choghadiya
        for i in range(8):
            planet = CHOGHADIYA_ORDER[idx % 7]
            s = sunset + night_span * i
            items.append({"number": i + 9, "part": "night", "planet": planet, **CHOGHADIYA[planet],
                          "start": s.isoformat(timespec="seconds"), "end": (s + night_span).isoformat(timespec="seconds")})
            idx += NIGHT_STEP
    return items


def choghadiya_effect(planet: str, activity_text: str) -> tuple[str | None, str | None]:
    """(bonus, caution) of a choghadiya for an activity (S11-3, S11-4)."""
    c = CHOGHADIYA[planet]
    words = activity_text.lower()
    if c["nature"] == "ashubh":
        if any(w in words for w in CHOGHADIYA_EXCEPTIONS.get(planet, ())):
            return f"{c['name']} choghadiya (suits this work)", None
        return None, f"{c['name']} choghadiya"
    if any(w in words for w in CHOGHADIYA_SUITS.get(planet, ())):
        return f"{c['name']} choghadiya (suits this work)", None
    return f"{c['name']} choghadiya", None
