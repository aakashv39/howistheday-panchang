from dataclasses import asdict

from panchang_calculator import build_panchang_snapshot

# ---- Badra (Vishti karana), Session 8 ----------------------------------------
# Badra lok from the Moon's sign (moon_rashi_1_12): only Mrityu lok (where we live)
# is dangerous; Swarga and Patala lok Badra are less harmful.
BADRA_LOK_BY_MOON_RASHI = {
    1: "Swarga", 2: "Swarga", 3: "Swarga", 8: "Swarga",
    6: "Patala", 7: "Patala", 9: "Patala", 10: "Patala",
    4: "Mrityu", 5: "Mrityu", 11: "Mrityu", 12: "Mrityu",
}
# Vishti falls on these tithis (tithi_1_30). Values: quarter (1-4) of the Vishti
# karana holding Badra Mukh (first 5 gati of that quarter) and Badra Puchh (last 3
# gati of that quarter). Matches the notes' summary table: SP4/KP14 mukh 0-2h and
# puchh in the last 1h12m; SP8/KP10 mukh 3rd-5th h, puchh 1h48m-3h; SP11/KP7 mukh
# 6th-8th h, puchh 4h48m-6h; SP15/KP3 mukh 9th-11th h, puchh 7h48m-9h.
BADRA_MUKH_QUARTER = {4: 1, 8: 2, 11: 3, 15: 4, 18: 4, 22: 3, 25: 2, 29: 1}
BADRA_PUCHH_QUARTER = {4: 4, 8: 1, 11: 2, 15: 3, 18: 3, 22: 2, 25: 1, 29: 4}
# Direction Badra faces on each of its tithis; avoid work in that direction.
BADRA_DIRECTION = {
    4: "West", 8: "South-East (Agneya)", 11: "North", 29: "East", 15: "South-West (Nairitya)",
    18: "North-East (Ishaan)", 22: "South", 25: "North-West (Vayavya)",
}
KARANA_GATI = 30.0  # one karana = 30 gati (Session 8)
BADRA_MUKH_GATI = 5.0
BADRA_PUCHH_GATI = 3.0


def badra_position(tithi_1_30: int, gati_in_karana: float, moon_rashi_1_12: int) -> dict:
    """Where an instant inside a Vishti karana falls: lok, mukh, puchh, direction."""
    quarter_len = KARANA_GATI / 4.0
    mukh_q = BADRA_MUKH_QUARTER.get(tithi_1_30)
    puchh_q = BADRA_PUCHH_QUARTER.get(tithi_1_30)
    in_mukh = mukh_q is not None and (mukh_q - 1) * quarter_len <= gati_in_karana < (mukh_q - 1) * quarter_len + BADRA_MUKH_GATI
    in_puchh = puchh_q is not None and puchh_q * quarter_len - BADRA_PUCHH_GATI <= gati_in_karana < puchh_q * quarter_len
    return {
        "lok": BADRA_LOK_BY_MOON_RASHI.get(int(moon_rashi_1_12)),
        "in_mukh": in_mukh,
        "in_puchh": in_puchh,
        "mukh_quarter": mukh_q,
        "puchh_quarter": puchh_q,
        "direction": BADRA_DIRECTION.get(tithi_1_30),
        "gati_in_karana": round(gati_in_karana, 2),
    }


def badra_rules(position: dict) -> tuple[list[dict], list[dict]]:
    """(reasons, warnings) for an instant inside Vishti, per Session 8."""
    reasons: list[dict] = []
    warnings: list[dict] = []
    if position["in_mukh"]:
        reasons.append({
            "rule_id": "BADRA_MUKH",
            "severity": "hard_reject",
            "message": "Badra Mukh (first 5 gati of its quarter) must be avoided.",
            "context": position,
        })
    if position["lok"] == "Mrityu":
        reasons.append({
            "rule_id": "BADRA_MRITYU_LOK",
            "severity": "hard_reject",
            "message": "Badra (Vishti karana) is in Mrityu lok (Moon in Cancer, Leo, Aquarius or Pisces); avoid shubh work.",
            "context": position,
        })
    elif not position["in_mukh"]:
        warnings.append({
            "rule_id": "BADRA_OTHER_LOK",
            "severity": "warning",
            "message": f"Badra is in {position['lok']} lok, which is less harmful; prefer a time outside Badra if possible.",
            "context": position,
        })
    if position["in_puchh"] and not reasons:
        warnings.append({
            "rule_id": "BADRA_PUCHH",
            "severity": "warning",
            "message": "Badra Puchh (last 3 gati of its quarter): take care.",
            "context": position,
        })
    if position["direction"]:
        warnings.append({
            "rule_id": "BADRA_DIRECTION",
            "severity": "info",
            "message": f"During Badra avoid work facing or travelling {position['direction']}.",
            "context": {"direction": position["direction"]},
        })
    return reasons, warnings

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
        "guidance": ["avoid for any good ceremony", "puja, naam jap, Shiva/Parvati puja are fine"],
        "narrow_use": None,
        "badra": True,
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

    badra = None
    info_notes: list[dict] = []
    if rule.get("badra"):
        # Vishti karana = Badra (Session 8). Spelled "Badra" here to keep it apart
        # from the Bhadra tithi group (tithis 2, 7, 12).
        delta = (float(snapshot["moon_longitude"]) - float(snapshot["sun_longitude"])) % 360.0
        gati_in_karana = ((delta % 6.0) / 6.0) * KARANA_GATI
        badra = badra_position(int(snapshot["tithi_1_30"]), gati_in_karana, int(snapshot["moon_rashi_1_12"]))
        badra_reasons, badra_warnings = badra_rules(badra)
        reasons.extend(badra_reasons)
        for w in badra_warnings:
            (info_notes if w["severity"] == "info" else warnings).append(w)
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

    if not reasons and rule["nature"] == "mixed" and not rule.get("badra"):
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
        "badra": badra,
        "info": info_notes,
        "panchang": snapshot,
        "notes": [
            "Vishti (Badra) follows Session 8: rejected in Mrityu lok and in Badra Mukh; caution in Swarga/Patala lok and Puchh.",
            "The Krishna-Chaturdashi-through-Shukla-Pratipada avoid span is structurally covered by the fixed-karana narrow-use rule, since those four karanas only occur within that span.",
        ],
    }
