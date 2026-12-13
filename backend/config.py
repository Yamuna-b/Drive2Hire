import os
from dotenv import load_dotenv

from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_PROJECT_ROOT / ".env")
load_dotenv(_PROJECT_ROOT / "backend" / ".env")

# Leave unset to run without PostgreSQL (Phases 1–2 work fine without DB).
# When ready, copy .env.example → .env and set your local Postgres credentials.
DATABASE_URL = os.getenv("DATABASE_URL") or None
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID','')
