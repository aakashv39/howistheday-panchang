import pytest
from fastapi.testclient import TestClient

from main import app
from panchang_calculator import RASHI_NAMES, build_panchang_snapshot

client = TestClient(app)


def test_panchang_snapshot_geocodes_a_non_india_place():
    # Concrete end-to-end proof that "any location" works beyond the 9-city
    # legacy table: a bare place name with no lat/long/timezone supplied.
    response = client.post(
        "/api/muhurat/panchang-snapshot",
        json={
            "datetime_local": "2026-08-01T12:00:00",
            "place": "Tokyo, Japan",
            "mode": "exact_time",
        },
    )
    assert response.status_code == 200
    body = response.json()

    if body["location_source"] == "unresolved_default":
        pytest.skip("geocoding network call failed in this environment; location_service degraded gracefully")

    assert body["location_source"] == "geocoded"
    assert 34.0 <= body["latitude"] <= 37.0
    assert 138.0 <= body["longitude"] <= 141.0
    if body["resolved_timezone_name"] is not None:
        assert body["resolved_timezone_name"] == "Asia/Tokyo"
        assert 8.5 <= body["source_timezone_offset_hours"] <= 9.5


def test_lagna_rashi_is_in_valid_range_and_varies_over_a_day():
    seen_rashis = set()
    for hour in (0, 4, 8, 12, 16, 20):
        snapshot = build_panchang_snapshot(
            f"2026-08-01T{hour:02d}:00:00", "Mumbai", 19.076, 72.8777, 5.5, "exact_time"
        )
        assert snapshot.lagna_rashi_1_12 is not None, "lagna computation should succeed for a standard location"
        assert 1 <= snapshot.lagna_rashi_1_12 <= 12
        assert snapshot.lagna_rashi_name in RASHI_NAMES
        seen_rashis.add(snapshot.lagna_rashi_name)

    # The ascendant cycles through all 12 signs roughly every 24 hours (~2h/sign),
    # so 6 samples spread across a day should not all land on the same sign.
    assert len(seen_rashis) > 1
