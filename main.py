import datetime
from typing import Literal

import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

from findyourrdaymethod1 import calculate_prediction
from findyourrdaymethod2 import calculate_prediction_method2
from findyourrdaymethod3 import calculate_prediction_method3
from activity_engine import evaluate_activity
from nakshatra_engine import evaluate_nakshatra
from panchang_calculator import build_panchang_snapshot
from tithi_engine import evaluate_tithi
from vara_engine import evaluate_vara
from yoga_engine import evaluate_yoga

app = FastAPI()


class PanchangRequest(BaseModel):
    birth_date: datetime.datetime | None = None
    birth_nakshatra: str | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    today_date: datetime.datetime | None = None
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


class YogaEvaluateRequest(BaseModel):
    datetime_local: datetime.datetime | None = None
    place: str = "Mumbai"
    latitude: float | None = None
    longitude: float | None = None
    timezone_offset_hours: float | None = None
    activity: str = "general"
    mode: Literal["exact_time", "sunrise_tithi"] = "sunrise_tithi"


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/panchang")
def panchang_api(request: PanchangRequest) -> dict:
    prediction = calculate_prediction(
        request.birth_date,
        request.birth_nakshatra or "",
        request.place,
        request.today_date,
        request.use_birth_nak,
        request.latitude,
        request.longitude,
    )
    return {"prediction": prediction}


@app.post("/api/panchang/method2")
def panchang_api_method2(request: PanchangRequest) -> dict:
    prediction = calculate_prediction_method2(
        request.birth_date,
        request.birth_nakshatra or "",
        request.place,
        request.today_date,
        request.use_birth_nak,
        request.latitude,
        request.longitude,
    )
    return {"prediction": prediction}


@app.post("/api/panchang/method3")
def panchang_api_method3(request: PanchangRequest) -> dict:
    prediction = calculate_prediction_method3(
        request.birth_date,
        request.birth_nakshatra or "",
        request.place,
        request.today_date,
        request.use_birth_nak,
        request.latitude,
        request.longitude,
    )
    return {"prediction": prediction}


@app.post("/api/muhurat/panchang-snapshot")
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


@app.post("/api/muhurat/tithi-evaluate")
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


@app.post("/api/muhurat/nakshatra-evaluate")
def nakshatra_evaluate_api(request: NakshatraEvaluateRequest) -> dict:
    return evaluate_nakshatra(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
        request.mode,
    )


@app.post("/api/muhurat/yoga-evaluate")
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


@app.post("/api/muhurat/vara-evaluate")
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


@app.post("/api/muhurat/activity-evaluate")
def activity_evaluate_api(request: ActivityEvaluateRequest) -> dict:
    return evaluate_activity(
        request.datetime_local.isoformat() if request.datetime_local else None,
        request.place,
        request.latitude,
        request.longitude,
        request.timezone_offset_hours,
        request.activity,
        request.mode,
        request.strict_mode,
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
