from dataclasses import asdict

import findyourrdaymethod1 as f1
import findyourrdaymethod3 as f3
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

# Session 5 gandanta: the LAST 2 gati of Ashlesha/Jyeshtha/Revati and the FIRST
# 2 gati of Ashwini/Magha/Mula (the water-fire sign junctions).
GANDANT_END_GATI_AVOID_NAKSHATRA = {"Ashlesha", "Jyeshtha", "Revati"}
GANDANT_START_GATI_AVOID_NAKSHATRA = {"Ashwini", "Magha", "Mula"}
GANDANT_GATI = 2.0
# Kept for callers of the old name.
GANDANT_FULL_AVOID_NAKSHATRA = GANDANT_END_GATI_AVOID_NAKSHATRA

# Nakshatra lords (Vimshottari) for display.
NAKSHATRA_LORD = {
    "Ashwini": "Ketu", "Bharani": "Venus", "Krittika": "Sun", "Rohini": "Moon", "Mrigashira": "Mars",
    "Ardra": "Rahu", "Punarvasu": "Jupiter", "Pushya": "Saturn", "Ashlesha": "Mercury",
    "Magha": "Ketu", "Purva Phalguni": "Venus", "Uttara Phalguni": "Sun", "Hasta": "Moon", "Chitra": "Mars",
    "Swati": "Rahu", "Vishakha": "Jupiter", "Anuradha": "Saturn", "Jyeshtha": "Mercury",
    "Mula": "Ketu", "Purva Ashadha": "Venus", "Uttara Ashadha": "Sun", "Shravana": "Moon", "Dhanishta": "Mars",
    "Shatabhisha": "Rahu", "Purva Bhadrapada": "Jupiter", "Uttara Bhadrapada": "Saturn", "Revati": "Mercury",
}

# Chandra Bala: house of the transit Moon counted from the birth Moon sign.
CHANDRA_BALA_GOOD = {1, 3, 6, 7, 10, 11}
CHANDRA_BALA_WEAK = {4, 12}
CHANDRA_BALA_CHANDRASHTAMA = 8


def nakshatra_gandanta(nakshatra_name: str, gati_elapsed: float) -> bool:
    if nakshatra_name in GANDANT_END_GATI_AVOID_NAKSHATRA and gati_elapsed >= 60.0 - GANDANT_GATI:
        return True
    if nakshatra_name in GANDANT_START_GATI_AVOID_NAKSHATRA and gati_elapsed < GANDANT_GATI:
        return True
    return False


def chandra_bala_house(birth_moon_rashi_1_12: int, current_moon_rashi_1_12: int) -> int:
    return ((current_moon_rashi_1_12 - birth_moon_rashi_1_12) % 12) + 1


def evaluate_chandra_bala(birth_moon_rashi_1_12: int | None, current_moon_rashi_1_12: int) -> dict | None:
    if not birth_moon_rashi_1_12:
        return None
    house = chandra_bala_house(int(birth_moon_rashi_1_12), int(current_moon_rashi_1_12))
    reasons: list[dict] = []
    warnings: list[dict] = []
    signals: list[dict] = []
    if house == CHANDRA_BALA_CHANDRASHTAMA:
        strength, score = "chandrashtama", 0
        reasons.append({
            "rule_id": "CHANDRA_BALA_CHANDRASHTAMA",
            "severity": "hard_reject",
            "message": "Chandra Bala: Moon is 8th from your birth Moon (Chandrashtama); avoid starting important work.",
            "context": {"house": house},
        })
    elif house in CHANDRA_BALA_WEAK:
        strength, score = "weak", 30
        warnings.append({
            "rule_id": "CHANDRA_BALA_WEAK",
            "severity": "warning",
            "message": f"Chandra Bala is weak: Moon is {house}th from your birth Moon.",
            "context": {"house": house},
        })
    elif house in CHANDRA_BALA_GOOD:
        strength, score = "strong", 100
        signals.append({
            "rule_id": "CHANDRA_BALA_STRONG",
            "message": f"Chandra Bala is strong: Moon is {house}th from your birth Moon.",
            "context": {"house": house},
        })
    else:
        strength, score = "neutral", 60
    return {
        "reasons": reasons,
        "warnings": warnings,
        "supporting_signals": signals,
        "chandra_bala": {"house_from_birth_moon": house, "strength": strength, "score": score,
                          "favourable": house in CHANDRA_BALA_GOOD},
    }

# Dhruvank "hours" value per nakshatra from source guidance, used to locate the
# Vish Ghati (poison period) window within the nakshatra. The source text is
# ambiguous about exact units, so this is reinterpreted as a gati-elapsed offset
# (same normalized 0-60 gati scale used by the tithi/yoga engines' gati helpers)
# via hours * 2.5 (60 gati == 24 hours), not a literal real-time-elapsed lookup.
NAKSHATRA_VISH_GHATI_DHRUVANK_HOURS: dict[str, float] = {
    "Ashwini": 20.0,
    "Bharani": 9.6,
    "Krittika": 12.0,
    "Rohini": 16.0,
    "Mrigashira": 5.6,
    "Ardra": 8.4,
    "Punarvasu": 12.0,
    "Pushya": 8.0,
    "Ashlesha": 12.8,
    "Magha": 12.0,
    "Purva Phalguni": 8.0,
    "Uttara Phalguni": 7.2,
    "Hasta": 8.4,
    "Chitra": 8.0,
    "Swati": 5.6,
    "Vishakha": 5.6,
    "Anuradha": 4.0,
    "Jyeshtha": 5.6,
    "Mula": 22.4,
    "Purva Ashadha": 9.6,
    "Uttara Ashadha": 8.0,
    "Shravana": 4.0,
    "Dhanishta": 4.0,
    "Shatabhisha": 7.2,
    "Purva Bhadrapada": 6.4,
    "Uttara Bhadrapada": 9.6,
    "Revati": 12.0,
}
VISH_GHATI_WINDOW_GATI = 4.0
_HOURS_TO_GATI_SCALE = 2.5  # 60 gati == 24 hours

# Tara Bala reuses findyourrdaymethod3.py's Navtara Chakra (9-Tara) system
# directly: positions 3/5/7 (Vipat/Pratyari/Vadha - inauspicious/very
# inauspicious) are the same "bad day" counts the source doc lists
# (3,12,21 / 5,14,23 / 7,16,25 - each group is one Tara position repeating
# every 9 counts), and position 1 (Janma - the birth nakshatra itself) is
# separately always avoided per the doc's "avoid birth nakshatra" rule.
_TARA_UNFAVOURABLE_POSITIONS = {3, 5, 7}
_TARA_JANMA_POSITION = 1

# Hindu solar month -> forbidden moon rashi (Kharab Rashi) from source guidance.
KHARAB_RASHI_BY_MONTH: dict[str, str] = {
    "Chaitra": "Kumbha",
    "Vaishakh": "Meena",
    "Jyeshtha": "Vrishabha",
    "Ashadha": "Mithuna",
    "Shravan": "Mesha",
    "Bhadrapada": "Kanya",
    "Ashwin": "Vrishchika",
    "Kartik": "Tula",
    "Margashirsha": "Dhanu",
    "Paush": "Karka",
    "Magha": "Makara",
    "Phalguna": "Simha",
}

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


def _nakshatra_gati_elapsed(snapshot: dict) -> float:
    nakshatra_span = 360.0 / 27.0
    moon_longitude = float(snapshot["moon_longitude"])
    in_nakshatra_degrees = moon_longitude % nakshatra_span
    return (in_nakshatra_degrees / nakshatra_span) * 60.0


def evaluate_tara_bala(birth_nakshatra: str | None, current_nakshatra_name: str) -> dict | None:
    """Birth-nakshatra-relative good/bad day check, the doc's "golden rule".

    Reuses findyourrdaymethod3.py's Navtara Chakra (9-Tara) system directly
    rather than a separately-derived bad-count list, so the Tara name/nature
    shown here always matches the Navtara Chakra numerology feature.

    Returns None when birth_nakshatra is not supplied or not recognized, so
    callers can treat this as an optional factor rather than a required one.
    """
    normalized_birth = f3.normalize_nakshatra_name((birth_nakshatra or "").strip())
    if normalized_birth not in f1.NAKSHATRAS:
        return None

    position = f3.navtara_position(normalized_birth, current_nakshatra_name)
    tara = f3.NAVTARA[position - 1]
    unfavourable = position in _TARA_UNFAVOURABLE_POSITIONS or position == _TARA_JANMA_POSITION

    reasons: list[dict] = []
    if unfavourable:
        reasons.append(
            {
                "rule_id": "TARA_BALA_UNFAVOURABLE",
                "severity": "hard_reject",
                "message": f"Tara Bala is unfavourable: {tara['name']} ({tara['nature']}).",
                "context": {
                    "birth_nakshatra": normalized_birth,
                    "current_nakshatra": current_nakshatra_name,
                    "navtara_position": position,
                    "tara_name": tara["name"],
                },
            }
        )

    return {
        "reasons": reasons,
        "warnings": [],
        "tara_bala": {
            "birth_nakshatra": normalized_birth,
            "current_nakshatra": current_nakshatra_name,
            "navtara_position": position,
            "tara_name": tara["name"],
            "tara_hindi_name": tara["hindi"],
            "tara_nature": tara["nature"],
            "favourable": not unfavourable,
        },
    }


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
    birth_nakshatra: str | None = None,
    birth_moon_rashi: int | None = None,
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

    tara_bala_result = evaluate_tara_bala(birth_nakshatra, nakshatra_name)
    if tara_bala_result is not None:
        reasons.extend(tara_bala_result["reasons"])
        warnings.extend(tara_bala_result["warnings"])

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

    nak_gati = _nakshatra_gati_elapsed(snapshot)
    if nakshatra_gandanta(nakshatra_name, nak_gati):
        reasons.append(
            {
                "rule_id": "GANDANT_NAKSHATRA",
                "severity": "hard_reject",
                "message": "Nakshatra gandanta: the last 2 gati of Ashlesha/Jyeshtha/Revati and the first 2 gati of Ashwini/Magha/Mula are avoided.",
                "context": {"nakshatra_name": nakshatra_name, "gati_elapsed_approx": round(nak_gati, 2)},
            }
        )
    elif nakshatra_name in GANDANT_END_GATI_AVOID_NAKSHATRA | GANDANT_START_GATI_AVOID_NAKSHATRA:
        warnings.append(
            {
                "rule_id": "GANDANT_NEAR",
                "severity": "warning",
                "message": "This nakshatra has a gandanta portion (2 gati at its junction); use the time window that avoids it.",
                "context": {"nakshatra_name": nakshatra_name, "gati_elapsed_approx": round(nak_gati, 2)},
            }
        )

    chandra_result = evaluate_chandra_bala(birth_moon_rashi, int(snapshot["moon_rashi_1_12"]))
    if chandra_result is not None:
        reasons.extend(chandra_result["reasons"])
        warnings.extend(chandra_result["warnings"])
        supporting_signals.extend(chandra_result["supporting_signals"])

    dhruvank_hours = NAKSHATRA_VISH_GHATI_DHRUVANK_HOURS.get(nakshatra_name)
    if dhruvank_hours is not None:
        gati_elapsed = _nakshatra_gati_elapsed(snapshot)
        window_start_gati = dhruvank_hours * _HOURS_TO_GATI_SCALE
        window_end_gati = window_start_gati + VISH_GHATI_WINDOW_GATI
        if window_start_gati <= gati_elapsed < window_end_gati:
            warnings.append(
                {
                    "rule_id": "NAKSHATRA_VISH_GHATI",
                    "severity": "warning",
                    "message": "Current time falls within this nakshatra's Vish Ghati (poison period) window.",
                    "context": {
                        "nakshatra_name": nakshatra_name,
                        "gati_elapsed_approx": round(gati_elapsed, 2),
                        "window_start_gati_approx": round(window_start_gati, 2),
                    },
                }
            )

    kharab_rashi = KHARAB_RASHI_BY_MONTH.get(month)
    moon_rashi_name = snapshot.get("moon_rashi_name")
    if kharab_rashi is not None and moon_rashi_name == kharab_rashi:
        warnings.append(
            {
                "rule_id": "KHARAB_RASHI",
                "severity": "warning",
                "message": f"Moon is in {moon_rashi_name}, the Kharab Rashi (avoided moon sign) for {month}.",
                "context": {"month": month, "moon_rashi_name": moon_rashi_name},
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
            "end_gati_avoid": sorted(GANDANT_END_GATI_AVOID_NAKSHATRA),
            "start_gati_avoid": sorted(GANDANT_START_GATI_AVOID_NAKSHATRA),
            "gati": GANDANT_GATI,
        },
        "nakshatra_lord": NAKSHATRA_LORD.get(nakshatra_name),
        "classifications": classifications,
        "tara_bala": tara_bala_result["tara_bala"] if tara_bala_result else None,
        "chandra_bala": chandra_result["chandra_bala"] if chandra_result else None,
        "panchang": snapshot,
        "notes": [
            "current nakshatra rules encode the user-provided partial avoid tables",
            "gandanta blocks only the 2-gati junction portions (last 2 of Ashlesha/Jyeshtha/Revati, first 2 of Ashwini/Magha/Mula)",
            "nakshatra nature classifications are included for downstream use",
            "more nakshatra rules can be appended without changing the engine contract",
            "vish ghati window position is reinterpreted from an ambiguous source hours value as a normalized gati offset, not a literal real-time-elapsed lookup",
        ],
    }