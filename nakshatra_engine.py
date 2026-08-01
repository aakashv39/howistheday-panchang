from dataclasses import asdict

from panchang_calculator import build_panchang_snapshot

TITHI_NINDIT_NAKSHATRA: dict[int, set[str]] = {
    1: {"Uttara Ashadha"},
    2: {"Anuradha"},
    3: {"Uttara Phalguni", "Uttara Ashadha", "Uttara Bhadrapada"},
    5: {"Magha"},
    6: {"Rohini"},
    7: {"Hasta"},
    8: {"Purva Bhadrapada"},
    9: {"Krittika"},
    11: {"Rohini"},
    12: {"Ashlesha"},
    13: {"Swati"},
}

MASS_SHUNYA_NAKSHATRA: dict[str, set[str]] = {
    "Chaitra": {"Ashwini", "Rohini"},
    "Vaishakh": {"Chitra", "Swati"},
    "Jyeshtha": {"Uttara Ashadha", "Pushya"},
    "Ashadha": {"Purva Phalguni", "Dhanishta"},
    "Shravan": {"Uttara Ashadha", "Shravana"},
    "Bhadrapada": {"Shatabhisha", "Revati"},
    "Ashwin": {"Purva Bhadrapada"},
    "Kartik": {"Krittika", "Magha"},
    "Margashirsha": {"Chitra", "Vishakha"},
    "Paush": {"Ashwini", "Ardra", "Hasta"},
    "Magha": {"Mula", "Shravana"},
    "Phalguna": {"Bharani", "Jyeshtha"},
}

GANDANT_FULL_AVOID_NAKSHATRA = {"Ashlesha", "Jyeshtha", "Revati"}
GANDANT_START_GATI_AVOID_NAKSHATRA = {"Ashwini", "Magha", "Mula"}

NAKSHATRA_CLASSIFICATIONS: dict[str, dict] = {
    "dhruva": {
        "name": "Fixed / Sthira / Dhruva",
        "nakshatras": ["Uttara Phalguni", "Uttara Ashadha", "Uttara Bhadrapada", "Rohini"],
        "nature": "Stable, lasting, establishment-oriented work.",
        "recommended_for": [
            "raja abhishek or formal elevation",
            "griha pravesh",
            "entering a city or settling in a place",
            "upanayan sanskar",
            "tree planting or orchard work",
            "starting a job",
            "starting business or trade",
        ],
    },
    "chara": {
        "name": "Chara / Moving",
        "nakshatras": ["Swati", "Shravana", "Punarvasu", "Dhanishta", "Shatabhisha"],
        "nature": "Movement, travel, flow, and activities that benefit from motion.",
        "recommended_for": [
            "travel",
            "vehicle movement or transport",
            "starting running machinery after installation",
            "dynamic work where continuity of motion matters",
        ],
    },
    "ugra": {
        "name": "Ugra / Krura",
        "nakshatras": ["Purva Phalguni", "Purva Bhadrapada", "Purva Ashadha", "Bharani", "Magha"],
        "nature": "Harsh, forceful, action-heavy, confrontational work.",
        "recommended_for": [
            "medicine or strong intervention work",
            "court cases",
            "conflict or competitive action",
            "fire-related work like cooking, bakery, welding",
            "battle-like or aggressive operations",
        ],
    },
    "misra": {
        "name": "Misra / Ordinary / Mixed",
        "nakshatras": ["Vishakha", "Krittika"],
        "nature": "Mixed nature; usable for ordinary work and some strong-action tasks.",
        "recommended_for": [
            "social service",
            "social welfare",
            "general practical work",
            "selected ugra-type tasks when needed",
        ],
    },
    "laghu": {
        "name": "Laghu / Kshipra / Quick",
        "nakshatras": ["Hasta", "Ashwini", "Pushya", "Abhijit"],
        "nature": "Fast-result, light, efficient, gain-oriented work.",
        "recommended_for": [
            "quick-result business work",
            "campaigns",
            "business opening",
            "construction start",
            "sale and purchase of property",
            "education start",
            "skill development",
            "fine arts and creative arts",
            "all movement-related work",
        ],
    },
    "mridu": {
        "name": "Gentle / Saumya / Mridu",
        "nakshatras": ["Mrigashira", "Revati", "Chitra", "Anuradha"],
        "nature": "Soft, pleasant, artistic, relationship-friendly work.",
        "recommended_for": [
            "singing",
            "dancing",
            "music",
            "fine arts",
            "shopping",
            "making friends",
            "outing and entertainment",
            "stable dhruva-type work when softness is preferred",
        ],
    },
    "daruna": {
        "name": "Daruna / Tikshna / Bitter",
        "nakshatras": ["Mula", "Jyeshtha", "Ardra", "Ashlesha"],
        "nature": "Sharp, painful, controlling, damaging, or destructive work.",
        "recommended_for": [
            "control-oriented operations",
            "harmful or punishing actions",
            "causing loss to an opponent",
        ],
    },
    "upward": {
        "name": "Upward Looking",
        "nakshatras": ["Ardra", "Pushya", "Shravana", "Dhanishta", "Shatabhisha", "Uttara Phalguni", "Uttara Bhadrapada", "Uttara Ashadha", "Rohini"],
        "nature": "Upward-moving, building, elevating, or top-oriented work.",
        "recommended_for": [
            "multi-storey building construction",
            "house construction",
            "rocket or upward-moving work",
            "temple construction",
        ],
    },
    "downward": {
        "name": "Downward Looking",
        "nakshatras": ["Mula", "Ashlesha", "Krittika", "Vishakha", "Purva Phalguni", "Purva Bhadrapada", "Purva Ashadha", "Bharani", "Magha"],
        "nature": "Downward-oriented, digging, mining, or ground-penetrating work.",
        "recommended_for": [
            "well digging or pit digging",
            "mining",
            "any work moving toward the ground",
        ],
    },
    "straight": {
        "name": "Straight Facing / Triang Mukha",
        "nakshatras": ["Mrigashira", "Revati", "Chitra", "Anuradha", "Hasta", "Swati", "Punarvasu", "Ashwini", "Jyeshtha"],
        "nature": "Forward-moving, progress-oriented, journey and roadwork friendly.",
        "recommended_for": [
            "travel and journey",
            "road construction",
            "progress-oriented work",
            "moving ahead in tasks",
        ],
    },
}

NAKSHATRA_TO_CLASSIFICATIONS: dict[str, list[str]] = {}
for classification_key, classification in NAKSHATRA_CLASSIFICATIONS.items():
    for nakshatra in classification["nakshatras"]:
        NAKSHATRA_TO_CLASSIFICATIONS.setdefault(nakshatra, []).append(classification_key)


def _normalize_activity(activity: str | None) -> str:
    if not activity:
        return "general"
    return activity.strip().lower()


def _classifications_for_nakshatra(nakshatra_name: str) -> list[dict]:
    classification_keys = NAKSHATRA_TO_CLASSIFICATIONS.get(nakshatra_name, [])
    return [
        {
            "key": classification_key,
            "name": NAKSHATRA_CLASSIFICATIONS[classification_key]["name"],
            "nature": NAKSHATRA_CLASSIFICATIONS[classification_key]["nature"],
            "recommended_for": NAKSHATRA_CLASSIFICATIONS[classification_key]["recommended_for"],
        }
        for classification_key in classification_keys
    ]


def evaluate_nakshatra(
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

    base_tithi = int(snapshot["tithi_in_paksha_1_15"])
    month = str(snapshot["hindu_solar_month"])
    nakshatra_name = str(snapshot["nakshatra_name"])
    classifications = _classifications_for_nakshatra(nakshatra_name)

    reasons: list[dict] = []
    warnings: list[dict] = []
    supporting_signals: list[dict] = []

    blocked_for_tithi = TITHI_NINDIT_NAKSHATRA.get(base_tithi, set())
    if nakshatra_name in blocked_for_tithi:
        reasons.append(
            {
                "rule_id": "NINDIT_TITHI_NAKSHATRA",
                "severity": "hard_reject",
                "message": "This tithi+naksatra combination is listed as nindit and should be avoided.",
                "context": {
                    "base_tithi": base_tithi,
                    "nakshatra_name": nakshatra_name,
                    "blocked_nakshatras": sorted(blocked_for_tithi),
                },
            }
        )

    blocked_for_month = MASS_SHUNYA_NAKSHATRA.get(month, set())
    if nakshatra_name in blocked_for_month:
        reasons.append(
            {
                "rule_id": "MASS_SHUNYA_NAKSHATRA",
                "severity": "hard_reject",
                "message": "This month+nakshatra combination is listed as mass-shunya and should be avoided.",
                "context": {
                    "month": month,
                    "nakshatra_name": nakshatra_name,
                    "blocked_nakshatras": sorted(blocked_for_month),
                },
            }
        )

    if nakshatra_name in GANDANT_FULL_AVOID_NAKSHATRA:
        reasons.append(
            {
                "rule_id": "GANDANT_NAKSHATRA",
                "severity": "hard_reject",
                "message": "This nakshatra is listed as gandant and is avoided for shubh work.",
                "context": {
                    "nakshatra_name": nakshatra_name,
                    "gandant_nakshatras": sorted(GANDANT_FULL_AVOID_NAKSHATRA),
                },
            }
        )

    if nakshatra_name in GANDANT_START_GATI_AVOID_NAKSHATRA:
        warnings.append(
            {
                "rule_id": "GANDANT_START_GATI",
                "severity": "warning",
                "message": "The first 2 gati of this nakshatra are avoided; intra-nakshatra gati timing is not yet computed.",
                "context": {
                    "nakshatra_name": nakshatra_name,
                    "gandant_start_gati_nakshatras": sorted(GANDANT_START_GATI_AVOID_NAKSHATRA),
                },
            }
        )

    if not reasons:
        supporting_signals.append(
            {
                "rule_id": "NAKSHATRA_NO_MATCHING_AVOID_RULE",
                "message": "Current nakshatra does not match the currently encoded avoid lists.",
                "context": {"month": month, "base_tithi": base_tithi, "nakshatra_name": nakshatra_name},
            }
        )

    if classifications:
        supporting_signals.append(
            {
                "rule_id": "NAKSHATRA_CLASSIFICATION",
                "message": "Current nakshatra matches one of the encoded nature classifications.",
                "context": {
                    "nakshatra_name": nakshatra_name,
                    "classifications": [item["name"] for item in classifications],
                },
            }
        )

    verdict = "allow"
    if reasons:
        verdict = "reject"
    elif warnings:
        verdict = "caution"

    score = 90 - (len(reasons) * 35) - (len(warnings) * 10) + (len(supporting_signals) * 3)
    score = max(0, min(100, score))

    return {
        "version": "1.0.0",
        "tool_name": "muhurat_nakshatra_evaluate",
        "activity": normalized_activity,
        "verdict": verdict,
        "score": score,
        "reasons": reasons,
        "warnings": warnings,
        "supporting_signals": supporting_signals,
        "gandant": {
            "full_avoid": sorted(GANDANT_FULL_AVOID_NAKSHATRA),
            "start_gati_avoid": sorted(GANDANT_START_GATI_AVOID_NAKSHATRA),
        },
        "classifications": classifications,
        "panchang": snapshot,
        "notes": [
            "current nakshatra rules encode the user-provided partial avoid tables",
            "gandant rules include full avoid nakshatras and partial first-gati warnings",
            "nakshatra nature classifications are included for downstream use",
            "more nakshatra rules can be appended without changing the engine contract",
        ],
    }