import datetime
from typing import Optional

import findyourrdaymethod1 as f1


def calculate_prediction_method2(
    birth_date: object,
    birth_nakshatra: str,
    birth_place: Optional[str],
    place: str,
    today_date: object,
    use_birth_nak: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> dict:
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
            return {"result": "Method2: Please provide a valid Date of Birth when DOB mode is selected.", "details": None}
        if not f1._has_explicit_time_input(birth_date, birth_dt):
            return {"result": "Method2: Please provide Date of Birth with time when DOB mode is selected.", "details": None}
        birth_place_text = (birth_place or "").strip()
        if not birth_place_text:
            return {"result": "Method2: Please provide Birth Place when DOB mode is selected.", "details": None}

        _, birth_lon = f1._get_location(birth_place_text)
        birth_nak = f1.birth_nakshatra_from_birth_datetime(birth_dt, birth_lon)
        birth_source = f"DOB+Time+BirthPlace ({birth_place_text}) -> {birth_nak}"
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

    return {
        "result": interpretation,
        "details": {
            "birth_source": birth_source,
            "birth_nakshatra": birth_nak,
            "current_place": place,
            "longitude": longitude,
            "current_moon_nakshatra": current_moon,
            "today_tithi": tithi_choice,
            "sun_moon_angle": round(sun_moon_angle, 2),
            "sun_moon_bucket": bucket,
            "nakshatra_count": nak_count,
            "weekday_number": day_num,
            "tithi_number": tithi_num,
            "raw_total": raw_total,
            "result_number": remainder,
        },
    }


if __name__ == "__main__":
    # quick manual test
    print(
        calculate_prediction_method2(
            "1990-01-01",
            "Ashwini",
            "Mumbai",
            "Mumbai",
            datetime.datetime(2026, 7, 29, 12, 0),
            "Yes",
            latitude=19.0760,
            longitude=72.8777,
        )
    )
