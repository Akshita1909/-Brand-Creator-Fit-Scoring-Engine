"""
Audience Match Scorer
Compares brand target audience profile with creator's known audience demographics and content topics.
Uses keyword overlap + demographic distance scoring.
"""

import numpy as np
import re
from typing import Optional


NICHE_AUDIENCE_PROFILES = {
    "fashion": {
        "age_range": (18, 30),
        "interests": ["fashion", "style", "clothing", "outfit", "wardrobe", "trends", "designer", "shopping"],
        "gender_lean": "female",
    },
    "food": {
        "age_range": (22, 40),
        "interests": ["food", "cooking", "recipes", "restaurants", "cuisine", "healthy eating", "baking", "nutrition"],
        "gender_lean": "balanced",
    },
    "tech": {
        "age_range": (18, 35),
        "interests": ["technology", "gadgets", "software", "apps", "gaming", "ai", "computers", "smartphones"],
        "gender_lean": "male",
    },
    "fitness": {
        "age_range": (18, 35),
        "interests": ["fitness", "workout", "gym", "health", "nutrition", "exercise", "weight loss", "muscle"],
        "gender_lean": "balanced",
    },
    "beauty": {
        "age_range": (16, 32),
        "interests": ["beauty", "makeup", "skincare", "cosmetics", "hair", "nails", "glow", "self-care"],
        "gender_lean": "female",
    },
    "finance": {
        "age_range": (22, 45),
        "interests": ["investing", "money", "finance", "stocks", "crypto", "savings", "wealth", "budgeting"],
        "gender_lean": "male",
    },
}


def _extract_age_range(age_text: str) -> tuple[int, int]:
    """Parse age range strings like '18-25', '18 to 25', '18-35'."""
    age_text = str(age_text).strip()
    m = re.findall(r'\d+', age_text)
    if len(m) >= 2:
        return int(m[0]), int(m[1])
    elif len(m) == 1:
        a = int(m[0])
        return a, a + 10
    return 18, 35


def _age_overlap_score(brand_min: int, brand_max: int, creator_median: int) -> float:
    """Score 0-100 based on how well creator median age fits brand target range."""
    if brand_min <= creator_median <= brand_max:
        # Bonus for being near centre
        centre = (brand_min + brand_max) / 2
        dist = abs(creator_median - centre) / max(1, (brand_max - brand_min) / 2)
        return 100.0 - dist * 20.0
    else:
        # Penalise distance outside range
        if creator_median < brand_min:
            dist = brand_min - creator_median
        else:
            dist = creator_median - brand_max
        return max(0.0, 80.0 - dist * 5.0)


def _interest_overlap_score(brand_interests: str, creator_topics: str, creator_niche: str) -> float:
    """
    Keyword overlap between brand interests and creator's topic profile.
    Also checks niche profile keywords.
    """
    brand_kws = set(re.findall(r'\w+', brand_interests.lower()))
    creator_kws = set(re.findall(r'\w+', creator_topics.lower()))

    niche_profile = NICHE_AUDIENCE_PROFILES.get(creator_niche, {})
    niche_interests = set(niche_profile.get("interests", []))

    # Union of creator signals
    creator_all = creator_kws | niche_interests

    if not brand_kws or not creator_all:
        return 50.0  # neutral if no data

    overlap = brand_kws & creator_all
    precision = len(overlap) / len(brand_kws) if brand_kws else 0
    recall = len(overlap) / len(creator_all) if creator_all else 0

    if precision + recall == 0:
        return 20.0

    f1 = 2 * precision * recall / (precision + recall)
    return round(min(100.0, f1 * 120.0), 2)  # scale up slightly


def _gender_score(brand_gender: str, female_split: float) -> float:
    """Score gender alignment."""
    brand_gender = brand_gender.lower().strip()
    if brand_gender in ("any", "all", "mixed", ""):
        return 85.0

    if brand_gender in ("female", "women", "f"):
        return 40.0 + female_split * 60.0
    elif brand_gender in ("male", "men", "m"):
        male_split = 1 - female_split
        return 40.0 + male_split * 60.0
    return 75.0  # default


def _location_score(brand_location: str, creator_country: str, creator_language: str) -> float:
    """Score geographic/language alignment."""
    brand_loc = brand_location.lower().strip()
    if not brand_loc or brand_loc in ("any", "global", "worldwide"):
        return 85.0

    # India-specific keywords
    india_terms = {"india", "indian", "in", "bharat", "hindi", "desi"}
    creator_country_lower = creator_country.lower()

    if any(t in brand_loc for t in india_terms):
        if creator_country_lower == "india":
            return 100.0
        elif creator_language.lower() == "hindi":
            return 75.0
        else:
            return 30.0

    if brand_loc in creator_country_lower or creator_country_lower in brand_loc:
        return 100.0

    return 45.0


def compute_audience_match(creator_row, brand_profile: dict) -> tuple[float, str]:
    """
    Compute audience match score (0-100) and return a plain-English explanation.
    """
    # Extract brand profile fields
    age_text = brand_profile.get("age_range", "18-35")
    brand_min, brand_max = _extract_age_range(age_text)

    brand_gender = brand_profile.get("gender", "any")
    brand_location = brand_profile.get("location", "India")
    brand_interests = brand_profile.get("interests", "")

    # Creator fields
    creator_age = creator_row.get("audience_age_median", 25)
    female_split = creator_row.get("audience_gender_split_female", 0.5)
    creator_country = creator_row.get("country", "India")
    creator_language = creator_row.get("language", "Hindi")
    creator_topics = creator_row.get("top_topics", "")
    creator_niche = creator_row.get("niche", "")

    # Component scores
    age_score = _age_overlap_score(brand_min, brand_max, int(creator_age))
    gender_score = _gender_score(brand_gender, float(female_split))
    location_score = _location_score(brand_location, creator_country, creator_language)
    interest_score = _interest_overlap_score(brand_interests, creator_topics, creator_niche)

    # Weighted combination
    final_score = (
        0.30 * age_score
        + 0.20 * gender_score
        + 0.20 * location_score
        + 0.30 * interest_score
    )
    final_score = round(min(100, max(0, final_score)), 2)

    # Generate reason
    parts = []

    if age_score >= 75:
        parts.append(f"creator's audience (median age {int(creator_age)}) aligns with your target age {brand_min}–{brand_max}")
    else:
        parts.append(f"creator's audience skews age {int(creator_age)}, slightly outside your {brand_min}–{brand_max} target")

    if gender_score >= 75:
        female_pct = round(female_split * 100)
        parts.append(f"gender split ({female_pct}% female) fits your targeting")
    
    if location_score >= 85:
        parts.append(f"audience is primarily {creator_country}-based, matching your location preference")
    
    if interest_score >= 60:
        parts.append(f"content topics resonate with '{brand_interests[:40]}' interests")
    elif interest_score < 30:
        parts.append("content topics have limited overlap with your brand interests")

    reason = "Audience match: " + "; ".join(parts) + "." if parts else "Moderate audience alignment with brand target."

    return final_score, reason
