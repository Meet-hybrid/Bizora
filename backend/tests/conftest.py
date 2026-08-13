"""Shared test fixtures.

Strategy: real PostgreSQL (bizora_test) — mirrors production exactly
(UUID, native enums, FK constraints all behave the same).

Isolation model: function-scoped — the schema is dropped and recreated
BEFORE EVERY TEST, and each test gets its own session that commits
explicitly. This is deliberately stricter than create-once-per-session:
no data can leak between tests, so failures are never "works in isolation,
breaks in the suite" (that bug bit us once already with duplicate emails).
"""
import os

# MUST be set before importing db.session — the engine reads it at import time.
# Hard assignment (NOT setdefault): a developer's shell or .env may export
# DATABASE_URL pointing at the real dev database (bizora), and the session
# fixture runs drop_all — tests must NEVER touch that database. setdefault
# would silently let the ambient value win, so we force the test DB.
os.environ["DATABASE_URL"] = (
    "postgresql+psycopg2://meet:meet@localhost:5432/bizora_test"
)

# MUST be set before importing presentation.security — it reads SECRET_KEY at
# import time (same pattern as DATABASE_URL). Tests never touch the real secret.
os.environ["SECRET_KEY"] = "test-secret-key-for-bizora-tests"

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

    # NOTE: create_all builds ORM tables only. The business_profit view lives
    # in the Alembic migration (not ORM metadata), so it does NOT exist in the
    # test DB. Tests that need the view must create it here explicitly.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    from db.session import SessionLocal

    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture()
def business_chain(session):
    """Seed the owner -> business -> account -> categories chain once.

    Returns (user, business, account, sales_category, expense_category).
    Shared by all API tests that need a business to transact against.
    """
    from domain.models import (
        Account,
        AccountType,
        Business,
        Category,
        CategoryKind,
        User,
    )

    owner = User(email="chain@bizora.dev", name="Chain Owner")
    session.add(owner)
    session.commit()

    business = Business(owner_id=owner.id, name="Chain Shop")
    session.add(business)
    session.commit()

    account = Account(business_id=business.id, name="Cash", type=AccountType.cash)
    sales_cat = Category(business_id=business.id, name="Sales", kind=CategoryKind.income)
    expense_cat = Category(business_id=business.id, name="Rent", kind=CategoryKind.expense)
    session.add_all([account, sales_cat, expense_cat])
    session.commit()

    return owner, business, account, sales_cat, expense_cat
