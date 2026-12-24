# EstateAI – MCP-Powered Real Estate Intelligence System

A beginner-friendly Agentic AI portfolio project for Hyderabad property dataset exploration.

## Architecture
- LangGraph supervisor routes requests to three specialist agents.
- FastMCP exposes property search, details, comparison, prediction and market-analysis tools.
- Streamlit is the user interface; FastAPI is an optional HTTP API.
- Scikit-learn Random Forest predicts a dataset-based estimated price.

## Data source
Hugging Face dataset `Saathwik56/houseprice` (Hyderabad House Price Dataset), 3,660 rows, MIT license. The dataset card attributes the source to Kaggle `faisal012/hyderabad-house-price`.

## Setup (Windows CMD)
```bat
cd /d D:\EstateAI
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
notepad .env
python data\download_dataset.py
python -m backend.train_model
streamlit run app.py
```

Add your own OpenAI API key to `.env`. Never share or commit the key.

## Optional FastAPI
Open a second CMD window, activate the same environment, then run:
```bat
cd /d D:\EstateAI
.venv\Scripts\activate.bat
uvicorn backend.api:app --host 127.0.0.1 --port 8000 --reload
```
Health check: http://127.0.0.1:8000/health

## Important limitations
This is a dataset-based demo, not connected to Uber, property portals, live listing feeds, government land records, or certified valuation services. Confirm current listings, title, approvals, taxes and legal status independently before any real transaction. Model estimates are not financial or valuation advice.
