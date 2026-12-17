import datetime
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from findyourrdaymethod1 import calculate_prediction
from findyourrdaymethod2 import calculate_prediction_method2
from findyourrdaymethod3 import calculate_prediction_method3
from activity_engine import evaluate_activity
from birth_details import resolve_birth
from muhurat_window import find_windows
from my_day import evaluate_my_day
from day_prediction import evaluate_day_prediction
from panchang_calculator import _resolve_location
from panchang_details import build_day_details
from hora_engine import evaluate_hora
from karana_engine import evaluate_karana
from muhurat_search import MuhuratSearchError, search_muhurat
from nakshatra_engine import evaluate_nakshatra
from occasions import ACTIVITY_CATEGORIES, resolve_activity_text
from panchang_calculator import build_panchang_snapshot
from tithi_engine import evaluate_tithi
from tithi_pravesh import build_tithi_pravesh
from vara_engine import evaluate_vara
from yoga_engine import evaluate_yoga

app = FastAPI(
    title="Panchang & Muhurat API",
    description=(
        "Hindu Panchang calculation and Muhurat (auspicious-timing) rule evaluation, "
        "intended for direct HTTP use and as tools for a multi-agent orchestrator. "
        "The Gradio UI in this repo is for manual testing only, not a production surface."
    ),
    version="1.0.0",
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Ensures a tool-calling agent always gets a parseable JSON error body
    # instead of a bare 500 with no body, even for failures not already
    # handled defensively inside individual engines (e.g. an unexpected
    # third-party API response shape).
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
                "path": request.url.path,
            }
        },
    )


class PanchangRequest(BaseModel):
    birth_date: str | datetime.datetime | None = None
    birth_nakshatra: str | None = None
    birth_place: str | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    today_date: str | datetime.datetime | None = None
    use_birth_nak: str = "No"


class PanchangSnapshotRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    mode: Literal["exact_time", "sunrise_tithi"] = "exact_time"


class TithiEvaluateRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str = "general"
    mode: Literal["exact_time", "sunrise_tithi"] = "sunrise_tithi"


class ActivityEvaluateRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str = "general"
    mode: Literal["exact_time", "sunrise_tithi"] = "sunrise_tithi"
    strict_mode: bool = True
    birth_nakshatra: str | None = None
    birth_datetime_local: datetime.datetime | None = None
    birth_place: str | None = None
    birth_latitude: float | None = None
    birth_longitude: float | None = None
    birth_timezone_offset_hours: float | None = None


class VaraEvaluateRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str = "general"
    mode: Literal["exact_time", "sunrise_tithi"] = "sunrise_tithi"


class NakshatraEvaluateRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str = "general"
    mode: Literal["exact_time", "sunrise_tithi"] = "sunrise_tithi"
    birth_nakshatra: str | None = None
    birth_datetime_local: datetime.datetime | None = None
    birth_place: str | None = None
    birth_latitude: float | None = None
    birth_longitude: float | None = None
    birth_timezone_offset_hours: float | None = None


class YogaEvaluateRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str = "general"
    mode: Literal["exact_time", "sunrise_tithi"] = "sunrise_tithi"


class KaranaEvaluateRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str = "general"
    mode: Literal["exact_time", "sunrise_tithi"] = "sunrise_tithi"


class HoraEvaluateRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str = "general"


class MuhuratSearchRequest(BaseModel):
    activity: str | None = None
    category: str | None = None
    subcategory: str | None = None
    custom_activity_description: str | None = None
    date_from: str
    date_to: str
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    birth_nakshatra: str | None = None
    birth_datetime_local: datetime.datetime | None = None
    birth_place: str | None = None
    birth_latitude: float | None = None
    birth_longitude: float | None = None
    birth_timezone_offset_hours: float | None = None
    max_results: int = 10
    mode: Literal["exact_time", "sunrise_tithi"] = "sunrise_tithi"


class DayDetailsRequest(BaseModel):
    date: datetime.date
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    now_local: datetime.datetime | None = None


class WindowsRequest(BaseModel):
    date: datetime.date
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str | None = None
    category: str | None = None
    subcategory: str | None = None
    custom_activity_description: str | None = None
    birth_nakshatra: str | None = None
    birth_datetime_local: datetime.datetime | None = None
    birth_place: str | None = None
    birth_latitude: float | None = None
    birth_longitude: float | None = None
    birth_timezone_offset_hours: float | None = None
    max_windows: int = 3


class MyDayRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    birth_nakshatra: str | None = None
    birth_datetime_local: datetime.datetime | None = None
    birth_place: str | None = None
    birth_latitude: float | None = None
    birth_longitude: float | None = None
    birth_timezone_offset_hours: float | None = None


class TithiPraveshRequest(BaseModel):
    birth_datetime_local: datetime.datetime
    birth_place: str | None = None
    birth_latitude: float | None = None
    birth_longitude: float | None = None
    birth_timezone_offset_hours: float | None = None
    year: int | None = None                       # TP of this year; default: the TP year running on for_date
    for_date: datetime.date | None = None         # default today
    place: str | None = None                      # where the person lives now (default: birth place)
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None


def _birth_from(request) -> dict | None:
    return resolve_birth(
        request.birth_datetime_local,
        request.birth_place,
        request.birth_latitude,
        request.birth_longitude,
        request.birth_timezone_offset_hours,
        request.birth_nakshatra,
    )


@app.get("/api/health", summary="Health check", description="Liveness check for the API service.")
def health() -> dict:
    return {"status": "ok"}


@app.post(
    "/api/panchang",
    summary="Legacy numerology prediction (method 1)",
    description="Personal daily-number numerology prediction from birth nakshatra + weekday + tithi. Not a muhurat/panchang engine; kept separate from the /api/muhurat/* tools.",
)
def panchang_api(request: PanchangRequest) -> dict:
    return calculate_prediction(
        request.birth_date,
        request.birth_nakshatra or "",
        request.birth_place,
        request.place,
        request.today_date,
        request.use_birth_nak,
        request.latitude,
        request.longitude,
    )


@app.post(
    "/api/panchang/method2",
    summary="Legacy numerology prediction (method 2)",
    description="Alternate-weighting variant of the method-1 numerology prediction. Not a muhurat/panchang engine.",
)
def panchang_api_method2(request: PanchangRequest) -> dict:
    return calculate_prediction_method2(
        request.birth_date,
        request.birth_nakshatra or "",
        request.birth_place,
        request.place,
        request.today_date,
        request.use_birth_nak,
        request.latitude,
        request.longitude,
    )


@app.post(
    "/api/panchang/method3",
    summary="Legacy numerology prediction (Navtara Chakra)",
    description="9-star Navtara Chakra cycle prediction from birth nakshatra. Not a muhurat/panchang engine.",
)
def panchang_api_method3(request: PanchangRequest) -> dict:
    return calculate_prediction_method3(
        request.birth_date,
        request.birth_nakshatra or "",
        request.place,
        request.today_date,
        request.use_birth_nak,
        request.latitude,
        request.longitude,
    )


@app.post(
    "/api/muhurat/panchang-snapshot",
    summary="Full Panchang snapshot for a date/time and location",
    description=(
        "Computes Tithi, Vara, Nakshatra, Yoga, Karana, sunrise/sunset, Hindu solar month, "
        "moon rashi, and lagna rashi for any location. Location can be given as lat/long, "
        "as lat/long with an explicit timezone_offset_hours, or as a bare place name (geocoded). "
        "Tool name for agent registration: muhurat_panchang_snapshot."
    ),
)
def panchang_snapshot_api(request: PanchangSnapshotRequest) -> dict:
    snapshot = build_panchang_snapshot(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.mode,
    )
    return snapshot.__dict__


@app.post(
    "/api/muhurat/tithi-evaluate",
    summary="Evaluate tithi rejection rules for muhurat",
    description="Rejection-first tithi evaluation: verdict, score, reasons, warnings for a date/time, location, and activity. Tool name for agent registration: muhurat_tithi_evaluate.",
)
def tithi_evaluate_api(request: TithiEvaluateRequest) -> dict:
    return evaluate_tithi(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
        request.mode,
    )


@app.post(
    "/api/muhurat/nakshatra-evaluate",
    summary="Evaluate nakshatra rules for muhurat",
    description=(
        "Nakshatra evaluation covering nindit tithi/nakshatra combos, mass-shunya nakshatra, gandant, "
        "vish ghati, and kharab rashi. If birth_nakshatra is supplied, also runs the Navtara Bal "
        "birth-nakshatra-relative good/bad-day check. Tool name for agent registration: muhurat_nakshatra_evaluate."
    ),
)
def nakshatra_evaluate_api(request: NakshatraEvaluateRequest) -> dict:
    birth = _birth_from(request)
    return evaluate_nakshatra(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
        request.mode,
        birth["nakshatra"] if birth else None,
        birth["moon_rashi_1_12"] if birth else None,
    )


@app.post(
    "/api/muhurat/yoga-evaluate",
    summary="Evaluate yoga rules for muhurat",
    description="Full 27-yoga rule table evaluation with always-reject yogas, blocked-start-gati windows, and activity overlays. Tool name for agent registration: muhurat_yoga_evaluate.",
)
def yoga_evaluate_api(request: YogaEvaluateRequest) -> dict:
    return evaluate_yoga(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
        request.mode,
    )


@app.post(
    "/api/muhurat/vara-evaluate",
    summary="Evaluate weekday (vara) rules for muhurat",
    description="Weekday-based activity guidance including the Saturday iron/oil avoidance rule and keyword-based activity-category alignment. Tool name for agent registration: muhurat_vara_evaluate.",
)
def vara_evaluate_api(request: VaraEvaluateRequest) -> dict:
    return evaluate_vara(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
        request.mode,
    )


@app.post(
    "/api/muhurat/karana-evaluate",
    summary="Evaluate karana rules for muhurat",
    description=(
        "Karana evaluation: Vishti (unconditional hard reject), fixed karanas rejected outside their "
        "narrow permitted use (medicine/tantra, animal-related, poison/epidemic, puja/dan/pitru), and "
        "movable-karana activity alignment. Tool name for agent registration: muhurat_karana_evaluate."
    ),
)
def karana_evaluate_api(request: KaranaEvaluateRequest) -> dict:
    return evaluate_karana(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
        request.mode,
    )


@app.post(
    "/api/muhurat/hora-evaluate",
    summary="Look up the current planetary Hora (sub-day timing fallback)",
    description=(
        "Supplementary sub-day timing tool: current planetary hora, its guidance, and upcoming horas "
        "in the day matching the given activity. Informational only, not a reject/allow gate, and not "
        "included in muhurat_activity_evaluate's verdict. Tool name for agent registration: muhurat_hora_evaluate."
    ),
)
def hora_evaluate_api(request: HoraEvaluateRequest) -> dict:
    return evaluate_hora(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
    )


@app.post(
    "/api/muhurat/activity-evaluate",
    summary="Combined final muhurat verdict for an activity",
    description=(
        "Aggregates tithi, nakshatra, vara, yoga, and karana engines into one verdict/score for an "
        "activity at a date/time and location. If birth_nakshatra is supplied, also folds in the "
        "Tara Bala (Navtara Chakra) check. Tool name for agent registration: muhurat_activity_evaluate."
    ),
)
def activity_evaluate_api(request: ActivityEvaluateRequest) -> dict:
    birth = _birth_from(request)
    return evaluate_activity(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
        request.mode,
        request.strict_mode,
        birth["nakshatra"] if birth else None,
        birth["moon_rashi_1_12"] if birth else None,
    )


@app.get(
    "/api/muhurat/activity-categories",
    summary="List the category/subcategory activity taxonomy for muhurat search",
    description=(
        "25-category activity picker (24 categories plus \"other_custom\" for free-text input), each with "
        "its specific subcategories, for populating a category -> subcategory selector. Pass the category "
        "id as `category` (optionally `subcategory` too) to /api/muhurat/search. When `category` is "
        "\"other_custom\", also pass `custom_activity_description` and it will be classified to the "
        "closest category via keyword matching."
    ),
)
def activity_categories_api() -> dict:
    return {
        "categories": [
            {
                "id": category_id,
                "display_name": entry["display_name"],
                "subcategories": [
                    {"id": subcategory_id, "display_name": subcategory_label}
                    for subcategory_id, subcategory_label in entry["subcategories"].items()
                ],
            }
            for category_id, entry in ACTIVITY_CATEGORIES.items()
        ]
    }


@app.post(
    "/api/muhurat/search",
    summary="Search a date range for the best muhurat dates",
    description=(
        "Scans every day in [date_from, date_to] (max 120 days), evaluates each via the same logic as "
        "muhurat_activity_evaluate, and returns the top max_results days sorted by score descending "
        "(reject-verdict days excluded). Pass a `category` id (see /api/muhurat/activity-categories), "
        "optionally with a `subcategory` id for a more specific match; use category \"other_custom\" with "
        "`custom_activity_description` for free text; or pass a free-text `activity` override directly. "
        "Tool name for agent registration: muhurat_search."
    ),
)
def muhurat_search_api(request: MuhuratSearchRequest) -> dict:
    try:
        return search_muhurat(
            request.activity,
            request.date_from,
            request.date_to,
            request.place,
            request.latitude,
            request.longitude,
            request.timezone_offset_hours,
            request.birth_nakshatra,
            request.max_results,
            request.mode,
            request.category,
            request.subcategory,
            request.custom_activity_description,
            _birth_from(request),
        )
    except MuhuratSearchError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



def _location(request) -> tuple[float, float, float]:
    lat, lon, tz, _name, _source, _notes = _resolve_location(
        request.place or "", request.latitude, request.longitude, request.timezone_offset_hours
    )
    return lat, lon, tz


@app.post(
    "/api/panchang/day-details",
    summary="Full day Panchang (sunrise to next sunrise)",
    description=(
        "Five elements with start/end times, tithi group/lord/strength, sukshma tithi, solar and lunar month, "
        "Ritu, Ayana, year lord, Rahu Kaal, Yamaganda, Gulika (day and night), Abhijit, Badra (lok, mukh, puchh, "
        "direction), Varjyam, gandanta, 30 muhurtas and 24 horas."
    ),
)
def day_details_api(request: DayDetailsRequest) -> dict:
    lat, lon, tz = _location(request)
    try:
        return build_day_details(request.date, lat, lon, tz, request.place,
                                 request.now_local.replace(tzinfo=None) if request.now_local else None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post(
    "/api/muhurat/windows",
    summary="Best time windows inside one day for an activity",
    description="Walks sunrise to sunset and returns the clean windows (no Rahu/Yamaganda/Gulika, Badra, Varjyam, gandanta, ...), best first.",
)
def windows_api(request: WindowsRequest) -> dict:
    lat, lon, tz = _location(request)
    activity = resolve_activity_text(request.activity, request.category, request.subcategory, request.custom_activity_description)
    return find_windows(request.date, lat, lon, tz, activity, _birth_from(request), max(1, min(request.max_windows, 10)))


@app.post(
    "/api/panchang/my-day",
    summary="How will my day go (Session 4 methods 1 and 2, Tara and Chandra Bala)",
    description="Needs birth_datetime_local (+ birth place/coordinates) or birth_nakshatra.",
)
def my_day_api(request: MyDayRequest) -> dict:
    birth = _birth_from(request)
    if not birth:
        raise HTTPException(status_code=400, detail="birth_datetime_local or birth_nakshatra is required")
    return evaluate_my_day(
        birth,
        request.datetime_local.replace(tzinfo=None).isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
    )


@app.post(
    "/api/day-prediction",
    summary="How is my day: the three personal day methods and their combined verdict",
    description=(
        "Runs Method 1, Method 2 and Method 3 (Navtara Chakra) on the user's birth details and "
        "returns each outcome plus the verdict most methods agree on. Needs birth_datetime_local "
        "(+ birth place/coordinates) or birth_nakshatra."
    ),
)
def day_prediction_api(request: MyDayRequest) -> dict:
    birth = _birth_from(request)
    if not birth:
        raise HTTPException(status_code=400, detail="birth_datetime_local or birth_nakshatra is required")
    return evaluate_day_prediction(
        birth,
        request.datetime_local.replace(tzinfo=None).isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
    )



@app.post(
    "/api/tithi-pravesh",
    summary="Tithi Pravesh: the yearly chart when the birth tithi returns",
    description=(
        "Finds the moment the Sun-Moon angle of birth returns (Sun in its birth sign) for the given year, casts the TP "
        "chart and reads it by 'Tithi Pravesh.docx': five elements and hora, dagdha rashis, tithi group, amsha, "
        "nakshatra trend (Brahma/Vishnu/Rudra), vaar lord and hora lord, lagna lords, planets near the lagna, "
        "afflicted houses, the important month and its 2.5 important days, monthly TP dates and the jyotirlinga."
    ),
)
def tithi_pravesh_api(request: TithiPraveshRequest) -> dict:
    try:
        return build_tithi_pravesh(
            request.birth_datetime_local.replace(tzinfo=None).isoformat(), request.birth_place or "",
            request.birth_latitude, request.birth_longitude, request.birth_timezone_offset_hours,
            request.year, request.for_date.isoformat() if request.for_date else None,
            request.place, request.latitude, request.longitude, request.timezone_offset_hours)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
