from dataclasses import asdict

from karana_engine import evaluate_karana
from nakshatra_engine import evaluate_nakshatra
from panchang_calculator import build_panchang_snapshot
from tithi_engine import evaluate_tithi
from vara_engine import evaluate_vara
from yoga_engine import evaluate_yoga

# Session 8: "proper muhurat ke har ang ka phal" - relative strength of each factor.
# Rejections still decide first (rule of rejection); these weights rank what is left.
# Lagna (100) is applied in the time-window search, where the lagna actually changes.
# Points follow the checking order tithi, vara, nakshatra, yoga, karana (P2).
FACTOR_WEIGHTS = {
    "tithi": 1,
    "vara": 4,
    "nakshatra": 8,
    "yoga": 16,
    "karana": 32,
    "tara_bala": 160,
    "chandra_bala": 100,
}


def weighted_score(factor_scores: dict[str, float | None]) -> int:
    total_weight = 0
    total = 0.0
    for key, weight in FACTOR_WEIGHTS.items():
        value = factor_scores.get(key)
        if value is None:
            continue
        total_weight += weight
        total += weight * float(value)
    if total_weight == 0:
        return 0
    return int(round(total / total_weight))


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
    birth_moon_rashi: int | None = None,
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

    args = (datetime_local, place, latitude, longitude, timezone_offset_hours, normalized_activity, mode)
    tithi_result = evaluate_tithi(*args)
    vara_result = evaluate_vara(*args)
    nakshatra_result = evaluate_nakshatra(*args, birth_nakshatra, birth_moon_rashi)
    yoga_result = evaluate_yoga(*args)
    karana_result = evaluate_karana(*args)

    results = {
        "tithi": tithi_result,
        "nakshatra": nakshatra_result,
        "vara": vara_result,
        "yoga": yoga_result,
        "karana": karana_result,
    }
    factor_results = {name: {"status": "implemented", "result": result} for name, result in results.items()}

    all_reasons = [r for result in results.values() for r in result.get("reasons", [])]
    all_warnings = [w for result in results.values() for w in result.get("warnings", [])]
    all_supporting = [s for result in results.values() for s in result.get("supporting_signals", [])]

    reason_ids = [r["rule_id"] for r in all_reasons]
    verdict = "allow"
    if all_reasons:
        verdict = "reject"
    elif all_warnings:
        verdict = "caution"

    tara = nakshatra_result.get("tara_bala")
    chandra = nakshatra_result.get("chandra_bala")
    factor_scores = {name: int(result.get("score", 0)) for name, result in results.items()}
    factor_scores["tara_bala"] = (100 if tara["favourable"] else 0) if tara else None
    factor_scores["chandra_bala"] = chandra["score"] if chandra else None
    score = weighted_score(factor_scores)

    explanation = {
        "summary": "rejection-first; remaining days ranked by weighted score",
        "weights": FACTOR_WEIGHTS,
        "factor_scores": factor_scores,
        "hard_reject_count": len(all_reasons),
        "warning_count": len(all_warnings),
        "supporting_signal_count": len(all_supporting),
    }

    return {
        "version": "1.1.0",
        "tool_name": "muhurat_activity_evaluate",
        "activity": normalized_activity,
        "mode": mode,
        "strict_mode": strict_mode,
        "verdict": verdict,
        "score": score,
        "reason_ids": reason_ids,
        "factor_results": factor_results,
        "tara_bala": tara,
        "chandra_bala": chandra,
        "panchang": snapshot,
        "explanation": explanation,
        "notes": [
            "decision gate uses tithi, nakshatra, vara, yoga, and karana engines plus Tara/Chandra Bala when birth details are given",
            "score weights: tithi 1, vara 4, nakshatra 8, yoga 16, karana 32, tara 160, chandra 100",
        ],
    }
