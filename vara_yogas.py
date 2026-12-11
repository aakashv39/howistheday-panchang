"""Session 12: yogas made by the weekday with the tithi, and with the nakshatra.

Weekday numbers: 1 = Sunday ... 7 = Saturday. Tithi numbers are 1-15 within
the paksha (Amavasya counts as 15, like Purnima).

Doc rules:
- if a good and a bad yoga both occur, count only the good one;
- one bad yoga is a dosha; more than one bad yoga drops the muhurat (100%).
The rest of Session 12 will be added when the notes are complete (S12-5).
"""

NANDA, BHADRA, JAYA, RIKTA, PURNA = {1, 6, 11}, {2, 7, 12}, {3, 8, 13}, {4, 9, 14}, {5, 10, 15}

# --- weekday + tithi -------------------------------------------------------
SIDDHA = {6: NANDA, 4: BHADRA, 3: JAYA, 7: RIKTA, 5: PURNA}
MRITYU_TITHI = {1: NANDA, 3: NANDA, 2: BHADRA, 6: BHADRA, 4: JAYA, 5: RIKTA, 7: PURNA}
KAKRACH = {1: 12, 2: 11, 3: 10, 4: 9, 5: 8, 6: 7, 7: 6}
SAMVARTAK = {1: 7, 4: 1}
DAGDHA_TITHI = {1: 12, 2: 11, 3: 5, 4: 3, 5: 6, 6: 8, 7: 9}
VISH = {1: 4, 2: 6, 3: 7, 4: 2, 5: 8, 6: 9, 7: 7}
HUTASHAN = {1: 12, 2: 6, 3: 7, 4: 8, 5: 9, 6: 10, 7: 11}      # "not good for travel" (S12-2)

# --- weekday + nakshatra ---------------------------------------------------
AMRIT_SIDDHI = {1: "Hasta", 2: "Mrigashira", 3: "Ashwini", 4: "Anuradha", 5: "Pushya", 6: "Revati", 7: "Rohini"}
# Amrit Siddhi that the notes say to avoid for some work
AMRIT_EXCEPTIONS = {
    3: ("griha pravesh", "house warming", "marriage", "wedding", "vivah", "demolition", "construction", "renovation"),
    5: ("marriage", "wedding", "vivah"),
    7: ("travel", "journey", "trip"),
}
DAGDHA_NAK = {1: "Bharani", 2: "Chitra", 3: "Uttara Ashadha", 4: "Dhanishta", 5: "Uttara Phalguni", 6: "Jyeshtha", 7: "Revati"}
YAMAGHANTAK = {1: "Magha", 2: "Vishakha", 3: "Ardra", 4: "Mula", 5: "Krittika", 6: "Rohini", 7: "Hasta"}
UTPAT = {1: "Vishakha", 2: "Purva Ashadha", 3: "Dhanishta", 4: "Revati", 5: "Rohini", 6: "Pushya", 7: "Uttara Phalguni"}
MRITYU_NAK = {1: "Anuradha", 2: "Uttara Ashadha", 3: "Shatabhisha", 4: "Ashwini", 5: "Mrigashira", 6: "Ashlesha", 7: "Hasta"}

TRAVEL = ("travel", "journey", "trip")


def _has(text: str, words) -> bool:
    return any(w in text for w in words)


def vara_yogas(vara: int, tithi_base: int, nakshatra: str, activity: str = "") -> dict:
    """{good: [...], bad: [...], effect: 'good'|'none'|'dosha'|'drop'} for one moment."""
    text = (activity or "").lower()
    good: list[str] = []
    bad: list[str] = []
    if tithi_base in SIDDHA.get(vara, set()):
        good.append("Siddha yoga")
    if tithi_base in MRITYU_TITHI.get(vara, set()):
        bad.append("Mrityu yoga")
    if KAKRACH.get(vara) == tithi_base:
        bad.append("Krakach yoga")
    if SAMVARTAK.get(vara) == tithi_base:
        bad.append("Samvartak yoga")
    if DAGDHA_TITHI.get(vara) == tithi_base:
        bad.append("Dagdha yoga")
    if VISH.get(vara) == tithi_base:
        bad.append("Vish yoga")
    if HUTASHAN.get(vara) == tithi_base and _has(text, TRAVEL):
        bad.append("Hutashan yoga")

    if AMRIT_SIDDHI.get(vara) == nakshatra:
        if _has(text, AMRIT_EXCEPTIONS.get(vara, ())):
            bad.append("Amrit Siddhi yoga, but not for this work")
        else:
            good.append("Amrit Siddhi yoga")
    for table, name in ((DAGDHA_NAK, "Dagdha (weekday-nakshatra) yoga"), (YAMAGHANTAK, "Yamaghantak yoga"),
                        (UTPAT, "Utpat yoga"), (MRITYU_NAK, "Mrityu (weekday-nakshatra) yoga")):
        if table.get(vara) == nakshatra:
            bad.append(name)

    if good:
        effect = "good"            # "shubh aur ashubh dono pade, sirf shubh manana hai"
    elif len(bad) > 1:
        effect = "drop"            # "ek se adhik ... 100% drop"
    elif bad:
        effect = "dosha"
    else:
        effect = "none"
    return {"good": good, "bad": bad, "effect": effect}
