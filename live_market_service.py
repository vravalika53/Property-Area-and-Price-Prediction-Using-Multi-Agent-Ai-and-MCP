
"""Live listing analytics. All metrics are calculated from current provider listings."""

from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any

from backend.squareyards_client import search_live_properties
from backend.postgres_service import save_live_listings


# 1. Convert provider values into numeric values
def _num(value: Any):
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).lower().replace(",", "").replace("₹", "").strip()

    match = re.search(r"\d+(?:\.\d+)?", text)

    if not match:
        return None

    number = float(match.group())

    if re.search(r"(?:cr|crore)\s*$", text):
        return number * 10000000

    if re.search(r"(?:l|lac|lakh)\s*$", text):
        return number * 100000

    return number


# 2. Normalize Square Yards property listings
def normalize_listing(item: dict) -> dict:

    area = _num(
        item.get("areaSqft")
        or item.get("area_sqft")
        or item.get("superArea")
        or item.get("carpetArea")
    )

    price = _num(
        item.get("price")
        or item.get("totalPrice")
        or item.get("priceInRupees")
    )

    ppsf = _num(
        item.get("pricePerSqft")
        or item.get("price_per_sqft")
    )

    # Convert plain numeric prices below 100000 into rupees
    if price is not None and price > 0 and price < 100000:
        price *= 100000

    if ppsf is None and price and area and area > 0:
        ppsf = price / area

    if (price is None or price <= 0) and ppsf and area and area > 0:
        price = ppsf * area

    bhk_raw = (
        item.get("bhk")
        or item.get("bedrooms")
        or item.get("bedroom")
    )

    bhk_match = re.search(r"\d+", str(bhk_raw or ""))

    return {
        "title": (
            item.get("projectName")
            or item.get("title")
            or item.get("propertyName")
            or "Property listing"
        ),
        "locality": item.get("locality") or item.get("location") or "",
        "city": item.get("city") or "Hyderabad",
        "bedrooms": int(bhk_match.group()) if bhk_match else None,
        "area_sqft": area,
        "price_rupees": price,
        "price_lakhs": round(price / 100000, 2) if price else None,
        "price_per_sqft": round(ppsf, 2) if ppsf else None,
        "listing_type": item.get("listingType") or "Sale",
        "url": (
            item.get("url")
            or item.get("detailUrl")
            or item.get("propertyUrl")
        ),
        "raw": item,
    }


# 3. Fetch current live property listings
async def fetch_live_listings(
    location: str,
    bedrooms: int = 0,
    budget_lakhs: float = 0,
    limit: int = 50,
    listing_type: str = "Sale"
) -> dict:

    if not location or not location.strip():
        return {
            "error": "Enter a Hyderabad locality to retrieve live listings."
        }

    fetched_at = datetime.now(timezone.utc)

    response = await search_live_properties(
        location=location,
        budget_lakhs=budget_lakhs,
        bedrooms=bedrooms,
        listing_type=listing_type,
        limit=max(1, min(limit, 50)),
    )

    if response.get("error"):
        return {
            **response,
            "retrieved_at": fetched_at.isoformat(),
            "source": "Square Yards MCP"
        }

    raw = response.get("result", [])

    normalized = [
        normalize_listing(x)
        for x in raw
        if isinstance(x, dict)
    ]

    cache = save_live_listings(
        raw,
        location,
        fetched_at
    )

    return {
        **response,
        "normalized_listings": normalized,
        "retrieved_at": fetched_at.isoformat(),
        "source": "Square Yards MCP live listings",
        "cache": cache,
    }


# 4. Estimate property price using live comparables
async def estimate_live_price(
    location: str,
    area_sqft: float,
    bedrooms: int
) -> dict:

    live = await fetch_live_listings(
        location,
        bedrooms=bedrooms,
        limit=50,
        listing_type="Sale"
    )

    if live.get("error"):
        return live

    valid = [
        x for x in live.get("normalized_listings", [])
        if x.get("price_per_sqft")
        and x["price_per_sqft"] > 0
    ]

    if len(valid) < 3:
        return {
            "error": (
                f"Only {len(valid)} usable live comparable listings "
                f"were found in {location}. At least 3 are required "
                "for a reasonable estimate."
            ),
            "location": location,
            "comparable_count": len(valid),
            "source": live.get("source"),
            "retrieved_at": live.get("retrieved_at"),
            "live_listing_count": live.get("returned_count", 0),
            "cache": live.get("cache"),
        }

    rates = sorted(
        x["price_per_sqft"] for x in valid
    )

    if len(rates) % 2:
        median_rate = rates[len(rates) // 2]
    else:
        median_rate = (
            rates[len(rates) // 2 - 1]
            + rates[len(rates) // 2]
        ) / 2

    estimate_rupees = median_rate * float(area_sqft)

    comparable_prices = [
        x["price_lakhs"]
        for x in valid
        if x.get("price_lakhs") is not None
    ]

    return {
        "estimated_price_lakhs": round(
            estimate_rupees / 100000, 2
        ),
        "estimated_price_rupees": round(estimate_rupees),
        "median_price_per_sqft": round(median_rate, 2),
        "comparable_count": len(valid),
        "live_listing_count": live.get(
            "returned_count", len(valid)
        ),
        "comparable_price_min_lakhs": (
            round(min(comparable_prices), 2)
            if comparable_prices else None
        ),
        "comparable_price_max_lakhs": (
            round(max(comparable_prices), 2)
            if comparable_prices else None
        ),
        "location": location,
        "area_sqft": area_sqft,
        "bedrooms": bedrooms,
        "source": live.get("source"),
        "retrieved_at": live.get("retrieved_at"),
        "cache": live.get("cache"),
        "disclaimer": (
            "Estimate calculated from current Square Yards "
            "asking-price comparables using median price per sq.ft. "
            "Asking prices are not registered transaction prices "
            "or a certified valuation."
        ),
    }


# 5. Analyze locality using current live listings
async def analyze_live_market(location: str) -> dict:

    live = await fetch_live_listings(
        location,
        limit=50,
        listing_type="Sale"
    )

    if live.get("error"):
        return live

    listings = live.get("normalized_listings", [])

    prices = [
        x["price_lakhs"]
        for x in listings
        if x.get("price_lakhs")
        and x["price_lakhs"] > 0
    ]

    rates = [
        x["price_per_sqft"]
        for x in listings
        if x.get("price_per_sqft")
        and x["price_per_sqft"] > 0
    ]

    areas = [
        x["area_sqft"]
        for x in listings
        if x.get("area_sqft")
        and x["area_sqft"] > 0
    ]

    if not prices:
        return {
            "error": (
                f"Square Yards returned {len(listings)} listings "
                f"for {location}, but no usable price values "
                "were available for live market analysis."
            ),
            "location": location,
            "property_count": len(listings),
            "source": live.get("source"),
            "retrieved_at": live.get("retrieved_at"),
            "cache": live.get("cache"),
        }

    prices_sorted = sorted(prices)
    rates_sorted = sorted(rates)

    def median(arr):
        if not arr:
            return None

        middle = len(arr) // 2

        if len(arr) % 2:
            return arr[middle]

        return (
            arr[middle - 1] + arr[middle]
        ) / 2

    return {
        "location_query": location,
        "property_count": len(listings),
        "priced_listing_count": len(prices),
        "average_price_lakhs": round(
            sum(prices) / len(prices), 2
        ),
        "median_price_lakhs": round(
            median(prices_sorted), 2
        ),
        "minimum_price_lakhs": round(min(prices), 2),
        "maximum_price_lakhs": round(max(prices), 2),
        "average_area_sqft": (
            round(sum(areas) / len(areas), 1)
            if areas else None
        ),
        "median_price_per_sqft": (
            round(median(rates_sorted), 2)
            if rates_sorted else None
        ),
        "source": live.get("source"),
        "retrieved_at": live.get("retrieved_at"),
        "cache": live.get("cache"),
        "disclaimer": (
            "Statistics describe currently retrieved asking-price "
            "listings, not completed sale transactions. Coverage "
            "depends on the provider response and filters."
        ),
    }
