# (Loads your .env key and lists the 5 companies we'll watch across 5 sectors.) 
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DOWNLOADS_DIR = BASE_DIR / "downloads"
DOWNLOADS_DIR.mkdir(exist_ok=True)

# Load .env from D:\concall-pipeline\.env
load_dotenv(ROOT_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
POLL_INTERVAL_SECONDS = 60  # Check NSE/BSE every 60 seconds

# 5 NSE/BSE companies across different sectors (IT, Bank, Auto, Pharma, FMCG)
WATCHLIST = [
    {"company": "Tata Consultancy Services Ltd", "nse_symbol": "TCS", "scrip_code": "532540"},
    {"company": "HDFC Bank Ltd", "nse_symbol": "HDFCBANK", "scrip_code": "500180"},
    {"company": "Maruti Suzuki India Ltd", "nse_symbol": "MARUTI", "scrip_code": "532500"},
    {"company": "Sun Pharmaceutical Industries Ltd", "nse_symbol": "SUNPHARMA", "scrip_code": "524715"},
    {"company": "Infosys Ltd", "nse_symbol": "INFY", "scrip_code": "500209"},
    {"company": "Bajaj Finance Ltd", "nse_symbol": "BAJFINANCE", "scrip_code": "500034"},
    {"company": "Cipla Ltd", "nse_symbol": "CIPLA", "scrip_code": "500087"},
    {"company": "Larsen & Toubro Ltd", "nse_symbol": "LT", "scrip_code": "500510"},
]