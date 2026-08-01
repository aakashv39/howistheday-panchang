import datetime
from dataclasses import dataclass

import swisseph as swe

import findyourrdaymethod1 as f1

# Keep the same sidereal mode as the existing codebase.
swe.set_sid_mode(swe.SIDM_LAHIRI)

VARA_NAMES = [
    "Ravivar",
    "Somvar",
    "Mangalvar",
    "Budhvar",
    "Guruvar",
    "Shukravar",
    "Shanivar",
]

# Traditional karana sequence over 60 half-tithis.
_REPEAT_KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"]


@dataclass
class PanchangSnapshot:
    version: str
    calculation_mode: str
    source_datetime_used: str
    source_timezone_offset_hours: float
    place: str
    latitude: float
    longitude: float
    sun_longitude: float
    moon_longitude: float
    tithi_1_30: int
    tithi_name: str
    paksha: str
    tithi_in_paksha_1_15: int
    vara_1_7: int
    vara_name: str
    nakshatra_1_27: int
    nakshatra_name: str
    yoga_1_27: int
    yoga_name: str
    karana_1_11: int
    karana_name: str
    sunrise_local: str | None
    sunset_local: str | None
    hindu_solar_month: str
    sankranti_day: bool
    notes: list[str]


def _parse_datetime_local(value: str | None) -> datetime.datetime:
    if not value:
        return datetime.datetime.now()
    dt = datetime.datetime.fromisoformat(value)
    return dt


def _resolve_timezone_offset_hours(
    place: str,
    longitude: float | None,
    timezone_offset_hours: float | None,
) -> float:
    if timezone_offset_hours is not None:
        return float(timezone_offset_hours)
    if longitude is not None:
        return float(longitude) / 15.0
    return f1._get_timezone_offset(place)


def _local_to_utc_with_offset(local_dt: datetime.datetime, tz_offset_hours: float) -> datetime.datetime:
    if local_dt.tzinfo is not None:
        return local_dt.astimezone(datetime.timezone.utc)
    offset = datetime.timedelta(hours=tz_offset_hours)
    tz = datetime.timezone(offset)
    local_aware = local_dt.replace(tzinfo=tz)
    return local_aware.astimezone(datetime.timezone.utc)


def _jd_to_utc_datetime(jd_ut: float) -> datetime.datetime:
    year, month, day, hour_decimal = swe.revjul(jd_ut)
    hours = int(hour_decimal)
    minute_float = (hour_decimal - hours) * 60.0
    minutes = int(minute_float)
    seconds = int(round((minute_float - minutes) * 60.0))
    if seconds >= 60:
        seconds = 0
        minutes += 1
    if minutes >= 60:
        minutes = 0
        hours += 1
    base = datetime.datetime(year, month, day, tzinfo=datetime.timezone.utc)
    return base + datetime.timedelta(hours=hours, minutes=minutes, seconds=seconds)


def _utc_to_local_with_offset(utc_dt: datetime.datetime, tz_offset_hours: float) -> datetime.datetime:
    tz = datetime.timezone(datetime.timedelta(hours=tz_offset_hours))
    return utc_dt.astimezone(tz)


def _compute_sunrise_sunset_local(
    target_date_local: datetime.date,
    latitude: float,
    longitude: float,
    tz_offset_hours: float,
) -> tuple[datetime.datetime | None, datetime.datetime | None, list[str]]:
    notes: list[str] = []

    local_midnight = datetime.datetime.combine(target_date_local, datetime.time(0, 0))
    utc_midnight = _local_to_utc_with_offset(local_midnight, tz_offset_hours)
    jd_start = f1._utc_julian_day(utc_midnight)
    geopos = (longitude, latitude, 0.0)

    sunrise_local: datetime.datetime | None = None
    sunset_local: datetime.datetime | None = None

    try:
        rise_res, rise_tret = swe.rise_trans(
            jd_start,
            swe.SUN,
            swe.CALC_RISE,
            geopos,
            0.0,
            15.0,
            swe.FLG_SWIEPH,
        )
        if rise_res == 0:
            rise_utc = _jd_to_utc_datetime(rise_tret[0])
            sunrise_local = _utc_to_local_with_offset(rise_utc, tz_offset_hours)
        else:
            notes.append("sunrise could not be computed (circumpolar)")
    except swe.Error:
        notes.append("sunrise computation failed")

    try:
        set_res, set_tret = swe.rise_trans(
            jd_start,
            swe.SUN,
            swe.CALC_SET,
            geopos,
            0.0,
            15.0,
            swe.FLG_SWIEPH,
        )
        if set_res == 0:
            set_utc = _jd_to_utc_datetime(set_tret[0])
            sunset_local = _utc_to_local_with_offset(set_utc, tz_offset_hours)
        else:
            notes.append("sunset could not be computed (circumpolar)")
    except swe.Error:
        notes.append("sunset computation failed")

    return sunrise_local, sunset_local, notes


def _hindu_solar_month_from_sun_longitude(sun_longitude: float) -> str:
    sign_index = int((sun_longitude % 360.0) / 30.0)
    sign_to_month = {
        0: "Vaishakh",
        1: "Jyeshtha",
        2: "Ashadha",
        3: "Shravan",
        4: "Bhadrapada",
        5: "Ashwin",
        6: "Kartik",
        7: "Margashirsha",
        8: "Paush",
        9: "Magha",
        10: "Phalguna",
        11: "Chaitra",
    }
    return sign_to_month[sign_index]


def _is_sankranti_day(local_dt: datetime.datetime, tz_offset_hours: float) -> bool:
    start_local = datetime.datetime.combine(local_dt.date(), datetime.time(0, 0))
    next_local = start_local + datetime.timedelta(days=1)
    start_utc = _local_to_utc_with_offset(start_local, tz_offset_hours)
    next_utc = _local_to_utc_with_offset(next_local, tz_offset_hours)
    start_sign = int(f1.sun_longitude(start_utc) / 30.0)
    next_sign = int(f1.sun_longitude(next_utc) / 30.0)
    return start_sign != next_sign


def _compute_tithi(delta: float) -> tuple[int, str, str, int]:
    tithi_1_30 = int(delta / 12.0) + 1
    if tithi_1_30 > 30:
        tithi_1_30 = 30

    paksha = "Shukla" if tithi_1_30 <= 15 else "Krishna"
    tithi_in_paksha = ((tithi_1_30 - 1) % 15) + 1

    if paksha == "Shukla":
        tithi_name = f1.TITHI_OPTIONS[tithi_in_paksha - 1].split(" - ", 1)[1]
    else:
        if tithi_in_paksha == 15:
            tithi_name = "Amavasya"
        else:
            tithi_name = f1.TITHI_OPTIONS[tithi_in_paksha - 1].split(" - ", 1)[1]

    return tithi_1_30, tithi_name, paksha, tithi_in_paksha


def _compute_vara(local_dt: datetime.datetime) -> tuple[int, str]:
    vara_1_7 = ((local_dt.weekday() + 1) % 7) + 1
    return vara_1_7, VARA_NAMES[vara_1_7 - 1]


def _compute_nakshatra(moon_longitude: float) -> tuple[int, str]:
    size = 360.0 / 27.0
    idx = int((moon_longitude % 360.0) / size) + 1
    return idx, f1.NAKSHATRAS[idx - 1]


def _compute_yoga(sun_longitude: float, moon_longitude: float) -> tuple[int, str]:
    size = 360.0 / 27.0
    yoga_angle = (sun_longitude + moon_longitude) % 360.0
    idx = int(yoga_angle / size) + 1
    return idx, f1.YOGA_NAMES[idx - 1]


def _karana_name_from_half_index(half_index_1_60: int) -> str:
    if half_index_1_60 == 1:
        return "Kimstughna"
    if 2 <= half_index_1_60 <= 57:
        repeat_idx = (half_index_1_60 - 2) % len(_REPEAT_KARANAS)
        return _REPEAT_KARANAS[repeat_idx]
    if half_index_1_60 == 58:
        return "Shakuni"
    if half_index_1_60 == 59:
        return "Chatushpada"
    return "Naga"


def _compute_karana(delta: float) -> tuple[int, str]:
    half_index_1_60 = int(delta / 6.0) + 1
    if half_index_1_60 > 60:
        half_index_1_60 = 60

    karana_name = _karana_name_from_half_index(half_index_1_60)
    karana_to_index = {
        "Bava": 1,
        "Balava": 2,
        "Kaulava": 3,
        "Taitila": 4,
        "Gara": 5,
        "Vanija": 6,
        "Vishti": 7,
        "Shakuni": 8,
        "Chatushpada": 9,
        "Naga": 10,
        "Kimstughna": 11,
    }
    return karana_to_index[karana_name], karana_name


def build_panchang_snapshot(
    datetime_local: str | None,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
    mode: str,
) -> PanchangSnapshot:
    notes: list[str] = []

    local_dt = _parse_datetime_local(datetime_local)
    lat, lon = f1._get_location(place or "", latitude, longitude)
    tz_offset = _resolve_timezone_offset_hours(place or "", lon if longitude is None else longitude, timezone_offset_hours)

    sunrise_local, sunset_local, rise_set_notes = _compute_sunrise_sunset_local(local_dt.date(), float(lat), float(lon), tz_offset)
    notes.extend(rise_set_notes)

    if mode == "sunrise_tithi":
        if sunrise_local is not None:
            local_dt = sunrise_local.replace(tzinfo=None)
        else:
            local_dt = datetime.datetime.combine(local_dt.date(), datetime.time(6, 0))
            notes.append("sunrise unavailable, fallback to 06:00 local-time proxy")

    utc_dt = _local_to_utc_with_offset(local_dt, tz_offset)

    sun_lon = f1.sun_longitude(utc_dt)
    moon_lon = f1.moon_longitude(utc_dt)
    delta = (moon_lon - sun_lon) % 360.0

    tithi_1_30, tithi_name, paksha, tithi_in_paksha = _compute_tithi(delta)
    vara_1_7, vara_name = _compute_vara(local_dt)
    nakshatra_1_27, nakshatra_name = _compute_nakshatra(moon_lon)
    yoga_1_27, yoga_name = _compute_yoga(sun_lon, moon_lon)
    karana_1_11, karana_name = _compute_karana(delta)
    hindu_month = _hindu_solar_month_from_sun_longitude(sun_lon)
    sankranti_day = _is_sankranti_day(local_dt, tz_offset)

    return PanchangSnapshot(
        version="1.0.0",
        calculation_mode=mode,
        source_datetime_used=local_dt.isoformat(),
        source_timezone_offset_hours=round(float(tz_offset), 6),
        place=place or "",
        latitude=float(lat),
        longitude=float(lon),
        sun_longitude=round(sun_lon, 6),
        moon_longitude=round(moon_lon, 6),
        tithi_1_30=tithi_1_30,
        tithi_name=tithi_name,
        paksha=paksha,
        tithi_in_paksha_1_15=tithi_in_paksha,
        vara_1_7=vara_1_7,
        vara_name=vara_name,
        nakshatra_1_27=nakshatra_1_27,
        nakshatra_name=nakshatra_name,
        yoga_1_27=yoga_1_27,
        yoga_name=yoga_name,
        karana_1_11=karana_1_11,
        karana_name=karana_name,
        sunrise_local=sunrise_local.isoformat() if sunrise_local else None,
        sunset_local=sunset_local.isoformat() if sunset_local else None,
        hindu_solar_month=hindu_month,
        sankranti_day=sankranti_day,
        notes=notes,
    )
