from dataclasses import asdict

from karana_engine import evaluate_karana
from nakshatra_engine import evaluate_nakshatra
from panchang_calculator import build_panchang_snapshot
from tithi_engine import evaluate_tithi
from vara_engine import evaluate_vara
from yoga_engine import evaluate_yoga


def evaluate_activity(
    datetime_local: str | None,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
    activity: str | None,
    mode: str,
    strict_mode: bool,
    birth_nakshatra: str | None = None,
) -> dict:
    normalized_activity = (activity or "general").strip().lower() or "general"

    snapshot = asdict(
        build_panchang_snapshot(
            datetime_local,
            place,
            latitude,
            longitude,
            timezone_offset_hours,
            mode,
        )
    )

    tithi_result = evaluate_tithi(
        datetime_local,
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        normalized_activity,
        mode,
    )

    vara_result = evaluate_vara(
        datetime_local,
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        normalized_activity,
        mode,
    )

    nakshatra_result = evaluate_nakshatra(
        datetime_local,
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        normalized_activity,
        mode,
        birth_nakshatra,
    )

    yoga_result = evaluate_yoga(
        datetime_local,
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        normalized_activity,
        mode,
    )

    karana_result = evaluate_karana(
        datetime_local,
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        normalized_activity,
        mode,
    )

    factor_results = {
        "tithi": {
            "status": "implemented",
            "result": tithi_result,
        },
        "nakshatra": {
            "status": "implemented",
            "result": nakshatra_result,
        },
        "vara": {
            "status": "implemented",
            "result": vara_result,
        },
        "yoga": {
            "status": "implemented",
            "result": yoga_result,
        },
        "karana": {
            "status": "implemented",
            "result": karana_result,
        },
    }

    all_reasons = (
        tithi_result.get("reasons", [])
        + nakshatra_result.get("reasons", [])
        + vara_result.get("reasons", [])
        + yoga_result.get("reasons", [])
        + karana_result.get("reasons", [])
    )
    all_warnings = (
        tithi_result.get("warnings", [])
        + nakshatra_result.get("warnings", [])
        + vara_result.get("warnings", [])
        + yoga_result.get("warnings", [])
        + karana_result.get("warnings", [])
    )
    all_supporting = (
        tithi_result.get("supporting_signals", [])
        + nakshatra_result.get("supporting_signals", [])
        + vara_result.get("supporting_signals", [])
        + yoga_result.get("supporting_signals", [])
        + karana_result.get("supporting_signals", [])
    )

    reason_ids = [r["rule_id"] for r in all_reasons]
    verdict = "allow"
    if all_reasons:
        verdict = "reject"
    elif all_warnings:
        verdict = "caution"

    implemented_scores = [
        int(tithi_result.get("score", 0)),
        int(nakshatra_result.get("score", 0)),
        int(vara_result.get("score", 0)),
        int(yoga_result.get("score", 0)),
        int(karana_result.get("score", 0)),
    ]
    score = int(round(sum(implemented_scores) / len(implemented_scores)))

    explanation = {
        "summary": "activity evaluation uses tithi, nakshatra, vara, yoga, and karana engines",
        "hard_reject_count": len(all_reasons),
        "warning_count": len(all_warnings),
        "supporting_signal_count": len(all_supporting),
    }

    return {
        "version": "1.0.0",
        "tool_name": "muhurat_activity_evaluate",
        "activity": normalized_activity,
        "mode": mode,
        "strict_mode": strict_mode,
        "verdict": verdict,
        "score": score,
        "reason_ids": reason_ids,
        "factor_results": factor_results,
        "navtara_bal": nakshatra_result.get("navtara_bal"),
        "panchang": snapshot,
        "explanation": explanation,
        "notes": [
            "contract is stable for progressive factor-engine integration",
            "decision gate uses tithi, nakshatra, vara, yoga, and karana engines",
        ],
    }
