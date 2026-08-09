from dataclasses import asdict

from panchang_calculator import build_panchang_snapshot

# Index mapping matches panchang_calculator._compute_karana's karana_to_index table.
KARANA_RULES: dict[int, dict] = {
    1: {
        "name": "Bava",
        "lord": "Sun",
        "swami": "Indra",
        "symbol": "Lion",
        "category": "movable",
        "nature": "auspicious",
        "guidance": ["power-acquiring activity", "health/body-nourishing work", "work requiring strength"],
        "narrow_use": None,
    },
    2: {
        "name": "Balava",
        "lord": "Moon",
        "swami": "Brahma",
        "symbol": "Leopard",
        "category": "movable",
        "nature": "auspicious",
        "guidance": ["mind-oriented good work", "religious work", "tapas/charity", "work for the elderly"],
        "narrow_use": None,
    },
    3: {
        "name": "Kaulava",
        "lord": "Mars",
        "swami": "Mitra",
        "symbol": "Pig",
        "category": "movable",
        "nature": "mixed",
        "guidance": ["friendship", "parties", "not recommended for highly auspicious work"],
        "narrow_use": None,
    },
    4: {
        "name": "Taitila",
        "lord": "Mercury",
        "swami": "Vishwakarma",
        "symbol": "Donkey",
        "category": "movable",
        "nature": "mixed",
        "guidance": ["labor-intensive/hard-work tasks"],
        "narrow_use": None,
    },
    5: {
        "name": "Gara",
        "lord": "Jupiter",
        "swami": "Budevi",
        "symbol": "Elephant",
        "category": "movable",
        "nature": "auspicious",
        "guidance": ["agriculture-related work", "planting trees", "work needing long-term stability"],
        "narrow_use": None,
    },
    6: {
        "name": "Vanija",
        "lord": "Venus",
        "swami": "Lakshmi",
        "symbol": "Merchant",
        "category": "movable",
        "nature": "auspicious",
        "guidance": ["commerce", "trade", "business dealings", "business expansion"],
        "narrow_use": None,
    },
    7: {
        "name": "Vishti",
        "lord": "Saturn",
        "swami": "Yama",
        "symbol": "Daitya",
        "category": "movable",
        "nature": "highly_inauspicious",
        "guidance": ["avoid for any good ceremony"],
        "narrow_use": None,
        "always_reject": True,
    },
    8: {
        "name": "Shakuni",
        "lord": "Rahu",
        "swami": "Kali",
        "symbol": "Bird",
        "category": "fixed",
        "nature": "inauspicious",
        "guidance": ["not for good work", "medicine-taking", "tantric/mantra sadhana"],
        "narrow_use": {"medicine", "tantra", "tantric", "mantra", "sadhana", "sadhna"},
    },
    9: {
        "name": "Chatushpada",
        "lord": "Ketu",
        "swami": "Rudra",
        "symbol": "Four-legged animal",
        "category": "fixed",
        "nature": "inauspicious",
        "guidance": ["usable only for animal/quadruped-related work"],
        "narrow_use": {"animal", "cattle", "livestock", "pet", "quadruped", "veterinary"},
    },
    10: {
        "name": "Naga",
        "lord": "Rahu",
        "swami": "Vasuki",
        "symbol": "Serpent",
        "category": "fixed",
        "nature": "inauspicious",
        "guidance": ["reducing poison/epidemic effects", "medicine or poison-related work"],
        "narrow_use": {"medicine", "poison", "epidemic", "health", "antidote"},
    },
    11: {
        "name": "Kimstughna",
        "lord": "Ketu",
        "swami": "Marud",
        "symbol": "Worms",
        "category": "fixed",
        "nature": "inauspicious",
        "guidance": ["only for puja, dan (charity), or ancestor (pitru) worship"],
        "narrow_use": {"puja", "dan", "daan", "charity", "donation", "pitru", "pitra", "ancestor"},
    },
}

_MAJOR_AUSPICIOUS_KEYWORDS = {
    "marriage", "vivah", "wedding", "griha pravesh", "housewarming",
    "namkaran", "naming ceremony", "upanayana", "thread ceremony",
}
_COMMERCE_KEYWORDS = {"business", "trade", "commerce", "shop", "purchase", "sale", "expansion", "vehicle", "property"}
_AGRICULTURE_KEYWORDS = {"agriculture", "farming", "plant", "sow", "construction", "foundation"}


def _normalize_activity(activity: str | None) -> str:
    if not activity:
        return "general"
    return activity.strip().lower()


def evaluate_karana(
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

    karana_idx = int(snapshot["karana_1_11"])
    karana_name = str(snapshot["karana_name"])
    rule = KARANA_RULES[karana_idx]

    reasons: list[dict] = []
    warnings: list[dict] = []
    supporting_signals: list[dict] = []

    if rule.get("always_reject"):
        # Vishti (nicknamed "Bhadra" in some sources) is unconditionally avoided for
        # auspicious work. Kept as "Vishti" everywhere: the tithi engine's
        # Nanda/Bhadra/Jaya/Rikta/Purna grouping already uses "Bhadra" for an unrelated
        # tithi classification (tithis 2, 7, 12) and the two must not be conflated.
        reasons.append(
            {
                "rule_id": "KARANA_VISHTI_REJECT",
                "severity": "hard_reject",
                "message": "Vishti karana is completely avoided for auspicious ceremonies.",
                "context": {"karana_1_11": karana_idx, "karana_name": karana_name},
            }
        )
    elif rule["category"] == "fixed":
        narrow_use = rule["narrow_use"] or set()
        matched = any(k in normalized_activity for k in narrow_use)
        if matched:
            supporting_signals.append(
                {
                    "rule_id": "KARANA_FIXED_NARROW_USE_MATCH",
                    "message": f"{karana_name} is suitable for its narrow permitted use, which matches the requested activity.",
                    "context": {"karana_1_11": karana_idx, "karana_name": karana_name, "activity": normalized_activity},
                }
            )
        else:
            reasons.append(
                {
                    "rule_id": "KARANA_FIXED_REJECT",
                    "severity": "hard_reject",
                    "message": f"{karana_name} is a fixed karana and is inauspicious outside its narrow permitted use ({', '.join(sorted(rule['narrow_use'] or []))}).",
                    "context": {"karana_1_11": karana_idx, "karana_name": karana_name, "activity": normalized_activity},
                }
            )

    if not reasons and rule["nature"] == "mixed":
        if any(k in normalized_activity for k in _MAJOR_AUSPICIOUS_KEYWORDS):
            warnings.append(
                {
                    "rule_id": "KARANA_MIXED_NATURE_MAJOR_ACTIVITY",
                    "severity": "warning",
                    "message": f"{karana_name} has mixed auspicious/inauspicious nature; not preferred for highly auspicious activities.",
                    "context": {"karana_1_11": karana_idx, "karana_name": karana_name, "activity": normalized_activity},
                }
            )
        else:
            warnings.append(
                {
                    "rule_id": "KARANA_MIXED_NATURE",
                    "severity": "warning",
                    "message": f"{karana_name} has mixed auspicious/inauspicious nature; proceed with caution.",
                    "context": {"karana_1_11": karana_idx, "karana_name": karana_name},
                }
            )

    if not reasons and rule["nature"] == "auspicious":
        supporting_signals.append(
            {
                "rule_id": "KARANA_AUSPICIOUS_SIGNAL",
                "message": f"{karana_name} is listed as favorable in the provided karana guidance.",
                "context": {"karana_1_11": karana_idx, "karana_name": karana_name},
            }
        )
        if karana_idx == 6 and any(k in normalized_activity for k in _COMMERCE_KEYWORDS):
            supporting_signals.append(
                {
                    "rule_id": "KARANA_VANIJA_COMMERCE_MATCH",
                    "message": "Vanija karana specifically favors commerce/trade activities.",
                    "context": {"activity": normalized_activity},
                }
            )
        if karana_idx == 5 and any(k in normalized_activity for k in _AGRICULTURE_KEYWORDS):
            supporting_signals.append(
                {
                    "rule_id": "KARANA_GARA_AGRICULTURE_MATCH",
                    "message": "Gara karana specifically favors agriculture/long-term-stability activities.",
                    "context": {"activity": normalized_activity},
                }
            )

    verdict = "allow"
    if reasons:
        verdict = "reject"
    elif warnings:
        verdict = "caution"

    score = 75 - (len(reasons) * 35) - (len(warnings) * 10) + (len(supporting_signals) * 6)
    if rule["nature"] == "auspicious":
        score += 5
    elif rule["nature"] in {"inauspicious", "highly_inauspicious"} and not reasons:
        score -= 5
    score = max(0, min(100, score))

    return {
        "version": "1.0.0",
        "tool_name": "muhurat_karana_evaluate",
        "activity": normalized_activity,
        "verdict": verdict,
        "score": score,
        "reasons": reasons,
        "warnings": warnings,
        "supporting_signals": supporting_signals,
        "karana": {
            "index_1_11": karana_idx,
            "name": karana_name,
            "category": rule["category"],
            "lord": rule["lord"],
            "swami": rule["swami"],
            "symbol": rule["symbol"],
            "nature": rule["nature"],
            "guidance": rule["guidance"],
        },
        "panchang": snapshot,
        "notes": [
            "No gati-based partial-avoid window is defined for karana in the source guidance, unlike tithi/yoga.",
            "The Krishna-Chaturdashi-through-Shukla-Pratipada avoid span is structurally covered by the fixed-karana narrow-use rule, since those four karanas only occur within that span.",
        ],
    }
