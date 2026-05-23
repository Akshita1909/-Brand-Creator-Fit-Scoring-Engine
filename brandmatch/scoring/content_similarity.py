"""
Content Alignment Scorer
Uses semantic similarity between brand category/interests and creator's content topics.
Primary: sentence-transformers (SBERT) cosine similarity
Fallback: TF-IDF cosine similarity (if model not loaded)
"""

import numpy as np
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Lazy-load SBERT to avoid startup delay
_sbert_model = None
_sbert_available = False


def _get_sbert():
    global _sbert_model, _sbert_available
    if _sbert_model is not None:
        return _sbert_model
    try:
        from sentence_transformers import SentenceTransformer
        _sbert_model = SentenceTransformer("all-MiniLM-L6-v2")
        _sbert_available = True
        return _sbert_model
    except Exception:
        _sbert_available = False
        return None


CATEGORY_KEYWORDS = {
    "fashion": "clothing apparel outfit style wardrobe fashion designer trendy streetwear lookbook",
    "food": "food cooking recipe cuisine restaurant meal nutrition diet healthy eating culinary",
    "tech": "technology gadgets software smartphone app AI machine learning hardware devices digital",
    "fitness": "fitness gym workout exercise health nutrition weight training muscle cardio yoga",
    "beauty": "beauty skincare makeup cosmetics hair nails fragrance glow self-care routine",
    "finance": "finance investing money stocks crypto savings wealth budgeting personal finance returns",
}

CAMPAIGN_GOAL_MODIFIERS = {
    "awareness": "brand visibility reach impressions exposure new audience discovery",
    "conversions": "purchase buy click conversion sale promo discount limited offer",
    "engagement": "community interaction comments likes shares discussion loyal fans",
}


def _build_brand_text(brand_profile: dict) -> str:
    """Construct a rich text representation of the brand's content expectations."""
    category = brand_profile.get("category", "")
    interests = brand_profile.get("interests", "")
    goal = brand_profile.get("campaign_goal", "awareness")
    brand_name = brand_profile.get("brand_name", "")

    category_expansion = CATEGORY_KEYWORDS.get(category, category)
    goal_expansion = CAMPAIGN_GOAL_MODIFIERS.get(goal, "")

    return f"{brand_name} {category} {category_expansion} {interests} {goal_expansion}".strip()


def _build_creator_text(creator_row) -> str:
    """Construct creator's content signal text."""
    topics = creator_row.get("top_topics", "")
    niche = creator_row.get("niche", "")
    niche_expansion = CATEGORY_KEYWORDS.get(niche, niche)
    language = creator_row.get("language", "")
    country = creator_row.get("country", "")
    return f"{niche} {niche_expansion} {topics} {language} {country}".strip()


def _tfidf_similarity(text_a: str, text_b: str) -> float:
    """Fallback: TF-IDF cosine similarity."""
    try:
        vectorizer = TfidfVectorizer(stop_words="english", min_df=1)
        tfidf = vectorizer.fit_transform([text_a, text_b])
        sim = cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0]
        return float(sim)
    except Exception:
        return 0.4


def _sbert_similarity(text_a: str, text_b: str) -> float:
    """Primary: SBERT cosine similarity."""
    model = _get_sbert()
    if model is None:
        return None
    try:
        emb = model.encode([text_a, text_b], convert_to_numpy=True)
        sim = np.dot(emb[0], emb[1]) / (np.linalg.norm(emb[0]) * np.linalg.norm(emb[1]) + 1e-9)
        return float(sim)
    except Exception:
        return None


def compute_content_alignment(creator_row, brand_profile: dict) -> tuple[float, str]:
    """
    Returns (score 0–100, plain-English reason).
    """
    brand_text = _build_brand_text(brand_profile)
    creator_text = _build_creator_text(creator_row)

    # Try SBERT first
    sim = _sbert_similarity(brand_text, creator_text)
    method = "semantic (SBERT)"

    if sim is None:
        sim = _tfidf_similarity(brand_text, creator_text)
        method = "keyword overlap"

    # SBERT scores cluster 0.2–0.9; normalise to 0–100
    # Map: 0.0 → 0, 0.3 → 30, 0.6 → 75, 0.9 → 100
    if method.startswith("semantic"):
        # Sigmoid-like stretch
        score = min(100.0, max(0.0, (sim - 0.1) / 0.7 * 100.0))
    else:
        score = min(100.0, max(0.0, sim * 100.0))

    brand_cat = brand_profile.get("category", "")
    creator_niche = creator_row.get("niche", "")
    topics_preview = ", ".join(creator_row.get("top_topics", "").split(",")[:3])

    if score >= 75:
        reason = (
            f"✅ Strong content alignment ({method}): creator's {creator_niche} content "
            f"('{topics_preview}') closely matches your {brand_cat} brand positioning."
        )
    elif score >= 50:
        reason = (
            f"🟡 Moderate content alignment ({method}): some overlap between creator's "
            f"{creator_niche} topics and your {brand_cat} category."
        )
    elif score >= 30:
        reason = (
            f"🟠 Partial content alignment ({method}): creator's {creator_niche} niche "
            f"has limited relevance to your {brand_cat} brand."
        )
    else:
        reason = (
            f"🔴 Low content alignment ({method}): creator focuses on {creator_niche} "
            f"which is quite different from your {brand_cat} brand category."
        )

    return round(score, 2), reason
