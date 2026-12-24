
import streamlit as st
import pandas as pd
import asyncio

from backend.langgraph_supervisor import run_estateai


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Multi Agent AI Property Area and Price Analysis Using MCP",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# =====================================================
# CUSTOM CSS
# =====================================================

st.markdown("""
<style>
.stApp {
    background-color: #f4f7fb;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1250px;
}

.hero {
    background: linear-gradient(120deg, #10243e, #176b87);
    padding: 35px;
    border-radius: 18px;
    color: white;
    margin-bottom: 25px;
}

.hero h1 {
    color: white;
    font-size: 34px;
    font-weight: 700;
}

.hero p {
    color: #dceaf4;
    font-size: 16px;
}

.section-heading {
    color: #17324d;
    font-size: 24px;
    font-weight: 700;
    margin-top: 15px;
    margin-bottom: 5px;
}

.section-description {
    color: #68788a;
    font-size: 14px;
    margin-bottom: 15px;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #e4eaf1;
}

div[data-testid="stForm"] {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #e4eaf1;
}

div.stButton > button {
    border-radius: 9px;
    font-weight: 600;
    min-height: 42px;
}

hr {
    margin-top: 35px;
    margin-bottom: 35px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# HEADER
# =====================================================

st.markdown("""
<div class="hero">
    <h1>🏡 Multi Agent AI Property Area and Price Analysis Using MCP</h1>
    <p>
        Your AI-powered real estate assistant for property discovery,
        price prediction, market insights and nearby amenities.
    </p>
</div>
""", unsafe_allow_html=True)


st.caption(
    "Powered by Python • Streamlit • LangGraph • MCP • Square Yards Live Listings • PostgreSQL • OpenStreetMap"
)


# =====================================================
# BACKEND CONNECTION
# =====================================================


# =====================================================
# BACKEND CONNECTION
# =====================================================

def execute_query(query):

    try:
        with st.spinner("Processing your request..."):

            # Execute asynchronous LangGraph workflow
            result = asyncio.run(run_estateai(query))

            return result

    except Exception as exc:
        st.error(f"EstateAI Error: {exc}")
        return None



# =====================================================
# RESULT EXTRACTION
# =====================================================

def extract_data(result):

    data = result

    for _ in range(4):

        if not isinstance(data, dict):
            break

        inner = data.get("result")

        if isinstance(inner, dict):
            data = inner
        else:
            break

    return data


# =====================================================
# PROPERTY SEARCH RESULTS
# =====================================================

def show_property_results(data):

    # Live Square Yards response
    properties = data.get("result", [])

    if not isinstance(properties, list):
        properties = []

    st.subheader("🏠 Property Search Results")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Properties Displayed",
        data.get("returned_count", len(properties))
    )

    col2.metric(
        "Platform Results",
        data.get("platform_total", "N/A")
    )

    col3.metric(
        "Locality Matches on Retrieved Page",
        data.get("locality_match_count_on_page", "N/A")
    )

    if not properties:
        st.warning("No matching properties were found.")
        return

    for prop in properties:

        with st.container(border=True):

            left, right = st.columns([3, 1])

            with left:

                st.markdown(
                    f"### {prop.get('projectName') or prop.get('title', 'Property')}"
                )

                st.write(
                    f"📍 {prop.get('locality', 'N/A')}, "
                    f"{prop.get('city', 'N/A')}"
                )

                st.write(
                    f"🛏️ {prop.get('bhk', 'N/A')} BHK"
                    f"  |  📐 {prop.get('areaSqft', 'N/A')} sq.ft."
                )

                st.write(
                    f"🏢 Property Type: {prop.get('propertyType', 'N/A')}"
                )

                st.write(
                    f"💰 Price per sq.ft.: "
                    f"₹{prop.get('pricePerSqft', 'N/A')}"
                )

                st.write(
                    f"🔑 Possession: "
                    f"{prop.get('possessionStatus', 'N/A')}"
                )

                st.caption(
                    f"Posted by: {prop.get('postedBy', 'N/A')}"
                )

                st.caption(
                    "Verification status: "
                    + (
                        "Verified"
                        if prop.get("isVerified") is True
                        else "Not verified"
                    )
                )

            with right:

                price = prop.get("price")

                if isinstance(price, (int, float)):
                    st.metric(
                        "Property Price",
                        f"₹{price / 100000:.2f} L"
                    )
                else:
                    st.metric("Property Price", "N/A")

                image_url = prop.get("image")

                if image_url:
                    st.image(
                        image_url,
                        use_container_width=True
                    )

    st.caption(
        "Source: Square Yards MCP live property search. "
        f"Retrieved: {data.get('retrieved_at', 'N/A')}. "
        "Listings may be unverified; confirm details with the listing provider."
    )
    cache = data.get("cache", {})
    if cache.get("message"):
        st.caption(cache["message"])


# =====================================================
# AMENITIES RESULTS
# =====================================================

def show_amenities(data):

    places = data.get("nearby_places", [])

    st.subheader("📍 Nearby Amenities Results")

    c1, c2 = st.columns(2)

    c1.metric(
        "Total Places Found",
        data.get("count", len(places))
    )

    c2.metric(
        "Search Radius",
        f"{data.get('radius_meters', 'N/A')} metres"
    )

    st.write(
        "**Location:**",
        data.get("searched_location", "N/A")
    )

    if not places:
        st.warning("No nearby amenities found.")
        return

    categories = sorted(set(
        p.get("category", "other").title()
        for p in places
    ))

    selected_category = st.selectbox(
        "Filter Amenities",
        ["All"] + categories,
        key="amenities_filter"
    )

    filtered = [
        p for p in places
        if selected_category == "All"
        or p.get("category", "other").title() == selected_category
    ]

    icons = {
        "Hospital": "🏥",
        "School": "🏫",
        "College": "🎓",
        "Clinic": "🩺",
        "Restaurant": "🍽️",
        "Bank": "🏦",
        "Supermarket": "🛒"
    }

    for place in filtered:

        name = place.get("name", "Unnamed Place")
        category = place.get("category", "other").title()

        with st.container(border=True):

            col1, col2 = st.columns([4, 1])

            with col1:
                st.markdown(
                    f"**{icons.get(category, '📍')} {name}**"
                )
                st.caption(f"Category: {category}")

            with col2:

                lat = place.get("latitude")
                lon = place.get("longitude")

                if lat is not None and lon is not None:

                    map_url = (
                        "https://www.google.com/maps/search/?api=1"
                        f"&query={lat},{lon}"
                    )

                    st.link_button("View Map", map_url)

    map_data = [
        {
            "latitude": p.get("latitude"),
            "longitude": p.get("longitude")
        }
        for p in filtered
        if p.get("latitude") is not None
        and p.get("longitude") is not None
    ]

    if map_data:
        st.subheader("🗺️ Amenities Map")
        st.map(pd.DataFrame(map_data))

    st.caption(
        "Source: OpenStreetMap. Coverage and availability may vary."
    )


# =====================================================
# GENERAL RESULT DISPLAY
# =====================================================

def show_result(result):

    if result is None:
        return

    data = extract_data(result)

    if not isinstance(data, dict):
        st.write(data)
        return

    if data.get("message"):
        st.info(data["message"])
        return

    if data.get("error"):
        st.warning(data["error"])
        if data.get("source"):
            st.caption(f"Source: {data['source']}")
        if data.get("retrieved_at"):
            st.caption(f"Retrieved at: {data['retrieved_at']}")
        st.json({k: v for k, v in data.items() if k not in {"error"}})
        return

    # Nearby amenities
    if "nearby_places" in data:
        show_amenities(data)

    # Live Square Yards properties
    elif (
        str(data.get("source", "")).startswith("Square Yards MCP")
        and isinstance(data.get("result"), list)
    ):
        show_property_results(data)

    # Price prediction
    elif "estimated_price_lakhs" in data:

        st.subheader("💰 Property Price Prediction")

        st.metric(
            "Estimated Property Price",
            f"₹{data.get('estimated_price_lakhs')} Lakhs"
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "Property Area",
            f"{data.get('area_sqft', 'N/A')} sq.ft."
        )

        c2.metric(
            "Bedrooms",
            f"{data.get('bedrooms', 'N/A')} BHK"
        )

        st.write(
            f"**Location:** {data.get('location', 'N/A')}"
        )

        st.info(
            data.get(
                "disclaimer",
                "Estimate based on live comparable asking prices; not a certified valuation."
            )
        )
        st.caption(f"Source: {data.get('source', 'Square Yards MCP live listings')}")
        st.caption(f"Live comparables: {data.get('comparable_count', 'N/A')} | Retrieved: {data.get('retrieved_at', 'N/A')}")
        if data.get("median_price_per_sqft"):
            st.metric("Median Comparable Price / sq.ft.", f"₹{data['median_price_per_sqft']:,.0f}")

    # Market analysis
    elif "average_price_lakhs" in data:

        st.subheader("📊 Property Market Analysis")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Properties",
            data.get("property_count", "N/A")
        )

        c2.metric(
            "Average Price",
            f"₹{data.get('average_price_lakhs', 'N/A')} L"
        )

        c3.metric(
            "Median Price",
            f"₹{data.get('median_price_lakhs', 'N/A')} L"
        )

        c4, c5, c6 = st.columns(3)

        c4.metric(
            "Minimum Price",
            f"₹{data.get('minimum_price_lakhs', 'N/A')} L"
        )

        c5.metric(
            "Maximum Price",
            f"₹{data.get('maximum_price_lakhs', 'N/A')} L"
        )

        c6.metric(
            "Average Area",
            f"{data.get('average_area_sqft', 'N/A')} sq.ft."
        )

        st.info(data.get("disclaimer", "Statistics are calculated from current live asking-price listings."))
        st.caption(f"Source: {data.get('source', 'Square Yards MCP live listings')} | Retrieved: {data.get('retrieved_at', 'N/A')}")
        st.caption(f"Listings with usable prices: {data.get('priced_listing_count', 'N/A')}")

    else:
        st.json(result)


# =====================================================
# SESSION STATE
# =====================================================

if "assistant_history" not in st.session_state:
    st.session_state.assistant_history = []

if "property_result" not in st.session_state:
    st.session_state.property_result = None

if "prediction_result" not in st.session_state:
    st.session_state.prediction_result = None

if "market_result" not in st.session_state:
    st.session_state.market_result = None

if "amenities_result" not in st.session_state:
    st.session_state.amenities_result = None


# =====================================================
# SECTION 1 - AI ASSISTANT
# =====================================================

st.markdown('<div class="section-heading">💬 1. AI Assistant</div>',
            unsafe_allow_html=True)

st.markdown(
    '<div class="section-description">'
    'Ask questions about properties, prices, market trends and nearby places.'
    '</div>',
    unsafe_allow_html=True
)

with st.container(border=True):

    with st.form("assistant_form"):

        assistant_query = st.text_input(
            "Ask EstateAI",
            placeholder=(
                "Example: Find 2 BHK properties in Kukatpally under 70 lakhs"
            )
        )

        assistant_submit = st.form_submit_button(
            "Ask AI Assistant",
            type="primary",
            use_container_width=True
        )

    if assistant_submit:

        if assistant_query.strip():

            result = execute_query(assistant_query)

            if result is not None:

                st.session_state.assistant_history.append({
                    "query": assistant_query,
                    "result": result
                })

        else:
            st.warning("Please enter your question.")

    if st.session_state.assistant_history:

        st.divider()

        for item in reversed(st.session_state.assistant_history):

            st.markdown(
                f"**You:** {item['query']}"
            )

            show_result(item["result"])

            st.divider()


# =====================================================
# SECTION 2 - PROPERTY SEARCH
# =====================================================

st.markdown('<div class="section-heading">🔍 2. Property Search</div>',
            unsafe_allow_html=True)

st.markdown(
    '<div class="section-description">'
    'Search available properties using live Square Yards listings.'
    '</div>',
    unsafe_allow_html=True
)

with st.container(border=True):

    with st.form("property_search_form"):

        col1, col2 = st.columns(2)

        with col1:

            search_location = st.text_input(
                "Preferred Location",
                value="Kukatpally",
                key="search_location"
            )

            search_bedrooms = st.selectbox(
                "Number of Bedrooms",
                [1, 2, 3, 4, 5],
                index=1,
                key="search_bedrooms"
            )

        with col2:

            search_budget = st.number_input(
                "Maximum Budget (Lakhs)",
                min_value=1.0,
                value=70.0,
                step=5.0,
                key="search_budget"
            )

            listing_type = st.selectbox(
                "Listing Type",
                ["Sale", "Rent"],
                key="listing_type"
            )

        search_submit = st.form_submit_button(
            "🔎 Search Properties",
            type="primary",
            use_container_width=True
        )

    if search_submit:

        if not search_location.strip():

            st.warning("Please enter a location.")

        else:

            query = (
                f"Find {search_bedrooms} BHK properties "
                f"in {search_location} under {search_budget} lakhs"
            )

            if listing_type == "Rent":
                query = (
                    f"Find rental {search_bedrooms} BHK properties "
                    f"in {search_location}"
                )

            st.session_state.property_result = execute_query(query)

    if st.session_state.property_result is not None:

        show_result(st.session_state.property_result)


# =====================================================
# SECTION 3 - PRICE PREDICTION
# =====================================================

st.markdown('<div class="section-heading">💰 3. Price Prediction</div>',
            unsafe_allow_html=True)

st.markdown(
    '<div class="section-description">'
    'Estimate property prices using current comparable listings from Square Yards MCP.'
    '</div>',
    unsafe_allow_html=True
)

with st.container(border=True):

    with st.form("price_prediction_form"):

        col1, col2 = st.columns(2)

        with col1:

            prediction_area = st.number_input(
                "Property Area (Square Feet)",
                min_value=300,
                value=1200,
                step=100,
                key="prediction_area"
            )

            prediction_bedrooms = st.selectbox(
                "Number of Bedrooms",
                [1, 2, 3, 4, 5],
                index=1,
                key="prediction_bedrooms"
            )

        with col2:

            prediction_location = st.text_input(
                "Property Location",
                value="Kukatpally",
                key="prediction_location"
            )

        prediction_submit = st.form_submit_button(
            "💰 Predict Property Price",
            type="primary",
            use_container_width=True
        )

    if prediction_submit:

        if not prediction_location.strip():

            st.warning("Please enter a property location.")

        else:

            query = (
                f"Predict the price of a {prediction_bedrooms} BHK "
                f"property in {prediction_location} "
                f"with {prediction_area} sqft area"
            )

            st.session_state.prediction_result = execute_query(query)

    if st.session_state.prediction_result is not None:

        show_result(st.session_state.prediction_result)


# =====================================================
# SECTION 4 - MARKET ANALYSIS
# =====================================================

st.markdown('<div class="section-heading">📊 4. Market Analysis</div>',
            unsafe_allow_html=True)

st.markdown(
    '<div class="section-description">'
    'Analyze current Square Yards asking-price listings for any Hyderabad locality.'
    '</div>',
    unsafe_allow_html=True
)

with st.container(border=True):

    with st.form("market_analysis_form"):

        market_location = st.text_input(
            "Enter Locality",
            value="Kukatpally",
            key="market_location"
        )

        market_submit = st.form_submit_button(
            "📊 Analyze Property Market",
            type="primary",
            use_container_width=True
        )

    if market_submit:

        if not market_location.strip():

            st.warning("Please enter a locality.")

        else:

            query = (
                f"Show market analysis and average property prices "
                f"in {market_location}"
            )

            st.session_state.market_result = execute_query(query)

    if st.session_state.market_result is not None:

        show_result(st.session_state.market_result)



# =====================================================
# SECTION 5 - NEARBY AMENITIES
# =====================================================

st.markdown('<div class="section-heading">📍 5. Nearby Amenities</div>',
            unsafe_allow_html=True)

st.markdown(
    '<div class="section-description">'
    'Discover hospitals, schools and other nearby facilities using '
    'OpenStreetMap.'
    '</div>',
    unsafe_allow_html=True
)

with st.container(border=True):

    with st.form("nearby_amenities_form"):

        amenity_location = st.text_input(
            "Enter Property Location",
            value="Kukatpally",
            key="amenity_location"
        )

        amenity_submit = st.form_submit_button(
            "📍 Find Nearby Amenities",
            type="primary",
            use_container_width=True
        )

    if amenity_submit:

        if not amenity_location.strip():

            st.warning("Please enter a location.")

        else:

            query = (
                f"Find nearby hospitals and schools "
                f"in {amenity_location}"
            )

            st.session_state.amenities_result = execute_query(query)

    if st.session_state.amenities_result is not None:

        show_result(st.session_state.amenities_result)


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:#718096; padding:10px;">
        <b>Property Area and Price Prediction</b><br>
        AI-Powered Real Estate Intelligence System<br>
        LangGraph | MCP | Square Yards Live Listings | PostgreSQL | OpenStreetMap
    </div>
    """,
    unsafe_allow_html=True
)
