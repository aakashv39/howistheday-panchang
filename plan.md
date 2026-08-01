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
Use these tool names and route mappings in your orchestrator:
1. `muhurat_panchang_snapshot` -> `POST /api/muhurat/panchang-snapshot`
2. `muhurat_tithi_evaluate` -> `POST /api/muhurat/tithi-evaluate`
3. `muhurat_activity_evaluate` -> `POST /api/muhurat/activity-evaluate`

Optional expert tools (next phase):
1. `muhurat_nakshatra_evaluate` -> `POST /api/muhurat/nakshatra-evaluate`
2. `muhurat_vara_evaluate` -> `POST /api/muhurat/vara-evaluate`
3. `muhurat_yoga_evaluate` -> `POST /api/muhurat/yoga-evaluate`
4. `muhurat_karana_evaluate` -> `POST /api/muhurat/karana-evaluate`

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
1. If `datetime_local` has timezone info, use it directly.
2. Else if `timezone_offset_hours` is provided, apply it.
3. Else if longitude is provided, approximate offset as `longitude / 15`.
4. Else fallback to known place mapping.

`sunrise_tithi` mode in v1 uses a 06:00 local-time proxy and returns a note that this is approximation. Later version will integrate exact astronomical sunrise.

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
