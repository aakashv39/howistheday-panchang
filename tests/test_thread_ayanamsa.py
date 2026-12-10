"""The API serves requests from a thread pool; Swiss Ephemeris settings are per thread.
Results must be the same (Lahiri) in a worker thread as in the main thread."""

import datetime
import threading

from fastapi.testclient import TestClient

import findyourrdaymethod1 as f1
import main
import panchang_details


def _in_thread(fn):
    out = {}
    t = threading.Thread(target=lambda: out.setdefault("v", fn()))
    t.start()
    t.join()
    return out["v"]


def test_moon_longitude_is_lahiri_in_worker_threads():
    dt = datetime.datetime(2026, 12, 10, 18, 0)
    assert abs(_in_thread(lambda: f1.moon_longitude(dt)) - f1.moon_longitude(dt)) < 1e-6


def test_day_details_endpoint_matches_direct_call():
    direct = panchang_details.build_day_details(datetime.date(2026, 12, 10), 32.73, 74.86, 5.5, "Jammu", None)
    api = TestClient(main.app).post("/api/panchang/day-details", json={
        "date": "2026-12-10", "place": "Jammu", "latitude": 32.73, "longitude": 74.86,
        "timezone_offset_hours": 5.5}).json()
    assert [n["end"] for n in api["nakshatras"]] == [n["end"] for n in direct["nakshatras"]]
    assert api["nakshatras"][0]["end"] == "2026-12-10T23:58"   # Mula ends 23:58 IST (Lahiri)
    assert [y["end"] for y in api["yogas"]] == [y["end"] for y in direct["yogas"]]
