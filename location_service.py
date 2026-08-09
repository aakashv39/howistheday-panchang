"""Place-name geocoding and coordinate-to-timezone resolution for "any location" support.

Uses free, no-API-key HTTP services (Open-Meteo, with Nominatim as a geocoding
fallback) rather than a heavier client library, mirroring the pattern already
proven in gradio_ui.py's manual geocoding helper.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request

_USER_AGENT = "PanchangApp/1.0"
_NOMINATIM_MIN_INTERVAL_SEC = 1.1
_HTTP_TIMEOUT_SEC = 8.0

_geocode_cache: dict[str, dict] = {}
_timezone_cache: dict[tuple[float, float], tuple[str | None, float | None]] = {}
_last_nominatim_call_ts = 0.0


class LocationResolutionError(Exception):
    pass


def _http_get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with urllib.request.urlopen(req, timeout=_HTTP_TIMEOUT_SEC) as resp:
        return json.loads(resp.read())


def _geocode_open_meteo(place_name: str) -> tuple[float, float] | None:
    params = urllib.parse.urlencode({"name": place_name, "count": 1, "language": "en", "format": "json"})
    url = f"https://geocoding-api.open-meteo.com/v1/search?{params}"
    try:
        data = _http_get_json(url)
        results = data.get("results") or []
        if not results:
            return None
        best = results[0]
        return round(float(best["latitude"]), 6), round(float(best["longitude"]), 6)
    except Exception:
        # Covers network failures and unexpected response shapes alike, so a
        # flaky or changed upstream API degrades to "try the next provider"
        # rather than an unhandled exception reaching the API layer.
        return None


def _geocode_nominatim(place_name: str) -> tuple[float, float] | None:
    global _last_nominatim_call_ts
    elapsed = time.time() - _last_nominatim_call_ts
    if elapsed < _NOMINATIM_MIN_INTERVAL_SEC:
        time.sleep(_NOMINATIM_MIN_INTERVAL_SEC - elapsed)

    params = urllib.parse.urlencode({"q": place_name, "format": "json", "limit": 1, "addressdetails": 0})
    url = f"https://nominatim.openstreetmap.org/search?{params}"
    try:
        data = _http_get_json(url)
        _last_nominatim_call_ts = time.time()
        if not data:
            return None
        return round(float(data[0]["lat"]), 6), round(float(data[0]["lon"]), 6)
    except Exception:
        return None


def resolve_timezone(latitude: float, longitude: float) -> tuple[str | None, float | None]:
    """Resolve (IANA timezone name, current UTC offset in hours) for coordinates.

    The offset reflects the current DST state (relative to today), the same
    approximation tolerance already used elsewhere in this codebase (e.g. the
    06:00 sunrise fallback proxy) rather than a per-historical-date DST lookup.
    """
    key = (round(latitude, 3), round(longitude, 3))
    if key in _timezone_cache:
        return _timezone_cache[key]

    params = urllib.parse.urlencode(
        {"latitude": latitude, "longitude": longitude, "timezone": "auto", "forecast_days": 1}
    )
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    try:
        data = _http_get_json(url)
        tz_name = data.get("timezone")
        offset_seconds = data.get("utc_offset_seconds")
        if tz_name is None or offset_seconds is None:
            return None, None
        result = (tz_name, float(offset_seconds) / 3600.0)
    except Exception:
        return None, None

    _timezone_cache[key] = result
    return result


def geocode_place(place_name: str) -> dict:
    """Resolve a place name to coordinates and timezone.

    Returns {"latitude", "longitude", "timezone_name", "utc_offset_hours",
    "source", "notes"}. Raises LocationResolutionError if the place name
    could not be geocoded by any provider.
    """
    query = (place_name or "").strip()
    if not query:
        raise LocationResolutionError("place name is empty")

    cache_key = query.lower()
    if cache_key in _geocode_cache:
        return dict(_geocode_cache[cache_key], notes=["resolved from cache"])

    lat_lon = _geocode_open_meteo(query)
    source = "open-meteo"
    if lat_lon is None:
        lat_lon = _geocode_nominatim(query)
        source = "nominatim"
    if lat_lon is None:
        raise LocationResolutionError(f"could not geocode place: {place_name!r}")

    lat, lon = lat_lon
    tz_name, utc_offset_hours = resolve_timezone(lat, lon)

    notes: list[str] = []
    if utc_offset_hours is None:
        notes.append("timezone lookup failed for geocoded coordinates")

    result = {
        "latitude": lat,
        "longitude": lon,
        "timezone_name": tz_name,
        "utc_offset_hours": utc_offset_hours,
        "source": source,
    }
    _geocode_cache[cache_key] = result
    return dict(result, notes=notes)
