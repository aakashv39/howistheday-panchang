"""Full day Panchang for one date and place (sunrise to next sunrise).

Everything the notes list for a day in one response: the five elements with
start/end times, tithi group/lord/strength, sukshma tithi, solar and lunar
month, Ritu, Ayana, year lord, Rahu Kaal / Yamaganda / Gulika (day and night),
Abhijit, Badra (lok, mukh, puchh, direction), Varjyam, gandanta, the 30
muhurtas and the 24 horas.
"""

import datetime

import astro_time
import findyourrdaymethod1 as f1
import kaal_engine
import planet_rules
import lagna_rules
import special_rules as sr
from karana_engine import (
    BADRA_DIRECTION,
    BADRA_LOK_BY_MOON_RASHI,
    BADRA_MUKH_GATI,
    BADRA_MUKH_QUARTER,
    BADRA_PUCHH_GATI,
    BADRA_PUCHH_QUARTER,
    KARANA_GATI,
)
from nakshatra_engine import (
    GANDANT_END_GATI_AVOID_NAKSHATRA,
    GANDANT_GATI,
    GANDANT_START_GATI_AVOID_NAKSHATRA,
    NAKSHATRA_LORD,
    NAKSHATRA_TO_CLASSIFICATIONS,
    NAKSHATRA_VISH_GHATI_DHRUVANK_HOURS,
    VISH_GHATI_WINDOW_GATI,
    _HOURS_TO_GATI_SCALE,
)
from panchang_calculator import (
    RASHI_NAMES,
    VARA_NAMES,
    _compute_karana,
    _compute_lagna_rashi,
    _compute_sunrise_sunset_local,
    _compute_sukshma_tithi,
    _compute_tithi,
    _hindu_solar_month_from_sun_longitude,
)
from tithi_engine import NANDA_BASE, PURNA_BASE, tithi_details
from yoga_engine import YOGA_RULES

ENGLISH_WEEKDAY = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def _iso(dt: datetime.datetime) -> str:
    return dt.isoformat(timespec="minutes")


def _elements(kind: str, start_local: datetime.datetime, end_local: datetime.datetime, tz: float) -> list[tuple]:
    """[(start_local, end_local, mid_utc)] for each element overlapping the range."""
    items = []
    t = astro_time.to_utc(start_local, tz)
    end_utc = astro_time.to_utc(end_local, tz)
    guard = 0
    while t < end_utc and guard < 10:
        s, e = astro_time.element_bounds(kind, t)
        items.append((astro_time.to_local(s, tz), astro_time.to_local(e, tz), s + (e - s) / 2))
        t = e + datetime.timedelta(seconds=30)
        guard += 1
    return items


SPAN_STEP = datetime.timedelta(minutes=5)


def _lagna_sign(utc: datetime.datetime, latitude: float, longitude: float) -> int | None:
    idx, _name, _notes = _compute_lagna_rashi(f1._utc_julian_day(utc), latitude, longitude)
    return idx


def _special_spans(sunrise: datetime.datetime, next_rise: datetime.datetime, tz: float, vara: int,
                   latitude: float, longitude: float) -> dict:
    """Spans (sunrise -> next sunrise) of the Session 10 yogas, Moon panchak, the weekday +
    tithi + nakshatra combination and the lagna, sampled every 5 min."""
    found: dict[str, list[dict]] = {"sun_moon_yoga": [], "pushkar_yoga": [], "moon_panchak": [],
                                    "vara_tithi_nakshatra": [], "lagnas": []}
    t = sunrise
    while t < next_rise:
        sun, moon = astro_time.sun_moon(astro_time.to_utc(t, tz))
        delta = (moon - sun) % 360.0
        base = _compute_tithi(delta)[3]
        nak = f1.NAKSHATRAS[int((moon % 360.0) / (360.0 / 27.0))]
        sm = sr.sun_moon_yoga(sun, moon)
        values = {
            "sun_moon_yoga": sm["name"] and {"name": sm["name"], "count_from_sun": sm["count_from_sun"]},
            "pushkar_yoga": sr.pushkar_yoga(vara, base, nak),
            "moon_panchak": sr.moon_panchak(moon) or None,
            "vara_tithi_nakshatra": sr.vara_tithi_nakshatra(vara, base, nak),
            "lagnas": _lagna_sign(astro_time.to_utc(t, tz), latitude, longitude),
        }
        end = min(t + SPAN_STEP, next_rise)
        for key, value in values.items():
            spans = found[key]
            if value and spans and spans[-1]["_v"] == value and spans[-1]["_end"] == t:
                spans[-1]["_end"] = end
            elif value:
                spans.append({"_v": value, "_start": t, "_end": end})
        t = end
    out: dict[str, list[dict]] = {}
    for key, spans in found.items():
        items = []
        for sp in spans:
            v = sp["_v"]
            item = dict(v) if isinstance(v, dict) else ({"name": v} if isinstance(v, str) else {})
            if key == "pushkar_yoga":
                item["effect"] = sr.PUSHKAR_EFFECT[v]
            if key == "lagnas":
                item = lagna_rules.describe(v)
            item.update(start=_iso(sp["_start"]), end=_iso(sp["_end"]))
            items.append(item)
        out[key] = items
    return out


def build_day_details(
    date_value: datetime.date,
    latitude: float,
    longitude: float,
    tz: float,
    place: str = "",
    now_local: datetime.datetime | None = None,
) -> dict:
    sunrise, sunset, notes = _compute_sunrise_sunset_local(date_value, latitude, longitude, tz)
    next_rise, _s, _n = _compute_sunrise_sunset_local(date_value + datetime.timedelta(days=1), latitude, longitude, tz)
    if sunrise is None or sunset is None or next_rise is None:
        raise ValueError("sunrise/sunset unavailable for this place and date")
    sunrise, sunset, next_rise = (x.replace(tzinfo=None) for x in (sunrise, sunset, next_rise))

    vara = astro_time.vara_for_date(date_value)
    rise_utc = astro_time.to_utc(sunrise, tz)
    sun, moon = astro_time.sun_moon(rise_utc)
    solar_month = _hindu_solar_month_from_sun_longitude(sun)

    # ---- five elements across sunrise -> next sunrise -------------------------
    tithis = []
    gandanta = []
    for s, e, mid in _elements("tithi", sunrise, next_rise, tz):
        delta = (lambda sm: (sm[1] - sm[0]) % 360.0)(astro_time.sun_moon(mid))
        t30, name, paksha, base = _compute_tithi(delta)
        info = tithi_details(t30, paksha)
        tithis.append({"name": name, "paksha": paksha, "tithi_1_30": t30, "start": _iso(s), "end": _iso(e), **info})
        one_gati = (e - s) / 60
        if base in PURNA_BASE:
            gandanta.append({"type": "Tithi gandanta", "name": name, "start": _iso(e - one_gati), "end": _iso(e)})
        if base in NANDA_BASE:
            gandanta.append({"type": "Tithi gandanta", "name": name, "start": _iso(s), "end": _iso(s + one_gati)})

    nakshatras = []
    varjyam = []
    for s, e, mid in _elements("nakshatra", sunrise, next_rise, tz):
        name = f1.NAKSHATRAS[int((astro_time.sun_moon(mid)[1] % 360.0) / (360.0 / 27.0))]
        nakshatras.append({
            "name": name, "lord": NAKSHATRA_LORD.get(name), "start": _iso(s), "end": _iso(e),
            "classifications": NAKSHATRA_TO_CLASSIFICATIONS.get(name, []),
        })
        dur = e - s
        dhruvank = NAKSHATRA_VISH_GHATI_DHRUVANK_HOURS.get(name)
        if dhruvank is not None:
            vs = s + dur * (dhruvank * _HOURS_TO_GATI_SCALE / 60.0)
            ve = vs + dur * (VISH_GHATI_WINDOW_GATI / 60.0)
            if ve > sunrise and vs < next_rise:
                varjyam.append({"nakshatra": name, "start": _iso(vs), "end": _iso(ve)})
        two_gati = dur * (GANDANT_GATI / 60.0)
        if name in GANDANT_END_GATI_AVOID_NAKSHATRA:
            gandanta.append({"type": "Nakshatra gandanta", "name": name, "start": _iso(e - two_gati), "end": _iso(e)})
        if name in GANDANT_START_GATI_AVOID_NAKSHATRA:
            gandanta.append({"type": "Nakshatra gandanta", "name": name, "start": _iso(s), "end": _iso(s + two_gati)})

    yogas = []
    for s, e, mid in _elements("yoga", sunrise, next_rise, tz):
        sm = astro_time.sun_moon(mid)
        idx = int(((sm[0] + sm[1]) % 360.0) / (360.0 / 27.0)) + 1
        rule = YOGA_RULES[idx]
        yogas.append({"name": rule["name"], "nature": rule["nature"], "swami": rule["swami"],
                      "start": _iso(s), "end": _iso(e)})

    karanas = []
    badra = []
    for s, e, mid in _elements("karana", sunrise, next_rise, tz):
        sm = astro_time.sun_moon(mid)
        delta = (sm[1] - sm[0]) % 360.0
        _kidx, kname = _compute_karana(delta)
        karanas.append({"name": kname, "start": _iso(s), "end": _iso(e)})
        if kname == "Vishti":
            t30 = _compute_tithi(delta)[0]
            dur = e - s
            quarter = dur / 4
            gati = dur / KARANA_GATI
            entry = {"start": _iso(s), "end": _iso(e), "direction": BADRA_DIRECTION.get(t30)}
            loks = []
            for point in (s, e - datetime.timedelta(minutes=1)):
                rashi = int((astro_time.sun_moon(astro_time.to_utc(point, tz))[1] % 360.0) / 30.0) + 1
                loks.append(BADRA_LOK_BY_MOON_RASHI[rashi])
            entry["lok"] = loks[0]
            if loks[1] != loks[0]:
                entry["lok_changes_to"] = loks[1]
            mq = BADRA_MUKH_QUARTER.get(t30)
            pq = BADRA_PUCHH_QUARTER.get(t30)
            if mq:
                ms = s + quarter * (mq - 1)
                entry["mukh"] = {"start": _iso(ms), "end": _iso(ms + gati * BADRA_MUKH_GATI)}
            if pq:
                pe = s + quarter * pq
                entry["puchh"] = {"start": _iso(pe - gati * BADRA_PUCHH_GATI), "end": _iso(pe)}
            entry["harmful"] = "Mrityu" in loks
            badra.append(entry)

    day_start, day_end = _iso(sunrise), _iso(next_rise)
    gandanta = [g for g in gandanta if g["end"] > day_start and g["start"] < day_end]
    varjyam = [v for v in varjyam if v["end"] > day_start and v["start"] < day_end]

    # ---- sukshma tithi (now if the date is today, else at sunrise) -------------
    probe_local = now_local if (now_local and sunrise <= now_local < next_rise) else sunrise
    pd = (lambda sm: (sm[1] - sm[0]) % 360.0)(astro_time.sun_moon(astro_time.to_utc(probe_local, tz)))
    sukshma_n = _compute_sukshma_tithi(pd)
    sukshma_name = f1.TITHI_OPTIONS[sukshma_n - 1].split(" - ", 1)[1]

    lunar = astro_time.lunar_month(rise_utc)
    periods = kaal_engine.day_periods(vara, sunrise, sunset, next_rise)
    hora_list = kaal_engine.horas(vara, sunrise, sunset, next_rise)
    current_hora = None
    if now_local:
        for h in hora_list:
            if datetime.datetime.fromisoformat(h["start"]) <= now_local < datetime.datetime.fromisoformat(h["end"]):
                current_hora = h
                break

    # ---- Session 11: choghadiya, planet rules, sankranti window ----------------
    chog_list = kaal_engine.choghadiyas(vara, sunrise, sunset, next_rise)
    current_chog = None
    if now_local:
        current_chog = next((c for c in chog_list if datetime.datetime.fromisoformat(c["start"]) <= now_local
                             < datetime.datetime.fromisoformat(c["end"])), None)
    noon_utc = astro_time.to_utc(datetime.datetime.combine(date_value, datetime.time(12, 0)), tz)
    jup = planet_rules.jupiter_state(noon_utc)
    planet_status = {
        "combust_near": planet_rules.combust_near(noon_utc),
        "jupiter_sign": RASHI_NAMES[jup["jupiter_sign"] - 1],
        "jupiter_in_leo": jup["in_leo"],
        "jupiter_leo_allowed": jup["leo_allowed"],
        "jupiter_debilitated": jup["debilitated"],
        "muhurat_blocked": planet_rules.day_rejects(noon_utc),
    }
    sankranti_windows = [
        {"moment": _iso(astro_time.to_local(w["moment"], tz)),
         "start": _iso(astro_time.to_local(w["avoid_start"], tz)),
         "end": _iso(astro_time.to_local(w["avoid_end"], tz))}
        for w in planet_rules.sankranti_windows(astro_time.to_utc(sunrise, tz), astro_time.to_utc(next_rise, tz))
    ]

    moon_rashi = int((moon % 360.0) / 30.0) + 1
    sun_rashi = int((sun % 360.0) / 30.0) + 1
    sankranti = int(astro_time.sun_moon(astro_time.to_utc(next_rise, tz))[0] / 30.0) != int(sun / 30.0)

    # ---- Sessions 9-10: panchak, holashtak, special yogas, avoided nakshatras ----
    rise_sun, rise_moon = astro_time.sun_moon(rise_utc)
    rise_t30 = _compute_tithi((rise_moon - rise_sun) % 360.0)[0]
    baan = sr.baan_panchak(rise_sun, vara)
    special = {
        "holashtak": sr.is_holashtak(lunar["amanta"], rise_t30),
        **_special_spans(sunrise, next_rise, tz, vara, latitude, longitude),
        "kul_akul": sr.kul_akul(vara, _compute_tithi((rise_moon - rise_sun) % 360.0)[3], rise_moon),
        "baan_panchak": {k: v for k, v in baan.items() if k != "keywords"} if baan else None,
        "grahan_nakshatras": sr.grahan_nakshatras(date_value),
        "malefic_nakshatras": sr.malefic_nakshatras(date_value),
    }

    return {
        "version": "1.0.0",
        "date": date_value.isoformat(),
        "place": place,
        "latitude": latitude,
        "longitude": longitude,
        "timezone_offset_hours": tz,
        "vara": {"vara_1_7": vara, "name": VARA_NAMES[vara - 1], "english": ENGLISH_WEEKDAY[vara - 1],
                 "lord": astro_time.WEEKDAY_LORD[vara]},
        "sunrise": _iso(sunrise),
        "sunset": _iso(sunset),
        "next_sunrise": _iso(next_rise),
        "tithis": tithis,
        "nakshatras": nakshatras,
        "yogas": yogas,
        "karanas": karanas,
        "sukshma_tithi": {"number": sukshma_n, "name": sukshma_name, "at": _iso(probe_local)},
        "moon_rashi": RASHI_NAMES[moon_rashi - 1],
        "sun_rashi": RASHI_NAMES[sun_rashi - 1],
        "solar_month": solar_month,
        "lunar_month": lunar,
        **astro_time.ritu_ayana(solar_month),
        "sankranti": sankranti,
        "year": astro_time.year_lord(date_value, latitude, longitude, tz),
        "kaal": periods,
        "badra": badra,
        "special": special,
        "varjyam": varjyam,
        "gandanta": gandanta,
        "muhurtas": kaal_engine.muhurtas(sunrise, sunset, next_rise),
        "horas": hora_list,
        "current_hora": current_hora,
        "choghadiyas": chog_list,
        "current_choghadiya": current_chog,
        "planet_rules": planet_status,
        "sankranti_windows": sankranti_windows,
        "notes": notes + [
            "elements listed from sunrise to next sunrise",
            "lunar month uses amanta naming with the purnimanta name alongside",
        ],
    }
