"""Time-based helpers shared by the day-details, time-window and rule engines.

Finds when tithi / nakshatra / yoga / karana start and end, the lunar month
(amanta and purnimanta), Ritu, Ayana and the year lord, all from the same
sidereal (Lahiri) Sun/Moon positions the rest of the engine uses.
"""

import datetime
import math

import findyourrdaymethod1 as f1
from panchang_calculator import (
    VARA_NAMES,
    _compute_sunrise_sunset_local,
    _hindu_solar_month_from_sun_longitude,
    _local_to_utc_with_offset,
    _utc_to_local_with_offset,
)

NAKSHATRA_SPAN = 360.0 / 27.0

# Average daily motion (degrees/day) used as the step size when solving for a boundary.
_RATE = {"tithi": 12.19, "karana": 12.19, "nakshatra": 13.18, "yoga": 14.17, "new_moon": 12.19}

SOLAR_MONTH_ORDER = [
    "Chaitra", "Vaishakh", "Jyeshtha", "Ashadha", "Shravan", "Bhadrapada",
    "Ashwin", "Kartik", "Margashirsha", "Paush", "Magha", "Phalguna",
]

# Session 1: six Ritus, two solar months each.
RITU_BY_MONTH = {
    "Chaitra": "Vasant", "Vaishakh": "Vasant",
    "Jyeshtha": "Grishma", "Ashadha": "Grishma",
    "Shravan": "Varsha", "Bhadrapada": "Varsha",
    "Ashwin": "Sharad", "Kartik": "Sharad",
    "Margashirsha": "Hemant", "Paush": "Hemant",
    "Magha": "Shishir", "Phalguna": "Shishir",
}

# Session 1: "Surya uttarayan - Magh se Ashadh, dakshinayan - Shravan se Paush".
UTTARAYANA_MONTHS = {"Magha", "Phalguna", "Chaitra", "Vaishakh", "Jyeshtha", "Ashadha"}

WEEKDAY_LORD = {1: "Sun", 2: "Moon", 3: "Mars", 4: "Mercury", 5: "Jupiter", 6: "Venus", 7: "Saturn"}


def to_utc(local_dt: datetime.datetime, tz_offset_hours: float) -> datetime.datetime:
    return _local_to_utc_with_offset(local_dt, tz_offset_hours)


def to_local(utc_dt: datetime.datetime, tz_offset_hours: float) -> datetime.datetime:
    return _utc_to_local_with_offset(utc_dt, tz_offset_hours).replace(tzinfo=None)


def sun_moon(utc_dt: datetime.datetime) -> tuple[float, float]:
    return f1.sun_longitude(utc_dt), f1.moon_longitude(utc_dt)


def element_angle(kind: str, utc_dt: datetime.datetime) -> float:
    sun, moon = sun_moon(utc_dt)
    if kind in {"tithi", "karana", "new_moon"}:
        return (moon - sun) % 360.0
    if kind == "nakshatra":
        return moon % 360.0
    if kind == "yoga":
        return (sun + moon) % 360.0
    raise ValueError(kind)


def element_unit(kind: str) -> float:
    return {"tithi": 12.0, "karana": 6.0, "nakshatra": NAKSHATRA_SPAN, "yoga": NAKSHATRA_SPAN, "new_moon": 360.0}[kind]


def _solve(kind: str, utc_dt: datetime.datetime, target: float) -> datetime.datetime:
    t = utc_dt
    rate = _RATE[kind]
    for _ in range(25):
        diff = ((target - element_angle(kind, t) + 180.0) % 360.0) - 180.0
        if abs(diff) < 1e-6:
            break
        t = t + datetime.timedelta(days=diff / rate)
    return t


def element_bounds(kind: str, utc_dt: datetime.datetime) -> tuple[datetime.datetime, datetime.datetime]:
    """(start_utc, end_utc) of the tithi/karana/nakshatra/yoga running at utc_dt."""
    unit = element_unit(kind)
    angle = element_angle(kind, utc_dt)
    index = math.floor(angle / unit)
    start = _solve(kind, utc_dt, (index * unit) % 360.0)
    end = _solve(kind, utc_dt, ((index + 1) * unit) % 360.0)
    if start > utc_dt:  # solver jumped a cycle; step back one span
        start = _solve(kind, utc_dt - datetime.timedelta(days=unit / _RATE[kind]), (index * unit) % 360.0)
    if end <= utc_dt:
        end = _solve(kind, utc_dt + datetime.timedelta(days=unit / _RATE[kind]), ((index + 1) * unit) % 360.0)
    return start, end


def previous_new_moon(utc_dt: datetime.datetime) -> datetime.datetime:
    elongation = element_angle("new_moon", utc_dt)
    guess = utc_dt - datetime.timedelta(days=elongation / _RATE["new_moon"])
    return _solve("new_moon", guess, 0.0)


def next_new_moon(utc_dt: datetime.datetime) -> datetime.datetime:
    elongation = element_angle("new_moon", utc_dt)
    guess = utc_dt + datetime.timedelta(days=(360.0 - elongation) / _RATE["new_moon"])
    return _solve("new_moon", guess, 0.0)


def lunar_month(utc_dt: datetime.datetime) -> dict:
    """Amanta and purnimanta lunar month names.

    Amanta month = solar month in which its new moon falls (new moon with the Sun
    in Pisces starts Chaitra). Adhik when the next new moon is in the same sign.
    Purnimanta names the Krishna paksha after the following month.
    """
    nm_prev = previous_new_moon(utc_dt)
    nm_next = next_new_moon(utc_dt)
    sign_prev = int(f1.sun_longitude(nm_prev) / 30.0)
    sign_next = int(f1.sun_longitude(nm_next) / 30.0)
    amanta = _hindu_solar_month_from_sun_longitude(f1.sun_longitude(nm_prev))
    adhik = sign_prev == sign_next
    krishna = element_angle("tithi", utc_dt) >= 180.0
    if krishna and not adhik:
        purnimanta = SOLAR_MONTH_ORDER[(SOLAR_MONTH_ORDER.index(amanta) + 1) % 12]
    else:
        purnimanta = amanta
    return {
        "amanta": amanta,
        "purnimanta": purnimanta,
        "adhik": adhik,
        "new_moon_utc": nm_prev.isoformat(),
    }


def ritu_ayana(solar_month: str) -> dict:
    return {
        "ritu": RITU_BY_MONTH.get(solar_month),
        "ayana": "Uttarayana" if solar_month in UTTARAYANA_MONTHS else "Dakshinayana",
    }


def vara_for_date(date_value: datetime.date) -> int:
    return ((date_value.weekday() + 1) % 7) + 1


def year_lord(local_date: datetime.date, latitude: float, longitude: float, tz_offset_hours: float) -> dict | None:
    """Session 1: the weekday lord of Chaitra Shukla Pratipada is the year lord.

    Walks back new moon by new moon to the (non-adhik) Chaitra new moon on or
    before the date, then takes the first sunrise after it as Pratipada.
    """
    probe = to_utc(datetime.datetime.combine(local_date, datetime.time(23, 59)), tz_offset_hours)
    for _ in range(14):
        nm = previous_new_moon(probe)
        sign = int(f1.sun_longitude(nm) / 30.0)
        if sign == 11:  # Sun in Pisces -> Chaitra
            following = next_new_moon(nm + datetime.timedelta(days=2))
            if int(f1.sun_longitude(following) / 30.0) != 11:  # skip Adhik Chaitra
                nm_local = to_local(nm, tz_offset_hours)
                day = nm_local.date()
                sunrise, _sunset, _notes = _compute_sunrise_sunset_local(day, latitude, longitude, tz_offset_hours)
                if sunrise is None or sunrise.replace(tzinfo=None) <= nm_local:
                    next_day = day + datetime.timedelta(days=1)
                    next_rise, _s, _n = _compute_sunrise_sunset_local(next_day, latitude, longitude, tz_offset_hours)
                    rise_utc = next_rise.astimezone(datetime.timezone.utc) if next_rise else None
                    # Pratipada that ends before the next sunrise (kshaya) is still counted
                    # from the day it begins, as printed panchangs do.
                    if rise_utc is None or int(element_angle("tithi", rise_utc) / 12.0) == 0:
                        day = next_day
                if day > local_date:  # new year not started yet on this date
                    probe = nm - datetime.timedelta(days=2)
                    continue
                vara = vara_for_date(day)
                samvat = day.year + 57
                return {
                    "chaitra_shukla_pratipada": day.isoformat(),
                    "weekday": VARA_NAMES[vara - 1],
                    "year_lord": WEEKDAY_LORD[vara],
                    "vikram_samvat": samvat,
                }
        probe = nm - datetime.timedelta(days=2)
    return None
