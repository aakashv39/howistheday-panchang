"""Tithi Pravesh (TP): the yearly chart cast when the Sun and the Moon return to the angular distance they had at
birth. The rules follow "Tithi Pravesh.docx" (classes 1-4); open choices are listed in DOC_CLARIFICATIONS.md
under "Tithi Pravesh" with their TP-ids.

Main entry: build_tithi_pravesh(...) -> dict (used by POST /api/tithi-pravesh).
"""

from __future__ import annotations

import datetime

import swisseph as swe

import findyourrdaymethod1 as f1
from hora_engine import CHALDEAN_ORDER, WEEKDAY_LORD
from panchang_calculator import (
    RASHI_NAMES,
    VARA_NAMES,
    _compute_sunrise_sunset_local,
    _jd_to_utc_datetime,
    _resolve_location,
    build_panchang_snapshot,
)

VERSION = "1.0.0"
SYNODIC = 29.530588853

PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY, "Jupiter": swe.JUPITER,
          "Venus": swe.VENUS, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE}
SIGN_LORD = {1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury", 7: "Venus", 8: "Mars",
             9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter"}

# Parashari special aspects (houses counted from the planet; every planet also aspects the 7th).
# TP-9: Rahu and Ketu are taken without aspects (conjunction only).
SPECIAL_ASPECTS = {"Mars": (4, 8), "Jupiter": (5, 9), "Saturn": (3, 10)}

# Natural friendship (standard Parashari table) for hora lord / vaar lord comparisons (class 4).
FRIENDS = {
    "Sun": ({"Moon", "Mars", "Jupiter"}, {"Venus", "Saturn"}),
    "Moon": ({"Sun", "Mercury"}, set()),
    "Mars": ({"Sun", "Moon", "Jupiter"}, {"Mercury"}),
    "Mercury": ({"Sun", "Venus"}, {"Moon"}),
    "Jupiter": ({"Sun", "Moon", "Mars"}, {"Mercury", "Venus"}),
    "Venus": ({"Mercury", "Saturn"}, {"Sun", "Moon"}),
    "Saturn": ({"Mercury", "Venus"}, {"Sun", "Moon", "Mars"}),
}

# ── class 1 ───────────────────────────────────────────────────────────────────
ELEMENT_AREAS = {
    "vaar": {"element": "Fire", "governs": "physical activity"},
    "tithi": {"element": "Water", "governs": "relationships and prosperity"},
    "nakshatra": {"element": "Air", "governs": "the mind"},
    "yoga": {"element": "Akash", "governs": "purpose of life, health and spiritual growth"},
    "karana": {"element": "Earth", "governs": "professional achievement, wealth, work and profession"},
    "hora": {"element": None, "governs": "wealth and sustainability (the game changer, final authority)"},
}

# ── class 2: dagdha (dred) rashis per tithi of the paksha (Purnima / Amavasya: none) ─────────────────────
DAGDHA_RASHI = {1: (7, 10), 2: (9, 12), 3: (5, 10), 4: (2, 11), 5: (3, 6), 6: (1, 5), 7: (4, 9), 8: (3, 6),
                9: (5, 8), 10: (5, 8), 11: (9, 12), 12: (7, 10), 13: (2, 5), 14: (3, 6, 9, 12)}

TITHI_GROUPS = {
    "Nanda": {"tithis": (1, 6, 11), "element": "Fire", "nature": "natural leader, outgoing, action oriented"},
    "Bhadra": {"tithis": (2, 7, 12), "element": "Earth", "nature": "stability, hard work, long-term planning"},
    "Jaya": {"tithis": (3, 8, 13), "element": "Akash", "nature": "creative, travel, communication, intellect"},
    "Rikta": {"tithis": (4, 9, 14), "element": "Water", "nature": "emotional, challenging (no auspicious work)"},
    "Purna": {"tithis": (5, 10, 15), "element": "Air", "nature": "spiritual, knowledge seeking"},
}

# House of the TP lagna counted from the birth lagna -> amsha (class 2)
AMSHA = {
    1: ("Lagnamsha", "a year to look after yourself and your health; a new journey starts"),
    2: ("Dhanamsha", "focus on family, money, speech and food"),
    3: ("Vikramamsha", "courage, desires, siblings, documentation; the subconscious mind is active"),
    4: ("Sukhamsha", "property, land, peace of mind, mother"),
    5: ("Putramsha", "entertainment, trading and speculation, education, gaining knowledge; past-life merit gives results"),
    6: ("Rogamsha (Shashthamsha)", "watch the daily routine; hospital, accidents, service to society; the job takes much time"),
    7: ("Daramsha", "relationships, business, marriage; recognition in the public domain"),
    8: ("Ashtamsha", "heritage, occult, insurance, sudden change, transformation; the best way is to learn"),
    9: ("Bhagyamsha", "luck, spiritual journey, long-distance travel"),
    10: ("Karmamsha", "fame, name and status"),
    11: ("Labhamsha", "profit, gains, friendships, fulfilment of desires"),
    12: ("Vyayamsha", "foreign trips, losses, investment, isolation, meditation, bedroom life"),
}

# Living significations per house, used for the dagdha rashi warning (TP-4)
HOUSE_PEOPLE = {1: "self", 2: "family members", 3: "younger siblings", 4: "mother", 5: "children", 6: "maternal relatives and employees",
                7: "spouse or business partner", 8: "in-laws", 9: "father and teachers", 10: "seniors and employer",
                11: "elder siblings and friends", 12: "people far away"}

# ── class 3: jyotirlinga per rashi (TP-6: read for the TP lagna) ────────────────────────────────────────
JYOTIRLINGA = {1: ("Sun", "Rameshwaram"), 2: ("Moon", "Somnath"), 3: ("Rahu", "Nageshwar"), 4: ("Jupiter", "Omkareshwar"),
               5: (None, "Vaidyanath"), 6: ("Mercury", "Mallikarjuna"), 7: ("Saturn", "Mahakaleshwar (Ujjain)"),
               8: ("Ketu", "Grishneshwar"), 9: ("Jupiter, Ketu", "Kashi Vishwanath"), 10: ("Mars", "Bhimashankar"),
               11: ("Saturn", "Kedarnath"), 12: ("Venus", "Trimbakeshwar")}

NATURAL_BENEFIC = {"Jupiter", "Venus"}          # Moon and Mercury are checked (class 3)
NATURAL_MALEFIC = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
SOFT = {"Moon", "Mercury", "Jupiter", "Venus"}  # class 3 table: soft vs cruel
CRUEL = {"Mars", "Saturn", "Sun"}

# General karakatva of the hora lord (TP-8: standard significations, the notes only say "natural karak tatva")
KARAKA = {"Sun": "authority, government, father, name and vitality",
          "Moon": "mind, mother, public, travel and emotions",
          "Mars": "energy, property, land, siblings and courage",
          "Mercury": "intellect, business, communication, education and documents",
          "Jupiter": "wisdom, children, teachers, growth and finance",
          "Venus": "relationships, marriage, comforts, vehicles and the arts",
          "Saturn": "work, discipline, service, long-term effort and delays"}

KENDRA, TRIKONA, DUSTHANA = {1, 4, 7, 10}, {1, 5, 9}, {6, 8, 12}


# ── astronomy ────────────────────────────────────────────────────────────────

def _utc_of(jd: float) -> datetime.datetime:
    return _jd_to_utc_datetime(jd).replace(tzinfo=None)


def _naive(x):
    return x.replace(tzinfo=None) if x is not None else None


def _jd(utc: datetime.datetime) -> float:
    return swe.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60 + utc.second / 3600 + utc.microsecond / 3.6e9)


def _lon(jd: float, name: str) -> tuple[float, float]:
    f1.ensure_lahiri()
    if name == "Ketu":
        lon, sp = _lon(jd, "Rahu")
        return (lon + 180.0) % 360.0, sp
    res, _ = swe.calc_ut(jd, BODIES[name], swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED)
    return res[0] % 360.0, res[3]


def _elong(jd: float) -> float:
    return (_lon(jd, "Moon")[0] - _lon(jd, "Sun")[0]) % 360.0


def _sign(lon: float) -> int:
    return int(lon // 30) + 1


def _house(lagna_sign: int, sign: int) -> int:
    return (sign - lagna_sign) % 12 + 1


def chart(utc: datetime.datetime, lat: float, lon: float) -> dict:
    """Sidereal (Lahiri) whole-sign chart."""
    f1.ensure_lahiri()
    jd = _jd(utc)
    _c, ascmc = swe.houses_ex(jd, lat, lon, b"P", swe.FLG_SIDEREAL)
    asc = ascmc[0] % 360.0
    ls = _sign(asc)
    planets = {}
    for p in PLANETS:
        lo, sp = _lon(jd, p)
        nak = int(lo / (360 / 27)) + 1
        planets[p] = {"longitude": round(lo, 4), "sign": _sign(lo), "sign_name": RASHI_NAMES[_sign(lo) - 1],
                      "degree": round(lo % 30, 2), "house": _house(ls, _sign(lo)),
                      "retrograde": p not in ("Rahu", "Ketu") and sp < 0,
                      "nakshatra": f1.NAKSHATRAS[nak - 1], "nakshatra_1_27": nak}
    return {"lagna": {"longitude": round(asc, 4), "sign": ls, "sign_name": RASHI_NAMES[ls - 1], "degree": round(asc % 30, 2),
                      "lord": SIGN_LORD[ls]}, "planets": planets}


def _solar_return(sun_lon: float, near: datetime.datetime) -> datetime.datetime:
    """UTC moment near `near` when the sidereal Sun is back at sun_lon."""
    jd = _jd(near)
    for _ in range(50):
        d = ((sun_lon - _lon(jd, "Sun")[0] + 180) % 360) - 180
        if abs(d) < 1e-6:
            break
        jd += d / 0.9856
    return _utc_of(jd)


def _elong_root(target: float, jd0: float) -> float:
    """Moment nearest jd0 (within ~half a synodic month) when the Sun-Moon elongation equals target."""
    jd = jd0
    for _ in range(60):
        d = ((target - _elong(jd) + 180) % 360) - 180
        if abs(d) < 1e-7:
            break
        jd += d / 12.19
    return jd


def tp_moment(birth_utc: datetime.datetime, year: int) -> tuple[datetime.datetime, list[str]]:
    """The TP of `year`: the elongation return while the Sun is in its birth sign, nearest the solar return (TP-1)."""
    jb = _jd(birth_utc)
    e0, sun0 = _elong(jb), _lon(jb, "Sun")[0]
    sr = _solar_return(sun0, birth_utc.replace(year=year, month=birth_utc.month, day=min(birth_utc.day, 28)))
    jsr = _jd(sr)
    cands = []
    for k in (-1, 0, 1):
        j = _elong_root(e0, jsr + k * SYNODIC)
        if all(abs(j - c) > 2 for c in cands):
            cands.append(j)
    in_sign = [j for j in cands if _sign(_lon(j, "Sun")[0]) == _sign(sun0)]
    notes = []
    pool = in_sign or cands
    if not in_sign:
        notes.append("the tithi did not return while the Sun was in its birth sign this year; the return nearest the solar return is used")
    elif len(in_sign) > 1:
        notes.append("the tithi returned twice while the Sun was in its birth sign; the one nearest the solar return is used")
    best = min(pool, key=lambda j: abs(j - jsr))
    return _utc_of(best), notes


def monthly_moments(tp_utc: datetime.datetime, next_tp_utc: datetime.datetime) -> list[datetime.datetime]:
    """Start of each TP month: every return of the same elongation from this TP up to the next one."""
    e0 = _elong(_jd(tp_utc))
    out, j = [tp_utc], _jd(tp_utc)
    while True:
        j = _elong_root(e0, j + SYNODIC)
        if j >= _jd(next_tp_utc) - 2:
            break
        out.append(_utc_of(j))
    return out


# ── relations ────────────────────────────────────────────────────────────────

def aspects(planet: str, from_house: int) -> set[int]:
    if planet in ("Rahu", "Ketu"):
        return set()
    hs = {7, *SPECIAL_ASPECTS.get(planet, ())}
    return {(from_house + h - 2) % 12 + 1 for h in hs}


def connected_planets(ch: dict, planet: str) -> dict[str, list[str]]:
    """Planets linked to `planet` by conjunction or aspect (either way)."""
    ps = ch["planets"]
    h = ps[planet]["house"]
    out: dict[str, list[str]] = {}
    for q, v in ps.items():
        if q == planet:
            continue
        how = []
        if v["house"] == h:
            how.append("conjunction")
        if h in aspects(q, v["house"]):
            how.append(f"aspected by {q}")
        if v["house"] in aspects(planet, h):
            how.append(f"aspects {q}")
        if how:
            out[q] = how
    return out


def lordships(lagna_sign: int, planet: str) -> list[int]:
    return sorted(_house(lagna_sign, s) for s, lord in SIGN_LORD.items() if lord == planet)


def functional_nature(lagna_sign: int, planet: str) -> str:
    """TP-5: trikona lord (1, 5, 9) = benefic; else lord of 3/6/8/11 = malefic (no 8th-lord blemish for Sun and Moon);
    else neutral (kendra, 2nd, 12th lords)."""
    hs = set(lordships(lagna_sign, planet))
    if hs & TRIKONA:
        return "benefic"
    bad = {3, 6, 11} | ({8} if planet not in ("Sun", "Moon") else set())
    if hs & bad:
        return "malefic"
    return "neutral"


def natural_nature(ch: dict, planet: str, paksha: str) -> str:
    if planet in NATURAL_BENEFIC:
        return "benefic"
    if planet == "Moon":
        return "benefic" if paksha == "Shukla" else "mediocre"
    if planet == "Mercury":
        with_mal = [q for q in connected_planets(ch, "Mercury") if q in NATURAL_MALEFIC]
        return "mediocre" if with_mal else "benefic"
    return "malefic"


def relation(a: str, b: str) -> str:
    if a == b:
        return "same"
    fr, en = FRIENDS.get(a, (set(), set()))
    return "friend" if b in fr else "enemy" if b in en else "neutral"


def _placement(h: int) -> str:
    return "kendra/trikona" if h in KENDRA | TRIKONA else "6/8/12" if h in DUSTHANA else "other"


# ── the report ───────────────────────────────────────────────────────────────

def _vedic_day(local: datetime.datetime, lat: float, lon: float, tz: float) -> tuple[int, datetime.datetime | None,
                                                                                    datetime.datetime | None, datetime.datetime | None]:
    """Weekday 1-7 counted from sunrise, plus that day's sunrise, sunset and next sunrise."""
    def rs(d):
        a, b, _ = _compute_sunrise_sunset_local(d, lat, lon, tz)
        return _naive(a), _naive(b)
    rise, sset = rs(local.date())
    day = local.date()
    if rise and local < rise:
        day = day - datetime.timedelta(days=1)
        rise, sset = rs(day)
    nxt, _s = rs(day + datetime.timedelta(days=1))
    vara = ((day.weekday() + 1) % 7) + 1
    return vara, rise, sset, nxt


def _hora_lord(local: datetime.datetime, vara: int, rise, sset, nxt) -> str | None:
    if not (rise and sset and nxt):
        return None
    if rise <= local < sset:
        n = min(12, int((local - rise) / ((sset - rise) / 12)) + 1)
    else:
        n = 12 + min(12, int((local - sset) / ((nxt - sset) / 12)) + 1)
    start = CHALDEAN_ORDER.index(WEEKDAY_LORD[vara])
    return CHALDEAN_ORDER[(start + n - 1) % 7]


def _planet_eval(name: str, bc: dict, tp: dict, paksha: str) -> dict:
    """Class 3 table for a lord: natural and functional nature (birth / TP), placement, links with benefics."""
    h = tp["planets"][name]["house"]
    conn = connected_planets(tp, name)
    nb = sorted(q for q in conn if q in NATURAL_BENEFIC or (q == "Moon" and paksha == "Shukla"))
    nm = sorted(q for q in conn if q in NATURAL_MALEFIC)
    fb, ft = functional_nature(bc["lagna"]["sign"], name), functional_nature(tp["lagna"]["sign"], name)
    nat = natural_nature(tp, name, paksha)
    score, reasons = 0, []
    if nat == "benefic":
        score += 1; reasons.append("natural benefic")
    elif nat == "malefic":
        score -= 1; reasons.append("natural malefic: a tougher year")
    else:
        reasons.append(f"{name} is mediocre here (class 3: Moon/Mercury checked)")
    for label, fnat in (("birth chart", fb), ("TP chart", ft)):
        if fnat == "benefic":
            score += 1; reasons.append(f"functional benefic in the {label}")
        elif fnat == "malefic":
            score -= 1; reasons.append(f"functional malefic in the {label}: results reduce")
    pl = _placement(h)
    if pl == "kendra/trikona":
        score += 1; reasons.append(f"in house {h} (kendra/trikona): the good results grow stronger")
    elif pl == "6/8/12":
        score -= 1; reasons.append(f"in house {h} (6/8/12): gives the effects of that house")
    if nb:
        score += 1; reasons.append(f"linked with natural benefics {', '.join(nb)}: positive")
    if nm:
        score -= 1; reasons.append(f"linked with natural malefics {', '.join(nm)}: problems")
    verdict = "very good" if score >= 3 else "good" if score >= 1 else "mixed" if score == 0 else "difficult"
    return {"planet": name, "natural": nat, "functional_birth": fb, "functional_tp": ft, "tp_house": h, "placement": pl,
            "soft_or_cruel": "soft" if name in SOFT else "cruel" if name in CRUEL else None,
            "linked_benefics": nb, "linked_malefics": nm, "connections": conn, "score": score, "verdict": verdict,
            "reasons": reasons}


def build_tithi_pravesh(birth_datetime_local: str, birth_place: str = "", birth_latitude: float | None = None,
                        birth_longitude: float | None = None, birth_timezone_offset_hours: float | None = None,
                        year: int | None = None, for_date: str | None = None, place: str | None = None,
                        latitude: float | None = None, longitude: float | None = None,
                        timezone_offset_hours: float | None = None) -> dict:
    notes: list[str] = []
    b_local = datetime.datetime.fromisoformat(str(birth_datetime_local)).replace(tzinfo=None)
    blat, blon, btz, *_ = _resolve_location(birth_place or "", birth_latitude, birth_longitude, birth_timezone_offset_hours)
    b_utc = b_local - datetime.timedelta(hours=btz)
    # TP-2: the TP chart is cast for where the person lives now; birth place when not given
    if place or latitude is not None:
        lat, lon, tz, *_ = _resolve_location(place or "", latitude, longitude, timezone_offset_hours)
        where = place or f"{lat:.2f}, {lon:.2f}"
    else:
        lat, lon, tz, where = blat, blon, btz, birth_place or f"{blat:.2f}, {blon:.2f}"
        notes.append("TP chart cast for the birth place (no current place given)")

    if year is None:   # the TP year that is running on for_date (default today)
        ref = datetime.datetime.fromisoformat(for_date) if for_date else datetime.datetime.now()
        y = ref.year
        t, _ = tp_moment(b_utc, y)
        year = y if t + datetime.timedelta(hours=tz) <= ref else y - 1
    if year < b_local.year + 1:
        raise ValueError("year must be after the birth year")
    tp_utc, n1 = tp_moment(b_utc, year)
    next_utc, _ = tp_moment(b_utc, year + 1)
    notes += n1
    tp_local = tp_utc + datetime.timedelta(hours=tz)

    bc, tp = chart(b_utc, blat, blon), chart(tp_utc, lat, lon)
    snap = build_panchang_snapshot(tp_local.isoformat(timespec="seconds"), where, lat, lon, tz, "exact_time")
    bsnap = build_panchang_snapshot(b_local.isoformat(timespec="seconds"), birth_place or "", blat, blon, btz, "exact_time")
    paksha, tip = snap.paksha, snap.tithi_in_paksha_1_15

    # class 1: the five elements and the hora at the TP moment
    vara, rise, sset, nxt = _vedic_day(tp_local, lat, lon, tz)
    vaar_lord = WEEKDAY_LORD[vara]
    hora = _hora_lord(tp_local, vara, rise, sset, nxt)
    bvara, brise, bsset, bnxt = _vedic_day(b_local, blat, blon, btz)
    birth_hora = _hora_lord(b_local, bvara, brise, bsset, bnxt)

    # class 4: nakshatra of the TP Moon vs the birth Moon
    dm = ((tp["planets"]["Moon"]["longitude"] - bc["planets"]["Moon"]["longitude"] + 180) % 360) - 180
    nb, nt = bc["planets"]["Moon"]["nakshatra_1_27"], tp["planets"]["Moon"]["nakshatra_1_27"]
    if nb == nt:
        nak = ("Brahma", "the year continues as it has been going")
    elif dm > 0:
        nak = ("Vishnu", "growth this year")
    else:
        nak = ("Rudra", "chances of setbacks and issues")

    # class 2: tithi group and dagdha rashis
    group = next((g for g, v in TITHI_GROUPS.items() if tip in v["tithis"]), None)
    dagdha = []
    if tip in DAGDHA_RASHI and not (paksha == "Krishna" and tip == 15):
        for s in DAGDHA_RASHI[tip]:
            h = _house(tp["lagna"]["sign"], s)
            retro = [p for p, v in tp["planets"].items() if v["sign"] == s and v["retrograde"]]
            if retro:
                effect = f"held back: retrograde {', '.join(retro)} in this sign stops the negative effect"
            elif h in DUSTHANA:
                effect = "good: the bad sign falls in a bad house (6/8/12), so bad cancels bad"
            else:
                effect = f"possible problems this year through {HOUSE_PEOPLE[h]} (house {h})"
            dagdha.append({"sign": s, "sign_name": RASHI_NAMES[s - 1], "tp_house": h, "retrograde_planets": retro,
                           "effect": effect})

    # class 2: amsha (TP lagna counted from the birth lagna) and the reverse view
    am_h = _house(bc["lagna"]["sign"], tp["lagna"]["sign"])
    b_lord = bc["lagna"]["lord"]
    b_lord_h = tp["planets"][b_lord]["house"]
    reverse = {"birth_lagna_in_tp_house": _house(tp["lagna"]["sign"], bc["lagna"]["sign"]),
               "birth_lagna_lord": b_lord, "birth_lagna_lord_tp_house": b_lord_h,
               "birth_lagna_lord_with": sorted(connected_planets(tp, b_lord)),
               "focus": [AMSHA[_house(tp["lagna"]["sign"], bc["lagna"]["sign"])][1], AMSHA[b_lord_h][1]]}

    # class 3: vaar lord; class 4: hora lord
    vaar = _planet_eval(vaar_lord, bc, tp, paksha)
    hora_eval = _planet_eval(hora, bc, tp, paksha) if hora else None
    events = []
    if hora:
        for q, how in connected_planets(tp, hora).items():
            hs = lordships(tp["lagna"]["sign"], q)
            if hs:
                events.append({"planet": q, "how": how, "lord_of_tp_houses": hs,
                               "areas": [AMSHA[h][1] for h in hs]})
        hora_eval.update({
            "karakatva": KARAKA.get(hora), "lord_of_tp_houses": lordships(tp["lagna"]["sign"], hora),
            "nakshatra": tp["planets"][hora]["nakshatra"],
            "relation_with_vaar_lord": relation(hora, vaar_lord),
            "birth_hora_lord": birth_hora,
            "relation_with_birth_hora_lord": relation(hora, birth_hora) if birth_hora else None,
            "events_through_connected_planets": events})

    # class 4: lagna lords of both charts
    t_lord = tp["lagna"]["lord"]
    mutual = _house(tp["planets"][t_lord]["sign"], tp["planets"][b_lord]["sign"])
    lag_ok = mutual in (1, 3, 4, 5, 7, 9, 10, 11)
    # class 4: planets within 5 degrees of the TP lagna degree
    near = [p for p, v in tp["planets"].items()
            if abs(((v["longitude"] - tp["lagna"]["longitude"] + 180) % 360) - 180) <= 5]
    # class 4: afflicted houses -> months to be careful (TP-7)
    afflicted = []
    for h in range(1, 13):
        occ = [p for p, v in tp["planets"].items() if v["house"] == h]
        asp = [p for p, v in tp["planets"].items() if h in aspects(p, v["house"])]
        mal = sorted({p for p in occ + asp if p in NATURAL_MALEFIC})
        ben = sorted({p for p in occ + asp if p in NATURAL_BENEFIC})
        if len(mal) >= 2 and not ben:
            afflicted.append({"house": h, "month": h, "malefics": mal, "area": AMSHA[h][1]})

    # class 4: important month (house of the hora lord) and the 3 most important days in it
    months = monthly_moments(tp_utc, next_utc)
    month_list = [{"month": i + 1, "starts_local": (m + datetime.timedelta(hours=tz)).isoformat(timespec="minutes"),
                   "ends_local": ((months[i + 1] if i + 1 < len(months) else next_utc) + datetime.timedelta(hours=tz)
                                  ).isoformat(timespec="minutes")} for i, m in enumerate(months)]
    important = None
    if hora:
        mi = tp["planets"][hora]["house"]
        if mi <= len(months):
            m_utc = months[mi - 1]
            mch = chart(m_utc, lat, lon)
            hh = mch["planets"][hora]["house"]
            d0 = m_utc + datetime.timedelta(days=(hh - 1) * 2.5, hours=tz)
            important = {"month": mi, "month_starts_local": month_list[mi - 1]["starts_local"],
                         "hora_lord_house_in_month_chart": hh,
                         "days_from_local": d0.isoformat(timespec="minutes"),
                         "days_to_local": (d0 + datetime.timedelta(days=2.5)).isoformat(timespec="minutes")}

    jl_planet, jl_temple = JYOTIRLINGA[tp["lagna"]["sign"]]
    return {
        "version": VERSION,
        "tool_name": "tithi_pravesh",
        "year": year,
        "tithi_pravesh": {"moment_local": tp_local.isoformat(timespec="seconds"), "moment_utc": tp_utc.isoformat(timespec="seconds"),
                          "place": where, "latitude": lat, "longitude": lon, "timezone_offset_hours": tz,
                          "next_tithi_pravesh_local": (next_utc + datetime.timedelta(hours=tz)).isoformat(timespec="seconds"),
                          "advice": "Make this the most important day of your year: renew your 'subscription' with a prayer "
                                    "at a Shiva temple or to your lagna lord."},
        "birth": {"tithi": bsnap.tithi_name, "paksha": bsnap.paksha, "nakshatra": bsnap.nakshatra_name,
                  "vaar_lord": WEEKDAY_LORD[bvara], "hora_lord": birth_hora, "chart": bc},
        "tp_chart": tp,
        "panchang": {
            "vaar": {"name": VARA_NAMES[vara - 1], "lord": vaar_lord, **ELEMENT_AREAS["vaar"]},
            "tithi": {"name": snap.tithi_name, "paksha": paksha, "tithi_in_paksha": tip, **ELEMENT_AREAS["tithi"]},
            "nakshatra": {"name": snap.nakshatra_name, **ELEMENT_AREAS["nakshatra"]},
            "yoga": {"name": snap.yoga_name, **ELEMENT_AREAS["yoga"]},
            "karana": {"name": snap.karana_name, **ELEMENT_AREAS["karana"]},
            "hora": {"lord": hora, **ELEMENT_AREAS["hora"]},
        },
        "tithi_group": {"group": group, **({k: v for k, v in TITHI_GROUPS[group].items() if k != "tithis"} if group else {})},
        "dagdha_rashis": dagdha,
        "amsha": {"tp_lagna_house_from_birth_lagna": am_h, "name": AMSHA[am_h][0], "focus": AMSHA[am_h][1], "reverse": reverse},
        "nakshatra_trend": {"birth": bc["planets"]["Moon"]["nakshatra"], "tp": tp["planets"]["Moon"]["nakshatra"],
                            "deity": nak[0], "meaning": nak[1]},
        "vaar_lord": vaar,
        "hora_lord": hora_eval,
        "lagna_lords": {"birth_lagna_lord": b_lord, "tp_lagna_lord": t_lord, "birth_lord_house_from_tp_lord": mutual,
                        "verdict": "good year: the two lagna lords sit well from each other" if lag_ok
                        else "harder year: the two lagna lords sit in 6/8/12 or 2nd from each other"},
        "planets_near_tp_lagna": near,
        "afflicted_houses": afflicted,
        "important_month": important,
        "months": month_list,
        "remedy": {"jyotirlinga": jl_temple, "planet": jl_planet, "for_sign": RASHI_NAMES[tp["lagna"]["sign"] - 1],
                   "note": "jyotirlinga for the TP lagna sign (class 3)"},
        "not_included": ["Ashtakavarga comparison (birth vs TP) per house", "Tithi Ashtottari dasha",
                         "Tithi Pravesh in divisional charts", "monthly hora lord", "daily chart prediction"],
        "notes": notes,
    }
