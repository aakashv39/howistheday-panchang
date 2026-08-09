"""Category / subcategory activity taxonomy for the Muhurat search API.

25 categories, each with a compact keyword string (`activity_text`, used for
matching against the existing engines' keyword sets) and a set of specific
subcategories (the exact phrases from the source list). Picking a category
alone resolves to the category's keyword text; picking a subcategory too
combines the specific phrase with the category's keywords, giving the rule
engines both a precise signal and the broader topical matches. Category 25
("other_custom") has no subcategories - free text is classified to the
closest of the other 24 categories instead (see classify_custom_activity).
"""

import re

ACTIVITY_CATEGORIES: dict[str, dict] = {
    "growth_beginning_auspicious": {
        "display_name": "Growth, Beginning & Auspicious Work",
        "activity_text": "launch brand website ecommerce store project growth increase auspicious prosperity long-term",
        "subcategories": {
            "start_a_new_work": "Start a new work",
            "start_a_new_business": "Start a new business",
            "launch_a_brand": "Launch a brand",
            "launch_a_website_ecommerce_store": "Launch a website / e-commerce store",
            "start_a_new_project": "Start a new project",
            "start_an_activity_for_growth_increase": "Start an activity for growth/increase",
            "general_auspicious_work": "General auspicious work",
            "prosperity_growth_activity": "Prosperity / growth activity",
            "start_something_intended_to_grow": "Start something intended to grow",
            "begin_a_long_term_activity": "Begin a long-term activity",
        },
    },
    "marriage_relationship": {
        "display_name": "Marriage & Relationship",
        "activity_text": "marriage wedding engagement relationship love friends social gathering party get-together",
        "subcategories": {
            "marriage": "Marriage",
            "wedding_ceremony": "Wedding ceremony",
            "engagement_relationship_ceremony": "Engagement / relationship ceremony",
            "love_relationship_activity": "Love / relationship activity",
            "make_new_friends": "Make new friends",
            "social_gathering": "Social gathering",
            "party_get_together": "Party / get-together",
            "relationship_development": "Relationship development",
        },
    },
    "home_property": {
        "display_name": "Home & Property",
        "activity_text": "griha pravesh house construction foundation buy sell land property registration home improvement decoration permanent establishment plant trees temple",
        "subcategories": {
            "griha_pravesh": "Griha Pravesh",
            "start_house_construction": "Start house construction",
            "house_foundation": "House foundation",
            "buy_land": "Buy land",
            "buy_property": "Buy property",
            "sell_property": "Sell property",
            "property_registration": "Property registration",
            "home_improvement": "Home improvement",
            "home_decoration": "Home decoration",
            "start_permanent_establishment": "Start permanent establishment",
            "plant_trees": "Plant trees",
            "temple_construction": "Temple construction",
        },
    },
    "business_commerce": {
        "display_name": "Business & Commerce",
        "activity_text": "business shop commercial trade buy sell goods transaction expansion partnership agreement ecommerce online sale",
        "subcategories": {
            "start_business": "Start business",
            "open_shop": "Open shop",
            "launch_commercial_activity": "Launch commercial activity",
            "start_trading": "Start trading",
            "buy_sell_goods": "Buy/sell goods",
            "business_transaction": "Business transaction",
            "business_expansion": "Business expansion",
            "expand_an_existing_business": "Expand an existing business",
            "increase_business": "Increase business",
            "sign_business_agreement": "Sign business agreement",
            "start_commercial_partnership": "Start commercial partnership",
            "ecommerce_launch": "E-commerce launch",
            "first_online_sale": "First online sale",
        },
    },
    "money_investment_wealth": {
        "display_name": "Money, Investment & Wealth",
        "activity_text": "money investment banking gold precious jewellery wealth prosperity financial capital property",
        "subcategories": {
            "receive_money": "Receive money",
            "investment": "Investment",
            "banking_activity": "Banking activity",
            "buy_gold": "Buy gold",
            "buy_precious_items": "Buy precious items",
            "buy_jewellery": "Buy jewellery",
            "wealth_prosperity_activity": "Wealth/prosperity activity",
            "financial_growth": "Financial growth",
            "capital_deployment": "Capital deployment",
            "property_investment": "Property investment",
        },
    },
    "career_employment": {
        "display_name": "Career & Employment",
        "activity_text": "job position promotion career advancement authority leadership administration policy decision",
        "subcategories": {
            "start_a_new_job": "Start a new job",
            "join_a_new_position": "Join a new position",
            "promotion": "Promotion",
            "accept_a_new_position": "Accept a new position",
            "career_advancement": "Career advancement",
            "authority_leadership": "Authority / leadership",
            "administration": "Administration",
            "policy_making": "Policy making",
            "strong_professional_decision": "Strong professional decision",
        },
    },
    "travel_transportation": {
        "display_name": "Travel & Transportation",
        "activity_text": "journey travel pilgrimage vehicle car bike transportation logistics road movement",
        "subcategories": {
            "start_a_journey": "Start a journey",
            "travel": "Travel",
            "pilgrimage": "Pilgrimage",
            "vehicle_purchase": "Vehicle purchase",
            "start_using_a_vehicle": "Start using a vehicle",
            "transportation_activity": "Transportation activity",
            "logistics_activity": "Logistics activity",
            "road_construction": "Road construction",
            "movement_related_activity": "Movement-related activity",
        },
    },
    "education_learning": {
        "display_name": "Education & Learning",
        "activity_text": "education course skill learning examination study writing lecture teaching debate mantra knowledge",
        "subcategories": {
            "start_education": "Start education",
            "start_a_course": "Start a course",
            "skill_development": "Skill development",
            "learning": "Learning",
            "examination": "Examination",
            "study": "Study",
            "writing": "Writing",
            "lecture": "Lecture",
            "teaching": "Teaching",
            "debate": "Debate",
            "mantra_learning": "Mantra learning",
            "divine_knowledge": "Divine knowledge",
        },
    },
    "creative_arts_entertainment": {
        "display_name": "Creative Arts & Entertainment",
        "activity_text": "fine creative arts music singing dancing design entertainment shopping beauty picnic celebration party",
        "subcategories": {
            "fine_arts": "Fine arts",
            "creative_arts": "Creative arts",
            "music": "Music",
            "singing": "Singing",
            "dancing": "Dancing",
            "design": "Design",
            "entertainment": "Entertainment",
            "shopping": "Shopping",
            "beauty_related_activity": "Beauty-related activity",
            "creative_project": "Creative project",
            "picnic": "Picnic",
            "celebration": "Celebration",
            "party": "Party",
        },
    },
    "health_medicine": {
        "display_name": "Health & Medicine",
        "activity_text": "medical treatment medicine health hospital longevity procedure operation surgery spiritual",
        "subcategories": {
            "start_medical_treatment": "Start medical treatment",
            "take_medicine": "Take medicine",
            "medicine_related_activity": "Medicine-related activity",
            "health_improvement": "Health improvement",
            "longevity_activity": "Longevity activity",
            "longevity_mantra": "Longevity mantra",
            "medical_procedure": "Medical procedure",
            "operation": "Operation",
            "health_related_spiritual_practice": "Health-related spiritual practice",
        },
    },
    "legal_competition_victory": {
        "display_name": "Legal, Competition & Victory",
        "activity_text": "court legal case debate competition examination rally opponent strategy victory administration decision",
        "subcategories": {
            "court_case": "Court case",
            "file_a_legal_case": "File a legal case",
            "legal_action": "Legal action",
            "debate": "Debate",
            "competition": "Competition",
            "examination_competition": "Examination competition",
            "rally": "Rally",
            "opponent_related_activity": "Opponent-related activity",
            "strategy": "Strategy",
            "victory_oriented_activity": "Victory-oriented activity",
            "administration_against_opposition": "Administration against opposition",
            "strong_decision": "Strong decision",
        },
    },
    "conflict_war_destructive": {
        "display_name": "Conflict, War & Destructive Activity",
        "activity_text": "war fighting conflict aggressive military destroy remove punitive control terminate end",
        "subcategories": {
            "war": "War",
            "fighting": "Fighting",
            "conflict": "Conflict",
            "aggressive_action": "Aggressive action",
            "military_strategic_activity": "Military / strategic activity",
            "destroy_old_things": "Destroy old things",
            "end_an_unwanted_activity": "End an unwanted activity",
            "remove_something": "Remove something",
            "punitive_action": "Punitive action",
            "control_an_opponent": "Control an opponent",
            "terminate_a_conflict": "Terminate a conflict",
            "end_a_court_case": "End a court case",
        },
    },
    "technical_machinery_industrial": {
        "display_name": "Technical, Machinery & Industrial",
        "activity_text": "machinery install industrial labour welding electrical fire cooking bakery engineering technical machine",
        "subcategories": {
            "buy_machinery": "Buy machinery",
            "install_machinery": "Install machinery",
            "start_machinery": "Start machinery",
            "industrial_activity": "Industrial activity",
            "labour_intensive_work": "Labour-intensive work",
            "welding": "Welding",
            "electrical_work": "Electrical work",
            "fire_related_work": "Fire-related work",
            "cooking_bakery": "Cooking / bakery",
            "engineering_activity": "Engineering activity",
            "technical_work": "Technical work",
            "machine_operation": "Machine operation",
        },
    },
    "shopping_luxury_lifestyle": {
        "display_name": "Shopping, Luxury & Lifestyle",
        "activity_text": "shopping luxury clothes jewellery gold precious decorative home bedroom beauty products",
        "subcategories": {
            "shopping": "Shopping",
            "luxury_shopping": "Luxury shopping",
            "new_clothes": "New clothes",
            "jewellery": "Jewellery",
            "gold": "Gold",
            "precious_items": "Precious items",
            "decorative_items": "Decorative items",
            "home_decoration": "Home decoration",
            "bedroom_drawing_room_items": "Bedroom / drawing-room items",
            "beauty_products": "Beauty products",
            "luxury_products": "Luxury products",
        },
    },
    "religious_spiritual": {
        "display_name": "Religious & Spiritual",
        "activity_text": "puja religious temple donation charity fasting tapas mantra sadhana tantric spiritual purification pitru ancestor",
        "subcategories": {
            "puja": "Puja",
            "religious_work": "Religious work",
            "temple_related_activity": "Temple-related activity",
            "donation": "Donation",
            "charity": "Charity",
            "fasting": "Fasting",
            "tapas": "Tapas",
            "mantra": "Mantra",
            "sadhana": "Sadhana",
            "tantric_activity": "Tantric activity",
            "spiritual_practice": "Spiritual practice",
            "internal_purification": "Internal purification",
            "leave_bad_habits": "Leave bad habits",
            "pitru_puja": "Pitru Puja",
            "ancestor_related_activity": "Ancestor-related activity",
        },
    },
    "social_welfare_service": {
        "display_name": "Social Welfare & Service",
        "activity_text": "social service welfare charity donation public community helping",
        "subcategories": {
            "social_service": "Social service",
            "social_welfare": "Social welfare",
            "charity": "Charity",
            "donation": "Donation",
            "public_welfare_activity": "Public welfare activity",
            "community_activity": "Community activity",
            "helping_others": "Helping others",
            "service_oriented_work": "Service-oriented work",
        },
    },
    "agriculture_land_nature": {
        "display_name": "Agriculture, Land & Nature",
        "activity_text": "agriculture farming planting trees plantation land soil earth gardening permanent natural",
        "subcategories": {
            "agriculture": "Agriculture",
            "farming": "Farming",
            "planting_trees": "Planting trees",
            "plantation": "Plantation",
            "land_related_activity": "Land-related activity",
            "soil_earth_work": "Soil / earth work",
            "long_term_land_development": "Long-term land development",
            "gardening": "Gardening",
            "permanent_natural_installation": "Permanent natural installation",
        },
    },
    "construction_infrastructure": {
        "display_name": "Construction & Infrastructure",
        "activity_text": "construction building multi-storey house temple foundation road infrastructure installation upward",
        "subcategories": {
            "start_construction": "Start construction",
            "building_construction": "Building construction",
            "multi_storey_building": "Multi-storey building",
            "house_construction": "House construction",
            "temple_construction": "Temple construction",
            "foundation_work": "Foundation work",
            "road_construction": "Road construction",
            "infrastructure_project": "Infrastructure project",
            "permanent_installation": "Permanent installation",
            "upward_construction": "Upward construction",
        },
    },
    "underground_mining": {
        "display_name": "Underground & Mining",
        "activity_text": "well excavation mining underground digging earth removal",
        "subcategories": {
            "dig_a_well": "Dig a well",
            "excavation": "Excavation",
            "mining": "Mining",
            "underground_construction": "Underground construction",
            "underground_infrastructure": "Underground infrastructure",
            "digging_activity": "Digging activity",
            "earth_removal_work": "Earth-removal work",
        },
    },
    "stability_long_term": {
        "display_name": "Stability & Long-Term Establishment",
        "activity_text": "long-term permanent business establishment foundation plantation stable investment premises",
        "subcategories": {
            "long_term_business": "Long-term business",
            "permanent_business_establishment": "Permanent business establishment",
            "permanent_installation": "Permanent installation",
            "foundation": "Foundation",
            "plantation": "Plantation",
            "stable_investment": "Stable investment",
            "long_term_project": "Long-term project",
            "establishment_of_premises": "Establishment of premises",
            "activities_requiring_permanence": "Activities requiring permanence",
        },
    },
    "quick_result_short_term": {
        "display_name": "Quick Result & Short-Term Activity",
        "activity_text": "quick business marketing promotional campaign financial gain short-term purchase sale construction skill creative",
        "subcategories": {
            "quick_business_activity": "Quick business activity",
            "marketing_campaign": "Marketing campaign",
            "promotional_campaign": "Promotional campaign",
            "quick_financial_gain": "Quick financial gain",
            "quick_result_project": "Quick-result project",
            "start_a_short_term_activity": "Start a short-term activity",
            "quick_purchase_sale": "Quick purchase/sale",
            "quick_construction_start": "Quick construction start",
            "skill_development": "Skill development",
            "fine_arts_creative_activity": "Fine arts / creative activity",
        },
    },
    "celebration_happiness_social": {
        "display_name": "Celebration, Happiness & Social Events",
        "activity_text": "celebration party gathering social event happiness entertainment family friendship",
        "subcategories": {
            "celebration": "Celebration",
            "party": "Party",
            "get_together": "Get-together",
            "social_event": "Social event",
            "happiness_related_activity": "Happiness-related activity",
            "entertainment_event": "Entertainment event",
            "family_gathering": "Family gathering",
            "friendship_event": "Friendship event",
        },
    },
    "completion_removal_closure": {
        "display_name": "Completion, Removal & Closure",
        "activity_text": "complete end close legal conflict terminate destroy remove obstacles disposal closure",
        "subcategories": {
            "complete_a_task": "Complete a task",
            "end_a_project": "End a project",
            "close_a_legal_matter": "Close a legal matter",
            "end_a_conflict": "End a conflict",
            "terminate_something": "Terminate something",
            "destroy_old_things": "Destroy old things",
            "remove_obstacles": "Remove obstacles",
            "disposal": "Disposal",
            "closure_of_an_activity": "Closure of an activity",
        },
    },
    "animal_veterinary_special": {
        "display_name": "Animal / Veterinary / Special Activities",
        "activity_text": "animal veterinary care poison epidemic special medicine",
        "subcategories": {
            "four_legged_animal_related_work": "Four-legged animal-related work",
            "animal_care": "Animal care",
            "veterinary_related_activity": "Veterinary-related activity",
            "poison_related_work": "Poison-related work",
            "epidemic_control_activity": "Epidemic-control activity",
            "special_medicine_related_activity": "Special medicine-related activity",
        },
    },
    "other_custom": {
        "display_name": "Other / Custom Activity",
        "activity_text": None,
        "subcategories": {
            "other_auspicious_work": "Other auspicious work",
            "other_business_activity": "Other business activity",
            "other_personal_activity": "Other personal activity",
            "custom_activity": "Custom activity",
        },
    },
}


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def classify_custom_activity(description: str) -> str:
    """Keyword/word-overlap classification of free text into the closest
    ACTIVITY_CATEGORIES entry's activity text.

    Deterministic, no external dependency - this is currently a test/
    front-end-only flow, so word-overlap scoring is good enough rather than
    an LLM-based classifier. Falls back to "general" if nothing overlaps.
    """
    description_words = _tokenize(description or "")
    if not description_words:
        return "general"

    best_category_id: str | None = None
    best_score = 0
    for category_id, entry in ACTIVITY_CATEGORIES.items():
        if entry["activity_text"] is None:
            continue
        category_words = _tokenize(entry["activity_text"])
        score = len(description_words & category_words)
        if score > best_score:
            best_score = score
            best_category_id = category_id

    if best_category_id is None:
        return "general"
    return ACTIVITY_CATEGORIES[best_category_id]["activity_text"]


def resolve_activity_text(
    activity: str | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    custom_activity_description: str | None = None,
) -> str:
    """Resolve the activity text to feed into the rule engines.

    Precedence: explicit `activity` free-text override > `category`
    (+ optional `subcategory` for a more specific match) > "general"
    fallback. `category == "other_custom"` resolves via
    classify_custom_activity(custom_activity_description) regardless of
    `subcategory`, per the "describe your activity" flow.
    """
    if activity and activity.strip():
        return activity.strip()

    if category:
        normalized_category = category.strip().lower()
        if normalized_category == "other_custom":
            return classify_custom_activity(custom_activity_description or "")

        entry = ACTIVITY_CATEGORIES.get(normalized_category)
        if entry and entry.get("activity_text"):
            base_text = entry["activity_text"]
            if subcategory:
                sub_label = entry["subcategories"].get(subcategory.strip().lower().replace(" ", "_"))
                if sub_label:
                    return f"{sub_label.lower()} {base_text}"
            return base_text

    return "general"
