"""Optional FastAPI interface for live-only EstateAI."""
import asyncio
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from backend.langgraph_supervisor import run_estateai
from backend.live_market_service import fetch_live_listings, analyze_live_market, estimate_live_price

app = FastAPI(title="EstateAI Live Property API", version="2.0.0")

class ChatRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)

@app.get("/health")
def health():
    return {"status": "healthy", "project": "EstateAI", "data_mode": "live-only"}

@app.get("/properties")
def properties(location: str, bedrooms: int = 0, budget_lakhs: float = 0, limit: int = 20):
    return fetch_live_listings(location, bedrooms, budget_lakhs, limit)

@app.get("/market")
def market(location: str):
    return analyze_live_market(location)

@app.get("/estimate")
def estimate(location: str, area_sqft: float, bedrooms: int):
    return estimate_live_price(location, area_sqft, bedrooms)

@app.post("/chat")
def chat(request: ChatRequest):
    try:
        return {"answer": run_estateai(request.question)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
