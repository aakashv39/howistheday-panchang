"""Birth nakshatra and birth Moon sign, needed for Tara Bala and Chandra Bala."""

import datetime

import findyourrdaymethod1 as f1
import findyourrdaymethod3 as f3
from panchang_calculator import build_panchang_snapshot


def resolve_birth(
    birth_datetime_local: str | datetime.datetime | None = None,
    birth_place: str | None = None,
    birth_latitude: float | None = None,
    birth_longitude: float | None = None,
    birth_timezone_offset_hours: float | None = None,
    birth_nakshatra: str | None = None,
) -> dict | None:
    """Returns {nakshatra, moon_rashi_1_12, moon_rashi_name} or None.

    With a birth date-time we compute both. With only a nakshatra name we can
    do Tara Bala but not Chandra Bala.
    """
    if birth_datetime_local:
        value = birth_datetime_local.isoformat() if isinstance(birth_datetime_local, datetime.datetime) else str(birth_datetime_local)
        snap = build_panchang_snapshot(
            value, birth_place or "", birth_latitude, birth_longitude, birth_timezone_offset_hours, "exact_time"
        )
        return {
            "nakshatra": snap.nakshatra_name,
            "moon_rashi_1_12": snap.moon_rashi_1_12,
            "moon_rashi_name": snap.moon_rashi_name,
            "source": "birth_datetime",
        }
    if birth_nakshatra:
        name = f3.normalize_nakshatra_name(birth_nakshatra.strip())
        if name in f1.NAKSHATRAS:
            return {"nakshatra": name, "moon_rashi_1_12": None, "moon_rashi_name": None, "source": "birth_nakshatra"}
    return None
