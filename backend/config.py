import os
from dotenv import load_dotenv

from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_PROJECT_ROOT / ".env")
load_dotenv(_PROJECT_ROOT / "backend" / ".env")
# Neon CLI writes branch credentials to .env.local when the existing local .env
# is preserved. Load it as a fallback, without overriding either .env or the
# process environment used by hosted deployments.
load_dotenv(_PROJECT_ROOT / ".env.local")

# Leave unset to run without PostgreSQL (Phases 1–2 work fine without DB).
# When ready, copy .env.example → .env and set your local Postgres credentials.
DATABASE_URL = os.getenv("DATABASE_URL") or None
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID','')
