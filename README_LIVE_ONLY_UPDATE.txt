ESTATEAI - LIVE EXTERNAL DATA UPDATE
====================================

This update replaces the historical CSV / Random Forest runtime path for:
- Price Prediction
- Market Analysis
- Property Search and cached property detail lookup

LIVE SOURCES
------------
1. Square Yards MCP: live sale/rent listing search.
2. OpenStreetMap Nominatim + Overpass: geocoding and nearby amenities.
3. PostgreSQL: stores provider listings fetched at runtime, with provider,
   raw listing JSON, locality and fetched_at timestamp.

PRICE ESTIMATION
----------------
The Price Prediction Agent retrieves current listings for the requested
locality and BHK, derives comparable asking price per square foot, and uses
the median rate multiplied by the requested area. At least 3 usable comparable
listings are required. It does not load property_price_model.joblib and does
not read hyderabad_properties_clean.csv.

This is a live asking-price comparable estimate, not a trained ML prediction,
registered transaction price, or certified valuation. If the provider does not
return enough usable listings, EstateAI reports that it cannot produce a
reliable estimate rather than falling back to historical data.

MARKET ANALYSIS
---------------
Market statistics are calculated only from listings retrieved from Square
Yards during the request. The response includes source and retrieval time.
If no usable live prices are returned, the agent reports an error instead of
showing old dataset statistics.

LOCALITIES
----------
No locality allowlist is used. The requested locality is passed dynamically
to Square Yards MCP (examples: LB Nagar, Uppal, Nagole, Sainikpuri, Miyapur).
Actual results depend on provider coverage and spelling/availability.

INSTALL ON WINDOWS
------------------
1. Back up D:\EstateAI.
2. Extract this ZIP into a temporary folder.
3. Copy the included backend folder into D:\EstateAI\backend, replacing the
   matching source files. Replace D:\EstateAI\app.py with this app.py.
4. Install the added PostgreSQL dependency in your active venv:
      pip install psycopg2-binary
   If other packages are missing, install requirements-live.txt or add its
   packages to your existing requirements file.
5. In D:\EstateAI\.env, add/update:
      DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/estate_ai
      OVERPASS_URL=https://overpass-api.de/api/interpreter
   Keep your existing OPENAI_API_KEY and OPENAI_MODEL values. Do not replace
   your real .env with .env.example.
6. Run the SQL in schema_live_cache.sql in pgAdmin Query Tool against estate_ai.
   The application also attempts to create the table automatically on save.
7. Compile and launch:
      python -m py_compile app.py backend\live_market_service.py backend\postgres_service.py backend\mcp_server.py backend\langgraph_supervisor.py
      streamlit run app.py

TEST QUERIES
------------
- Find 2 BHK properties in LB Nagar under 70 lakhs
- Predict the price of a 2 BHK property in Uppal with 1200 sqft area
- Analyze the property market in Nagole
- Find nearby hospitals and schools in Sainikpuri

IMPORTANT
---------
Square Yards is a third-party live provider. It may return zero results for
some localities or omit price/area fields. The app will display that limitation.
PostgreSQL caching requires DATABASE_URL and a reachable estate_ai database.
If DATABASE_URL is absent, live results still work but are not persisted.
Historical model files and CSV files may remain in your project folder for
reference/training experiments, but these live agents do not use them.
