"""
Data Enricher — BrandMatch
Caches YouTube API responses in SQLite and enriches creator profiles.
This is a scaffold; replace the simulated data with real API calls.
"""

import sqlite3
import json
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

DB_PATH = Path(__file__).parent / "cache.db"
CSV_PATH = Path(__file__).parent / "seed_creators.csv"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS channel_cache (
            channel_id TEXT PRIMARY KEY,
            data TEXT NOT NULL,
            fetched_at TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS comments_cache (
            channel_id TEXT PRIMARY KEY,
            themes TEXT NOT NULL,
            fetched_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def get_cached(channel_id: str, table: str, ttl_hours: int = 24) -> dict | None:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(f"SELECT data, fetched_at FROM {table} WHERE channel_id = ?", (channel_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    fetched = datetime.fromisoformat(row[1])
    if datetime.utcnow() - fetched > timedelta(hours=ttl_hours):
        return None
    return json.loads(row[0])


def save_cache(channel_id: str, data: dict, table: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        f"INSERT OR REPLACE INTO {table} (channel_id, data, fetched_at) VALUES (?, ?, ?)",
        (channel_id, json.dumps(data), datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()


def fetch_channel_stats(channel_id: str, api_key: str) -> dict:
    """Fetch real channel stats from YouTube Data API v3."""
    cached = get_cached(channel_id, "channel_cache")
    if cached:
        return cached

    # Real implementation:
    # import requests
    # url = "https://www.googleapis.com/youtube/v3/channels"
    # params = {"part": "statistics,snippet,brandingSettings", "id": channel_id, "key": api_key}
    # resp = requests.get(url, params=params).json()
    # item = resp["items"][0]
    # data = {
    #     "subscribers": int(item["statistics"]["subscriberCount"]),
    #     "total_views": int(item["statistics"]["viewCount"]),
    #     "video_count": int(item["statistics"]["videoCount"]),
    #     "title": item["snippet"]["title"],
    #     "country": item["snippet"].get("country", "IN"),
    # }
    # save_cache(channel_id, data, "channel_cache")
    # return data

    # Simulated (remove when using real API):
    return {"note": "Simulated — replace with real YouTube API call"}


def enrich_from_csv() -> pd.DataFrame:
    """Load and return the enriched creator dataframe."""
    init_db()
    df = pd.read_csv(CSV_PATH)
    return df


if __name__ == "__main__":
    df = enrich_from_csv()
    print(f"Loaded {len(df)} creators from {CSV_PATH}")
    print(df.head(3))
