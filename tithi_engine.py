import datetime
from dataclasses import asdict

import astro_time
from panchang_calculator import build_panchang_snapshot

# Session 2: nature, lord and group (Nanda/Bhadra/Jaya/Rikta/Purna) of each tithi.
# Key is base tithi 1-15; 30 is Amavasya.
TITHI_DETAILS: dict[int, dict] = {
    1: {"group": "Nanda", "lord": "Agni", "nature": "growth, rise"},
    2: {"group": "Bhadra", "lord": "Brahma", "nature": "good for auspicious work"},
    3: {"group": "Jaya", "lord": "Gauri", "nature": "gives power"},
    4: {"group": "Rikta", "lord": "Ganesha", "nature": "obstacles, losses"},
    5: {"group": "Purna", "lord": "Naga", "nature": "wealth"},
    6: {"group": "Nanda", "lord": "Kartikeya", "nature": "fame"},
    7: {"group": "Bhadra", "lord": "Surya", "nature": "friendly"},
    8: {"group": "Jaya", "lord": "Shiva", "nature": "conflict"},
    9: {"group": "Rikta", "lord": "Durga", "nature": "aggression"},
    10: {"group": "Purna", "lord": "Yama", "nature": "gentle; all work gets done"},
    11: {"group": "Nanda", "lord": "Vishvedeva", "nature": "enjoyment, fulfilment"},
    12: {"group": "Bhadra", "lord": "Vishnu", "nature": "fame, good qualities"},
    13: {"group": "Jaya", "lord": "Kamadeva", "nature": "victory"},
    14: {"group": "Rikta", "lord": "Shiva", "nature": "aggressive, destructive"},
    15: {"group": "Purna", "lord": "Chandra", "nature": "sober, gentle"},
    30: {"group": "Purna", "lord": "Pitru", "nature": "for ancestors; no shubh work"},
}

# Session 2 "Karya in thithi": work each group suits.
GROUP_ACTIVITY_KEYWORDS: dict[str, set[str]] = {
    "Nanda": {"puja", "clothes", "jewel", "music", "song", "social", "gathering", "party", "home comfort"},
    "Bhadra": {"vehicle", "car ", "marriage", "wedding", "vivah", "travel", "journey", "education", "study", "job", "promotion"},
    "Jaya": {"court", "legal", "competition", "exam", "rally", "debate", "dispute"},
    "Purna": {"house", "construction", "marriage", "wedding", "travel", "vehicle", "land", "property"},
}

# Session 3: tithi-specific work to do / avoid (base tithi 1-15).
TITHI_ACTIVITY_GOOD: dict[int, set[str]] = {
    1: {"travel", "griha pravesh", "housewarming"},
    2: {"marriage", "wedding", "promotion", "job", "jewel", "ornament", "fasting"},
    3: {"court", "legal", "competition", "annaprashan", "first feeding"},
    5: {"auspicious"},
    6: {"clothes", "fame"},
    7: {"marriage", "wedding", "promotion", "job", "jewel"},
    10: {"auspicious", "marriage", "travel", "business"},
    11: {"religious", "dharma", "house", "travel"},
    12: {"auspicious", "growth"},
    13: {"competition", "court", "legal", "administration", "debate"},
    15: {"travel", "marriage", "wedding", "mangal"},
}
TITHI_ACTIVITY_AVOID: dict[int, set[str]] = {
    1: {"construction", "build", "expense", "spending"},
    5: {"lend", "loan", "give money"},
    6: {"travel", "journey", "trip"},
    12: {"travel", "journey", "trip", "griha pravesh", "housewarming"},
}

# Session 3: each tithi group is strongest on one weekday (vara_1_7, Sunday=1).
GROUP_SIDDHA_VARA = {"Nanda": 6, "Bhadra": 4, "Jaya": 3, "Rikta": 7, "Purna": 5}

# Session 1/3: Manuadi tithis as (amanta month, tithi_1_30).
MANUADI_TITHIS = {
    ("Chaitra", 3), ("Chaitra", 15), ("Kartik", 12), ("Kartik", 15), ("Ashadha", 10), ("Ashadha", 15),
    ("Jyeshtha", 15), ("Phalguna", 15), ("Ashwin", 9), ("Magha", 7), ("Paush", 11), ("Bhadrapada", 3),
    ("Shravan", 30), ("Shravan", 23),
}
# Yugadi tithis (the day each yuga began). Dwapara/Kali follow the standard texts,
# since the notes mark those two as "check again".
YUGADI_TITHIS = {("Kartik", 9): "Satya", ("Vaishakh", 3): "Treta", ("Magha", 30): "Dwapara", ("Bhadrapada", 28): "Kali"}

# Session 2/5 gandanta: last gati of Purna tithis, first gati of Nanda tithis.
NANDA_BASE = {1, 6, 11}
PURNA_BASE = {5, 10, 15}


def tithi_strength(paksha: str, base_tithi: int) -> str:
    """Session 2: Shukla 1-5 adham, 6-10 madhya, 11-15 uttam; Krishna the reverse."""
    band = 0 if base_tithi <= 5 else (1 if base_tithi <= 10 else 2)
    order = ["adham", "madhya", "uttam"] if paksha == "Shukla" else ["uttam", "madhya", "adham"]
    return order[band]


def tithi_details(tithi_1_30: int, paksha: str) -> dict:
    base = ((tithi_1_30 - 1) % 15) + 1
    info = TITHI_DETAILS[30 if tithi_1_30 == 30 else base]
    return {**info, "strength": tithi_strength(paksha, base)}


def _matches(activity: str, keywords: set[str]) -> list[str]:
    return sorted(k.strip() for k in keywords if k in activity)

# Paksha-randra windows from notes: avoid early gati of these tithis.
PAKSHA_RANDRA_BLOCKED_GATI = {
    4: 8,
    6: 9,
    8: 14,
    9: 25,
    12: 10,
    14: 5,
}

# Mass-shunya tithi rules from user notes.
# base_tithi is 1..15, paksha None means both paksha.
MASS_SHUNYA_RULES: dict[str, list[tuple[int, str | None]]] = {
    "Chaitra": [(8, None), (9, None)],
    "Vaishakh": [(12, None)],
    "Jyeshtha": [(13, "Shukla"), (14, "Krishna")],
    "Ashadha": [(6, "Krishna"), (7, "Shukla")],
    "Shravan": [(2, None), (3, None)],
    "Bhadrapada": [(1, None), (2, None)],
    "Ashwin": [(10, None), (11, None)],
    "Kartik": [(5, "Krishna"), (14, "Shukla")],
    "Margashirsha": [(7, None), (8, None)],
    "Paush": [(4, None), (5, None)],
    "Magha": [(5, "Krishna"), (6, "Shukla")],
    "Phalguna": [(3, "Shukla"), (4, "Shukla")],
}

SHUBH_TITHI_BASE = {2, 3, 5, 7, 10, 11}
ALWAYS_REJECT_BASE = {4, 8, 9, 14}
EDUCATION_AVOID_BASE_BOTH = {1, 7, 8, 9, 13, 14, 15}

# Tithi (base 1-15, paksha-independent per source guidance) -> forbidden lagna rashi names.
TITHI_LAGNA_AVOID: dict[int, set[str]] = {
    1: {"Tula", "Makara"},
    3: {"Simha", "Makara"},
    5: {"Mithuna", "Kanya"},
    7: {"Karka", "Dhanu"},
    9: {"Karka", "Simha"},
    11: {"Dhanu", "Meena"},
    13: {"Vrishabha", "Meena"},
}


def _normalize_activity(activity: str | None) -> str:
    if not activity:
        return "general"
    return activity.strip().lower()


def _tithi_angle_delta(snapshot: dict) -> float:
    return (float(snapshot["moon_longitude"]) - float(snapshot["sun_longitude"])) % 360.0


def _approx_gati_elapsed(snapshot: dict) -> float:
    # Approximate elapsed gati in current tithi from angular progress in 12-degree segment.
    delta = _tithi_angle_delta(snapshot)
    in_tithi_degrees = delta % 12.0
    return (in_tithi_degrees / 12.0) * 60.0


def _count_tithi_endings_in_day(
    local_date: datetime.date,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
) -> int:
    # Sparse same-day sampling to approximate how many tithi transitions occur
    # within the local weekday. A tithi lasts at minimum ~19-20 hours, so 4-hour
    # steps reliably catch transitions without needing a fine-grained boundary
    # search (same approximation tolerance as the gati-elapsed helpers above).
    seen: list[int] = []
    for hour in range(0, 24, 4):
        dt = datetime.datetime.combine(local_date, datetime.time(hour, 0))
        snap = asdict(
            build_panchang_snapshot(dt.isoformat(), place, latitude, longitude, timezone_offset_hours, "exact_time")
        )
        tithi = int(snap["tithi_1_30"])
        if not seen or seen[-1] != tithi:
            seen.append(tithi)
    return max(0, len(seen) - 1)


def _sunrise_tithi_for_date(
    date_value: datetime.date,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
) -> dict:
    snapshot = build_panchang_snapshot(
        datetime.datetime.combine(date_value, datetime.time(12, 0)).isoformat(),
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        "sunrise_tithi",
    )
    return asdict(snapshot)


def evaluate_tithi(
    datetime_local: str | None,
    place: str,
    latitude: float | None,
    longitude: float | None,
    timezone_offset_hours: float | None,
    activity: str | None,
    mode: str,
) -> dict:
    normalized_activity = _normalize_activity(activity)

    base_snapshot = build_panchang_snapshot(
        datetime_local,
        place,
        latitude,
        longitude,
        timezone_offset_hours,
        mode,
    )
    snapshot = asdict(base_snapshot)

    reasons: list[dict] = []
    warnings: list[dict] = []
    supporting_signals: list[dict] = []

    tithi_1_30 = int(snapshot["tithi_1_30"])
    base_tithi = int(snapshot["tithi_in_paksha_1_15"])
    paksha = str(snapshot["paksha"])
    month = str(snapshot["hindu_solar_month"])

    # Rule 1: Commonly rejected tithis for auspicious starts.
    if base_tithi in ALWAYS_REJECT_BASE or tithi_1_30 == 30:
        reasons.append(
            {
                "rule_id": "TITHI_CORE_REJECT",
                "severity": "hard_reject",
                "message": "Chaturthi, Ashtami, Navami, Chaturdashi and Amavasya are rejected for shubh start work.",
                "context": {"base_tithi": base_tithi, "tithi_1_30": tithi_1_30},
            }
        )

    # Rule 1b (Session 7): Krishna Chaturdashi through Shukla Pratipada is avoided.
    if tithi_1_30 == 1:
        reasons.append(
            {
                "rule_id": "SHUKLA_PRATIPADA_AVOID",
                "severity": "hard_reject",
                "message": "Krishna Chaturdashi to Shukla Pratipada is completely avoided for shubh work.",
                "context": {"tithi_1_30": tithi_1_30},
            }
        )

    # Rule 1c (Session 2/5): tithi gandanta - last gati of Purna, first gati of Nanda tithis.
    gati_in_tithi = _approx_gati_elapsed(snapshot)
    if (base_tithi in PURNA_BASE and gati_in_tithi >= 59.0) or (base_tithi in NANDA_BASE and gati_in_tithi < 1.0):
        reasons.append(
            {
                "rule_id": "TITHI_GANDANTA",
                "severity": "hard_reject",
                "message": "Tithi gandanta: the last gati of a Purna tithi and the first gati of a Nanda tithi are avoided.",
                "context": {"base_tithi": base_tithi, "gati_elapsed_approx": round(gati_in_tithi, 2)},
            }
        )

    # Rule 2: Mass-shunya tithi by month.
    for rule_base, rule_paksha in MASS_SHUNYA_RULES.get(month, []):
        if base_tithi == rule_base and (rule_paksha is None or rule_paksha == paksha):
            reasons.append(
                {
                    "rule_id": "MASS_SHUNYA_TITHI",
                    "severity": "hard_reject",
                    "message": "This month+tithi combination is mass-shunya and avoided for muhurat.",
                    "context": {"month": month, "base_tithi": base_tithi, "paksha": paksha, "rule_paksha": rule_paksha},
                }
            )
            break

    # Rule 3: Parva tithi and Sankranti restrictions.
    if paksha == "Krishna" and base_tithi in {8, 14, 15}:
        reasons.append(
            {
                "rule_id": "PARVA_TITHI",
                "severity": "hard_reject",
                "message": "Krishna paksha Ashtami/Chaturdashi/Amavasya are Parva tithis and avoided for shubh work.",
                "context": {"base_tithi": base_tithi, "paksha": paksha},
            }
        )
    if bool(snapshot["sankranti_day"]):
        reasons.append(
            {
                "rule_id": "SANKRANTI_AVOID",
                "severity": "hard_reject",
                "message": "Sankranti today: 16 gati (6 h 24 min) before and after the Sun's sign change are avoided.",
                "context": {"sankranti_day": True},
            }
        )

    # Rule 4: Paksha-randra early-gati rejection.
    blocked_gati = PAKSHA_RANDRA_BLOCKED_GATI.get(base_tithi)
    if blocked_gati is not None:
        gati_elapsed = _approx_gati_elapsed(snapshot)
        if gati_elapsed < blocked_gati:
            reasons.append(
                {
                    "rule_id": "PAKSHA_RANDRA",
                    "severity": "hard_reject",
                    "message": "Early portion of this tithi is blocked by paksha-randra rule.",
                    "context": {
                        "base_tithi": base_tithi,
                        "blocked_gati": blocked_gati,
                        "gati_elapsed_approx": round(gati_elapsed, 2),
                    },
                }
            )
        else:
            warnings.append(
                {
                    "rule_id": "PAKSHA_RANDRA_PASSED",
                    "severity": "warning",
                    "message": "Paksha-randra blocked segment appears already passed (approx check).",
                    "context": {
                        "base_tithi": base_tithi,
                        "blocked_gati": blocked_gati,
                        "gati_elapsed_approx": round(gati_elapsed, 2),
                    },
                }
            )

    # Rule 5: Vriddhi and Kshaya (Shaya) from sunrise-to-sunrise progression.
    local_source = datetime.datetime.fromisoformat(snapshot["source_datetime_used"])
    today = local_source.date()
    sunrise_today = _sunrise_tithi_for_date(today, place, latitude, longitude, timezone_offset_hours)
    sunrise_tomorrow = _sunrise_tithi_for_date(today + datetime.timedelta(days=1), place, latitude, longitude, timezone_offset_hours)

    diff = (int(sunrise_tomorrow["tithi_1_30"]) - int(sunrise_today["tithi_1_30"])) % 30
    if diff == 0:
        reasons.append(
            {
                "rule_id": "VRIDDHI_TITHI",
                "severity": "hard_reject",
                "message": "Vriddhi tithi detected (same tithi at consecutive sunrises), avoided for shubh muhurat.",
                "context": {
                    "sunrise_today_tithi": sunrise_today["tithi_1_30"],
                    "sunrise_tomorrow_tithi": sunrise_tomorrow["tithi_1_30"],
                },
            }
        )
    elif diff > 1:
        reasons.append(
            {
                "rule_id": "SHAYA_TITHI",
                "severity": "hard_reject",
                "message": "Kshaya/Shaya pattern detected (tithi jump across sunrises), avoid for shubh muhurat.",
                "context": {
                    "sunrise_today_tithi": sunrise_today["tithi_1_30"],
                    "sunrise_tomorrow_tithi": sunrise_tomorrow["tithi_1_30"],
                    "jump": diff,
                },
            }
        )

    # Rule 6: Education-specific Galagraha constraints.
    if any(k in normalized_activity for k in {"education", "study", "learning", "upanayan", "sanskar"}):
        education_reject = (base_tithi in EDUCATION_AVOID_BASE_BOTH) or (paksha == "Krishna" and base_tithi == 4) or (tithi_1_30 == 30)
        if education_reject:
            reasons.append(
                {
                    "rule_id": "GALAGRAHA_EDUCATION",
                    "severity": "hard_reject",
                    "message": "Galagraha restriction triggered for education/sanskar activity.",
                    "context": {"base_tithi": base_tithi, "paksha": paksha, "tithi_1_30": tithi_1_30},
                }
            )

    # Rule 7: Sukshma (sub-)tithi refinement. Doesn't reject on its own; it
    # adjusts confidence in the main tithi's classification, per source guidance.
    sukshma_tithi = int(snapshot["sukshma_tithi_1_15"])
    main_tithi_shubh = base_tithi in SHUBH_TITHI_BASE
    sukshma_shubh = sukshma_tithi in SHUBH_TITHI_BASE
    if main_tithi_shubh and sukshma_shubh:
        supporting_signals.append(
            {
                "rule_id": "SUKSHMA_TITHI_ALIGNED",
                "message": "Sukshma (sub-)tithi is also favorable, increasing likelihood of success.",
                "context": {"base_tithi": base_tithi, "sukshma_tithi_1_15": sukshma_tithi},
            }
        )
    elif main_tithi_shubh and not sukshma_shubh:
        warnings.append(
            {
                "rule_id": "SUKSHMA_TITHI_MISALIGNED",
                "severity": "warning",
                "message": "Main tithi is favorable but the current sukshma (sub-)tithi is not; success probability may be reduced.",
                "context": {"base_tithi": base_tithi, "sukshma_tithi_1_15": sukshma_tithi},
            }
        )

    # Rule 8: Avam (2 tithi endings) / Tristrik (3 tithi endings) dosha within one weekday.
    if not reasons:
        local_date = local_source.date()
        tithi_endings = _count_tithi_endings_in_day(local_date, place, latitude, longitude, timezone_offset_hours)
        if tithi_endings in {2, 3}:
            dosha_name = "Avam" if tithi_endings == 2 else "Tristrik"
            warnings.append(
                {
                    "rule_id": "AVAM_TRISTRIK_DOSHA",
                    "severity": "warning",
                    "message": f"{dosha_name} tithi dosha detected: {tithi_endings} tithi(s) end within this weekday.",
                    "context": {"tithi_endings_approx": tithi_endings, "dosha_name": dosha_name},
                }
            )

    # Rule 9: Tithi-Lagna avoidance pairs.
    lagna_rashi_name = snapshot.get("lagna_rashi_name")
    forbidden_lagnas = TITHI_LAGNA_AVOID.get(base_tithi)
    if lagna_rashi_name and forbidden_lagnas and lagna_rashi_name in forbidden_lagnas:
        warnings.append(
            {
                "rule_id": "TITHI_LAGNA_AVOID",
                "severity": "warning",
                "message": f"Current lagna ({lagna_rashi_name}) is avoided in combination with this tithi.",
                "context": {"base_tithi": base_tithi, "lagna_rashi_name": lagna_rashi_name},
            }
        )

    # Positive support signal.
    if base_tithi in SHUBH_TITHI_BASE or (paksha == "Shukla" and base_tithi in {13, 15}) or (paksha == "Krishna" and base_tithi in {1, 10}):
        supporting_signals.append(
            {
                "rule_id": "SHUBH_TITHI_SIGNAL",
                "message": "Tithi is listed in favorable groups for many starts.",
                "context": {"base_tithi": base_tithi, "paksha": paksha},
            }
        )

    details = tithi_details(tithi_1_30, paksha)
    group = details["group"]

    # Rule 10 (Session 2/3): tithi group and tithi-specific work.
    group_hits = _matches(normalized_activity, GROUP_ACTIVITY_KEYWORDS.get(group, set()))
    if group_hits and tithi_1_30 != 30:
        supporting_signals.append(
            {
                "rule_id": "TITHI_GROUP_ACTIVITY_MATCH",
                "message": f"{group} tithi suits this work ({', '.join(group_hits)}).",
                "context": {"group": group, "matched": group_hits},
            }
        )
    good_hits = _matches(normalized_activity, TITHI_ACTIVITY_GOOD.get(base_tithi, set()))
    if good_hits and tithi_1_30 != 30:
        supporting_signals.append(
            {
                "rule_id": "TITHI_ACTIVITY_MATCH",
                "message": f"{snapshot['tithi_name']} is recommended for this work ({', '.join(good_hits)}).",
                "context": {"base_tithi": base_tithi, "matched": good_hits},
            }
        )
    avoid_hits = _matches(normalized_activity, TITHI_ACTIVITY_AVOID.get(base_tithi, set()))
    if avoid_hits:
        warnings.append(
            {
                "rule_id": "TITHI_ACTIVITY_AVOID",
                "severity": "warning",
                "message": f"{snapshot['tithi_name']} is not advised for this work ({', '.join(avoid_hits)}).",
                "context": {"base_tithi": base_tithi, "matched": avoid_hits},
            }
        )

    # Rule 11 (Session 3): a tithi group on its own weekday is a strong combination.
    if GROUP_SIDDHA_VARA.get(group) == int(snapshot["vara_1_7"]) and not reasons:
        supporting_signals.append(
            {
                "rule_id": "TITHI_VARA_SIDDHA",
                "message": f"{group} tithi on {snapshot['vara_name']} is a strong combination.",
                "context": {"group": group, "vara_name": snapshot["vara_name"]},
            }
        )

    # Rule 12 (Session 1/3): Manuadi and Yugadi tithis (amanta month).
    lunar = astro_time.lunar_month(astro_time.to_utc(local_source, float(snapshot["source_timezone_offset_hours"])))
    special_key = (lunar["amanta"], tithi_1_30)
    special_name = None
    if special_key in YUGADI_TITHIS:
        special_name = f"Yugadi tithi ({YUGADI_TITHIS[special_key]} yuga)"
    elif special_key in MANUADI_TITHIS:
        special_name = "Manuadi tithi"
    if special_name:
        if any(k in normalized_activity for k in {"education", "study", "learning", "upanayan", "vidya"}):
            warnings.append(
                {
                    "rule_id": "MANUADI_YUGADI_EDUCATION",
                    "severity": "warning",
                    "message": f"{special_name}: traditionally no new study is started on this day.",
                    "context": {"lunar_month": lunar["amanta"], "tithi_1_30": tithi_1_30},
                }
            )
        else:
            supporting_signals.append(
                {
                    "rule_id": "MANUADI_YUGADI_TITHI",
                    "message": f"{special_name}: good for puja, daan and ancestor rites.",
                    "context": {"lunar_month": lunar["amanta"], "tithi_1_30": tithi_1_30},
                }
            )

    verdict = "allow"
    if reasons:
        verdict = "reject"
    elif warnings:
        verdict = "caution"

    score = 100 - (len(reasons) * 30) - (len(warnings) * 8) + (len(supporting_signals) * 4)
    # Session 2: uttam / madhya / adham by paksha.
    score += {"uttam": 6, "madhya": 0, "adham": -6}[details["strength"]]
    score = max(0, min(100, score))

    return {
        "version": "1.0.0",
        "tool_name": "muhurat_tithi_evaluate",
        "activity": normalized_activity,
        "verdict": verdict,
        "score": score,
        "reasons": reasons,
        "warnings": warnings,
        "supporting_signals": supporting_signals,
        "tithi": {**details, "name": snapshot["tithi_name"], "paksha": paksha, "tithi_1_30": tithi_1_30,
                  "lunar_month": lunar},
        "panchang": snapshot,
        "notes": [
            "rejection-first logic applied",
            "Manuadi/Yugadi use amanta month names",
            "paksha-randra elapsed gati uses angular approximation",
            "avam/tristrik tithi-ending count uses 4-hour same-day sampling, an approximation rather than an exact boundary search",
        ],
    }
