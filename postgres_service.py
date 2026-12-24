"""PostgreSQL cache for live Square Yards property listings.

This module stores only provider responses fetched at runtime. It never reads
or uses the historical training CSV/model for predictions or market analysis.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any

from dotenv import load_dotenv
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS live_property_listings (
    listing_key TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    provider_listing_id TEXT,
    locality TEXT,
    listing_type TEXT,
    price_rupees NUMERIC,
    area_sqft NUMERIC,
    bedrooms INTEGER,
    price_per_sqft NUMERIC,
    raw_listing JSONB NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL,
    search_location TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_live_property_locality
    ON live_property_listings (lower(locality));
CREATE INDEX IF NOT EXISTS idx_live_property_fetched
    ON live_property_listings (fetched_at DESC);
"""


def _connect():
    if not DATABASE_URL:
        return None
    try:
        import psycopg2
        return psycopg2.connect(DATABASE_URL, connect_timeout=8)
    except Exception as exc:
        raise RuntimeError(f"PostgreSQL connection failed: {exc}") from exc


def ensure_schema() -> bool:
    conn = _connect()
    if conn is None:
        return False
    try:
        with conn, conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
        return True
    finally:
        conn.close()


def _number(value: Any):
    if value is None:
        return None
    try:
        if isinstance(value, (int, float)):
            return float(value)
        import re
        raw = str(value).lower().strip()
        match = re.search(r"\d+(?:\.\d+)?", raw.replace(",", ""))
        if not match:
            return None
        number = float(match.group())
        if re.search(r"(?:cr|crore)\s*$", raw):
            return number * 10000000
        if re.search(r"(?:l|lac|lakh)\s*$", raw):
            return number * 100000
        return number
    except (TypeError, ValueError):
        return None


def _listing_values(item: dict, fetched_at: datetime, search_location: str):
    provider_id = str(item.get("id") or item.get("listingId") or item.get("propertyId") or "")
    locality = str(item.get("locality") or item.get("location") or search_location)
    area = _number(item.get("areaSqft") or item.get("area_sqft") or item.get("superArea") or item.get("carpetArea"))
    price = _number(item.get("price") or item.get("totalPrice") or item.get("priceInRupees"))
    ppsf = _number(item.get("pricePerSqft") or item.get("price_per_sqft"))
    if price is not None and price > 0 and price < 100000:
        # Some feeds encode price in lakh units; provider listing `price` is
        # usually rupees, so only treat small numeric values as lakh values.
        price *= 100000
    if (ppsf is None or ppsf <= 0) and price and area and area > 0:
        ppsf = price / area
    if (price is None or price <= 0) and ppsf and area and area > 0:
        price = ppsf * area
    bhk = item.get("bedrooms") or item.get("bhk") or item.get("bedroom")
    try:
        bedrooms = int(str(bhk).lower().replace("bhk", "").strip())
    except (TypeError, ValueError):
        bedrooms = None
    identity = provider_id or json.dumps(item, sort_keys=True, default=str)
    key = hashlib.sha256(f"squareyards:{identity}".encode()).hexdigest()
    return (key, "Square Yards MCP", provider_id or None, locality,
            str(item.get("listingType") or "Sale"), price, area, bedrooms,
            ppsf, json.dumps(item, default=str), fetched_at, search_location)


def save_live_listings(listings: list[dict], search_location: str, fetched_at: datetime | None = None) -> dict:
    fetched_at = fetched_at or datetime.now(timezone.utc)
    if not DATABASE_URL:
        return {"saved": 0, "configured": False, "message": "DATABASE_URL is not configured; live results are shown but not cached."}
    conn = _connect()
    if conn is None:
        return {"saved": 0, "configured": False}
    try:
        with conn, conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
            saved = 0
            for item in listings:
                if not isinstance(item, dict):
                    continue
                cur.execute("""
                    INSERT INTO live_property_listings
                    (listing_key, provider, provider_listing_id, locality, listing_type,
                     price_rupees, area_sqft, bedrooms, price_per_sqft, raw_listing,
                     fetched_at, search_location)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s)
                    ON CONFLICT (listing_key) DO UPDATE SET
                      raw_listing=EXCLUDED.raw_listing,
                      price_rupees=EXCLUDED.price_rupees,
                      area_sqft=EXCLUDED.area_sqft,
                      price_per_sqft=EXCLUDED.price_per_sqft,
                      fetched_at=EXCLUDED.fetched_at,
                      search_location=EXCLUDED.search_location
                """, _listing_values(item, fetched_at, search_location))
                saved += 1
        return {"saved": saved, "configured": True, "message": "Live listings cached in PostgreSQL."}
    finally:
        conn.close()


def load_recent_live_listings(location: str, limit: int = 100) -> list[dict]:
    """Read only recent cached provider listings (last 24 hours)."""
    if not DATABASE_URL:
        return []
    conn = _connect()
    if conn is None:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT raw_listing FROM live_property_listings
                WHERE lower(locality) LIKE lower(%s)
                  AND fetched_at >= NOW() - INTERVAL '24 hours'
                ORDER BY fetched_at DESC LIMIT %s
            """, (f"%{location.strip()}%", max(1, min(limit, 500))))
            return [row[0] if isinstance(row[0], dict) else json.loads(row[0]) for row in cur.fetchall()]
    finally:
        conn.close()
