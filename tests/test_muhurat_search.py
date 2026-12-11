from fastapi.testclient import TestClient

from main import app
from occasions import ACTIVITY_CATEGORIES, classify_custom_activity

client = TestClient(app)


def test_search_returns_results_sorted_by_score_descending():
    response = client.post(
        "/api/muhurat/search",
        json={
            "category": "marriage_relationship",
            "date_from": "2026-08-01",
            "date_to": "2026-08-20",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "max_results": 5,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["date_range"]["days_scanned"] == 20
    results = body["results"]
    assert len(results) <= 5
    assert all(r["verdict"] != "reject" for r in results)
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)
    for r in results:
        assert r["grade"] in {"Excellent", "Good", "Fair", "Avoid"}
        assert r["tags"]["tithi_name"]
        assert r["sunrise_local"]


def test_search_enforces_date_range_cap():
    response = client.post(
        "/api/muhurat/search",
        json={
            "category": "marriage_relationship",
            "date_from": "2026-01-01",
            "date_to": "2026-12-31",
            "place": "Mumbai",
        },
    )
    assert response.status_code == 400
    assert "120" in response.json()["detail"]


def test_search_rejects_date_to_before_date_from():
    response = client.post(
        "/api/muhurat/search",
        json={
            "category": "marriage_relationship",
            "date_from": "2026-08-20",
            "date_to": "2026-08-01",
            "place": "Mumbai",
        },
    )
    assert response.status_code == 400


def test_search_covers_previously_uncovered_categories():
    # Namkaran/Upanayana-style ceremonies and vehicle/property purchase had
    # weak or zero rule coverage before an earlier session's keyword
    # backfill; confirm the resolved activity text actually engages
    # engine-level reasoning, not just a generic fallback.
    for category_id in ("home_property", "travel_transportation", "religious_spiritual"):
        response = client.post(
            "/api/muhurat/search",
            json={
                "category": category_id,
                "date_from": "2027-02-15",
                "date_to": "2027-03-01",
                "place": "Mumbai",
                "latitude": 19.076,
                "longitude": 72.8777,
                "timezone_offset_hours": 5.5,
                "max_results": 3,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["activity"] == ACTIVITY_CATEGORIES[category_id]["activity_text"]
        assert len(body["results"]) > 0
        assert all(r["reasons"] for r in body["results"])


def test_activity_categories_endpoint_lists_all_25_categories_with_subcategories():
    response = client.get("/api/muhurat/activity-categories")
    assert response.status_code == 200
    categories = response.json()["categories"]
    ids = {c["id"] for c in categories}
    assert ids == set(ACTIVITY_CATEGORIES.keys())
    assert "other_custom" in ids
    for entry in categories:
        assert len(entry["subcategories"]) > 0
        for sub in entry["subcategories"]:
            assert sub["id"]
            assert sub["display_name"]


def test_each_real_category_has_distinct_nonempty_activity_text():
    seen_texts = set()
    for category_id, entry in ACTIVITY_CATEGORIES.items():
        if category_id == "other_custom":
            assert entry["activity_text"] is None
            continue
        text = entry["activity_text"]
        assert text and text.strip()
        assert text not in seen_texts, f"{category_id} duplicates another category's activity_text"
        seen_texts.add(text)


def test_classify_custom_activity_maps_to_sensible_categories():
    cases = {
        "planning a big wedding celebration": "marriage_relationship",
        "filing a court case against my neighbor": "legal_competition_victory",
        "digging a well in my farm": "underground_mining",
        "going to the hospital for surgery": "health_medicine",
        "xyz nonsense gibberish": "general",
    }
    for description, expected_category in cases.items():
        resolved = classify_custom_activity(description)
        if expected_category == "general":
            assert resolved == "general"
        else:
            assert resolved == ACTIVITY_CATEGORIES[expected_category]["activity_text"]


def test_search_with_category_resolves_activity_text():
    response = client.post(
        "/api/muhurat/search",
        json={
            "category": "home_property",
            "date_from": "2027-02-15",
            "date_to": "2027-03-01",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "max_results": 3,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["activity"] == ACTIVITY_CATEGORIES["home_property"]["activity_text"]
    assert len(body["results"]) > 0


def test_search_with_subcategory_prepends_specific_phrase():
    response = client.post(
        "/api/muhurat/search",
        json={
            "category": "marriage_relationship",
            "subcategory": "wedding_ceremony",
            "date_from": "2027-02-15",
            "date_to": "2027-03-01",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "max_results": 3,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["activity"].startswith("wedding ceremony")
    assert body["activity"] == "wedding ceremony " + ACTIVITY_CATEGORIES["marriage_relationship"]["activity_text"]
    assert body["category"] == "marriage_relationship"
    assert body["subcategory"] == "wedding_ceremony"
    assert len(body["results"]) > 0


def test_search_with_other_custom_category_classifies_free_text():
    response = client.post(
        "/api/muhurat/search",
        json={
            "category": "other_custom",
            "custom_activity_description": "I want to launch my new online store",
            "date_from": "2027-02-15",
            "date_to": "2027-03-01",
            "place": "Mumbai",
            "latitude": 19.076,
            "longitude": 72.8777,
            "timezone_offset_hours": 5.5,
            "max_results": 3,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["activity"] == ACTIVITY_CATEGORIES["growth_beginning_auspicious"]["activity_text"]
    assert len(body["results"]) > 0
