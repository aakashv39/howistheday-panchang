from dataclasses import asdict

from panchang_calculator import build_panchang_snapshot

# Activity category keywords inferred from provided weekday guidance.
CATEGORY_KEYWORDS: dict[str, set[str]] = {
    "spiritual": {"puja", "daan", "donation", "remedy", "fasting", "blessing", "sansk"},
    "medicine": {"medicine", "medical", "health", "treatment"},
    "creativity": {"creative", "art", "beauty", "food", "milk", "water", "female", "women"},
    "strategy": {"strategy", "machine", "electric", "agni", "land", "policy", "strict", "surgery", "operation"},
    "communication": {"debate", "communication", "study", "education", "writing", "lecture", "story", "picnic", "entertainment"},
    "wealth": {"investment", "banking", "gold", "property", "growth"},
    "luxury": {"shopping", "mall", "music", "agreement", "luxury", "decor", "bedroom", "drawing"},
    "stability": {"stability", "discipline", "structure"},
}

# Sunday=1 .. Saturday=7
CATEGORY_PREFERRED_VARA: dict[str, set[int]] = {
    "spiritual": {1, 5, 7},
    "medicine": {1, 3},
    "creativity": {2, 6},
    "strategy": {3},
    "communication": {4},
    "wealth": {1, 5},
    "luxury": {6},
    "stability": {7},
}

BAD_TITHI_BASE = {4, 8, 9, 14}


def _normalize_activity(activity: str | None) -> str:
    if not activity:
        return "general"
    return activity.strip().lower()


def _extract_categories(activity_text: str) -> set[str]:
    categories: set[str] = set()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in activity_text:
                categories.add(category)
                break
    return categories


def evaluate_vara(
    datetime_local: str | None,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
    activity: str | None,
    mode: str,
) -> dict:
    normalized_activity = _normalize_activity(activity)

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

    vara_num = int(snapshot["vara_1_7"])
    vara_name = str(snapshot["vara_name"])
    base_tithi = int(snapshot["tithi_in_paksha_1_15"])
    tithi_1_30 = int(snapshot["tithi_1_30"])

    reasons: list[dict] = []
    warnings: list[dict] = []
    supporting_signals: list[dict] = []

    # Rule: Saturday avoid iron/oil purchase.
    if vara_num == 7 and ("iron" in normalized_activity or "oil" in normalized_activity or "tel" in normalized_activity):
        reasons.append(
            {
                "rule_id": "VARA_SATURDAY_AVOID_IRON_OIL",
                "severity": "hard_reject",
                "message": "Shanivar guidance avoids iron/oil purchase activities.",
                "context": {"vara_1_7": vara_num, "vara_name": vara_name},
            }
        )

    # Rule: Sunday strength depends on having a supportive tithi.
    if vara_num == 1:
        if base_tithi in BAD_TITHI_BASE or tithi_1_30 == 30:
            warnings.append(
                {
                    "rule_id": "VARA_SUNDAY_NEEDS_GOOD_TITHI",
                    "severity": "warning",
                    "message": "Ravivar activities are preferred when tithi is supportive; current tithi is in avoid group.",
                    "context": {"base_tithi": base_tithi, "tithi_1_30": tithi_1_30},
                }
            )
        else:
            supporting_signals.append(
                {
                    "rule_id": "VARA_SUNDAY_SUPPORTIVE",
                    "message": "Ravivar with non-avoid tithi is supportive for rajsik/spiritual/wealth starts.",
                    "context": {"base_tithi": base_tithi, "vara_name": vara_name},
                }
            )

    categories = _extract_categories(normalized_activity)
    matched_category = False
    mismatched_categories: list[str] = []

    for category in categories:
        preferred = CATEGORY_PREFERRED_VARA.get(category, set())
        if vara_num in preferred:
            matched_category = True
            supporting_signals.append(
                {
                    "rule_id": "VARA_ACTIVITY_MATCH",
                    "message": f"Current vara aligns with {category} activity guidance.",
                    "context": {"category": category, "preferred_vara": sorted(preferred), "vara_1_7": vara_num},
                }
            )
        else:
            mismatched_categories.append(category)

    if mismatched_categories:
        warnings.append(
            {
                "rule_id": "VARA_ACTIVITY_MISMATCH",
                "severity": "warning",
                "message": "Current vara does not match preferred weekday guidance for detected activity categories.",
                "context": {"categories": sorted(mismatched_categories), "vara_1_7": vara_num, "vara_name": vara_name},
            }
        )

    # Generic baseline support when activity has no specialized mapping.
    if not categories and normalized_activity in {"general", "", "work"}:
        supporting_signals.append(
            {
                "rule_id": "VARA_GENERAL_BASELINE",
                "message": "No specific weekday constraint detected for general activity.",
                "context": {"vara_1_7": vara_num, "vara_name": vara_name},
            }
        )

    verdict = "allow"
    if reasons:
        verdict = "reject"
    elif warnings:
        verdict = "caution"

    score = 70 + (len(supporting_signals) * 10) - (len(warnings) * 12) - (len(reasons) * 35)
    if matched_category:
        score += 5
    score = max(0, min(100, score))

    return {
        "version": "1.0.0",
        "tool_name": "muhurat_vara_evaluate",
        "activity": normalized_activity,
        "verdict": verdict,
        "score": score,
        "reasons": reasons,
        "warnings": warnings,
        "supporting_signals": supporting_signals,
        "panchang": snapshot,
        "notes": [
            "weekday guidance derived from provided classification",
            "activity matching currently keyword-based and intentionally conservative",
        ],
    }
