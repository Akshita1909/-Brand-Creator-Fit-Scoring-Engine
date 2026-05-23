"""
BrandMatch Scoring Engine
FitScore = 0.30 * audience_match + 0.25 * engagement_authenticity + 0.25 * content_alignment + 0.20 * brand_safety
"""

import pandas as pd
import numpy as np
from typing import Optional
from scoring.audience_match import compute_audience_match
from scoring.content_similarity import compute_content_alignment
from scoring.brand_safety import compute_brand_safety


def compute_engagement_authenticity(row: pd.Series) -> tuple[float, str]:
    """
    Compares creator's engagement rate vs benchmark for their subscriber count.
    Flags suspiciously high (bot activity) or suspiciously low (disengaged) rates.
    Returns (score 0-100, reason string)
    """
    subs = row["subscribers"]
    er = row["engagement_rate"]

    # Benchmark engagement rates by subscriber count
    if subs < 10_000:
        benchmark_low, benchmark_high = 0.04, 0.18
        tier = "nano"
    elif subs < 100_000:
        benchmark_low, benchmark_high = 0.02, 0.12
        tier = "micro"
    elif subs < 1_000_000:
        benchmark_low, benchmark_high = 0.01, 0.07
        tier = "mid-tier"
    else:
        benchmark_low, benchmark_high = 0.005, 0.04
        tier = "macro"

    benchmark_mid = (benchmark_low + benchmark_high) / 2

    if er > benchmark_high * 1.5:
        score = 35.0
        reason = (
            f"⚠️ Suspiciously high engagement ({er*100:.1f}%) for a {tier} creator "
            f"(expected {benchmark_low*100:.1f}–{benchmark_high*100:.1f}%). "
            "May indicate inflated metrics or bot activity."
        )
    elif er > benchmark_high:
        score = 70.0
        reason = (
            f"✅ Above-average engagement ({er*100:.1f}%) for a {tier} creator "
            f"(benchmark: {benchmark_low*100:.1f}–{benchmark_high*100:.1f}%). "
            "Strong organic audience activity."
        )
    elif er >= benchmark_low:
        # Score proportionally within range
        score = 75.0 + 25.0 * ((er - benchmark_low) / (benchmark_high - benchmark_low))
        reason = (
            f"✅ Healthy engagement rate ({er*100:.1f}%) within the normal range "
            f"for a {tier} creator ({benchmark_low*100:.1f}–{benchmark_high*100:.1f}%)."
        )
    else:
        score = 30.0
        reason = (
            f"⚠️ Below-average engagement ({er*100:.1f}%) for a {tier} creator "
            f"(expected {benchmark_low*100:.1f}–{benchmark_high*100:.1f}%). "
            "Audience may be inactive or disengaged."
        )

    return round(score, 2), reason


def score_creator(creator: pd.Series, brand_profile: dict) -> dict:
    """
    Compute full FitScore for one creator against a brand profile.
    Returns dict with total score, component scores, and reason strings.
    """
    # 1. Audience Match (30%)
    audience_score, audience_reason = compute_audience_match(creator, brand_profile)

    # 2. Engagement Authenticity (25%)
    engagement_score, engagement_reason = compute_engagement_authenticity(creator)

    # 3. Content Alignment (25%)
    content_score, content_reason = compute_content_alignment(creator, brand_profile)

    # 4. Brand Safety (20%)
    safety_score, safety_reason = compute_brand_safety(creator, brand_profile)

    # Weighted FitScore
    fit_score = (
        0.30 * audience_score
        + 0.25 * engagement_score
        + 0.25 * content_score
        + 0.20 * safety_score
    )

    fit_score = round(min(100, max(0, fit_score)), 1)

    # Top reason = the component that contributes most relative to its weight
    components = {
        "Audience Match": (audience_score, audience_reason),
        "Engagement Authenticity": (engagement_score, engagement_reason),
        "Content Alignment": (content_score, content_reason),
        "Brand Safety": (safety_score, safety_reason),
    }
    top_component = max(components, key=lambda k: components[k][0])
    top_reason = components[top_component][1]

    return {
        "channel_id": creator["channel_id"],
        "name": creator["name"],
        "subscribers": creator["subscribers"],
        "avg_views": creator["avg_views"],
        "engagement_rate": creator["engagement_rate"],
        "niche": creator["niche"],
        "country": creator["country"],
        "language": creator["language"],
        "subscriber_tier": creator.get("subscriber_tier", "unknown"),
        "contact_email": creator.get("contact_email", ""),
        "top_topics": creator.get("top_topics", ""),
        "fit_score": fit_score,
        "audience_match_score": round(audience_score, 1),
        "engagement_auth_score": round(engagement_score, 1),
        "content_alignment_score": round(content_score, 1),
        "brand_safety_score": round(safety_score, 1),
        "audience_reason": audience_reason,
        "engagement_reason": engagement_reason,
        "content_reason": content_reason,
        "safety_reason": safety_reason,
        "top_reason": top_reason,
    }


def run_match_engine(
    creators_df: pd.DataFrame,
    brand_profile: dict,
    budget_tier: str,
    top_n: int = 20,
) -> pd.DataFrame:
    """
    Score all creators and return top_n matches filtered by budget tier.
    """
    # Filter by budget tier if specified
    tier_map = {
        "nano (<₹10k)": ["nano"],
        "micro (₹10–50k)": ["micro"],
        "macro (₹50k+)": ["macro"],
        "any": ["nano", "micro", "macro"],
    }
    allowed_tiers = tier_map.get(budget_tier, ["nano", "micro", "macro"])
    filtered = creators_df[creators_df["subscriber_tier"].isin(allowed_tiers)].copy()

    # Filter out competitors if specified
    competitors = brand_profile.get("competitor_brands", [])
    if competitors:
        comp_lower = [c.strip().lower() for c in competitors if c.strip()]
        if comp_lower:
            mask = filtered["brand_history"].str.lower().apply(
                lambda h: not any(c in h for c in comp_lower)
            )
            filtered = filtered[mask]

    # Score each creator
    results = []
    for _, row in filtered.iterrows():
        scored = score_creator(row, brand_profile)
        results.append(scored)

    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values("fit_score", ascending=False).head(top_n)
    results_df = results_df.reset_index(drop=True)
    results_df.index = results_df.index + 1  # 1-based rank
    results_df.index.name = "rank"

    return results_df
