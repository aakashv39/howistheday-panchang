"""Date-range Muhurat search: rank candidate days for an occasion/activity.

Each day is judged at sunrise (the tithi at sunrise rules the day, Session 2)
with the per-day activity_engine.evaluate_activity() call, then the best time
windows inside the day are found with muhurat_window.find_windows().

Some rejections only hold for part of the day (a yoga's first gati, Badra, a
gandanta junction, a nakshatra that changes at noon, ...). A day rejected only
by those is kept when a clean window exists later in the day.
"""

import datetime

import astro_time
import phal
import planet_rules
import special_rules as sr
from activity_engine import evaluate_activity
from muhurat_window import find_windows
from occasions import resolve_activity_text
from panchang_calculator import _compute_sunrise_sunset_local, _compute_tithi, _resolve_location

MAX_SEARCH_DAYS = 120
DEFAULT_MAX_RESULTS = 10
HARD_MAX_RESULTS = 50

# Rules that change within the day; a window can still be clean.
INTRADAY_RULE_IDS = {
    "PAKSHA_RANDRA",
    "TITHI_GANDANTA",
    "GANDANT_NAKSHATRA",
    "YOGA_EARLY_GATI_BLOCK",
    "YOGA_ALWAYS_REJECT",
    "YOGA_ACTIVITY_TRAVEL_AVOID",
    "YOGA_ACTIVITY_LEGAL_AVOID",
    "BADRA_MUKH",
    "BADRA_MRITYU_LOK",
    "KARANA_FIXED_REJECT",
    "NINDIT_TITHI_NAKSHATRA",
    "MASS_SHUNYA_NAKSHATRA",
    "TARA_BALA_UNFAVOURABLE",
    "CHANDRA_BALA_CHANDRASHTAMA",
    "SANKRANTI_AVOID",          # Session 11: only 16 gati either side (S11-9)
}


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
                if message and message not in messages:
                    messages.append(message)

    tara_bala = day_result.get("tara_bala")
    if tara_bala:
        state = "favourable" if tara_bala["favourable"] else "unfavourable"
        messages.append(f"Tara Bala: {tara_bala['tara_name']} ({state})")
    chandra = day_result.get("chandra_bala")
    if chandra:
        messages.append(f"Chandra Bala: Moon {chandra['house_from_birth_moon']}th from birth Moon ({chandra['strength']})")

    return messages


FACTOR_ELEMENT = {"tithi": "tithi", "vara": "vara", "nakshatra": "nakshatra", "karana": "karana", "yoga": "yoga"}


def _day_floor(day_result: dict) -> list[tuple[str, str, str]]:
    """Whole-day doshas per element (e.g. Kshaya tithi, a weekday that does not
    suit the work). Rules that change during the day are checked per moment
    in muhurat_window instead, so they are left out here."""
    floor: list[tuple[str, str, str]] = []
    for name, factor in day_result.get("factor_results", {}).items():
        element = FACTOR_ELEMENT.get(name)
        if not element:
            continue
        for item in (factor.get("result") or {}).get("reasons", []):
            if item.get("rule_id") not in INTRADAY_RULE_IDS and item.get("message"):
                floor.append((element, "bad", item["message"]))
    return floor


def _special_at_sunrise(date_value: datetime.date, latitude: float, longitude: float, tz: float) -> dict | None:
    """Sessions 9-10 rules at sunrise (the day's ruling moment)."""
    sunrise, _sunset, _notes = _compute_sunrise_sunset_local(date_value, latitude, longitude, tz)
    if sunrise is None:
        return None
    rise_utc = astro_time.to_utc(sunrise.replace(tzinfo=None), tz)
    sun, moon = astro_time.sun_moon(rise_utc)
    t30, _name, _paksha, base = _compute_tithi((moon - sun) % 360.0)
    summary = sr.day_summary(date_value, astro_time.vara_for_date(date_value), sun, moon, t30, base,
                             astro_time.lunar_month(rise_utc)["amanta"])
    noon_utc = astro_time.to_utc(datetime.datetime.combine(date_value, datetime.time(12, 0)), tz)
    summary["planet_rejects"] = planet_rules.day_rejects(noon_utc)          # Session 11
    return summary


def _special_messages(special: dict, activity: str) -> tuple[list[str], list[str], bool]:
    """(reject reasons, other notes, has an intraday dosha) from day_summary()."""
    rejects: list[str] = []
    notes: list[str] = []
    if special["holashtak"]:
        rejects.append("Holashtak (Phalgun Shukla 8 to Purnima): avoid all ceremonies.")
    rejects.extend(special.get("planet_rejects") or [])
    sm = special["sun_moon_yoga"]
    if sm["ravi"]:
        notes.append("Ravi yoga at sunrise: very favourable, any work can be done.")
    elif sm["aadal"] or sm["vidal"]:
        notes.append(f"{sm['name']} yoga at sunrise (Moon {sm['count_from_sun']} from the Sun's nakshatra): avoid good work.")
    if special["moon_nakshatra_avoided"]:
        notes.append(f"Moon's nakshatra is avoided: {special['moon_nakshatra_avoided']}.")
    if special["pushkar_yoga"]:
        notes.append(f"{special['pushkar_yoga']['name']} yoga: {special['pushkar_yoga']['effect']}")
    baan = special["baan_panchak"]
    if baan:
        notes.append(f"{baan['name']} panchak today: avoid {baan['avoid']}.")
    if special["moon_panchak"]:
        notes.append("Moon panchak: avoid cremation work and travel towards the south.")
    combo = special.get("vara_tithi_nakshatra")
    if combo:  # whole day when it holds at sunrise: V2
        extra = f", above all {combo['especially']}" if combo["especially"] else ""
        rejects.append(f"Weekday with tithi {combo['tithi_base']} and {combo['nakshatra']} nakshatra: "
                       f"avoid the day for good work{extra}.")
    kul = special.get("kul_akul")
    if kul:
        bonus, caution = sr.kul_akul_effect(kul, activity)
        if bonus or caution:
            notes.append(f"{bonus or caution} (weekday {kul['vara']}, tithi {kul['tithi']}, "
                         f"nakshatra {kul['nakshatra']}).")
    intraday = bool(sm["aadal"] or sm["vidal"] or special["moon_nakshatra_avoided"])
    return rejects, notes, intraday


def _evaluate_day(
    date_value: datetime.date,
    place: str,
    latitude: float,
    longitude: float,
    timezone_offset_hours: float,
    activity: str,
    mode: str,
    birth: dict | None,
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
        birth.get("nakshatra") if birth else None,
        birth.get("moon_rashi_1_12") if birth else None,
    )
    panchang = result.get("panchang", {})
    score = int(result.get("score") or 0)
    verdict = result.get("verdict")
    reasons = _collect_reasons(result)
    reason_ids = set(result.get("reason_ids", []))

    special = _special_at_sunrise(date_value, latitude, longitude, timezone_offset_hours)
    special_rejects, special_notes, special_intraday = (
        _special_messages(special, activity) if special else ([], [], False))
    reasons = special_rejects + reasons + special_notes
    if special_rejects:
        verdict = "reject"
        reason_ids = set()  # whole-day rejection: no time window can save it
        score = min(score, 20)

    # Every day is scored by the Session 8 phal weights, so the user can still
    # choose the best available time when no window is fully clean.
    scan = find_windows(date_value, latitude, longitude, timezone_offset_hours, activity, birth,
                        day_floor=_day_floor(result))

    windows: dict | None = None
    intraday_only = verdict == "reject" and reason_ids and reason_ids <= INTRADAY_RULE_IDS
    if (verdict != "reject" or intraday_only) and not special_rejects:
        windows = scan
        if not windows["windows"]:
            if intraday_only or special_intraday:
                verdict = "reject"
            else:
                verdict = "caution"
                score = max(0, score - 10)
                reasons.append("No clean time window in the daytime; check the hours carefully.")
        elif intraday_only:
            verdict = "caution"
            score = max(0, score - 10)
            reasons.insert(0, "Good only in the time window shown; the sunrise period has a dosha.")
        elif special_intraday:
            verdict = "caution" if verdict == "allow" else verdict
            score = max(0, score - 10)
            reasons.insert(0, "Good only in the time window shown; part of the day has a dosha.")
    if special and special["sun_moon_yoga"]["ravi"] and verdict != "reject":
        score = min(100, score + 5)

    return {
        "date": date_value.isoformat(),
        "weekday_name": date_value.strftime("%A"),
        "score": score,
        "grade": _grade_for_score(score),
        "verdict": verdict,
        "tags": {
            "vara_name": panchang.get("vara_name"),
            "tithi_name": panchang.get("tithi_name"),
            "paksha": panchang.get("paksha"),
            "nakshatra_name": panchang.get("nakshatra_name"),
            "yoga_name": panchang.get("yoga_name"),
            "karana_name": panchang.get("karana_name"),
        },
        "reasons": reasons,
        "tara_bala": result.get("tara_bala"),
        "chandra_bala": result.get("chandra_bala"),
        "windows": (windows or {}).get("windows", []),
        "options": scan.get("options", []),
        "day_doshas": special_rejects,
        "avoided_today": (windows or {}).get("avoided_today", []),
        "sunrise_local": panchang.get("sunrise_local"),
        "sunset_local": panchang.get("sunset_local"),
    }


def rank_options(day_results: list[dict], limit: int, per_day: int = 2) -> list[dict]:
    """Best phal options across the range: most points first, then fewer
    whole-day doshas (planet rules, Holashtak, ...), then the earlier date.
    At most `per_day` options from one date so the list covers more days."""
    pool: list[dict] = []
    for day in day_results:
        for opt in day.get("options", [])[:per_day]:
            pool.append({
                "date": day["date"],
                "weekday_name": day["weekday_name"],
                "tags": day["tags"],
                "day_doshas": day.get("day_doshas", []),
                **opt,
            })
    pool.sort(key=lambda o: (-o["points"], len(o["day_doshas"]), o["date"], o["start"]))
    return pool[:limit]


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
    birth: dict | None = None,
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

    # Resolve the place once so the per-day loop never repeats a geocode lookup.
    lat, lon, tz, _tz_name, _source, _notes = _resolve_location(place or "", latitude, longitude, timezone_offset_hours)

    if birth is None and birth_nakshatra:
        birth = {"nakshatra": birth_nakshatra, "moon_rashi_1_12": None}

    day_results: list[dict] = []
    current = start_date
    while current <= end_date:
        day_results.append(_evaluate_day(current, place, lat, lon, tz, resolved_activity, mode, birth))
        current += datetime.timedelta(days=1)

    ranked = [day for day in day_results if day["verdict"] != "reject"]
    ranked.sort(key=lambda day: (day["score"], bool(day["windows"])), reverse=True)
    top_results = ranked[:capped_max_results]
    options = rank_options(day_results, capped_max_results)

    return {
        "version": "1.1.0",
        "tool_name": "muhurat_search",
        "category": category,
        "subcategory": subcategory,
        "activity": resolved_activity,
        "date_range": {"from": date_from, "to": date_to, "days_scanned": span_days},
        "place": place,
        "personalised": bool(birth),
        "birth": birth,
        "results": top_results,
        "options": options,
        "phal_weights": dict(phal.WEIGHTS),
        "phal_order": list(phal.ELEMENTS),
        "notes": [
            "options: every time of the range scored by the Session 8 phal weights "
            "(tithi 1, vara 4, nakshatra 8, yoga 16, karana 32, Tara Bala 160, Chandra Bala 100, lagna 100); "
            "best first; the user chooses",
            "results are sorted by score descending and exclude reject-verdict days",
            "score is weighted; each day also lists its best time windows",
            f"date range capped at {MAX_SEARCH_DAYS} days per request",
        ],
    }
