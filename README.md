#  BrandMatch — AI Brand-Creator Fit Scoring Engine

##  Architecture

```
brandmatch/
├── app.py                    # Streamlit UI (sidebar + 4 tabs)
├── scoring/
│   ├── engine.py             # FitScore orchestrator
│   ├── audience_match.py     # Demographic + interest overlap (30%)
│   ├── content_similarity.py # SBERT semantic similarity (25%)
│   └── brand_safety.py       # Toxicity + controversy scoring (20%)
├── data/
│   └── seed_creators.csv     # 1,000 creator profiles across 6 niches
├── utils/
│   ├── helpers.py            # Plotly charts, campaign simulator math
│   └── pdf_report.py         # ReportLab PDF export
├── requirements.txt
└── README.md
```

---

##  Scoring Algorithm

**FitScore (0–100)** = weighted average of 4 dimensions:

| Dimension | Weight | Method |
|---|---|---|
| Audience Match | 30% | Age overlap + gender alignment + location + keyword interests |
| Engagement Authenticity | 25% | ER vs subscriber-tier benchmark; flags bots & dead audiences |
| Content Alignment | 25% | SBERT cosine similarity (falls back to TF-IDF) |
| Brand Safety | 20% | Toxicity rate + controversy flag + competitor brand history |

Every score comes with a **plain-English reason string** explaining *why* a creator ranked where they did.

---

##  Quick Start

```bash
# 1. Clone / unzip
cd brandmatch

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
streamlit run app.py
```

> **Note:** The first run downloads the `all-MiniLM-L6-v2` SBERT model (~80 MB). Subsequent runs are instant.
> If SBERT is unavailable, scoring falls back to TF-IDF automatically.

---

## ✨ Features

### 1. Brand Input Form (Sidebar)
- Brand name, category (fashion / food / tech / fitness / finance / beauty)
- Target audience: age range, gender, location, interests
- Campaign goal: awareness / conversions / engagement
- Budget tier: nano / micro / macro
- Optional: competitor brands to avoid

### 2. Creator Database
- 1,000 creators across 6 niches
- Enriched with: `audience_age_median`, `audience_gender_split_female`, `brand_history`, `toxicity_rate`, `controversy_flag`

### 3. Results Dashboard (Tab 1)
- Ranked creator cards with avatar, stats, score breakdown pills
- Each card includes a "💡 Why this match" plain-English reason
- Score overview bar chart + top creator radar chart

### 4. Comparison View (Tab 2)
- Select up to 3 creators
- Overlay radar chart across all 4 scoring dimensions
- Side-by-side stat cards

### 5. Campaign Simulator (Tab 3)
- Select creators + set budget
- Projects: reach, engagement, cost-per-engagement
- Optimal budget split weighted by FitScore
- Pie chart visualization

### 6. Export (Tab 4)
- CSV download of full results
- PDF report (ReportLab) with branded creator cards, score breakdowns, reason strings

---

##  Creator Dataset Schema

| Column | Type | Description |
|---|---|---|
| channel_id | str | Simulated YouTube channel ID |
| name | str | Creator name |
| subscribers | int | Subscriber count |
| avg_views | int | Average views per video |
| engagement_rate | float | Likes+comments / views |
| niche | str | fashion / food / tech / fitness / beauty / finance |
| top_topics | str | Comma-separated topic keywords |
| country | str | Creator country |
| language | str | Primary content language |
| contact_email | str | Simulated contact |
| audience_age_median | int | Median audience age |
| audience_gender_split_female | float | % female audience |
| brand_history | str | Past brand category partnerships |
| toxicity_rate | float | Estimated comment toxicity (0–1) |
| controversy_flag | int | 0 = clean, 1 = controversy detected |
| subscriber_tier | str | nano / micro / macro |

---

##  Extending BrandMatch

### Add Real YouTube Data
Replace `seed_creators.csv` with data from the YouTube Data API v3. The `data/enricher.py` scaffold shows how to add API caching via SQLite.

### Swap NLP Models
In `scoring/content_similarity.py`, change the model name:
```python
_sbert_model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")  # multilingual
```

### Add More Niches
Extend `NICHE_AUDIENCE_PROFILES` in `audience_match.py` and `CATEGORY_KEYWORDS` in `content_similarity.py`.

---

##  Dependencies

```
streamlit==1.32.0
pandas==2.2.1
scikit-learn==1.4.1.post1
sentence-transformers==2.6.1
plotly==5.20.0
reportlab==4.1.0
numpy==1.26.4
torch==2.2.1
transformers==4.39.3
Pillow==10.2.0
```

---

## License

MIT — built for D2C brands, marketing agencies, and influencer platforms.
<img width="1280" height="800" alt="01_dashboard" src="https://github.com/user-attachments/assets/0144457e-eec0-4202-be99-4c143266e0f1" />
[brandmatch.zip](https://github.com/user-attachments/files/28167814/brandmatch.zip)
<img width="1280" height="800" alt="04_scoring" src="https://github.com/user-attachments/assets/b049b83a-3496-40a7-b7cb-e9a1d9f77e9e" />
<img width="1280" height="800" alt="03_simulator" src="https://github.com/user-attachments/assets/932dbbe3-f79e-40d4-a159-ad3f1a8c5ba7" />
<img width="1280" height="800" alt="02_comparison" src="https://github.com/user-attachments/assets/aad8db23-86e2-4310-a94d-4994a9086de4" />

