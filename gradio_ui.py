import json
import os
from datetime import datetime
import time
import urllib.request
import urllib.parse
import urllib.error

import gradio as gr
import requests

import findyourrdaymethod1 as f1
from occasions import ACTIVITY_CATEGORIES

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:7860")

_GEOCODE_CACHE: dict[str, tuple[float, float]] = {}
_LAST_GEOCODE_TS = 0.0
_MIN_GEOCODE_INTERVAL_SEC = 1.1


def _geocode_open_meteo(place_name: str) -> tuple[float | None, float | None]:
    """Fallback geocoder using Open-Meteo's free geocoding API."""
    params = urllib.parse.urlencode({
        "name": place_name.strip(),
        "count": 1,
        "language": "en",
        "format": "json",
    })
    url = f"https://geocoding-api.open-meteo.com/v1/search?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "PanchangApp/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read())
    except Exception:
        return None, None

    results = data.get("results") or []
    if not results:
        return None, None

    best = results[0]
    lat = round(float(best["latitude"]), 6)
    lon = round(float(best["longitude"]), 6)
    return lat, lon


def geocode_place(place_name: str) -> tuple[float | None, float | None, str]:
    """Return (latitude, longitude, status_message) for a place string.
    Uses Nominatim with Open-Meteo fallback.
    """
    if not place_name or not place_name.strip():
        return None, None, "⚠ Enter a place name first"

    query = place_name.strip().lower()
    if query in _GEOCODE_CACHE:
        lat, lon = _GEOCODE_CACHE[query]
        return lat, lon, f"✅ {place_name}: Lat {lat}, Lon {lon}"

    global _LAST_GEOCODE_TS
    now = time.time()
    elapsed = now - _LAST_GEOCODE_TS
    if elapsed < _MIN_GEOCODE_INTERVAL_SEC:
        wait_sec = _MIN_GEOCODE_INTERVAL_SEC - elapsed
        time.sleep(wait_sec)

    params = urllib.parse.urlencode({
        "q": place_name.strip(),
        "format": "json",
        "limit": 1,
        "addressdetails": 0,
    })
    url = f"https://nominatim.openstreetmap.org/search?{params}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "PanchangApp/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read())
        _LAST_GEOCODE_TS = time.time()
    except urllib.error.HTTPError as exc:
        if exc.code in {403, 429}:
            lat, lon = _geocode_open_meteo(place_name)
            if lat is not None:
                _GEOCODE_CACHE[query] = (lat, lon)
                return lat, lon, f"✅ {place_name}: Lat {lat}, Lon {lon} (Open-Meteo)"
            if exc.code == 429:
                return None, None, "❌ Geocoding rate limit. Try again in a few seconds."
            return None, None, "❌ Geocoding blocked (403). Enter lat/lon manually."
        return None, None, f"❌ HTTP error: {exc}"
    except Exception as exc:
        return None, None, f"❌ Error: {exc}"

    if not data:
        return None, None, f"❌ Place not found: {place_name!r}"

    lat = round(float(data[0]["lat"]), 6)
    lon = round(float(data[0]["lon"]), 6)
    _GEOCODE_CACHE[query] = (lat, lon)
    return lat, lon, f"✅ {place_name}: Lat {lat}, Lon {lon}"


def lookup_current_place(place_name: str) -> tuple[float, float, str]:
    """Geocode current place and return (lat, lon, status)."""
    lat, lon, status = geocode_place(place_name)
    if lat is None:
        return 0.0, 0.0, status
    return lat, lon, status


def _make_payload(birth_date, birth_nakshatra, birth_place, place, lat, lon, today_date, use_birth_nak):
    # ensure ISO datetime strings
    def to_iso(val):
        if val is None:
            return None
        if isinstance(val, datetime):
            return val.isoformat()
        return str(val)

    return {
        "birth_date": to_iso(birth_date),
        "birth_nakshatra": birth_nakshatra or None,
        "birth_place": birth_place or None,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "today_date": to_iso(today_date),
        "use_birth_nak": use_birth_nak or "Yes",
    }


def call_api(path, payload):
    url = API_BASE + path
    try:
        resp = requests.post(url, json=payload, timeout=10)
        try:
            return json.dumps(resp.json(), indent=2, ensure_ascii=False)
        except Exception:
            return f"HTTP {resp.status_code}: {resp.text}"
    except Exception as e:
        return f"Error calling {url}: {e}"


_WEEKDAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def _explain_numerology_details(details: dict) -> str:
    weekday_name = _WEEKDAY_NAMES[details["weekday_number"] - 1]
    lines = [
        f"Today is {weekday_name}, Moon is in {details['current_moon_nakshatra']} nakshatra, Tithi: {details['today_tithi']}.",
        f"Nakshatra count from birth nakshatra to today's Moon nakshatra: {details['nakshatra_count']}.",
    ]
    if "sun_moon_angle" in details:
        lines.append(f"Sun-Moon angle: {details['sun_moon_angle']} degrees (bucket {details['sun_moon_bucket']}).")
    lines.append(f"Calculation total {details['raw_total']} reduces to result number {details['result_number']}.")
    lines.append(f"Birth reference used: {details['birth_source']}.")
    return "\n".join(lines)


def _explain_navtara_details(details: dict) -> str:
    return "\n".join(
        [
            f"Today is Moon in {details['current_moon_nakshatra']} nakshatra ({details['current_moon_nakshatra_star_lord']}), Tithi: {details['today_tithi']}.",
            f"Navtara position {details['navtara_position']} of 9 (cycle {details['cycle']} of 3): "
            f"{details['tara_name']} ({details['tara_hindi_name']}) - {details['tara_nature']}.",
            f"Birth reference used: {details['birth_source']} ({details['birth_nakshatra_star_lord']}).",
        ]
    )


def call_api_with_explanation(path, payload, explain_fn):
    # For endpoints that return {"result": ..., "details": ...}: the UI shows
    # the short result plus a human-readable explanation built from details,
    # rather than the raw details JSON.
    url = API_BASE + path
    try:
        resp = requests.post(url, json=payload, timeout=10)
        try:
            data = resp.json()
        except Exception:
            return f"HTTP {resp.status_code}: {resp.text}"
        result = data.get("result", "(no result field returned)")
        details = data.get("details")
        if not details:
            return result
        try:
            explanation = explain_fn(details)
        except Exception:
            explanation = ""
        return f"{result}\n\n{explanation}" if explanation else result
    except Exception as e:
        return f"Error calling {url}: {e}"


def run_day_predictions(birth_date, birth_nakshatra, birth_place, place, lat, lon, today_date, use_birth_nak):
    if use_birth_nak == "No":
        if not str(birth_date or "").strip():
            msg = "Date of Birth is required when birth nakshatra is set to No."
            return msg, msg, msg
        if not str(birth_place or "").strip():
            msg = "Birth Place is required when birth nakshatra is set to No."
            return msg, msg, msg

    payload = _make_payload(birth_date, birth_nakshatra, birth_place, place, lat, lon, today_date, use_birth_nak)
    result1 = call_api_with_explanation("/api/panchang", payload, _explain_numerology_details)
    result2 = call_api_with_explanation("/api/panchang/method2", payload, _explain_numerology_details)
    result3 = call_api_with_explanation("/api/panchang/method3", payload, _explain_navtara_details)
    return result1, result2, result3


def run_panchang_snapshot(place, lat, lon, datetime_local, timezone_offset_hours, mode, use_now):
    dt = datetime.now().isoformat() if use_now else datetime_local
    payload = {
        "datetime_local": dt,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "mode": mode,
    }
    return call_api("/api/muhurat/panchang-snapshot", payload)


def run_tithi_evaluate(place, lat, lon, datetime_local, timezone_offset_hours, activity, mode, use_now):
    dt = datetime.now().isoformat() if use_now else datetime_local
    payload = {
        "datetime_local": dt,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "activity": activity or "general",
        "mode": mode,
    }
    return call_api("/api/muhurat/tithi-evaluate", payload)


def run_nakshatra_evaluate(place, lat, lon, datetime_local, timezone_offset_hours, activity, mode, use_now):
    dt = datetime.now().isoformat() if use_now else datetime_local
    payload = {
        "datetime_local": dt,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "activity": activity or "general",
        "mode": mode,
    }
    return call_api("/api/muhurat/nakshatra-evaluate", payload)


def run_vara_evaluate(place, lat, lon, datetime_local, timezone_offset_hours, activity, mode, use_now):
    dt = datetime.now().isoformat() if use_now else datetime_local
    payload = {
        "datetime_local": dt,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "activity": activity or "general",
        "mode": mode,
    }
    return call_api("/api/muhurat/vara-evaluate", payload)


def run_yoga_evaluate(place, lat, lon, datetime_local, timezone_offset_hours, activity, mode, use_now):
    dt = datetime.now().isoformat() if use_now else datetime_local
    payload = {
        "datetime_local": dt,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "activity": activity or "general",
        "mode": mode,
    }
    return call_api("/api/muhurat/yoga-evaluate", payload)


def run_karana_evaluate(place, lat, lon, datetime_local, timezone_offset_hours, activity, mode, use_now):
    dt = datetime.now().isoformat() if use_now else datetime_local
    payload = {
        "datetime_local": dt,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "activity": activity or "general",
        "mode": mode,
    }
    return call_api("/api/muhurat/karana-evaluate", payload)


def run_hora_evaluate(place, lat, lon, datetime_local, timezone_offset_hours, activity, use_now):
    dt = datetime.now().isoformat() if use_now else datetime_local
    payload = {
        "datetime_local": dt,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "activity": activity or "general",
    }
    return call_api("/api/muhurat/hora-evaluate", payload)


def run_activity_evaluate(place, lat, lon, datetime_local, timezone_offset_hours, activity, mode, strict_mode, use_now):
    dt = datetime.now().isoformat() if use_now else datetime_local
    payload = {
        "datetime_local": dt,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "activity": activity or "general",
        "mode": mode,
        "strict_mode": strict_mode,
    }
    return call_api("/api/muhurat/activity-evaluate", payload)


def get_now() -> str:
    return datetime.now().isoformat()


_GRADE_STYLES = {
    "Excellent": "background:#d4edda;color:#155724;",
    "Good": "background:#d1ecf1;color:#0c5460;",
    "Fair": "background:#fff3cd;color:#856404;",
    "Avoid": "background:#f8d7da;color:#721c24;",
}


def _format_muhurat_search_results_html(data: dict) -> str:
    if "results" not in data:
        detail = data.get("detail")
        if detail is None and isinstance(data.get("error"), dict):
            detail = data["error"].get("message")
        detail = detail or json.dumps(data, ensure_ascii=False)
        return f'<div style="color:#b00020;padding:10px;">Error: {detail}</div>'

    results = data.get("results", [])
    date_range = data.get("date_range", {})
    header = (
        f'<div style="margin-bottom:12px;font-size:14px;">'
        f'Activity: <strong>{data.get("activity", "")}</strong> &nbsp;|&nbsp; '
        f'Range: {date_range.get("from", "?")} to {date_range.get("to", "?")} '
        f'({date_range.get("days_scanned", "?")} days scanned) &nbsp;|&nbsp; '
        f'Showing top {len(results)}</div>'
    )

    if not results:
        return header + '<div style="padding:10px;">No auspicious dates found in this range for the selected activity.</div>'

    cards = []
    for r in results:
        badge_style = _GRADE_STYLES.get(r.get("grade"), "background:#eee;color:#333;")
        tags = r.get("tags") or {}
        tag_html = " ".join(
            f'<span style="background:#f0f0f0;border-radius:4px;padding:2px 8px;margin-right:4px;font-size:12px;">{value}</span>'
            for value in (
                tags.get("vara_name"),
                tags.get("tithi_name"),
                tags.get("nakshatra_name"),
                tags.get("yoga_name"),
                tags.get("karana_name"),
            )
            if value
        )
        reasons_html = "".join(f"<li>{reason}</li>" for reason in r.get("reasons", []))

        tara_html = ""
        tara = r.get("tara_bala")
        if tara:
            state = "favourable" if tara.get("favourable") else "unfavourable"
            tara_html = (
                f'<div style="margin-top:6px;font-size:13px;">'
                f'Tara Bala: <strong>{tara.get("tara_name")}</strong> ({state})</div>'
            )

        cards.append(
            f"""
            <div style="border:1px solid #ddd;border-radius:8px;padding:12px;margin-bottom:10px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <strong style="font-size:16px;">{r.get('date')} &mdash; {r.get('weekday_name')}</strong>
                    <span style="{badge_style}padding:3px 10px;border-radius:12px;font-size:12px;">
                        {r.get('grade')} ({r.get('score')})
                    </span>
                </div>
                <div style="margin-top:6px;">{tag_html}</div>
                <ul style="margin-top:8px;padding-left:18px;font-size:13px;">{reasons_html}</ul>
                {tara_html}
                <div style="margin-top:6px;font-size:12px;color:#666;">
                    Sunrise: {r.get('sunrise_local') or '-'} &nbsp;|&nbsp; Sunset: {r.get('sunset_local') or '-'}
                </div>
            </div>
            """
        )

    return header + "".join(cards)


def update_subcategory_choices(category):
    if not category or category not in ACTIVITY_CATEGORIES:
        return gr.update(choices=[("(none)", "(none)")], value="(none)")
    subcats = ACTIVITY_CATEGORIES[category]["subcategories"]
    choices = [("(none)", "(none)")] + [(label, sub_id) for sub_id, label in subcats.items()]
    return gr.update(choices=choices, value="(none)")


def run_muhurat_search(category, subcategory, custom_activity_description, date_from, date_to, place, lat, lon, timezone_offset_hours, birth_nakshatra, max_results):
    category_value = category if category and category != "(none)" else None
    subcategory_value = subcategory if subcategory and subcategory != "(none)" else None
    birth_nak_value = birth_nakshatra if birth_nakshatra and birth_nakshatra != "(skip)" else None

    payload = {
        "category": category_value,
        "subcategory": subcategory_value,
        "custom_activity_description": custom_activity_description or None,
        "date_from": date_from,
        "date_to": date_to,
        "place": place or "",
        "latitude": lat,
        "longitude": lon,
        "timezone_offset_hours": timezone_offset_hours,
        "birth_nakshatra": birth_nak_value,
        "max_results": int(max_results) if max_results else 10,
    }
    url = API_BASE + "/api/muhurat/search"
    try:
        resp = requests.post(url, json=payload, timeout=60)
        try:
            data = resp.json()
        except Exception:
            return f'<div style="color:#b00020;padding:10px;">HTTP {resp.status_code}: {resp.text}</div>'
        return _format_muhurat_search_results_html(data)
    except Exception as e:
        return f'<div style="color:#b00020;padding:10px;">Error calling {url}: {e}</div>'


def build_ui():
    with gr.Blocks(title="Panchang Method Tester") as demo:
        gr.Markdown("# Panchang API Tester — Methods + Panchang Snapshot")
        with gr.Tabs():
            with gr.TabItem("Day Prediction"):
                gr.Markdown("### Personal day prediction — runs Method 1, Method 2, and Navtara Chakra together")
                know_birth_nak = gr.Radio(
                    choices=["Yes", "No"],
                    value="Yes",
                    label="Do you know your birth nakshatra?",
                )
                birth_nak = gr.Dropdown(choices=f1.NAKSHATRAS, label="Birth Nakshatra", value=f1.NAKSHATRAS[0], visible=True)
                birth_date = gr.DateTime(label="Birth Date (DOB)", type="string", include_time=True, visible=False)
                birth_place = gr.Textbox(label="Birth Place", placeholder="Birth location for accurate calculation", visible=False)

                with gr.Row():
                    place = gr.Textbox(label="Current Place", scale=3, placeholder="e.g. Mumbai, India | London, UK")
                    lookup_btn = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat = gr.Number(value=19.0760, label="Current Latitude")
                    lon = gr.Number(value=72.8777, label="Current Longitude")

                today_date = gr.DateTime(value="now", label="Today (date/time)", type="string", include_time=True)
                run_all = gr.Button("Run All 3", variant="primary")

                with gr.Row():
                    output1 = gr.Textbox(label="Method 1 Result", lines=9)
                    output2 = gr.Textbox(label="Method 2 Result", lines=9)
                    output3 = gr.Textbox(label="Navtara Chakra Result", lines=9)

                def update_visibility(know):
                    return (
                        gr.update(visible=know == "Yes"),
                        gr.update(visible=know == "No"),
                        gr.update(visible=know == "No"),
                    )

                know_birth_nak.change(
                    update_visibility,
                    inputs=[know_birth_nak],
                    outputs=[birth_nak, birth_date, birth_place],
                )

                lookup_btn.click(
                    lookup_current_place,
                    inputs=[place],
                    outputs=[lat, lon, geo_status],
                )

                place.submit(
                    lookup_current_place,
                    inputs=[place],
                    outputs=[lat, lon, geo_status],
                )

                run_all.click(
                    run_day_predictions,
                    inputs=[birth_date, birth_nak, birth_place, place, lat, lon, today_date, know_birth_nak],
                    outputs=[output1, output2, output3],
                )

            with gr.TabItem("Panchang Snapshot"):
                gr.Markdown("### Compute Panchang for any day/time and location")

                with gr.Row():
                    place4 = gr.Textbox(label="Place", scale=3, placeholder="e.g. Jaipur, India")
                    lookup_btn4 = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status4 = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat4 = gr.Number(value=19.0760, label="Latitude")
                    lon4 = gr.Number(value=72.8777, label="Longitude")

                with gr.Row():
                    datetime4 = gr.Textbox(value=datetime.now().isoformat(), label="Local Date/Time", scale=4)
                    now_btn4 = gr.Button("🕐 Now", variant="secondary", scale=1)

                with gr.Row():
                    tz4 = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")
                    mode4 = gr.Radio(
                        choices=["exact_time", "sunrise_tithi"],
                        value="exact_time",
                        label="Calculation Mode",
                    )

                use_now4 = gr.Checkbox(value=True, label="⏰ Always use current time when running")
                run4 = gr.Button("Run Panchang Snapshot", variant="primary")
                output4 = gr.Textbox(label="Response", lines=22)

                lookup_btn4.click(
                    lookup_current_place,
                    inputs=[place4],
                    outputs=[lat4, lon4, geo_status4],
                )

                place4.submit(
                    lookup_current_place,
                    inputs=[place4],
                    outputs=[lat4, lon4, geo_status4],
                )

                now_btn4.click(get_now, outputs=[datetime4])

                run4.click(
                    run_panchang_snapshot,
                    inputs=[place4, lat4, lon4, datetime4, tz4, mode4, use_now4],
                    outputs=[output4],
                )

            with gr.TabItem("Tithi Evaluate"):
                gr.Markdown("### Evaluate tithi rejection rules for muhurat")

                with gr.Row():
                    place5 = gr.Textbox(label="Place", scale=3, placeholder="e.g. Varanasi, India")
                    lookup_btn5 = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status5 = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat5 = gr.Number(value=25.3176, label="Latitude")
                    lon5 = gr.Number(value=82.9739, label="Longitude")

                with gr.Row():
                    datetime5 = gr.Textbox(value=datetime.now().isoformat(), label="Local Date/Time", scale=4)
                    now_btn5 = gr.Button("🕐 Now", variant="secondary", scale=1)

                with gr.Row():
                    tz5 = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")
                    activity5 = gr.Textbox(value="general", label="Activity (general, marriage, travel, education)")

                mode5 = gr.Radio(
                    choices=["sunrise_tithi", "exact_time"],
                    value="sunrise_tithi",
                    label="Evaluation Mode",
                )
                use_now5 = gr.Checkbox(value=True, label="⏰ Always use current time when running")
                run5 = gr.Button("Run Tithi Evaluate", variant="primary")
                output5 = gr.Textbox(label="Response", lines=24)

                lookup_btn5.click(
                    lookup_current_place,
                    inputs=[place5],
                    outputs=[lat5, lon5, geo_status5],
                )

                place5.submit(
                    lookup_current_place,
                    inputs=[place5],
                    outputs=[lat5, lon5, geo_status5],
                )

                now_btn5.click(get_now, outputs=[datetime5])

                run5.click(
                    run_tithi_evaluate,
                    inputs=[place5, lat5, lon5, datetime5, tz5, activity5, mode5, use_now5],
                    outputs=[output5],
                )

            with gr.TabItem("Nakshatra Evaluate"):
                gr.Markdown("### Evaluate nakshatra guidance for muhurat")

                with gr.Row():
                    place6 = gr.Textbox(label="Place", scale=3, placeholder="e.g. Chennai, India")
                    lookup_btn6 = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status6 = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat6 = gr.Number(value=13.0827, label="Latitude")
                    lon6 = gr.Number(value=80.2707, label="Longitude")

                with gr.Row():
                    datetime6 = gr.Textbox(value=datetime.now().isoformat(), label="Local Date/Time", scale=4)
                    now_btn6 = gr.Button("🕐 Now", variant="secondary", scale=1)

                with gr.Row():
                    tz6 = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")
                    activity6 = gr.Textbox(value="general", label="Activity")

                mode6 = gr.Radio(
                    choices=["sunrise_tithi", "exact_time"],
                    value="sunrise_tithi",
                    label="Evaluation Mode",
                )
                use_now6 = gr.Checkbox(value=True, label="⏰ Always use current time when running")
                run6 = gr.Button("Run Nakshatra Evaluate", variant="primary")
                output6 = gr.Textbox(label="Response", lines=24)

                lookup_btn6.click(
                    lookup_current_place,
                    inputs=[place6],
                    outputs=[lat6, lon6, geo_status6],
                )

                place6.submit(
                    lookup_current_place,
                    inputs=[place6],
                    outputs=[lat6, lon6, geo_status6],
                )

                now_btn6.click(get_now, outputs=[datetime6])

                run6.click(
                    run_nakshatra_evaluate,
                    inputs=[place6, lat6, lon6, datetime6, tz6, activity6, mode6, use_now6],
                    outputs=[output6],
                )

            with gr.TabItem("Vara Evaluate"):
                gr.Markdown("### Evaluate vara guidance for muhurat")

                with gr.Row():
                    place7 = gr.Textbox(label="Place", scale=3, placeholder="e.g. Kolkata, India")
                    lookup_btn7 = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status7 = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat7 = gr.Number(value=22.5726, label="Latitude")
                    lon7 = gr.Number(value=88.3639, label="Longitude")

                with gr.Row():
                    datetime7 = gr.Textbox(value=datetime.now().isoformat(), label="Local Date/Time", scale=4)
                    now_btn7 = gr.Button("🕐 Now", variant="secondary", scale=1)

                with gr.Row():
                    tz7 = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")
                    activity7 = gr.Textbox(value="general", label="Activity")

                mode7 = gr.Radio(
                    choices=["sunrise_tithi", "exact_time"],
                    value="sunrise_tithi",
                    label="Evaluation Mode",
                )
                use_now7 = gr.Checkbox(value=True, label="⏰ Always use current time when running")
                run7 = gr.Button("Run Vara Evaluate", variant="primary")
                output7 = gr.Textbox(label="Response", lines=24)

                lookup_btn7.click(
                    lookup_current_place,
                    inputs=[place7],
                    outputs=[lat7, lon7, geo_status7],
                )

                place7.submit(
                    lookup_current_place,
                    inputs=[place7],
                    outputs=[lat7, lon7, geo_status7],
                )

                now_btn7.click(get_now, outputs=[datetime7])

                run7.click(
                    run_vara_evaluate,
                    inputs=[place7, lat7, lon7, datetime7, tz7, activity7, mode7, use_now7],
                    outputs=[output7],
                )

            with gr.TabItem("Yoga Evaluate"):
                gr.Markdown("### Evaluate yoga guidance for muhurat")

                with gr.Row():
                    place9 = gr.Textbox(label="Place", scale=3, placeholder="e.g. Mumbai, India")
                    lookup_btn9 = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status9 = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat9 = gr.Number(value=19.0760, label="Latitude")
                    lon9 = gr.Number(value=72.8777, label="Longitude")

                with gr.Row():
                    datetime9 = gr.Textbox(value=datetime.now().isoformat(), label="Local Date/Time", scale=4)
                    now_btn9 = gr.Button("🕐 Now", variant="secondary", scale=1)

                with gr.Row():
                    tz9 = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")
                    activity9 = gr.Textbox(value="general", label="Activity")

                mode9 = gr.Radio(
                    choices=["sunrise_tithi", "exact_time"],
                    value="sunrise_tithi",
                    label="Evaluation Mode",
                )
                use_now9 = gr.Checkbox(value=True, label="⏰ Always use current time when running")
                run9 = gr.Button("Run Yoga Evaluate", variant="primary")
                output9 = gr.Textbox(label="Response", lines=24)

                lookup_btn9.click(
                    lookup_current_place,
                    inputs=[place9],
                    outputs=[lat9, lon9, geo_status9],
                )

                place9.submit(
                    lookup_current_place,
                    inputs=[place9],
                    outputs=[lat9, lon9, geo_status9],
                )

                now_btn9.click(get_now, outputs=[datetime9])

                run9.click(
                    run_yoga_evaluate,
                    inputs=[place9, lat9, lon9, datetime9, tz9, activity9, mode9, use_now9],
                    outputs=[output9],
                )

            with gr.TabItem("Karana Evaluate"):
                gr.Markdown("### Evaluate karana guidance for muhurat")

                with gr.Row():
                    place10 = gr.Textbox(label="Place", scale=3, placeholder="e.g. Pune, India")
                    lookup_btn10 = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status10 = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat10 = gr.Number(value=18.5204, label="Latitude")
                    lon10 = gr.Number(value=73.8567, label="Longitude")

                with gr.Row():
                    datetime10 = gr.Textbox(value=datetime.now().isoformat(), label="Local Date/Time", scale=4)
                    now_btn10 = gr.Button("🕐 Now", variant="secondary", scale=1)

                with gr.Row():
                    tz10 = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")
                    activity10 = gr.Textbox(value="general", label="Activity")

                mode10 = gr.Radio(
                    choices=["sunrise_tithi", "exact_time"],
                    value="sunrise_tithi",
                    label="Evaluation Mode",
                )
                use_now10 = gr.Checkbox(value=True, label="⏰ Always use current time when running")
                run10 = gr.Button("Run Karana Evaluate", variant="primary")
                output10 = gr.Textbox(label="Response", lines=24)

                lookup_btn10.click(
                    lookup_current_place,
                    inputs=[place10],
                    outputs=[lat10, lon10, geo_status10],
                )

                place10.submit(
                    lookup_current_place,
                    inputs=[place10],
                    outputs=[lat10, lon10, geo_status10],
                )

                now_btn10.click(get_now, outputs=[datetime10])

                run10.click(
                    run_karana_evaluate,
                    inputs=[place10, lat10, lon10, datetime10, tz10, activity10, mode10, use_now10],
                    outputs=[output10],
                )

            with gr.TabItem("Hora"):
                gr.Markdown("### Look up the current planetary Hora (sub-day timing fallback)")

                with gr.Row():
                    place11 = gr.Textbox(label="Place", scale=3, placeholder="e.g. Bengaluru, India")
                    lookup_btn11 = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status11 = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat11 = gr.Number(value=12.9716, label="Latitude")
                    lon11 = gr.Number(value=77.5946, label="Longitude")

                with gr.Row():
                    datetime11 = gr.Textbox(value=datetime.now().isoformat(), label="Local Date/Time", scale=4)
                    now_btn11 = gr.Button("🕐 Now", variant="secondary", scale=1)

                with gr.Row():
                    tz11 = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")
                    activity11 = gr.Textbox(value="general", label="Activity")

                use_now11 = gr.Checkbox(value=True, label="⏰ Always use current time when running")
                run11 = gr.Button("Run Hora Lookup", variant="primary")
                output11 = gr.Textbox(label="Response", lines=24)

                lookup_btn11.click(
                    lookup_current_place,
                    inputs=[place11],
                    outputs=[lat11, lon11, geo_status11],
                )

                place11.submit(
                    lookup_current_place,
                    inputs=[place11],
                    outputs=[lat11, lon11, geo_status11],
                )

                now_btn11.click(get_now, outputs=[datetime11])

                run11.click(
                    run_hora_evaluate,
                    inputs=[place11, lat11, lon11, datetime11, tz11, activity11, use_now11],
                    outputs=[output11],
                )

            with gr.TabItem("Final Activity Verdict"):
                gr.Markdown("### Final combined verdict from Tithi + Nakshatra + Vara")

                with gr.Row():
                    place8 = gr.Textbox(label="Place", scale=3, placeholder="e.g. Delhi, India")
                    lookup_btn8 = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status8 = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat8 = gr.Number(value=28.6139, label="Latitude")
                    lon8 = gr.Number(value=77.2090, label="Longitude")

                with gr.Row():
                    datetime8 = gr.Textbox(value=datetime.now().isoformat(), label="Local Date/Time", scale=4)
                    now_btn8 = gr.Button("🕐 Now", variant="secondary", scale=1)

                with gr.Row():
                    tz8 = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")
                    activity8 = gr.Textbox(value="marriage", label="Activity")

                with gr.Row():
                    mode8 = gr.Radio(
                        choices=["sunrise_tithi", "exact_time"],
                        value="sunrise_tithi",
                        label="Evaluation Mode",
                    )
                    strict_mode8 = gr.Checkbox(value=True, label="Strict mode")

                use_now8 = gr.Checkbox(value=True, label="⏰ Always use current time when running")
                run8 = gr.Button("Run Final Activity Verdict", variant="primary")
                output8 = gr.Textbox(label="Final Verdict Response", lines=28)

                lookup_btn8.click(
                    lookup_current_place,
                    inputs=[place8],
                    outputs=[lat8, lon8, geo_status8],
                )

                place8.submit(
                    lookup_current_place,
                    inputs=[place8],
                    outputs=[lat8, lon8, geo_status8],
                )

                now_btn8.click(get_now, outputs=[datetime8])

                run8.click(
                    run_activity_evaluate,
                    inputs=[place8, lat8, lon8, datetime8, tz8, activity8, mode8, strict_mode8, use_now8],
                    outputs=[output8],
                )

            with gr.TabItem("Find Muhurat"):
                gr.Markdown("### Find the best dates for an activity (date-range Muhurat search)")

                gr.Markdown("**1. Select category & subcategory**")
                with gr.Row():
                    category_search = gr.Dropdown(
                        choices=[(entry["display_name"], category_id) for category_id, entry in ACTIVITY_CATEGORIES.items()],
                        value="growth_beginning_auspicious",
                        label="Category",
                    )
                    subcategory_search = gr.Dropdown(
                        choices=[("(none)", "(none)")]
                        + [
                            (label, sub_id)
                            for sub_id, label in ACTIVITY_CATEGORIES["growth_beginning_auspicious"]["subcategories"].items()
                        ],
                        value="(none)",
                        label="Subcategory",
                    )
                custom_activity_search = gr.Textbox(
                    label="Describe your activity (only used when category is \"Other / Custom Activity\")",
                    placeholder="e.g. I want to launch my new online store",
                    visible=False,
                )

                gr.Markdown("**2. Date range & location**")
                with gr.Row():
                    date_from_search = gr.DateTime(label="From", type="string", include_time=False)
                    date_to_search = gr.DateTime(label="To", type="string", include_time=False)

                with gr.Row():
                    place_search = gr.Textbox(label="Your City", scale=3, placeholder="e.g. Jammu, India")
                    lookup_btn_search = gr.Button("📍 Lookup", variant="secondary", scale=1)

                geo_status_search = gr.Textbox(label="Geocoding Status", interactive=False, lines=1)

                with gr.Row():
                    lat_search = gr.Number(value=19.0760, label="Latitude")
                    lon_search = gr.Number(value=72.8777, label="Longitude")
                    tz_search = gr.Number(value=5.5, label="Timezone Offset Hours (optional)")

                gr.Markdown("**3. Your birth details (optional) — adds Tara Bala scoring**")
                birth_nak_search = gr.Dropdown(
                    choices=["(skip)"] + f1.NAKSHATRAS,
                    value="(skip)",
                    label="Janma Nakshatra (Birth Star)",
                )

                max_results_search = gr.Number(value=10, precision=0, label="Max results")
                run_search = gr.Button("Find Auspicious Dates", variant="primary")
                output_search = gr.HTML(label="Results")

                def _toggle_custom_activity_visibility(category_value):
                    return gr.update(visible=category_value == "other_custom")

                category_search.change(
                    update_subcategory_choices,
                    inputs=[category_search],
                    outputs=[subcategory_search],
                )

                category_search.change(
                    _toggle_custom_activity_visibility,
                    inputs=[category_search],
                    outputs=[custom_activity_search],
                )

                lookup_btn_search.click(
                    lookup_current_place,
                    inputs=[place_search],
                    outputs=[lat_search, lon_search, geo_status_search],
                )

                place_search.submit(
                    lookup_current_place,
                    inputs=[place_search],
                    outputs=[lat_search, lon_search, geo_status_search],
                )

                run_search.click(
                    run_muhurat_search,
                    inputs=[
                        category_search,
                        subcategory_search,
                        custom_activity_search,
                        date_from_search,
                        date_to_search,
                        place_search,
                        lat_search,
                        lon_search,
                        tz_search,
                        birth_nak_search,
                        max_results_search,
                    ],
                    outputs=[output_search],
                )

    return demo


if __name__ == "__main__":
    app = build_ui()
    port = int(os.environ.get("PORT", 7861))
    host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    app.launch(server_name=host, server_port=port, share=False)
