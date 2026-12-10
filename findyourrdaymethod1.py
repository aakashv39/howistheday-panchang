import datetime
import math
import os
import threading
from typing import Callable

import swisseph as swe

# Lahiri ayanamsa for the sidereal zodiac (Indian astrology).
# Swiss Ephemeris keeps this setting per thread, and the API serves requests from a
# thread pool, so a setting made only at import (main thread) does not reach the
# request threads (they fell back to Fagan/Bradley, about 0.9 degrees off).
# ensure_lahiri() is called before every sidereal calculation.
_swe_thread = threading.local()


def ensure_lahiri() -> None:
    if not getattr(_swe_thread, "lahiri", False):
        try:
            swe.set_ephe_path(os.path.dirname(swe.__file__))
        except Exception:
            pass
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        _swe_thread.lahiri = True


ensure_lahiri()

NAKSHATRAS = [
    "Ashwini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigashira",
    "Ardra",
    "Punarvasu",
    "Pushya",
    "Ashlesha",
    "Magha",
    "Purva Phalguni",
    "Uttara Phalguni",
    "Hasta",
    "Chitra",
    "Swati",
    "Vishakha",
    "Anuradha",
    "Jyeshtha",
    "Mula",
    "Purva Ashadha",
    "Uttara Ashadha",
    "Shravana",
    "Dhanishta",
    "Shatabhisha",
    "Purva Bhadrapada",
    "Uttara Bhadrapada",
    "Revati",
]

TITHI_OPTIONS = [
    "1 - Pratipada",
    "2 - Dwitiya",
    "3 - Tritiya",
    "4 - Chaturthi",
    "5 - Panchami",
    "6 - Shashthi",
    "7 - Saptami",
    "8 - Ashtami",
    "9 - Navami",
    "10 - Dashami",
    "11 - Ekadashi",
    "12 - Dwadashi",
    "13 - Trayodashi",
    "14 - Chaturdashi",
    "15 - Purnima",
    "16 - Pratipada",
    "17 - Dwitiya",
    "18 - Tritiya",
    "19 - Chaturthi",
    "20 - Panchami",
    "21 - Shashthi",
    "22 - Saptami",
    "23 - Ashtami",
    "24 - Navami",
    "25 - Dashami",
    "26 - Ekadashi",
    "27 - Dwadashi",
    "28 - Trayodashi",
    "29 - Chaturdashi",
    "30 - Amavasya",
]

YOGA_NAMES = [
    "Vishkambha",
    "Priti",
    "Ayushman",
    "Saubhagya",
    "Shobhana",
    "Atiganda",
    "Sukarma",
    "Dhriti",
    "Shoola",
    "Ganda",
    "Vriddhi",
    "Dhruva",
    "Vyaghata",
    "Harshana",
    "Vajra",
    "Siddhi",
    "Vyatipata",
    "Variyana",
    "Parigha",
    "Shiva",
    "Siddha",
    "Sadhya",
    "Shubha",
    "Shukla",
    "Brahma",
    "Indra",
    "Vaidhriti",
]

KARANA_NAMES = [
    "Bava",
    "Balava",
    "Kaulava",
    "Taitila",
    "Gara",
    "Vanija",
    "Vishti",
    "Shakuni",
    "Chatushpada",
    "Naga",
    "Kimstughna",
]

CITY_COORDINATES = {
    "mumbai": (19.0760, 72.8777),
    "jammu": (32.7266, 74.8570),
    "delhi": (28.6139, 77.2090),
    "bangalore": (12.9716, 77.5946),
    "chennai": (13.0827, 80.2707),
    "kolkata": (22.5726, 88.3639),
    "hyderabad": (17.3850, 78.4867),
    "ahmedabad": (23.0225, 72.5714),
    "pune": (18.5204, 73.8567),
}

TIMEZONE_OFFSETS = {
    "mumbai": 5.5,
    "jammu": 5.5,
    "delhi": 5.5,
    "bangalore": 5.5,
    "chennai": 5.5,
    "kolkata": 5.5,
    "hyderabad": 5.5,
    "ahmedabad": 5.5,
    "pune": 5.5,
}

RESULTS = {
    1: "Deep anxiety, sorrow, trouble, problem, loss.",
    2: "Happiness, prosperity.",
    3: "Inauspicious outcomes, uneasy energy.",
    4: "Profit and gain.",
    5: "Overall good, entertainment, enjoyment.",
    6: "Uneasy, disturbed, tension, trouble, enmity.",
    7: "Travel, unfocused mind, weak decision-making.",
    8: "Death, fear, loss, major issue.",
    9: "Unhappy, desired outcome not achieved, disappointment.",
}

try:
    swe.set_ephe_path(os.path.dirname(swe.__file__))
except Exception:
    pass


def _normalize_place(place: str) -> str:
    return place.strip().lower()


def _get_location(place: str, latitude: float | None = None, longitude: float | None = None) -> tuple[float, float]:
    normalized = _normalize_place(place)
    if normalized in CITY_COORDINATES:
        city_lat, city_lon = CITY_COORDINATES[normalized]
        if latitude is None or longitude is None:
            return city_lat, city_lon
        if (
            abs(latitude - CITY_COORDINATES["mumbai"][0]) < 1e-4
            and abs(longitude - CITY_COORDINATES["mumbai"][1]) < 1e-4
            and normalized != "mumbai"
        ):
            return city_lat, city_lon
    if latitude is None or longitude is None:
        return CITY_COORDINATES.get(normalized, (0.0, 0.0))
    return float(latitude), float(longitude)


def _get_timezone_offset(place: str, longitude: float | None = None) -> float:
    normalized = _normalize_place(place)
    if normalized in TIMEZONE_OFFSETS:
        return TIMEZONE_OFFSETS[normalized]
    if longitude is not None:
        return float(longitude) / 15.0
    return 0.0


def _utc_to_local(dt: datetime.datetime, tz_hours: float) -> datetime.datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone(datetime.timedelta(hours=tz_hours)))


def _jd_to_local(jd: float, tz_hours: float) -> datetime.datetime:
    year, month, day, day_fraction = swe.revjul(jd)
    total_seconds = int(round((day_fraction % 1) * 86400))
    utc_dt = datetime.datetime(year, month, day, tzinfo=datetime.timezone.utc) + datetime.timedelta(seconds=total_seconds)
    return utc_dt.astimezone(datetime.timezone(datetime.timedelta(hours=tz_hours)))


def _calc_body_longitude(jd_ut: float, body: int, topo: bool = False, latitude: float = 0.0, longitude: float = 0.0) -> float:
    ensure_lahiri()
    flags = swe.FLG_SIDEREAL
    if topo:
        flags |= swe.FLG_TOPOCTR
        pos, _ = swe.calc_ut(jd_ut, body, flags, latitude=latitude, longitude=longitude)
    else:
        pos, _ = swe.calc_ut(jd_ut, body, flags)
    return pos[0] % 360.0


def _normalize_angle(angle: float, previous: float) -> float:
    while angle < previous:
        angle += 360.0
    return angle


def _sun_moon_diff(jd_ut: float, topo: bool = False, latitude: float = 0.0, longitude: float = 0.0) -> float:
    moon_lon = _calc_body_longitude(jd_ut, swe.MOON, topo, latitude, longitude)
    sun_lon = _calc_body_longitude(jd_ut, swe.SUN, topo, latitude, longitude)
    return (moon_lon - sun_lon) % 360.0


def _moon_nakshatra_index(moon_lon: float) -> int:
    return int(moon_lon / (360.0 / len(NAKSHATRAS)))


def _tithi_name(tithi_number: int) -> str:
    if 1 <= tithi_number <= 15:
        return TITHI_OPTIONS[tithi_number - 1]
    return f"Krishna {TITHI_OPTIONS[tithi_number - 16].split(' - ', 1)[1]}"


def _to_datetime(v):
    if v is None:
        return None
    if isinstance(v, datetime.datetime):
        return v
    if isinstance(v, datetime.date):
        return datetime.datetime.combine(v, datetime.time())
    if isinstance(v, str):
        try:
            return datetime.datetime.fromisoformat(v.strip())
        except ValueError:
            return None
    if isinstance(v, (int, float)):
        ts = float(v)
        if ts > 1e12:
            ts = ts / 1000.0
        return datetime.datetime.fromtimestamp(ts)
    return None


def _local_to_utc(local_dt: datetime.datetime, longitude: float | None = None) -> datetime.datetime:
    if local_dt.tzinfo is not None:
        return local_dt.astimezone(datetime.timezone.utc)
    longitude = 0.0 if longitude is None else float(longitude)
    offset_hours = longitude / 15.0
    offset_seconds = int(offset_hours * 3600)
    utc_naive = local_dt - datetime.timedelta(seconds=offset_seconds)
    # Mark as UTC timezone
    return utc_naive.replace(tzinfo=datetime.timezone.utc)


def _utc_julian_day(dt: datetime.datetime) -> float:
    # Ensure dt is in UTC
    if dt.tzinfo is None:
        utc_dt = dt.replace(tzinfo=datetime.timezone.utc)
    else:
        utc_dt = dt.astimezone(datetime.timezone.utc)
    return swe.julday(
        utc_dt.year,
        utc_dt.month,
        utc_dt.day,
        utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0,
    )


def moon_longitude(dt: datetime.datetime) -> float:
    jd_ut = _utc_julian_day(dt)
    ensure_lahiri()
    moon_pos, _ = swe.calc_ut(jd_ut, swe.MOON, swe.FLG_SIDEREAL)
    return moon_pos[0] % 360.0


def sun_longitude(dt: datetime.datetime) -> float:
    jd_ut = _utc_julian_day(dt)
    ensure_lahiri()
    sun_pos, _ = swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SIDEREAL)
    return sun_pos[0] % 360.0


def moon_nakshatra(longitude: float) -> str:
    index = int(longitude / (360.0 / len(NAKSHATRAS))) % len(NAKSHATRAS)
    return NAKSHATRAS[index]


def moon_tithi(longitude_moon: float, longitude_sun: float) -> str:
    delta = (longitude_moon - longitude_sun) % 360.0
    tithi_number = int(delta / 12.0) + 1
    if tithi_number > 30:
        tithi_number = 30
    return TITHI_OPTIONS[tithi_number - 1]


def birth_nakshatra_from_dob(dob: datetime.date, longitude: float | None = None) -> str:
    local_dt = datetime.datetime.combine(dob, datetime.time(12, 0))
    utc_dt = _local_to_utc(local_dt, longitude)
    return moon_nakshatra(moon_longitude(utc_dt))


def birth_nakshatra_from_birth_datetime(birth_dt: datetime.datetime, longitude: float | None = None) -> str:
    utc_dt = _local_to_utc(birth_dt, longitude)
    return moon_nakshatra(moon_longitude(utc_dt))


def _has_explicit_time_input(value: object, parsed_dt: datetime.datetime | None) -> bool:
    if parsed_dt is None:
        return False
    if isinstance(value, str):
        text = value.strip()
        return ("T" in text) or (" " in text)
    # For already-parsed datetime objects, treat non-midnight as explicit time.
    return not (
        parsed_dt.hour == 0
        and parsed_dt.minute == 0
        and parsed_dt.second == 0
        and parsed_dt.microsecond == 0
    )


def current_moon_nakshatra(today: datetime.datetime, longitude: float | None = None) -> str:
    utc_dt = _local_to_utc(today, longitude)
    return moon_nakshatra(moon_longitude(utc_dt))


def current_tithi(today: datetime.datetime, longitude: float | None = None) -> str:
    utc_dt = _local_to_utc(today, longitude)
    m = moon_longitude(utc_dt)
    s = sun_longitude(utc_dt)
    return moon_tithi(m, s)


def nakshatra_index(name: str) -> int:
    return NAKSHATRAS.index(name) + 1


def nakshatra_count(start: str, end: str) -> int:
    start_index = NAKSHATRAS.index(start)
    end_index = NAKSHATRAS.index(end)
    if end_index >= start_index:
        return end_index - start_index + 1
    return len(NAKSHATRAS) - start_index + end_index + 1


def day_number_from_date(date_value: datetime.date) -> int:
    return ((date_value.weekday() + 1) % 7) + 1


def parse_tithi_option(option: str) -> int:
    return int(option.split(" ", 1)[0])


def calculate_prediction(
    birth_date: object,
    birth_nakshatra: str,
    birth_place: str | None,
    place: str,
    today_date: object,
    use_birth_nak: str,
    latitude: float | None = None,
    longitude: float | None = None,
) -> dict:
    birth_dt = _to_datetime(birth_date)
    today_dt = _to_datetime(today_date) or datetime.datetime.now()

    if longitude is None:
        longitude = 0.0

    if use_birth_nak == "No":
        if birth_dt is None:
            return {"result": "Please provide a valid Date of Birth when DOB mode is selected.", "details": None}
        if not _has_explicit_time_input(birth_date, birth_dt):
            return {"result": "Please provide Date of Birth with time when DOB mode is selected.", "details": None}
        birth_place_text = (birth_place or "").strip()
        if not birth_place_text:
            return {"result": "Please provide Birth Place when DOB mode is selected.", "details": None}

        _, birth_lon = _get_location(birth_place_text)
        birth_nak = birth_nakshatra_from_birth_datetime(birth_dt, birth_lon)
        birth_source = f"DOB+Time+BirthPlace ({birth_place_text}) -> {birth_nak}"
    else:
        birth_nak = birth_nakshatra
        birth_source = f"Selected birth nakshatra: {birth_nak}"

    current_moon = current_moon_nakshatra(today_dt, longitude)
    tithi_choice = current_tithi(today_dt, longitude)
    tithi_num = parse_tithi_option(tithi_choice)
    nak_count = nakshatra_count(birth_nak, current_moon)
    day_num = day_number_from_date(today_dt.date())

    total = nak_count + day_num + tithi_num
    remainder = (total * 4) % 9
    if remainder == 0:
        remainder = 9

    interpretation = RESULTS[remainder]
    return {
        "result": interpretation,
        "details": {
            "birth_source": birth_source,
            "birth_nakshatra": birth_nak,
            "current_place": place,
            "longitude": longitude,
            "current_moon_nakshatra": current_moon,
            "today_tithi": tithi_choice,
            "nakshatra_count": nak_count,
            "weekday_number": day_num,
            "tithi_number": tithi_num,
            "raw_total": total,
            "raw_total_x4": total * 4,
            "result_number": remainder,
        },
    }
