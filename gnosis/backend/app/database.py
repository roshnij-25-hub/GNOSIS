"""
Database engine and session management for Gnosis.

Single-user SQLite setup. Kept intentionally simple (no async engine,
no connection pool tuning) since this is a local single-user MVP -
but the session-per-request pattern via `get_db` means migrating to
Postgres + multi-user later only requires changing DATABASE_URL and
adding a user_id foreign key, not rewriting this file.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # needed for SQLite + FastAPI threadpool
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
