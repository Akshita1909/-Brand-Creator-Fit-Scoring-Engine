"""
Brand Safety Scorer
Evaluates toxicity rate of creator's comment section and controversy signals.
Returns score 0–100 (higher = safer) and a plain-English explanation.
"""

import numpy as np


TOXICITY_THRESHOLDS = {
    "safe": 0.03,       # < 3% toxic comments
    "acceptable": 0.06, # 3–6%
    "risky": 0.10,      # 6–10%
    "unsafe": 1.0,      # > 10%
}

BRAND_CATEGORY_SENSITIVITY = {
    "finance": 1.2,   # finance brands need high safety
    "beauty": 1.1,
    "fitness": 1.0,
    "fashion": 0.9,
    "food": 0.85,
    "tech": 0.8,      # tech brands slightly more tolerant
}


def _toxicity_score(toxicity_rate: float, sensitivity_multiplier: float) -> tuple[float, str]:
    adjusted_rate = toxicity_rate * sensitivity_multiplier

    if adjusted_rate < TOXICITY_THRESHOLDS["safe"]:
        score = 95.0
        label = "very low"
        detail = "Comments are overwhelmingly positive and constructive."
    elif adjusted_rate < TOXICITY_THRESHOLDS["acceptable"]:
        score = 78.0
        label = "low"
        detail = "Occasional negative comments but well within acceptable range."
    elif adjusted_rate < TOXICITY_THRESHOLDS["risky"]:
        score = 50.0
        label = "moderate"
        detail = "Noticeable toxicity in comments — may attract negative brand association."
    else:
        score = 20.0
        label = "high"
        detail = "High toxicity rate — brand association risk is significant."

    reason = f"Toxicity rate {toxicity_rate*100:.1f}% is {label}. {detail}"
    return score, reason


def _controversy_score(controversy_flag: int) -> tuple[float, str]:
    if controversy_flag == 0:
        return 100.0, "No controversy signals detected in recent video titles."
    else:
        return 25.0, "⚠️ Controversy detected in recent content — review before partnership."


def _brand_history_score(creator_row, brand_profile: dict) -> tuple[float, str]:
    """Check if creator has worked with competitor brands."""
    brand_history = str(creator_row.get("brand_history", "")).lower()
    competitors = brand_profile.get("competitor_brands", [])
    brand_category = brand_profile.get("category", "").lower()

    if not competitors:
        # Check if creator has worked with same-category brands (possible conflict)
        if brand_category and brand_category in brand_history:
            return 70.0, f"Creator has promoted {brand_category} brands before — category familiarity but potential conflict."
        return 90.0, "No competitor brand history found."

    conflicts = [c.strip().lower() for c in competitors if c.strip().lower() in brand_history]
    if conflicts:
        return 30.0, f"⚠️ Creator has previously promoted competitor brand(s): {', '.join(conflicts)}."
    return 90.0, "No competitor brand conflicts found in creator's history."


def compute_brand_safety(creator_row, brand_profile: dict) -> tuple[float, str]:
    """
    Returns (score 0–100, explanation string).
    Higher score = safer for brand.
    """
    toxicity_rate = float(creator_row.get("toxicity_rate", 0.04))
    controversy_flag = int(creator_row.get("controversy_flag", 0))
    brand_category = brand_profile.get("category", "tech")

    sensitivity = BRAND_CATEGORY_SENSITIVITY.get(brand_category, 1.0)

    tox_score, tox_reason = _toxicity_score(toxicity_rate, sensitivity)
    con_score, con_reason = _controversy_score(controversy_flag)
    hist_score, hist_reason = _brand_history_score(creator_row, brand_profile)

    # Weighted combination
    final_score = 0.45 * tox_score + 0.35 * con_score + 0.20 * hist_score
    final_score = round(min(100, max(0, final_score)), 2)

    if final_score >= 80:
        overall = "✅ Brand-safe creator."
    elif final_score >= 60:
        overall = "🟡 Moderate brand safety — review content before committing."
    else:
        overall = "🔴 Brand safety risk — proceed with caution."

    reason = f"{overall} {tox_reason} {con_reason} {hist_reason}"
    return final_score, reason
