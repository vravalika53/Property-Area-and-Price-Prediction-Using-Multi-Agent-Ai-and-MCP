
import re
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END

from backend.agents.property_search_agent import PropertySearchAgent
from backend.agents.price_prediction_agent import PricePredictionAgent
from backend.agents.market_analysis_agent import MarketAnalysisAgent


# 1. Shared workflow state
class EstateAIState(TypedDict, total=False):
    query: str
    agent: str
    result: Any
    message: str
    extracted_filters: dict


# 2. Initialize agents
search_agent = PropertySearchAgent()
price_agent = PricePredictionAgent()
market_agent = MarketAnalysisAgent()


# 3. Extract locality dynamically (no hardcoded locality allowlist)
def extract_location(query: str):
    """Extract a free-form locality from natural-language queries.

    Examples: 'in Uppal', 'at LB Nagar', 'near Sainikpuri'.
    This intentionally does not restrict users to a fixed locality list.
    """
    text = (query or "").strip()
    if not text:
        return ""

    # Stop before property attributes, budgets, or other query clauses.
    stop_words = (
        r"with|having|area|under|below|less\s+than|upto|up\s+to|"
        r"budget|for|and|price|locality|bedrooms?|bhk"
    )
    area_unit = r"(?:sq\.?\s*ft\.?|sqft|square\s+feet)"
    pattern = (
        r"\b(?:in|at|near|around)\s+(.+?)"
        r"(?=\s+(?:" + stop_words + r")\b"
        r"|\s+\d+(?:\.\d+)?\s*" + area_unit + r"\b"
        r"|[,;]|$)"
    )

    matches = list(re.finditer(pattern, text, flags=re.IGNORECASE))
    if not matches:
        return ""

    # The last location phrase is usually the actual property locality.
    location = matches[-1].group(1).strip(" \t,.;:-")
    location = re.sub(r"\s+(?:Hyderabad|Telangana|India)$", "", location, flags=re.IGNORECASE)
    location = re.sub(r"^(?:the\s+)?(?:locality\s+of\s+)", "", location, flags=re.IGNORECASE)
    return location.strip().title()


# 4. Extract bedrooms
def extract_bedrooms(query: str):
    match = re.search(
        r"(\d+)\s*(?:bhk|bedrooms?)",
        query.lower()
    )

    return int(match.group(1)) if match else 0


# 5. Extract budget in lakhs
def extract_budget(query: str):
    match = re.search(
        r"(?:under|below|within|less than|upto|up to)"
        r"\s*₹?\s*(\d+(?:\.\d+)?)"
        r"\s*(?:lakhs?|l)?",
        query.lower()
    )

    return float(match.group(1)) if match else 0


# 6. Detect nearby amenities requests
def is_amenity_query(query: str):
    keywords = [
        "nearby",
        "hospital",
        "school",
        "college",
        "railway",
        "amenities",
        "supermarket",
        "metro station",
    ]

    return any(
        word in query.lower()
        for word in keywords
    )


# 7. Supervisor routing
def route_query(state: EstateAIState):
    query = state.get("query", "").lower()

    # Nearby amenities
    if is_amenity_query(query):
        return "property_search"

    # Price prediction
    if any(word in query for word in [
        "predict",
        "estimate",
        "price prediction",
    ]):
        return "price_prediction"

    # Market analysis
    if any(word in query for word in [
        "market",
        "average price",
        "analyze",
        "trends",
        "property rates",
        "rental yield",
    ]):
        return "market_analysis"

    # Live property search
    if any(word in query for word in [
        "find",
        "search",
        "show",
        "list",
        "recommend",
        "properties",
        "apartments",
        "flats",
    ]):
        return "property_search"

    return "unknown"


# 8. Property Search Agent node
def property_search_node(state: EstateAIState):
    query = state.get("query", "")

    location = extract_location(query)

    # Nearby amenities request
    if is_amenity_query(query):

        if not location:
            return {
                "agent": "Property Search Agent",
                "message": "Please specify a locality for nearby amenities.",
            }

        result = search_agent.nearby_amenities(location)

        return {
            "agent": "Property Search Agent",
            "result": result,
        }

    # Live property search
    bedrooms = extract_bedrooms(query)
    budget = extract_budget(query)

    if not location:
        return {
            "agent": "Property Search Agent",
            "message": (
                "Please specify a locality for live property search. "
                "Example: Find 2 BHK properties in "
                "Kukatpally under 70 lakhs."
            ),
        }

    result = search_agent.search(
        location=location,
        budget=budget,
        bedrooms=bedrooms,
        limit=10,
        listing_type="Sale",
    )

    return {
        "agent": "Property Search Agent",
        "result": result,
        "extracted_filters": {
            "location": location,
            "bedrooms": bedrooms,
            "maximum_budget_lakhs": budget,
            "listing_type": "Sale",
        },
    }


# 9. Price Prediction Agent node
async def price_prediction_node(state: EstateAIState):
    query = state.get("query", "")

    area_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:"
        r"sq\.?\s*ft\.?|sqft|square\s+feet"
        r")\b",
        query,
        flags=re.IGNORECASE,
    )

    bedrooms = extract_bedrooms(query)
    location = extract_location(query)

    missing = []
    if not location:
        missing.append("Hyderabad locality")
    if not area_match:
        missing.append("area in square feet")
    if not bedrooms:
        missing.append("number of bedrooms (BHK)")

    if missing:
        return {
            "agent": "Price Prediction Agent",
            "message": "Please provide " + ", ".join(missing) + ". "
                       "Example: Predict the price of a 2 BHK property "
                       "in Uppal with 1200 sqft area.",
        }

    area_sqft = float(area_match.group(1))
    result = await price_agent.predict(
        area_sqft=area_sqft,
        bedrooms=bedrooms,
        location=location,
    )

    return {
        "agent": "Price Prediction Agent",
        "result": result,
        "extracted_filters": {
            "location": location,
            "bedrooms": bedrooms,
            "area_sqft": area_sqft,
        },
    }


# 10. Market Analysis Agent node
async def market_analysis_node(state: EstateAIState):
    location = extract_location(
        state.get("query", "")
    )

    if not location:
        return {
            "agent": "Market Analysis Agent",
            "message": "Please specify a Hyderabad locality for live market analysis. Example: Analyze the property market in Uppal.",
        }
    result = await market_agent.analyze_locality(location)

    return {
        "agent": "Market Analysis Agent",
        "result": result,
    }


# 11. Unknown query
def unknown_node(state: EstateAIState):
    return {
        "agent": "Supervisor Agent",
        "message": (
            "Ask about property search, price prediction, "
            "nearby amenities or market analysis."
        ),
    }


# 12. Build LangGraph workflow
builder = StateGraph(EstateAIState)

builder.add_node(
    "property_search",
    property_search_node
)

builder.add_node(
    "price_prediction",
    price_prediction_node
)

builder.add_node(
    "market_analysis",
    market_analysis_node
)

builder.add_node(
    "unknown",
    unknown_node
)

builder.add_conditional_edges(
    START,
    route_query,
    {
        "property_search": "property_search",
        "price_prediction": "price_prediction",
        "market_analysis": "market_analysis",
        "unknown": "unknown",
    }
)

builder.add_edge("property_search", END)
builder.add_edge("price_prediction", END)
builder.add_edge("market_analysis", END)
builder.add_edge("unknown", END)


# Compile graph
estateai_graph = builder.compile()


# 13. Public query function
async def run_estateai(query: str):
    return await estateai_graph.ainvoke({
        "query": query
    })

# 14. Test workflow
# 13. Public query function
async def run_estateai(query: str):
    return await estateai_graph.ainvoke({
        "query": query
    })


# 14. Test workflow
if __name__ == "__main__":
    import asyncio

    test_query = (
        "Predict the price of a 2 BHK property "
    "in Kukatpally with 1100 sqft area"
    )

    response = asyncio.run(run_estateai(test_query))

    print("\n========== ESTATEAI RESPONSE ==========\n")
    print(response)
