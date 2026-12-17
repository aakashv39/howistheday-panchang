# Open questions on "Panchang and Muhurat.docx"

The course notes in `C:\Astroweathinsights\Panchang and Muhurat.docx` are the spec for this engine.
Where the notes are unclear, incomplete or seem to contain a typo, the engine makes a choice.
Each choice is listed below with where it lives in the code.

**Status:**
- **Open:** the engine uses the choice shown. Please confirm it or give the correct rule.
- **Confirmed:** the author has agreed.
- **Changed:** the code was updated to the author's answer.

When an item is answered, update its status here, change the code if needed and add a test in `tests/`.

## Ranking by phal (Session 8) and Session 12 (added 11 Dec 2026)

Product decision (11 Dec 2026): a perfect muhurat is rare, so every time is scored by phal points (Session 8, in the order of P2) and the user chooses. Elements are always checked and shown in this order: tithi, vara, nakshatra, yoga, karana, Tara Bala, Chandra Bala, then lagna (from the bigger element down to the exact muhurat). Search results now include `options` (ranked) next to the strict `results`.

| # | Topic | What the notes say | What the engine does | Code | Status |
|---|---|---|---|---|---|
| P1 | Points per element | Doc: Tithi 1, Nakshatra 4, Vara 8, Karana 16, Yoga 32, Tara Bala 160, Chandra Bala 100, Lagna 100 (order changed by P2). | Clean element = full weight; "use with care" = half; dosha = 0. Without birth details the maximum is 161; with them, 421. | `phal.py` | Open |
| P2 | Order vs weights | The order asked for is tithi, **vara, nakshatra, yoga, karana**, Tara Bala, Chandra Bala, with "points increasing as we go lower". The doc weights give nakshatra 4, vara 8, karana 16, yoga 32. | **Decided 11 Dec 2026:** points follow the order: tithi 1, vara 4, nakshatra 8, yoga 16, karana 32, Tara Bala 160, Chandra Bala 100, lagna 100. | `phal.ELEMENTS`, `phal.WEIGHTS`, `activity_engine.FACTOR_WEIGHTS` | Changed |
| P5 | Lagna points | Doc: Lagna 100. | **Decided 11 Dec 2026:** lagna = **160** points. Maximum 221 without birth details, 481 with them. | `phal.WEIGHTS` | Changed |
| P3 | Grades | Not in the notes. | Share of the maximum: Uttam ≥ 90%, Madhyam ≥ 70%, Samanya ≥ 50%, else Weak. | `phal.GRADES` | Open |
| P4 | Doshas outside the 8 elements | Planet rules (Session 11), Holashtak, panchak, Rahu Kaal etc. | **Decided 11 Dec 2026:** dates come from the elements' points; every other rule is listed with the date and never hides it. Only bad hours (Rahu Kaal and the other periods, Sankranti ±16 gati) are left out of the suggested times. Holashtak and panchak are listed; planet rules (combust, Jupiter in Leo / Capricorn) are listed as `day_doshas` and rank an option lower only among equal points. | `muhurat_window._instant` (`never`), `muhurat_search.rank_options` | Open |
| S12-1 | Weekday + tithi yogas | Siddha (good); Mrityu, Krakach, Samvartak, Dagdha, Vish, Hutashan (bad). Tithi numbers within the paksha. | Amavasya counts as 15 (like Purnima). | `vara_yogas.py` | Open |
| S12-2 | Hutashan yoga | "not good for travel". | Counted as a bad yoga **only for travel**. | `vara_yogas.HUTASHAN` | Open |
| S12-3 | Good and bad together | "sirf shubh yog hi manana hai"; "ek se adhik inauspicious yog … 100% drop". | A good yoga cancels any bad ones; one or more bad yogas = weekday element 0 points (the doc's "100% drop" for two is listed, not applied as a hide: P4). Both groups (with tithi, with nakshatra) are counted together, at each moment. | `vara_yogas.vara_yogas` | Open |
| S12-4 | Amrit Siddhi exceptions | Tuesday: avoid soft work (griha pravesh, marriage, tod-phod); Thursday Pushya: avoid marriage; Saturday: avoid travel. | For those activities the yoga counts as **bad**, not just "not good". | `vara_yogas.AMRIT_EXCEPTIONS` | Open |
| S12-5 | Rest of Session 12 | More yogas to come. | Not yet added. | — | Open |
| S13 | Session 13 (Vedha, Latta, Paat dosh, karak, muhurat chart checks per activity) | Needs the person's birth chart and the chart of the chosen time. | **Not implemented yet**: planned as the personal / final check on the user's chosen option. | — | Open |

## Session 11 (added 11 Dec 2026)

Choghadiya, planet conditions that cancel a muhurat, and the Sankranti window. "Session 12" is only a heading so far.

| # | Topic | What the notes say | What the engine does | Code | Status |
|---|---|---|---|---|---|
| S11-1 | Choghadiya: day order | Day and night in 8 parts each; the first day part is the weekday lord's and so is the 8th; sequence Sun, Venus, Mercury, Moon, Saturn, Jupiter, Mars. | As written. Gives the standard chart (Sunday: Udveg, Char, Labh, Amrit, Kaal, Shubh, Rog, Udveg). | `kaal_engine.choghadiyas` | Confirmed (matches the standard chart) |
| S11-2 | Choghadiya: night order | "Night time ka sequence day ke 6 chodiya se start hota hai, **recheck once**." The step after the first night part is not given. | Night starts with the 6th day choghadiya, then moves **5 places** each time (standard chart: Sunday night Shubh, Amrit, Char, Rog, Kaal, Labh, Udveg, Shubh). | `kaal_engine.choghadiyas`, `NIGHT_STEP` | Open |
| S11-3 | Bad choghadiya: block or caution | "Agar chogdiya se bad vakt like rahu kaal overlap karen to avoid, aur aacha time ho to kam shubh hota hai." | Rahu Kaal etc. already block. Udveg / Kaal / Rog make the time a **caution** ("Use with care"), not a block. Exceptions from the notes: Udveg suits government work; Rog suits medicine, treatment, defeating enemies (also court / police / competition). Amrit / Shubh / Labh / Char add a bonus, more when they suit the work; a hora of the same planet adds "Hora matches choghadiya". | `kaal_engine.choghadiya_effect`, `muhurat_window._instant` | Open |
| S11-4 | Char choghadiya | "Koi aisa kaam nhi kar lena jo life long nhi karna ho." Unclear: avoid one-time work, or avoid work meant to last for life? | Char only gets a bonus for travel / vehicle / movement; it never blocks anything. | `kaal_engine.CHOGHADIYA_SUITS` | Open |
| S11-5 | Combust orb | "Jupiter, Venus aur moon combust (5° from sun)". Standard orbs differ (about 11° Jupiter, 10° Venus, 12° Moon). | Uses **5°** for all three, sidereal longitudes. | `planet_rules.COMBUST_ORB_DEG` | Open |
| S11-6 | Moon combust ±3 days | Avoid 3 days before and after combustion. For the Moon this is about **7 days around every new moon** (Krishna 12 to Shukla 3). | Applied as written to all three planets: the whole day is rejected. | `planet_rules.combust_near`, `muhurat_search._special_at_sunrise` | Open: confirm the Moon is meant |
| S11-7 | Jupiter in Leo | Avoid; allowed only while the Sun transits Aries. Sidereal Jupiter is in Leo **1 Nov 2026 – 24 Jan 2027**, **26 Jun – 26 Nov 2027** and from **29 Feb 2028** (Aries exception: 14 Apr – 14 May 2028). | Applied as written: whole day rejected in those periods, so the Muhurat finder shows no dates then. | `planet_rules.jupiter_state`, `day_rejects` | Open: confirm, the effect is large |
| S11-8 | Jupiter debilitated | Avoid muhurat. | Jupiter in sidereal Capricorn: whole day rejected. | `planet_rules.jupiter_state` | Open |
| S11-9 | Sankranti | Session 2: a tithi falling at Sankranti is avoided. Session 11: "16 gati phele aur 16 gati baad". | Changed: no longer the whole day. The 16 gati (6 h 24 min) either side of the exact moment the Sun changes sign are blocked; the rest of the day can have windows. | `planet_rules.sankranti_windows`, `muhurat_window._instant`, `tithi_engine` rule 3 | Open |

## End of Session 10 (added 10 Dec 2026, second update)

| # | Topic | What the notes say | What the engine does | Code | Status |
|---|---|---|---|---|---|
| V1 | Weekday + tithi + nakshatra: paksha | "Sunday mein Panchami thithi aur Hasta nakshtra ho to avoid the day" (and six more). No paksha given. | Applies in **both pakshas** (Shukla and Krishna Panchami, etc.), and only when **all three** meet. | `special_rules.VARA_TITHI_NAKSHATRA` | Open |
| V2 | Weekday + tithi + nakshatra: whole day or part | "avoid the day for good work". | If all three hold **at sunrise**, the whole day is rejected. If they meet later in the day, only those moments are blocked. | `muhurat_search._special_messages`, `muhurat_window._instant` | Open |
| V3 | Weekday + tithi + nakshatra: named work | Tuesday "specifically grah pravesh", Thursday "specifically for marriage", Saturday "avoid travel". | Avoided for **all good work**; the named work is mentioned in the reason ("above all marriage"). | `special_rules.VARA_TITHI_NAKSHATRA` | Open |
| K1 | Kul / Akul / Kulakul table | Only in an image; the notes say "go through again and write if image is not clear". | Read as: weekday Kul Tue, Fri; Akul Sun, Mon, Thu, Sat; Kulakul Wed. Tithi Kul 4, 8, 12, 14; Akul 1, 3, 5, … 15; Kulakul 2, 6, 10. Nakshatra Kul Ashwini, Krittika, Mrigashira, Pushya, Magha, the 3 Purvas, Chitra, Vishakha, Jyeshtha, Shravana; Akul Bharani, Rohini, Punarvasu, Ashlesha, the 3 Uttaras, Hasta, Swati, Anuradha, Dhanishta, Revati; Kulakul Ardra, Mula, Shatabhisha, Abhijit (28 in all, each once). "Sat" under Akul may be crossed out. | `special_rules.KUL_*` | Open |
| K2 | Kul / Akul: tithi in both pakshas, Amavasya | Tithi numbers only. | Uses the tithi number within the paksha (1–15) for both pakshas; **Amavasya counts as 15 (Akul)**. | `special_rules.kul_akul` | Open |
| K3 | Kul / Akul: how to use it | "Work" row: Kul – conflict, court case, protest, war, fight; Akul – fight: success, victory; Kulakul – compromise, settlement, peace. | Never blocks. For conflict / legal / competition work: **Akul = bonus** ("success, victory"), **Kulakul = caution** ("ends in compromise"). For settlement / compromise / peace work: **Kulakul = bonus**, **Kul = caution** ("leads to conflict"). Other work: shown only. | `special_rules.kul_akul_effect` | Open |
| K4 | Kul / Akul of the day | Weekday, tithi and nakshatra may fall in different groups. | The group shared by **at least 2 of the 3** decides; otherwise "Mixed" (no effect). | `special_rules.kul_akul` | Open |
| L1 | Prishthodaya lagna | "Pristhudya (9, 10, 1, 2, 4) rashi avoids in lagan." | **Blocks** those moments. On a typical day this removes about 40% of the daytime; 16 of 24 Dec–Feb dates in Jammu still have a window. | `lagna_rules.evaluate` | Open |
| L2 | Shirshodaya lagna | "Choose shirshodaya (5, 6, 7, 8, 3, 11) rashi for success." | A **bonus** (raises the window's score), not a requirement. | `lagna_rules.evaluate` | Open |
| L3 | Meena (Pisces) lagna | In neither list. | Treated as **ubhayodaya**: neither blocked nor a bonus. | `lagna_rules.PRISHTHODAYA` | Open |
| L4 | "Pakshbali moon" | Venus, Jupiter and a paksha-bali Moon in kendra or trikona are good. | Paksha-bali = tithi strength **uttam** from the notes (Shukla 11 to Krishna 5). | `muhurat_window._instant` | Open |
| L5 | Which work is "moving", "lasting", "male / action", or fits an element | Examples only: travel; marriage, griha pravesh, job; weapons, fights, construction, management; business; research, creative, machines; liquids, money, stock market. | Matched by words in the activity (lists in `lagna_rules.py`). Each match is a **bonus** only. "Vice versa" for female signs is **not applied** (no list of female work). | `lagna_rules.MOVING_WORK`, `LASTING_WORK`, `MALE_WORK`, `ELEMENT_WORK` | Open |
| L6 | Deepawali puja lagna | "hamesha fixed lagan … taurus rashi". | Vrishabha lagna is a **bonus** for Deepawali / Lakshmi puja; other lagnas are not blocked for it. | `lagna_rules.evaluate` | Open |
| L7 | Lagna lord | "Lagnesh trik or trishadaya mein nhi hona chaiye." | **Blocks** moments when the lagna lord is in house 3, 6, 8, 11 or 12 (whole-sign houses from the lagna). | `lagna_rules.evaluate` | Open |
| L8 | Malefics | "Malefics trishadaya mein hai or trik mein ho to aacha hai." "Lagan … shubh ghar aur shubh planet se connected hone chaiye." | A bonus only when **all** of Sun, Mars, Saturn, Rahu and Ketu are in 3, 6, 8, 11 or 12 (rare). The general "connected to good houses and planets" line is not applied separately. | `lagna_rules.evaluate` | Open |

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

## Tithi Pravesh (added 17 Dec 2026)

Spec: `C:\Astroweathinsights\Tithi Pravesh.docx` (classes 1-4). Engine: `tithi_pravesh.py`, endpoint `POST /api/tithi-pravesh`.

| # | Topic | What the notes say | What the engine does | Code | Status |
|---|---|---|---|---|---|
| TP-1 | Which moment is the TP | "jab sun aur moon same angular distance mein aate hai" | The exact return of the birth Sun-Moon angle while the Sun is in its birth sign; if it happens twice (or not at all), the one nearest the solar return. | `tp_moment` | Open |
| TP-2 | Place of the TP chart | Not stated. | Where the person lives now (`place`/coordinates); the birth place if not given. | `build_tithi_pravesh` | Open |
| TP-3 | Vaar at the TP moment | "Jis din hua" | Weekday counted from sunrise (before sunrise = previous day); hora from sunrise/sunset of that day. | `_vedic_day`, `_hora_lord` | Open |
| TP-4 | Dagdha rashi effect | "living signification ko problem"; a retrograde planet stops it; in 6/8/12 it is good. | Houses counted from the TP lagna; living significations per house are the standard ones (house 4 mother, 7 spouse, 9 father, ...). | `DAGDHA_RASHI`, `HOUSE_PEOPLE` | Open |
| TP-5 | Functional benefic / malefic | Used but not defined. | Trikona lord (1, 5, 9) = benefic; else lord of 3/6/8/11 = malefic (Sun and Moon carry no 8th-lord blemish); else neutral. | `functional_nature` | Open |
| TP-6 | Jyotirlinga (class 3) | Sign list; Leo has no planet; Scorpio "Trimbakeshwar (Ghrishneshwar) not sure"; Pisces Trimbakeshwar. Which lagna? | Read for the TP lagna sign; Scorpio = Grishneshwar (Trimbakeshwar is Pisces). | `JYOTIRLINGA` | Open |
| TP-7 | "Highly afflicted house" | Not defined. | A house occupied or aspected by 2+ natural malefics and no natural benefic; month number = house number. | `afflicted_houses` | Open |
| TP-8 | Hora lord "natural karak tatva" | Not listed in the notes. | Standard karakatva per planet (`KARAKA`). | `KARAKA` | Open |
| TP-9 | Aspects / connections | "aspects, placements" | Parashari aspects (all 7th; Mars 4, 8; Jupiter 5, 9; Saturn 3, 10), conjunction; Rahu/Ketu conjunction only. | `aspects`, `connected_planets` | Open |
| TP-10 | Vaar/hora lord score | Class 3 table: natural, functional (birth and TP), placement, aspected by natural benefic, soft/cruel. | +1 / -1 per item; verdict very good (3+), good (1-2), mixed (0), difficult (<0). | `_planet_eval` | Open |
| TP-11 | Nakshatra ahead / behind | Same = Brahma, ahead = Vishnu, behind = Rudra. | Ahead/behind from the TP Moon's longitude minus the birth Moon's. | `nakshatra_trend` | Open |
| TP-12 | Lagna lords "mutually aache baithe" | Not defined. | Birth lagna lord counted from the TP lagna lord: 6, 8, 12 and 2 = harder year; others good. | `lagna_lords` | Open |
| TP-13 | Not yet built | Ashtakavarga birth vs TP, Tithi Ashtottari dasha, divisional charts, monthly hora lord, daily chart. | Listed in `not_included`. | — | Open |
