"""SQLite / SQLAlchemy database configuration (starts empty by default)."""

from __future__ import annotations

import os
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./kundli_matchmaker.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    """Create tables if they do not exist."""
    from sqlalchemy import inspect, text
    from . import db_models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    insp = inspect(engine)
    if "user_profiles" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("user_profiles")}
        with engine.begin() as conn:
            if "pin_hash" not in cols:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN pin_hash VARCHAR(128)"))
            if "photos_json" not in cols:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN photos_json TEXT"))
            if "reset_otp_hash" not in cols:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN reset_otp_hash VARCHAR(128)"))


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
