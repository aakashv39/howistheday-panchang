"""Date-range Muhurat search: rank candidate days for an occasion/activity.

Every other muhurat endpoint answers "is this exact date/time good?" for one
instant. This module answers "which days in this range are good?" by looping
the existing per-day activity_engine.evaluate_activity() call across the
range and ranking the results - no new astronomical computation, just
scan + rank + present on top of what already exists.
"""

import datetime

from activity_engine import evaluate_activity
from occasions import resolve_activity_text

MAX_SEARCH_DAYS = 120
DEFAULT_MAX_RESULTS = 10
HARD_MAX_RESULTS = 50


class MuhuratSearchError(ValueError):
    """Raised for invalid search parameters (bad range, range too large)."""


def _grade_for_score(score: int) -> str:
    if score >= 85:
        return "Excellent"
    if score >= 70:
        return "Good"
    if score >= 50:
        return "Fair"
    return "Avoid"


def _collect_reasons(day_result: dict) -> list[str]:
    messages: list[str] = []
    for factor in day_result.get("factor_results", {}).values():
        result = factor.get("result") or {}
        for bucket in ("reasons", "warnings", "supporting_signals"):
            for item in result.get(bucket, []):
                message = item.get("message")
                if message:
                    messages.append(message)

    tara_bala = day_result.get("tara_bala")
    if tara_bala:
        state = "favourable" if tara_bala["favourable"] else "unfavourable"
        messages.append(f"Tara Bala: {tara_bala['tara_name']} ({state})")

    return messages


def _evaluate_day(
    date_value: datetime.date,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
    activity: str,
    mode: str,
    birth_nakshatra: str | None,
) -> dict:
    datetime_local = datetime.datetime.combine(date_value, datetime.time(12, 0)).isoformat()
    result = evaluate_activity(
        datetime_local,
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        activity,
        mode,
        True,
        birth_nakshatra,
    )
    panchang = result.get("panchang", {})

    return {
        "date": date_value.isoformat(),
        "weekday_name": date_value.strftime("%A"),
        "score": result.get("score"),
        "grade": _grade_for_score(int(result.get("score") or 0)),
        "verdict": result.get("verdict"),
        "tags": {
            "vara_name": panchang.get("vara_name"),
            "tithi_name": panchang.get("tithi_name"),
            "nakshatra_name": panchang.get("nakshatra_name"),
            "yoga_name": panchang.get("yoga_name"),
            "karana_name": panchang.get("karana_name"),
        },
        "reasons": _collect_reasons(result),
        "tara_bala": result.get("tara_bala"),
        "sunrise_local": panchang.get("sunrise_local"),
        "sunset_local": panchang.get("sunset_local"),
    }


def search_muhurat(
    activity: str | None,
    date_from: str,
    date_to: str,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
    birth_nakshatra: str | None,
    max_results: int,
    mode: str,
    category: str | None = None,
    subcategory: str | None = None,
    custom_activity_description: str | None = None,
) -> dict:
    try:
        start_date = datetime.date.fromisoformat(date_from)
        end_date = datetime.date.fromisoformat(date_to)
    except ValueError as exc:
        raise MuhuratSearchError(f"date_from/date_to must be YYYY-MM-DD dates: {exc}") from exc

    if end_date < start_date:
        raise MuhuratSearchError("date_to must not be before date_from")

    span_days = (end_date - start_date).days + 1
    if span_days > MAX_SEARCH_DAYS:
        raise MuhuratSearchError(f"date range spans {span_days} days; the maximum is {MAX_SEARCH_DAYS} days per request")

    resolved_activity = resolve_activity_text(activity, category, subcategory, custom_activity_description)
    capped_max_results = max(1, min(max_results or DEFAULT_MAX_RESULTS, HARD_MAX_RESULTS))

    day_results: list[dict] = []
    current = start_date
    while current <= end_date:
        day_results.append(
            _evaluate_day(current, place, latitude, longitude, timezone_offset_hours, resolved_activity, mode, birth_nakshatra)
        )
        current += datetime.timedelta(days=1)

    ranked = [day for day in day_results if day["verdict"] != "reject"]
    ranked.sort(key=lambda day: day["score"], reverse=True)
    top_results = ranked[:capped_max_results]

    return {
        "version": "1.0.0",
        "tool_name": "muhurat_search",
        "category": category,
        "subcategory": subcategory,
        "activity": resolved_activity,
        "date_range": {"from": date_from, "to": date_to, "days_scanned": span_days},
        "place": place,
        "results": top_results,
        "notes": [
            "results are sorted by score descending and exclude reject-verdict days",
            f"date range capped at {MAX_SEARCH_DAYS} days per request",
        ],
    }
