import logging
import os
from sqlalchemy import text
from backend.db.database import Base, engine
import backend.models
logger = logging.getLogger(__name__)
async def init_db() -> bool:
    if engine is None:
        return False
    try:
        with engine.begin() as conn:
            if os.getenv("DB_CREATE_TABLES", "false").lower() == "true":
                Base.metadata.create_all(conn)
            conn.execute(text("SELECT 1"))
            for table in Base.metadata.sorted_tables:
                conn.execute(table.select().limit(0))
        return True
    except Exception:
        logger.warning("Database or schema unavailable; apply migrations before persistence use")
        return False
