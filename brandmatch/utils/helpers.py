"""
Utility helpers for BrandMatch
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots


SCORE_DIMENSIONS = [
    "Audience Match",
    "Engagement Auth.",
    "Content Alignment",
    "Brand Safety",
]

SCORE_COLUMNS = [
    "audience_match_score",
    "engagement_auth_score",
    "content_alignment_score",
    "brand_safety_score",
]

PALETTE = [
    "#6C3EF5", "#FF6B6B", "#2ECC71", "#F39C12",
    "#3498DB", "#9B59B6", "#1ABC9C", "#E74C3C",
]

def fmt_subs(n: int) -> str:
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    elif n >= 1_000:
        return f"{n/1_000:.0f}K"
    return str(n)


def score_color(score: float) -> str:
    if score >= 75:
        return "#2ECC71"
    elif score >= 50:
        return "#F39C12"
    else:
        return "#FF6B6B"


def make_radar_chart(creator_row: pd.Series, title: str = None) -> go.Figure:
    """Single-creator radar chart."""
    scores = [creator_row.get(c, 0) for c in SCORE_COLUMNS]
    categories = SCORE_DIMENSIONS + [SCORE_DIMENSIONS[0]]  # close the loop
    values = scores + [scores[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill="toself",
        fillcolor="rgba(108,62,245,0.15)",
        line=dict(color="#6C3EF5", width=2),
        name=creator_row.get("name", "Creator"),
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], tickfont=dict(size=9)),
            angularaxis=dict(tickfont=dict(size=10)),
        ),
        showlegend=False,
        title=dict(text=title or creator_row.get("name", ""), font=dict(size=12)),
        margin=dict(l=40, r=40, t=50, b=30),
        height=280,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def make_comparison_radar(creators: list[pd.Series]) -> go.Figure:
    """Multi-creator overlay radar chart."""
    categories = SCORE_DIMENSIONS + [SCORE_DIMENSIONS[0]]

    fig = go.Figure()
    for i, row in enumerate(creators):
        scores = [row.get(c, 0) for c in SCORE_COLUMNS]
        values = scores + [scores[0]]
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=categories,
            fill="toself",
            fillcolor=f"rgba{tuple(int(PALETTE[i].lstrip('#')[j:j+2], 16) for j in (0, 2, 4)) + (0.1,)}",
            line=dict(color=PALETTE[i], width=2),
            name=row.get("name", f"Creator {i+1}"),
        ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], tickfont=dict(size=9)),
        ),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
        margin=dict(l=50, r=50, t=30, b=80),
        height=360,
        paper_bgcolor="rgba(0,0,0,0)",
        title=dict(text="Score Comparison", font=dict(size=14, color="#0F0E17")),
    )
    return fig


def make_score_bar_chart(results_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of top creators by FitScore."""
    top = results_df.head(10).copy()
    top = top.sort_values("fit_score")

    colors_list = [score_color(s) for s in top["fit_score"]]
    names = [n[:22] + "…" if len(n) > 22 else n for n in top["name"]]

    fig = go.Figure(go.Bar(
        x=top["fit_score"],
        y=names,
        orientation="h",
        marker_color=colors_list,
        text=[f"{s:.0f}" for s in top["fit_score"]],
        textposition="outside",
    ))
    fig.update_layout(
        xaxis=dict(range=[0, 115], showgrid=False, title="FitScore"),
        yaxis=dict(showgrid=False),
        height=360,
        margin=dict(l=10, r=30, t=10, b=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def make_campaign_simulator_chart(creators: list[dict], budget: float) -> go.Figure:
    """Budget allocation pie chart."""
    names = [c["name"] for c in creators]
    alloc = [c["budget_share"] for c in creators]

    fig = go.Figure(go.Pie(
        labels=names,
        values=alloc,
        hole=0.5,
        marker=dict(colors=PALETTE[:len(names)]),
        textinfo="label+percent",
        hovertemplate="%{label}<br>Budget: ₹%{value:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        height=300,
        margin=dict(l=10, r=10, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        annotations=[dict(text=f"₹{budget:,.0f}", x=0.5, y=0.5,
                          font_size=14, showarrow=False, font_color="#6C3EF5")],
    )
    return fig


def estimate_campaign_metrics(
    creators_df: pd.DataFrame,
    selected_names: list[str],
    budget: float,
) -> list[dict]:
    """
    Estimate reach, engagement, CPE for selected creators and suggest budget split.
    Budget split weighted by FitScore.
    """
    selected = creators_df[creators_df["name"].isin(selected_names)].copy()
    if selected.empty:
        return []

    total_score = selected["fit_score"].sum()
    results = []

    for _, row in selected.iterrows():
        weight = row["fit_score"] / total_score if total_score > 0 else 1 / len(selected)
        creator_budget = budget * weight

        # Estimated reach = avg_views * campaign multiplier
        multiplier = {"nano": 2.5, "micro": 1.8, "macro": 1.2}.get(
            row.get("subscriber_tier", "micro"), 1.5
        )
        estimated_reach = int(row["avg_views"] * multiplier)
        estimated_engagement = int(estimated_reach * row["engagement_rate"])
        cpe = creator_budget / max(1, estimated_engagement)

        results.append({
            "name": row["name"],
            "niche": row["niche"],
            "fit_score": row["fit_score"],
            "budget_share": creator_budget,
            "estimated_reach": estimated_reach,
            "estimated_engagement": estimated_engagement,
            "cost_per_engagement": round(cpe, 2),
            "subscriber_tier": row.get("subscriber_tier", ""),
        })

    return results
