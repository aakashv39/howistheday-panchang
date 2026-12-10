# Open questions on "Panchang and Muhurat.docx"

The course notes in `C:\Astroweathinsights\Panchang and Muhurat.docx` are the spec for this engine.
Where the notes are unclear, incomplete or seem to contain a typo, the engine makes a choice.
Each choice is listed below with where it lives in the code.

**Status:**
- **Open:** the engine uses the choice shown. Please confirm it or give the correct rule.
- **Confirmed:** the author has agreed.
- **Changed:** the code was updated to the author's answer.

When an item is answered, update its status here, change the code if needed and add a test in `tests/`.

## Sessions 9–10 (added 10 Dec 2026)

| # | Topic | What the notes say | What the engine does | Code | Status |
|---|---|---|---|---|---|
| S10-1 | Kulik on Sunday | The image says the **14th** part. The text says "avoid **11.2 hrs onwards** 48 min", which would be the **15th** part (14 × 48 min = 11.2 h). | Uses the **14th** part, which *ends* 11.2 h after sunrise on a 12-hour day. | `kaal_engine.KULIK_MUHURTA` | Open |
| S10-2 | Length of a muhurta for Dur Muhurtam, Kulik, Kaal Vela, Yamghant, Kantak | Gives times in fixed 48-minute muhurtas (e.g. Sunday Dur Muhurtam "10 hrs 24 min after sunrise"), and also says there are 15 muhurtas from sunrise to sunset. | Uses **1/15 of the actual sunrise→sunset**. On a 12-hour day this gives exactly the notes' times; on longer or shorter days the periods stretch or shrink with the day. | `kaal_engine._muhurta`, `kaal_engine.DUR_MUHURTA` | Open |
| S10-3 | Dur Muhurtam table | Friday: "2 hrs 24 min and 8 hrs 48 min" (= 4th and **12th** muhurta). Tuesday: "sunset se 5 hrs 36 min" (= **8th night** muhurta). Many printed panchangs give Friday 4th & 9th and Tuesday 4th & 7th night. | Follows the notes: Friday 4th & 12th, Tuesday 4th day & 8th night. | `kaal_engine.DUR_MUHURTA` | Open |
| S9-1 | Baan panchak weekdays | Rog–Sunday, Agni–Tuesday, Raj–Saturday, **Chor–Tuesday**, **Mrityu–Wednesday**. Many classical texts give Chor–Friday and Mrityu–Saturday. | Follows the notes. | `special_rules.BAAN_PANCHAK` | Open |
| S9-2 | Baan panchak "Deg" | (Deg + k) ÷ 9, remainder 5. It doesn't say whether Deg is the Sun's **completed** degrees in its sign or the **running** degree (completed + 1). | Uses **completed** degrees (e.g. Sun at 8°30′ → 8). If it should be the running degree, every Baan panchak moves one day earlier. | `special_rules.baan_panchak` | Open |
| S9-3 | Baan panchak k for Agni | The image is hard to read ("Deg+2" or "Deg+3"). The degree list next to it (2, 11, 20, 29) only works with **+3**. | Uses **+3**. | `special_rules.BAAN_PANCHAK` | Open |
| S9-4 | When each Baan panchak applies | Image: Rog night, Agni day & night, Raj day, Chor night, Mrityu "dawn & dusk". | Time windows are daytime only, so Rog and Chor never block a window (they are listed in day details). "Dawn & dusk" is taken as the **first and last day muhurta** (1/15 of the day each). | `muhurat_window._instant` | Open |
| S9-5 | Moon panchak: what to avoid | Death-related work (cremation), travel towards the south, "only for mrityu". | Blocks only cremation / funeral / last-rites activities; adds a "no travel towards south" caution for travel. Other work is not affected. | `special_rules.MOON_PANCHAK_AVOID`, `muhurat_window._instant` | Open |
| S10-4 | Malefic planet nakshatras: neighbours | Also avoid the nakshatra before and after one holding a malefic, "practically no muhurat will be found from this point". | **Not applied**: only the nakshatra a malefic is in, or enters within 1 day, is avoided. | `special_rules.malefic_nakshatras` | Open |
| S10-5 | Malefic planet nakshatras: exception | "sirf agar moon bhi transit kar jaye to select kar sakte hai nakshatra for above points." Meaning unclear: does it allow a nakshatra once the Moon has passed through it, or only when the Moon is in it? | No exception applied. The rule is checked against the **Moon's** nakshatra at each moment. | `special_rules.avoided_nakshatras` | Open |
| S10-6 | Malefic planets list | "Malefic planet including sun". | Sun, Mars, Saturn, Rahu, Ketu (Rahu = mean node). | `special_rules.MALEFICS` | Open |
| S10-7 | Eclipse (grahan) nakshatra | Avoid for 6 months the nakshatra of a solar or lunar eclipse. It doesn't say whether the eclipse must be visible locally. | Counts **every eclipse worldwide** in the last 183 days. Solar eclipse = Sun's nakshatra, lunar eclipse = Moon's nakshatra, at maximum. | `special_rules.grahan_nakshatras` | Open |
| S10-8 | Aadal / Vidal / Ravi counting | Count from the Sun's nakshatra to the Moon's; "Abhijit nakshatra bhi consider karte hai" (28 appears in the Aadal list). | Counts inclusively (Sun's nakshatra = 1) in a **28-nakshatra** scheme. Abhijit = 276°40′–280°53′20″. Ravi yoga wins when a count is in both lists (6, 9, 10, 13, 20). | `special_rules.sun_moon_yoga` | Open |
| S10-9 | Aadal / Vidal strength | "Action oriented activities … nahi karni chaiye" / "aache kaam mein failure hi hoga". | Treated as a **block** for every activity, unless Ravi yoga applies at the same time. | `muhurat_window._instant` | Open |
| S10-10 | Tripushkar / Dwipushkar | Results repeat 3 / 2 times, good or bad. | Shown as a **caution** for every activity, not a block or a bonus. | `muhurat_window._instant` | Open |

## Sessions 1–8 (choices made 10 Dec 2026, earlier round)

| # | Topic | What the notes say | What the engine does | Code | Status |
|---|---|---|---|---|---|
| D1 | Navtara bad counts | "3,12,21 & **7**,14,23, 7,16,25": the middle group looks like a typo. | Uses **5**, 14, 23. | `findyourrdaymethod3.py`, `nakshatra_engine.evaluate_tara_bala` | Open |
| D2 | Masa-shunya tithi, Jyeshtha | "krishna paksh ki Chaturdashi (" is cut off. | Uses Krishna 14. | `tithi_engine.MASS_SHUNYA_RULES` | Open |
| D3 | Paksha-randra for 14 | "upto 5 gati hrs". | Uses 5 gati (2 h). | `tithi_engine.PAKSHA_RANDRA_BLOCKED_GATI` | Open |
| D4 | Abhijit muhurat | Not in the notes. | Kept: the 8th of 15 day muhurtas, avoided on Wednesday. | `kaal_engine.day_periods` | Open |
| D5 | Month naming | The notes use **solar** months; printed panchangs usually use **lunar** months. | Both are shown: solar month, plus lunar amanta / purnimanta. | `astro_time.lunar_month` | Open |
| C2 | Chandra Bala rule | Weight 100 (Session 8), but no rule is given. | Standard rule: Moon's house from the birth Moon is good in 1, 3, 6, 7, 10, 11; weak in 4 and 12; 8 = Chandrashtama (block); 2, 5, 9 neutral. | `nakshatra_engine.CHANDRA_BALA_*` | Open |
| C7 | Manuadi / Yugadi tithis | Listed, but not whether they are good or bad for muhurat. | Treated as auspicious, using amanta months. Yugadi Dwapara / Kali use the standard dates (Magha Amavasya, Bhadrapada Krishna 13). | `tithi_engine.MANUADI_TITHIS`, `YUGADI_TITHIS` | Open |
| C8 | Gulika at night | "yeh din aur raat dono mein aata hai", but no night table. | Standard night table: Sun 3, Mon 2, Tue 1, Wed 7, Thu 6, Fri 5, Sat 4 (eighths of the night). | `kaal_engine.GULIKA_NIGHT_PART` | Open |

## Not a question (for reference)

- **Ayanamsa:** Lahiri, set again in every worker thread (`findyourrdaymethod1.ensure_lahiri`). Before 10 Dec 2026 the API threads used Fagan/Bradley by mistake.
