from dataclasses import asdict

from panchang_calculator import build_panchang_snapshot

YOGA_SPAN_DEGREES = 360.0 / 27.0


def _degree_range_for_yoga(yoga_index_1_27: int) -> tuple[float, float]:
    start = (yoga_index_1_27 - 1) * YOGA_SPAN_DEGREES
    end = yoga_index_1_27 * YOGA_SPAN_DEGREES
    return round(start, 4), round(end, 4)


YOGA_RULES: dict[int, dict] = {
    1: {
        "name": "Vishkambha",
        "swami": "Yama",
        "nature": "inauspicious",
        "blocked_start_gati": 3,
        "always_reject": False,
        "guidance": ["avoid shubh starts", "if unavoidable, do Ganesh puja first"],
    },
    2: {"name": "Priti", "swami": "Vishnu", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["relationships", "love", "home comfort purchases"]},
    3: {"name": "Ayushman", "swami": "Moon", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["health treatment", "longevity-oriented practices"]},
    4: {"name": "Saubhagya", "swami": "Brahma", "nature": "highly_auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["marriage", "griha pravesh", "major shubh work"]},
    5: {"name": "Shobhana", "swami": "Jupiter", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["art", "decorative work", "ornament purchase"]},
    6: {
        "name": "Atiganda",
        "swami": "Moon",
        "nature": "inauspicious",
        "blocked_start_gati": 6,
        "always_reject": False,
        "guidance": ["avoid risky starts", "avoid travel", "loss-prone period"],
    },
    7: {"name": "Sukarma", "swami": "Indra", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["charity", "good deeds", "religious work"]},
    8: {"name": "Dhriti", "swami": "Jala", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["legal matters", "documentation", "contracts"]},
    9: {
        "name": "Shoola",
        "swami": "Sarpa",
        "nature": "inauspicious",
        "blocked_start_gati": 5,
        "always_reject": False,
        "guidance": ["pain and conflict prone", "avoid travel", "avoid shubh starts"],
    },
    10: {
        "name": "Ganda",
        "swami": "Agni",
        "nature": "inauspicious",
        "blocked_start_gati": 6,
        "always_reject": False,
        "guidance": ["avoid contract signing", "avoid legal starts"],
    },
    11: {"name": "Vriddhi", "swami": "Surya", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["growth", "business expansion", "property"]},
    12: {"name": "Dhruva", "swami": "Bhumi", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["stable and long-term work", "foundation work", "planting"]},
    13: {
        "name": "Vyaghata",
        "swami": "Vayu",
        "nature": "inauspicious",
        "blocked_start_gati": 9,
        "always_reject": False,
        "guidance": ["injury/accident risk", "avoid important starts"],
    },
    14: {"name": "Harshana", "swami": "Bhaga", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["celebrations", "joy and gatherings"]},
    15: {
        "name": "Vajra",
        "swami": "Varuna",
        "nature": "mixed",
        "blocked_start_gati": 3,
        "always_reject": False,
        "guidance": ["tough decisions", "hard tasks", "avoid light shubh starts"],
    },
    16: {"name": "Siddhi", "swami": "Ganesha", "nature": "highly_auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["success", "education", "mantra"]},
    17: {
        "name": "Vyatipata",
        "swami": "Rudra",
        "nature": "highly_inauspicious",
        "blocked_start_gati": None,
        "always_reject": True,
        "guidance": ["calamity/destructive pattern", "completely avoid"],
    },
    18: {"name": "Variyana", "swami": "Kubera", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["excellence-focused work"]},
    19: {
        "name": "Parigha",
        "swami": "Mitra",
        "nature": "inauspicious",
        "blocked_start_gati": 30,
        "always_reject": False,
        "guidance": ["obstacles/challenges", "starting segment strongly avoid"],
    },
    20: {"name": "Shiva", "swami": "Mitra", "nature": "highly_auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["highly favorable for shubh work"]},
    21: {"name": "Siddha", "swami": "Kartikeya", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["success", "accomplishment"]},
    22: {"name": "Sadhya", "swami": "Savitri", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["practice", "consistent effort", "goal achievement"]},
    23: {"name": "Shubha", "swami": "Lakshmi", "nature": "highly_auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["material gain", "general success"]},
    24: {"name": "Shukla", "swami": "Parvati", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["purification", "vrata", "letting go of bad habits"]},
    25: {"name": "Brahma", "swami": "Ashwini Kumar", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["new beginnings", "creation", "divine knowledge"]},
    26: {"name": "Indra", "swami": "Pitra", "nature": "auspicious", "blocked_start_gati": None, "always_reject": False, "guidance": ["power", "authority", "job joining", "administration"]},
    27: {
        "name": "Vaidhriti",
        "swami": "Diti",
        "nature": "highly_inauspicious",
        "blocked_start_gati": None,
        "always_reject": True,
        "guidance": ["non-steady/separation pattern", "completely avoid"],
    },
}


def _normalize_activity(activity: str | None) -> str:
    if not activity:
        return "general"
    return activity.strip().lower()


def _yoga_gati_elapsed(snapshot: dict) -> float:
    yoga_angle = (float(snapshot["sun_longitude"]) + float(snapshot["moon_longitude"])) % 360.0
    in_yoga_degrees = yoga_angle % YOGA_SPAN_DEGREES
    return (in_yoga_degrees / YOGA_SPAN_DEGREES) * 60.0


def evaluate_yoga(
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

    yoga_idx = int(snapshot["yoga_1_27"])
    yoga_name = str(snapshot["yoga_name"])
    rule = YOGA_RULES[yoga_idx]
    gati_elapsed = _yoga_gati_elapsed(snapshot)
    start_deg, end_deg = _degree_range_for_yoga(yoga_idx)

    reasons: list[dict] = []
    warnings: list[dict] = []
    supporting_signals: list[dict] = []

    if rule["always_reject"]:
        reasons.append(
            {
                "rule_id": "YOGA_ALWAYS_REJECT",
                "severity": "hard_reject",
                "message": f"{yoga_name} is marked as completely avoidable in the provided yoga rules.",
                "context": {
                    "yoga_1_27": yoga_idx,
                    "yoga_name": yoga_name,
                    "swami": rule["swami"],
                },
            }
        )

    blocked_start_gati = rule["blocked_start_gati"]
    if blocked_start_gati is not None and gati_elapsed < blocked_start_gati:
        reasons.append(
            {
                "rule_id": "YOGA_EARLY_GATI_BLOCK",
                "severity": "hard_reject",
                "message": "Current time falls in the blocked starting gati window for this yoga.",
                "context": {
                    "yoga_1_27": yoga_idx,
                    "yoga_name": yoga_name,
                    "blocked_start_gati": blocked_start_gati,
                    "gati_elapsed_approx": round(gati_elapsed, 2),
                },
            }
        )

    if rule["nature"] in {"inauspicious", "highly_inauspicious"} and not reasons:
        warnings.append(
            {
                "rule_id": "YOGA_INAUSPICIOUS_NATURE",
                "severity": "warning",
                "message": f"{yoga_name} has inauspicious tendencies; prefer caution unless work is unavoidable.",
                "context": {"yoga_1_27": yoga_idx, "yoga_name": yoga_name, "swami": rule["swami"]},
            }
        )

    if rule["nature"] in {"auspicious", "highly_auspicious"}:
        supporting_signals.append(
            {
                "rule_id": "YOGA_AUSPICIOUS_SIGNAL",
                "message": f"{yoga_name} is listed as favorable in the provided yoga guidance.",
                "context": {"yoga_1_27": yoga_idx, "yoga_name": yoga_name, "swami": rule["swami"]},
            }
        )

    if any(k in normalized_activity for k in {"travel", "journey", "trip"}) and yoga_idx in {1, 6, 9, 13, 17, 27}:
        reasons.append(
            {
                "rule_id": "YOGA_ACTIVITY_TRAVEL_AVOID",
                "severity": "hard_reject",
                "message": "Travel activity conflicts with current yoga guidance.",
                "context": {"activity": normalized_activity, "yoga_name": yoga_name},
            }
        )

    if any(k in normalized_activity for k in {"contract", "legal", "agreement"}) and yoga_idx == 10:
        reasons.append(
            {
                "rule_id": "YOGA_ACTIVITY_LEGAL_AVOID",
                "severity": "hard_reject",
                "message": "Ganda yoga guidance advises against legal/contract starts.",
                "context": {"activity": normalized_activity, "yoga_name": yoga_name},
            }
        )

    verdict = "allow"
    if reasons:
        verdict = "reject"
    elif warnings:
        verdict = "caution"

    score = 78 - (len(reasons) * 30) - (len(warnings) * 10) + (len(supporting_signals) * 8)
    if rule["nature"] == "highly_auspicious":
        score += 8
    if rule["nature"] == "mixed":
        score -= 4
    score = max(0, min(100, score))

    return {
        "version": "1.0.0",
        "tool_name": "muhurat_yoga_evaluate",
        "activity": normalized_activity,
        "verdict": verdict,
        "score": score,
        "reasons": reasons,
        "warnings": warnings,
        "supporting_signals": supporting_signals,
        "yoga": {
            "index_1_27": yoga_idx,
            "name": yoga_name,
            "swami": rule["swami"],
            "nature": rule["nature"],
            "guidance": rule["guidance"],
            "blocked_start_gati": blocked_start_gati,
            "gati_elapsed_approx": round(gati_elapsed, 2),
            "degree_range": {"start": start_deg, "end": end_deg},
        },
        "panchang": snapshot,
        "notes": [
            "Yoga spans are computed as equal 13d20m segments over 360 degrees.",
            "Some source degree boundaries in notes were inconsistent; engine uses canonical segmentation.",
        ],
    }
