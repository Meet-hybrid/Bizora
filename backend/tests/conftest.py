"""Shared test fixtures.

Strategy: real PostgreSQL (bizora_test) — mirrors production exactly
(UUID, native enums, FK constraints all behave the same). The schema is
dropped and recreated once per test session, and each test gets its own
session that commits explicitly.
"""
import os

# MUST be set before importing db.session — the engine reads it at import time.
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg2://meet:meet@localhost:5432/bizora_test"
)

import pytest
from dotenv import load_dotenv

load_dotenv()  # ensures other env vars exist; does NOT override DATABASE_URL


@pytest.fixture()
def session():
    """A real Postgres session for one test, with a CLEAN database.

    Function-scoped: tables are dropped and recreated before every test,
    so no data leaks between tests (a common source of flaky failures —
    e.g. duplicate unique emails across tests).
    """
    from db.session import engine
    from domain.models import Base

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    from db.session import SessionLocal

    db = SessionLocal()
    yield db
    db.close()
