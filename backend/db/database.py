"""Synchronous ORM sessions used consistently by persistence routes."""
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.exc import SQLAlchemyError
from backend.config import DATABASE_URL
Base = declarative_base()
engine = None
SessionLocal = None
if DATABASE_URL:
    url = make_url(DATABASE_URL)
    if url.drivername in {"postgres", "postgresql", "postgresql+asyncpg"}:
        url = url.set(drivername="postgresql+psycopg")
    kwargs = {"pool_pre_ping": True}
    if url.get_backend_name() == "sqlite":
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["connect_args"] = {"connect_timeout": 5}
    engine = create_engine(url, **kwargs)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def get_db():
    if SessionLocal is None:
        raise HTTPException(503, "Persistence unavailable: configure DATABASE_URL and apply migrations.")
    with SessionLocal() as session:
        try:
            yield session
        except SQLAlchemyError:
            session.rollback()
            raise HTTPException(503, "Persistence is unavailable. Retry when the database is ready.")
        except Exception:
            session.rollback()
            raise
