import datetime
from typing import Optional

import findyourrdaymethod1 as f1

NAKSHATRA_STAR_LORD = {
    "Ashwini": {"stars": 3, "lord": "Ashwini Kumar"},
    "Bharani": {"stars": 3, "lord": "Yam"},
    "Krittika": {"stars": 6, "lord": "Agni"},
    "Rohini": {"stars": 5, "lord": "Brahma"},
    "Mrigashira": {"stars": 3, "lord": "Moon"},
    "Ardra": {"stars": 1, "lord": "Rudra"},
    "Punarvasu": {"stars": 4, "lord": "Devi Aditi (mother of all gods)"},
    "Pushya": {"stars": 3, "lord": "Guru"},
    "Ashlesha": {"stars": 5, "lord": "Servant"},
    "Magha": {"stars": 5, "lord": "Pitr"},
    "Purva Phalguni": {"stars": 2, "lord": "Bhaga (Surya)"},
    "Uttara Phalguni": {"stars": 2, "lord": "Aryama (Surya)"},
    "Hasta": {"stars": 5, "lord": "Sun"},
    "Chitra": {"stars": 1, "lord": "Vishwakarma (creation god)"},
    "Swati": {"stars": 1, "lord": "Vayu"},
    "Vishakha": {"stars": 4, "lord": "Inder (Agni)"},
    "Anuradha": {"stars": 4, "lord": "Mitra (Surya)"},
    "Jyeshtha": {"stars": 3, "lord": "Inder"},
    "Mula": {"stars": 11, "lord": "Rakshas"},
    "Purva Ashadha": {"stars": 2, "lord": "Jal"},
    "Uttara Ashadha": {"stars": 2, "lord": "Vishwa Dev"},
    "Abhijit": {"stars": 3, "lord": "Brahma"},
    "Shravana": {"stars": 3, "lord": "Vishnu"},
    "Dhanishta": {"stars": 4, "lord": "Vasu Dev"},
    "Shatabhisha": {"stars": 100, "lord": "Varun Dev"},
    "Purva Bhadrapada": {"stars": 2, "lord": "Ajaycharan"},
    "Uttara Bhadrapada": {"stars": 2, "lord": "Ahir Budhanya"},
    "Revati": {"stars": 32, "lord": "Pusha"},
}

# Accept common transliteration/spelling variants while mapping to canonical names.
NAKSHATRA_ALIASES = {
    "ashwini": "Ashwini",
    "bharani": "Bharani",
    "bharni": "Bharani",
    "kritika": "Krittika",
    "krittika": "Krittika",
    "rohini": "Rohini",
    "mrigshira": "Mrigashira",
    "mrigashira": "Mrigashira",
    "adra": "Ardra",
    "ardra": "Ardra",
    "punarvasu": "Punarvasu",
    "pushya": "Pushya",
    "ashlesha": "Ashlesha",
    "maga": "Magha",
    "magha": "Magha",
    "purva falguni": "Purva Phalguni",
    "purva phalguni": "Purva Phalguni",
    "utra falguni": "Uttara Phalguni",
    "uttara phalguni": "Uttara Phalguni",
    "hasta": "Hasta",
    "chitra": "Chitra",
    "swati": "Swati",
    "vishaka": "Vishakha",
    "vishakha": "Vishakha",
    "anurada": "Anuradha",
    "anuradha": "Anuradha",
    "jeyshta": "Jyeshtha",
    "jyeshtha": "Jyeshtha",
    "mula": "Mula",
    "purva ashahada": "Purva Ashadha",
    "purva ashadha": "Purva Ashadha",
    "utraashahad": "Uttara Ashadha",
    "uttara ashadha": "Uttara Ashadha",
    "abhijit": "Abhijit",
    "sharavn": "Shravana",
    "shravana": "Shravana",
    "dhaistha": "Dhanishta",
    "dhanishta": "Dhanishta",
    "shatbisha": "Shatabhisha",
    "shatabhisha": "Shatabhisha",
    "puarva badrapad": "Purva Bhadrapada",
    "purva bhadrapada": "Purva Bhadrapada",
    "utra badrapadh": "Uttara Bhadrapada",
    "uttara bhadrapada": "Uttara Bhadrapada",
    "revati": "Revati",
}


def normalize_nakshatra_name(name: str) -> str:
    if not isinstance(name, str):
        return name
    key = " ".join(name.strip().lower().split())
    return NAKSHATRA_ALIASES.get(key, name.strip())


def format_nakshatra_star_lord(name: str) -> str:
    canonical = normalize_nakshatra_name(name)
    details = NAKSHATRA_STAR_LORD.get(canonical)
    if not details:
        return "Unknown"
    return f"{details['stars']} stars, Lord: {details['lord']}"

# Navtara Chakra: 9 tara positions and their nature/result
NAVTARA = [
    {
        "position": 1,
        "name": "Janma Tara",
        "hindi": "जन्म तारा",
        "nature": "Medium / Mixed (Physical Health)",
        "result": "Average day — focus on physical health. Neither strongly good nor bad.",
    },
    {
        "position": 2,
        "name": "Sampat Tara",
        "hindi": "सम्पत तारा",
        "nature": "Very Auspicious (Wealth, Prosperity, Success)",
        "result": "Excellent day for financial matters, new ventures, and achieving goals. Prosperity and success favored.",
    },
    {
        "position": 3,
        "name": "Vipat Tara",
        "hindi": "विपत तारा",
        "nature": "Inauspicious (Obstacles, Loss, Accidents)",
        "result": "Beware of obstacles, unexpected losses, and accidents. Avoid risky activities.",
    },
    {
        "position": 4,
        "name": "Kshema Tara",
        "hindi": "क्षेम तारा",
        "nature": "Very Auspicious (Happiness, Peace, Safety)",
        "result": "Very favorable for peace of mind, family harmony, safety and comfort. Enjoy the day.",
    },
    {
        "position": 5,
        "name": "Pratyari Tara",
        "hindi": "प्रत्यरि तारा",
        "nature": "Inauspicious (Enmity, Disputes, Failure)",
        "result": "Risk of conflicts, disputes, and setbacks. Avoid confrontations and important decisions.",
    },
    {
        "position": 6,
        "name": "Sadhak Tara",
        "hindi": "साधक तारा",
        "nature": "Very Auspicious (Achievement, Success in Tasks)",
        "result": "Great day for accomplishing tasks, spiritual practice, and career advancement. Success in efforts.",
    },
    {
        "position": 7,
        "name": "Vadha / Naidhana Tara",
        "hindi": "वध / नैधन तारा",
        "nature": "Very Inauspicious (Death-like suffering, Heavy Crisis)",
        "result": "Extremely unfavorable. Avoid all major decisions, travel, and risky activities today.",
    },
    {
        "position": 8,
        "name": "Mitra Tara",
        "hindi": "मित्र तारा",
        "nature": "Auspicious (Cooperation, Pleasant Relations)",
        "result": "Good for social interactions, partnerships, and building relationships. Support from friends.",
    },
    {
        "position": 9,
        "name": "Ati Mitra Tara",
        "hindi": "अति मित्र तारा",
        "nature": "Very Auspicious (Best Benefits, Deep Closeness)",
        "result": "Outstanding day — maximum gains, deep bonds, and all-round success. Highly favorable.",
    },
]


def navtara_position(birth_nak: str, current_nak: str) -> int:
    """Return the Navtara position (1-9) of current_nak relative to birth_nak.

    The 27 nakshatras are divided into 3 cycles of 9.  The position is the
    count from birth nakshatra to current nakshatra (inclusive, circular),
    reduced to 1-9.
    """
    count = f1.nakshatra_count(birth_nak, current_nak)  # 1-27
    position = ((count - 1) % 9) + 1  # map to 1-9
    return position


def calculate_prediction_method3(
    birth_date: object,
    birth_nakshatra: str,
    place: str,
    today_date: object,
    use_birth_nak: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> dict:
    """Method 3 — Navtara Chakra prediction.

    Determines the Navtara (nine-star) position of today's moon nakshatra
    relative to the birth nakshatra and returns the corresponding nature
    and daily prediction.
    """
    birth_dt = f1._to_datetime(birth_date)
    today_dt = f1._to_datetime(today_date) or datetime.datetime.now()

    if longitude is None:
        longitude = 0.0

    # Resolve birth nakshatra
    if use_birth_nak == "No":
        if birth_dt is None:
            return {
                "result": "Method 3 (Navtara Chakra): Please provide a valid Date of Birth when DOB mode is selected.",
                "details": None,
            }
        birth_nak = f1.birth_nakshatra_from_dob(birth_dt.date(), longitude)
        birth_source = f"Calculated from DOB ({birth_dt.date()}) → {birth_nak}"
    else:
        birth_nak = normalize_nakshatra_name(birth_nakshatra)
        birth_source = f"Provided birth nakshatra: {birth_nak}"

    if birth_nak not in f1.NAKSHATRAS:
        if birth_nak == "Abhijit":
            return {
                "result": (
                    "Method 3 (Navtara Chakra): Abhijit is included in metadata but "
                    "not in the 27-nakshatra Navtara cycle used by this method. "
                    "Please choose one of the standard 27 nakshatras."
                ),
                "details": None,
            }
        return {
            "result": (
                f"Method 3 (Navtara Chakra): Unsupported birth nakshatra '{birth_nak}'. "
                "Please use a standard 27-nakshatra name."
            ),
            "details": None,
        }

    # Current moon nakshatra
    current_moon = normalize_nakshatra_name(f1.current_moon_nakshatra(today_dt, longitude))

    # Current tithi (for context)
    tithi_choice = f1.current_tithi(today_dt, longitude)

    # Navtara position (1-9)
    position = navtara_position(birth_nak, current_moon)
    tara = NAVTARA[position - 1]

    # Nakshatra count (1-27, for which cycle info)
    count = f1.nakshatra_count(birth_nak, current_moon)
    cycle = ((count - 1) // 9) + 1  # 1, 2, or 3

    return {
        "result": tara["result"],
        "details": {
            "birth_source": birth_source,
            "birth_nakshatra": birth_nak,
            "birth_nakshatra_star_lord": format_nakshatra_star_lord(birth_nak),
            "current_place": place,
            "current_moon_nakshatra": current_moon,
            "current_moon_nakshatra_star_lord": format_nakshatra_star_lord(current_moon),
            "today_tithi": tithi_choice,
            "nakshatra_count": count,
            "cycle": cycle,
            "navtara_position": position,
            "tara_name": tara["name"],
            "tara_hindi_name": tara["hindi"],
            "tara_nature": tara["nature"],
        },
    }


if __name__ == "__main__":
    print(calculate_prediction_method3(
        birth_date=datetime.datetime(1990, 1, 1),
        birth_nakshatra="Swati",
        place="Mumbai",
        today_date=datetime.datetime(2026, 7, 29, 12, 0),
        use_birth_nak="No",
        latitude=19.076,
        longitude=72.877,
    ))
