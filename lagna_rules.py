"""Session 10 (end) of "Panchang and Muhurat.docx": choosing the lagna (ascendant).

The notes say:
- movable lagna for moving work (travel), fixed lagna for lasting work (marriage,
  griha pravesh, taking a job); Deepawali puja in the fixed Taurus lagna;
- odd signs are male, even signs female: action / male-power work wants a male sign;
- choose a shirshodaya sign (5, 6, 7, 8, 3, 11), avoid a prishthodaya sign (9, 10, 1, 2, 4);
- fire signs for weapons, fights, construction, management; earth signs for stable work
  such as starting a business; air signs for research, creative and intellectual work and
  machines; water signs for liquids, money circulation, the stock market;
- Venus, Jupiter and a paksha-bali Moon in a kendra or trikona are good; malefics in
  trishadaya (3, 6, 11) or trik (6, 8, 12) are good; the lagna lord should not be in
  trik or trishadaya.

Houses are whole-sign houses from the lagna. Choices where the notes are unclear are
listed as L1..L8 in DOC_CLARIFICATIONS.md.
"""

from __future__ import annotations

import swisseph as swe

import findyourrdaymethod1 as f1
from panchang_calculator import RASHI_NAMES

SIGNS = RASHI_NAMES

MOVABLE = {1, 4, 7, 10}
FIXED = {2, 5, 8, 11}
DUAL = {3, 6, 9, 12}
SHIRSHODAYA = {5, 6, 7, 8, 3, 11}
PRISHTHODAYA = {9, 10, 1, 2, 4}          # Meena (12) is in neither list: L3
ELEMENT = {1: "fire", 5: "fire", 9: "fire", 2: "earth", 6: "earth", 10: "earth",
           3: "air", 7: "air", 11: "air", 4: "water", 8: "water", 12: "water"}
SIGN_LORD = {1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
             7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter"}

KENDRA_TRIKONA = {1, 4, 5, 7, 9, 10}
TRISHADAYA = {3, 6, 11}
TRIK = {6, 8, 12}
MALEFIC_GOOD_HOUSES = TRISHADAYA | TRIK
MALEFICS = ("Sun", "Mars", "Saturn", "Rahu", "Ketu")   # as in Session 10 (S10-6)

_BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS,
           "Mars": swe.MARS, "Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE}

# Activity words (matched inside the resolved activity text): L5, L6.
MOVING_WORK = ("travel", "journey", "trip", "pilgrimage", "vehicle", "transport", "logistics", "movement")
LASTING_WORK = ("marriage", "wedding", "griha", "permanent", "establishment", "long-term", "job",
                "foundation", "stable", "premises")
DEEPAWALI = ("diwali", "deepawali", "deepavali", "lakshmi")
MALE_WORK = ("war", "fight", "battle", "weapon", "military", "aggressive", "competition", "court",
             "opponent", "victory", "rally", "punitive")
ELEMENT_WORK = {
    "fire": ("weapon", "war", "fight", "battle", "military", "construction", "building",
             "administration", "leadership", "management", "authority"),
    "earth": ("business", "shop", "long-term", "stable", "establishment", "premises"),
    "air": ("research", "creative", "arts", "music", "design", "writing", "study", "education",
            "knowledge", "learning", "machine", "technical", "engineering"),
    "water": ("water", "liquid", "money", "investment", "banking", "financial", "capital",
              "stock", "share market", "trading"),
}


def _has(text: str, words) -> bool:
    return any(w in text for w in words)


def sign_of(longitude: float) -> int:
    return int((longitude % 360.0) / 30.0) + 1


def house_from(lagna_sign: int, sign: int) -> int:
    return (sign - lagna_sign) % 12 + 1


def positions(jd_ut: float) -> dict[str, int]:
    """Sidereal (Lahiri) sign 1-12 of each planet used by the lagna rules."""
    f1.ensure_lahiri()
    out: dict[str, int] = {}
    for name, body in _BODIES.items():
        pos, _ = swe.calc_ut(jd_ut, body, swe.FLG_SIDEREAL | swe.FLG_MOSEPH)
        out[name] = sign_of(pos[0])
        if name == "Rahu":
            out["Ketu"] = sign_of(pos[0] + 180.0)
    return out


def describe(sign: int) -> dict:
    """Facts about a lagna sign, for the day details."""
    return {
        "sign": SIGNS[sign - 1],
        "sign_1_12": sign,
        "nature": "movable" if sign in MOVABLE else "fixed" if sign in FIXED else "dual",
        "rising": "shirshodaya" if sign in SHIRSHODAYA else "prishthodaya" if sign in PRISHTHODAYA else "ubhayodaya",
        "element": ELEMENT[sign],
        "gender": "male" if sign % 2 else "female",
    }


def evaluate(lagna_sign: int, planet_signs: dict[str, int], activity: str, moon_strong: bool
             ) -> tuple[list[str], list[str], list[str]]:
    """(blocks, cautions, bonuses) for a moment with this lagna."""
    text = (activity or "").lower()
    name = SIGNS[lagna_sign - 1]
    blocks: list[str] = []
    cautions: list[str] = []
    bonuses: list[str] = []

    if lagna_sign in PRISHTHODAYA:
        blocks.append(f"Prishthodaya lagna ({name})")
    elif lagna_sign in SHIRSHODAYA:
        bonuses.append("Shirshodaya lagna")

    lord = SIGN_LORD[lagna_sign]
    lord_house = house_from(lagna_sign, planet_signs[lord])
    if lord_house in TRIK | TRISHADAYA:                          # L7
        blocks.append(f"Lagna lord {lord} in house {lord_house}")

    if _has(text, MOVING_WORK) and lagna_sign in MOVABLE:
        bonuses.append("Movable lagna for moving work")
    if _has(text, LASTING_WORK) and lagna_sign in FIXED:
        bonuses.append("Fixed lagna for lasting work")
    if _has(text, DEEPAWALI) and lagna_sign == 2:
        bonuses.append("Vrishabha lagna for Deepawali puja")
    if _has(text, MALE_WORK) and lagna_sign % 2 == 1:
        bonuses.append("Male sign for action work")
    element = ELEMENT[lagna_sign]
    if _has(text, ELEMENT_WORK[element]):
        bonuses.append(f"{element.capitalize()} sign suits the work")

    benefics = ["Venus", "Jupiter"] + (["Moon"] if moon_strong else [])
    placed = [p for p in benefics if house_from(lagna_sign, planet_signs[p]) in KENDRA_TRIKONA]
    if placed:
        bonuses.append(f"{' and '.join(placed)} in kendra/trikona")
    if all(house_from(lagna_sign, planet_signs[m]) in MALEFIC_GOOD_HOUSES for m in MALEFICS):  # L8
        bonuses.append("Malefics in 3/6/8/11/12")

    return blocks, cautions, bonuses
