"""Database engine, session factory and FastAPI dependency (Infrastructure layer).

This module is the ONLY place that creates the SQLAlchemy engine. Everything
else (repositories, services, endpoints) depends on it via ``get_db``.

Dependency rule (Clean Architecture): this module may import domain models,
but domain/application code must NEVER import this module — they depend on
abstractions (repositories, sessions), not on infrastructure details.
"""
import os
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Load DATABASE_URL from the repo-root .env (path is relative to this file)
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env"))

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Copy .env.example to .env and set DATABASE_URL."
    )

# The engine is created ONCE at import and shared by the whole app.
# pool_pre_ping makes sure stale connections are discarded before use.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# A session factory bound to that engine. autocommit=False means every
# change is held in a transaction until we explicitly commit it.
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: one session per request (Unit of Work).

    - Opens a session when the request starts
    - Commits if the endpoint succeeds (all-or-nothing)
    - Rolls back if anything raises
    - Always closes, so connections return to the pool

    Endpoints declare:  ``def my_endpoint(db: Session = Depends(get_db))``
    """
    db = SessionLocal()
    try:
        yield db
        # Safety-net commit: write endpoints already commit explicitly BEFORE
        # returning (see the timing note in main.py), so this is normally a
        # no-op. It exists so a future write path can't silently rely on this
        # teardown — which runs AFTER the response is sent (FastAPI yield-deps).
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
