"""Planetary sub-day hour (Hora) lookup — a supplementary muhurat tool.

Per the source guidance, Hora is a fallback method: "agar din undecided hai"
(if the day itself can't be chosen), pick a favorable hour within whatever day
is available. It is informational rather than a reject/allow gate, so unlike
the other engines it is NOT folded into activity_engine.py's verdict
aggregation - it's exposed as an independent tool.
"""

import datetime
from dataclasses import asdict

from panchang_calculator import build_panchang_snapshot

# Chaldean order horas cycle through, regardless of weekday.
CHALDEAN_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]

# vara_1_7 (Ravivar=1 .. Shanivar=7, matching panchang_calculator.VARA_NAMES) ->
# that weekday's ruling planet, which is always hora #1 of that weekday
# ("somvar ko phela hora hamesha moon ka hota hai" in the source guidance).
WEEKDAY_LORD = {1: "Sun", 2: "Moon", 3: "Mars", 4: "Mercury", 5: "Jupiter", 6: "Venus", 7: "Saturn"}

PLANET_GUIDANCE: dict[str, list[str]] = {
    "Saturn": ["long-duration work", "stability-focused work"],
    "Jupiter": ["religious work", "advice-seeking", "finance"],
    "Mars": ["conflict/competitive work", "surgery", "sports"],
    "Sun": ["authority", "government work", "leadership"],
    "Venus": ["luxury", "relationships", "agreements", "art"],
    "Mercury": ["urgent work", "communication", "trade"],
    "Moon": ["travel", "public-facing work", "emotional matters"],
}

# Activity keyword -> planet whose hora is favorable, from the doc's worked examples.
_ACTIVITY_KEYWORD_TO_PLANET = [
    ("long", "Saturn"),
    ("duration", "Saturn"),
    ("stability", "Saturn"),
    ("fight", "Mars"),
    ("conflict", "Mars"),
    ("dispute", "Mars"),
    ("competition", "Mars"),
    ("surgery", "Mars"),
    ("urgent", "Mercury"),
    ("quick", "Mercury"),
    ("communication", "Mercury"),
    ("trade", "Mercury"),
    ("luxury", "Venus"),
    ("agreement", "Venus"),
    ("relationship", "Venus"),
]


def _normalize_activity(activity: str | None) -> str:
    if not activity:
        return "general"
    return activity.strip().lower()


def _recommended_planet_for_activity(normalized_activity: str) -> str | None:
    for keyword, planet in _ACTIVITY_KEYWORD_TO_PLANET:
        if keyword in normalized_activity:
            return planet
    return None


def _parse_datetime_local(value: str | None) -> datetime.datetime:
    if not value:
        return datetime.datetime.now()
    return datetime.datetime.fromisoformat(value)


def _snapshot_for_date(
    date_value: datetime.date,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
) -> dict:
    snap = build_panchang_snapshot(
        datetime.datetime.combine(date_value, datetime.time(12, 0)).isoformat(),
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        "exact_time",
    )
    return asdict(snap)


def _parse_sunrise_sunset(snapshot: dict) -> tuple[datetime.datetime | None, datetime.datetime | None]:
    sunrise = datetime.datetime.fromisoformat(snapshot["sunrise_local"]).replace(tzinfo=None) if snapshot["sunrise_local"] else None
    sunset = datetime.datetime.fromisoformat(snapshot["sunset_local"]).replace(tzinfo=None) if snapshot["sunset_local"] else None
    return sunrise, sunset


def _hora_planet(weekday_lord: str, hora_number_1_24: int) -> str:
    start_idx = CHALDEAN_ORDER.index(weekday_lord)
    return CHALDEAN_ORDER[(start_idx + hora_number_1_24 - 1) % 7]


def evaluate_hora(
    datetime_local: str | None,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
    activity: str | None,
) -> dict:
    normalized_activity = _normalize_activity(activity)
    requested_dt = _parse_datetime_local(datetime_local)

    prev_snap = _snapshot_for_date(requested_dt.date() - datetime.timedelta(days=1), place, latitude, longitude, timezone_offset_hours)
    today_snap = _snapshot_for_date(requested_dt.date(), place, latitude, longitude, timezone_offset_hours)
    next_snap = _snapshot_for_date(requested_dt.date() + datetime.timedelta(days=1), place, latitude, longitude, timezone_offset_hours)

    prev_sunrise, prev_sunset = _parse_sunrise_sunset(prev_snap)
    today_sunrise, today_sunset = _parse_sunrise_sunset(today_snap)
    next_sunrise, _next_sunset = _parse_sunrise_sunset(next_snap)

    notes: list[str] = []

    if today_sunrise is not None and requested_dt < today_sunrise and prev_sunset is not None:
        # Still within the previous local day's night-hora span (before today's sunrise).
        anchor_sunrise, anchor_sunset, anchor_next_sunrise = prev_sunrise, prev_sunset, today_sunrise
        anchor_vara = int(prev_snap["vara_1_7"])
    else:
        anchor_sunrise, anchor_sunset, anchor_next_sunrise = today_sunrise, today_sunset, next_sunrise
        anchor_vara = int(today_snap["vara_1_7"])

    weekday_lord = WEEKDAY_LORD[int(today_snap["vara_1_7"])]

    if anchor_sunrise is None or anchor_sunset is None or anchor_next_sunrise is None:
        notes.append("sunrise/sunset unavailable; falling back to a fixed 1-hour-per-hora, midnight-anchored approximation")
        hora_number = (requested_dt.hour % 24) + 1
        anchor_weekday_lord = WEEKDAY_LORD[int(today_snap["vara_1_7"])]
        current_planet = _hora_planet(anchor_weekday_lord, hora_number)
        hora_start, hora_end = None, None
        remaining_horas: list[dict] = []
    else:
        anchor_weekday_lord = WEEKDAY_LORD[anchor_vara]

        if anchor_sunrise <= requested_dt < anchor_sunset:
            hora_duration = (anchor_sunset - anchor_sunrise) / 12
            elapsed = requested_dt - anchor_sunrise
            hora_number = min(12, int(elapsed / hora_duration) + 1)
        else:
            hora_duration = (anchor_next_sunrise - anchor_sunset) / 12
            elapsed = requested_dt - anchor_sunset
            night_hora_number = min(12, max(0, int(elapsed / hora_duration)) + 1)
            hora_number = 12 + night_hora_number

        current_planet = _hora_planet(anchor_weekday_lord, hora_number)

        remaining_horas = []
        for n in range(hora_number, 25):
            if n <= 12:
                seg_duration = (anchor_sunset - anchor_sunrise) / 12
                seg_start = anchor_sunrise + seg_duration * (n - 1)
            else:
                seg_duration = (anchor_next_sunrise - anchor_sunset) / 12
                seg_start = anchor_sunset + seg_duration * (n - 13)
            seg_end = seg_start + seg_duration
            remaining_horas.append(
                {
                    "hora_number_1_24": n,
                    "planet": _hora_planet(anchor_weekday_lord, n),
                    "start_local": seg_start.isoformat(),
                    "end_local": seg_end.isoformat(),
                }
            )

        if hora_number <= 12:
            seg_duration = (anchor_sunset - anchor_sunrise) / 12
            hora_start = anchor_sunrise + seg_duration * (hora_number - 1)
        else:
            seg_duration = (anchor_next_sunrise - anchor_sunset) / 12
            hora_start = anchor_sunset + seg_duration * (hora_number - 13)
        hora_end = hora_start + seg_duration

    recommended_planet = _recommended_planet_for_activity(normalized_activity)
    for entry in remaining_horas:
        entry["matches_activity"] = recommended_planet is not None and entry["planet"] == recommended_planet

    upcoming_favorable = [entry for entry in remaining_horas if entry["matches_activity"]]

    supporting_signals: list[dict] = []
    if recommended_planet is not None and current_planet == recommended_planet:
        supporting_signals.append(
            {
                "rule_id": "HORA_ACTIVITY_MATCH",
                "message": f"Current hora ({current_planet}) matches the recommended planet for this activity.",
                "context": {"planet": current_planet, "activity": normalized_activity},
            }
        )

    return {
        "version": "1.0.0",
        "tool_name": "muhurat_hora_evaluate",
        "activity": normalized_activity,
        "current_hora": {
            "hora_number_1_24": hora_number,
            "planet": current_planet,
            "start_local": hora_start.isoformat() if hora_start else None,
            "end_local": hora_end.isoformat() if hora_end else None,
            "guidance": PLANET_GUIDANCE.get(current_planet, []),
        },
        "recommended_planet": recommended_planet,
        "supporting_signals": supporting_signals,
        "upcoming_favorable_horas": upcoming_favorable,
        "weekday_lord": weekday_lord,
        "notes": [
            "hora is a supplementary/fallback tool for sub-day timing, not a reject/allow gate",
            "not included in activity_engine.py's verdict aggregation",
            *notes,
        ],
    }
