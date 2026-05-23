"""
BrandMatch — AI Brand-Creator Fit Scoring Engine
Main Streamlit Application
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from pathlib import Path

from scoring.engine import run_match_engine
from utils.helpers import (
    fmt_subs, score_color, make_radar_chart, make_comparison_radar,
    make_score_bar_chart, make_campaign_simulator_chart, estimate_campaign_metrics,
    SCORE_COLUMNS, SCORE_DIMENSIONS,
)

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BrandMatch | AI Creator Scoring",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Inter:wght@300;400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

h1, h2, h3, h4 {
    font-family: 'Space Grotesk', sans-serif !important;
}

.main { background-color: #F8F7FF; }

.stApp { background: linear-gradient(135deg, #F8F7FF 0%, #EDE9FF 100%); }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F0E17 0%, #1A1830 100%) !important;
    border-right: 1px solid #2D2B4E;
}
section[data-testid="stSidebar"] * { color: #E8E5FF !important; }
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stTextInput label,
section[data-testid="stSidebar"] .stSlider label { color: #A89FCC !important; font-size: 12px !important; }
section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {
    color: #6C3EF5 !important; font-size: 13px !important; letter-spacing: 1px; text-transform: uppercase;
}

/* Score ring */
.score-ring {
    display: inline-flex; align-items: center; justify-content: center;
    width: 64px; height: 64px; border-radius: 50%;
    font-weight: 700; font-size: 18px; font-family: 'Space Grotesk', sans-serif;
}

/* Creator card */
.creator-card {
    background: white;
    border-radius: 16px;
    padding: 20px;
    border: 1px solid #E8E5FF;
    box-shadow: 0 2px 12px rgba(108,62,245,0.06);
    transition: transform 0.2s, box-shadow 0.2s;
    margin-bottom: 16px;
}
.creator-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(108,62,245,0.12);
}

/* Metric tile */
.metric-tile {
    background: white;
    border-radius: 12px;
    padding: 16px 20px;
    border: 1px solid #E8E5FF;
    text-align: center;
}
.metric-value {
    font-size: 28px;
    font-weight: 700;
    font-family: 'Space Grotesk', sans-serif;
    color: #6C3EF5;
}
.metric-label {
    font-size: 12px;
    color: #8B8FA8;
    margin-top: 2px;
}

/* Reason pill */
.reason-text {
    font-size: 12px;
    color: #5A5880;
    background: #F0EEFF;
    border-radius: 8px;
    padding: 6px 10px;
    margin-top: 6px;
    line-height: 1.5;
}

/* Tab overrides */
.stTabs [role="tab"] {
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600;
}

/* Score badge */
.score-badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-weight: 700;
    font-size: 14px;
    font-family: 'Space Grotesk', sans-serif;
}

/* Divider */
.section-divider {
    height: 1px;
    background: linear-gradient(90deg, #6C3EF5 0%, transparent 100%);
    margin: 24px 0;
}

/* Avatar placeholder */
.avatar-placeholder {
    width: 52px; height: 52px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px; font-weight: 700;
    font-family: 'Space Grotesk', sans-serif;
    color: white;
    flex-shrink: 0;
}
</style>
""", unsafe_allow_html=True)


# ── Data Loading ─────────────────────────────────────────────────────────────
@st.cache_data
def load_creators() -> pd.DataFrame:
    csv_path = Path(__file__).parent / "data" / "seed_creators.csv"
    df = pd.read_csv(csv_path)
    df["brand_history"] = df["brand_history"].fillna("")
    df["top_topics"] = df["top_topics"].fillna("")
    df["toxicity_rate"] = df["toxicity_rate"].fillna(0.04)
    df["controversy_flag"] = df["controversy_flag"].fillna(0).astype(int)
    return df


creators_df = load_creators()

AVATAR_COLORS = ["#6C3EF5", "#FF6B6B", "#2ECC71", "#F39C12", "#3498DB", "#E91E8C", "#00BCD4", "#FF5722"]


def avatar_html(name: str, idx: int) -> str:
    color = AVATAR_COLORS[idx % len(AVATAR_COLORS)]
    initials = "".join(p[0].upper() for p in name.split()[:2])
    return f'<div class="avatar-placeholder" style="background:{color}">{initials}</div>'


def score_badge_html(score: float) -> str:
    color = score_color(score)
    return f'<span class="score-badge" style="background:{color}22; color:{color}; border:1.5px solid {color}">{score:.0f}</span>'


def niche_emoji(niche: str) -> str:
    return {"fashion": "👗", "food": "🍜", "tech": "💻", "fitness": "💪", "beauty": "✨", "finance": "📈"}.get(niche, "🎯")


# ── Sidebar — Brand Input ─────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🎯 BrandMatch")
    st.markdown("*AI-Powered Creator Scoring*")
    st.markdown("---")

    st.markdown("### 🏢 Brand Profile")
    brand_name = st.text_input("Brand Name", value="Zudio", placeholder="e.g. Mamaearth")
    category = st.selectbox("Category", ["fashion", "food", "tech", "fitness", "finance", "beauty"])
    campaign_goal = st.selectbox("Campaign Goal", ["awareness", "conversions", "engagement"])
    budget_tier = st.selectbox("Budget Tier", [
        "nano (<₹10k)", "micro (₹10–50k)", "macro (₹50k+)", "any"
    ])

    st.markdown("### 👥 Target Audience")
    age_range = st.select_slider("Age Range", options=list(range(13, 66)), value=(18, 28))
    age_range_str = f"{age_range[0]}-{age_range[1]}"
    gender = st.selectbox("Primary Gender", ["any", "female", "male"])
    location = st.text_input("Location", value="India", placeholder="e.g. India, Mumbai, Urban")
    interests = st.text_input("Interests / Keywords", value="style, streetwear, affordable fashion",
                               placeholder="e.g. healthy eating, vegan, organic")

    st.markdown("### 🚫 Brand Safety")
    competitor_text = st.text_area("Competitor Brands to Avoid", placeholder="One per line...", height=70)
    competitors = [c.strip() for c in competitor_text.splitlines() if c.strip()]

    st.markdown("---")
    run_btn = st.button("🚀 Find Creators", type="primary", use_container_width=True)


# ── Build Brand Profile ───────────────────────────────────────────────────────
brand_profile = {
    "brand_name": brand_name,
    "category": category,
    "campaign_goal": campaign_goal,
    "budget_tier": budget_tier,
    "age_range": age_range_str,
    "gender": gender,
    "location": location,
    "interests": interests,
    "competitor_brands": competitors,
}

# ── Session State ─────────────────────────────────────────────────────────────
if "results" not in st.session_state:
    st.session_state.results = None
if "selected_for_compare" not in st.session_state:
    st.session_state.selected_for_compare = []
if "selected_for_sim" not in st.session_state:
    st.session_state.selected_for_sim = []


# ── Hero Header ───────────────────────────────────────────────────────────────
col_logo, col_title = st.columns([1, 8])
with col_title:
    st.markdown("""
    <div style='padding: 8px 0 4px 0'>
        <h1 style='margin:0; font-size:2.4rem; color:#0F0E17; font-family:"Space Grotesk",sans-serif'>
            🎯 BrandMatch
        </h1>
        <p style='margin:0; color:#8B8FA8; font-size:1rem'>
            AI Brand-Creator Fit Scoring Engine — Replace gut-feel with data-driven match scores
        </p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)

# ── Run Scoring ───────────────────────────────────────────────────────────────
if run_btn or st.session_state.results is not None:
    if run_btn:
        with st.spinner("🧠 Scoring creators using AI…"):
            results = run_match_engine(creators_df, brand_profile, budget_tier, top_n=20)
            st.session_state.results = results

    results = st.session_state.results

    if results is None or len(results) == 0:
        st.warning("No creators found for your filters. Try changing the budget tier or removing competitor filters.")
        st.stop()

    # ── Summary Metrics ───────────────────────────────────────────────────────
    avg_score = results["fit_score"].mean()
    top_score = results["fit_score"].max()
    safe_count = (results["brand_safety_score"] >= 70).sum()
    high_eng = (results["engagement_auth_score"] >= 75).sum()

    m1, m2, m3, m4, m5 = st.columns(5)
    for col, val, label in [
        (m1, f"{len(results)}", "Creators Matched"),
        (m2, f"{avg_score:.0f}", "Avg FitScore"),
        (m3, f"{top_score:.0f}", "Top Score"),
        (m4, str(safe_count), "Brand-Safe"),
        (m5, str(high_eng), "High Engagement"),
    ]:
        with col:
            st.markdown(f"""
            <div class='metric-tile'>
                <div class='metric-value'>{val}</div>
                <div class='metric-label'>{label}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Tabs ──────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs(["📋 Ranked Results", "📊 Compare", "🚀 Campaign Simulator", "📥 Export"])

    # ─── Tab 1: Ranked Results ────────────────────────────────────────────────
    with tab1:
        left_col, right_col = st.columns([3, 2])

        with left_col:
            st.markdown("### Top Creator Matches")
            for rank, row in results.iterrows():
                sc = score_color(row["fit_score"])
                niche_e = niche_emoji(row["niche"])
                subs_fmt = fmt_subs(row["subscribers"])

                st.markdown(f"""
                <div class="creator-card">
                    <div style="display:flex; align-items:center; gap:14px; margin-bottom:10px">
                        {avatar_html(row['name'], rank-1)}
                        <div style="flex:1">
                            <div style="font-weight:700; font-size:15px; color:#0F0E17; font-family:'Space Grotesk',sans-serif">
                                #{rank} {row['name']}
                            </div>
                            <div style="font-size:12px; color:#8B8FA8; margin-top:2px">
                                {niche_e} {row['niche'].title()} • 📍 {row['country']} • 🗣 {row['language']}
                            </div>
                        </div>
                        <div style="text-align:right">
                            {score_badge_html(row['fit_score'])}
                            <div style="font-size:10px; color:#8B8FA8; margin-top:4px">FitScore</div>
                        </div>
                    </div>
                    <div style="display:flex; gap:20px; margin-bottom:10px; flex-wrap:wrap">
                        <span style="font-size:12px; color:#5A5880">👥 <b>{subs_fmt}</b> subs</span>
                        <span style="font-size:12px; color:#5A5880">👁 <b>{fmt_subs(row['avg_views'])}</b> avg views</span>
                        <span style="font-size:12px; color:#5A5880">💬 <b>{row['engagement_rate']*100:.1f}%</b> ER</span>
                        <span style="font-size:12px; color:#5A5880">🏷 {row['subscriber_tier'].title()}</span>
                    </div>
                    <div style="display:flex; gap:8px; margin-bottom:8px; flex-wrap:wrap">
                        <span style="font-size:11px; background:#F0EEFF; color:#6C3EF5; padding:3px 8px; border-radius:10px">
                            🎯 Audience {row['audience_match_score']:.0f}
                        </span>
                        <span style="font-size:11px; background:#FFF3E0; color:#F39C12; padding:3px 8px; border-radius:10px">
                            💬 Engagement {row['engagement_auth_score']:.0f}
                        </span>
                        <span style="font-size:11px; background:#E8F8F0; color:#2ECC71; padding:3px 8px; border-radius:10px">
                            📝 Content {row['content_alignment_score']:.0f}
                        </span>
                        <span style="font-size:11px; background:#FDECEA; color:#E74C3C; padding:3px 8px; border-radius:10px">
                            🛡 Safety {row['brand_safety_score']:.0f}
                        </span>
                    </div>
                    <div class="reason-text">💡 {row['top_reason'][:160]}</div>
                </div>
                """, unsafe_allow_html=True)

        with right_col:
            st.markdown("### Score Overview")
            st.plotly_chart(make_score_bar_chart(results), use_container_width=True, config={"displayModeBar": False})

            st.markdown("### Score Breakdown — Top Creator")
            top_row = results.iloc[0]
            st.plotly_chart(make_radar_chart(top_row, f"#{1} {top_row['name']}"),
                            use_container_width=True, config={"displayModeBar": False})

    # ─── Tab 2: Compare ───────────────────────────────────────────────────────
    with tab2:
        st.markdown("### Side-by-Side Comparison")
        st.caption("Select up to 3 creators to compare")

        creator_names = list(results["name"])
        selected_compare = st.multiselect(
            "Choose creators to compare",
            options=creator_names,
            default=creator_names[:3],
            max_selections=3,
        )

        if selected_compare:
            compare_rows = [results[results["name"] == n].iloc[0] for n in selected_compare]

            # Radar chart
            st.plotly_chart(make_comparison_radar(compare_rows), use_container_width=True,
                            config={"displayModeBar": False})

            # Side-by-side stat cards
            cols = st.columns(len(compare_rows))
            for col, (i, row) in zip(cols, enumerate(compare_rows)):
                with col:
                    sc = score_color(row["fit_score"])
                    st.markdown(f"""
                    <div class='creator-card' style='border-top: 4px solid {AVATAR_COLORS[i]}'>
                        <div style='text-align:center; margin-bottom:12px'>
                            {avatar_html(row['name'], i)}
                            <div style='font-weight:700; margin-top:8px; font-family:"Space Grotesk",sans-serif'>{row['name']}</div>
                            <div style='font-size:11px; color:#8B8FA8'>{row['niche'].title()} • {row['country']}</div>
                        </div>
                        <div style='text-align:center; margin-bottom:12px'>
                            <div style='font-size:36px; font-weight:800; color:{sc}; font-family:"Space Grotesk",sans-serif'>{row['fit_score']:.0f}</div>
                            <div style='font-size:11px; color:#8B8FA8'>FitScore</div>
                        </div>
                        <table style='width:100%; font-size:12px; border-collapse:collapse'>
                            <tr><td style='color:#8B8FA8; padding:3px 0'>Subscribers</td><td style='text-align:right; font-weight:600'>{fmt_subs(row['subscribers'])}</td></tr>
                            <tr><td style='color:#8B8FA8; padding:3px 0'>Avg Views</td><td style='text-align:right; font-weight:600'>{fmt_subs(row['avg_views'])}</td></tr>
                            <tr><td style='color:#8B8FA8; padding:3px 0'>Eng. Rate</td><td style='text-align:right; font-weight:600'>{row['engagement_rate']*100:.1f}%</td></tr>
                            <tr><td style='color:#8B8FA8; padding:3px 0'>Audience Match</td><td style='text-align:right; font-weight:600'>{row['audience_match_score']:.0f}/100</td></tr>
                            <tr><td style='color:#8B8FA8; padding:3px 0'>Content Align</td><td style='text-align:right; font-weight:600'>{row['content_alignment_score']:.0f}/100</td></tr>
                            <tr><td style='color:#8B8FA8; padding:3px 0'>Brand Safety</td><td style='text-align:right; font-weight:600'>{row['brand_safety_score']:.0f}/100</td></tr>
                        </table>
                        <div class='reason-text' style='margin-top:10px'>💡 {row['top_reason'][:120]}</div>
                    </div>
                    """, unsafe_allow_html=True)

    # ─── Tab 3: Campaign Simulator ─────────────────────────────────────────────
    with tab3:
        st.markdown("### 🚀 Campaign Simulator")
        st.caption("Select creators and set your budget to see projected ROI")

        sim_creators = st.multiselect(
            "Select creators for campaign (max 3)",
            options=list(results["name"]),
            default=list(results["name"])[:3],
            max_selections=3,
        )

        budget = st.number_input(
            "Total Campaign Budget (₹)",
            min_value=1000, max_value=10_000_000,
            value=50_000, step=5_000,
            format="%d"
        )

        if sim_creators and budget > 0:
            sim_data = estimate_campaign_metrics(results, sim_creators, budget)

            if sim_data:
                total_reach = sum(d["estimated_reach"] for d in sim_data)
                total_eng = sum(d["estimated_engagement"] for d in sim_data)
                avg_cpe = budget / max(1, total_engagement := total_eng)

                s1, s2, s3, s4 = st.columns(4)
                for col, val, lbl, note in [
                    (s1, f"₹{budget:,.0f}", "Campaign Budget", ""),
                    (s2, fmt_subs(total_reach), "Projected Reach", "estimated views"),
                    (s3, fmt_subs(total_eng), "Est. Engagement", "likes + comments"),
                    (s4, f"₹{avg_cpe:.2f}", "Avg Cost/Engagement", ""),
                ]:
                    with col:
                        st.markdown(f"""
                        <div class='metric-tile'>
                            <div class='metric-value'>{val}</div>
                            <div class='metric-label'>{lbl}</div>
                            <div style='font-size:10px; color:#bbb'>{note}</div>
                        </div>""", unsafe_allow_html=True)

                st.markdown("<br>", unsafe_allow_html=True)

                # Budget allocation
                lcol, rcol = st.columns([1, 1])
                with lcol:
                    st.markdown("#### Budget Allocation")
                    st.plotly_chart(
                        make_campaign_simulator_chart(sim_data, budget),
                        use_container_width=True,
                        config={"displayModeBar": False},
                    )

                with rcol:
                    st.markdown("#### Creator Breakdown")
                    for d in sim_data:
                        pct = d["budget_share"] / budget * 100
                        st.markdown(f"""
                        <div class='creator-card' style='padding:14px 18px; margin-bottom:10px'>
                            <div style='display:flex; justify-content:space-between; align-items:center'>
                                <div>
                                    <div style='font-weight:700; font-size:14px'>{d['name']}</div>
                                    <div style='font-size:11px; color:#8B8FA8'>{d['niche'].title()} • FitScore {d['fit_score']:.0f}</div>
                                </div>
                                <div style='text-align:right'>
                                    <div style='font-weight:700; color:#6C3EF5'>₹{d['budget_share']:,.0f}</div>
                                    <div style='font-size:11px; color:#8B8FA8'>{pct:.0f}% of budget</div>
                                </div>
                            </div>
                            <div style='margin-top:8px; display:flex; gap:16px; font-size:12px; color:#5A5880'>
                                <span>👁 ~{fmt_subs(d['estimated_reach'])} reach</span>
                                <span>💬 ~{fmt_subs(d['estimated_engagement'])} eng.</span>
                                <span>💰 ₹{d['cost_per_engagement']:.1f} CPE</span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

    # ─── Tab 4: Export ─────────────────────────────────────────────────────────
    with tab4:
        st.markdown("### 📥 Export Shortlist")

        export_names = st.multiselect(
            "Select creators for PDF report",
            options=list(results["name"]),
            default=list(results["name"])[:5],
        )

        col_csv, col_pdf = st.columns(2)

        with col_csv:
            st.markdown("#### CSV Export")
            csv_data = results.to_csv(index=True)
            st.download_button(
                label="⬇️ Download Full Results (CSV)",
                data=csv_data,
                file_name=f"brandmatch_{brand_name.lower().replace(' ','_')}_results.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with col_pdf:
            st.markdown("#### PDF Report")
            if st.button("📄 Generate PDF Report", use_container_width=True):
                with st.spinner("Generating PDF…"):
                    try:
                        from utils.pdf_report import generate_pdf_report
                        selected_idx = [
                            results[results["name"] == n].index[0]
                            for n in export_names if n in results["name"].values
                        ]
                        pdf_bytes = generate_pdf_report(results, brand_profile, selected_idx)
                        st.download_button(
                            label="⬇️ Download PDF",
                            data=pdf_bytes,
                            file_name=f"brandmatch_{brand_name.lower().replace(' ','_')}_report.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
                        st.success("PDF ready!")
                    except Exception as e:
                        st.error(f"PDF generation error: {e}")

        st.markdown("---")
        st.markdown("#### Preview Selected Creators")
        if export_names:
            preview = results[results["name"].isin(export_names)][
                ["name", "niche", "subscribers", "engagement_rate", "fit_score",
                 "audience_match_score", "engagement_auth_score", "content_alignment_score", "brand_safety_score"]
            ].copy()
            preview["subscribers"] = preview["subscribers"].apply(fmt_subs)
            preview["engagement_rate"] = preview["engagement_rate"].apply(lambda x: f"{x*100:.1f}%")
            st.dataframe(preview, use_container_width=True)

else:
    # ── Landing State ─────────────────────────────────────────────────────────
    st.markdown("""
    <div style='text-align:center; padding:60px 20px'>
        <div style='font-size:64px; margin-bottom:16px'>🎯</div>
        <h2 style='font-family:"Space Grotesk",sans-serif; color:#0F0E17; font-size:2rem'>
            Find Your Perfect Creator Match
        </h2>
        <p style='color:#8B8FA8; font-size:1.1rem; max-width:560px; margin:0 auto 32px'>
            Fill in your brand profile in the sidebar and click <b>Find Creators</b> to get
            AI-powered, explainable match scores for 1,000+ creators across 6 niches.
        </p>
        <div style='display:flex; gap:20px; justify-content:center; flex-wrap:wrap'>
            <div style='background:white; border-radius:16px; padding:20px 28px; border:1px solid #E8E5FF; min-width:160px'>
                <div style='font-size:32px; font-weight:800; color:#6C3EF5; font-family:"Space Grotesk",sans-serif'>30%</div>
                <div style='font-size:13px; color:#8B8FA8; margin-top:4px'>Audience Match</div>
            </div>
            <div style='background:white; border-radius:16px; padding:20px 28px; border:1px solid #E8E5FF; min-width:160px'>
                <div style='font-size:32px; font-weight:800; color:#F39C12; font-family:"Space Grotesk",sans-serif'>25%</div>
                <div style='font-size:13px; color:#8B8FA8; margin-top:4px'>Engagement Auth.</div>
            </div>
            <div style='background:white; border-radius:16px; padding:20px 28px; border:1px solid #E8E5FF; min-width:160px'>
                <div style='font-size:32px; font-weight:800; color:#2ECC71; font-family:"Space Grotesk",sans-serif'>25%</div>
                <div style='font-size:13px; color:#8B8FA8; margin-top:4px'>Content Alignment</div>
            </div>
            <div style='background:white; border-radius:16px; padding:20px 28px; border:1px solid #E8E5FF; min-width:160px'>
                <div style='font-size:32px; font-weight:800; color:#FF6B6B; font-family:"Space Grotesk",sans-serif'>20%</div>
                <div style='font-size:13px; color:#8B8FA8; margin-top:4px'>Brand Safety</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### How It Works")
    c1, c2, c3, c4 = st.columns(4)
    steps = [
        ("1️⃣", "Define Brand", "Set your category, target audience, and campaign goal"),
        ("2️⃣", "AI Scoring", "1000+ creators scored across 4 weighted dimensions"),
        ("3️⃣", "Compare", "Side-by-side radar charts with plain-English explanations"),
        ("4️⃣", "Simulate", "Project reach, engagement, and optimal budget splits"),
    ]
    for col, (icon, title, desc) in zip([c1, c2, c3, c4], steps):
        with col:
            st.markdown(f"""
            <div class='creator-card' style='text-align:center'>
                <div style='font-size:28px'>{icon}</div>
                <div style='font-weight:700; margin:8px 0 4px; font-family:"Space Grotesk",sans-serif'>{title}</div>
                <div style='font-size:12px; color:#8B8FA8'>{desc}</div>
            </div>
            """, unsafe_allow_html=True)
