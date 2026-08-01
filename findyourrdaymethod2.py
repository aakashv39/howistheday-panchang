import datetime
from typing import Optional

import findyourrdaymethod1 as f1


def calculate_prediction_method2(
    birth_date: object,
    birth_nakshatra: str,
    place: str,
    today_date: object,
    use_birth_nak: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> str:
    """Alternative 'Method 2' prediction.

    Uses helpers from `findyourrdaymethod1` and a slightly different
    numeric combination to produce a 1-9 result and interpretation.
    Signature mirrors `calculate_prediction` for easy swapping.
    """
    birth_dt = f1._to_datetime(birth_date)
    today_dt = f1._to_datetime(today_date) or datetime.datetime.now()

    if longitude is None:
        longitude = 0.0

    if use_birth_nak == "No":
        if birth_dt is None:
            return "Method2: Please provide a valid Date of Birth when DOB mode is selected."
        birth_date_value = birth_dt.date()
        birth_nak = f1.birth_nakshatra_from_dob(birth_date_value, longitude)
        birth_source = f"DOB -> {birth_nak}"
    else:
        birth_nak = birth_nakshatra
        birth_source = f"Selected birth nakshatra: {birth_nak}"

    current_moon = f1.current_moon_nakshatra(today_dt, longitude)
    tithi_choice = f1.current_tithi(today_dt, longitude)
    tithi_num = f1.parse_tithi_option(tithi_choice)
    nak_count = f1.nakshatra_count(birth_nak, current_moon)
    day_num = f1.day_number_from_date(today_dt.date())

    # incorporate sun-moon separation as an extra numeric factor
    utc_dt = f1._local_to_utc(today_dt, longitude)
    jd_ut = f1._utc_julian_day(utc_dt)
    sun_moon_angle = f1._sun_moon_diff(jd_ut, topo=False, latitude=latitude or 0.0, longitude=longitude or 0.0)

    # Method2 formula: different weighting and a bucketed sun-moon term
    bucket = int(sun_moon_angle // 45)  # coarse bucket (0..7)
    raw_total = (nak_count * 2) + (day_num * 3) + tithi_num + bucket
    remainder = raw_total % 9
    if remainder == 0:
        remainder = 9

    interpretation = f1.RESULTS.get(remainder, "No interpretation available.")

    return (
        f"Method: Method2 (alternative algorithm)\n"
        f"Birth input: {birth_source}\n"
        f"Current place: {place}\n"
        f"Longitude: {longitude}\n"
        f"Today's Moon Nakshatra: {current_moon}\n"
        f"Today's Tithi: {tithi_choice}\n"
        f"Sun-Moon angle: {sun_moon_angle:.2f}\u00b0 (bucket={bucket})\n"
        f"Computed raw total: {raw_total}\n"
        f"Result number: {remainder}\n"
        f"Interpretation: {interpretation}\n\n"
        f"Details:\n"
        f"- Nakshatra count from birth NK to today Moon NK: {nak_count}\n"
        f"- Weekday number (Sunday=1): {day_num}\n"
        f"- Tithi number: {tithi_num}\n"
        f"- Sun-Moon bucket (45° per bucket): {bucket}\n"
        f"- Final remainder (1-9): {remainder}"
    )


if __name__ == "__main__":
    # quick manual test
    print(
        calculate_prediction_method2(
            "1990-01-01",
            "Ashwini",
            "Mumbai",
            datetime.datetime(2026, 7, 29, 12, 0),
            "Yes",
            latitude=19.0760,
            longitude=72.8777,
        )
    )
