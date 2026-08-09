# Panchang and Muhurat API Plan

## Goal
Build a reliable Panchang Calculator API (Swiss Ephemeris based) that returns the 5 angas for a given local date/time and location, then use it as the foundation for later Muhurat rule engines and chatbot tools.

## Scope of this implementation step
1. Add a new API endpoint for Panchang snapshot by day/time and location.
2. Compute and return: Tithi, Vara, Nakshatra, Yoga, Karana with both index and name.
3. Add a Gradio testing tab to hit the new endpoint.
4. Keep existing endpoints unchanged.

## Architecture decision
Use hybrid API structure:
1. Frontend-friendly orchestrator endpoint: `/api/muhurat/panchang-snapshot`.
2. Future expert endpoints (tithi-only, yoga-only, etc.) can be added later.

This keeps React simple while preserving modularity for chatbot tool chaining.

## Endpoint contract
### Route
`POST /api/muhurat/panchang-snapshot`

### Request fields
1. `datetime_local` (optional ISO datetime; defaults to current local time)
2. `place` (optional, for metadata and fallback timezone logic)
3. `latitude` (optional)
4. `longitude` (optional)
5. `timezone_offset_hours` (optional, preferred if caller knows timezone)
6. `mode` (optional: `exact_time` or `sunrise_tithi`)

### Response fields
1. `version`
2. `calculation_mode`
3. `source_datetime_used`
4. `source_timezone_offset_hours`
5. `place`
6. `latitude`
7. `longitude`
8. `sun_longitude`
9. `moon_longitude`
10. `tithi_1_30`
11. `tithi_name`
12. `paksha`
13. `tithi_in_paksha_1_15`
14. `vara_1_7`
15. `vara_name`
16. `nakshatra_1_27`
17. `nakshatra_name`
18. `yoga_1_27`
19. `yoga_name`
20. `karana_1_11`
21. `karana_name`
22. `notes`

## Tithi rule endpoint contract
### Route
`POST /api/muhurat/tithi-evaluate`

### Request fields
1. `datetime_local` (optional ISO datetime)
2. `place` (optional)
3. `latitude` (optional)
4. `longitude` (optional)
5. `timezone_offset_hours` (optional)
6. `activity` (optional, default `general`)
7. `mode` (optional: `sunrise_tithi` or `exact_time`)

### Response fields
1. `version`
2. `tool_name`
3. `activity`
4. `verdict` (`allow`, `caution`, `reject`)
5. `score` (0-100)
6. `reasons` (hard rejects)
7. `warnings`
8. `supporting_signals`
9. `panchang` (embedded snapshot)
10. `notes`

## Activity orchestration endpoint contract
### Route
`POST /api/muhurat/activity-evaluate`

### Request fields
1. `datetime_local` (optional ISO datetime)
2. `place` (optional)
3. `latitude` (optional)
4. `longitude` (optional)
5. `timezone_offset_hours` (optional)
6. `activity` (default `general`)
7. `mode` (`sunrise_tithi` recommended for muhurat)
8. `strict_mode` (default `true`)

### Response fields
1. `version`
2. `tool_name`
3. `activity`
4. `mode`
5. `strict_mode`
6. `verdict`
7. `score`
8. `reason_ids`
9. `factor_results` (tithi implemented now, others stable placeholders)
10. `panchang`
11. `explanation`
12. `notes`

## API examples for frontend
### Example 1: Panchang snapshot request
```json
{
	"datetime_local": "2026-08-01T10:30:00",
	"place": "Mumbai",
	"latitude": 19.076,
	"longitude": 72.8777,
	"timezone_offset_hours": 5.5,
	"mode": "exact_time"
}
```

### Example 1: Panchang snapshot response
```json
{
	"version": "1.0.0",
	"calculation_mode": "exact_time",
	"source_datetime_used": "2026-08-01T10:30:00",
	"source_timezone_offset_hours": 5.5,
	"place": "Mumbai",
	"latitude": 19.076,
	"longitude": 72.8777,
	"sun_longitude": 105.219351,
	"moon_longitude": 153.102947,
	"tithi_1_30": 4,
	"tithi_name": "Chaturthi",
	"paksha": "Shukla",
	"tithi_in_paksha_1_15": 4,
	"vara_1_7": 7,
	"vara_name": "Shanivar",
	"nakshatra_1_27": 12,
	"nakshatra_name": "Uttara Phalguni",
	"yoga_1_27": 20,
	"yoga_name": "Shiva",
	"karana_1_11": 7,
	"karana_name": "Vishti",
	"sunrise_local": "2026-08-01T06:13:42+05:30",
	"sunset_local": "2026-08-01T19:11:05+05:30",
	"hindu_solar_month": "Ashadha",
	"sankranti_day": false,
	"notes": []
}
```

### Example 2: Tithi evaluate request
```json
{
	"datetime_local": "2026-08-01T10:30:00",
	"place": "Mumbai",
	"latitude": 19.076,
	"longitude": 72.8777,
	"timezone_offset_hours": 5.5,
	"activity": "education",
	"mode": "sunrise_tithi"
}
```

### Example 2: Tithi evaluate response
```json
{
	"version": "1.0.0",
	"tool_name": "muhurat_tithi_evaluate",
	"activity": "education",
	"verdict": "reject",
	"score": 40,
	"reasons": [
		{
			"rule_id": "TITHI_CORE_REJECT",
			"severity": "hard_reject",
			"message": "Chaturthi, Ashtami, Navami, Chaturdashi and Amavasya are rejected for shubh start work.",
			"context": {"base_tithi": 4, "tithi_1_30": 4}
		}
	],
	"warnings": [],
	"supporting_signals": [],
	"panchang": {
		"tithi_1_30": 4,
		"tithi_name": "Chaturthi",
		"paksha": "Shukla"
	},
	"notes": [
		"rejection-first logic applied"
	]
}
```

### Example 3: Activity evaluate request
```json
{
	"datetime_local": "2026-08-01T10:30:00",
	"place": "Mumbai",
	"latitude": 19.076,
	"longitude": 72.8777,
	"timezone_offset_hours": 5.5,
	"activity": "marriage",
	"mode": "sunrise_tithi",
	"strict_mode": true
}
```

### Example 3: Activity evaluate response
```json
{
	"version": "1.0.0",
	"tool_name": "muhurat_activity_evaluate",
	"activity": "marriage",
	"mode": "sunrise_tithi",
	"strict_mode": true,
	"verdict": "reject",
	"score": 44,
	"reason_ids": ["TITHI_CORE_REJECT"],
	"factor_results": {
		"tithi": {"status": "implemented"},
		"nakshatra": {"status": "pending"},
		"vara": {"status": "pending"},
		"yoga": {"status": "pending"},
		"karana": {"status": "pending"}
	},
	"explanation": {
		"summary": "activity evaluation currently uses tithi engine as primary gate; other factors are pending integration"
	}
}
```

## Chatbot tool registration examples
Use these tool names and route mappings in your orchestrator. All routes now
carry `summary`/`description` metadata in `main.py`, so `GET /openapi.json` can
be used directly as the agent tool manifest instead of hand-maintaining a
duplicate schema.
1. `muhurat_panchang_snapshot` -> `POST /api/muhurat/panchang-snapshot`
2. `muhurat_tithi_evaluate` -> `POST /api/muhurat/tithi-evaluate`
3. `muhurat_nakshatra_evaluate` -> `POST /api/muhurat/nakshatra-evaluate`
4. `muhurat_vara_evaluate` -> `POST /api/muhurat/vara-evaluate`
5. `muhurat_yoga_evaluate` -> `POST /api/muhurat/yoga-evaluate`
6. `muhurat_karana_evaluate` -> `POST /api/muhurat/karana-evaluate`
7. `muhurat_hora_evaluate` -> `POST /api/muhurat/hora-evaluate` (supplementary sub-day timing tool; not part of the activity-evaluate verdict)
8. `muhurat_activity_evaluate` -> `POST /api/muhurat/activity-evaluate` (combines factors 2-6 above; optionally takes `birth_nakshatra` for the Tara Bala check)
9. `muhurat_search` -> `POST /api/muhurat/search` (date-range complement to activity-evaluate: scans `[date_from, date_to]`, max 120 days/request, returns the top-scoring days sorted descending, reject-verdict days excluded)
10. `muhurat_activity_categories` -> `GET /api/muhurat/activity-categories` (lists the 25-category/subcategory activity taxonomy in `occasions.py` - each category carries its specific subcategories - for populating a category -> subcategory picker or passing as `search`'s `category`/`subcategory` fields; "other_custom" pairs with `custom_activity_description` for free-text classification)

All five factor engines (tithi, nakshatra, vara, yoga, karana) are now implemented and included in `muhurat_activity_evaluate`'s verdict/score aggregation. Tara Bala (`nakshatra_engine.py:evaluate_tara_bala`) reuses the real Navtara Chakra system from `findyourrdaymethod3.py` (Sampat/Vipat/Kshema/Pratyari/Sadhak/Vadha/Mitra/Ati-Mitra/Janma Tara), not a separately-derived bad-day list.

## Vara endpoint (implemented)
### Route
`POST /api/muhurat/vara-evaluate`

### Notes
1. Uses weekday classification rules from provided guidance (Ravivar..Shanivar).
2. Includes specific Saturday avoid rule for iron/oil purchase keywords.
3. Activity alignment is keyword-based and returns `allow`, `caution`, or `reject`.

## Computation formulas
1. Tithi index: `floor(((moon - sun) mod 360) / 12) + 1`.
2. Paksha: Shukla for 1-15, Krishna for 16-30.
3. Tithi in paksha: `((tithi_1_30 - 1) % 15) + 1`.
4. Vara index (Sunday=1..Saturday=7) from local datetime.
5. Nakshatra index: `floor((moon mod 360) / (360/27)) + 1`.
6. Yoga index: `floor(((sun + moon) mod 360) / (360/27)) + 1`.
7. Karana half index: `floor(((moon - sun) mod 360) / 6) + 1`, map using traditional sequence.

## Time handling strategy
Location/timezone resolution (`panchang_calculator._resolve_location`), in order:
1. Explicit `latitude`/`longitude` + `timezone_offset_hours`: used as-is.
2. Explicit `latitude`/`longitude` without `timezone_offset_hours`: resolved via `location_service.resolve_timezone` (Open-Meteo `timezone=auto` lookup), not a `longitude / 15` approximation.
3. `place` matching the legacy hardcoded 9-city table (`findyourrdaymethod1.CITY_COORDINATES`): used as-is, no network call, so existing India-city behavior stays instant/offline.
4. Any other `place` name: geocoded via `location_service.geocode_place` (Open-Meteo geocoding, Nominatim fallback) - this is what makes "any location" work, not just the original 9 cities.
5. Nothing usable supplied: falls back to `(0, 0)` with a note.

If timezone resolution fails at any network-dependent step, it falls back to the `longitude / 15` approximation and records a note - callers should check `PanchangSnapshot.notes` and `location_source` for how the location was actually resolved.

`sunrise_tithi` mode uses real astronomical sunrise via Swiss Ephemeris `rise_trans` as the default path; the 06:00 local-time proxy is only a fallback for circumpolar/calc-failure edge cases and is noted when used.

## Known limitations / deferred work
1. **Performance**: each `evaluate_*` engine independently rebuilds the full `PanchangSnapshot`; `tithi_engine.evaluate_tithi` alone builds up to 3 (plus more when the Avam/Tristrik same-day sampling runs), and `activity_engine.evaluate_activity` triggers 5 top-level builds via its sub-engines. This is a real latency cost for agent tool-calling at volume and is deferred - not fixed in this pass. A future pass should pass a single pre-built snapshot into each engine instead of each rebuilding one.
2. **Geocoding reliability**: place-name geocoding and coordinate timezone resolution depend on free third-party HTTP APIs (Open-Meteo, Nominatim) with no SLA and Nominatim's usage-policy rate limits. Results are cached in-process per place/coordinate, but there's no persistent cache or offline fallback beyond the 9-city table and the `longitude / 15` approximation.
3. Not yet implemented from the source doc: exact per-historical-date DST-aware timezone offsets (the current offset reflects "now", not the requested date), and any doc content beyond what's summarized in this file.

## Files to add or update
1. Add `panchang_calculator.py`.
2. Update `main.py` with new request model and endpoint.
3. Update `gradio_ui.py` with a new tab for Panchang snapshot testing.

## Validation checklist
1. Endpoint returns valid JSON and all required fields.
2. Indices are in valid ranges: Tithi 1-30, Vara 1-7, Nakshatra 1-27, Yoga 1-27, Karana 1-11.
3. Existing `/api/panchang`, `/api/panchang/method2`, `/api/panchang/method3` remain unchanged.
4. Gradio can call new endpoint and display output.

## Next phase after this step
1. Tithi rejection rules engine.
2. Nakshatra/vara/yoga/karana factor engines.
3. Activity-specific muhurat evaluator.
4. Scoring + explanation layer for chatbot tools.
