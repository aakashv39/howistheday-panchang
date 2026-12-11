"""Session 11 of "Panchang and Muhurat.docx": planet conditions that cancel a muhurat,
and the Sankranti window.

1. Jupiter, Venus or the Moon combust (within 5 degrees of the Sun): leave the
   muhurat; also 3 days before and 3 days after the combustion.        (S11-5, S11-6)
2. Jupiter in Leo (Simha): avoid, unless the Sun is transiting Aries.  (S11-7)
3. Jupiter debilitated (Capricorn / Makara): avoid.                    (S11-8)
4. Sun sankranti: 16 gati before and 16 gati after are avoided.        (S11-9)
"""

from __future__ import annotations

import datetime

import swisseph as swe

import findyourrdaymethod1 as f1

COMBUST_ORB_DEG = 5.0                 # the notes give 5 degrees for all three
COMBUST_MARGIN_DAYS = 3
COMBUST_PLANETS = {"Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Moon": swe.MOON}
LEO, CAPRICORN, ARIES = 5, 10, 1
GATI = datetime.timedelta(minutes=24)
SANKRANTI_GATI = 16                   # 16 gati = 6 h 24 min each side
_FLAGS = swe.FLG_SIDEREAL | swe.FLG_MOSEPH


def _jd(utc_dt: datetime.datetime) -> float:
    return swe.julday(utc_dt.year, utc_dt.month, utc_dt.day,
                      utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0)


def _lon(jd: float, body: int) -> float:
    f1.ensure_lahiri()
    return swe.calc_ut(jd, body, _FLAGS)[0][0] % 360.0


def _sign(lon: float) -> int:
    return int(lon // 30.0) + 1


def _separation(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def combust_planets(utc_dt: datetime.datetime) -> list[str]:
    """Planets (of Jupiter, Venus, Moon) within COMBUST_ORB_DEG of the Sun at this moment."""
    jd = _jd(utc_dt)
    sun = _lon(jd, swe.SUN)
    return [name for name, body in COMBUST_PLANETS.items() if _separation(_lon(jd, body), sun) < COMBUST_ORB_DEG]


def combust_near(utc_noon: datetime.datetime) -> list[dict]:
    """Combustions within COMBUST_MARGIN_DAYS of this day (sampled every 3 hours).
    [{planet, nearest (UTC iso), days_away}]."""
    found: dict[str, tuple[float, datetime.datetime]] = {}
    span = COMBUST_MARGIN_DAYS + 0.5
    step = datetime.timedelta(hours=3)
    t = utc_noon - datetime.timedelta(days=span)
    end = utc_noon + datetime.timedelta(days=span)
    while t <= end:
        for name in combust_planets(t):
            away = abs((t - utc_noon).total_seconds()) / 86400.0
            if away <= COMBUST_MARGIN_DAYS + 0.5 and (name not in found or away < found[name][0]):
                found[name] = (away, t)
        t += step
    return [{"planet": n, "nearest": v[1].isoformat(timespec="minutes"), "days_away": round(v[0], 1)}
            for n, v in sorted(found.items())]


def jupiter_state(utc_dt: datetime.datetime) -> dict:
    jd = _jd(utc_dt)
    jup = _sign(_lon(jd, swe.JUPITER))
    sun = _sign(_lon(jd, swe.SUN))
    return {
        "jupiter_sign": jup,
        "sun_sign": sun,
        "in_leo": jup == LEO,
        "leo_allowed": jup == LEO and sun == ARIES,   # Sun in Aries lifts the Leo rule
        "debilitated": jup == CAPRICORN,
    }


def day_rejects(utc_noon: datetime.datetime) -> list[str]:
    """Whole-day reasons from rules 1-3 (empty when the day is clear)."""
    out = []
    for c in combust_near(utc_noon):
        when = "today" if c["days_away"] < 0.5 else f"{c['days_away']:.0f} day(s) away"
        out.append(f"{c['planet']} combust (within {COMBUST_ORB_DEG:g}° of the Sun, {when}): "
                   f"avoid muhurat from {COMBUST_MARGIN_DAYS} days before to {COMBUST_MARGIN_DAYS} days after.")
    j = jupiter_state(utc_noon)
    if j["in_leo"] and not j["leo_allowed"]:
        out.append("Jupiter in Leo (Simha): avoid muhurat, except while the Sun is in Aries.")
    if j["debilitated"]:
        out.append("Jupiter debilitated in Capricorn (Makara): avoid muhurat.")
    return out


def sankranti_moments(start_utc: datetime.datetime, end_utc: datetime.datetime) -> list[datetime.datetime]:
    """UTC moments when the Sun changes sidereal sign between start and end (bisection, ~1 min)."""
    out = []
    step = datetime.timedelta(hours=2)
    t = start_utc
    sign = _sign(_lon(_jd(t), swe.SUN))
    while t < end_utc:
        nxt = min(t + step, end_utc)
        nsign = _sign(_lon(_jd(nxt), swe.SUN))
        if nsign != sign:
            lo, hi = t, nxt
            while (hi - lo) > datetime.timedelta(minutes=1):
                mid = lo + (hi - lo) / 2
                if _sign(_lon(_jd(mid), swe.SUN)) == sign:
                    lo = mid
                else:
                    hi = mid
            out.append(hi)
            sign = nsign
        t = nxt
    return out


def sankranti_windows(start_utc: datetime.datetime, end_utc: datetime.datetime) -> list[dict]:
    """[{moment, avoid_start, avoid_end}] (UTC) for sankrantis whose 16-gati window touches the range."""
    margin = GATI * SANKRANTI_GATI
    return [{"moment": m, "avoid_start": m - margin, "avoid_end": m + margin}
            for m in sankranti_moments(start_utc - margin, end_utc + margin)]
