"""Database connection and session for the Ticket Analyzer backend.

Uses SQLAlchemy with the DATABASE_URL env var. The schema is created on
startup via `Base.metadata.create_all(engine)` in main.py — no migrations.
"""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres:postgres@db:5432/ticket_db",
)

# pool_pre_ping handles stale connections after the DB container restarts.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()