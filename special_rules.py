"""Session 9 (end) and Session 10 rules of "Panchang and Muhurat.docx".

Session 9:  Panchak - Moon panchak (Moon in Aquarius/Pisces) and Surya (Baan)
            panchak: (Sun's degree in its sign + k) mod 9 == 5, on its weekday.
            (Dur Muhurtam is a time period: see kaal_engine.)
Session 10: Holashtak (Phalgun Shukla 8 to Purnima); Aadal, Vidal and Ravi yoga
            (Moon's nakshatra counted from the Sun's, 28 nakshatras with Abhijit);
            Tripushkar / Dwipushkar yoga; eclipse (grahan) nakshatra avoided for
            6 months; nakshatras holding (or about to receive) a malefic planet;
            weekday + tithi + nakshatra days to avoid; Kul / Akul / Kulakul.
            (The lagna rules of Session 10 are in lagna_rules.py.)
            (Kulik, Kaal Vela, Yamghant and Kantak are time periods: kaal_engine.)

Everything works from the same sidereal (Lahiri) positions as the rest of the engine.

Where the notes are unclear the choices made here are listed, with IDs (S9-x, S10-x),
in DOC_CLARIFICATIONS.md. Keep that file in step when changing a rule.
"""

from __future__ import annotations

import datetime
from functools import lru_cache

import swisseph as swe

import findyourrdaymethod1 as f1

NAK_SPAN = 360.0 / 27.0

# ── 28 nakshatras (with Abhijit) for Aadal / Vidal / Ravi yoga ────────────────
# Counting scheme: see S10-8.
# Abhijit: the last pada of Uttara Ashadha and the first 1/15 of Shravana.
ABHIJIT_START = 276.0 + 40.0 / 60.0          # 276°40'
ABHIJIT_END = 280.0 + 53.0 / 60.0 + 20.0 / 3600.0  # 280°53'20"
NAKSHATRAS_28 = f1.NAKSHATRAS[:21] + ["Abhijit"] + f1.NAKSHATRAS[21:]

AADAL_COUNTS = {2, 7, 9, 14, 16, 21, 23, 28}
VIDAL_COUNTS = {3, 6, 10, 13, 17, 20, 24, 27}
RAVI_COUNTS = {4, 6, 9, 10, 13, 20}


def nakshatra28_index(longitude: float) -> int:
    """0-based index into NAKSHATRAS_28."""
    lon = longitude % 360.0
    if lon < ABHIJIT_START:
        return int(lon / NAK_SPAN)              # Ashwini .. Uttara Ashadha (0..20)
    if lon < ABHIJIT_END:
        return 21                               # Abhijit
    if lon < 22 * NAK_SPAN:
        return 22                               # rest of Shravana
    return int(lon / NAK_SPAN) + 1              # Dhanishta .. Revati (23..27)


def sun_moon_yoga(sun: float, moon: float) -> dict:
    """Aadal / Vidal / Ravi yoga from the Moon's nakshatra counted from the Sun's
    (Sun's nakshatra = 1, 28-nakshatra scheme). Ravi yoga wins when both apply."""
    s, m = nakshatra28_index(sun), nakshatra28_index(moon)
    count = (m - s) % 28 + 1
    ravi = count in RAVI_COUNTS
    aadal = count in AADAL_COUNTS and not ravi
    vidal = count in VIDAL_COUNTS and not ravi
    name = "Ravi" if ravi else ("Aadal" if aadal else ("Vidal" if vidal else None))
    return {
        "count_from_sun": count,
        "sun_nakshatra": NAKSHATRAS_28[s],
        "moon_nakshatra": NAKSHATRAS_28[m],
        "name": name,
        "ravi": ravi,
        "aadal": aadal,
        "vidal": vidal,
    }


# ── Tripushkar / Dwipushkar ────────────────────────────────────────────────────
PUSHKAR_VARAS = {1, 3, 7}            # Sunday, Tuesday, Saturday (krur vaar)
PUSHKAR_TITHI_BASE = {2, 7, 12}      # Bhadra tithis
TRIPUSHKAR_NAKSHATRAS = {"Krittika", "Punarvasu", "Uttara Phalguni", "Vishakha",
                         "Uttara Ashadha", "Purva Bhadrapada"}
DWIPUSHKAR_NAKSHATRAS = {"Mrigashira", "Chitra", "Dhanishta"}  # nakshatras of Mars


def pushkar_yoga(vara_1_7: int, tithi_base: int, nakshatra: str) -> str | None:
    if vara_1_7 not in PUSHKAR_VARAS or tithi_base not in PUSHKAR_TITHI_BASE:
        return None
    if nakshatra in TRIPUSHKAR_NAKSHATRAS:
        return "Tripushkar"
    if nakshatra in DWIPUSHKAR_NAKSHATRAS:
        return "Dwipushkar"
    return None


PUSHKAR_EFFECT = {
    "Tripushkar": "Whatever happens (good or bad) repeats 3 times; work started now may have to be done 3 times.",
    "Dwipushkar": "Whatever happens (good or bad) repeats 2 times; work started now may have to be done twice.",
}


# ── Holashtak ─────────────────────────────────────────────────────────────────

def is_holashtak(amanta_month: str, tithi_1_30: int) -> bool:
    """Phalgun Shukla Ashtami to Phalgun Purnima: avoid all ceremonies."""
    return amanta_month == "Phalguna" and 8 <= tithi_1_30 <= 15


# ── Panchak ───────────────────────────────────────────────────────────────────

def moon_panchak(moon: float) -> bool:
    """Moon in Aquarius or Pisces (from its entry into Aquarius to the end of Revati)."""
    return 300.0 <= moon % 360.0 < 360.0


# What Moon panchak forbids: see S9-5.
MOON_PANCHAK_AVOID = ("cremation", "funeral", "last rites", "antim", "death")

# Weekdays (S9-1), Agni +3 (S9-3), when each applies (S9-4): see DOC_CLARIFICATIONS.md.
# Surya (Baan) panchak: (Sun's degrees in its sign + add) mod 9 == 5, and only on its weekday.
BAAN_PANCHAK = [
    # name, add, weekday (1=Sun), when, activity keywords to avoid, what to avoid
    ("Rog", 6, 1, "night", ("puja", "religious", "spiritual", "mantra", "havan", "sadhana"),
     "religious activity"),
    ("Agni", 3, 3, "day_and_night", ("construction", "foundation", "building"), "construction"),
    ("Raj", 1, 7, "day", ("job", "government", "govt", "administration", "authority"),
     "starting a job, government work"),
    ("Chor", 8, 3, "night", ("travel", "journey", "trip"), "travel"),
    ("Mrityu", 4, 4, "dawn_and_dusk", ("marriage", "wedding", "engagement", "ceremony"),
     "marriage and similar ceremonies"),
]


def baan_panchak(sun: float, vara_1_7: int) -> dict | None:
    """The Baan panchak active today, or None. Degree = completed degrees of the Sun in its sign (S9-2)."""
    degree = int((sun % 360.0) % 30.0)
    for name, add, weekday, when, keywords, avoid in BAAN_PANCHAK:
        if (degree + add) % 9 == 5 and vara_1_7 == weekday:
            return {"name": name, "sun_degree_in_sign": degree, "when": when,
                    "avoid": avoid, "keywords": keywords}
    return None


def activity_matches(activity_text: str, keywords) -> bool:
    text = (activity_text or "").lower()
    return any(k in text for k in keywords)


# ── Weekday + tithi + nakshatra to avoid (end of Session 10) ──────────────────
# Sunday Panchami + Hasta, Monday Shashthi + Mrigashira, ... : avoid the day for good
# work; some name the work to avoid most. Both pakshas: V1. Whole day vs moment: V2.
VARA_TITHI_NAKSHATRA = {
    1: (5, "Hasta", None),
    2: (6, "Mrigashira", None),
    3: (7, "Ashwini", "griha pravesh"),
    4: (8, "Anuradha", None),
    5: (9, "Pushya", "marriage"),
    6: (10, "Revati", None),
    7: (11, "Rohini", "travel"),
}


def vara_tithi_nakshatra(vara_1_7: int, tithi_base: int, nakshatra: str) -> dict | None:
    """The weekday + tithi + nakshatra combination to avoid, if all three meet."""
    tithi, nak, especially = VARA_TITHI_NAKSHATRA[vara_1_7]
    if tithi_base == tithi and nakshatra == nak:
        return {"tithi_base": tithi, "nakshatra": nak, "especially": especially}
    return None


# ── Kul / Akul / Kulakul (end of Session 10, image) ───────────────────────────
# Weekday, tithi and nakshatra (28, with Abhijit) each fall in one group. The image's
# "work" row: Kul - conflict, court case, protest, war, fight; Akul - fight: success,
# victory; Kulakul - compromise, settlement, peace. How they are used: K1-K4.
KUL_VARA = {3: "Kul", 6: "Kul", 1: "Akul", 2: "Akul", 5: "Akul", 7: "Akul", 4: "Kulakul"}
KUL_TITHI = {4: "Kul", 8: "Kul", 12: "Kul", 14: "Kul", 2: "Kulakul", 6: "Kulakul", 10: "Kulakul"}
KUL_NAKSHATRA = {
    **dict.fromkeys(["Ashwini", "Krittika", "Mrigashira", "Pushya", "Magha", "Purva Phalguni",
                     "Chitra", "Vishakha", "Jyeshtha", "Purva Ashadha", "Shravana",
                     "Purva Bhadrapada"], "Kul"),
    **dict.fromkeys(["Bharani", "Rohini", "Punarvasu", "Ashlesha", "Uttara Phalguni", "Hasta",
                     "Swati", "Anuradha", "Uttara Ashadha", "Dhanishta", "Uttara Bhadrapada",
                     "Revati"], "Akul"),
    **dict.fromkeys(["Ardra", "Mula", "Shatabhisha", "Abhijit"], "Kulakul"),
}
CONFLICT_WORK = ("court", "legal", "case", "competition", "opponent", "victory", "war", "fight",
                 "conflict", "military", "rally", "debate", "protest")
SETTLEMENT_WORK = ("settle", "compromise", "peace", "reconcil", "treaty", "mediation")


def kul_akul(vara_1_7: int, tithi_base: int, moon: float) -> dict:
    """Group of the weekday, tithi and nakshatra, and the group most of them share."""
    groups = {
        "vara": KUL_VARA[vara_1_7],
        "tithi": KUL_TITHI.get(tithi_base, "Akul"),        # odd tithis and 15: Akul (K2)
        "nakshatra": KUL_NAKSHATRA[NAKSHATRAS_28[nakshatra28_index(moon)]],
    }
    values = list(groups.values())
    best = max(set(values), key=values.count)
    groups["overall"] = best if values.count(best) >= 2 else "Mixed"
    return groups


def kul_akul_effect(groups: dict, activity_text: str) -> tuple[str | None, str | None]:
    """(bonus, caution) for conflict or settlement work: K3."""
    overall = groups["overall"]
    if activity_matches(activity_text, SETTLEMENT_WORK):
        if overall == "Kulakul":
            return "Kulakul: settlement and peace", None
        if overall == "Kul":
            return None, "Kul: leads to conflict"
    elif activity_matches(activity_text, CONFLICT_WORK):
        if overall == "Akul":
            return "Akul: success, victory", None
        if overall == "Kulakul":
            return None, "Kulakul: ends in compromise"
    return None, None


# ── Eclipse (grahan) nakshatras, avoided for 6 months ─────────────────────────
# All eclipses worldwide, visibility not checked: see S10-7.
GRAHAN_AVOID_DAYS = 183
_FLAGS = swe.FLG_MOSEPH


def _jd(dt: datetime.datetime) -> float:
    return f1._utc_julian_day(dt)


def _revjul_utc(jd: float) -> datetime.datetime:
    y, m, d, h = swe.revjul(jd)
    return datetime.datetime(y, m, d) + datetime.timedelta(hours=h)


def _nakshatra(longitude: float) -> str:
    return f1.NAKSHATRAS[int((longitude % 360.0) / NAK_SPAN)]


@lru_cache(maxsize=512)
def _eclipses_before(day: datetime.date) -> tuple:
    """Solar and lunar eclipses in the GRAHAN_AVOID_DAYS before `day` (UTC midnight)."""
    end = datetime.datetime.combine(day, datetime.time())
    limit = _jd(end) - GRAHAN_AVOID_DAYS
    found = []
    for kind in ("solar", "lunar"):
        jd = _jd(end)
        while True:
            if kind == "solar":
                _ret, tret = swe.sol_eclipse_when_glob(jd, _FLAGS, 0, True)
            else:
                _ret, tret = swe.lun_eclipse_when(jd, _FLAGS, 0, True)
            peak = tret[0]
            if peak < limit:
                break
            when = _revjul_utc(peak)
            body = f1.sun_longitude(when) if kind == "solar" else f1.moon_longitude(when)
            found.append((kind, when.date().isoformat(), _nakshatra(body)))
            jd = peak - 1.0
    return tuple(sorted(found, key=lambda e: e[1]))


def grahan_nakshatras(day: datetime.date) -> list[dict]:
    """Eclipses of the last 6 months and the nakshatra each one fell in (Sun's for a
    solar eclipse, Moon's for a lunar one). Those nakshatras are avoided for muhurat."""
    return [{"type": k, "date": d, "nakshatra": n} for k, d, n in _eclipses_before(day)]


# ── Nakshatras holding a malefic planet ───────────────────────────────────────
# Planets (S10-6); neighbouring nakshatras not avoided (S10-4); no Moon exception (S10-5).
MALEFICS = {"Sun": swe.SUN, "Mars": swe.MARS, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE}


def _sidereal(jd: float, body: int) -> float:
    f1.ensure_lahiri()
    pos, _ = swe.calc_ut(jd, body, swe.FLG_SIDEREAL | _FLAGS)
    return pos[0] % 360.0


@lru_cache(maxsize=512)
def _malefic_positions(day: datetime.date) -> tuple:
    """(planet, nakshatra now, nakshatra in 1 day) at UTC noon of `day`."""
    noon = datetime.datetime.combine(day, datetime.time(12))
    jd = _jd(noon)
    out = []
    for name, body in MALEFICS.items():
        now, later = _sidereal(jd, body), _sidereal(jd + 1.0, body)
        out.append((name, _nakshatra(now), _nakshatra(later)))
        if name == "Rahu":
            out.append(("Ketu", _nakshatra(now + 180.0), _nakshatra(later + 180.0)))
    return tuple(out)


def malefic_nakshatras(day: datetime.date) -> list[dict]:
    """Nakshatras a malefic (Sun, Mars, Saturn, Rahu, Ketu) is in, or enters within a day."""
    items = []
    for planet, now, later in _malefic_positions(day):
        items.append({"planet": planet, "nakshatra": now, "entering": False})
        if later != now:
            items.append({"planet": planet, "nakshatra": later, "entering": True})
    return items


def avoided_nakshatras(day: datetime.date) -> dict[str, str]:
    """nakshatra -> reason, for the grahan and malefic rules."""
    out: dict[str, str] = {}
    for e in grahan_nakshatras(day):
        out.setdefault(e["nakshatra"], f"{e['type'].capitalize()} eclipse nakshatra ({e['date']})")
    for m in malefic_nakshatras(day):
        verb = "entering" if m["entering"] else "in"
        out.setdefault(m["nakshatra"], f"{m['planet']} {verb} {m['nakshatra']}")
    return out


# ── One call for the day-details and the search ───────────────────────────────

def day_summary(day: datetime.date, vara_1_7: int, sun: float, moon: float,
                tithi_1_30: int, tithi_base: int, amanta_month: str) -> dict:
    nakshatra = _nakshatra(moon)
    yoga = sun_moon_yoga(sun, moon)
    pushkar = pushkar_yoga(vara_1_7, tithi_base, nakshatra)
    baan = baan_panchak(sun, vara_1_7)
    avoided = avoided_nakshatras(day)
    return {
        "holashtak": is_holashtak(amanta_month, tithi_1_30),
        "sun_moon_yoga": yoga,
        "pushkar_yoga": {"name": pushkar, "effect": PUSHKAR_EFFECT[pushkar]} if pushkar else None,
        "moon_panchak": moon_panchak(moon),
        "baan_panchak": {k: v for k, v in baan.items() if k != "keywords"} if baan else None,
        "grahan_nakshatras": grahan_nakshatras(day),
        "malefic_nakshatras": malefic_nakshatras(day),
        "moon_nakshatra_avoided": avoided.get(nakshatra),
        "vara_tithi_nakshatra": vara_tithi_nakshatra(vara_1_7, tithi_base, nakshatra),
        "kul_akul": kul_akul(vara_1_7, tithi_base, moon),
    }
