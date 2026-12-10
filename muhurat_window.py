"""Best time windows inside one day (sunrise to sunset).

The notes ask for the favourable part of the day, not just the date (Session 1
"find the favourable 1-2 minutes", Session 4 option 2, Session 5 hora method).
This walks the day in small steps and, at each instant, applies the rules that
change during the day:

blocks   - Rahu Kaal, Yamaganda, Gulika; Dur Muhurtam, Kulik, Kaal Vela, Yamghant,
           Kantak (Sessions 9-10); Holashtak; Aadal / Vidal yoga (unless Ravi
           yoga); Moon in an eclipse nakshatra (6 months) or in a nakshatra a
           malefic is in / entering; Baan panchak or Moon panchak when the work
           is what that panchak forbids; rejected tithi at that time; tithi and
           nakshatra gandanta; paksha-randra; nindit tithi+nakshatra; masa-shunya
           tithi/nakshatra; Vish Ghati (Varjyam); bad yoga / yoga early gati;
           fixed karana; Badra in Mrityu lok or Badra Mukh; tithi+lagna pairs;
           weekday + tithi + nakshatra to avoid; prishthodaya lagna; lagna lord
           in trik / trishadaya (Session 10);
           Tara Bala / Chandrashtama when birth details are given.
cautions - Tripushkar / Dwipushkar yoga; Moon panchak for travel (south);
           Badra in Swarga/Patala lok or Puchh; ashubh muhurta (Session 4 list);
           Kharab rashi; inauspicious-nature yoga; weak Chandra Bala; Kul / Akul
           against conflict or settlement work.
bonuses  - Ravi yoga; hora of the planet that suits the work; shubh muhurta;
           Kul / Akul matching the work; lagna that suits the work (shirshodaya,
           movable / fixed, element, male sign, benefics in kendra/trikona, ...).

Consecutive clean steps are merged into windows of at least one gati (24 min).
"""

import datetime

import astro_time
import findyourrdaymethod1 as f1
import kaal_engine
import lagna_rules
import special_rules as sr
from hora_engine import _recommended_planet_for_activity
from karana_engine import KARANA_RULES, badra_position
from nakshatra_engine import (
    KHARAB_RASHI_BY_MONTH,
    MASS_SHUNYA_NAKSHATRA,
    NAKSHATRA_VISH_GHATI_DHRUVANK_HOURS,
    TITHI_NINDIT_NAKSHATRA,
    VISH_GHATI_WINDOW_GATI,
    _HOURS_TO_GATI_SCALE,
    chandra_bala_house,
    evaluate_tara_bala,
    nakshatra_gandanta,
    CHANDRA_BALA_CHANDRASHTAMA,
    CHANDRA_BALA_WEAK,
)
from panchang_calculator import (
    RASHI_NAMES,
    _compute_karana,
    _compute_lagna_rashi,
    _compute_sunrise_sunset_local,
    _compute_tithi,
    _hindu_solar_month_from_sun_longitude,
)
from tithi_engine import (
    ALWAYS_REJECT_BASE,
    MASS_SHUNYA_RULES,
    NANDA_BASE,
    PAKSHA_RANDRA_BLOCKED_GATI,
    PURNA_BASE,
    TITHI_LAGNA_AVOID,
)
from yoga_engine import YOGA_RULES

STEP_MINUTES = 6
VARA_ENGLISH = {1: "Sunday", 2: "Monday", 3: "Tuesday", 4: "Wednesday", 5: "Thursday", 6: "Friday", 7: "Saturday"}
MIN_WINDOW_MINUTES = 24  # one gati
NAK_SPAN = 360.0 / 27.0


def _in_any(t: datetime.datetime, periods: list[tuple[datetime.datetime, datetime.datetime, str]]) -> str | None:
    for start, end, label in periods:
        if start <= t < end:
            return label
    return None


def _instant(utc_dt: datetime.datetime, local_dt: datetime.datetime, ctx: dict) -> tuple[list[str], list[str], list[str]]:
    blocks: list[str] = []
    cautions: list[str] = []
    bonuses: list[str] = []

    blocks.extend(label for start, end, label in ctx["kaal"] if start <= local_dt < end)

    sun, moon = astro_time.sun_moon(utc_dt)
    delta = (moon - sun) % 360.0
    tithi_1_30, tithi_name, paksha, base = _compute_tithi(delta)
    month = _hindu_solar_month_from_sun_longitude(sun)
    gati_tithi = ((delta % 12.0) / 12.0) * 60.0

    if ctx["holashtak_month"] and 8 <= tithi_1_30 <= 15:
        blocks.append("Holashtak")
    if base in ALWAYS_REJECT_BASE or tithi_1_30 in {1, 30}:
        blocks.append(f"{paksha} {tithi_name}")
    if (base in PURNA_BASE and gati_tithi >= 59.0) or (base in NANDA_BASE and gati_tithi < 1.0):
        blocks.append("Tithi gandanta")
    randra = PAKSHA_RANDRA_BLOCKED_GATI.get(base)
    if randra is not None and gati_tithi < randra:
        blocks.append("Paksha-randra")
    for rule_base, rule_paksha in MASS_SHUNYA_RULES.get(month, []):
        if base == rule_base and (rule_paksha is None or rule_paksha == paksha):
            blocks.append("Masa-shunya tithi")
            break

    nak_idx = int((moon % 360.0) / NAK_SPAN)
    nak_name = f1.NAKSHATRAS[nak_idx]
    gati_nak = ((moon % NAK_SPAN) / NAK_SPAN) * 60.0
    if nak_name in TITHI_NINDIT_NAKSHATRA.get(base, set()):
        blocks.append(f"{tithi_name} + {nak_name}")
    if nak_name in MASS_SHUNYA_NAKSHATRA.get(month, set()):
        blocks.append("Masa-shunya nakshatra")
    if nakshatra_gandanta(nak_name, gati_nak):
        blocks.append("Nakshatra gandanta")
    dhruvank = NAKSHATRA_VISH_GHATI_DHRUVANK_HOURS.get(nak_name)
    if dhruvank is not None:
        start_gati = dhruvank * _HOURS_TO_GATI_SCALE
        if start_gati <= gati_nak < start_gati + VISH_GHATI_WINDOW_GATI:
            blocks.append("Varjyam (vish ghati)")

    avoided = ctx["avoided_nakshatras"].get(nak_name)
    if avoided:
        blocks.append(avoided)
    sm = sr.sun_moon_yoga(sun, moon)
    if sm["ravi"]:
        bonuses.append("Ravi yoga")
    elif sm["aadal"] or sm["vidal"]:  # block for all work: S10-9
        blocks.append(f"{sm['name']} yoga")
    pushkar = sr.pushkar_yoga(ctx["vara"], base, nak_name)
    if pushkar:  # caution, not block or bonus: S10-10
        cautions.append(f"{pushkar} yoga")
    if sr.moon_panchak(moon):
        if sr.activity_matches(ctx["activity"], sr.MOON_PANCHAK_AVOID):
            blocks.append("Panchak")
        elif sr.activity_matches(ctx["activity"], ("travel", "journey", "trip")):
            cautions.append("Panchak (no travel towards south)")
    baan = ctx["baan"]
    if baan and sr.activity_matches(ctx["activity"], baan["keywords"]):
        when = baan["when"]
        edge = ctx["muhurta_span"]
        at_sandhya = local_dt < ctx["sunrise"] + edge or local_dt >= ctx["sunset"] - edge
        # dawn/dusk = first/last day muhurta; night ones never hit a daytime window (S9-4)
        if when in ("day", "day_and_night") or (when == "dawn_and_dusk" and at_sandhya):
            blocks.append(f"{baan['name']} panchak")

    moon_rashi = int((moon % 360.0) / 30.0) + 1
    if KHARAB_RASHI_BY_MONTH.get(month) == RASHI_NAMES[moon_rashi - 1]:
        cautions.append("Kharab rashi")

    yoga_angle = (sun + moon) % 360.0
    yoga_idx = int(yoga_angle / NAK_SPAN) + 1
    yoga = YOGA_RULES[yoga_idx]
    gati_yoga = ((yoga_angle % NAK_SPAN) / NAK_SPAN) * 60.0
    if yoga["always_reject"]:
        blocks.append(f"{yoga['name']} yoga")
    elif yoga["blocked_start_gati"] is not None and gati_yoga < yoga["blocked_start_gati"]:
        blocks.append(f"Start of {yoga['name']} yoga")
    elif yoga["nature"] in {"inauspicious", "highly_inauspicious"}:
        cautions.append(f"{yoga['name']} yoga")

    karana_idx, karana_name = _compute_karana(delta)
    karana = KARANA_RULES[karana_idx]
    if karana.get("badra"):
        gati_karana = ((delta % 6.0) / 6.0) * 30.0
        pos = badra_position(tithi_1_30, gati_karana, moon_rashi)
        if pos["in_mukh"]:
            blocks.append("Badra Mukh")
        elif pos["lok"] == "Mrityu":
            blocks.append("Badra (Mrityu lok)")
        else:
            cautions.append("Badra Puchh" if pos["in_puchh"] else f"Badra ({pos['lok']} lok)")
    elif karana["category"] == "fixed" and not any(k in ctx["activity"] for k in (karana["narrow_use"] or set())):
        blocks.append(f"{karana_name} karana")

    combo = sr.vara_tithi_nakshatra(ctx["vara"], base, nak_name)
    if combo:
        blocks.append(f"{VARA_ENGLISH[ctx['vara']]} + {tithi_name} + {nak_name}")
    kul_bonus, kul_caution = sr.kul_akul_effect(sr.kul_akul(ctx["vara"], base, moon), ctx["activity"])
    if kul_bonus:
        bonuses.append(kul_bonus)
    if kul_caution:
        cautions.append(kul_caution)

    jd = f1._utc_julian_day(utc_dt)
    lagna_idx, lagna_name, _notes = _compute_lagna_rashi(jd, ctx["latitude"], ctx["longitude"])
    if lagna_idx:
        lagna_avoid = TITHI_LAGNA_AVOID.get(base)
        if lagna_avoid and lagna_name in lagna_avoid:
            blocks.append(f"{lagna_name} lagna with {tithi_name}")
        moon_strong = 11 <= tithi_1_30 <= 20          # paksha-bali Moon: L4
        lb, lc, lbon = lagna_rules.evaluate(lagna_idx, lagna_rules.positions(jd), ctx["activity"], moon_strong)
        blocks.extend(lb)
        cautions.extend(lc)
        bonuses.extend(lbon)

    birth = ctx.get("birth")
    if birth:
        tara = evaluate_tara_bala(birth.get("nakshatra"), nak_name)
        if tara and not tara["tara_bala"]["favourable"]:
            blocks.append(f"Tara Bala ({tara['tara_bala']['tara_name']})")
        if birth.get("moon_rashi_1_12"):
            house = chandra_bala_house(int(birth["moon_rashi_1_12"]), moon_rashi)
            if house == CHANDRA_BALA_CHANDRASHTAMA:
                blocks.append("Chandrashtama")
            elif house in CHANDRA_BALA_WEAK:
                cautions.append("Weak Chandra Bala")

    muhurta = _in_any(local_dt, ctx["muhurtas"])
    if muhurta == "ashubh":
        cautions.append("Ashubh muhurta")
    elif muhurta == "shubh":
        bonuses.append("Shubh muhurta")

    hora = _in_any(local_dt, ctx["horas"])
    if ctx["planet"] and hora == ctx["planet"]:
        bonuses.append(f"{hora} hora")

    return blocks, cautions, bonuses


def find_windows(
    date_value: datetime.date,
    latitude: float,
    longitude: float,
    tz_offset_hours: float,
    activity: str | None = None,
    birth: dict | None = None,
    max_windows: int = 3,
    step_minutes: int = STEP_MINUTES,
) -> dict:
    activity_text = (activity or "general").strip().lower()
    sunrise, sunset, _notes = _compute_sunrise_sunset_local(date_value, latitude, longitude, tz_offset_hours)
    next_rise, _s, _n = _compute_sunrise_sunset_local(date_value + datetime.timedelta(days=1), latitude, longitude, tz_offset_hours)
    if sunrise is None or sunset is None:
        return {"windows": [], "notes": ["sunrise/sunset unavailable at this latitude"]}
    sunrise = sunrise.replace(tzinfo=None)
    sunset = sunset.replace(tzinfo=None)
    next_rise = next_rise.replace(tzinfo=None) if next_rise else None
    vara = astro_time.vara_for_date(date_value)

    periods = kaal_engine.day_periods(vara, sunrise, sunset, next_rise)
    kaal = [
        (datetime.datetime.fromisoformat(periods[k]["start"]), datetime.datetime.fromisoformat(periods[k]["end"]), label)
        for k, label in (("rahu_kaal", "Rahu Kaal"), ("yamaganda", "Yamaganda"), ("gulika", "Gulika"),
                         ("kulik", "Kulik"), ("kaal_vela", "Kaal Vela"), ("yamghant", "Yamghant"),
                         ("kantak", "Kantak"))
    ]
    kaal += [
        (datetime.datetime.fromisoformat(d["start"]), datetime.datetime.fromisoformat(d["end"]), "Dur Muhurtam")
        for d in periods["dur_muhurtam"] if d["part"] == "day"
    ]
    muhurtas = [
        (datetime.datetime.fromisoformat(m["start"]), datetime.datetime.fromisoformat(m["end"]), m["nature"])
        for m in kaal_engine.muhurtas(sunrise, sunset, None)
    ]
    horas = [
        (datetime.datetime.fromisoformat(h["start"]), datetime.datetime.fromisoformat(h["end"]), h["planet"])
        for h in kaal_engine.horas(vara, sunrise, sunset, None)
    ]
    planet = _recommended_planet_for_activity(activity_text)
    rise_utc = astro_time.to_utc(sunrise, tz_offset_hours)
    sun_rise, _moon_rise = astro_time.sun_moon(rise_utc)
    ctx = {
        "vara": vara, "sunrise": sunrise, "sunset": sunset, "muhurta_span": (sunset - sunrise) / 15,
        "holashtak_month": astro_time.lunar_month(rise_utc)["amanta"] == "Phalguna",
        "avoided_nakshatras": sr.avoided_nakshatras(date_value),
        "baan": sr.baan_panchak(sun_rise, vara),
        "kaal": kaal, "muhurtas": muhurtas, "horas": horas, "planet": planet, "activity": activity_text,
        "latitude": latitude, "longitude": longitude, "birth": birth,
    }

    step = datetime.timedelta(minutes=step_minutes)
    samples: list[dict] = []
    t = sunrise
    while t < sunset:
        utc = astro_time.to_utc(t, tz_offset_hours)
        blocks, cautions, bonuses = _instant(utc, t, ctx)
        samples.append({"t": t, "blocks": blocks, "cautions": cautions, "bonuses": bonuses})
        t += step

    # Merge consecutive unblocked samples with the same clean/caution status.
    windows: list[dict] = []
    current: dict | None = None
    for s in samples:
        status = None if s["blocks"] else ("good" if not s["cautions"] else "caution")
        if current and status == current["status"]:
            current["end"] = s["t"] + step
            current["samples"].append(s)
            continue
        if current:
            windows.append(current)
        current = {"status": status, "start": s["t"], "end": s["t"] + step, "samples": [s]} if status else None
    if current:
        windows.append(current)

    results: list[dict] = []
    for w in windows:
        end = min(w["end"], sunset)
        minutes = int((end - w["start"]).total_seconds() // 60)
        if minutes < MIN_WINDOW_MINUTES:
            continue
        n = len(w["samples"])
        hora_hits = sum(1 for s in w["samples"] if any(b.endswith(" hora") for b in s["bonuses"]))
        shubh_hits = sum(1 for s in w["samples"] if "Shubh muhurta" in s["bonuses"])
        extra = sum(len([b for b in s["bonuses"] if not b.endswith(" hora") and b != "Shubh muhurta"]) for s in w["samples"])
        cautions = sorted({c for s in w["samples"] for c in s["cautions"]})
        good_points = sorted({b for s in w["samples"] for b in s["bonuses"]})
        score = ((80 if w["status"] == "good" else 55) + 10 * hora_hits / n + 10 * shubh_hits / n
                 + min(10, 2 * extra / n) + min(10, minutes / 12))
        results.append({
            "start": w["start"].isoformat(timespec="minutes"),
            "end": end.isoformat(timespec="minutes"),
            "minutes": minutes,
            "quality": "Best" if w["status"] == "good" and (hora_hits or shubh_hits) else ("Good" if w["status"] == "good" else "Use with care"),
            "score": round(score, 1),
            "good_points": good_points,
            "cautions": cautions,
        })
    results.sort(key=lambda r: r["score"], reverse=True)

    blocked_labels = sorted({b for s in samples for b in s["blocks"]})
    return {
        "date": date_value.isoformat(),
        "sunrise": sunrise.isoformat(timespec="minutes"),
        "sunset": sunset.isoformat(timespec="minutes"),
        "recommended_hora_planet": planet,
        "windows": results[:max_windows],
        "avoided_today": blocked_labels,
        "notes": [
            f"daytime checked every {step_minutes} minutes; windows shorter than {MIN_WINDOW_MINUTES} minutes are dropped",
        ],
    }
