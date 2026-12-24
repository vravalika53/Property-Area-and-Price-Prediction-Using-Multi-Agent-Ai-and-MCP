"""EstateAI MCP tools backed by live Square Yards MCP and OpenStreetMap."""
import sys
from pathlib import Path

from fastmcp import FastMCP
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.live_market_service import fetch_live_listings, estimate_live_price, analyze_live_market
from backend.postgres_service import load_recent_live_listings
from backend.google_maps_service import search_location, find_nearby_places

mcp = FastMCP("EstateAI-Live-Property-Tools")

@mcp.tool()
def search_properties(location: str, max_budget_lakhs: float = 0, bedrooms: int = 0, property_type: str = "", limit: int = 10) -> dict:
    """Search current property listings through Square Yards MCP."""
    return fetch_live_listings(location, bedrooms, max_budget_lakhs, limit, "Sale")

@mcp.tool()
def predict_property_price(area_sqft: float, bedrooms: int, location: str, property_type: str = "Apartment") -> dict:
    """Estimate price from live comparable asking-price listings; no historical ML model is used."""
    return estimate_live_price(location, area_sqft, bedrooms)

@mcp.tool()
def analyze_location(location: str) -> dict:
    """Analyze current Square Yards asking-price listings for a locality."""
    return analyze_live_market(location)

@mcp.tool()
def get_property_details(property_id: str) -> dict:
    """Look up a recently cached live listing by its provider listing ID."""
    for item in load_recent_live_listings("", 500):
        pid = str(item.get("id") or item.get("listingId") or item.get("propertyId") or "")
        if pid == property_id:
            return {"property": item, "source": "PostgreSQL cache of Square Yards MCP", "cache_window": "24 hours"}
    return {"error": "Listing ID was not found in the recent live-listing cache. Search the locality again."}

@mcp.tool()
def compare_properties(property_ids: list[str]) -> dict:
    """Compare live listings present in the recent PostgreSQL cache."""
    wanted = {str(x) for x in property_ids[:10]}
    found = []
    # The cache lookup requires a locality; query the most recent records globally.
    try:
        from backend.postgres_service import DATABASE_URL, _connect
        conn = _connect()
        if conn:
            with conn.cursor() as cur:
                cur.execute("SELECT raw_listing FROM live_property_listings WHERE fetched_at >= NOW() - INTERVAL '24 hours' ORDER BY fetched_at DESC LIMIT 500")
                for (row,) in cur.fetchall():
                    pid = str(row.get("id") or row.get("listingId") or row.get("propertyId") or "")
                    if pid in wanted:
                        found.append(row)
            conn.close()
    except Exception as exc:
        return {"error": f"PostgreSQL cache lookup failed: {exc}"}
    return {"requested": list(wanted), "found": len(found), "properties": found, "source": "Recent Square Yards MCP listings cached in PostgreSQL"}

@mcp.tool()
def find_nearby_amenities(location: str, radius_meters: int = 2000) -> dict:
    """Find nearby facilities using OpenStreetMap / Overpass."""
    radius = max(100, min(radius_meters, 5000))
    try:
        loc = search_location(location)
        if "latitude" not in loc:
            return {"error": f"Could not geocode location: {location}", "details": loc}
        places = find_nearby_places(loc["latitude"], loc["longitude"], radius=radius)
        return {"searched_location": location, "matched_location": loc["name"], "latitude": loc["latitude"], "longitude": loc["longitude"], "radius_meters": radius, "count": len(places), "nearby_places": places[:50], "source": "OpenStreetMap / Overpass"}
    except Exception as exc:
        return {"error": "Unable to retrieve nearby amenities.", "details": str(exc)}

if __name__ == "__main__":
    mcp.run()
