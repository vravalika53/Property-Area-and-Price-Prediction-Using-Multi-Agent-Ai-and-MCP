
import asyncio
import json
from datetime import datetime, timezone

from fastmcp import Client


SQUAREYARDS_MCP_URL = "https://sy-mcp.squareyards.com/mcp/external"


async def search_live_properties(
    location: str,
    budget_lakhs: float = 0,
    bedrooms: int = 0,
    listing_type: str = "Sale",
    limit: int = 10,
):
    """
    Search live property listings through Square Yards MCP.
    """

    # Validate inputs
    if not location or not location.strip():
        return {
            "error": "Please provide a valid location."
        }

    limit = max(1, min(limit, 50))

    # Build Square Yards search arguments
    arguments = {
        "listingType": listing_type,
        "location": location.strip(),
        "page": 1,
        "size": 50,
        "sort": "price_low",
    }

    if budget_lakhs > 0:
        arguments["budget"] = int(budget_lakhs * 100000)

    if bedrooms > 0:
        arguments["bedrooms"] = f"{bedrooms} BHK"

    try:
        async with Client(SQUAREYARDS_MCP_URL) as client:

            result = await client.call_tool(
                "search_properties",
                arguments
            )

            if result.is_error:
                return {
                    "error": "Square Yards property search failed.",
                    "details": str(result.content),
                }

            # Extract response data
            if result.data is not None:
                data = result.data
            else:
                text_items = [
                    item.text
                    for item in result.content
                    if hasattr(item, "text")
                ]

                if not text_items:
                    return {
                        "error": "No usable response received from Square Yards."
                    }

                try:
                    data = json.loads(text_items[0])
                except json.JSONDecodeError:
                    return {
                        "error": "Could not parse Square Yards response.",
                        "details": text_items[0],
                    }

            # Confirm expected response structure
            if not isinstance(data, dict):
                return {
                    "error": "Unexpected response format from Square Yards.",
                    "details": str(data),
                }

            # Preserve original platform count
            platform_total = data.get("total", 0)

            # Extract listings
            listings = data.get("listings", [])

            if not isinstance(listings, list):
                return {
                    "error": "Invalid listings format received from Square Yards."
                }

            requested_location = " ".join(location.strip().casefold().split())
            compact_location = "".join(ch for ch in requested_location if ch.isalnum())

            def compact(value):
                return "".join(ch for ch in str(value or "").casefold() if ch.isalnum())

            # Do not maintain a locality allowlist. Match provider locality/city
            # names dynamically, tolerating punctuation/spacing variants.
            is_city_search = any(
                compact(item.get("city")) == compact_location
                for item in listings if isinstance(item, dict)
            )
            if not is_city_search:
                matched = [
                    item for item in listings
                    if isinstance(item, dict)
                    and (compact_location in compact(item.get("locality"))
                         or compact(item.get("locality")) in compact_location)
                ]
                # Some provider responses already apply locality filtering but
                # omit locality in individual rows; retain those only if the
                # response itself contains no locality fields at all.
                has_locality_fields = any(isinstance(x, dict) and x.get("locality") for x in listings)
                listings = matched if has_locality_fields else listings

            # Return only the requested number of listings
            filtered_listings = listings[:limit]

            return {
                "source": "Square Yards MCP",
                "search_filters": arguments,
                "platform_total": platform_total,
                "locality_match_count_on_page": len(listings),
                "returned_count": len(filtered_listings),
                "result": filtered_listings,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            }

    except Exception as e:
        return {
            "error": "Unable to connect to Square Yards MCP.",
            "details": str(e),
        }


if __name__ == "__main__":

    result = asyncio.run(
        search_live_properties(
            location="Kukatpally",
            budget_lakhs=70,
            bedrooms=2,
            listing_type="Sale",
            limit=5,
        )
    )

    print(json.dumps(result, indent=2, default=str))
