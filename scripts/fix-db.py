"""Apply reviewed schema migrations; never silently create a hard-coded database."""
from pathlib import Path
from alembic import command
from alembic.config import Config
root = Path(__file__).resolve().parent.parent
config = Config(str(root / "alembic.ini"))
config.set_main_option("script_location", str(root / "backend/db/migrations"))
command.upgrade(config, "head")
print("Schema migration complete")
