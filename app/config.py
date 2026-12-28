"""Settings, read once from .env."""
import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

POSTGRES_URL = os.getenv("POSTGRES_URL", "postgresql://repair:repair@localhost:5432/repair")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").lower()
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash")

TIMEZONE = ZoneInfo("Asia/Kolkata")
SLOTS = ["09-11", "11-13", "14-16", "16-18"]  # lunch break 13-14

MAX_DIALS = 2          # calls to a customer who does not pick up
MAX_KEY_ATTEMPTS = 3   # times we read the menu before giving up
MAX_UNCLEAR_TIMES = 2  # replies without a usable time before a human takes over
MAX_OFFER_ROUNDS = 2   # times we offer other slots when one is full


def today() -> date:
    return datetime.now(TIMEZONE).date()


def tomorrow() -> date:
    return today() + timedelta(days=1)


def resolve_day(day: str | None) -> date:
    """Turn 'tomorrow' / 'day_after_tomorrow' into a real date."""
    return tomorrow() + timedelta(days=1 if day == "day_after_tomorrow" else 0)
