"""Session 8 "phal" score: how strong a muhurat is, element by element.

    Tithi 1, Vara 4, Nakshatra 8, Yoga 16, Karana 32,
    Tara Bala 160, Chandra Bala 100, Lagna 160.

The points follow the checking order (decided 11 Dec 2026, P2): from the
bigger element down to the exact muhurat, points increase. The doc's Session 8
list has vara/nakshatra and yoga/karana the other way round (8/4 and 32/16).

A perfect muhurat is rare, so every option gets points: an element that is
clean gives its full weight, "use with care" gives half, a dosha gives none.
The further down the list, the more the element counts. Tara Bala and Chandra
Bala need the person's birth details; without them the maximum is 221,
with them 481. Lagna was raised from 100 to 160 on 11 Dec 2026 (P5).
"""

# Order in which the elements are checked and shown, always: tithi, vara,
# nakshatra, yoga, karana, Tara Bala, Chandra Bala - from the bigger element
# down to the exact muhurat; lagna is checked last on the chosen time.
ELEMENTS = ("tithi", "vara", "nakshatra", "yoga", "karana", "tara_bala", "chandra_bala", "lagna")
WEIGHTS = {"tithi": 1, "vara": 4, "nakshatra": 8, "yoga": 16, "karana": 32,
           "tara_bala": 160, "chandra_bala": 100, "lagna": 160}
PERSONAL = {"tara_bala", "chandra_bala"}
LABELS = {"tithi": "Tithi", "nakshatra": "Nakshatra", "vara": "Weekday", "karana": "Karana", "yoga": "Yoga",
          "tara_bala": "Tara Bala", "chandra_bala": "Chandra Bala", "lagna": "Lagna"}
VALUE = {"good": 1.0, "care": 0.5, "bad": 0.0}

# Grade by share of the maximum. Lagna alone is 160 of 221 points without
# birth details, so a bad lagna always drops an option below Madhyam.
GRADES = ((90, "Uttam"), (70, "Madhyam"), (50, "Samanya"))


def grade(percent: float) -> str:
    for floor, name in GRADES:
        if percent >= floor:
            return name
    return "Weak"


def new_state() -> dict:
    return {e: {"status": "good", "why": []} for e in ELEMENTS}


def mark(state: dict, element: str, status: str, why: str) -> None:
    """Lower an element to `status` (never raises it) and record why."""
    cur = state[element]
    if VALUE[status] < VALUE[cur["status"]]:
        cur["status"] = status
    if status != "good" and why not in cur["why"]:
        cur["why"].append(why)


def score(state: dict, personal: bool) -> dict:
    used = [e for e in ELEMENTS if personal or e not in PERSONAL]
    maximum = sum(WEIGHTS[e] for e in used)
    points = sum(WEIGHTS[e] * VALUE[state[e]["status"]] for e in used)
    percent = round(100.0 * points / maximum, 1) if maximum else 0.0
    return {
        "points": round(points, 1),
        "max": maximum,
        "percent": percent,
        "grade": grade(percent),
        "elements": [
            {"element": e, "label": LABELS[e], "weight": WEIGHTS[e], "status": state[e]["status"],
             "points": WEIGHTS[e] * VALUE[state[e]["status"]], "why": list(state[e]["why"])}
            for e in used
        ],
    }


def signature(state: dict) -> tuple:
    return tuple((e, state[e]["status"], tuple(state[e]["why"])) for e in ELEMENTS)
