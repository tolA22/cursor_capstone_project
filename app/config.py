"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

CAPSTONE_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(CAPSTONE_ROOT / ".env")

FAST_FOREX_API_KEY = os.getenv("FAST_FOREX_API_KEY", "")
FAST_FOREX_CONVERT_URL = "https://api.fastforex.io/convert"
FROM_CURRENCY = "USD"
TO_CURRENCY = "NGN"

DATA_DIR = CAPSTONE_ROOT / "data"
DEFAULT_DB_PATH = DATA_DIR / "billsplita.db"
DB_PATH = Path(os.getenv("BILLSPLITA_DB_PATH", str(DEFAULT_DB_PATH)))
