from pathlib import Path
import os
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
MODEL_DIR = ROOT_DIR / "models"
CLEAN_DATA_PATH = DATA_DIR / "hyderabad_properties_clean.csv"
MODEL_PATH = MODEL_DIR / "property_price_model.joblib"
METRICS_PATH = MODEL_DIR / "model_metrics.json"
MCP_SERVER_PATH = ROOT_DIR / "backend" / "mcp_server.py"

load_dotenv(ROOT_DIR / ".env")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

DATA_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)
