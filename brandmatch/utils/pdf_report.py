"""
PDF Report Generator for BrandMatch
Generates a branded PDF shortlist report using ReportLab.
"""

import io
from datetime import datetime
import pandas as pd

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm, cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, KeepTogether
    )
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


BRAND_PURPLE = colors.HexColor("#6C3EF5")
BRAND_DARK = colors.HexColor("#0F0E17")
BRAND_ACCENT = colors.HexColor("#FF6B6B")
BRAND_LIGHT = colors.HexColor("#F8F7FF")
BRAND_GRAY = colors.HexColor("#8B8FA8")
BRAND_GREEN = colors.HexColor("#2ECC71")


def _score_color(score: float):
    if score >= 75:
        return BRAND_GREEN
    elif score >= 50:
        return colors.HexColor("#F39C12")
    else:
        return BRAND_ACCENT


def generate_pdf_report(
    results_df: pd.DataFrame,
    brand_profile: dict,
    selected_indices: list = None,
) -> bytes:
    """
    Generate a PDF report for selected creators.
    Returns PDF as bytes.
    """
    if not REPORTLAB_AVAILABLE:
        raise ImportError("reportlab is not installed. Run: pip install reportlab")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Header ─────────────────────────────────────────────────────────────────
    title_style = ParagraphStyle(
        "BrandMatchTitle",
        parent=styles["Heading1"],
        fontSize=28,
        textColor=BRAND_PURPLE,
        spaceAfter=4,
        fontName="Helvetica-Bold",
    )
    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=12,
        textColor=BRAND_GRAY,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=9,
        textColor=BRAND_DARK,
        spaceAfter=4,
        leading=14,
    )
    reason_style = ParagraphStyle(
        "Reason",
        parent=styles["Normal"],
        fontSize=8,
        textColor=BRAND_GRAY,
        spaceAfter=2,
        leading=12,
        leftIndent=10,
    )
    section_style = ParagraphStyle(
        "Section",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=BRAND_DARK,
        spaceAfter=6,
        fontName="Helvetica-Bold",
    )

    story.append(Paragraph("🎯 BrandMatch", title_style))
    story.append(Paragraph("AI Brand-Creator Fit Scoring Report", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=BRAND_PURPLE, spaceAfter=12))

    # ── Brand Summary ───────────────────────────────────────────────────────────
    story.append(Paragraph("Campaign Brief", section_style))
    brand_data = [
        ["Brand", brand_profile.get("brand_name", "—")],
        ["Category", brand_profile.get("category", "—").title()],
        ["Campaign Goal", brand_profile.get("campaign_goal", "—").title()],
        ["Budget Tier", brand_profile.get("budget_tier", "—")],
        ["Target Audience", f"{brand_profile.get('age_range','—')} • {brand_profile.get('gender','—')} • {brand_profile.get('location','—')}"],
        ["Interests", brand_profile.get("interests", "—")[:80]],
        ["Report Date", datetime.now().strftime("%d %B %Y, %H:%M")],
    ]
    brand_table = Table(brand_data, colWidths=[45 * mm, 120 * mm])
    brand_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), BRAND_LIGHT),
        ("TEXTCOLOR", (0, 0), (0, -1), BRAND_PURPLE),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E0DFF0")),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, BRAND_LIGHT]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(brand_table)
    story.append(Spacer(1, 12))

    # ── Results Table ───────────────────────────────────────────────────────────
    story.append(Paragraph("Creator Shortlist", section_style))

    display_df = results_df
    if selected_indices:
        display_df = results_df[results_df.index.isin(selected_indices)]

    # Summary table
    table_data = [["#", "Creator", "Niche", "Subs", "ER%", "FitScore"]]
    for rank, row in display_df.iterrows():
        subs = row["subscribers"]
        subs_fmt = f"{subs/1e6:.1f}M" if subs >= 1e6 else f"{subs/1e3:.0f}K"
        er = f"{row['engagement_rate']*100:.1f}%"
        fit = f"{row['fit_score']:.0f}"
        table_data.append([
            str(rank), row["name"], row["niche"].title(),
            subs_fmt, er, fit
        ])

    summary_table = Table(table_data, colWidths=[10*mm, 45*mm, 28*mm, 22*mm, 18*mm, 22*mm])
    ts = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_PURPLE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E0DFF0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
        ("ALIGN", (3, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])
    # Colour FitScore column
    for i, (rank, row) in enumerate(display_df.iterrows(), 1):
        c = _score_color(row["fit_score"])
        ts.add("TEXTCOLOR", (5, i), (5, i), c)
        ts.add("FONTNAME", (5, i), (5, i), "Helvetica-Bold")

    summary_table.setStyle(ts)
    story.append(summary_table)
    story.append(Spacer(1, 16))

    # ── Creator Detail Cards ────────────────────────────────────────────────────
    story.append(Paragraph("Creator Deep-Dives", section_style))

    for rank, row in display_df.iterrows():
        subs = row["subscribers"]
        subs_fmt = f"{subs/1e6:.1f}M" if subs >= 1e6 else f"{subs/1e3:.0f}K"

        card_elements = []

        # Creator name + score header
        header_data = [[
            Paragraph(f"<b>#{rank} — {row['name']}</b>", ParagraphStyle(
                "CardHeader", fontSize=12, textColor=BRAND_DARK, fontName="Helvetica-Bold"
            )),
            Paragraph(f"<b>FitScore: {row['fit_score']:.0f}/100</b>", ParagraphStyle(
                "ScoreHeader", fontSize=12, textColor=_score_color(row["fit_score"]),
                fontName="Helvetica-Bold", alignment=TA_RIGHT
            )),
        ]]
        header_table = Table(header_data, colWidths=[100*mm, 65*mm])
        header_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        card_elements.append(header_table)

        # Stats row
        stats_data = [[
            f"📍 {row['country']}  |  🗣 {row['language']}  |  📺 {subs_fmt} subscribers  |  "
            f"👁 {int(row['avg_views']):,} avg views  |  💬 {row['engagement_rate']*100:.1f}% ER  |  "
            f"🏷 {row['niche'].title()}"
        ]]
        stats_table = Table(stats_data, colWidths=[165*mm])
        stats_table.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("TEXTCOLOR", (0, 0), (-1, -1), BRAND_GRAY),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        card_elements.append(stats_table)

        # Score breakdown
        score_data = [
            ["Dimension", "Score", "Analysis"],
            ["🎯 Audience Match (30%)", f"{row['audience_match_score']:.0f}/100",
             Paragraph(row.get("audience_reason", "")[:120], reason_style)],
            ["💬 Engagement Auth. (25%)", f"{row['engagement_auth_score']:.0f}/100",
             Paragraph(row.get("engagement_reason", "")[:120], reason_style)],
            ["📝 Content Alignment (25%)", f"{row['content_alignment_score']:.0f}/100",
             Paragraph(row.get("content_reason", "")[:120], reason_style)],
            ["🛡 Brand Safety (20%)", f"{row['brand_safety_score']:.0f}/100",
             Paragraph(row.get("safety_reason", "")[:120], reason_style)],
        ]
        score_table = Table(score_data, colWidths=[48*mm, 20*mm, 97*mm])
        score_style = TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_DARK),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E0DFF0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ])
        # Colour score cells
        score_vals = [
            row["audience_match_score"], row["engagement_auth_score"],
            row["content_alignment_score"], row["brand_safety_score"]
        ]
        for i, sv in enumerate(score_vals, 1):
            score_style.add("TEXTCOLOR", (1, i), (1, i), _score_color(sv))
            score_style.add("FONTNAME", (1, i), (1, i), "Helvetica-Bold")
        score_table.setStyle(score_style)
        card_elements.append(score_table)

        # Contact
        card_elements.append(Paragraph(
            f"✉️  {row.get('contact_email', 'N/A')}   |   🏷 Topics: {row.get('top_topics','')[:60]}",
            ParagraphStyle("Contact", fontSize=7.5, textColor=BRAND_GRAY, spaceBefore=4, spaceAfter=8)
        ))
        card_elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#E0DFF0"), spaceAfter=10))

        story.append(KeepTogether(card_elements))

    # ── Footer ──────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=1, color=BRAND_PURPLE))
    story.append(Paragraph(
        f"Generated by <b>BrandMatch</b> — AI Brand-Creator Fit Scoring Engine  |  {datetime.now().strftime('%d %b %Y')}",
        ParagraphStyle("Footer", fontSize=8, textColor=BRAND_GRAY, alignment=TA_CENTER, spaceBefore=6)
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
